// Search, filters, sorting and saved searches for the listing cards. Without it every card still shows.
(() => {
  const DAY = 86400000, FIRST = 12;
  const today = Date.parse(new Date(Date.now() + 7200000).toISOString().slice(0, 10)); // South African date
  const cards = [...document.querySelectorAll('.opp-card')];
  const daysLeft = c => c.dataset.date ? Math.round((Date.parse(c.dataset.date) - today) / DAY) : null;

  cards.forEach(card => {
    const n = daysLeft(card), tag = card.querySelector('.days-left');
    if (!tag || n === null || n > 14 || card.closest('[data-closed]')) return;
    tag.textContent = n < 0 ? 'Closed' : n === 0 ? 'Closes today' : n === 1 ? 'Closes tomorrow' : `${n} days left`;
    tag.hidden = false;
  });

  const form = document.getElementById('finder'), grid = document.querySelector('[data-list] .cards-grid');
  if (!form || !grid) return;
  form.hidden = false;
  const open = [...grid.children];
  const el = id => document.getElementById(id);
  const clean = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const text = new Map(open.map(c => [c, clean(c.textContent + ' ' + c.dataset.words)]));
  const read = (k, empty) => { try { const v = JSON.parse(localStorage.getItem(k)); return Array.isArray(v) ? v : empty; } catch { return empty; } };
  const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
  let all = false;

  const query = () => new URLSearchParams([...new FormData(form)].filter(([, v]) => String(v).trim()));
  const fill = params => {
    form.reset();
    for (const [k, v] of params) {
      const box = form.elements[k];
      if (!box) continue;
      if (box.type === 'checkbox') box.checked = true; else box.value = v;
    }
    if (['level', 'age', 'org', 'sort'].some(k => params.get(k))) el('more-filters').open = true;
  };

  const apply = () => {
    const f = Object.fromEntries(query()), ids = read('saoh_saved', []);
    const words = clean(f.q || '').split(/\s+/).filter(Boolean), age = Number(f.age || 0);
    const match = open.filter(c => {
      const n = daysLeft(c), d = c.dataset, levels = d.levels.split(' ').filter(Boolean);
      return (n === null || n >= 0)
        && words.every(w => text.get(c).includes(w))
        && (!f.type || f.type.split('|').includes(d.type))
        && (!f.prov || d.prov.includes('National') || d.prov.includes(f.prov))
        && (!f.level || levels.includes(f.level) || levels.includes('any'))
        && (!age || ((!d.min || age >= Number(d.min)) && (!d.max || age <= Number(d.max))))
        && (!f.org || d.org === f.org)
        && (!f.days || (n !== null && n <= Number(f.days)))
        && (!f.saved || ids.includes(d.id));
    });
    match.sort((a, b) => f.sort === 'new'
      ? b.dataset.added.localeCompare(a.dataset.added) || open.indexOf(a) - open.indexOf(b)
      : open.indexOf(a) - open.indexOf(b));
    const busy = [...query().keys()].some(k => k !== 'sort');
    const short = grid.dataset.short !== undefined && !busy && !all;
    open.forEach(c => { c.hidden = true; });
    match.forEach((c, i) => { grid.append(c); c.hidden = short && i >= FIRST; });
    el('finder-count').textContent = `${match.length} ${match.length === 1 ? 'listing' : 'listings'}`;
    el('finder-none').hidden = match.length > 0;
    el('finder-none').textContent = f.saved && !ids.length ? 'You have not saved any listings yet. Press Save on a listing to keep it here.' : 'No open listings match. Remove a filter or try a shorter word.';
    el('show-all').hidden = !short || match.length <= FIRST;
    el('show-all').textContent = `Show all ${match.length} listings`;
    el('save-search').hidden = !busy || Boolean(f.saved);
    const qs = query().toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  };

  // Saved searches: kept on this device
  const label = p => {
    const t = [...p].map(([k, v]) => { const b = form.elements[k]; return b?.options ? [...b.options].find(o => o.value === v)?.text : k === 'age' ? `age ${v}` : v; });
    return t.filter(Boolean).join(', ');
  };
  const chips = () => {
    const list = read('saoh_searches', []).filter(x => typeof x === 'string'), box = el('searches');
    box.hidden = !list.length;
    box.replaceChildren(...list.flatMap(q => {
      const p = new URLSearchParams(q), go = document.createElement('button'), no = document.createElement('button'), wrap = document.createElement('span');
      go.type = no.type = 'button'; go.textContent = label(p) || 'Search'; no.textContent = '×'; no.setAttribute('aria-label', `Delete saved search: ${go.textContent}`);
      go.addEventListener('click', () => { fill(p); apply(); });
      no.addEventListener('click', () => { write('saoh_searches', list.filter(x => x !== q)); chips(); });
      wrap.append(go, no);
      return [wrap];
    }));
  };
  el('save-search').addEventListener('click', () => {
    const q = query().toString(), list = read('saoh_searches', []);
    if (!list.includes(q)) write('saoh_searches', [q, ...list].slice(0, 8));
    chips();
  });

  form.addEventListener('input', apply);
  form.addEventListener('submit', e => { e.preventDefault(); document.activeElement?.blur(); });
  form.addEventListener('reset', () => setTimeout(apply));
  el('show-all').addEventListener('click', () => { all = true; apply(); });
  document.addEventListener('saved-changed', () => { if (form.elements.saved.checked) apply(); });
  fill(new URLSearchParams(location.search));
  chips();
  apply();
})();
