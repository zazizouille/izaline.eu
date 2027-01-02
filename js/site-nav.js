/**
 * Izaline Book Collection — Unified Responsive Navigation Drawer & Book Sample Modals
 */
(function () {
  'use strict';

  function initMobileNav() {
    var toggleBtn = document.getElementById('mobile-nav-toggle');
    var drawer = document.getElementById('mobile-nav-drawer');
    if (!toggleBtn || !drawer) return;

    var openIcon = document.getElementById('mobile-nav-open-icon');
    var closeIcon = document.getElementById('mobile-nav-close-icon');

    function setOpen(open) {
      drawer.classList.toggle('hidden', !open);
      toggleBtn.setAttribute('aria-expanded', String(open));
      if (openIcon) openIcon.classList.toggle('hidden', open);
      if (closeIcon) closeIcon.classList.toggle('hidden', !open);
    }

    toggleBtn.addEventListener('click', function () {
      var isHidden = drawer.classList.contains('hidden');
      setOpen(isHidden);
    });

    drawer.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () {
        setOpen(false);
      });
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !drawer.classList.contains('hidden')) {
        setOpen(false);
        toggleBtn.focus();
      }
    });
  }

  function initSampleModals() {
    var activeModal = null;

    function closeModal() {
      if (!activeModal) return;
      activeModal.classList.add('hidden');
      document.body.classList.remove('overflow-hidden');
      activeModal = null;
    }

    document.querySelectorAll('[data-open-sample]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var id = btn.getAttribute('data-open-sample');
        var modal = document.getElementById('sample-modal-' + id);
        if (!modal) return;
        modal.classList.remove('hidden');
        document.body.classList.add('overflow-hidden');
        activeModal = modal;
        var closeBtn = modal.querySelector('[data-close-sample]');
        if (closeBtn) closeBtn.focus();
        if (window.umami && typeof window.umami.track === 'function') {
          window.umami.track('sample-read-open', { book: id });
        }
      });
    });

    document.querySelectorAll('[data-close-sample]').forEach(function (btn) {
      btn.addEventListener('click', closeModal);
    });

    document.querySelectorAll('.sample-modal-backdrop').forEach(function (el) {
      el.addEventListener('click', function (e) {
        if (e.target === el) closeModal();
      });
    });

    document.querySelectorAll('[data-toggle-sample-en]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var targetId = btn.getAttribute('data-toggle-sample-en');
        var panel = document.getElementById(targetId);
        if (!panel) return;
        var hidden = panel.classList.toggle('hidden');
        btn.setAttribute('aria-expanded', String(!hidden));
        btn.textContent = hidden ? 'Show English' : 'Hide English';
      });
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && activeModal) {
        closeModal();
      }
    });
  }

  function init() {
    initMobileNav();
    initSampleModals();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
