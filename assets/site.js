// Menu, saved listings and forms. Every page works without this file, except the forms.
(() => {
  const FORM_URL = 'https://script.google.com/macros/s/AKfycbzPjG0ZHwCIbw-NnwzrpPdrRRnT-kOzAuZCodd2CGc2V8VxT8NONXTTcKwC_wVyY9yh/exec';
  const store = {
    get(key, empty) { try { return JSON.parse(localStorage.getItem(key)) ?? empty; } catch { return empty; } },
    set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } },
  };

  const menu = document.getElementById('menu'), button = document.querySelector('.menu-btn');
  if (menu && button) {
    document.documentElement.classList.add('js');
    button.hidden = false;
    const open = yes => { menu.classList.toggle('open', yes); button.setAttribute('aria-expanded', yes); };
    button.addEventListener('click', () => open(!menu.classList.contains('open')));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.classList.contains('open')) { open(false); button.focus(); } });
  }

  // Saved listings stay on this device only
  const saved = () => { const v = store.get('saoh_saved', []); return Array.isArray(v) ? v : []; };
  const paint = () => {
    const ids = saved(), n = document.getElementById('saved-count');
    if (n) n.textContent = ids.length ? `(${ids.length})` : '';
    document.querySelectorAll('[data-save]').forEach(b => {
      const on = ids.includes(b.dataset.save);
      b.hidden = false; b.setAttribute('aria-pressed', on); b.textContent = on ? 'Saved' : 'Save';
    });
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-save]');
    if (!b) return;
    const ids = saved(), id = b.dataset.save;
    store.set('saoh_saved', ids.includes(id) ? ids.filter(x => x !== id) : [...ids, id]);
    paint();
    document.dispatchEvent(new Event('saved-changed'));
  });
  paint();

  // A page can be a few hours older than the closing time
  document.querySelectorAll('[data-closes]').forEach(el => {
    const today = new Date(Date.now() + 7200000).toISOString().slice(0, 10);
    if (el.dataset.closes < today) { el.textContent = 'This listing has closed'; document.querySelectorAll('[data-open-only]').forEach(x => { x.hidden = true; }); }
  });

  // Forms go to the site owner's private Google Sheet. The reply is hidden from the page, so we only know it was sent.
  const started = Date.now();
  document.querySelectorAll('form[data-send]').forEach(form => {
    const say = (kind, text) => { const s = form.querySelector('[role=status]'); s.className = `status-banner ${kind}`; s.textContent = text; };
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const f = Object.fromEntries(new FormData(form));
      if (f.website || Date.now() - started < 2000) return say('success', form.dataset.thanks); // almost always a bot
      const last = Number(store.get('saoh_sent', 0));
      if (Date.now() - last < 20000) return say('error', 'Please wait a few seconds, then try again.');
      const body = form.dataset.send === 'subscriber'
        ? { type: 'subscriber', email: f.email.trim(), consent: true }
        : { type: 'advertiser', businessName: (f.name || 'Not given').trim(), email: (f.email || 'not given').trim(), promoType: f.kind || form.dataset.send,
            message: [form.dataset.about, f.reason, f.message].filter(Boolean).join(' | ').slice(0, 2000) };
      const go = form.querySelector('[type=submit]');
      go.disabled = true; say('success', 'Sending...');
      try {
        await fetch(FORM_URL, { method: 'POST', mode: 'no-cors', body: JSON.stringify(body) });
        store.set('saoh_sent', Date.now());
        form.reset(); say('success', form.dataset.thanks);
      } catch { say('error', 'Could not send. Check your connection and try again.'); }
      go.disabled = false;
    });
  });
})();
