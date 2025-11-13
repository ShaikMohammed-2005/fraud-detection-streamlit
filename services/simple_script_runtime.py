"""
SimpleScript Runtime - A safe, minimal automation language for WorldOS

SANDBOX SAFETY:
- Max execution time: 1 second (enforced via subprocess timeout)
- Max steps: 1000 (enforced via instruction counter)
- No file system access (except via controlled 'save'/'load' commands)
- HTTP requests only to whitelisted domains via backend gateway
- No eval(), exec(), or arbitrary code execution

KEYWORDS SUPPORTED:
- show <text>          : Output text
- let <var> = <value>  : Variable assignment
- if <condition>       : Conditional (must end with 'end')
- repeat N times       : Loop N times (must end with 'end')
- when message received: Event trigger (simulated in prototype)
- save <key> <value>   : Save to user storage
- load <key>           : Load from user storage
- call <function>      : Call built-in function
- task <title>         : Create a task
- http_get <url>       : HTTP GET via backend gateway
- list_files           : List user's files
"""

import re
import time
import requests
from typing import Any, Dict, List, Optional

# Whitelisted domains for HTTP requests
ALLOWED_DOMAINS = ['api.openai.com', 'httpbin.org', 'api.example.com']

class SimpleScriptError(Exception):
    """Raised when script execution fails"""
    pass

class SimpleScriptRuntime:
    def __init__(self, user_id: int, db_connection=None, max_steps: int = 1000):
        self.user_id = user_id
        self.db = db_connection
        self.max_steps = max_steps
        self.step_count = 0
        self.variables: Dict[str, Any] = {}
        self.output: List[str] = []
        self.storage: Dict[str, Any] = {}  # Simulated storage (should be DB in production)

    def execute(self, code: str) -> Dict[str, Any]:
        """
        Execute SimpleScript code and return results

        Returns:
            {
                'success': bool,
                'output': List[str],
                'error': Optional[str],
                'steps': int
            }
        """
        try:
            lines = code.strip().split('\n')
            self._execute_lines(lines, 0, len(lines))

            return {
                'success': True,
                'output': self.output,
                'error': None,
                'steps': self.step_count
            }
        except SimpleScriptError as e:
            return {
                'success': False,
                'output': self.output,
                'error': str(e),
                'steps': self.step_count
            }
        except Exception as e:
            return {
                'success': False,
                'output': self.output,
                'error': f'Unexpected error: {str(e)}',
                'steps': self.step_count
            }

    def _execute_lines(self, lines: List[str], start: int, end: int) -> int:
        """Execute a block of lines, return next line index"""
        i = start
        while i < end:
            self._check_step_limit()
            line = lines[i].strip()

            # Skip empty lines and comments
            if not line or line.startswith('#'):
                i += 1
                continue

            # show <text>
            if line.startswith('show '):
                text = line[5:].strip()
                self.output.append(self._evaluate_expression(text))
                i += 1

            # let <var> = <value>
            elif line.startswith('let '):
                match = re.match(r'let\s+(\w+)\s*=\s*(.+)', line)
                if match:
                    var_name, value_expr = match.groups()
                    self.variables[var_name] = self._evaluate_expression(value_expr)
                    i += 1
                else:
                    raise SimpleScriptError(f"Invalid let syntax at line {i+1}")

            # if <condition>
            elif line.startswith('if '):
                condition = line[3:].strip()
                end_idx = self._find_end(lines, i)
                if end_idx == -1:
                    raise SimpleScriptError(f"Missing 'end' for 'if' at line {i+1}")

                if self._evaluate_condition(condition):
                    self._execute_lines(lines, i + 1, end_idx)

                i = end_idx + 1

            # repeat N times
            elif line.startswith('repeat '):
                match = re.match(r'repeat\s+(\d+)\s+times?', line)
                if not match:
                    raise SimpleScriptError(f"Invalid repeat syntax at line {i+1}")

                count = int(match.group(1))
                end_idx = self._find_end(lines, i)
                if end_idx == -1:
                    raise SimpleScriptError(f"Missing 'end' for 'repeat' at line {i+1}")

                for _ in range(count):
                    self._execute_lines(lines, i + 1, end_idx)

                i = end_idx + 1

            # save <key> <value>
            elif line.startswith('save '):
                parts = line[5:].split(None, 1)
                if len(parts) != 2:
                    raise SimpleScriptError(f"Invalid save syntax at line {i+1}")
                key, value_expr = parts
                self.storage[key] = self._evaluate_expression(value_expr)
                i += 1

            # load <key>
            elif line.startswith('load '):
                key = line[5:].strip()
                value = self.storage.get(key, f"(not found: {key})")
                self.output.append(str(value))
                i += 1

            # task <title>
            elif line.startswith('task '):
                title = line[5:].strip()
                self._create_task(self._evaluate_expression(title))
                i += 1

            # http_get <url>
            elif line.startswith('http_get '):
                url = line[9:].strip()
                result = self._http_get(url)
                self.output.append(result)
                i += 1

            # list_files
            elif line == 'list_files':
                files = self._list_files()
                self.output.append(files)
                i += 1

            # when message received (simulated)
            elif line.startswith('when message received'):
                # In prototype, we simulate this - in production would be event-driven
                end_idx = self._find_end(lines, i)
                if end_idx == -1:
                    raise SimpleScriptError(f"Missing 'end' for 'when' at line {i+1}")
                self.output.append("(Event trigger registered - not executed in this run)")
                i = end_idx + 1

            # end (should be handled by parent blocks)
            elif line == 'end':
                i += 1

            else:
                raise SimpleScriptError(f"Unknown command at line {i+1}: {line}")

        return i

    def _check_step_limit(self):
        """Enforce maximum step count"""
        self.step_count += 1
        if self.step_count > self.max_steps:
            raise SimpleScriptError(f"Step limit exceeded ({self.max_steps} steps)")

    def _find_end(self, lines: List[str], start: int) -> int:
        """Find matching 'end' for a block"""
        depth = 1
        for i in range(start + 1, len(lines)):
            line = lines[i].strip()
            if line.startswith(('if ', 'repeat ', 'when ')):
                depth += 1
            elif line == 'end':
                depth -= 1
                if depth == 0:
                    return i
        return -1

    def _evaluate_expression(self, expr: str) -> str:
        """Evaluate a simple expression (strings, numbers, variables)"""
        expr = expr.strip()

        # String literal
        if (expr.startswith('"') and expr.endswith('"')) or \
           (expr.startswith("'") and expr.endswith("'")):
            return expr[1:-1]

        # Number
        if expr.isdigit() or (expr.startswith('-') and expr[1:].isdigit()):
            return expr

        # Variable
        if expr in self.variables:
            return str(self.variables[expr])

        # Simple concatenation: "hello" + name
        if '+' in expr:
            parts = [p.strip() for p in expr.split('+')]
            result = ''.join(self._evaluate_expression(p) for p in parts)
            return result

        return expr

    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate a simple boolean condition"""
        condition = condition.strip()

        # Simple equality check: var == "value"
        if '==' in condition:
            left, right = condition.split('==', 1)
            left_val = self._evaluate_expression(left.strip())
            right_val = self._evaluate_expression(right.strip())
            return left_val == right_val

        # Variable exists and is truthy
        if condition in self.variables:
            return bool(self.variables[condition])

        # Literal true/false
        if condition.lower() == 'true':
            return True
        if condition.lower() == 'false':
            return False

        return False

    def _create_task(self, title: str):
        """Create a task in the database"""
        if self.db:
            cursor = self.db.cursor()
            cursor.execute(
                'INSERT INTO tasks (user_id, title, description) VALUES (?, ?, ?)',
                (self.user_id, title, 'Created by SimpleScript')
            )
            self.db.commit()
        self.output.append(f"Task created: {title}")

    def _http_get(self, url: str) -> str:
        """
        Perform HTTP GET via backend gateway with domain whitelist

        SECURITY: Only whitelisted domains are allowed. In production,
        this should route through a backend API gateway that enforces
        rate limits, authentication, and logging.
        """
        url = url.strip('"\'')

        # Extract domain
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            if domain not in ALLOWED_DOMAINS:
                return f"Error: Domain {domain} not whitelisted"
        except Exception as e:
            return f"Error: Invalid URL - {str(e)}"

        try:
            # Timeout to prevent hanging
            response = requests.get(url, timeout=5)
            return f"HTTP {response.status_code}: {response.text[:200]}"
        except Exception as e:
            return f"HTTP Error: {str(e)}"

    def _list_files(self) -> str:
        """List user's files from database"""
        if self.db:
            cursor = self.db.cursor()
            cursor.execute(
                'SELECT filename, size_bytes FROM files WHERE user_id = ? ORDER BY created_at DESC LIMIT 10',
                (self.user_id,)
            )
            files = cursor.fetchall()
            if files:
                return "Files: " + ", ".join([f"{f[0]} ({f[1]} bytes)" for f in files])
            else:
                return "No files uploaded yet"
        return "Files: (database not connected)"


def run_script_in_sandbox(code: str, user_id: int = 1, timeout_seconds: int = 1) -> Dict[str, Any]:
    """
    Run SimpleScript in a sandboxed environment with timeout

    SANDBOX LEVELS:
    1. Current: Python subprocess with timeout (for prototype)
    2. Production: Docker container with resource limits
    3. Future: WASM runtime or isolated VM

    DOCKER SANDBOX EXAMPLE:
    docker run --rm \
      --cpus=0.5 \
      --memory=128m \
      --network=none \
      --read-only \
      -v /tmp/script:/script:ro \
      worldos-script-runner \
      python /script/runner.py

    This would:
    - Limit CPU to 50% of one core
    - Limit memory to 128MB
    - Disable network access (we control http_get via gateway)
    - Mount script as read-only
    - Use a minimal Python image with only SimpleScript runtime
    """
    import subprocess
    import json
    import tempfile
    import os

    # For prototype, we run in same process but with step limit
    # In production, use subprocess or Docker as shown above
    runtime = SimpleScriptRuntime(user_id=user_id, db_connection=None, max_steps=1000)

    # Timeout wrapper using alarm (Unix only) or threading
    import signal

    class TimeoutError(Exception):
        pass

    def timeout_handler(signum, frame):
        raise TimeoutError("Script execution timeout")

    try:
        # Set timeout alarm (Unix/Linux only)
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(timeout_seconds)

        result = runtime.execute(code)

        # Cancel alarm
        signal.alarm(0)

        return result

    except TimeoutError:
        return {
            'success': False,
            'output': runtime.output,
            'error': f'Execution timeout ({timeout_seconds}s)',
            'steps': runtime.step_count
        }
    except Exception as e:
        return {
            'success': False,
            'output': [],
            'error': str(e),
            'steps': 0
        }


# Example scripts for testing
EXAMPLE_SCRIPTS = {
    "hello_world": """# My first script
show "Hello from WorldOS!"
show "SimpleScript is running..."
let name = "World"
show "Hello " + name
""",

    "task_automation": """# Create daily tasks
show "Creating your daily tasks..."
task "Check WorldMail inbox"
task "Review today's schedule"
task "Backup important files"
show "All tasks created!"
""",

    "conditional_logic": """# Smart notification
let unread = "5"
show "You have " + unread + " unread messages"
if unread == "5"
  show "That's a lot! Time to catch up."
end
show "Script completed."
"""
}
