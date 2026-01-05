/**
 * settings.js - Settings UI JavaScript
 * Handles interaction between the HTML UI and Python backend via pywebview
 */

// Current settings state
let currentSettings = {};
let originalSettings = {};  // For change detection
let excludeApps = [];
let originalExcludeApps = [];

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Wait for pywebview API to be ready
    if (window.pywebview) {
        window.pywebview.api ? loadSettings() : waitForApi();
    } else {
        window.addEventListener('pywebviewready', loadSettings);
    }

    // Set up change listeners
    setupChangeListeners();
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
            showToast('APIの初期化がタイムアウトしました', 'error');
        }
    }, 5000);
}

/**
 * Set up change listeners for all form inputs
 */
function setupChangeListeners() {
    // Listen to all inputs, selects, textareas
    document.querySelectorAll('input, select, textarea').forEach(el => {
        el.addEventListener('input', checkForChanges);
        el.addEventListener('change', checkForChanges);
    });
}

/**
 * Check if settings have changed from original
 */
function checkForChanges() {
    const hasChanges = detectChanges();
    const saveBtn = document.getElementById('save-btn');
    saveBtn.disabled = !hasChanges;
}

/**
 * Detect if any settings have changed
 */
function detectChanges() {
    const currentValues = getCurrentFormValues();

    // Compare capture settings
    if (currentValues.interval !== originalSettings.capture?.interval_seconds) return true;
    if (currentValues.dayBoundary !== originalSettings.capture?.day_boundary_hour) return true;
    if (currentValues.retention !== originalSettings.capture?.screenshot_retention_days) return true;

    // Compare path settings
    if (currentValues.reportPath !== (originalSettings.paths?.report_save_path || '')) return true;

    // Compare report settings
    if (currentValues.prompt !== (originalSettings.report?.prompt_template || '')) return true;

    // Compare exclude apps
    if (JSON.stringify(excludeApps.sort()) !== JSON.stringify(originalExcludeApps.sort())) return true;

    return false;
}

/**
 * Get current form values
 */
function getCurrentFormValues() {
    return {
        interval: parseInt(document.getElementById('capture-interval').value) || 60,
        dayBoundary: parseInt(document.getElementById('day-boundary').value) || 3,
        retention: parseInt(document.getElementById('screenshot-retention').value) || 3,
        reportPath: document.getElementById('report-save-path').value,
        prompt: document.getElementById('report-prompt').value
    };
}

/**
 * Load settings from Python backend
 */
async function loadSettings() {
    try {
        const settings = await pywebview.api.get_settings();
        currentSettings = settings;
        originalSettings = JSON.parse(JSON.stringify(settings));  // Deep copy
        populateForm(settings);

        // Store original exclude apps
        originalExcludeApps = [...(settings.capture?.exclude_apps || [])];
    } catch (error) {
        console.error('Failed to load settings:', error);
        showToast('設定の読み込みに失敗しました', 'error');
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

    // Disable save button initially (no changes)
    document.getElementById('save-btn').disabled = true;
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
        checkForChanges();
    }
}

/**
 * Remove an app from the exclude list
 */
function removeExcludeApp(index) {
    excludeApps.splice(index, 1);
    renderExcludeAppsList();
    checkForChanges();
}

/**
 * Select a folder using native dialog
 */
async function selectFolder(inputId) {
    try {
        const path = await pywebview.api.select_folder();
        if (path) {
            document.getElementById(inputId).value = path;
            checkForChanges();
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
            // Update original settings to current (changes saved)
            originalSettings = JSON.parse(JSON.stringify({
                capture: settings.capture,
                paths: settings.paths,
                report: settings.report
            }));
            originalExcludeApps = [...excludeApps];

            // Disable save button
            document.getElementById('save-btn').disabled = true;

            // Show success toast
            showToast('保存しました', 'success');
        } else {
            showToast('設定の保存に失敗しました', 'error');
        }
    } catch (error) {
        console.error('Failed to save settings:', error);
        showToast('設定の保存に失敗しました', 'error');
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
            excludeApps = defaults.capture?.exclude_apps || [];
            renderExcludeAppsList();
            checkForChanges();
        } catch (error) {
            console.error('Failed to get defaults:', error);
        }
    }
}

/**
 * Close window
 */
function closeWindow() {
    // Check for unsaved changes
    if (detectChanges()) {
        if (!confirm('変更が保存されていません。閉じますか？')) {
            return;
        }
    }
    // Don't await - it will destroy the JS context
    pywebview.api.close_window();
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastMessage = document.getElementById('toast-message');

    toastMessage.textContent = message;
    toast.className = 'toast ' + type + ' show';

    // Hide after 2.5 seconds
    setTimeout(() => {
        toast.classList.remove('show');
    }, 2500);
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
