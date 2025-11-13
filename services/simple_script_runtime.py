"""
SimpleScript Runtime - A minimal scripting language for WorldOS automation

Supported keywords:
- show <text>: Display text to output
- let <var> = <value>: Assign variable
- if <condition>: Conditional execution
- end: End if block
- repeat N times: Loop N times
- when message received: Event handler (simulated)
- save <key> <value>: Save to persistent storage
- load <key>: Load from persistent storage
- call <function>: Call built-in function
- task <title>: Create a task
- http_get <url>: HTTP GET request (whitelisted domains only)
- list_files: List user files

Security features:
- Max step limit (prevents infinite loops)
- Timeout enforcement (max execution time)
- Whitelisted domains for HTTP requests
- No direct file system access
- No arbitrary code execution
"""

import re
import time
import urllib.request
import json
from typing import Dict, List, Any, Optional

class SimpleScriptRuntime:
    # Whitelisted domains for HTTP requests
    ALLOWED_DOMAINS = [
        'api.worldos.local',
        'jsonplaceholder.typicode.com',  # Demo API
        'httpbin.org'  # Testing API
    ]
    
    def __init__(self, max_steps=1000, timeout_seconds=1.0, db_connection=None):
        self.max_steps = max_steps
        self.timeout_seconds = timeout_seconds
        self.db_connection = db_connection
        self.steps_executed = 0
        self.start_time = None
        self.output = []
        self.variables = {}
        self.storage = {}  # Persistent storage simulation
        
    def execute(self, code: str) -> str:
        """Execute SimpleScript code and return output"""
        self.start_time = time.time()
        self.steps_executed = 0
        self.output = []
        self.variables = {}
        
        lines = code.strip().split('\n')
        self._execute_lines(lines, 0, len(lines))
        
        return '\n'.join(self.output)
    
    def _check_limits(self):
        """Check execution limits"""
        self.steps_executed += 1
        
        if self.steps_executed > self.max_steps:
            raise Exception(f"Step limit exceeded (max {self.max_steps} steps)")
        
        if time.time() - self.start_time > self.timeout_seconds:
            raise TimeoutError(f"Execution timeout (max {self.timeout_seconds}s)")
    
    def _execute_lines(self, lines: List[str], start: int, end: int) -> int:
        """Execute a range of lines, return next line index"""
        i = start
        while i < end:
            self._check_limits()
            
            line = lines[i].strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                i += 1
                continue
            
            # Parse and execute command
            next_i = self._execute_line(line, lines, i, end)
            i = next_i if next_i is not None else i + 1
        
        return i
    
    def _execute_line(self, line: str, lines: List[str], current_index: int, end: int) -> Optional[int]:
        """Execute a single line, return next line index if control flow changes"""
        
        # show <text>
        if line.startswith('show '):
            text = line[5:].strip()
            text = self._resolve_value(text)
            self.output.append(str(text))
            return None
        
        # let <var> = <value>
        if line.startswith('let '):
            match = re.match(r'let\s+(\w+)\s*=\s*(.+)', line)
            if match:
                var_name = match.group(1)
                value = self._resolve_value(match.group(2).strip())
                self.variables[var_name] = value
            return None
        
        # if <condition>
        if line.startswith('if '):
            condition = line[3:].strip()
            condition_result = self._evaluate_condition(condition)
            
            # Find matching end
            end_index = self._find_matching_end(lines, current_index + 1, end)
            
            if condition_result:
                # Execute if block
                self._execute_lines(lines, current_index + 1, end_index)
            
            # Jump to after end
            return end_index + 1
        
        # repeat N times
        if line.startswith('repeat '):
            match = re.match(r'repeat\s+(\d+)\s+times', line)
            if match:
                count = int(match.group(1))
                
                # Find matching end
                end_index = self._find_matching_end(lines, current_index + 1, end)
                
                # Execute loop body
                for _ in range(count):
                    self._execute_lines(lines, current_index + 1, end_index)
                
                # Jump to after end
                return end_index + 1
        
        # when message received (simulated)
        if line.startswith('when message received'):
            # For now, skip event handlers (would need event loop in production)
            end_index = self._find_matching_end(lines, current_index + 1, end)
            return end_index + 1
        
        # save <key> <value>
        if line.startswith('save '):
            parts = line[5:].split(None, 1)
            if len(parts) == 2:
                key, value = parts
                value = self._resolve_value(value)
                self.storage[key] = value
                self.output.append(f"Saved {key} = {value}")
            return None
        
        # load <key>
        if line.startswith('load '):
            key = line[5:].strip()
            if key in self.storage:
                self.output.append(f"{key} = {self.storage[key]}")
            else:
                self.output.append(f"{key} not found")
            return None
        
        # task <title>
        if line.startswith('task '):
            title = line[5:].strip()
            title = self._resolve_value(title)
            self._create_task(title)
            return None
        
        # http_get <url>
        if line.startswith('http_get '):
            url = line[9:].strip()
            url = self._resolve_value(url)
            result = self._http_get(url)
            self.output.append(result)
            return None
        
        # list_files
        if line == 'list_files':
            files = self._list_files()
            self.output.append(files)
            return None
        
        # call <function>
        if line.startswith('call '):
            func_name = line[5:].strip()
            self._call_function(func_name)
            return None
        
        # end (handled by if/repeat)
        if line == 'end':
            return None
        
        # Unknown command
        self.output.append(f"Unknown command: {line}")
        return None
    
    def _find_matching_end(self, lines: List[str], start: int, end: int) -> int:
        """Find matching 'end' for if/repeat blocks"""
        depth = 1
        for i in range(start, end):
            line = lines[i].strip()
            if line.startswith('if ') or line.startswith('repeat ') or line.startswith('when '):
                depth += 1
            elif line == 'end':
                depth -= 1
                if depth == 0:
                    return i
        raise Exception("No matching 'end' found")
    
    def _resolve_value(self, value: str) -> Any:
        """Resolve a value (variable, string, or number)"""
        value = value.strip()
        
        # String literal
        if value.startswith('"') and value.endswith('"'):
            return value[1:-1]
        
        # Number
        if value.isdigit():
            return int(value)
        
        try:
            return float(value)
        except ValueError:
            pass
        
        # Variable
        if value in self.variables:
            return self.variables[value]
        
        # Return as-is
        return value
    
    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate a simple condition"""
        # Support: var == value, var > value, var < value
        
        if '==' in condition:
            left, right = condition.split('==')
            left_val = self._resolve_value(left.strip())
            right_val = self._resolve_value(right.strip())
            return left_val == right_val
        
        if '>' in condition:
            left, right = condition.split('>')
            left_val = self._resolve_value(left.strip())
            right_val = self._resolve_value(right.strip())
            return float(left_val) > float(right_val)
        
        if '<' in condition:
            left, right = condition.split('<')
            left_val = self._resolve_value(left.strip())
            right_val = self._resolve_value(right.strip())
            return float(left_val) < float(right_val)
        
        # Default: check if variable exists and is truthy
        return bool(self._resolve_value(condition))
    
    def _create_task(self, title: str):
        """Create a task in the database"""
        if self.db_connection:
            try:
                self.db_connection.execute(
                    'INSERT INTO tasks (user_id, title, status) VALUES (?, ?, ?)',
                    [1, title, 'pending']
                )
                self.db_connection.commit()
                self.output.append(f"Created task: {title}")
            except Exception as e:
                self.output.append(f"Error creating task: {e}")
        else:
            self.output.append(f"Task created (simulated): {title}")
    
    def _http_get(self, url: str) -> str:
        """Make HTTP GET request to whitelisted domain"""
        # Check if domain is whitelisted
        domain = urllib.parse.urlparse(url).netloc
        if not any(allowed in domain for allowed in self.ALLOWED_DOMAINS):
            return f"Error: Domain {domain} not whitelisted"
        
        try:
            # Make request with timeout
            with urllib.request.urlopen(url, timeout=0.5) as response:
                data = response.read().decode('utf-8')
                # Limit output size
                if len(data) > 500:
                    data = data[:500] + "... (truncated)"
                return data
        except Exception as e:
            return f"HTTP Error: {e}"
    
    def _list_files(self) -> str:
        """List user files from database"""
        if self.db_connection:
            try:
                cursor = self.db_connection.execute(
                    'SELECT filename, file_size FROM files WHERE user_id = ? ORDER BY uploaded_at DESC LIMIT 10',
                    [1]
                )
                files = cursor.fetchall()
                if files:
                    result = "Files:\n"
                    for f in files:
                        result += f"  - {f[0]} ({f[1]} bytes)\n"
                    return result.strip()
                else:
                    return "No files found"
            except Exception as e:
                return f"Error listing files: {e}"
        else:
            return "Files: (database not available)"
    
    def _call_function(self, func_name: str):
        """Call a built-in function"""
        if func_name == 'get_time':
            self.output.append(f"Current time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        elif func_name == 'count_tasks':
            if self.db_connection:
                cursor = self.db_connection.execute(
                    'SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = "pending"',
                    [1]
                )
                count = cursor.fetchone()[0]
                self.output.append(f"Pending tasks: {count}")
            else:
                self.output.append("Tasks: (database not available)")
        else:
            self.output.append(f"Unknown function: {func_name}")


# Example scripts for testing
EXAMPLE_SCRIPTS = {
    "hello_world": """# Simple Hello World
show "Hello from SimpleScript!"
show "Welcome to WorldOS"
""",
    
    "task_automation": """# Create daily tasks
show "Creating your daily tasks..."
task "Check messages"
task "Review pending items"
task "Plan tomorrow"
show "Tasks created successfully!"
""",
    
    "conditional_logic": """# Conditional example
let count = 5
show "Starting count:"
show count

if count > 3
    show "Count is greater than 3"
    task "Handle high count"
end

show "Done!"
"""
}
