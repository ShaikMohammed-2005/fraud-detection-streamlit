// WorldOS Frontend JavaScript

// Example scripts
const EXAMPLE_SCRIPTS = {
    hello_world: `# Simple Hello World
show "Hello from SimpleScript!"
show "Welcome to WorldOS"`,
    
    task_automation: `# Create daily tasks
show "Creating your daily tasks..."
task "Check messages"
task "Review pending items"
task "Plan tomorrow"
show "Tasks created successfully!"`,
    
    conditional_logic: `# Conditional example
let count = 5
show "Starting count:"
show count

if count > 3
    show "Count is greater than 3"
    task "Handle high count"
end

show "Done!"`
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadDashboard();
    loadMessages();
    loadTasks();
    loadFiles();
});

// Load dashboard data
async function loadDashboard() {
    try {
        const response = await fetch('/api/dashboard');
        const data = await response.json();
        
        document.getElementById('worldmail').textContent = data.worldmail;
        document.getElementById('message-count').textContent = data.counts.messages;
        document.getElementById('task-count').textContent = data.counts.tasks;
        document.getElementById('file-count').textContent = data.counts.files;
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

// Tab switching
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(tabName + '-tab').classList.add('active');
    event.target.classList.add('active');
    
    // Load data for tab
    if (tabName === 'inbox') loadMessages();
    if (tabName === 'tasks') loadTasks();
    if (tabName === 'files') loadFiles();
}

// AI Assistant
async function askAI() {
    const query = document.getElementById('ai-query').value;
    if (!query) return;
    
    const responseDiv = document.getElementById('ai-response');
    responseDiv.textContent = 'Thinking...';
    responseDiv.classList.add('visible');
    
    try {
        const response = await fetch('/api/ai/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });
        const data = await response.json();
        
        responseDiv.textContent = data.response;
    } catch (error) {
        responseDiv.textContent = 'Error: ' + error.message;
    }
}

// Messages
async function loadMessages() {
    const messagesList = document.getElementById('messages-list');
    messagesList.innerHTML = '<p class="loading">Loading messages...</p>';
    
    try {
        const response = await fetch('/api/messages');
        const messages = await response.json();
        
        if (messages.length === 0) {
            messagesList.innerHTML = '<p class="loading">No messages yet</p>';
            return;
        }
        
        messagesList.innerHTML = messages.map(msg => `
            <div class="message-item ${msg.is_read ? 'read' : ''}" onclick="markMessageRead(${msg.id})">
                <div class="message-header">
                    <span class="message-sender">${msg.sender}</span>
                    <span class="message-time">${new Date(msg.received_at).toLocaleString()}</span>
                </div>
                <div class="message-subject">${msg.subject || '(No subject)'}</div>
                <div class="message-body">${msg.body}</div>
            </div>
        `).join('');
    } catch (error) {
        messagesList.innerHTML = '<p class="loading">Error loading messages</p>';
    }
}

async function markMessageRead(messageId) {
    try {
        await fetch(`/api/messages/${messageId}/read`, { method: 'POST' });
        loadMessages();
        loadDashboard();
    } catch (error) {
        console.error('Error marking message read:', error);
    }
}

// Tasks
async function loadTasks() {
    const tasksList = document.getElementById('tasks-list');
    tasksList.innerHTML = '<p class="loading">Loading tasks...</p>';
    
    try {
        const response = await fetch('/api/tasks');
        const tasks = await response.json();
        
        if (tasks.length === 0) {
            tasksList.innerHTML = '<p class="loading">No tasks yet</p>';
            return;
        }
        
        tasksList.innerHTML = tasks.map(task => `
            <div class="task-item ${task.status === 'completed' ? 'completed' : ''}">
                <div class="task-info">
                    <div class="task-title">${task.title}</div>
                    ${task.description ? `<div class="task-desc">${task.description}</div>` : ''}
                </div>
                ${task.status === 'pending' ? 
                    `<button onclick="completeTask(${task.id})" class="btn btn-success">Complete</button>` : 
                    '<span style="color: var(--success);">✓ Done</span>'}
            </div>
        `).join('');
    } catch (error) {
        tasksList.innerHTML = '<p class="loading">Error loading tasks</p>';
    }
}

async function createTask() {
    const title = document.getElementById('new-task-title').value;
    const description = document.getElementById('new-task-desc').value;
    
    if (!title) {
        alert('Please enter a task title');
        return;
    }
    
    try {
        await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description })
        });
        
        document.getElementById('new-task-title').value = '';
        document.getElementById('new-task-desc').value = '';
        loadTasks();
        loadDashboard();
    } catch (error) {
        alert('Error creating task: ' + error.message);
    }
}

async function completeTask(taskId) {
    try {
        await fetch(`/api/tasks/${taskId}/complete`, { method: 'POST' });
        loadTasks();
        loadDashboard();
    } catch (error) {
        alert('Error completing task: ' + error.message);
    }
}

// Files
async function loadFiles() {
    const filesList = document.getElementById('files-list');
    filesList.innerHTML = '<p class="loading">Loading files...</p>';
    
    try {
        const response = await fetch('/api/files');
        const files = await response.json();
        
        if (files.length === 0) {
            filesList.innerHTML = '<p class="loading">No files yet</p>';
            return;
        }
        
        filesList.innerHTML = files.map(file => `
            <div class="file-item">
                <div>
                    <div class="file-name">📄 ${file.filename}</div>
                    <div class="file-size">${formatFileSize(file.file_size)}</div>
                </div>
                <div class="file-time">${new Date(file.uploaded_at).toLocaleDateString()}</div>
            </div>
        `).join('');
    } catch (error) {
        filesList.innerHTML = '<p class="loading">Error loading files</p>';
    }
}

async function uploadFile() {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('Please select a file');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        await fetch('/api/files/upload', {
            method: 'POST',
            body: formData
        });
        
        fileInput.value = '';
        loadFiles();
        loadDashboard();
        alert('File uploaded successfully!');
    } catch (error) {
        alert('Error uploading file: ' + error.message);
    }
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

// Money
async function sendMoney() {
    const recipient = document.getElementById('recipient').value;
    const amount = document.getElementById('amount').value;
    
    if (!recipient || !amount) {
        alert('Please enter recipient and amount');
        return;
    }
    
    try {
        const response = await fetch('/api/money/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ recipient, amount: parseFloat(amount) })
        });
        const data = await response.json();
        
        const resultDiv = document.getElementById('money-result');
        resultDiv.textContent = data.message;
        resultDiv.classList.add('visible');
        resultDiv.style.background = '#d4edda';
        resultDiv.style.color = '#155724';
        
        document.getElementById('recipient').value = '';
        document.getElementById('amount').value = '';
    } catch (error) {
        const resultDiv = document.getElementById('money-result');
        resultDiv.textContent = 'Error: ' + error.message;
        resultDiv.classList.add('visible');
        resultDiv.style.background = '#f8d7da';
        resultDiv.style.color = '#721c24';
    }
}

// SimpleScript
function loadExample() {
    const select = document.getElementById('example-select');
    const example = select.value;
    
    if (example && EXAMPLE_SCRIPTS[example]) {
        document.getElementById('script-editor').value = EXAMPLE_SCRIPTS[example];
    }
}

async function runScript() {
    const code = document.getElementById('script-editor').value;
    
    if (!code.trim()) {
        alert('Please enter some code');
        return;
    }
    
    const outputDiv = document.getElementById('script-output');
    outputDiv.textContent = 'Running script...';
    outputDiv.classList.remove('error');
    outputDiv.classList.add('visible');
    
    try {
        const response = await fetch('/api/simple-script/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code })
        });
        const data = await response.json();
        
        if (data.success) {
            outputDiv.textContent = `Output:\n${data.output}\n\n(${data.steps_executed} steps executed)`;
            
            // Reload tasks if script created any
            loadTasks();
            loadDashboard();
        } else {
            outputDiv.textContent = `Error:\n${data.error}`;
            outputDiv.classList.add('error');
        }
    } catch (error) {
        outputDiv.textContent = `Error:\n${error.message}`;
        outputDiv.classList.add('error');
    }
}

function clearScript() {
    document.getElementById('script-editor').value = '';
    document.getElementById('script-output').classList.remove('visible');
    document.getElementById('example-select').value = '';
}

function showScriptHelp() {
    const help = `SimpleScript Syntax Guide:

Commands:
- show "text" - Display text
- let var = value - Create variable
- if condition ... end - Conditional
- repeat N times ... end - Loop
- task "title" - Create task
- save key value - Save data
- load key - Load data
- list_files - List your files
- call function - Call built-in function

Examples:
show "Hello!"
let x = 5
if x > 3
    show "x is big"
end
task "My task"`;
    
    alert(help);
}

// Allow Enter key in AI input
document.addEventListener('DOMContentLoaded', function() {
    const aiInput = document.getElementById('ai-query');
    if (aiInput) {
        aiInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                askAI();
            }
        });
    }
});
