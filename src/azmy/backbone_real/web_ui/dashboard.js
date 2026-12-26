// لوحة أداء Backbone — متوافقة تماماً مع بنية /api/metrics (aggregate)

let operationsChart = null;
let durationChart = null;

async function loadDashboard() {
    try {
        const res = await fetch('/api/metrics');
        const m = await res.json();
        const byOp = m.by_operation || {};
        const labels = Object.keys(byOp);

        // ملخص صادق
        document.getElementById('total-measurements').textContent = m.count || 0;
        document.getElementById('op-types').textContent = labels.length;
        document.getElementById('total-duration').textContent = Math.round(m.total_duration_ms || 0);
        document.getElementById('total-tokens').textContent = (m.total_tokens_in || 0) + (m.total_tokens_out || 0);

        // رسم عدد العمليات
        const ctx1 = document.getElementById('operations-chart').getContext('2d');
        if (operationsChart) operationsChart.destroy();
        operationsChart = new Chart(ctx1, {
            type: 'bar',
            data: { labels: labels, datasets: [{ label: 'عدد', data: labels.map(o => byOp[o].count || 0), backgroundColor: '#58a6ff' }] },
            options: { responsive: true, plugins: { legend: { labels: { color: '#c9d1d9' } } }, scales: { y: { beginAtZero: true, ticks: { color: '#c9d1d9' }, grid: { color: '#30363d' } }, x: { ticks: { color: '#c9d1d9' }, grid: { color: '#30363d' } } } }
        });

        // رسم توزيع الزمن
        const ctx2 = document.getElementById('duration-chart').getContext('2d');
        if (durationChart) durationChart.destroy();
        durationChart = new Chart(ctx2, {
            type: 'doughnut',
            data: { labels: labels, datasets: [{ data: labels.map(o => byOp[o].duration_ms || 0), backgroundColor: ['#3fb950', '#f85149', '#58a6ff', '#d2a8ff', '#f7b955'] }] },
            options: { responsive: true, plugins: { legend: { position: 'top', labels: { color: '#c9d1d9' } } } }
        });

        // جدول صادق + توكنز مختصرة (188/188) لمنع القص
        const tbody = document.querySelector('#operations-table tbody');
        tbody.innerHTML = '';
        for (const [op, d] of Object.entries(byOp)) {
            const row = tbody.insertRow();
            row.innerHTML = '<td>' + op + '</td><td class="status-ok">' + (d.count || 0) + '</td><td class="status-error">' + (d.duration_ms || 0).toFixed(1) + '</td><td>' + (d.tokens_in || 0) + '/' + (d.tokens_out || 0) + '</td>';
        }
    } catch (e) {
        console.error('خطأ:', e);
    }
}

// PWA: زر التثبيت العائم (دائم الظهور)
(function(){
    let deferredPrompt = null;
    const fab = document.getElementById('install-fab');
    const toast = document.getElementById('install-toast');
    let toastTimer = null;

    function showToast(msg){
        if(!toast) return;
        toast.textContent = msg;
        toast.style.display = 'block';
        clearTimeout(toastTimer);
        toastTimer = setTimeout(()=>{ toast.style.display='none'; }, 4000);
    }

    window.addEventListener('beforeinstallprompt', (e)=>{
        e.preventDefault();
        deferredPrompt = e;
    });

    if(fab){
        fab.addEventListener('click', async ()=>{
            if(deferredPrompt){
                deferredPrompt.prompt();
                const { outcome } = await deferredPrompt.userChoice;
                if(outcome === 'accepted'){ fab.style.display='none'; deferredPrompt=null; }
            } else {
                showToast('افتح قائمة Chrome (⋮) ثم «إضافة إلى الشاشة الرئيسية»');
            }
        });
    }
    window.addEventListener('appinstalled', ()=>{ if(fab) fab.style.display='none'; });
})();

document.addEventListener('DOMContentLoaded', () => { loadDashboard(); setInterval(loadDashboard, 5000); });

// PWA: تسجيل service worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/service-worker.js', { scope: '/' })
            .then(r => console.log('SW registered:', r.scope))
            .catch(e => console.error('SW reg failed:', e));
    });
}
