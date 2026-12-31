/* Email alerts for SA Opportunity Hub. Runs in your own Google account.
   People choose topics, confirm by email, and can unsubscribe from every message.
   Setup: see README.md in this folder. */
const SITE = 'https://www.saopportunity.co.za';
const TAB = 'Alerts';
const HEAD = ['email', 'topics', 'province', 'closing', 'status', 'token', 'asked_at', 'confirmed_at', 'last_sent', 'stopped_at'];
const TOPICS = { bursaries: 'Bursaries', jobs: 'Jobs', learnerships: 'Learnerships and internships', funding: 'Business funding', tenders: 'Tenders' };
const PROVINCES = ['Eastern Cape', 'Free State', 'Gauteng', 'KwaZulu-Natal', 'Limpopo', 'Mpumalanga', 'Northern Cape', 'North West', 'Western Cape'];

/** Run this once by hand. It makes the tab and the weekly timer. */
function setup() {
  sheet_();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'sendWeekly').forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('sendWeekly').timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(7).create();
}

function sheet_() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  let s = book.getSheetByName(TAB);
  if (!s) { s = book.insertSheet(TAB); s.appendRow(HEAD); s.setFrozenRows(1); }
  return s;
}

const rows_ = s => s.getDataRange().getValues().slice(1).map((r, i) => Object.assign({ row: i + 2 }, Object.fromEntries(HEAD.map((h, j) => [h, r[j]]))));
const set_ = (s, row, changes) => Object.keys(changes).forEach(k => s.getRange(row, HEAD.indexOf(k) + 1).setValue(changes[k]));
const esc_ = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const today_ = () => Utilities.formatDate(new Date(), 'Africa/Johannesburg', 'yyyy-MM-dd');

function reply_(title, html) {
  return HtmlService.createHtmlOutput(`<div style="font:17px/1.6 system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 20px;color:#0F172A"><h1 style="font-size:26px;line-height:1.2">${esc_(title)}</h1><p>${html}</p><p><a href="${SITE}/" target="_top">Back to SA Opportunity Hub</a></p></div>`).setTitle(title);
}

/** The sign-up form on the website posts here. */
function doPost(e) {
  const p = (e && e.parameters) || {}, one = k => String((p[k] || [''])[0]).trim();
  const done = reply_('Check your email', 'If the address is right, we have sent you a link. Open it to start your alerts.');
  if (one('website')) return done; // hidden box that only bots fill in
  const email = one('email').toLowerCase(), topics = (p.topic || []).filter(t => TOPICS[t]);
  if (!/^[^\s@<>"',=+][^\s@<>"',]*@[^\s@<>"',]+\.[a-z]{2,}$/.test(email) || email.length > 120) return reply_('Please check your email address', 'It does not look right. Go back and try again.');
  if (one('consent') !== 'yes') return reply_('We need your permission', 'Go back and tick the box so that we may email you.');
  if (!topics.length) return reply_('Choose at least one topic', 'Go back and tick what you want to hear about.');

  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const s = sheet_(), all = rows_(s), old = all.find(r => r.email === email), now = new Date();
    const hour = all.filter(r => r.asked_at && now - new Date(r.asked_at) < 3600000).length;
    if ((old && old.asked_at && now - new Date(old.asked_at) < 600000) || hour >= 30 || MailApp.getRemainingDailyQuota() < 5) return done; // stops people using the form to flood an inbox
    const token = Utilities.getUuid();
    const wish = { topics: topics.join(' '), province: PROVINCES.includes(one('province')) ? one('province') : '', closing: one('closing') === '1' ? 'yes' : 'no' };
    // An active subscriber keeps their old choices until they confirm the new ones
    if (old && old.status === 'active') PropertiesService.getScriptProperties().setProperty('new_' + token, JSON.stringify(Object.assign({ email }, wish)));
    if (old) set_(s, old.row, old.status === 'active' ? { asked_at: now } : Object.assign({ status: 'waiting', token, asked_at: now }, wish));
    else s.appendRow([email, wish.topics, wish.province, wish.closing, 'waiting', token, now, '', '', '']);
    const link = `${ScriptApp.getService().getUrl()}?a=confirm&t=${token}`;
    MailApp.sendEmail({ to: email, name: 'SA Opportunity Hub', subject: 'Confirm your opportunity alerts',
      body: `Someone asked for weekly South African opportunity alerts for this address.\n\nTo start them, open this link:\n${link}\n\nIf it was not you, do nothing and we will not write again.` });
  } finally { lock.releaseLock(); }
  return done;
}

/** Links in the emails open here. The page asks for one press, so that email scanners cannot confirm or cancel for someone. */
function doGet(e) {
  const p = (e && e.parameter) || {}, token = String(p.t || '');
  if (!/^[0-9a-f-]{36}$/.test(token) || !['confirm', 'stop'].includes(p.a)) return reply_('SA Opportunity Hub alerts', 'Sign up on our website.');
  if (p.go !== '1') {
    const yes = p.a === 'confirm';
    return reply_(yes ? 'Start your alerts?' : 'Stop your alerts?', `<a style="display:inline-block;background:#0B192C;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:700" target="_top" href="${esc_(ScriptApp.getService().getUrl())}?a=${p.a}&t=${token}&go=1">${yes ? 'Yes, start them' : 'Yes, stop them'}</a>`);
  }
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const s = sheet_(), all = rows_(s), props = PropertiesService.getScriptProperties(), wish = JSON.parse(props.getProperty('new_' + token) || 'null');
    const r = wish ? all.find(x => x.email === wish.email && x.status === 'active') : all.find(x => x.token === token);
    if (!r) return reply_('This link no longer works', 'Please sign up again on our website.');
    if (p.a === 'stop') { set_(s, r.row, { status: 'stopped', stopped_at: new Date() }); return reply_('Your alerts have stopped', 'We will not email you again. You can sign up again at any time.'); }
    if (r.status === 'stopped') return reply_('This link no longer works', 'You stopped these alerts. Sign up again on our website if you want them back.');
    if (wish) { set_(s, r.row, { topics: wish.topics, province: wish.province, closing: wish.closing }); props.deleteProperty('new_' + token); }
    else if (r.status !== 'active') set_(s, r.row, { status: 'active', confirmed_at: new Date() });
    return reply_('Your alerts are on', 'We email you on Mondays when there is something that matches your choices.');
  } finally { lock.releaseLock(); }
}

/** What one person should get today. */
function pick_(person, listings, today) {
  const topics = String(person.topics).split(' '), since = person.last_sent ? day_(person.last_sent) : '';
  const soon = Utilities.formatDate(new Date(new Date(today + 'T12:00:00Z').getTime() + 10 * 86400000), 'Africa/Johannesburg', 'yyyy-MM-dd');
  const mine = listings.filter(o => topics.includes(o.type) && (!o.closes || o.closes >= today)
    && (!person.province || o.province.includes('National') || o.province.includes(person.province)));
  const fresh = mine.filter(o => !since || o.added > since).slice(0, 15);
  const closing = person.closing === 'yes' ? mine.filter(o => o.closes && o.closes <= soon && !fresh.includes(o)).slice(0, 10) : [];
  return { fresh, closing };
}
const day_ = v => v instanceof Date ? Utilities.formatDate(v, 'Africa/Johannesburg', 'yyyy-MM-dd') : String(v).slice(0, 10);

function sendWeekly() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const s = sheet_(), today = today_();
    const listings = JSON.parse(UrlFetchApp.fetch(`${SITE}/data/listings.json`).getContentText());
    for (const r of rows_(s)) {
      if (r.status !== 'active' || (r.last_sent && day_(r.last_sent) === today)) continue;
      if (MailApp.getRemainingDailyQuota() < 5) { console.warn('Daily email limit reached. The rest wait until next week.'); break; }
      const { fresh, closing } = pick_(r, listings, today);
      if (!fresh.length && !closing.length) continue;
      const stop = `${ScriptApp.getService().getUrl()}?a=stop&t=${r.token}`;
      const line = o => `<li style="margin:0 0 14px"><a href="${esc_(o.url)}" style="font-weight:700;color:#0B192C">${esc_(o.title)}</a><br>${o.closes ? `Closes ${esc_(o.closes)}` : 'No fixed closing date'} &middot; ${esc_(o.province)}</li>`;
      const block = (t, list) => list.length ? `<h2 style="font-size:19px">${t}</h2><ul style="padding-left:18px">${list.map(line).join('')}</ul>` : '';
      const plain = (t, list) => list.length ? `${t}\n${list.map(o => `- ${o.title} (${o.closes ? 'closes ' + o.closes : 'no fixed closing date'})\n  ${o.url}`).join('\n')}\n\n` : '';
      MailApp.sendEmail({ to: r.email, name: 'SA Opportunity Hub', subject: fresh.length ? `${fresh.length} new ${fresh.length === 1 ? 'opportunity' : 'opportunities'} for you` : 'Closing soon',
        body: `${plain('New for you', fresh)}${plain('Closing soon', closing)}Never pay to apply.\n\nStop these emails: ${stop}`,
        htmlBody: `<div style="font:16px/1.6 Arial,sans-serif;max-width:600px;color:#0F172A">${block('New for you', fresh)}${block('Closing soon', closing)}<p>Never pay to apply. Always confirm on the official website.</p><p style="font-size:14px;color:#475569">You asked for this at saopportunity.co.za. <a href="${esc_(stop)}">Stop these emails</a></p></div>` });
      set_(s, r.row, { last_sent: today });
    }
  } finally { lock.releaseLock(); }
}
