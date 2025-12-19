const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const statusSpan = document.getElementById('status');
const logsDiv = document.getElementById('logs');
const transcriptDiv = document.getElementById('transcript');

let ws;
let mediaRecorder;
let audioContext;
let processor;
let inputStream;

function log(msg) {
    const p = document.createElement('p');
    p.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
    logsDiv.prepend(p);
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/audio`;
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        statusSpan.textContent = "Connected";
        statusSpan.style.color = "green";
        log("WebSocket connected");
    };

    ws.onclose = () => {
        statusSpan.textContent = "Disconnected";
        statusSpan.style.color = "red";
        log("WebSocket disconnected - reconnecting in 2s...");
        // Auto-reconnect after 2 seconds
        setTimeout(connectWebSocket, 2000);
    };

    ws.onerror = (err) => {
        log("WebSocket error: " + err);
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.status === 'received') {
            // Keep alive feedback
        } else if (data.status === 'transcript') {
            const p = document.createElement('p');
            p.innerText = `> ${data.text}`;
            transcriptDiv.appendChild(p);
            transcriptDiv.scrollTop = transcriptDiv.scrollHeight;
            if (data.is_final) {
                log(`Transcript: ${data.text}`);
            }
        } else if (data.status === 'intent') {
            const preview = document.getElementById('actionPreview');
            preview.textContent = JSON.stringify(data.data, null, 2);
            log(`Intent detected: ${data.data.intent}`);

            // Enable confirm button if intent is valid (not unknown)
            if (data.data.intent !== 'unknown') {
                document.getElementById('confirmBtn').disabled = false;
                document.getElementById('rejectBtn').disabled = false;
            }

            if (data.metrics) {
                log(`⏱️ Latency: ASR=${data.metrics.asr_latency}s, LLM=${data.metrics.llm_latency}s, Total=${data.metrics.total_latency}s`);
                log(`💰 Tokens: ${JSON.stringify(data.metrics.tokens)}`);
            }
        } else if (data.status === 'execution_result') {
            log(`EXECUTION RESULT: ${data.result}`);
            const preview = document.getElementById('actionPreview');
            preview.textContent += `\n\nRESULT:\n${data.result}`;
            document.getElementById('confirmBtn').disabled = true;
            document.getElementById('rejectBtn').disabled = true;
        } else if (data.status === 'error') {
            log(`ERROR: ${data.message}`);
            if (data.metrics) {
                log(`⏱️ Latency: Total=${data.metrics.total_latency}s`);
            }
        }
    };
}

startBtn.onclick = async () => {
    try {
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            connectWebSocket();
            // Wait for connection
            await new Promise(r => setTimeout(r, 500));
        }

        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        inputStream = stream;

        audioContext = new AudioContext({ sampleRate: 16000 });
        const source = audioContext.createMediaStreamSource(stream);

        // Use ScriptProcessor for raw PCM access (worklet is better but this is simpler for MVP)
        // bufferSize 4096 is ~250ms at 16kHz
        processor = audioContext.createScriptProcessor(4096, 1, 1);

        source.connect(processor);
        processor.connect(audioContext.destination);

        processor.onaudioprocess = (e) => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                const inputData = e.inputBuffer.getChannelData(0);
                // Convert float32 to int16
                const buffer = new Int16Array(inputData.length);
                for (let i = 0; i < inputData.length; i++) {
                    let s = Math.max(-1, Math.min(1, inputData[i]));
                    buffer[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                }
                ws.send(buffer.buffer);
            }
        };

        startBtn.disabled = true;
        stopBtn.disabled = false;
        log("Microphone started");

    } catch (err) {
        log("Error accessing microphone: " + err);
    }
};

stopBtn.onclick = () => {
    if (processor) {
        processor.disconnect();
        processor = null;
    }
    if (audioContext) {
        audioContext.close();
        audioContext = null;
    }
    if (inputStream) {
        inputStream.getTracks().forEach(track => track.stop());
        inputStream = null;
    }
    startBtn.disabled = false;
    stopBtn.disabled = true;
    log("Microphone stopped");
};

// Initial connect
connectWebSocket();
