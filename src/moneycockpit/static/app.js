// MoneyCockpit – client-side logic

// Colour palette for per-account lines in the balance chart
const ACCOUNT_COLORS = [
  '#6366f1', '#10b981', '#f59e0b', '#ef4444',
  '#8b5cf6', '#06b6d4', '#ec4899', '#84cc16',
];

// ---------------------------------------------------------------------------
// Chart initialisation
// ---------------------------------------------------------------------------

function formatEuro(value) {
  return value.toLocaleString('de-DE', { minimumFractionDigits: 2 }) + '\u00a0€';
}

function initBalanceChart() {
  const canvas = document.getElementById('balanceChart');
  if (!canvas || !window.BALANCE_DATA) return;

  const data = window.BALANCE_DATA;
  if (!data.labels || data.labels.length === 0) return;

  // Format labels as "DD.MM."
  const displayLabels = data.labels.map(iso => {
    const [, m, d] = iso.split('-');
    return `${d}.${m}.`;
  });

  const datasets = [];

  // Overall balance (filled area)
  datasets.push({
    label: 'Gesamt',
    data: data.overall,
    borderColor: '#6366f1',
    backgroundColor: 'rgba(99,102,241,0.08)',
    fill: true,
    tension: 0.3,
    pointRadius: data.labels.length > 60 ? 0 : 3,
    borderWidth: 2,
    order: 0,
  });

  // Per-account lines
  const accountNames = Object.keys(data.by_account);
  accountNames.forEach((name, i) => {
    datasets.push({
      label: name,
      data: data.by_account[name],
      borderColor: ACCOUNT_COLORS[(i + 1) % ACCOUNT_COLORS.length],
      backgroundColor: 'transparent',
      fill: false,
      tension: 0.3,
      pointRadius: data.labels.length > 60 ? 0 : 2,
      borderWidth: 1.5,
      order: i + 1,
    });
  });

  // Trendline (dashed, no points)
  datasets.push({
    label: 'Trend',
    data: data.trend,
    borderColor: '#94a3b8',
    borderDash: [6, 3],
    backgroundColor: 'transparent',
    fill: false,
    tension: 0,
    pointRadius: 0,
    borderWidth: 1.5,
    order: 99,
  });

  new Chart(canvas, {
    type: 'line',
    data: { labels: displayLabels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { intersect: false, mode: 'index' },
      plugins: {
        legend: { position: 'top', labels: { boxWidth: 12, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: ctx => `${ctx.dataset.label}: ${formatEuro(ctx.parsed.y)}`,
          },
        },
      },
      scales: {
        x: { ticks: { maxTicksLimit: 10, font: { size: 11 } } },
        y: {
          ticks: {
            callback: v => formatEuro(v),
            font: { size: 11 },
          },
        },
      },
    },
  });
}

function initCategoryChart() {
  const canvas = document.getElementById('categoryChart');
  if (!canvas || !window.CATEGORY_DATA) return;

  const { labels, amounts, colors } = window.CATEGORY_DATA;
  if (!labels || labels.length === 0) return;

  new Chart(canvas, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        data: amounts,
        backgroundColor: colors.map(c => c + '99'),
        borderColor: colors,
        borderWidth: 1,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: { label: ctx => formatEuro(ctx.parsed.y) },
        },
      },
      scales: {
        y: {
          ticks: { callback: v => formatEuro(v), font: { size: 11 } },
        },
        x: { ticks: { font: { size: 11 } } },
      },
    },
  });
}

function initAccountChart() {
  const canvas = document.getElementById('accountChart');
  if (!canvas || !window.ACCOUNT_DATA) return;

  const { labels, amounts } = window.ACCOUNT_DATA;
  if (!labels || labels.length === 0) return;

  new Chart(canvas, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        data: amounts,
        backgroundColor: 'rgba(99,102,241,0.6)',
        borderColor: '#6366f1',
        borderWidth: 1,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: 'y',
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: { label: ctx => formatEuro(ctx.parsed.x) },
        },
      },
      scales: {
        x: {
          ticks: { callback: v => formatEuro(v), font: { size: 11 } },
        },
        y: { ticks: { font: { size: 11 } } },
      },
    },
  });
}

// ---------------------------------------------------------------------------
// Scroll position preservation
// ---------------------------------------------------------------------------
// When HTMX replaces a <tr> via outerHTML the browser loses its CSS scroll
// anchor for the <main> container and jumps to a different position.
// We save scrollTop before each swap and restore it after settlement.

(function () {
    let savedScrollTop = null;

    document.addEventListener('htmx:beforeSwap', function () {
        const main = document.querySelector('main');
        if (main) savedScrollTop = main.scrollTop;
    });

    document.addEventListener('htmx:afterSettle', function () {
        const main = document.querySelector('main');
        if (main && savedScrollTop !== null) {
            main.scrollTop = savedScrollTop;
        }
        savedScrollTop = null;
    });
})();

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------

function initCharts() {
  // Destroy any existing Chart.js instances to avoid "canvas in use" errors
  // on HTMX-driven navigations.
  if (window.Chart) {
    ['balanceChart', 'categoryChart', 'accountChart'].forEach(id => {
      const existing = Chart.getChart(id);
      if (existing) existing.destroy();
    });
  }
  initBalanceChart();
  initCategoryChart();
  initAccountChart();
}

document.addEventListener('DOMContentLoaded', initCharts);

// Re-init after any HTMX full-page swap (e.g. period filter navigation)
document.addEventListener('htmx:afterSettle', initCharts);
