/* ==========================================================================
   西游（JW） · 交互脚本
   功能：主题切换 / 分类 Tab 切换 / 目录跳转 / 即时搜索 / 图标降级兜底 / 入场动画 / 回到顶部
   ========================================================================== */
(function () {
  'use strict';

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
  var root = document.documentElement;
  var THEME_KEY = 'xy-theme-v2';

  /* ---------------- 1. 图标超时兜底 ----------------
     window.__navIcon 已内联在 index.html 的 <head>（onerror 即刻可用）。
     这里再兜一层：网络被墙 / 请求悬挂时，等 5 秒仍没加载出来就切备用源或降级成首字母。 */
  function verifyIcon(img) {
    if (!img || !img.parentNode) return;
    if (window.__navIcon) window.__navIcon(img);
  }
  var iconImgs = $$('.ico img');
  if (iconImgs.length) {
    if ('IntersectionObserver' in window) {
      var iconIO = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          iconIO.unobserve(en.target);
          setTimeout(function () { verifyIcon(en.target); }, 5000);
        });
      }, { rootMargin: '240px 0px' });
      iconImgs.forEach(function (img) { iconIO.observe(img); });
    } else {
      setTimeout(function () { iconImgs.forEach(verifyIcon); }, 5000);
    }
  }

  /* ---------------- 1.5 卡片指针聚光 ----------------
     鼠标划过卡片时，把坐标写进 --mx / --my，CSS 里的 radial-gradient 会跟着指针发光。 */
  var spotRaf = 0, spotEvent = null;
  function paintSpot() {
    spotRaf = 0;
    var e = spotEvent;
    if (!e || !e.target || !e.target.closest) return;
    var card = e.target.closest('.card');
    if (!card) return;
    var r = card.getBoundingClientRect();
    if (!r.width || !r.height) return;
    card.style.setProperty('--mx', ((e.clientX - r.left) / r.width * 100).toFixed(1) + '%');
    card.style.setProperty('--my', ((e.clientY - r.top) / r.height * 100).toFixed(1) + '%');
  }
  document.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    spotEvent = e;
    if (!spotRaf) spotRaf = window.requestAnimationFrame(paintSpot);
  }, { passive: true });

  /* ---------------- 2. 主题切换 ---------------- */
  var themeBtn = $('#themeBtn');
  var metaTheme = $('meta[name="theme-color"]');

  function applyTheme(theme) {
    root.dataset.theme = theme;
    if (metaTheme) metaTheme.setAttribute('content', theme === 'dark' ? '#060913' : '#eef2fc');
    if (themeBtn) {
      var label = theme === 'dark' ? '切换到极昼浅色' : '切换到暗夜极光';
      themeBtn.setAttribute('aria-label', label);
      themeBtn.setAttribute('title', label);
    }
  }
  applyTheme(root.dataset.theme || 'dark');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
    });
  }

  /* ---------------- 3. Tab 切换 + 搜索 ---------------- */
  var qInput = $('#q');
  var clearBtn = $('#clearBtn');
  var resultBar = $('#resultBar');
  var resultNum = $('#resultNum');
  var resultWord = $('#resultWord');
  var emptyBox = $('#empty');
  var emptyWord = $('#emptyWord');
  var sections = $$('.cat');
  var tabs = $$('.tab');
  var tocItems = $$('.toc-item');
  var state = { tab: 'all', q: '', prevTab: null };

  $$('.card').forEach(function (card) {
    card._s = (card.getAttribute('data-s') || '').toLowerCase();
  });

  function stickyOffset() {
    var bar = $('#tabs');
    return (bar ? bar.getBoundingClientRect().height : 0) + 16;
  }
  function scrollToTarget(el) {
    if (!el) return;
    var y = el.getBoundingClientRect().top + window.pageYOffset - stickyOffset();
    window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
  }

  function setActiveTab(id) {
    state.tab = id;
    tabs.forEach(function (t) {
      t.classList.toggle('is-active', t.getAttribute('data-cat') === id);
    });
    var active = null;
    for (var i = 0; i < tabs.length; i++) {
      if (tabs[i].getAttribute('data-cat') === id) { active = tabs[i]; break; }
    }
    if (active && active.parentNode && active.parentNode.scrollTo) {
      // 仅横向滚动 tabs 容器，让选中的标签露出来
      var wrap = active.parentNode;
      var left = active.offsetLeft - (wrap.clientWidth - active.offsetWidth) / 2;
      wrap.scrollTo({ left: Math.max(0, left), behavior: 'smooth' });
    }
  }

  function applyFilter() {
    var q = String(state.q || '').trim().toLowerCase();
    var tokens = q ? q.split(/\s+/).filter(Boolean) : [];
    var searching = tokens.length > 0;
    var total = 0;

    sections.forEach(function (sec) {
      var inTab = state.tab === 'all' || sec.id === state.tab;
      var visible = 0;
      $$('.card', sec).forEach(function (card) {
        var hit = !searching || tokens.every(function (t) { return card._s.indexOf(t) !== -1; });
        var show = searching ? hit : inTab;
        card.hidden = !show;
        if (show) visible++;
      });
      sec.hidden = visible === 0;
      total += visible;
    });

    if (resultBar) resultBar.hidden = !searching;
    if (searching) {
      if (resultNum) resultNum.textContent = total;
      if (resultWord) resultWord.textContent = q;
    }
    if (emptyBox) emptyBox.hidden = !(searching && total === 0);
    if (emptyWord && searching) emptyWord.textContent = q;
    if (clearBtn) clearBtn.hidden = !qInput.value;
  }

  function setQuery(q) {
    if (!qInput) return;
    qInput.value = q;
    state.q = q;
    applyFilter();
  }

  if (qInput) {
    qInput.addEventListener('input', function () {
      var raw = qInput.value;
      var hasText = raw.trim().length > 0;
      state.q = raw;
      if (hasText && state.tab !== 'all') {
        state.prevTab = state.tab;
        setActiveTab('all');
      } else if (!hasText && state.prevTab) {
        setActiveTab(state.prevTab);
        state.prevTab = null;
      }
      applyFilter();
    });
    qInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        setQuery('');
        if (state.prevTab) { setActiveTab(state.prevTab); state.prevTab = null; }
        applyFilter();
        qInput.blur();
      }
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      setQuery('');
      if (state.prevTab) { setActiveTab(state.prevTab); state.prevTab = null; }
      applyFilter();
      qInput.focus();
    });
  }
  ['resetBtn', 'resetBtn2'].forEach(function (id) {
    var b = $('#' + id);
    if (b) b.addEventListener('click', function () {
      state.prevTab = null;
      setQuery('');
      setActiveTab('all');
      applyFilter();
      qInput.focus();
    });
  });

  // 分类 Tab 点击
  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      setActiveTab(tab.getAttribute('data-cat'));
      state.prevTab = null;
      if (qInput && qInput.value) { qInput.value = ''; state.q = ''; }
      applyFilter();
      try {
        var cat = tab.getAttribute('data-cat');
        history.replaceState(null, '', cat === 'all' ? location.pathname + location.search : '#' + cat);
      } catch (e) {}
      var dir = $('#dir');
      if (dir && window.pageYOffset > 220) scrollToTarget(dir);
    });
  });

  // 目录（TOC）点击：切换到对应分类并滚动到位
  tocItems.forEach(function (item) {
    item.addEventListener('click', function (e) {
      e.preventDefault();
      var id = item.getAttribute('data-cat');
      state.prevTab = null;
      if (qInput && qInput.value) { qInput.value = ''; state.q = ''; }
      setActiveTab(id);
      applyFilter();
      try { history.replaceState(null, '', '#' + id); } catch (err) {}
      scrollToTarget(document.getElementById(id));
    });
  });

  // 随机逛逛
  var randBtn = $('#randBtn');
  if (randBtn) {
    randBtn.addEventListener('click', function () {
      var pool = $$('.card').filter(function (c) { return !c.hidden; });
      if (!pool.length) return;
      var pick = pool[Math.floor(Math.random() * pool.length)];
      window.open(pick.href, '_blank', 'noopener');
    });
  }

  // 快捷键：/ 或 Ctrl/⌘ + K 聚焦搜索
  document.addEventListener('keydown', function (e) {
    var el = document.activeElement;
    var typing = el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable);
    var isK = (e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey);
    if ((!typing && e.key === '/' && qInput) || (isK && qInput)) {
      e.preventDefault();
      qInput.focus();
      qInput.select();
    }
  });

  /* ---------------- 4. 回到顶部 ---------------- */
  var toTop = $('#toTop');
  function onScroll() {
    if (toTop) toTop.classList.toggle('show', window.pageYOffset > 520);
  }
  var ticking = false;
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () { ticking = false; onScroll(); });
  }, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });

  /* ---------------- 5. 入场动画 ---------------- */
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -4% 0px', threshold: 0.01 });
    sections.forEach(function (s) { io.observe(s); });
  } else {
    sections.forEach(function (s) { s.classList.add('in'); });
  }

  /* ---------------- 6. 初始化：支持带 hash 直接打开某个分类 ---------------- */
  var hash = '';
  try { hash = decodeURIComponent(location.hash.replace(/^#/, '')); } catch (e) {}
  if (hash && hash !== 'top') {
    var matched = tabs.some(function (t) { return t.getAttribute('data-cat') === hash; });
    if (matched) {
      setActiveTab(hash);
      applyFilter();
      window.requestAnimationFrame(function () {
        var target = document.getElementById(hash);
        if (target) {
          var y = target.getBoundingClientRect().top + window.pageYOffset - stickyOffset();
          window.scrollTo(0, Math.max(0, y));
        }
      });
    }
  }
  applyFilter();
})();
