document.addEventListener('DOMContentLoaded', () => {
    const uploadZone = document.getElementById('uploadZone');
    const fileInput = document.getElementById('fileInput');
    const uploadForm = document.getElementById('uploadForm');
    const selectedFileText = document.getElementById('selectedFileText');
    const uploadProgressContainer = document.getElementById('uploadProgressContainer');
    const sampleBtn = document.getElementById('loadSampleBtn');
    const sampleForm = document.getElementById('sampleForm');

    if (!uploadZone) return; // Exit if not on upload page

    // 1. Drag & Drop events
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        uploadZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadZone.classList.remove('dragover');
        }, false);
    });

    // 2. Drop event handler
    uploadZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        
        if (files.length > 0) {
            fileInput.files = files;
            handleFileSelection(files[0]);
        }
    });

    // 3. Zone Click triggers Input click
    uploadZone.addEventListener('click', () => {
        fileInput.click();
    });

    // 4. File input change handler
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileSelection(fileInput.files[0]);
        }
    });

    // 5. Update text and submit on file selection
    function handleFileSelection(file) {
        const allowedExtensions = /(\.csv|\.xlsx|\.xls)$/i;
        if (!allowedExtensions.exec(file.name)) {
            alert('Unsupported file format. Please upload CSV or Excel files.');
            fileInput.value = ''; // Reset input
            selectedFileText.innerHTML = 'Drag & drop transaction file here or <span>browse files</span>';
            return;
        }
        
        // Update zone appearance
        selectedFileText.innerHTML = `Selected File: <strong>${file.name}</strong> (${(file.size / 1024).toFixed(1)} KB)`;
        
        // Show loading progress and submit form
        uploadProgressContainer.style.display = 'block';
        uploadZone.style.pointerEvents = 'none'; // prevent multiple uploads
        
        setTimeout(() => {
            uploadForm.submit();
        }, 1200); // 1.2s delay for visual spinner feedback
    }

    // 6. Handle loading sample data click
    if (sampleBtn) {
        sampleBtn.addEventListener('click', (e) => {
            e.preventDefault();
            uploadProgressContainer.style.display = 'block';
            if (uploadZone) uploadZone.style.pointerEvents = 'none';
            setTimeout(() => {
                sampleForm.submit();
            }, 800);
        });
    }
});
