/* ═══════════════════════════════════════════════════════════════════════
   High-Vol Market Monitor — Shared JS Utilities
   ═══════════════════════════════════════════════════════════════════════ */

/**
 * Fetch JSON from a URL with error handling.
 */
async function fetchJSON(url) {
    try {
        const resp = await fetch(url);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        return await resp.json();
    } catch (err) {
        console.error('Fetch error:', url, err);
        return null;
    }
}

/**
 * Format a float as signed percentage string.
 */
function formatPct(val, decimals = 2) {
    if (val == null || isNaN(val)) return 'N/A';
    const sign = val >= 0 ? '+' : '';
    return sign + (val * 100).toFixed(decimals) + '%';
}

/**
 * Map return value to hex color (matching _ret_color in html_report.py).
 */
function retToColor(ret) {
    if (ret == null || isNaN(ret)) return '#21262d';
    if (ret > 0.03) return '#1a7f37';
    if (ret > 0.01) return '#238636';
    if (ret > 0) return 'rgba(46,160,67,0.5)';
    if (ret < -0.03) return '#b62324';
    if (ret < -0.01) return '#da3633';
    if (ret < 0) return 'rgba(218,54,51,0.5)';
    return '#21262d';
}

/**
 * Map score value to hex color.
 */
function scoreToColor(score) {
    if (score >= 2) return '#3fb950';
    if (score >= 1) return '#56d364';
    if (score <= -2) return '#f85149';
    if (score <= -1) return '#ff7b72';
    return '#8b949e';
}

/**
 * Make an HTML table sortable by clicking column headers.
 */
function makeSortable(tableId) {
    const table = document.getElementById(tableId);
    if (!table) return;
    const headers = table.querySelectorAll('th');
    headers.forEach((th, colIdx) => {
        th.style.cursor = 'pointer';
        th.addEventListener('click', () => {
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            const dir = th.dataset.sortDir === 'asc' ? 'desc' : 'asc';
            th.dataset.sortDir = dir;

            rows.sort((a, b) => {
                let aVal = a.cells[colIdx]?.textContent.trim() || '';
                let bVal = b.cells[colIdx]?.textContent.trim() || '';
                // Try numeric sort
                const aNum = parseFloat(aVal.replace(/[+%]/g, ''));
                const bNum = parseFloat(bVal.replace(/[+%]/g, ''));
                if (!isNaN(aNum) && !isNaN(bNum)) {
                    return dir === 'asc' ? aNum - bNum : bNum - aNum;
                }
                return dir === 'asc' ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
            });

            rows.forEach(row => tbody.appendChild(row));

            // Update sort arrows
            headers.forEach(h => {
                const arrow = h.querySelector('.sort-arrow');
                if (arrow) arrow.textContent = '';
            });
            const arrow = th.querySelector('.sort-arrow');
            if (arrow) arrow.textContent = dir === 'asc' ? ' ▲' : ' ▼';
        });
    });
}

/**
 * Initialise date picker: call callback(selectedDate) on change.
 */
function initDatePicker(callback) {
    const select = document.getElementById('date-picker');
    if (!select) return;
    select.addEventListener('change', () => {
        callback(select.value);
    });
}

/**
 * Get URL path prefix for API calls (handles sub-path deployment).
 */
function apiBase() {
    return '/api';
}

/**
 * Common ECharts dark theme overrides.
 */
const DARK_THEME = {
    backgroundColor: 'transparent',
    textStyle: { color: '#8b949e' },
    title: { textStyle: { color: '#f0f6fc' } },
    legend: { textStyle: { color: '#8b949e' } },
    tooltip: {
        backgroundColor: '#161b22',
        borderColor: '#30363d',
        textStyle: { color: '#e1e4e8' },
    },
};
