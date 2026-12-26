// تحميل حالة النظام عند فتح الصفحة
async function loadStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();

        const statusInfo = document.getElementById('status-info');
        statusInfo.innerHTML = `
            <p><strong>الإصدار:</strong> ${data.version}</p>
            <p><strong>Python:</strong> ${data.python}</p>
            <p><strong>النموذج:</strong> ${data.model}</p>
            <p><strong>مفتاح API:</strong> ${data.google_api_key ? '✅ متوفر' : '❌ غير متوفر'}</p>
            <p><strong>المصدّرات:</strong> ${data.exporters.join(', ')}</p>
        `;
    } catch (error) {
        document.getElementById('status-info').innerHTML =
            '<p style="color: #f85149;">خطأ في تحميل البيانات: ' + error.message + '</p>';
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

// تشغيل عند تحميل الصفحة
document.addEventListener('DOMContentLoaded', loadStatus);

// PWA: تسجيل service worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/service-worker.js', { scope: '/' })
            .then(r => console.log('SW registered:', r.scope))
            .catch(e => console.error('SW reg failed:', e));
    });
}
