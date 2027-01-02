(() => {
  const SEND = 'https://script.google.com/macros/s/AKfycbznn-JcAPlAdP9_KXPLCf038GoFrAtpHkGCbjzghD4F6YiOkAKaShbW-63_168X2a3XHQ/exec'; // the web address of visits.gs. If it is empty, no visit is reported.
  const site = new URL(document.querySelector('link[rel=canonical]').href).hostname;
  if (location.hostname !== site) return;
  const key = 'mm-me', asked = new URLSearchParams(location.search).get('me');
  const mine = () => { try { return localStorage.getItem(key) === '1'; } catch { return false; } };
  if (asked === '1' || asked === '0') {
    try { asked === '1' ? localStorage.setItem(key, '1') : localStorage.removeItem(key); } catch {}
    const address = new URL(location.href), link = document.getElementById('lang');
    address.searchParams.delete('me');
    history.replaceState(history.state, '', address);
    if (link) link.search = address.search;
    const text = {
      en: { skipped: 'Done. Visits from this browser no longer send an email.', counted: 'Visits from this browser send an email.', failed: 'This browser blocks saving, so its visits still send an email.' },
      ar: { skipped: 'تمام. الزيارات من المتصفح ده مش هتبعت إيميل تاني.', counted: 'الزيارات من المتصفح ده بتبعت إيميل.', failed: 'المتصفح ده مانع الحفظ، فالزيارات منه لسه بتبعت إيميل.' }
    }[document.documentElement.lang === 'ar' ? 'ar' : 'en'];
    const note = document.createElement('p');
    note.setAttribute('role', 'status');
    note.style.cssText = 'position:fixed;inset:auto 18px 18px;z-index:30;width:fit-content;max-width:420px;margin:0 auto;padding:14px 20px;border-radius:6px;background:#fff;color:#3f151c;font:500 16px/1.6 Alexandria,system-ui,sans-serif;box-shadow:0 18px 50px #0009';
    document.body.append(note);
    note.textContent = mine() ? text.skipped : asked === '1' ? text.failed : text.counted;
    setTimeout(() => note.remove(), 9000);
  }
  if (mine()) return;
  let from = '';
  try { if (document.referrer) from = new URL(document.referrer).hostname; } catch {}
  if (!SEND || from === site) return;
  // One email a visit, not one a page.
  try {
    if (sessionStorage.getItem('mm-visit')) return;
    sessionStorage.setItem('mm-visit', '1');
  } catch {}
  fetch(SEND, { method: 'POST', mode: 'no-cors', credentials: 'omit', referrerPolicy: 'no-referrer', keepalive: true, body: JSON.stringify({ page: location.pathname, from }) }).catch(() => {});
})();
