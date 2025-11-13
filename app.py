import sqlite3
import os
import json
from flask import Flask, render_template, request, jsonify, g
from datetime import datetime
from services.simple_script_runtime import SimpleScriptRuntime

app = Flask(__name__)
app.config['DATABASE'] = 'worldos.db'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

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

def query_db(query, args=(), one=False):
    """Query database helper"""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/api/dashboard')
def dashboard():
    """Get dashboard data for current user"""
    # For demo, we use user_id = 1 (alice@world)
    user_id = 1
    
    user = query_db('SELECT * FROM users WHERE id = ?', [user_id], one=True)
    
    # Get counts
    message_count = query_db('SELECT COUNT(*) as count FROM messages WHERE user_id = ? AND is_read = 0', 
                             [user_id], one=True)['count']
    task_count = query_db('SELECT COUNT(*) as count FROM tasks WHERE user_id = ? AND status = "pending"', 
                          [user_id], one=True)['count']
    file_count = query_db('SELECT COUNT(*) as count FROM files WHERE user_id = ?', 
                          [user_id], one=True)['count']
    
    return jsonify({
        'worldmail': user['worldmail'],
        'display_name': user['display_name'],
        'counts': {
            'messages': message_count,
            'tasks': task_count,
            'files': file_count
        }
    })

@app.route('/api/messages')
def get_messages():
    """Get all messages for current user"""
    user_id = 1
    messages = query_db('SELECT * FROM messages WHERE user_id = ? ORDER BY received_at DESC', [user_id])
    
    return jsonify([{
        'id': msg['id'],
        'sender': msg['sender_worldmail'],
        'subject': msg['subject'],
        'body': msg['body'],
        'received_at': msg['received_at'],
        'is_read': msg['is_read']
    } for msg in messages])

@app.route('/api/messages/<int:message_id>/read', methods=['POST'])
def mark_message_read(message_id):
    """Mark message as read"""
    db = get_db()
    db.execute('UPDATE messages SET is_read = 1 WHERE id = ?', [message_id])
    db.commit()
    return jsonify({'success': True})

@app.route('/api/tasks')
def get_tasks():
    """Get all tasks for current user"""
    user_id = 1
    tasks = query_db('SELECT * FROM tasks WHERE user_id = ? ORDER BY created_at DESC', [user_id])
    
    return jsonify([{
        'id': task['id'],
        'title': task['title'],
        'description': task['description'],
        'status': task['status'],
        'due_date': task['due_date'],
        'created_at': task['created_at']
    } for task in tasks])

@app.route('/api/tasks', methods=['POST'])
def create_task():
    """Create a new task"""
    user_id = 1
    data = request.json
    
    db = get_db()
    cursor = db.execute(
        'INSERT INTO tasks (user_id, title, description, due_date) VALUES (?, ?, ?, ?)',
        [user_id, data.get('title'), data.get('description'), data.get('due_date')]
    )
    db.commit()
    
    return jsonify({'success': True, 'id': cursor.lastrowid})

@app.route('/api/tasks/<int:task_id>/complete', methods=['POST'])
def complete_task(task_id):
    """Mark task as completed"""
    db = get_db()
    db.execute('UPDATE tasks SET status = "completed" WHERE id = ?', [task_id])
    db.commit()
    return jsonify({'success': True})

@app.route('/api/files')
def get_files():
    """Get all files for current user"""
    user_id = 1
    files = query_db('SELECT * FROM files WHERE user_id = ? ORDER BY uploaded_at DESC', [user_id])
    
    return jsonify([{
        'id': file['id'],
        'filename': file['filename'],
        'file_size': file['file_size'],
        'uploaded_at': file['uploaded_at']
    } for file in files])

@app.route('/api/files/upload', methods=['POST'])
def upload_file():
    """Upload a file"""
    user_id = 1
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Save file
    filename = file.filename
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{user_id}_{filename}")
    file.save(filepath)
    
    # Record in database
    db = get_db()
    cursor = db.execute(
        'INSERT INTO files (user_id, filename, file_path, file_size) VALUES (?, ?, ?, ?)',
        [user_id, filename, filepath, os.path.getsize(filepath)]
    )
    db.commit()
    
    return jsonify({'success': True, 'id': cursor.lastrowid})

@app.route('/api/money/send', methods=['POST'])
def send_money():
    """Send money (mock implementation)"""
    user_id = 1
    data = request.json
    
    db = get_db()
    cursor = db.execute(
        'INSERT INTO transactions (user_id, recipient_worldmail, amount, currency, status) VALUES (?, ?, ?, ?, ?)',
        [user_id, data.get('recipient'), data.get('amount'), data.get('currency', 'USD'), 'completed']
    )
    db.commit()
    
    return jsonify({
        'success': True,
        'transaction_id': cursor.lastrowid,
        'message': f"Sent ${data.get('amount')} to {data.get('recipient')}"
    })

@app.route('/api/ai/query', methods=['POST'])
def ai_query():
    """AI assistant endpoint - rule-based for now"""
    data = request.json
    query = data.get('query', '').lower()
    
    # Simple rule-based responses
    if 'hello' in query or 'hi' in query:
        response = "Hello! I'm your WorldOS assistant. How can I help you today?"
    elif 'task' in query:
        response = "You can create tasks, view pending tasks, or mark them complete. Try saying 'show my tasks'."
    elif 'message' in query or 'mail' in query:
        response = "You can check your messages in the inbox. New messages will appear in your Today Feed."
    elif 'script' in query or 'simplescript' in query:
        response = "SimpleScript lets you automate tasks! Try the example scripts in the editor below."
    elif 'help' in query:
        response = "I can help you with messages, tasks, files, and SimpleScript automation. What would you like to do?"
    else:
        response = "I'm here to help! You can ask me about messages, tasks, files, or SimpleScript automation."
    
    return jsonify({
        'response': response,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/simple-script/run', methods=['POST'])
def run_simple_script():
    """
    Run a SimpleScript program in a sandboxed environment.
    
    Sandboxing approach:
    1. Time limit: 1 second max execution (enforced via timeout)
    2. Step limit: 1000 max operations (prevents infinite loops)
    3. No file system access (except through controlled APIs)
    4. No network access (except through whitelisted gateway)
    5. Limited memory (Python subprocess with resource limits)
    
    For production: Run in Docker container with:
    - CPU limits (--cpus=0.5)
    - Memory limits (--memory=128m)
    - No network (--network=none, except gateway)
    - Read-only filesystem (--read-only)
    """
    data = request.json
    script_code = data.get('code', '')
    
    if not script_code:
        return jsonify({'error': 'No script code provided'}), 400
    
    # Initialize runtime with database context
    runtime = SimpleScriptRuntime(
        max_steps=1000,
        timeout_seconds=1.0,
        db_connection=get_db()
    )
    
    try:
        # Execute script
        output = runtime.execute(script_code)
        
        return jsonify({
            'success': True,
            'output': output,
            'steps_executed': runtime.steps_executed
        })
    except TimeoutError:
        return jsonify({
            'success': False,
            'error': 'Script execution timed out (max 1 second)'
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/simple-script/save', methods=['POST'])
def save_simple_script():
    """Save a SimpleScript program"""
    user_id = 1
    data = request.json
    
    db = get_db()
    cursor = db.execute(
        'INSERT INTO simple_scripts (user_id, script_name, script_code) VALUES (?, ?, ?)',
        [user_id, data.get('name'), data.get('code')]
    )
    db.commit()
    
    return jsonify({'success': True, 'id': cursor.lastrowid})

@app.route('/api/simple-script/list')
def list_simple_scripts():
    """List saved SimpleScript programs"""
    user_id = 1
    scripts = query_db('SELECT * FROM simple_scripts WHERE user_id = ? ORDER BY created_at DESC', [user_id])
    
    return jsonify([{
        'id': script['id'],
        'name': script['script_name'],
        'created_at': script['created_at'],
        'last_run': script['last_run']
    } for script in scripts])

if __name__ == '__main__':
    # Initialize database if it doesn't exist
    if not os.path.exists(app.config['DATABASE']):
        init_db()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
