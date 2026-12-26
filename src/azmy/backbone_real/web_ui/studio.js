// استوديو Backbone — معالجة الصور

const dropZone = document.getElementById('drop-zone');
const imageInput = document.getElementById('image-input');
const preview = document.getElementById('preview');
const effectSelect = document.getElementById('effect-select');
const processBtn = document.getElementById('process-btn');
const statusMsg = document.getElementById('status-msg');
const resultCard = document.getElementById('result-card');
const resultJson = document.getElementById('result-json');
const resultImage = document.getElementById('result-image');

let selectedFile = null;

dropZone.addEventListener('click', () => imageInput.click());

imageInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) handleFile(file);
});

dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.style.borderColor = '#58a6ff'; });
dropZone.addEventListener('dragleave', () => { dropZone.style.borderColor = '#30363d'; });
dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = '#30363d';
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) handleFile(file);
});

function handleFile(file) {
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
        preview.src = e.target.result;
        preview.style.display = 'block';
    };
    reader.readAsDataURL(file);
}

processBtn.addEventListener('click', async () => {
    if (!selectedFile) {
        statusMsg.textContent = '⚠️ اختر صورة أولاً';
        statusMsg.className = 'status-msg error';
        return;
    }

    statusMsg.textContent = '⏳ جاري المعالجة...';
    statusMsg.className = 'status-msg loading';
    processBtn.disabled = true;

    try {
        const formData = new FormData();
        formData.append('image', selectedFile);
        formData.append('effect', effectSelect.value);

        const res = await fetch('/process', { method: 'POST', body: formData });
        const data = await res.json();

        if (data.status === 'success') {
            statusMsg.textContent = '✅ تمت المعالجة بنجاح';
            statusMsg.className = 'status-msg success';
            resultCard.style.display = 'block';
            resultJson.textContent = JSON.stringify(data, null, 2);
            if (data.image_data) {
                resultImage.src = 'data:image/png;base64,' + data.image_data;
                resultImage.style.display = 'block';
            } else {
                resultImage.style.display = 'none';
            }
        } else {
            statusMsg.textContent = '❌ فشل: ' + (data.error || 'خطأ غير معروف');
            statusMsg.className = 'status-msg error';
        }
    } catch (e) {
        statusMsg.textContent = '❌ خطأ في الاتصال: ' + e.message;
        statusMsg.className = 'status-msg error';
    } finally {
        processBtn.disabled = false;
    }
});

// PWA: FAB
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
    window.addEventListener('beforeinstallprompt', (e)=>{ e.preventDefault(); deferredPrompt = e; });
    if(fab){
        fab.addEventListener('click', async ()=>{
            if(deferredPrompt){ deferredPrompt.prompt(); const { outcome } = await deferredPrompt.userChoice; if(outcome==='accepted'){ fab.style.display='none'; deferredPrompt=null; } }
            else { showToast('افتح قائمة Chrome (⋮) ثم «إضافة إلى الشاشة الرئيسية»'); }
        });
    }
    window.addEventListener('appinstalled', ()=>{ if(fab) fab.style.display='none'; });
})();

// PWA: Service Worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/service-worker.js', { scope: '/' })
            .then(r => console.log('SW registered:', r.scope))
            .catch(e => console.error('SW reg failed:', e));
    });
}
