(function () {
    'use strict';

    function getTheme() {
        var stored = localStorage.getItem('marget-theme');
        if (stored === 'light' || stored === 'dark') return stored;
        return matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('marget-theme', theme);
    }

    applyTheme(getTheme());

    var btn = document.getElementById('theme-toggle');
    if (btn) {
        btn.addEventListener('click', function () {
            var current = document.documentElement.getAttribute('data-theme') || 'dark';
            applyTheme(current === 'dark' ? 'light' : 'dark');
        });
    }
})();
