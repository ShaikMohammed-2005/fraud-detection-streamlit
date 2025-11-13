"""
WorldOS - Flask Backend
A private, all-in-one life operating system
"""

import os
import sqlite3
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, g
from werkzeug.utils import secure_filename
from services.simple_script_runtime import SimpleScriptRuntime, EXAMPLE_SCRIPTS, run_script_in_sandbox

app = Flask(__name__)
app.config['DATABASE'] = 'worldos.db'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# Database helpers
def get_db():
    """Get database connection"""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    """Close database connection"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    """Initialize database with schema"""
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()


# Routes
@app.route('/')
def index():
    """Main application page"""
    return render_template('index.html')


@app.route('/api/user/profile')
def get_user_profile():
    """Get current user profile"""
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (1,)).fetchone()

    return jsonify({
        'worldmail': user['worldmail'],
        'display_name': user['display_name']
    })


@app.route('/api/feed')
def get_feed():
    """Get today feed with counts"""
    db = get_db()

    # Count unread messages
    messages_count = db.execute(
        'SELECT COUNT(*) as count FROM messages WHERE user_id = ? AND read = 0',
        (1,)
    ).fetchone()['count']

    # Count incomplete tasks
    tasks_count = db.execute(
        'SELECT COUNT(*) as count FROM tasks WHERE user_id = ? AND completed = 0',
        (1,)
    ).fetchone()['count']

    # Count files
    files_count = db.execute(
        'SELECT COUNT(*) as count FROM files WHERE user_id = ?',
        (1,)
    ).fetchone()['count']

    return jsonify({
        'messages': messages_count,
        'tasks': tasks_count,
        'files': files_count,
        'date': datetime.now().strftime('%Y-%m-%d')
    })


@app.route('/api/messages')
def get_messages():
    """Get inbox messages"""
    db = get_db()
    messages = db.execute(
        'SELECT * FROM messages WHERE user_id = ? ORDER BY created_at DESC',
        (1,)
    ).fetchall()

    return jsonify([dict(msg) for msg in messages])


@app.route('/api/messages/<int:message_id>/read', methods=['POST'])
def mark_message_read(message_id):
    """Mark message as read"""
    db = get_db()
    db.execute('UPDATE messages SET read = 1 WHERE id = ?', (message_id,))
    db.commit()
    return jsonify({'success': True})


@app.route('/api/tasks')
def get_tasks():
    """Get user tasks"""
    db = get_db()
    tasks = db.execute(
        'SELECT * FROM tasks WHERE user_id = ? ORDER BY created_at DESC',
        (1,)
    ).fetchall()

    return jsonify([dict(task) for task in tasks])


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """Create a new task"""
    data = request.json
    db = get_db()

    cursor = db.execute(
        'INSERT INTO tasks (user_id, title, description, due_date) VALUES (?, ?, ?, ?)',
        (1, data['title'], data.get('description', ''), data.get('due_date'))
    )
    db.commit()

    return jsonify({'success': True, 'id': cursor.lastrowid})


@app.route('/api/tasks/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    """Toggle task completion"""
    db = get_db()
    db.execute(
        'UPDATE tasks SET completed = 1 - completed WHERE id = ?',
        (task_id,)
    )
    db.commit()
    return jsonify({'success': True})


@app.route('/api/files')
def get_files():
    """Get user files"""
    db = get_db()
    files = db.execute(
        'SELECT * FROM files WHERE user_id = ? ORDER BY created_at DESC',
        (1,)
    ).fetchall()

    return jsonify([dict(f) for f in files])


@app.route('/api/files/upload', methods=['POST'])
def upload_file():
    """Upload a file"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    # Save to database
    db = get_db()
    cursor = db.execute(
        'INSERT INTO files (user_id, filename, filepath, size_bytes, mime_type) VALUES (?, ?, ?, ?, ?)',
        (1, filename, filepath, os.path.getsize(filepath), file.content_type)
    )
    db.commit()

    return jsonify({'success': True, 'id': cursor.lastrowid, 'filename': filename})


@app.route('/api/transactions', methods=['POST'])
def send_money():
    """Send money (mock for prototype)"""
    data = request.json
    db = get_db()

    cursor = db.execute(
        'INSERT INTO transactions (user_id, recipient, amount, currency, status) VALUES (?, ?, ?, ?, ?)',
        (1, data['recipient'], data['amount'], data.get('currency', 'USD'), 'completed')
    )
    db.commit()

    return jsonify({
        'success': True,
        'id': cursor.lastrowid,
        'message': f"Sent ${data['amount']} to {data['recipient']}"
    })


@app.route('/api/ai/query', methods=['POST'])
def ai_query():
    """
    AI assistant endpoint

    CURRENT: Rule-based responses for prototype
    PRODUCTION: Replace with OpenAI API call (see example below)
    """
    data = request.json
    query = data.get('query', '').lower()

    # Rule-based responses for prototype
    response = generate_rule_based_response(query)

    # Save conversation
    db = get_db()
    db.execute(
        'INSERT INTO ai_conversations (user_id, user_message, ai_response) VALUES (?, ?, ?)',
        (1, data.get('query', ''), response)
    )
    db.commit()

    return jsonify({'response': response})


def generate_rule_based_response(query: str) -> str:
    """
    Generate rule-based AI response

    TO UPGRADE TO REAL AI (OpenAI):
    1. Set environment variable: OPENAI_API_KEY=sk-...
    2. Install: pip install openai
    3. Replace this function with:

    from openai import OpenAI
    client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

    def generate_ai_response(query: str) -> str:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant for WorldOS, a personal life management system. Be friendly and concise."},
                {"role": "user", "content": query}
            ],
            max_tokens=150
        )
        return response.choices[0].message.content
    """

    # Simple keyword matching for prototype
    if 'hello' in query or 'hi' in query:
        return "Hello! I'm your WorldOS assistant. How can I help you today?"

    elif 'task' in query or 'todo' in query:
        return "I can help you manage tasks! Try creating a task from the Tasks section, or use a SimpleScript to automate task creation."

    elif 'message' in query or 'mail' in query:
        return "You can check your messages in the Inbox section. New messages from other WorldOS users will appear there."

    elif 'script' in query or 'automate' in query:
        return "SimpleScript lets you automate tasks! Try running one of the example scripts to see how it works."

    elif 'file' in query:
        return "You can upload and manage files in the Files section. Files are stored securely in your private space."

    elif 'money' in query or 'send' in query:
        return "You can send money to other WorldOS users using their worldmail address. This feature is in development."

    else:
        return "I'm here to help! You can ask me about tasks, messages, files, or SimpleScript automation."


@app.route('/api/simple-script/run', methods=['POST'])
def run_simple_script():
    """
    Run a SimpleScript program in sandbox

    SANDBOX EXPLANATION:
    The script runs with the following safety constraints:
    1. Maximum execution time: 1 second (enforced via signal alarm)
    2. Maximum steps: 1000 instructions (enforced via counter)
    3. No direct file system access (controlled via API)
    4. HTTP requests only to whitelisted domains
    5. No eval/exec or arbitrary code execution

    PRODUCTION SANDBOX:
    For production, run scripts in isolated Docker containers:
    - docker run --rm --cpus=0.5 --memory=128m --network=none --read-only worldos-script-runner
    - This prevents resource exhaustion and network abuse
    - See services/simple_script_runtime.py for full Docker example
    """
    data = request.json
    code = data.get('code', '')

    if not code:
        return jsonify({'error': 'No code provided'}), 400

    # Run in sandbox with timeout
    result = run_script_in_sandbox(code, user_id=1, timeout_seconds=1)

    # Save script if execution succeeded
    if result['success'] and data.get('save_as'):
        db = get_db()
        db.execute(
            'INSERT INTO simple_scripts (user_id, name, code) VALUES (?, ?, ?)',
            (1, data['save_as'], code)
        )
        db.commit()

    return jsonify(result)


@app.route('/api/simple-script/examples')
def get_example_scripts():
    """Get example SimpleScript programs"""
    return jsonify(EXAMPLE_SCRIPTS)


@app.route('/api/simple-script/saved')
def get_saved_scripts():
    """Get user's saved scripts"""
    db = get_db()
    scripts = db.execute(
        'SELECT * FROM simple_scripts WHERE user_id = ? ORDER BY created_at DESC',
        (1,)
    ).fetchall()

    return jsonify([dict(s) for s in scripts])


if __name__ == '__main__':
    # Initialize database if it doesn't exist
    if not os.path.exists(app.config['DATABASE']):
        init_db()

    # Run development server
    app.run(debug=True, host='0.0.0.0', port=5000)
