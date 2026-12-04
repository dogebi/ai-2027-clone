// 테마 · 언어 · 읽기 진행. (kmeans-kv-cache와 같은 규약)
(function () {
  'use strict';

  const DICT = window.A27_I18N || {};
  const HTML_LANG = { ko: 'ko', cn: 'zh-CN', jp: 'ja', en: 'en' };
  let lang = document.documentElement.dataset.lang || 'ko';

  const t = (key) => (DICT[lang] && DICT[lang][key]) || (DICT.ko && DICT.ko[key]) || '';

  function applyLang(next) {
    lang = Object.prototype.hasOwnProperty.call(DICT, next) ? next : 'ko';
    document.documentElement.lang = HTML_LANG[lang];
    document.documentElement.dataset.lang = lang;

    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const value = t(el.getAttribute('data-i18n'));
      if (value) el.textContent = value;
    });
    document.querySelectorAll('.languages button').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
    });
    const note = document.getElementById('lang-note');
    if (note) {
      note.textContent = t('note.body');
      note.hidden = lang === 'ko';
    }
    try { localStorage.setItem('a27-lang', lang); } catch (e) {}
  }

  function updateThemeLabel() {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;
    const dark = document.documentElement.dataset.theme === 'dark';
    btn.textContent = t(dark ? 'ui.toLight' : 'ui.toDark');
    btn.setAttribute('aria-label', t('ui.theme'));
  }

  function initTheme() {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;
    btn.addEventListener('click', () => {
      const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem('a27-theme', next); } catch (e) {}
      updateThemeLabel();
    });
    updateThemeLabel();
  }

  function localeBase() {
    return /\/(en|cn|jp)\/?$/.test(location.pathname) ? '../' : './';
  }

  function initLang() {
    document.querySelectorAll('.languages button').forEach((b) => {
      b.addEventListener('click', () => {
        const code = b.dataset.lang;
        const base = localeBase();
        location.href = base + (code === 'ko' ? '' : code + '/');
      });
    });
    applyLang(lang);
  }

  function initProgress() {
    const bar = document.getElementById('read-progress');
    if (!bar) return;
    const onScroll = () => {
      const h = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = 'scaleX(' + (h > 0 ? Math.min(scrollY / h, 1) : 0) + ')';
    };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  initTheme();
  initLang();
  initProgress();
})();
