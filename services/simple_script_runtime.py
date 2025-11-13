import os
import sqlite3
import time
import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import requests


class SimpleScriptRuntimeError(Exception):
    """Custom exception for SimpleScript runtime errors."""


@dataclass
class RuntimeResult:
    output: List[str]
    variables: Dict[str, str]
    steps: int
    duration_ms: float


class SimpleScriptStorage:
    """Simple persistence layer backed by the simple_scripts table."""

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        return conn

    def save_script(self, user_id: int, name: str, content: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO simple_scripts (user_id, name, content, created_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(name) DO UPDATE SET content = excluded.content
                """,
                (user_id, name, content),
            )
            conn.commit()

    def load_script(self, user_id: int, name: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT content FROM simple_scripts WHERE user_id = ? AND name = ?",
                (user_id, name),
            ).fetchone()
            return row["content"] if row else None

    def list_scripts(self, user_id: int) -> List[Dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, content, created_at FROM simple_scripts WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
            return [dict(row) for row in rows]


class SimpleScriptRuntime:
    """
    A minimal interpreter for the WorldOS SimpleScript language.

    Supported commands (line oriented):
      - show "message"                    # append a message to output
      - let variable = "value"            # store variable (strings or numbers)
      - if variable == "value" ... end    # conditional block (no else yet)
      - repeat N times ... end             # repeat block N times
      - when message received ... end      # run block only when triggered by event
      - save name                          # save the current script to persistent storage
      - load name                          # load a stored script and display it
      - call name                          # invoke another stored script (depth limited)
      - task "title"                       # create a task record in the DB
      - http_get "https://domain/path"     # fetch text from whitelisted domains
      - list_files                         # display list of uploaded files

    The runtime enforces:
      - Max of 1000 executed steps
      - Max wall clock time of 1 second
      - Max recursion depth of 3 nested calls

    For production, run this runtime inside a container with CPU quotas and
    seccomp/apparmor profiles. See `run_with_subprocess` for a guarded example.
    """

    MAX_STEPS = 1000
    MAX_DURATION = 1.0  # seconds
    MAX_DEPTH = 3
    DEFAULT_ALLOWED_DOMAINS = {"jsonplaceholder.typicode.com", "worldos-gateway.local"}

    def __init__(
        self,
        database_path: str,
        user_id: int,
        storage: Optional[SimpleScriptStorage] = None,
        allowed_domains: Optional[List[str]] = None,
        depth: int = 0,
    ) -> None:
        self.database_path = database_path
        self.user_id = user_id
        self.storage = storage or SimpleScriptStorage(database_path)
        self.allowed_domains = set(allowed_domains or self.DEFAULT_ALLOWED_DOMAINS)
        self.depth = depth

        self.variables: Dict[str, str] = {}
        self.output: List[str] = []
        self.steps = 0
        self.start_time: float = time.time()
        self.original_script: str = ""
        self.context: Dict[str, str] = {}

    # --- Public API -----------------------------------------------------

    def run(self, script_source: str, context: Optional[Dict[str, str]] = None) -> RuntimeResult:
        self.original_script = script_source
        self.context = context or {}
        lines = self._preprocess(script_source)
        self.start_time = time.time()
        self.steps = 0

        idx = 0
        while idx < len(lines):
            idx = self._execute_line(lines, idx)
            idx += 1

        duration = (time.time() - self.start_time) * 1000
        return RuntimeResult(output=self.output, variables=self.variables, steps=self.steps, duration_ms=duration)

    # --- Internal helpers ----------------------------------------------

    def _preprocess(self, script_source: str) -> List[str]:
        lines: List[str] = []
        for raw_line in script_source.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            lines.append(line)
        return lines

    def _check_limits(self) -> None:
        self.steps += 1
        if self.steps > self.MAX_STEPS:
            raise SimpleScriptRuntimeError("Step limit exceeded (1000 steps max)")
        if (time.time() - self.start_time) > self.MAX_DURATION:
            raise SimpleScriptRuntimeError("Execution timed out after 1 second")
        if self.depth >= self.MAX_DEPTH:
            raise SimpleScriptRuntimeError("Recursion depth exceeded")

    def _execute_line(self, lines: List[str], idx: int) -> int:
        if idx >= len(lines):
            return idx
        line = lines[idx]

        if line == "end":
            # The caller loop is responsible for skipping past matching end
            return idx

        if line.startswith("repeat"):
            return self._handle_repeat(lines, idx)
        if line.startswith("if"):
            return self._handle_if(lines, idx)
        if line.startswith("when message received"):
            return self._handle_when(lines, idx)

        self._check_limits()
        self._execute_command(line)
        return idx

    def _handle_repeat(self, lines: List[str], idx: int) -> int:
        match = re.match(r"repeat (\d+) times", lines[idx], re.IGNORECASE)
        if not match:
            raise SimpleScriptRuntimeError("Invalid repeat syntax. Use: repeat N times")
        count = int(match.group(1))
        block_start, block_end = self._find_block(lines, idx + 1)

        for _ in range(count):
            inner_idx = block_start
            while inner_idx < block_end:
                inner_idx = self._execute_line(lines, inner_idx)
                inner_idx += 1
        return block_end

    def _handle_if(self, lines: List[str], idx: int) -> int:
        match = re.match(r"if ([\w_]+) == \"?(.*?)\"?$", lines[idx])
        if not match:
            raise SimpleScriptRuntimeError("Invalid if syntax. Use: if variable == \"value\"")
        var, expected = match.group(1), match.group(2)
        actual = self.variables.get(var)
        if actual is None:
            actual = self.context.get(var)
        block_start, block_end = self._find_block(lines, idx + 1)

        if str(actual) == expected:
            inner_idx = block_start
            while inner_idx < block_end:
                inner_idx = self._execute_line(lines, inner_idx)
                inner_idx += 1
        return block_end

    def _handle_when(self, lines: List[str], idx: int) -> int:
        event = self.context.get("event")
        block_start, block_end = self._find_block(lines, idx + 1)
        if event == "message_received":
            inner_idx = block_start
            while inner_idx < block_end:
                inner_idx = self._execute_line(lines, inner_idx)
                inner_idx += 1
        return block_end

    def _find_block(self, lines: List[str], start_idx: int) -> Tuple[int, int]:
        depth = 0
        idx = start_idx
        while idx < len(lines):
            token = lines[idx]
            if token in {"end"}:
                if depth == 0:
                    return start_idx, idx
                depth -= 1
            elif token.startswith("repeat") or token.startswith("if") or token.startswith("when message received"):
                depth += 1
            idx += 1
        raise SimpleScriptRuntimeError("Missing end statement")

    def _execute_command(self, line: str) -> None:
        if line.startswith("show"):
            self._cmd_show(line)
        elif line.startswith("let"):
            self._cmd_let(line)
        elif line.startswith("save"):
            self._cmd_save(line)
        elif line.startswith("load"):
            self._cmd_load(line)
        elif line.startswith("call"):
            self._cmd_call(line)
        elif line.startswith("task"):
            self._cmd_task(line)
        elif line.startswith("http_get"):
            self._cmd_http_get(line)
        elif line.startswith("list_files"):
            self._cmd_list_files()
        else:
            raise SimpleScriptRuntimeError(f"Unknown command: {line}")

    # --- Command implementations ---------------------------------------

    def _cmd_show(self, line: str) -> None:
        match = re.match(r"show \"?(.*?)\"?$", line)
        if not match:
            raise SimpleScriptRuntimeError("Invalid show syntax. Use: show \"message\"")
        message = match.group(1)
        formatted = message.format(**{**self.variables, **self.context})
        self.output.append(formatted)

    def _cmd_let(self, line: str) -> None:
        match = re.match(r"let\s+([\w_]+)\s*=\s*\"?(.*?)\"?$", line)
        if not match:
            raise SimpleScriptRuntimeError("Invalid let syntax. Use: let name = \"value\"")
        name, value = match.group(1), match.group(2)
        if value.isdigit():
            self.variables[name] = int(value)
        else:
            # Substitute existing variables if present
            self.variables[name] = value.format(**{**self.variables, **self.context})

    def _cmd_save(self, line: str) -> None:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise SimpleScriptRuntimeError("Save requires a name: save morning_routine")
        name = parts[1]
        self.storage.save_script(self.user_id, name, self.original_script)
        self.output.append(f"Script saved as '{name}'.")

    def _cmd_load(self, line: str) -> None:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise SimpleScriptRuntimeError("Load requires a name: load morning_routine")
        name = parts[1]
        content = self.storage.load_script(self.user_id, name)
        if content is None:
            self.output.append(f"No script named '{name}' found.")
        else:
            self.output.append(f"Loaded script '{name}':\n{content}")

    def _cmd_call(self, line: str) -> None:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise SimpleScriptRuntimeError("Call requires a name: call morning_routine")
        name = parts[1]
        content = self.storage.load_script(self.user_id, name)
        if content is None:
            self.output.append(f"Cannot call '{name}' because it was not found.")
            return
        nested_runtime = SimpleScriptRuntime(
            database_path=self.database_path,
            user_id=self.user_id,
            storage=self.storage,
            allowed_domains=list(self.allowed_domains),
            depth=self.depth + 1,
        )
        result = nested_runtime.run(content, context=self.context)
        self.output.extend([f"[{name}] {msg}" for msg in result.output])

    def _cmd_task(self, line: str) -> None:
        match = re.match(r"task \"?(.*?)\"?$", line)
        if not match:
            raise SimpleScriptRuntimeError("Task syntax: task \"Plan day\"")
        title = match.group(1)
        with sqlite3.connect(self.database_path) as conn:
            conn.execute(
                "INSERT INTO tasks (user_id, title, status, created_at) VALUES (?, ?, 'todo', CURRENT_TIMESTAMP)",
                (self.user_id, title),
            )
            conn.commit()
        self.output.append(f"Task created: {title}")

    def _cmd_http_get(self, line: str) -> None:
        match = re.match(r"http_get \"?(https?://[^\"\s]+)\"?", line)
        if not match:
            raise SimpleScriptRuntimeError("http_get syntax: http_get \"https://example.com/path\"")
        url = match.group(1)
        domain = url.split("//", 1)[1].split("/", 1)[0]
        if domain not in self.allowed_domains:
            raise SimpleScriptRuntimeError(f"Domain '{domain}' is not whitelisted")
        response = requests.get(url, timeout=3)
        snippet = response.text[:200]
        self.output.append(f"HTTP GET {domain}: {snippet}")

    def _cmd_list_files(self) -> None:
        with sqlite3.connect(self.database_path) as conn:
            rows = conn.execute(
                "SELECT filename FROM files WHERE user_id = ? ORDER BY uploaded_at DESC",
                (self.user_id,),
            ).fetchall()
            if not rows:
                self.output.append("No files uploaded yet.")
            else:
                names = ", ".join(row[0] for row in rows)
                self.output.append(f"Files: {names}")


EXAMPLE_SCRIPTS: Dict[str, str] = {
    "morning_brief": """# Share today's overview\nshow \"Good morning!\"\nhttp_get \"https://jsonplaceholder.typicode.com/todos/1\"\nlist_files\n""",
    "auto_reply": """# Respond to a new message\nwhen message received\n  show \"Thanks for your note! We'll reply soon.\"\n  task \"Follow up on incoming message\"\nend\n""",
    "focus_ritual": """let focus = \"Deep work session\"\nshow \"Setting timer for {focus}.\"\nrepeat 3 times\n  show \"Take a mindful breath\"\nend\n""",
}


def run_with_subprocess(script_path: str) -> Tuple[int, str, str]:
    """
    Illustrative helper for running SimpleScript inside an isolated process.

    In production you would:
      1. Build a minimal Docker image with the runtime only.
      2. Execute the runtime via `subprocess.run` with `timeout=1`.
      3. Apply Linux cgroups to constrain CPU/RAM.
      4. Use `seccomp`/`apparmor` profiles to block system calls.

    The function below demonstrates how to spawn a new Python interpreter
    with a strict timeout; adapt it inside a container entrypoint.
    """

    import subprocess  # Local import to keep sandbox surface small

    cmd = [
        "python",
        "-m",
        "services.simple_script_runtime",
        script_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1)
    return proc.returncode, proc.stdout, proc.stderr


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python -m services.simple_script_runtime path/to/script.sscr")
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8") as handle:
        source = handle.read()

    database_path = os.environ.get("WORLDOS_DB", "worldos.db")
    runtime = SimpleScriptRuntime(database_path=database_path, user_id=1)
    try:
        result = runtime.run(source)
        print(json.dumps({
            "output": result.output,
            "variables": result.variables,
            "steps": result.steps,
            "duration_ms": result.duration_ms,
        }, indent=2))
    except Exception as exc:  # pragma: no cover - CLI utility path
        print(json.dumps({"error": str(exc)}))
        sys.exit(1)
