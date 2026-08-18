// API Client Wrapper for Ngan Video Platform REST API
const API = {
    async request(endpoint, options = {}) {
        const token = localStorage.getItem('ngan_token');
        const headers = {
            'Content-Type': 'application/json',
            ...(options.headers || {})
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            ...options,
            headers
        };

        const response = await fetch(endpoint, config);
        if (response.status === 401) {
            localStorage.removeItem('ngan_token');
            localStorage.removeItem('ngan_user');
            if (!window.location.pathname.endsWith('/') && !window.location.pathname.endsWith('index.html')) {
                window.location.href = '/';
            }
        }

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'API Request failed');
        }
        return data;
    },

    // Auth
    login(username, password) {
        return this.request('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
    },

    // KHÔNG CÓ register() — bỏ ngày 01/08/2026 cho khớp bản web chính.
    // Tài khoản chỉ do quản trị viên tạo kèm gói bản quyền.

    // Điểm danh giữ suất "1 tài khoản = 1 luồng" (giống /api/auth/heartbeat
    // của bản web). Trả 409 khi máy khác đã đăng nhập -> phải thoát.
    heartbeat() {
        return this.request('/api/auth/heartbeat', {
            method: 'POST',
            body: JSON.stringify({
                session_token: localStorage.getItem('ngan_session') || ''
            })
        });
    },

    logout() {
        return this.request('/api/auth/logout', {
            method: 'POST',
            body: JSON.stringify({
                session_token: localStorage.getItem('ngan_session') || ''
            })
        });
    },

    // Nội dung giới thiệu + bảng giá trong một lần gọi.
    siteContent() {
        return this.request('/api/site/content');
    },

    health() {
        return this.request('/api/health');
    },

    linkTelegram(username, password, telegram_id, chat_id) {
        return this.request('/api/auth/telegram-link', {
            method: 'POST',
            body: JSON.stringify({ username, password, telegram_id, chat_id })
        });
    },

    // Tasks
    getTasks() {
        return this.request('/api/tasks');
    },

    createDownloadTask(url, quality = 'best', sub_mode = 'hard', want_translate = true) {
        return this.request('/api/tasks/download', {
            method: 'POST',
            body: JSON.stringify({ url, quality, sub_mode, want_translate })
        });
    },

    createPipelineTask(keyword_or_url, humanize_preset = 'youtube', target_lang = 'vi') {
        return this.request('/api/tasks/pipeline', {
            method: 'POST',
            body: JSON.stringify({ keyword: keyword_or_url, humanize_preset, target_lang })
        });
    },

    createHumanizeTask(file_path, preset = 'youtube') {
        return this.request('/api/tasks/humanize', {
            method: 'POST',
            body: JSON.stringify({ file_path, preset })
        });
    },

    getTaskStatus(taskId) {
        return this.request(`/api/tasks/${taskId}/status`);
    },

    // Settings
    getSettings() {
        return this.request('/api/settings');
    },

    updateSettings(settingsData) {
        return this.request('/api/settings', {
            method: 'PUT',
            body: JSON.stringify(settingsData)
        });
    }
};
