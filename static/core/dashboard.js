/* ══════════════════════════════════════════════════════════════════
   MarGet Dashboard JS
   Handles: sidebar, theme, avatar dropdown, toasts, greeting
══════════════════════════════════════════════════════════════════ */

(function () {
  'use strict';

  /* ── Sidebar ──────────────────────────────────────────────────── */
  const sidebar       = document.getElementById('mgSidebar');
  const sidebarToggle = document.getElementById('sidebarToggle');      // topbar hamburger
  const collapseBtn   = document.getElementById('sidebarCollapseBtn'); // bottom arrow
  const overlay       = document.getElementById('sidebarOverlay');
  const main          = document.getElementById('mg-main');
  const body          = document.body;

  const STORAGE_KEY = 'mg-sidebar';
  const IS_MOBILE   = () => window.innerWidth <= 768;

  /** Apply collapsed / expanded state from a boolean */
  function setSidebarCollapsed(collapsed) {
    if (IS_MOBILE()) return; // mobile uses overlay logic, not collapse
    if (collapsed) {
      sidebar.classList.add('collapsed');
      body.classList.add('sidebar-collapsed');
    } else {
      sidebar.classList.remove('collapsed');
      body.classList.remove('sidebar-collapsed');
    }
    // Persist to localStorage
    try { localStorage.setItem(STORAGE_KEY, collapsed ? 'collapsed' : 'expanded'); } catch (_) {}
  }

  /** Toggle collapse on desktop */
  function toggleDesktopSidebar() {
    const isCollapsed = sidebar.classList.contains('collapsed');
    setSidebarCollapsed(!isCollapsed);
  }

  /** Toggle open/close on mobile (overlay mode) */
  function toggleMobileSidebar() {
    const isOpen = sidebar.classList.contains('mobile-open');
    if (isOpen) {
      sidebar.classList.remove('mobile-open');
      overlay.classList.remove('visible');
      overlay.setAttribute('aria-hidden', 'true');
      sidebarToggle && sidebarToggle.setAttribute('aria-expanded', 'false');
    } else {
      sidebar.classList.add('mobile-open');
      overlay.classList.add('visible');
      overlay.setAttribute('aria-hidden', 'false');
      sidebarToggle && sidebarToggle.setAttribute('aria-expanded', 'true');
    }
  }

  // Restore sidebar state from localStorage (desktop only)
  (function restoreSidebar() {
    if (IS_MOBILE()) return;
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved === 'collapsed') setSidebarCollapsed(true);
    } catch (_) {}
  })();

  // Topbar hamburger
  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', function () {
      if (IS_MOBILE()) {
        toggleMobileSidebar();
      } else {
        toggleDesktopSidebar();
      }
    });
  }

  // Bottom collapse arrow (desktop)
  if (collapseBtn) {
    collapseBtn.addEventListener('click', toggleDesktopSidebar);
  }

  // Overlay click closes mobile sidebar
  if (overlay) {
    overlay.addEventListener('click', function () {
      if (IS_MOBILE()) toggleMobileSidebar();
    });
  }

  // Handle resize: clean up mobile state if window grows
  window.addEventListener('resize', function () {
    if (!IS_MOBILE()) {
      sidebar && sidebar.classList.remove('mobile-open');
      overlay && overlay.classList.remove('visible');
    }
  });

  /* ── Active nav item (extra client-side pass) ─────────────────── */
  (function markActiveNav() {
    const navItems = document.querySelectorAll('.mg-nav-item');
    const path = window.location.pathname;
    navItems.forEach(function (item) {
      const href = item.getAttribute('href');
      if (href && href !== '/' && path.startsWith(href)) {
        item.classList.add('active');
        item.setAttribute('aria-current', 'page');
      }
    });
  })();

  /* ── Avatar Dropdown ──────────────────────────────────────────── */
  const avatarBtn      = document.getElementById('avatarBtn');
  const avatarDropdown = document.getElementById('avatarDropdown');

  function openDropdown() {
    avatarDropdown.classList.add('open');
    avatarDropdown.setAttribute('aria-hidden', 'false');
    avatarBtn.setAttribute('aria-expanded', 'true');
  }

  function closeDropdown() {
    avatarDropdown.classList.remove('open');
    avatarDropdown.setAttribute('aria-hidden', 'true');
    avatarBtn.setAttribute('aria-expanded', 'false');
  }

  if (avatarBtn && avatarDropdown) {
    avatarBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      const isOpen = avatarDropdown.classList.contains('open');
      if (isOpen) closeDropdown(); else openDropdown();
    });

    // Close on outside click
    document.addEventListener('click', function (e) {
      if (!avatarBtn.contains(e.target) && !avatarDropdown.contains(e.target)) {
        closeDropdown();
      }
    });

    // Close on Escape
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeDropdown();
    });
  }

  /* ── Theme Toggle ─────────────────────────────────────────────── */
  const themeToggle = document.getElementById('themeToggle');
  const THEME_KEY   = 'marget-theme';
  const html        = document.documentElement;

  function getTheme() {
    return html.getAttribute('data-theme') || 'dark';
  }

  function applyTheme(theme) {
    html.setAttribute('data-theme', theme);
    try { localStorage.setItem(THEME_KEY, theme); } catch (_) {}
  }

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      const next = getTheme() === 'dark' ? 'light' : 'dark';
      applyTheme(next);
    });
  }

  /* ── Toast Messages ───────────────────────────────────────────── */
  function dismissToast(toast) {
    toast.classList.add('mg-toast-out');
    toast.addEventListener('animationend', function () {
      toast.remove();
    }, { once: true });
  }

  (function initToasts() {
    const toasts = document.querySelectorAll('.mg-toast');
    toasts.forEach(function (toast) {
      // Auto-dismiss after 4 s
      const timer = setTimeout(function () { dismissToast(toast); }, 4000);

      // Manual close button
      const closeBtn = toast.querySelector('.mg-toast-close');
      if (closeBtn) {
        closeBtn.addEventListener('click', function () {
          clearTimeout(timer);
          dismissToast(toast);
        });
      }
    });
  })();

  /* ── Time-based Greeting ──────────────────────────────────────── */
  (function setGreeting() {
    const el = document.getElementById('greetingTime');
    if (!el) return;
    const hour = new Date().getHours();
    let greeting;
    if (hour >= 5 && hour < 12)       greeting = 'Good morning';
    else if (hour >= 12 && hour < 17) greeting = 'Good afternoon';
    else if (hour >= 17 && hour < 21) greeting = 'Good evening';
    else                               greeting = 'Good night';
    el.textContent = greeting;
  })();

})();
