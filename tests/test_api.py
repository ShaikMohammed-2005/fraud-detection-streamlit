"""
API endpoint tests
"""

import unittest
import sys
import os
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, init_db


class TestAPI(unittest.TestCase):
    
    def setUp(self):
        """Set up test client"""
        app.config['TESTING'] = True
        app.config['DATABASE'] = ':memory:'
        self.client = app.test_client()
        
        with app.app_context():
            init_db()
    
    def test_index(self):
        """Test index page loads"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_dashboard(self):
        """Test dashboard API"""
        response = self.client.get('/api/dashboard')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('worldmail', data)
        self.assertIn('counts', data)
    
    def test_messages(self):
        """Test messages API"""
        response = self.client.get('/api/messages')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
    
    def test_tasks(self):
        """Test tasks API"""
        response = self.client.get('/api/tasks')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
    
    def test_create_task(self):
        """Test task creation"""
        response = self.client.post('/api/tasks',
            data=json.dumps({'title': 'Test task', 'description': 'Test'}),
            content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
    
    def test_files(self):
        """Test files API"""
        response = self.client.get('/api/files')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
    
    def test_ai_query(self):
        """Test AI query endpoint"""
        response = self.client.post('/api/ai/query',
            data=json.dumps({'query': 'hello'}),
            content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('response', data)
    
    def test_simple_script_run(self):
        """Test SimpleScript execution"""
        response = self.client.post('/api/simple-script/run',
            data=json.dumps({'code': 'show "Hello"'}),
            content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('Hello', data['output'])
    
    def test_simple_script_error(self):
        """Test SimpleScript error handling"""
        runtime = SimpleScriptRuntime(max_steps=10)
        code = 'repeat 100 times\n    show "x"\nend'
        response = self.client.post('/api/simple-script/run',
            data=json.dumps({'code': code}),
            content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertFalse(data['success'])


if __name__ == '__main__':
    unittest.main()
