(() => {
  const site = 'imostafamahmoud.vercel.app';
  if (location.hostname !== site) return;
  let ref = 'direct';
  try {
    if (document.referrer) ref = new URL(document.referrer).hostname === site ? 'internal' : document.referrer;
  } catch {}
  const query = new URLSearchParams({ path: location.pathname, ref, t: Date.now() });
  new Image().src = 'https://halim99-n8n.hf.space/webhook/222eeba8-5396-4812-967e-9ebcda934f20?' + query;
})();
