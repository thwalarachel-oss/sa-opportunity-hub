// Search and filters for the listing cards. Without JavaScript every card still shows.
(() => {
  const DAY = 86400000;
  const now = new Date(Date.now() + 2 * 3600000); // South African time
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const cards = [...document.querySelectorAll('.opp-card')];

  const daysLeft = card => card.dataset.date ? Math.round((Date.parse(card.dataset.date) - today) / DAY) : null;

  cards.forEach(card => {
    const n = daysLeft(card), tag = card.querySelector('.days-left');
    if (!tag || n === null || n < 0 || n > 14) return;
    tag.textContent = n === 0 ? 'Closes today' : n === 1 ? 'Closes tomorrow' : `${n} days left`;
    tag.hidden = false;
  });

  const form = document.getElementById('finder');
  if (!form) return;
  form.hidden = false;
  const blocks = [...document.querySelectorAll('[data-block]')];
  const count = document.getElementById('finder-count');
  const none = document.getElementById('finder-none');
  const clean = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const text = new Map(cards.map(c => [c, clean(c.textContent)]));

  const apply = () => {
    const f = new FormData(form);
    const words = clean(f.get('q') || '').split(/\s+/).filter(Boolean);
    const type = f.get('type') || '', prov = f.get('prov') || '', days = Number(f.get('days') || 0);
    let shown = 0;
    cards.forEach(card => {
      const n = daysLeft(card), where = card.dataset.prov;
      const ok = words.every(w => text.get(card).includes(w))
        && (!type || type.split('|').includes(card.dataset.type))
        && (!prov || where.includes('National') || where.includes(prov))
        && (!days || (n !== null && n >= 0 && n <= days));
      card.hidden = !ok;
      if (ok) shown++;
    });
    blocks.forEach(b => { b.hidden = ![...b.querySelectorAll('.opp-card')].some(c => !c.hidden); });
    count.textContent = `${shown} ${shown === 1 ? 'listing' : 'listings'}`;
    none.hidden = shown > 0;
  };

  form.addEventListener('input', apply);
  form.addEventListener('submit', e => e.preventDefault());
  form.addEventListener('reset', () => setTimeout(apply));
  apply();
})();
