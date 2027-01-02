// The community page of www.ldsolutions.win: receives posts and votes, keeps them in a Google Sheet, and gives the page only what is approved.
// Run setUp once, then deploy as a web app: execute as me, access for anyone.
// To show a post, choose Approved in its Status. To take it off the page, choose Hidden.
const TO = 'mostafamahmoud@ldsolutions.win';
const POSTS = ['Received', 'Status', 'Kind', 'Question', 'Name', 'Job title', 'Post', 'Our reply (shown)', 'May use in an article', 'Email (private)', 'Site language', 'My notes'];
const VOTES = ['Question', 'Option 1', 'Option 2', 'Option 3', 'Option 4'];
const LIMIT = { post: 20, vote: 400 }; // accepted in an hour

function setUp() {
  const store = PropertiesService.getScriptProperties();
  if (store.getProperty('sheet')) return Logger.log('Already set up: ' + book().getUrl());
  const file = SpreadsheetApp.create('Website community'), posts = file.getSheets()[0].setName('Posts'), votes = file.insertSheet('Votes');
  [[posts, POSTS], [votes, VOTES]].forEach(([s, c]) => { s.getRange(1, 1, 1, c.length).setValues([c]).setFontWeight('bold').setBackground('#6a2230').setFontColor('#ffffff'); s.setFrozenRows(1); });
  const n = posts.getMaxRows() - 1;
  posts.getRange(2, 2, n, 1).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(['New', 'Approved', 'Hidden'], true).build());
  posts.getRange(2, 1, n, 1).setNumberFormat('d mmm yyyy, h:mm am/pm');
  posts.getRange(2, 3, n, POSTS.length - 2).setNumberFormat('@').setVerticalAlignment('top');
  [7, 8].forEach(c => posts.setColumnWidth(c, 380).getRange(2, c, n, 1).setWrap(true));
  store.setProperty('sheet', file.getId());
  Logger.log('Ready: ' + file.getUrl());
}
function book() { return SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('sheet')); }
function answer(x) { return ContentService.createTextOutput(JSON.stringify(x)).setMimeType(ContentService.MimeType.JSON); }
// Keeps visitors' text from running as a formula.
function plain(v) { return typeof v === 'string' && /^[=+\-@\t\r]/.test(v) ? "'" + v : v; }
function rows(name, width) { const s = book().getSheetByName(name), n = s.getLastRow() - 1; return n < 1 ? [] : s.getRange(2, 1, n, width).getValues(); }
function busy(kind) {
  const cache = CacheService.getScriptCache(), key = kind + Math.floor(Date.now() / 3600000), count = Number(cache.get(key)) + 1;
  cache.put(key, String(count), 3700);
  return count > LIMIT[kind];
}

// What everyone may see: approved posts without emails or notes, and the vote counts.
function doGet() {
  try {
    const posts = rows('Posts', POSTS.length).filter(r => r[1] === 'Approved' && r[6]).slice(-200).reverse()
      .map(r => ({ at: new Date(r[0]).toISOString().slice(0, 10), kind: r[2] === 'Idea' ? 'idea' : 'answer', q: String(r[3]), name: String(r[4]), job: String(r[5]), text: String(r[6]), reply: String(r[7]) }));
    const votes = {};
    rows('Votes', 5).forEach(r => votes[r[0]] = r.slice(1, 5).map(Number));
    return answer({ ok: true, posts, votes });
  } catch (error) { console.error(error); return answer({ ok: false }); }
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    if (e.postData.contents.length > 8000) return answer({ ok: false });
    const d = JSON.parse(e.postData.contents), x = (k, n) => String(d[k] == null ? '' : d[k]).trim().slice(0, n), q = /^w\d{2,3}$/.test(d.q) ? d.q : '';
    if (d.do === 'vote') {
      const pick = Number(d.pick);
      if (!q || ![0, 1, 2, 3].includes(pick) || busy('vote')) return answer({ ok: false });
      lock.waitLock(20000);
      const s = book().getSheetByName('Votes'), all = rows('Votes', 5); let at = all.findIndex(r => r[0] === q);
      if (at < 0) { if (all.length > 300) return answer({ ok: false }); at = all.length; all.push([q, 0, 0, 0, 0]); }
      const row = all[at]; row[pick + 1] = Number(row[pick + 1]) + 1;
      s.getRange(at + 2, 1, 1, 5).setValues([row]); SpreadsheetApp.flush();
      return answer({ ok: true, votes: row.slice(1, 5).map(Number) });
    }
    if (d.do !== 'post') return answer({ ok: false });
    if (d.website || Number(d.seconds) < 3) return answer({ ok: true }); // filled in by a robot
    const idea = d.kind === 'idea';
    if (!x('name', 60) || x('text', 800).length < 5 || (!idea && !q) || busy('post')) return answer({ ok: false });
    const row = [new Date(), 'New', idea ? 'Idea' : 'Answer', idea ? '' : q, x('name', 60), x('job', 80), x('text', 800), '', d.article === true ? 'Yes' : 'No', x('email', 160), d.site === 'Arabic' ? 'Arabic' : 'English', ''];
    lock.waitLock(20000);
    const b = book(), s = b.getSheetByName('Posts'), at = s.getLastRow() + 1;
    if (at > s.getMaxRows()) s.insertRowsAfter(s.getMaxRows(), 100);
    s.getRange(at, 1, 1, row.length).setValues([row.map(plain)]); SpreadsheetApp.flush();
    try { MailApp.sendEmail(TO, 'New community post from ' + row[4].replace(/\s+/g, ' '), row[2] + '\n\n' + row[6] + '\n\nTo show it, choose Approved in the Status column:\n' + b.getUrl(), { name: 'Website community' }); } catch (error) { console.error(error); }
    return answer({ ok: true });
  } catch (error) { console.error(error); return answer({ ok: false }); } finally { lock.releaseLock(); }
}
