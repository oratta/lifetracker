/**
 * report.js - Report Generation UI JavaScript
 * Handles date selection and report generation via pywebview
 */

// State
let generatedFilePath = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeDatePickers();

    // Wait for pywebview API to be ready
    if (window.pywebview) {
        window.pywebview.api ? onApiReady() : waitForApi();
    } else {
        window.addEventListener('pywebviewready', onApiReady);
    }
});

/**
 * Wait for pywebview API to be available
 */
function waitForApi() {
    const checkApi = setInterval(() => {
        if (window.pywebview && window.pywebview.api) {
            clearInterval(checkApi);
            onApiReady();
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
 * Called when API is ready
 */
function onApiReady() {
    // Set default date to today
    selectToday();
}

/**
 * Initialize date pickers with constraints
 */
function initializeDatePickers() {
    const startDate = document.getElementById('start-date');
    const endDate = document.getElementById('end-date');
    const today = new Date().toISOString().split('T')[0];

    // Set max to today
    startDate.max = today;
    endDate.max = today;

    // Sync date pickers
    startDate.addEventListener('change', () => {
        if (endDate.value && startDate.value > endDate.value) {
            endDate.value = startDate.value;
        }
        endDate.min = startDate.value;
        clearQuickSelectActive();
    });

    endDate.addEventListener('change', () => {
        if (startDate.value && endDate.value < startDate.value) {
            startDate.value = endDate.value;
        }
        clearQuickSelectActive();
    });
}

/**
 * Clear quick select button active state
 */
function clearQuickSelectActive() {
    document.querySelectorAll('.quick-select button').forEach(btn => {
        btn.classList.remove('active');
    });
}

/**
 * Set quick select button as active
 */
function setQuickSelectActive(button) {
    clearQuickSelectActive();
    button.classList.add('active');
}

/**
 * Get date string in YYYY-MM-DD format
 */
function formatDate(date) {
    return date.toISOString().split('T')[0];
}

/**
 * Select today
 */
function selectToday() {
    const today = new Date();
    const dateStr = formatDate(today);
    document.getElementById('start-date').value = dateStr;
    document.getElementById('end-date').value = dateStr;
    setQuickSelectActive(event?.target || document.querySelector('.quick-select button:first-child'));
}

/**
 * Select yesterday
 */
function selectYesterday() {
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const dateStr = formatDate(yesterday);
    document.getElementById('start-date').value = dateStr;
    document.getElementById('end-date').value = dateStr;
    setQuickSelectActive(event.target);
}

/**
 * Select this week (Monday to today)
 */
function selectThisWeek() {
    const today = new Date();
    const dayOfWeek = today.getDay();
    const monday = new Date(today);
    monday.setDate(today.getDate() - (dayOfWeek === 0 ? 6 : dayOfWeek - 1));

    document.getElementById('start-date').value = formatDate(monday);
    document.getElementById('end-date').value = formatDate(today);
    setQuickSelectActive(event.target);
}

/**
 * Select last week (Monday to Sunday)
 */
function selectLastWeek() {
    const today = new Date();
    const dayOfWeek = today.getDay();
    const lastSunday = new Date(today);
    lastSunday.setDate(today.getDate() - (dayOfWeek === 0 ? 7 : dayOfWeek));

    const lastMonday = new Date(lastSunday);
    lastMonday.setDate(lastSunday.getDate() - 6);

    document.getElementById('start-date').value = formatDate(lastMonday);
    document.getElementById('end-date').value = formatDate(lastSunday);
    setQuickSelectActive(event.target);
}

/**
 * Select this month (1st to today)
 */
function selectThisMonth() {
    const today = new Date();
    const firstOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);

    document.getElementById('start-date').value = formatDate(firstOfMonth);
    document.getElementById('end-date').value = formatDate(today);
    setQuickSelectActive(event.target);
}

/**
 * Show specific section
 */
function showSection(sectionId) {
    // Hide all main sections
    document.getElementById('date-section').style.display = 'none';
    document.getElementById('progress-section').classList.remove('visible');
    document.getElementById('result-section').classList.remove('visible');
    document.getElementById('footer-actions').style.display = 'none';

    // Show requested section
    switch (sectionId) {
        case 'date':
            document.getElementById('date-section').style.display = 'block';
            document.getElementById('footer-actions').style.display = 'block';
            break;
        case 'progress':
            document.getElementById('progress-section').classList.add('visible');
            break;
        case 'result':
            document.getElementById('result-section').classList.add('visible');
            break;
    }
}

/**
 * Add log entry to progress log
 */
function addLogEntry(message, type = 'info') {
    const log = document.getElementById('progress-log');
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    log.appendChild(entry);
    log.scrollTop = log.scrollHeight;
}

/**
 * Update progress status
 */
function updateProgress(status) {
    document.getElementById('progress-status').textContent = status;
}

/**
 * Generate report
 */
async function generateReport() {
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;

    if (!startDate || !endDate) {
        alert('日付を選択してください');
        return;
    }

    // Show progress section
    showSection('progress');
    document.getElementById('progress-log').innerHTML = '';

    addLogEntry('レポート生成を開始します...');
    updateProgress('初期化中...');

    try {
        // Calculate date range
        const start = new Date(startDate);
        const end = new Date(endDate);
        const dayCount = Math.ceil((end - start) / (1000 * 60 * 60 * 24)) + 1;

        addLogEntry(`期間: ${startDate} 〜 ${endDate} (${dayCount}日間)`);

        // Generate reports for each day
        let successCount = 0;
        let lastFilePath = null;

        for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
            const dateStr = formatDate(d);
            updateProgress(`${dateStr} のレポートを生成中...`);
            addLogEntry(`${dateStr} を処理中...`);

            try {
                const result = await pywebview.api.generate_report(dateStr);

                if (result.success) {
                    addLogEntry(`${dateStr}: 完了`, 'success');
                    successCount++;
                    lastFilePath = result.file_path;
                } else {
                    addLogEntry(`${dateStr}: ${result.error || 'スキップ'}`, result.error ? 'error' : 'info');
                }
            } catch (e) {
                addLogEntry(`${dateStr}: エラー - ${e}`, 'error');
            }
        }

        // Show result
        if (successCount > 0) {
            showSuccess(lastFilePath, successCount, dayCount);
        } else {
            showError('レポートを生成できませんでした。スクリーンショットが存在しない可能性があります。');
        }

    } catch (error) {
        console.error('Report generation error:', error);
        showError(error.toString());
    }
}

/**
 * Show success result
 */
function showSuccess(filePath, successCount, totalCount) {
    generatedFilePath = filePath;
    showSection('result');

    document.getElementById('result-success').style.display = 'block';
    document.getElementById('result-error').style.display = 'none';

    const filePathEl = document.getElementById('result-file-path');
    if (totalCount === 1) {
        filePathEl.textContent = filePath || '(パス不明)';
    } else {
        filePathEl.textContent = `${successCount}/${totalCount} 件のレポートを生成しました`;
    }
}

/**
 * Show error result
 */
function showError(message, details = '') {
    showSection('result');

    document.getElementById('result-success').style.display = 'none';
    document.getElementById('result-error').style.display = 'block';

    document.getElementById('error-message').textContent = message;
    document.getElementById('error-details').textContent = details || message;
}

/**
 * Open generated report
 */
async function openReport() {
    if (generatedFilePath) {
        try {
            await pywebview.api.open_file(generatedFilePath);
        } catch (e) {
            console.error('Failed to open report:', e);
        }
    }
}

/**
 * Open folder containing report
 */
async function openFolder() {
    if (generatedFilePath) {
        try {
            await pywebview.api.open_folder(generatedFilePath);
        } catch (e) {
            console.error('Failed to open folder:', e);
        }
    }
}

/**
 * Generate another report (reset to date selection)
 */
function generateAnother() {
    generatedFilePath = null;
    showSection('date');
}

/**
 * Close window
 */
function closeWindow() {
    // Don't await - it will destroy the JS context
    try {
        pywebview.api.close_window();
    } catch (e) {
        console.error('Failed to close window:', e);
    }
}
