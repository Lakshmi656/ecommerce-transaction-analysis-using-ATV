document.addEventListener('DOMContentLoaded', () => {
    // 1. Theme Switcher Logic
    const themeBtns = document.querySelectorAll('.theme-toggle-btn');
    const currentTheme = localStorage.getItem('theme') || 'dark'; // default to dark
    
    // Apply current theme
    document.documentElement.setAttribute('data-theme', currentTheme);
    themeBtns.forEach(btn => {
        if (btn.getAttribute('data-theme-val') === currentTheme) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });

    themeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetTheme = btn.getAttribute('data-theme-val');
            
            // Set root attribute
            document.documentElement.setAttribute('data-theme', targetTheme);
            localStorage.setItem('theme', targetTheme);
            
            // Toggle active state
            themeBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            // Dispatch event for charts to redraw if needed
            window.dispatchEvent(new CustomEvent('themechanged', { detail: targetTheme }));
        });
    });

    // 2. Alert Auto-Dismiss
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            alert.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            setTimeout(() => {
                alert.remove();
            }, 400);
        }, 4000); // dismiss after 4 seconds
    });
});
