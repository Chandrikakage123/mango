// MangoScan - Frontend JS

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const previewZone = document.getElementById('previewZone');
const previewImg = document.getElementById('previewImg');
const previewMeta = document.getElementById('previewMeta');
const detectBtn = document.getElementById('detectBtn');
const clearBtn = document.getElementById('clearBtn');
const resultCard = document.getElementById('resultCard');

if (!dropZone) { /* Not on index page */ }
else {

// Drag & drop
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
});

dropZone.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', e => {
    const file = e.target.files[0];
    if (file) handleFile(file);
});

clearBtn && clearBtn.addEventListener('click', () => {
    fileInput.value = '';
    previewZone.style.display = 'none';
    dropZone.style.display = 'block';
    resultCard.style.display = 'none';
});

function handleFile(file) {
    if (!file.type.startsWith('image/')) {
        showToast('Please upload an image file.', 'error');
        return;
    }
    const reader = new FileReader();
    reader.onload = e => {
        previewImg.src = e.target.result;
        previewMeta.textContent = `${file.name} · ${(file.size / 1024).toFixed(0)}KB · ${file.type.split('/')[1].toUpperCase()}`;
        dropZone.style.display = 'none';
        previewZone.style.display = 'block';
        resultCard.style.display = 'none';
    };
    reader.readAsDataURL(file);
}

detectBtn && detectBtn.addEventListener('click', async () => {
    const file = fileInput.files[0];
    if (!file) { showToast('Please select an image first.', 'error'); return; }

    const btnText = detectBtn.querySelector('.btn-detect-text');
    const btnLoader = detectBtn.querySelector('.btn-detect-loader');
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline';
    detectBtn.disabled = true;

    const formData = new FormData();
    formData.append('image', file);

    try {
        const res = await fetch('/detect', { method: 'POST', body: formData });
        const data = await res.json();

        if (data.error) { showToast(data.error, 'error'); return; }

        displayResult(data);
    } catch (err) {
        showToast('Detection failed. Please try again.', 'error');
    } finally {
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
        detectBtn.disabled = false;
    }
});

function displayResult(data) {
    const isHealthy = data.disease === 'Healthy';

    document.getElementById('resultBadge').textContent = isHealthy ? '✅ Healthy' : '⚠️ Disease Detected';
    document.getElementById('resultBadge').className = `result-badge ${isHealthy ? 'badge-healthy' : 'badge-disease'}`;
    document.getElementById('resultConf').textContent = data.confidence_pct + '%';
    document.getElementById('resultDisease').textContent = data.disease;
    document.getElementById('resultDesc').textContent = data.description;
    
    const sevTag = document.getElementById('severityTag');
    sevTag.textContent = data.severity;
    sevTag.className = `severity-tag sev-${data.severity.toLowerCase()}`;
    
    document.getElementById('resultTreatment').innerHTML = `<strong>💊 Treatment:</strong> ${data.treatment}`;
    
    const recList = data.recommendations.map(r => `<li>${r}</li>`).join('');
    document.getElementById('resultRecs').innerHTML = `<h4>📋 Recommendations</h4><ul>${recList}</ul>`;
    
    document.getElementById('resultImg').src = data.image_url;
    
    resultCard.style.display = 'block';
    resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

} // end if dropZone

function showToast(msg, type='info') {
    const toast = document.createElement('div');
    toast.style.cssText = `
        position:fixed; bottom:2rem; right:2rem; z-index:9999;
        padding:.8rem 1.5rem; border-radius:8px;
        background:${type==='error'?'#7f1d1d':'#14532d'};
        color:${type==='error'?'#fca5a5':'#86efac'};
        font-size:.875rem; box-shadow:0 8px 24px rgba(0,0,0,.4);
        border:1px solid ${type==='error'?'rgba(239,68,68,.3)':'rgba(34,197,94,.3)'};
        animation:slideIn .3s ease;
    `;
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}
