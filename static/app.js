/**
 * DOOM AI ASSISTANT — Frontend Application
 * Immersive Jarvis-style voice-to-voice interface
 * Features: Voice recording, particle system, draggable panels,
 *           waveform visualization, typing animations, micro-interactions
 */

// ============================================
// GLOBAL STATE
// ============================================
const state = {
    isRecording: false,
    isProcessing: false,
    isSpeaking: false,
    privacyMode: false,
    messageCount: 0,
    mediaRecorder: null,
    audioChunks: [],
    audioContext: null,
    analyser: null,
    micStream: null,
    particles: [],
    animationFrameId: null,
};

// ============================================
// DOM ELEMENTS
// ============================================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const els = {
    particleCanvas: $('#particleCanvas'),
    orbCanvas: $('#orbCanvas'),
    waveformCanvas: $('#waveformCanvas'),
    micButton: $('#micButton'),
    micHint: $('#micHint'),
    voiceOrb: $('#voiceOrb'),
    orbStatus: $('#orbStatus'),
    chatContainer: $('#chatContainer'),
    textInput: $('#textInput'),
    sendBtn: $('#sendBtn'),
    privacyToggle: $('#privacyToggle'),
    privacyOverlay: $('#privacyOverlay'),
    statusIndicator: $('#statusIndicator'),
    statusDot: $('.status-dot'),
    statusText: $('.status-text'),
    datetime: $('#datetime'),
    apiStatus: $('#apiStatus'),
    privacyStatus: $('#privacyStatus'),
    messageCount: $('#messageCount'),
    clearHistoryBtn: $('#clearHistoryBtn'),
    audioLevel: $('#audioLevel'),
    toastContainer: $('#toastContainer'),
    bootTime: $('#bootTime'),
    miniVisualizer: $('#miniVisualizer'),
};

// ============================================
// INITIALIZATION
// ============================================
document.addEventListener('DOMContentLoaded', () => {
    initDateTime();
    initParticles();
    initOrbVisualizer();
    initWaveform();
    initMiniVisualizer();
    initDraggablePanels();
    initPanelMinimize();
    initEventListeners();
    initBootSequence();
    checkHealth();
});

// ============================================
// BOOT SEQUENCE ANIMATION
// ============================================
function initBootSequence() {
    els.bootTime.textContent = getTimeString();

    // Typing animation for the boot message
    const typingEl = $('.typing-text');
    if (typingEl) {
        const text = typingEl.getAttribute('data-text');
        typingEl.textContent = '';
        const cursor = document.createElement('span');
        cursor.className = 'typing-cursor';
        typingEl.parentNode.appendChild(cursor);

        let i = 0;
        const typeInterval = setInterval(() => {
            if (i < text.length) {
                typingEl.textContent += text[i];
                i++;
                // Scroll chat to bottom
                els.chatContainer.scrollTop = els.chatContainer.scrollHeight;
            } else {
                clearInterval(typeInterval);
                setTimeout(() => cursor.remove(), 2000);
            }
        }, 30);
    }
}

// ============================================
// DATE/TIME DISPLAY
// ============================================
function initDateTime() {
    updateDateTime();
    setInterval(updateDateTime, 1000);
}

function updateDateTime() {
    const now = new Date();
    const date = now.toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: '2-digit'
    }).toUpperCase();
    const time = now.toLocaleTimeString('en-US', {
        hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false
    });
    els.datetime.textContent = `${date} — ${time}`;
}

function getTimeString() {
    return new Date().toLocaleTimeString('en-US', {
        hour: '2-digit', minute: '2-digit', hour12: false
    });
}

// ============================================
// PARTICLE SYSTEM
// ============================================
function initParticles() {
    const canvas = els.particleCanvas;
    const ctx = canvas.getContext('2d');

    function resize() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    resize();
    window.addEventListener('resize', resize);

    // Create particles
    for (let i = 0; i < 80; i++) {
        state.particles.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            vx: (Math.random() - 0.5) * 0.3,
            vy: (Math.random() - 0.5) * 0.3,
            size: Math.random() * 2 + 0.5,
            alpha: Math.random() * 0.4 + 0.1,
            pulse: Math.random() * Math.PI * 2,
        });
    }

    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        state.particles.forEach((p, i) => {
            p.x += p.vx;
            p.y += p.vy;
            p.pulse += 0.02;

            // Wrap around edges
            if (p.x < 0) p.x = canvas.width;
            if (p.x > canvas.width) p.x = 0;
            if (p.y < 0) p.y = canvas.height;
            if (p.y > canvas.height) p.y = 0;

            const currentAlpha = p.alpha * (0.5 + 0.5 * Math.sin(p.pulse));

            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(0, 255, 65, ${currentAlpha})`;
            ctx.fill();

            // Draw connections between nearby particles
            for (let j = i + 1; j < state.particles.length; j++) {
                const p2 = state.particles[j];
                const dist = Math.hypot(p.x - p2.x, p.y - p2.y);
                if (dist < 120) {
                    ctx.beginPath();
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(p2.x, p2.y);
                    ctx.strokeStyle = `rgba(0, 255, 65, ${0.05 * (1 - dist / 120)})`;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();
                }
            }
        });

        requestAnimationFrame(animate);
    }
    animate();
}

// ============================================
// ORB VISUALIZER (Center orb canvas)
// ============================================
function initOrbVisualizer() {
    const canvas = els.orbCanvas;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const cx = w / 2;
    const cy = h / 2;
    let phase = 0;

    function draw() {
        ctx.clearRect(0, 0, w, h);

        // Background circle
        const grad = ctx.createRadialGradient(cx, cy, 10, cx, cy, 90);
        grad.addColorStop(0, 'rgba(0, 255, 65, 0.15)');
        grad.addColorStop(0.5, 'rgba(0, 255, 65, 0.05)');
        grad.addColorStop(1, 'rgba(0, 255, 65, 0.01)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(cx, cy, 90, 0, Math.PI * 2);
        ctx.fill();

        // Animated wave rings
        const rings = state.isRecording ? 6 : 3;
        const intensity = state.isRecording ? 1.5 : (state.isSpeaking ? 1.2 : 0.6);

        for (let r = 0; r < rings; r++) {
            ctx.beginPath();
            const baseRadius = 25 + r * 12;
            for (let a = 0; a < Math.PI * 2; a += 0.05) {
                const wave = Math.sin(a * 4 + phase + r * 0.5) * (3 + r * 2) * intensity;
                const noise = Math.sin(a * 7 + phase * 1.5) * 1.5 * intensity;
                const radius = baseRadius + wave + noise;
                const x = cx + Math.cos(a) * radius;
                const y = cy + Math.sin(a) * radius;
                if (a === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.closePath();
            const alpha = (0.4 - r * 0.05) * intensity;
            ctx.strokeStyle = `rgba(0, 255, 65, ${Math.max(0.05, alpha)})`;
            ctx.lineWidth = state.isRecording ? 1.5 : 1;
            ctx.stroke();
        }

        // Center dot
        ctx.beginPath();
        ctx.arc(cx, cy, 4 + Math.sin(phase) * 2 * intensity, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(0, 255, 65, ${0.6 + 0.4 * Math.sin(phase)})`;
        ctx.fill();

        phase += state.isRecording ? 0.08 : (state.isSpeaking ? 0.06 : 0.02);
        requestAnimationFrame(draw);
    }
    draw();
}

// ============================================
// WAVEFORM VISUALIZATION
// ============================================
function initWaveform() {
    const canvas = els.waveformCanvas;
    canvas.width = 400;
    canvas.height = 60;
    const ctx = canvas.getContext('2d');
    let wavePhase = 0;

    function draw() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const cy = canvas.height / 2;

        ctx.beginPath();
        ctx.moveTo(0, cy);

        for (let x = 0; x < canvas.width; x++) {
            let y = cy;
            if (state.isRecording && state.analyser) {
                // Live mic data
                const dataArray = new Uint8Array(state.analyser.frequencyBinCount);
                state.analyser.getByteTimeDomainData(dataArray);
                const index = Math.floor((x / canvas.width) * dataArray.length);
                const v = (dataArray[index] / 128.0) - 1;
                y = cy + v * 25;
            } else {
                // Idle wave
                const amp = state.isSpeaking ? 8 : 3;
                y = cy + Math.sin(x * 0.03 + wavePhase) * amp
                       + Math.sin(x * 0.07 + wavePhase * 1.3) * (amp * 0.5);
            }
            ctx.lineTo(x, y);
        }

        const gradient = ctx.createLinearGradient(0, 0, canvas.width, 0);
        gradient.addColorStop(0, 'rgba(0, 255, 65, 0)');
        gradient.addColorStop(0.2, 'rgba(0, 255, 65, 0.6)');
        gradient.addColorStop(0.5, 'rgba(0, 255, 65, 0.9)');
        gradient.addColorStop(0.8, 'rgba(0, 255, 65, 0.6)');
        gradient.addColorStop(1, 'rgba(0, 255, 65, 0)');

        ctx.strokeStyle = gradient;
        ctx.lineWidth = state.isRecording ? 2.5 : 1.5;
        ctx.stroke();

        // Glow effect
        if (state.isRecording || state.isSpeaking) {
            ctx.shadowColor = 'rgba(0, 255, 65, 0.5)';
            ctx.shadowBlur = 10;
            ctx.stroke();
            ctx.shadowBlur = 0;
        }

        wavePhase += state.isRecording ? 0.12 : 0.03;
        requestAnimationFrame(draw);
    }
    draw();
}

// ============================================
// MINI VISUALIZER (Left panel)
// ============================================
function initMiniVisualizer() {
    const container = els.miniVisualizer;
    if (!container) return;
    for (let i = 0; i < 20; i++) {
        const bar = document.createElement('div');
        bar.style.cssText = `
            width: 3px;
            background: var(--green-primary);
            border-radius: 1px;
            transition: height 0.15s ease;
            opacity: 0.6;
        `;
        bar.style.height = '4px';
        container.appendChild(bar);
    }

    setInterval(() => {
        const bars = container.children;
        for (let i = 0; i < bars.length; i++) {
            const h = state.isRecording
                ? Math.random() * 30 + 5
                : (state.isSpeaking ? Math.random() * 20 + 3 : Math.random() * 8 + 2);
            bars[i].style.height = h + 'px';
            bars[i].style.opacity = state.isRecording ? '1' : '0.5';
        }
    }, 100);
}

// ============================================
// AUDIO LEVEL BARS (Bottom bar)
// ============================================
function updateAudioLevels() {
    const bars = els.audioLevel.querySelectorAll('.level-bar');
    if (state.isRecording && state.analyser) {
        const dataArray = new Uint8Array(state.analyser.frequencyBinCount);
        state.analyser.getByteFrequencyData(dataArray);
        const step = Math.floor(dataArray.length / bars.length);
        bars.forEach((bar, i) => {
            const value = dataArray[i * step] / 255;
            bar.style.height = Math.max(4, value * 20) + 'px';
            bar.classList.toggle('active', value > 0.1);
        });
    } else {
        bars.forEach(bar => {
            bar.style.height = '4px';
            bar.classList.remove('active');
        });
    }

    if (state.isRecording) {
        requestAnimationFrame(updateAudioLevels);
    }
}

// ============================================
// DRAGGABLE PANELS
// ============================================
function initDraggablePanels() {
    $$('.draggable').forEach(panel => {
        const handle = panel.querySelector('.drag-handle');
        if (!handle) return;

        let isDragging = false;
        let startX, startY, origLeft, origTop;
        let hasMoved = false;

        handle.addEventListener('mousedown', (e) => {
            if (e.target.classList.contains('panel-minimize')) return;
            isDragging = true;
            hasMoved = false;

            const rect = panel.getBoundingClientRect();
            // Switch to absolute positioning on first drag
            if (panel.style.position !== 'absolute') {
                panel.style.position = 'absolute';
                panel.style.left = rect.left + 'px';
                panel.style.top = rect.top + 'px';
                panel.style.width = rect.width + 'px';
                panel.style.height = rect.height + 'px';
                panel.style.zIndex = '50';
            }

            startX = e.clientX;
            startY = e.clientY;
            origLeft = parseInt(panel.style.left);
            origTop = parseInt(panel.style.top);

            panel.classList.add('dragging');
            panel.style.transition = 'none';
            document.body.style.cursor = 'grabbing';
            e.preventDefault();
        });

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            hasMoved = true;
            const dx = e.clientX - startX;
            const dy = e.clientY - startY;

            let newLeft = origLeft + dx;
            let newTop = origTop + dy;

            // Keep within viewport bounds
            const pw = panel.offsetWidth;
            const ph = panel.offsetHeight;
            newLeft = Math.max(0, Math.min(window.innerWidth - pw, newLeft));
            newTop = Math.max(48, Math.min(window.innerHeight - 48 - ph, newTop));

            panel.style.left = newLeft + 'px';
            panel.style.top = newTop + 'px';
        });

        document.addEventListener('mouseup', () => {
            if (!isDragging) return;
            isDragging = false;
            panel.classList.remove('dragging');
            panel.style.transition = '';
            document.body.style.cursor = '';
        });
    });
}

// ============================================
// PANEL MINIMIZE
// ============================================
function initPanelMinimize() {
    $$('.panel-minimize').forEach(btn => {
        btn.addEventListener('click', () => {
            const panelId = btn.getAttribute('data-panel');
            const panel = document.getElementById(panelId);
            if (panel) {
                panel.classList.toggle('minimized');
                btn.textContent = panel.classList.contains('minimized') ? '+' : '—';
                // Micro-interaction: bounce
                btn.style.transform = 'scale(1.3)';
                setTimeout(() => btn.style.transform = '', 200);
            }
        });
    });
}

// ============================================
// EVENT LISTENERS
// ============================================
function initEventListeners() {
    // Mic button — click
    els.micButton.addEventListener('mousedown', startRecording);
    els.micButton.addEventListener('mouseup', stopRecording);
    els.micButton.addEventListener('mouseleave', () => {
        if (state.isRecording) stopRecording();
    });

    // Touch support
    els.micButton.addEventListener('touchstart', (e) => {
        e.preventDefault();
        startRecording();
    });
    els.micButton.addEventListener('touchend', (e) => {
        e.preventDefault();
        stopRecording();
    });

    // Spacebar push-to-talk
    document.addEventListener('keydown', (e) => {
        if (e.code === 'Space' && !e.repeat && document.activeElement !== els.textInput) {
            e.preventDefault();
            startRecording();
        }
    });
    document.addEventListener('keyup', (e) => {
        if (e.code === 'Space' && document.activeElement !== els.textInput) {
            e.preventDefault();
            stopRecording();
        }
    });

    // Text input — Enter to send
    els.textInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendTextMessage();
        }
    });

    // Send button
    els.sendBtn.addEventListener('click', sendTextMessage);

    // Privacy toggle
    els.privacyToggle.addEventListener('click', togglePrivacyMode);

    // Clear history
    els.clearHistoryBtn.addEventListener('click', clearHistory);

    // Window resize
    window.addEventListener('resize', () => {
        els.particleCanvas.width = window.innerWidth;
        els.particleCanvas.height = window.innerHeight;
    });
}

// ============================================
// VOICE RECORDING
// ============================================
async function startRecording() {
    if (state.isRecording || state.isProcessing) return;
    if (state.privacyMode) {
        showToast('Privacy Mode is active. Voice disabled.', 'warning');
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        state.micStream = stream;

        // Setup audio analysis
        state.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const source = state.audioContext.createMediaStreamSource(stream);
        state.analyser = state.audioContext.createAnalyser();
        state.analyser.fftSize = 256;
        source.connect(state.analyser);

        // Setup media recorder
        state.mediaRecorder = new MediaRecorder(stream, {
            mimeType: MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
                ? 'audio/webm;codecs=opus'
                : 'audio/webm'
        });
        state.audioChunks = [];

        state.mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) state.audioChunks.push(e.data);
        };

        state.mediaRecorder.onstop = () => {
            const audioBlob = new Blob(state.audioChunks, { type: 'audio/webm' });
            if (audioBlob.size > 100) {
                processVoiceInput(audioBlob);
            }
        };

        state.mediaRecorder.start();
        state.isRecording = true;

        // UI Updates
        els.micButton.classList.add('recording');
        els.voiceOrb.classList.add('active');
        els.orbStatus.textContent = 'LISTENING';
        els.orbStatus.className = 'orb-status listening';
        els.waveformCanvas.classList.add('active');
        setStatus('LISTENING', 'processing');
        els.micHint.style.opacity = '0';

        updateAudioLevels();

    } catch (err) {
        console.error('Mic access error:', err);
        showToast('Microphone access denied. Please allow mic permissions.', 'error');
    }
}

function stopRecording() {
    if (!state.isRecording) return;
    state.isRecording = false;

    if (state.mediaRecorder && state.mediaRecorder.state !== 'inactive') {
        state.mediaRecorder.stop();
    }

    // Stop mic stream
    if (state.micStream) {
        state.micStream.getTracks().forEach(t => t.stop());
        state.micStream = null;
    }

    // Close audio context
    if (state.audioContext) {
        state.audioContext.close();
        state.audioContext = null;
        state.analyser = null;
    }

    // UI Updates
    els.micButton.classList.remove('recording');
    els.voiceOrb.classList.remove('active');
    els.waveformCanvas.classList.remove('active');
    els.micHint.style.opacity = '';
}

// ============================================
// PROCESS VOICE INPUT (Full pipeline)
// ============================================
async function processVoiceInput(audioBlob) {
    setProcessingState(true);

    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            body: formData,
        });

        const data = await response.json();

        if (!data.success) {
            showToast(data.error || 'An error occurred.', 'error');
            addMessage('DOOM', data.error || 'I encountered an error processing your request.', 'ai');
            setProcessingState(false);
            return;
        }

        // Show user message
        if (data.user_text) {
            addMessage('YOU', data.user_text, 'user');
        }

        // Show warnings
        if (data.warnings && data.warnings.length > 0) {
            data.warnings.forEach(w => {
                addMessage('SECURITY', w, 'warning');
                showToast(w, 'warning');
            });
        }

        // Show AI response
        if (data.ai_response) {
            addMessage('DOOM', data.ai_response, 'ai', true);
        }

        // Play TTS audio
        if (data.audio_base64) {
            await playAudio(data.audio_base64);
        }

        state.messageCount += 2;
        els.messageCount.textContent = state.messageCount;

    } catch (err) {
        console.error('Chat error:', err);
        showToast('Connection error. Is the server running?', 'error');
        addMessage('DOOM', 'Communication link interrupted. Please check the connection.', 'ai');
    }

    setProcessingState(false);
}

// ============================================
// SEND TEXT MESSAGE
// ============================================
async function sendTextMessage() {
    const msg = els.textInput.value.trim();
    if (!msg || state.isProcessing) return;

    if (state.privacyMode) {
        showToast('Privacy Mode is active. Messaging disabled.', 'warning');
        return;
    }

    els.textInput.value = '';
    addMessage('YOU', msg, 'user');
    setProcessingState(true);

    try {
        const response = await fetch('/api/text-chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: msg }),
        });

        const data = await response.json();

        if (!data.success) {
            showToast(data.error || 'Error occurred.', 'error');
            addMessage('DOOM', data.error || 'Processing error.', 'ai');
            setProcessingState(false);
            return;
        }

        if (data.warnings && data.warnings.length > 0) {
            data.warnings.forEach(w => {
                addMessage('SECURITY', w, 'warning');
                showToast(w, 'warning');
            });
        }

        if (data.ai_response) {
            addMessage('DOOM', data.ai_response, 'ai', true);
        }

        if (data.audio_base64) {
            await playAudio(data.audio_base64);
        }

        state.messageCount += 2;
        els.messageCount.textContent = state.messageCount;

    } catch (err) {
        console.error('Text chat error:', err);
        showToast('Connection error.', 'error');
        addMessage('DOOM', 'Communication interrupted.', 'ai');
    }

    setProcessingState(false);
}

// ============================================
// PLAY TTS AUDIO
// ============================================
async function playAudio(base64Audio) {
    return new Promise((resolve) => {
        try {
            state.isSpeaking = true;
            els.voiceOrb.classList.add('active');
            els.orbStatus.textContent = 'SPEAKING';
            els.orbStatus.className = 'orb-status speaking';
            setStatus('SPEAKING', 'processing');

            const audioData = atob(base64Audio);
            const arrayBuffer = new ArrayBuffer(audioData.length);
            const view = new Uint8Array(arrayBuffer);
            for (let i = 0; i < audioData.length; i++) {
                view[i] = audioData.charCodeAt(i);
            }

            const audioBlob = new Blob([arrayBuffer], { type: 'audio/wav' });
            const audioUrl = URL.createObjectURL(audioBlob);
            const audio = new Audio(audioUrl);

            audio.onended = () => {
                state.isSpeaking = false;
                els.voiceOrb.classList.remove('active');
                els.orbStatus.textContent = 'READY';
                els.orbStatus.className = 'orb-status';
                setStatus('SYSTEMS ONLINE', '');
                URL.revokeObjectURL(audioUrl);
                resolve();
            };

            audio.onerror = () => {
                state.isSpeaking = false;
                els.voiceOrb.classList.remove('active');
                els.orbStatus.textContent = 'READY';
                els.orbStatus.className = 'orb-status';
                setStatus('SYSTEMS ONLINE', '');
                URL.revokeObjectURL(audioUrl);
                resolve();
            };

            audio.play().catch(() => resolve());
        } catch (e) {
            state.isSpeaking = false;
            resolve();
        }
    });
}

// ============================================
// CHAT MESSAGES
// ============================================
function addMessage(sender, text, type = 'ai', withTyping = false) {
    const msgEl = document.createElement('div');
    const typeClass = type === 'user' ? 'user-message'
        : type === 'warning' ? 'warning-message'
        : 'ai-message';
    msgEl.className = `chat-message ${typeClass}`;

    const time = getTimeString();
    msgEl.innerHTML = `
        <div class="message-header">
            <span class="msg-sender">${sender}</span>
            <span class="msg-time">${time}</span>
        </div>
        <div class="message-body"><span class="msg-text"></span></div>
    `;

    els.chatContainer.appendChild(msgEl);

    const textSpan = msgEl.querySelector('.msg-text');

    if (withTyping && type === 'ai') {
        // Typing animation
        const cursor = document.createElement('span');
        cursor.className = 'typing-cursor';
        textSpan.parentNode.appendChild(cursor);

        let i = 0;
        const interval = setInterval(() => {
            if (i < text.length) {
                textSpan.textContent += text[i];
                i++;
                els.chatContainer.scrollTop = els.chatContainer.scrollHeight;
            } else {
                clearInterval(interval);
                setTimeout(() => cursor.remove(), 1500);
            }
        }, 20);
    } else {
        textSpan.textContent = text;
    }

    // Smooth scroll
    els.chatContainer.scrollTo({
        top: els.chatContainer.scrollHeight,
        behavior: 'smooth',
    });

    // Haptic-like micro-interaction: brief flash on the chat panel border
    const panel = els.chatContainer.closest('.hud-panel');
    if (panel) {
        panel.style.borderColor = type === 'warning'
            ? 'rgba(255, 170, 0, 0.5)'
            : 'rgba(0, 255, 65, 0.5)';
        setTimeout(() => panel.style.borderColor = '', 400);
    }
}

// ============================================
// UI STATE MANAGEMENT
// ============================================
function setProcessingState(processing) {
    state.isProcessing = processing;
    if (processing) {
        els.voiceOrb.classList.add('processing');
        els.orbStatus.textContent = 'PROCESSING';
        els.orbStatus.className = 'orb-status processing';
        setStatus('PROCESSING', 'processing');
        els.micButton.style.pointerEvents = 'none';
        els.sendBtn.style.pointerEvents = 'none';
    } else {
        els.voiceOrb.classList.remove('processing');
        els.orbStatus.textContent = 'READY';
        els.orbStatus.className = 'orb-status';
        setStatus('SYSTEMS ONLINE', '');
        els.micButton.style.pointerEvents = '';
        els.sendBtn.style.pointerEvents = '';
    }
}

function setStatus(text, dotClass) {
    els.statusText.textContent = text;
    els.statusDot.className = 'status-dot' + (dotClass ? ' ' + dotClass : '');
}

// ============================================
// PRIVACY MODE
// ============================================
async function togglePrivacyMode() {
    const newState = !state.privacyMode;

    try {
        const res = await fetch('/api/privacy-mode', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled: newState }),
        });
        const data = await res.json();

        state.privacyMode = data.privacy_mode;
        els.privacyToggle.classList.toggle('active', state.privacyMode);
        els.privacyOverlay.classList.toggle('active', state.privacyMode);
        els.privacyStatus.textContent = state.privacyMode ? 'ON' : 'OFF';
        els.privacyStatus.style.color = state.privacyMode
            ? 'var(--green-bright)' : 'var(--green-primary)';

        showToast(data.message, state.privacyMode ? 'warning' : '');

        if (state.privacyMode) {
            addMessage('SECURITY', 'Privacy Mode activated. All external connections are now blocked.', 'warning');
        } else {
            addMessage('DOOM', 'Privacy Mode deactivated. All systems are back online, Sir.', 'ai');
        }

    } catch (err) {
        showToast('Failed to toggle privacy mode.', 'error');
    }
}

// ============================================
// CLEAR HISTORY
// ============================================
async function clearHistory() {
    try {
        await fetch('/api/clear-history', { method: 'POST' });
        state.messageCount = 0;
        els.messageCount.textContent = '0';

        // Clear chat UI with animation
        const messages = els.chatContainer.querySelectorAll('.chat-message');
        messages.forEach((msg, i) => {
            setTimeout(() => {
                msg.style.opacity = '0';
                msg.style.transform = 'translateX(-30px)';
                setTimeout(() => msg.remove(), 300);
            }, i * 50);
        });

        setTimeout(() => {
            addMessage('DOOM', 'Memory cleared. Starting fresh, Sir.', 'ai', true);
        }, messages.length * 50 + 400);

        showToast('Conversation history cleared.');

        // Button micro-interaction
        els.clearHistoryBtn.style.transform = 'rotate(360deg)';
        setTimeout(() => els.clearHistoryBtn.style.transform = '', 500);

    } catch (err) {
        showToast('Failed to clear history.', 'error');
    }
}

// ============================================
// TOAST NOTIFICATIONS
// ============================================
function showToast(message, type = '') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    els.toastContainer.appendChild(toast);

    // Click to dismiss
    toast.addEventListener('click', () => {
        toast.style.animation = 'toastOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    });

    // Auto dismiss
    setTimeout(() => {
        if (toast.parentNode) {
            toast.style.animation = 'toastOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }
    }, 5000);
}

// ============================================
// HEALTH CHECK
// ============================================
async function checkHealth() {
    try {
        const res = await fetch('/api/health');
        const data = await res.json();

        if (data.api_keys_configured) {
            els.apiStatus.textContent = 'CONNECTED';
            els.apiStatus.style.color = 'var(--green-bright)';
        } else {
            els.apiStatus.textContent = 'KEYS MISSING';
            els.apiStatus.style.color = 'var(--warning)';
            showToast(
                `Missing API keys: ${data.missing_keys.join(', ')}. Add them to .env file.`,
                'warning'
            );
        }
    } catch (err) {
        els.apiStatus.textContent = 'OFFLINE';
        els.apiStatus.style.color = 'var(--danger)';
        setStatus('OFFLINE', 'error');
    }
}
