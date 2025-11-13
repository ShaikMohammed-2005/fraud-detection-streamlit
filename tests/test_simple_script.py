"""
Unit tests for SimpleScript interpreter
"""

import pytest
from services.simple_script_runtime import SimpleScriptRuntime, run_script_in_sandbox, EXAMPLE_SCRIPTS


class TestSimpleScriptBasics:
    """Test basic SimpleScript operations"""

    def test_show_command(self):
        """Test show command outputs text"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = 'show "Hello World"'
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Hello World' in result['output']

    def test_variable_assignment(self):
        """Test let command creates variables"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''let name = "Alice"
show name'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Alice' in result['output']

    def test_string_concatenation(self):
        """Test string concatenation with +"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''let first = "Hello"
let second = "World"
show first + " " + second'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Hello World' in result['output']


class TestSimpleScriptControl:
    """Test control flow structures"""

    def test_if_condition_true(self):
        """Test if statement when condition is true"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''let x = "5"
if x == "5"
  show "Match"
end'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Match' in result['output']

    def test_if_condition_false(self):
        """Test if statement when condition is false"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''let x = "3"
if x == "5"
  show "Match"
end
show "Done"'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Match' not in result['output']
        assert 'Done' in result['output']

    def test_repeat_loop(self):
        """Test repeat N times loop"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''repeat 3 times
  show "Loop"
end'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert result['output'].count('Loop') == 3


class TestSimpleScriptStorage:
    """Test storage commands"""

    def test_save_and_load(self):
        """Test save and load commands"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''save mykey "myvalue"
load mykey'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'myvalue' in result['output']

    def test_load_nonexistent_key(self):
        """Test loading a key that doesn't exist"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = 'load nonexistent'
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'not found' in result['output'][0]


class TestSimpleScriptSafety:
    """Test sandbox safety features"""

    def test_step_limit(self):
        """Test that step limit is enforced"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=10)
        code = '''repeat 20 times
  show "Too many"
end'''
        result = runtime.execute(code)

        assert result['success'] is False
        assert 'Step limit exceeded' in result['error']

    def test_missing_end(self):
        """Test error handling for missing end"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''if true
  show "Missing end"'''
        result = runtime.execute(code)

        assert result['success'] is False
        assert 'Missing' in result['error'] or 'end' in result['error']

    def test_invalid_syntax(self):
        """Test error handling for invalid syntax"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = 'invalid_command "test"'
        result = runtime.execute(code)

        assert result['success'] is False
        assert 'Unknown command' in result['error']


class TestSimpleScriptBuiltins:
    """Test built-in commands"""

    def test_task_command(self):
        """Test task creation command"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = 'task "Test Task"'
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Test Task' in result['output'][0]

    def test_list_files_command(self):
        """Test list_files command"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = 'list_files'
        result = runtime.execute(code)

        assert result['success'] is True
        assert len(result['output']) > 0


class TestSimpleScriptSandbox:
    """Test sandbox execution wrapper"""

    def test_sandbox_execution(self):
        """Test running script in sandbox"""
        code = 'show "Hello from sandbox"'
        result = run_script_in_sandbox(code, user_id=1, timeout_seconds=1)

        assert result['success'] is True
        assert 'Hello from sandbox' in result['output']

    def test_sandbox_timeout(self):
        """Test that sandbox enforces timeout"""
        code = '''repeat 1000 times
  let x = "test"
end'''
        result = run_script_in_sandbox(code, user_id=1, timeout_seconds=1)

        # Should either timeout or hit step limit
        assert result['success'] is False


class TestExampleScripts:
    """Test that example scripts execute correctly"""

    def test_hello_world_example(self):
        """Test hello_world example script"""
        code = EXAMPLE_SCRIPTS['hello_world']
        result = run_script_in_sandbox(code, user_id=1)

        assert result['success'] is True
        assert len(result['output']) > 0

    def test_task_automation_example(self):
        """Test task_automation example script"""
        code = EXAMPLE_SCRIPTS['task_automation']
        result = run_script_in_sandbox(code, user_id=1)

        assert result['success'] is True
        assert 'task' in str(result['output']).lower()

    def test_conditional_logic_example(self):
        """Test conditional_logic example script"""
        code = EXAMPLE_SCRIPTS['conditional_logic']
        result = run_script_in_sandbox(code, user_id=1)

        assert result['success'] is True
        assert len(result['output']) > 0


class TestSimpleScriptComments:
    """Test comment handling"""

    def test_comment_lines(self):
        """Test that comment lines are ignored"""
        runtime = SimpleScriptRuntime(user_id=1, max_steps=100)
        code = '''# This is a comment
show "Not a comment"
# Another comment'''
        result = runtime.execute(code)

        assert result['success'] is True
        assert 'Not a comment' in result['output']
        assert '#' not in str(result['output'])


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
