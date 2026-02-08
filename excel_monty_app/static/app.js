let websocket = null;
let currentFilename = null;

async function uploadFile() {
    const fileInput = document.getElementById('file-input');
    if (!fileInput.files.length) {
        alert("Please select a file first.");
        return;
    }

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Upload failed');
        }

        const data = await response.json();
        currentFilename = data.filename;

        document.getElementById('upload-section').style.display = 'none';
        document.getElementById('chat-section').style.display = 'block';

        // Connect WebSocket
        connectWebSocket(currentFilename);

    } catch (error) {
        console.error('Error:', error);
        alert('Error uploading file');
    }
}

function connectWebSocket(filename) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/run/${filename}`;

    websocket = new WebSocket(wsUrl);

    websocket.onopen = () => {
        addLog({type: 'log', content: 'Connected to analysis server.'});
    };

    websocket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        addLog(data);
    };

    websocket.onclose = () => {
        addLog({type: 'log', content: 'Connection closed.'});
    };

    websocket.onerror = (error) => {
        console.error('WebSocket Error:', error);
        addLog({type: 'error', content: 'Connection error.'});
    };
}

function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (message && websocket && websocket.readyState === WebSocket.OPEN) {
        addLog({type: 'user', content: `You: ${message}`});
        websocket.send(message);
        input.value = '';
    }
}

function addLog(data) {
    const logs = document.getElementById('logs');
    const div = document.createElement('div');
    div.className = `log-entry log-type-${data.type}`;

    if (data.type === 'code' || data.type === 'result') {
        div.textContent = data.content;
    } else {
        div.innerText = data.content;
    }

    logs.appendChild(div);
    logs.scrollTop = logs.scrollHeight;
}
