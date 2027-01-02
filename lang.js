(() => {
  const root = document.documentElement, link = document.getElementById('lang'), sweep = document.getElementById('sweep');
  const calm = matchMedia('(prefers-reduced-motion:reduce)');
  const names = ['href', 'src', 'hreflang', 'lang', 'content', 'alt', 'aria-label', 'label'];
  const wanted = () => /^\/ar(\/|$)/.test(location.pathname) ? 'ar' : 'en';
  const keep = () => { if (location.search) link.search = location.search; };
  const turn = () => {
    if (root.lang === wanted()) return;
    root.lang = wanted();
    root.dir = root.lang === 'ar' ? 'rtl' : 'ltr';
    for (const e of document.querySelectorAll('[data-other]')) [e.textContent, e.dataset.other] = [e.dataset.other, e.textContent];
    for (const name of names) for (const e of document.querySelectorAll(`[data-other-${name}]`)) {
      const now = e.getAttribute(name);
      e.setAttribute(name, e.getAttribute(`data-other-${name}`));
      e.setAttribute(`data-other-${name}`, now);
    }
    keep();
    document.dispatchEvent(new Event('mm-language'));
  };
  const curtain = async change => {
    if (!sweep || calm.matches) return change();
    const halves = [...sweep.children];
    const move = (from, to, duration, easing) => Promise.all(halves.map((half, i) => half.animate({ transform: [from, to].map(x => `translateX(${(i ? 1 : -1) * x}%)`) }, { duration, easing, fill: 'forwards' }).finished));
    sweep.style.visibility = 'visible';
    try {
      await move(102, 0, 420, 'cubic-bezier(.5,0,.3,1)');
      change();
      await new Promise(done => setTimeout(done, 90));
      await move(0, 102, 700, 'cubic-bezier(.6,0,.2,1)');
    } finally {
      sweep.style.visibility = '';
      halves.forEach(half => half.getAnimations().forEach(x => x.cancel()));
    }
  };
  let busy = false;
  link.addEventListener('click', async e => {
    if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    if (busy) return;
    busy = true;
    const to = link.pathname + location.search + location.hash;
    try { await curtain(() => { history.pushState(null, '', to); turn(); }); }
    finally { busy = false; }
  });
  addEventListener('popstate', turn);
  keep();
})();
