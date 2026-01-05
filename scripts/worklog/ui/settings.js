/**
 * settings.js - Settings UI JavaScript
 * Handles interaction between the HTML UI and Python backend via pywebview
 */

// Current settings state
let currentSettings = {};
let excludeApps = [];

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Wait for pywebview API to be ready
    if (window.pywebview) {
        window.pywebview.api ? loadSettings() : waitForApi();
    } else {
        window.addEventListener('pywebviewready', loadSettings);
    }
});

/**
 * Wait for pywebview API to be available
 */
function waitForApi() {
    const checkApi = setInterval(() => {
        if (window.pywebview && window.pywebview.api) {
            clearInterval(checkApi);
            loadSettings();
        }
    }, 100);

    // Timeout after 5 seconds
    setTimeout(() => {
        clearInterval(checkApi);
        if (!window.pywebview || !window.pywebview.api) {
            showError('APIの初期化がタイムアウトしました');
        }
    }, 5000);
}

/**
 * Load settings from Python backend
 */
async function loadSettings() {
    try {
        const settings = await pywebview.api.get_settings();
        currentSettings = settings;
        populateForm(settings);
    } catch (error) {
        console.error('Failed to load settings:', error);
        showError('設定の読み込みに失敗しました');
    }
}

/**
 * Populate form with settings values
 */
function populateForm(settings) {
    // Capture settings
    document.getElementById('capture-interval').value = settings.capture?.interval_seconds || 60;
    document.getElementById('day-boundary').value = settings.capture?.day_boundary_hour || 3;
    document.getElementById('screenshot-retention').value = settings.capture?.screenshot_retention_days || 3;

    // Path settings - combine vault and dir for backwards compatibility
    const vault = settings.paths?.obsidian_vault || '';
    const dir = settings.paths?.obsidian_report_dir || '';
    const reportPath = settings.paths?.report_save_path || (vault && dir ? `${vault}/${dir}` : '');
    document.getElementById('report-save-path').value = reportPath;

    // Exclude apps
    excludeApps = settings.capture?.exclude_apps || [];
    renderExcludeAppsList();

    // Report prompt
    document.getElementById('report-prompt').value = settings.report?.prompt_template || '';
}

/**
 * Render the exclude apps list
 */
function renderExcludeAppsList() {
    const list = document.getElementById('exclude-apps-list');
    list.innerHTML = '';

    excludeApps.forEach((app, index) => {
        const li = document.createElement('li');
        li.innerHTML = `
            <span>${escapeHtml(app)}</span>
            <button class="delete-btn" onclick="removeExcludeApp(${index})">×</button>
        `;
        list.appendChild(li);
    });
}

/**
 * Add an app to the exclude list
 */
function addExcludeApp() {
    const input = document.getElementById('new-exclude-app');
    const appName = input.value.trim();

    if (appName && !excludeApps.includes(appName)) {
        excludeApps.push(appName);
        renderExcludeAppsList();
        input.value = '';
    }
}

/**
 * Remove an app from the exclude list
 */
function removeExcludeApp(index) {
    excludeApps.splice(index, 1);
    renderExcludeAppsList();
}

/**
 * Select a folder using native dialog
 */
async function selectFolder(inputId) {
    try {
        const path = await pywebview.api.select_folder();
        if (path) {
            document.getElementById(inputId).value = path;
        }
    } catch (error) {
        console.error('Failed to select folder:', error);
    }
}

/**
 * Save settings to Python backend
 */
async function saveSettings() {
    const settings = {
        capture: {
            interval_seconds: parseInt(document.getElementById('capture-interval').value) || 60,
            day_boundary_hour: parseInt(document.getElementById('day-boundary').value) || 3,
            screenshot_retention_days: parseInt(document.getElementById('screenshot-retention').value) || 3,
            exclude_apps: excludeApps
        },
        paths: {
            report_save_path: document.getElementById('report-save-path').value
        },
        report: {
            prompt_template: document.getElementById('report-prompt').value
        }
    };

    try {
        const success = await pywebview.api.save_settings(settings);
        if (success) {
            await pywebview.api.close_window();
        } else {
            showError('設定の保存に失敗しました');
        }
    } catch (error) {
        console.error('Failed to save settings:', error);
        showError('設定の保存に失敗しました');
    }
}

/**
 * Reset settings to defaults
 */
async function resetToDefaults() {
    if (confirm('設定をデフォルト値に戻しますか？')) {
        try {
            const defaults = await pywebview.api.get_default_settings();
            populateForm(defaults);
        } catch (error) {
            console.error('Failed to get defaults:', error);
        }
    }
}

/**
 * Cancel and close window
 */
async function cancel() {
    await pywebview.api.close_window();
}

/**
 * Show error message
 */
function showError(message) {
    alert(message);
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Handle Enter key in exclude apps input
document.getElementById('new-exclude-app')?.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        addExcludeApp();
    }
});
