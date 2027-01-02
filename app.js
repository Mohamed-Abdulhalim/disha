// Runs on every page. In the installed app it adds the bottom bar; in a browser it only prepares installing.
(() => {
  const root = document.documentElement, nav = navigator;
  const own = /LDSolutionsApp/.test(nav.userAgent);
  const app = own || nav.standalone === true || matchMedia('(display-mode:standalone)').matches;
  const ar = () => root.lang === 'ar';
  const store = (box, key, value) => { try { return value === undefined ? box().getItem(key) : box().setItem(key, value); } catch { return null; } };
  const local = () => localStorage, session = () => sessionStorage;
  if ('serviceWorker' in nav && location.protocol === 'https:' || location.hostname === 'localhost') nav.serviceWorker?.register('/sw.js').catch(() => {});

  let prompt = null;
  const tell = () => document.dispatchEvent(new Event('ld-install'));
  window.ldApp = {
    inside: app,
    ready: () => !!prompt,
    install: async () => { if (!prompt) return false; const p = prompt; prompt = null; p.prompt(); const { outcome } = await p.userChoice; tell(); return outcome === 'accepted'; }
  };
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); prompt = e; tell(); });
  addEventListener('appinstalled', () => { prompt = null; document.dispatchEvent(new Event('ld-installed')); });
  // "Get the app" installs at once where the browser allows it. Anywhere else (iPhone) the link opens the steps.
  const soon = () => new Promise(done => { if (prompt) return done(true); const t = setTimeout(() => done(false), 1500); document.addEventListener('ld-install', () => { clearTimeout(t); done(!!prompt); }, { once: true }); });
  document.addEventListener('click', async e => {
    const a = e.target.closest?.('a.get-app, .get-app a');
    if (!a || app || e.ctrlKey || e.metaKey || e.shiftKey || !('onbeforeinstallprompt' in window)) return;
    e.preventDefault();
    if (await soon()) window.ldApp.install().catch(() => location.assign(a.href));
    else location.assign(a.href);
  });
  if (!app) return;

  // open in the language used last time
  if (!store(session, 'ld-open')) {
    store(session, 'ld-open', '1');
    const last = store(local, 'ld-lang');
    if (last && last !== root.lang && (location.pathname === '/' || location.pathname === '/ar') && !location.hash) return location.replace(last === 'ar' ? '/ar' : '/');
  }
  root.classList.add('in-app');
  const draw = {
    home: '<path d="M4 11.2 12 4.5l8 6.7V19a1 1 0 0 1-1 1h-4.6v-5.4H9.6V20H5a1 1 0 0 1-1-1z"/>',
    courses: '<path d="M12 6.6C10 5.1 7.3 4.6 4 4.8v13.4c3.3-.2 6 .3 8 1.8 2-1.5 4.7-2 8-1.8V4.8c-3.3-.2-6 .3-8 1.8zM12 6.6V20"/>',
    talk: '<path d="M4 5.5h16v11h-8.5L7 20v-3.5H4z"/><path d="M8 9.6h8M8 12.8h5"/>',
    read: '<path d="M6 4h12v16H6z"/><path d="M9 8.3h6M9 12h6M9 15.7h3.5"/>',
    ask: '<path d="M4 6h16v12H4z"/><path d="m4.5 6.8 7.5 6 7.5-6"/>'
  };
  const tabs = [['home', '/', 'Home', 'الرئيسية'], ['courses', '/#courses', 'Courses', 'الكورسات'], ['talk', '/community', 'Community', 'مجتمعنا'], ['read', '/articles', 'Articles', 'مقالات'], ['ask', '/request', 'Request', 'ابعت طلب']];
  const style = document.createElement('style');
  style.textContent = `
.in-app body{padding-bottom:calc(66px + env(safe-area-inset-bottom));-webkit-tap-highlight-color:transparent;overscroll-behavior-y:none}
.ld-bar{position:fixed;inset:auto 0 0;z-index:15;display:flex;padding:0 max(6px,env(safe-area-inset-right)) env(safe-area-inset-bottom) max(6px,env(safe-area-inset-left));background:#160507;border-top:1px solid #eee9e424;justify-content:center}
.ld-bar a{flex:1 1 0;max-width:150px;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;min-height:65px;color:#ccb3b5;text-decoration:none;font:500 12px/1.3 Alexandria,system-ui,sans-serif;white-space:nowrap}
.ld-bar svg{width:25px;height:25px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round}
.ld-bar a[aria-current]{color:#eccd91;font-weight:700}
.ld-bar a:active{color:#fff}
.ld-bar a:focus-visible{outline:3px solid #d4a63e;outline-offset:-4px}
.in-app .live .pin,.in-app.live .pin{height:calc(100svh - 134px - env(safe-area-inset-bottom));min-height:440px}
@media(max-width:860px){.in-app .top nav{display:none}.in-app .top .me span{width:auto!important;white-space:nowrap!important;font-size:18px!important}}
.in-app .get-app{display:none!important}
@media print{.ld-bar{display:none}}`;
  document.head.append(style);
  const bar = document.createElement('nav');
  bar.className = 'ld-bar';
  for (const [key] of tabs) {
    const a = document.createElement('a');
    a.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${draw[key]}</svg><span></span>`;
    bar.append(a);
  }
  const paint = () => {
    const path = location.pathname.replace(/^\/ar(?=\/|$)/, '').replace(/\/$/, '') || '/';
    const now = path === '/' ? (location.hash === '#courses' ? 'courses' : 'home') : path === '/community' ? 'talk' : path.startsWith('/articles') ? 'read' : path === '/request' ? 'ask' : '';
    bar.setAttribute('aria-label', ar() ? 'قائمة التطبيق' : 'App menu');
    tabs.forEach(([key, to, en, arabic], i) => {
      const a = bar.children[i];
      a.href = ar() ? '/ar' + (to === '/' ? '' : to.replace(/^\/#/, '#')) : to;
      a.lastChild.textContent = ar() ? arabic : en;
      key === now ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
    });
    store(local, 'ld-lang', root.lang);
  };
  bar.firstChild.addEventListener('click', e => {
    if (/^\/(ar\/?)?$/.test(location.pathname)) { e.preventDefault(); history.replaceState(null, '', location.pathname); scrollTo({ top: 0, behavior: 'smooth' }); paint(); }
  });
  addEventListener('hashchange', paint);
  addEventListener('popstate', () => setTimeout(paint));
  document.addEventListener('mm-language', () => setTimeout(paint));
  paint();
  document.body.append(bar);
})();
