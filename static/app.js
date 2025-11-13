// WorldOS Frontend JavaScript

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    loadUserProfile();
    loadFeed();
    loadMessages();
    loadTasks();
    loadFiles();
    setupTabSwitching();
});

// Tab Switching
function setupTabSwitching() {
    const tabs = document.querySelectorAll('.tab');
    const contents = document.querySelectorAll('.tab-content');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetTab = tab.dataset.tab;

            // Remove active class from all tabs and contents
            tabs.forEach(t => t.classList.remove('active'));
            contents.forEach(c => c.classList.remove('active'));

            // Add active class to clicked tab and corresponding content
            tab.classList.add('active');
            document.getElementById(targetTab).classList.add('active');
        });
    });
}

// Load User Profile
async function loadUserProfile() {
    try {
        const response = await fetch('/api/user/profile');
        const data = await response.json();
        document.getElementById('worldmail').textContent = `@${data.worldmail}`;
        document.getElementById('display-name').textContent = data.display_name;
    } catch (error) {
        console.error('Error loading profile:', error);
    }
}

// Load Today Feed
async function loadFeed() {
    try {
        const response = await fetch('/api/feed');
        const data = await response.json();
        document.getElementById('message-count').textContent = data.messages;
        document.getElementById('task-count').textContent = data.tasks;
        document.getElementById('file-count').textContent = data.files;
    } catch (error) {
        console.error('Error loading feed:', error);
    }
}

// Load Messages
async function loadMessages() {
    try {
        const response = await fetch('/api/messages');
        const messages = await response.json();
        const container = document.getElementById('messages-list');

        if (messages.length === 0) {
            container.innerHTML = '<p style="color: #7f8c8d;">No messages yet.</p>';
            return;
        }

        container.innerHTML = messages.map(msg => `
            <div class="message-item ${msg.read ? 'read' : ''}" onclick="markMessageRead(${msg.id})">
                <div class="message-sender">${msg.sender}</div>
                ${msg.subject ? `<div class="message-subject">${msg.subject}</div>` : ''}
                <div class="message-body">${msg.body}</div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading messages:', error);
    }
}

async function markMessageRead(messageId) {
    try {
        await fetch(`/api/messages/${messageId}/read`, { method: 'POST' });
        loadMessages();
        loadFeed();
    } catch (error) {
        console.error('Error marking message as read:', error);
    }
}

// Load Tasks
async function loadTasks() {
    try {
        const response = await fetch('/api/tasks');
        const tasks = await response.json();
        const container = document.getElementById('tasks-list');

        if (tasks.length === 0) {
            container.innerHTML = '<p style="color: #7f8c8d;">No tasks yet. Create your first task above!</p>';
            return;
        }

        container.innerHTML = tasks.map(task => `
            <div class="task-item ${task.completed ? 'completed' : ''}">
                <input type="checkbox" ${task.completed ? 'checked' : ''} onchange="toggleTask(${task.id})">
                <span>${task.title}</span>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading tasks:', error);
    }
}

async function createTask() {
    const title = document.getElementById('new-task-title').value;
    if (!title) {
        alert('Please enter a task title');
        return;
    }

    try {
        const response = await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title })
        });

        if (response.ok) {
            document.getElementById('new-task-title').value = '';
            loadTasks();
            loadFeed();
        }
    } catch (error) {
        console.error('Error creating task:', error);
    }
}

async function toggleTask(taskId) {
    try {
        await fetch(`/api/tasks/${taskId}/toggle`, { method: 'POST' });
        loadTasks();
        loadFeed();
    } catch (error) {
        console.error('Error toggling task:', error);
    }
}

// Load Files
async function loadFiles() {
    try {
        const response = await fetch('/api/files');
        const files = await response.json();
        const container = document.getElementById('files-list');

        if (files.length === 0) {
            container.innerHTML = '<p style="color: #7f8c8d;">No files uploaded yet.</p>';
            return;
        }

        container.innerHTML = files.map(file => `
            <div class="file-item">
                <span>${file.filename}</span>
                <span style="color: #7f8c8d;">${formatBytes(file.size_bytes)}</span>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading files:', error);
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
        const response = await fetch('/api/files/upload', {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            fileInput.value = '';
            loadFiles();
            loadFeed();
            alert('File uploaded successfully!');
        }
    } catch (error) {
        console.error('Error uploading file:', error);
        alert('Error uploading file');
    }
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Send Money
async function sendMoney() {
    const recipient = document.getElementById('recipient').value;
    const amount = document.getElementById('amount').value;

    if (!recipient || !amount) {
        alert('Please enter recipient and amount');
        return;
    }

    try {
        const response = await fetch('/api/transactions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ recipient, amount: parseFloat(amount) })
        });

        const data = await response.json();
        const resultDiv = document.getElementById('transaction-result');

        if (data.success) {
            resultDiv.className = 'success';
            resultDiv.textContent = data.message;
            document.getElementById('recipient').value = '';
            document.getElementById('amount').value = '';
        } else {
            resultDiv.className = 'error';
            resultDiv.textContent = 'Transaction failed';
        }
    } catch (error) {
        console.error('Error sending money:', error);
    }
}

// AI Assistant
async function askAI() {
    const input = document.getElementById('ai-query');
    const query = input.value;

    if (!query) return;

    const messagesDiv = document.getElementById('ai-messages');

    // Add user message
    const userMsg = document.createElement('div');
    userMsg.className = 'ai-message user';
    userMsg.textContent = query;
    messagesDiv.appendChild(userMsg);

    input.value = '';

    try {
        const response = await fetch('/api/ai/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });

        const data = await response.json();

        // Add assistant message
        const assistantMsg = document.createElement('div');
        assistantMsg.className = 'ai-message assistant';
        assistantMsg.textContent = data.response;
        messagesDiv.appendChild(assistantMsg);

        // Scroll to bottom
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    } catch (error) {
        console.error('Error asking AI:', error);
    }
}

// Allow Enter key for AI
document.addEventListener('DOMContentLoaded', () => {
    const aiInput = document.getElementById('ai-query');
    if (aiInput) {
        aiInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                askAI();
            }
        });
    }
});

// SimpleScript Functions
async function loadExample() {
    const select = document.getElementById('example-scripts');
    const exampleName = select.value;

    if (!exampleName) return;

    try {
        const response = await fetch('/api/simple-script/examples');
        const examples = await response.json();

        if (examples[exampleName]) {
            document.getElementById('script-editor').value = examples[exampleName];
        }
    } catch (error) {
        console.error('Error loading example:', error);
    }
}

async function runScript() {
    const code = document.getElementById('script-editor').value;

    if (!code) {
        alert('Please write some code first!');
        return;
    }

    const outputDiv = document.getElementById('script-output-text');
    outputDiv.textContent = 'Running script...';

    try {
        const response = await fetch('/api/simple-script/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code })
        });

        const result = await response.json();

        if (result.success) {
            outputDiv.textContent = result.output.length > 0
                ? result.output.join('\n')
                : '(Script completed with no output)';
            outputDiv.textContent += `\n\n[Executed in ${result.steps} steps]`;

            // Refresh tasks and files in case script created them
            loadTasks();
            loadFiles();
            loadFeed();
        } else {
            outputDiv.textContent = `ERROR: ${result.error}\n\nOutput before error:\n${result.output.join('\n')}`;
        }
    } catch (error) {
        outputDiv.textContent = `ERROR: ${error.message}`;
    }
}
