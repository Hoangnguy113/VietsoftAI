// Main Application Controller for Web Dashboard
let wsClient = null;
let currentTasks = {};

document.addEventListener('DOMContentLoaded', () => {
    // Check auth
    const token = localStorage.getItem('ngan_token');
    const userStr = localStorage.getItem('ngan_user');

    if (!token) {
        window.location.href = '/';
        return;
    }

    if (userStr) {
        try {
            const user = JSON.parse(userStr);
            document.getElementById('user-display').innerText = `👤 ${user.display_name || user.username}`;
        } catch (e) {}
    }

    // Init WebSocket
    wsClient = new ProgressWebSocket((data) => {
        handleWebSocketMessage(data);
    });
    wsClient.connect();

    // Initial load
    loadExecutionMode();
    loadTasks();
    loadSettings();
});

let currentExecutionMode = 'auto';

async function loadExecutionMode() {
    try {
        const res = await API.request('/api/execution-mode');
        if (res && res.mode) {
            currentExecutionMode = res.mode;
            updateModeButtonUI();
        }
    } catch (err) {}
}

async function toggleExecutionMode() {
    const newMode = currentExecutionMode === 'auto' ? 'manual' : 'auto';
    try {
        const res = await API.request('/api/execution-mode', {
            method: 'POST',
            body: JSON.stringify({ mode: newMode })
        });
        if (res && res.mode) {
            currentExecutionMode = res.mode;
            updateModeButtonUI();
            alert(`✅ Đã chuyển sang Chế độ: ${newMode === 'auto' ? '⚡ AUTO Tự Động Máy Chủ' : '🖐️ THỦ CÔNG Máy Cá Nhân'}`);
        }
    } catch (err) {
        alert(`❌ Lỗi chuyển chế độ: ${err.message}`);
    }
}

function updateModeButtonUI() {
    const btn = document.getElementById('mode-toggle-btn');
    if (btn) {
        if (currentExecutionMode === 'auto') {
            btn.innerText = '⚡ Chế độ: AUTO Tự Động';
            btn.style.background = '#0284c7';
        } else {
            btn.innerText = '🖐️ Chế độ: THỦ CÔNG Máy Cá Nhân';
            btn.style.background = '#d97706';
        }
    }
}

function switchSection(sectionName) {
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.section-panel').forEach(el => el.classList.add('hidden'));

    const activeNav = Array.from(document.querySelectorAll('.nav-item')).find(el => el.getAttribute('onclick')?.includes(sectionName));
    if (activeNav) activeNav.classList.add('active');

    const targetSec = document.getElementById(`section-${sectionName}`);
    if (targetSec) targetSec.classList.remove('hidden');

    if (sectionName === 'tasks') {
        loadTasks();
    }
}

function handleLogout() {
    localStorage.removeItem('ngan_token');
    localStorage.removeItem('ngan_user');
    window.location.href = '/';
}

async function loadTasks() {
    try {
        const tasks = await API.getTasks();
        const container = document.getElementById('tasks-list-container');
        
        if (!tasks || tasks.length === 0) {
            container.innerHTML = '<p style="color: var(--muted); font-size: 13px; text-align: center; padding: 20px;">Chưa có task nào được khởi tạo.</p>';
            return;
        }

        container.innerHTML = tasks.map(renderTaskItem).join('');
    } catch (err) {
        console.error('Failed to load tasks:', err);
    }
}

function renderTaskItem(t) {
    let badgeClass = 'badge-queued';
    if (t.status === 'processing') badgeClass = 'badge-processing';
    if (t.status === 'completed') badgeClass = 'badge-completed';
    if (t.status === 'failed') badgeClass = 'badge-failed';

    const pct = t.progress || 0;
    const stageText = t.stage || t.status;

    return `
        <div class="task-item" id="task-${t.id}">
            <div class="task-header">
                <span>Task #${t.id} [${t.type}]</span>
                <span class="badge ${badgeClass}">${t.status.toUpperCase()}</span>
            </div>
            <div style="font-size: 12px; color: var(--muted); margin-top: 6px;">
                ${stageText} (${pct}%)
            </div>
            <div class="progress-bar-bg">
                <div class="progress-bar-fill" style="width: ${pct}%;"></div>
            </div>
            ${t.output_path ? `
                <div style="margin-top: 10px; display: flex; gap: 8px; align-items: center;">
                    <a href="/api/tasks/${t.id}/download" class="btn btn-accent" style="padding: 4px 10px; font-size: 11px; text-decoration: none;" download>📥 Tải File Kết Quả</a>
                </div>
            ` : ''}
            ${t.input_data ? `
                <details style="margin-top: 10px; background: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 8px;">
                    <summary style="font-size: 11px; font-weight: 700; color: #a5b4fc; cursor: pointer;">👁️ Xem Nội Dung Bài Báo Gốc & Kịch Bản AI Dựng Phim</summary>
                    <div style="font-size: 11px; color: #cbd5e1; white-space: pre-wrap; margin-top: 8px; max-height: 220px; overflow-y: auto; background: #1e293b; padding: 8px; border-radius: 4px;">
                        ${typeof t.input_data === 'object' ? JSON.stringify(t.input_data, null, 2) : t.input_data}
                    </div>
                </details>
            ` : ''}
        </div>
    `;
}

function handleWebSocketMessage(data) {
    console.log('WS Event:', data);
    if (data.event === 'task_progress' || data.event === 'task_completed' || data.event === 'task_failed') {
        loadTasks();
    }
}

async function startArticleTask() {
    const input = document.getElementById('art-input').value.trim();
    const duration_minutes = parseInt(document.getElementById('art-duration')?.value || '3');
    const target_lang = document.getElementById('art-target-lang')?.value || 'vi';
    const rewrite_mode = document.getElementById('art-rewrite-mode')?.value || 'viral';
    const aspect_ratio = document.getElementById('art-aspect')?.value || '9:16';
    const voice = document.getElementById('art-voice')?.value || 'vi_female';
    const bgm_mood = document.getElementById('art-bgm')?.value || 'cinematic';
    const humanize_preset = document.getElementById('art-humanize')?.value || 'youtube';

    if (!input) {
        alert('Vui lòng dán URL bài báo hoặc nội dung văn bản!');
        return;
    }

    try {
        // Step 1: Check duplicate article before running
        const checkRes = await API.request('/api/tasks/article-to-video/check-duplicate', {
            method: 'POST',
            body: JSON.stringify({ article_input: input })
        });

        if (checkRes && checkRes.is_duplicate) {
            const userChoice = confirm(
                `⚠️ CẢNH BÁO BÀI BÁO TRÙNG LẶP!\n\n` +
                `Bài báo này đã được tạo video trước đây trong hệ thống (Task #${checkRes.existing_task_id}).\n\n` +
                `👉 Bạn có muốn tiếp tục viết lại kịch bản AI mới theo phong cách [${rewrite_mode.toUpperCase()}] với độ dài ${duration_minutes} phút không?`
            );
            if (!userChoice) {
                return;
            }
        }

        // Step 2: Submit Article Task
        const res = await API.request('/api/tasks/article-to-video', {
            method: 'POST',
            body: JSON.stringify({
                article_input: input,
                duration_minutes,
                target_lang,
                rewrite_mode,
                aspect_ratio,
                voice,
                bgm_mood,
                humanize_preset
            })
        });

        alert(`📰 Đã khởi tạo task tạo video bài báo VIP V5 #${res.task_id}!\n⏱️ Thời lượng target: ${duration_minutes} phút | Phong cách: ${rewrite_mode.toUpperCase()}`);
        document.getElementById('art-input').value = '';
        switchSection('tasks');
    } catch (err) {
        alert(`❌ Lỗi: ${err.message}`);
    }
}

async function startPipelineTask() {
    const kw = document.getElementById('pipe-keyword').value.trim();
    const preset = document.getElementById('pipe-preset').value;
    const lang = document.getElementById('pipe-lang').value;

    if (!kw) {
        alert('Vui lòng nhập từ khóa hoặc URL!');
        return;
    }

    try {
        const res = await API.createPipelineTask(kw, preset, lang);
        alert(`🚀 Đã khởi tạo task #${res.task_id}! Đang xử lý tự động...`);
        document.getElementById('pipe-keyword').value = '';
        switchSection('tasks');
    } catch (err) {
        alert(`❌ Lỗi: ${err.message}`);
    }
}

async function startDownloadTask() {
    const url = document.getElementById('dl-url').value.trim();
    const engine = document.getElementById('dl-engine')?.value || 'auto';
    const quality = document.getElementById('dl-quality').value;
    const sub_mode = document.getElementById('dl-sub-mode').value;

    if (!url) {
        alert('Vui lòng nhập URL!');
        return;
    }

    try {
        const res = await API.request('/api/tasks/download', {
            method: 'POST',
            body: JSON.stringify({
                url,
                quality,
                sub_mode,
                config: { engine }
            })
        });
        const engineLabel = engine === 'coccoc' ? 'Trình duyệt Cốc Cốc' : 'yt-dlp Engine';
        alert(`⬇️ Đã tạo task tải video #${res.task_id} qua [${engineLabel}]!`);
        document.getElementById('dl-url').value = '';
        switchSection('tasks');
    } catch (err) {
        alert(`❌ Lỗi: ${err.message}`);
    }
}

async function startHumanizeTask() {
    const path = document.getElementById('human-path').value.trim();
    const preset = document.getElementById('human-preset').value;

    if (!path) {
        alert('Vui lòng nhập đường dẫn file video!');
        return;
    }

    try {
        const res = await API.createHumanizeTask(path, preset);
        alert(`🎭 Đã tạo task Humanize #${res.task_id}!`);
        document.getElementById('human-path').value = '';
        switchSection('tasks');
    } catch (err) {
        alert(`❌ Lỗi: ${err.message}`);
    }
}

async function loadSettings() {
    try {
        const s = await API.getSettings();
        if (s) {
            document.getElementById('set-provider').value = s.provider || 'gemini';
            document.getElementById('set-gemini-key').value = s.gemini_api_key || s.api_key || '';
            document.getElementById('set-openai-key').value = s.openai_api_key || '';
            document.getElementById('set-claude-key').value = s.anthropic_api_key || '';
        }
    } catch (err) {}
}

async function saveSettings() {
    const data = {
        provider: document.getElementById('set-provider').value,
        gemini_api_key: document.getElementById('set-gemini-key').value.trim(),
        openai_api_key: document.getElementById('set-openai-key').value.trim(),
        anthropic_api_key: document.getElementById('set-claude-key').value.trim(),
    };

    const alertBox = document.getElementById('settings-alert');
    try {
        await API.updateSettings(data);
        alertBox.className = 'alert alert-success';
        alertBox.innerText = '✅ Đã lưu cài đặt thành công!';
        alertBox.classList.remove('hidden');
        setTimeout(() => alertBox.classList.add('hidden'), 3000);
    } catch (err) {
        alertBox.className = 'alert alert-error';
        alertBox.innerText = `❌ Lỗi lưu cài đặt: ${err.message}`;
        alertBox.classList.remove('hidden');
    }
}
