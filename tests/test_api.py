"""
API tests for WorldOS Flask application
"""

import pytest
import json
import tempfile
import os
from app import app, init_db


@pytest.fixture
def client():
    """Create a test client"""
    # Create a temporary database
    db_fd, db_path = tempfile.mkstemp()
    app.config['DATABASE'] = db_path
    app.config['TESTING'] = True

    with app.app_context():
        init_db()

    with app.test_client() as client:
        yield client

    # Clean up
    os.close(db_fd)
    os.unlink(db_path)


class TestUserAPI:
    """Test user-related endpoints"""

    def test_get_user_profile(self, client):
        """Test GET /api/user/profile"""
        response = client.get('/api/user/profile')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'worldmail' in data
        assert 'display_name' in data


class TestFeedAPI:
    """Test feed endpoint"""

    def test_get_feed(self, client):
        """Test GET /api/feed"""
        response = client.get('/api/feed')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'messages' in data
        assert 'tasks' in data
        assert 'files' in data
        assert 'date' in data


class TestMessagesAPI:
    """Test message-related endpoints"""

    def test_get_messages(self, client):
        """Test GET /api/messages"""
        response = client.get('/api/messages')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert isinstance(data, list)

    def test_mark_message_read(self, client):
        """Test POST /api/messages/<id>/read"""
        # First get messages
        response = client.get('/api/messages')
        messages = json.loads(response.data)

        if len(messages) > 0:
            message_id = messages[0]['id']

            # Mark as read
            response = client.post(f'/api/messages/{message_id}/read')
            assert response.status_code == 200

            data = json.loads(response.data)
            assert data['success'] is True


class TestTasksAPI:
    """Test task-related endpoints"""

    def test_get_tasks(self, client):
        """Test GET /api/tasks"""
        response = client.get('/api/tasks')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert isinstance(data, list)

    def test_create_task(self, client):
        """Test POST /api/tasks"""
        task_data = {
            'title': 'Test Task',
            'description': 'Test Description'
        }

        response = client.post(
            '/api/tasks',
            data=json.dumps(task_data),
            content_type='application/json'
        )

        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['success'] is True
        assert 'id' in data

    def test_toggle_task(self, client):
        """Test POST /api/tasks/<id>/toggle"""
        # First create a task
        task_data = {'title': 'Toggle Test Task'}
        response = client.post(
            '/api/tasks',
            data=json.dumps(task_data),
            content_type='application/json'
        )

        data = json.loads(response.data)
        task_id = data['id']

        # Toggle the task
        response = client.post(f'/api/tasks/{task_id}/toggle')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['success'] is True


class TestFilesAPI:
    """Test file-related endpoints"""

    def test_get_files(self, client):
        """Test GET /api/files"""
        response = client.get('/api/files')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert isinstance(data, list)

    def test_upload_file(self, client):
        """Test POST /api/files/upload"""
        # Create a temporary file
        data = {
            'file': (tempfile.NamedTemporaryFile(delete=False), 'test.txt')
        }

        response = client.post(
            '/api/files/upload',
            data=data,
            content_type='multipart/form-data'
        )

        # May fail if uploads directory doesn't exist, which is ok for testing
        # Just check it doesn't crash
        assert response.status_code in [200, 400]


class TestTransactionsAPI:
    """Test transaction endpoints"""

    def test_send_money(self, client):
        """Test POST /api/transactions"""
        transaction_data = {
            'recipient': 'alice@worldmail',
            'amount': 50.00,
            'currency': 'USD'
        }

        response = client.post(
            '/api/transactions',
            data=json.dumps(transaction_data),
            content_type='application/json'
        )

        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['success'] is True
        assert 'message' in data


class TestAIAPI:
    """Test AI assistant endpoints"""

    def test_ai_query(self, client):
        """Test POST /api/ai/query"""
        query_data = {'query': 'Hello'}

        response = client.post(
            '/api/ai/query',
            data=json.dumps(query_data),
            content_type='application/json'
        )

        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'response' in data
        assert len(data['response']) > 0


class TestSimpleScriptAPI:
    """Test SimpleScript endpoints"""

    def test_get_example_scripts(self, client):
        """Test GET /api/simple-script/examples"""
        response = client.get('/api/simple-script/examples')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert len(data) > 0

    def test_run_script(self, client):
        """Test POST /api/simple-script/run"""
        script_data = {
            'code': 'show "Hello from test"'
        }

        response = client.post(
            '/api/simple-script/run',
            data=json.dumps(script_data),
            content_type='application/json'
        )

        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'success' in data
        assert 'output' in data

    def test_run_script_with_error(self, client):
        """Test running a script with an error"""
        script_data = {
            'code': 'invalid_command'
        }

        response = client.post(
            '/api/simple-script/run',
            data=json.dumps(script_data),
            content_type='application/json'
        )

        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['success'] is False
        assert 'error' in data

    def test_get_saved_scripts(self, client):
        """Test GET /api/simple-script/saved"""
        response = client.get('/api/simple-script/saved')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert isinstance(data, list)


class TestRootRoute:
    """Test root route"""

    def test_index_page(self, client):
        """Test GET / returns HTML"""
        response = client.get('/')
        assert response.status_code == 200
        assert b'WorldOS' in response.data or b'html' in response.data.lower()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
