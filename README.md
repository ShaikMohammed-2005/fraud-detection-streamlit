# WorldOS - Your Private Life OS

WorldOS is an all-in-one private life operating system that helps you manage messages, tasks, files, money, and automation through SimpleScript.

## Features

- **WorldMail**: Your unique identity across the platform
- **Today Feed**: Quick overview of messages, tasks, and files
- **AI Assistant**: Rule-based assistant (ready for LLM upgrade)
- **Inbox**: Manage messages from other users
- **Tasks**: Create and track your to-dos
- **Files**: Upload and manage your documents
- **Money**: Send money to other WorldMail addresses (mock)
- **SimpleScript**: Automate your workflows with a simple scripting language

## Quick Start

### Prerequisites

- Python 3.8+
- pip

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize the database:
```bash
python -c "from app import init_db; init_db()"
```

3. Run the application:
```bash
python app.py
```

4. Open your browser to: http://localhost:5000

## SimpleScript

SimpleScript is a minimal scripting language for automating WorldOS tasks.

### Supported Commands

- `show "text"` - Display text
- `let var = value` - Create variable
- `if condition ... end` - Conditional execution
- `repeat N times ... end` - Loop N times
- `task "title"` - Create a task
- `save key value` - Save to storage
- `load key` - Load from storage
- `list_files` - List your files
- `call function` - Call built-in function (get_time, count_tasks)
- `http_get url` - HTTP GET request (whitelisted domains only)

### Example Scripts

**Hello World:**
```
show "Hello from SimpleScript!"
show "Welcome to WorldOS"
```

**Task Automation:**
```
show "Creating your daily tasks..."
task "Check messages"
task "Review pending items"
task "Plan tomorrow"
show "Tasks created successfully!"
```

**Conditional Logic:**
```
let count = 5
if count > 3
    show "Count is greater than 3"
    task "Handle high count"
end
```

## Security & Sandboxing

SimpleScript runs in a sandboxed environment with:

- **Time limit**: 1 second max execution
- **Step limit**: 1000 max operations
- **No file system access** (except through controlled APIs)
- **Whitelisted HTTP domains** only
- **No arbitrary code execution**

### Production Sandboxing

For production, run SimpleScript in Docker containers:

```bash
docker run --cpus=0.5 --memory=128m --network=none --read-only \
  -v /path/to/gateway:/gateway:ro \
  worldos-script-runner python run_script.py
```

See `docker-compose.yml` for full setup.

## Upgrading AI Assistant to Real LLM

Replace the rule-based AI in `app.py` with OpenAI:

```python
import openai

openai.api_key = 'your-api-key'

@app.route('/api/ai/query', methods=['POST'])
def ai_query():
    data = request.json
    query = data.get('query', '')
    
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You are a helpful WorldOS assistant."},
            {"role": "user", "content": query}
        ]
    )
    
    return jsonify({
        'response': response.choices[0].message.content,
        'timestamp': datetime.now().isoformat()
    })
```

Add to `requirements.txt`:
```
openai==1.3.0
```

## Project Structure

```
worldos/
├── app.py                          # Main Flask application
├── schema.sql                      # Database schema
├── requirements.txt                # Python dependencies
├── services/
│   └── simple_script_runtime.py   # SimpleScript interpreter
├── templates/
│   └── index.html                 # Main UI
├── static/
│   ├── style.css                  # Styles
│   └── app.js                     # Frontend JavaScript
├── tests/
│   └── test_simple_script.py      # Unit tests
├── docs/
│   ├── vision.md                  # Vision document
│   └── roadmap.md                 # Development roadmap
└── uploads/                        # File uploads directory
```

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Database Reset

```bash
rm worldos.db
python -c "from app import init_db; init_db()"
```

## Deployment

See `docker-compose.yml` for local multi-service deployment.

For production:
1. Migrate to PostgreSQL
2. Use S3 for file storage
3. Enable HTTPS
4. Set up custom domain
5. Configure environment variables

## License

MIT License - See LICENSE file

## Contributing

See docs/roadmap.md for contribution opportunities.
