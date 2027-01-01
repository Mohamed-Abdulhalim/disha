// Receives requests from www.ldsolutions.win, adds them to a Google Sheet and emails the owner.
// Run setUp once, then deploy as a web app: execute as me, access for anyone.
const TO = 'mostafamahmoud@ldsolutions.win';
const COLUMNS = ['Received', 'Status', 'Request', 'About', 'Name', 'Company', 'Job title', 'Reply by', 'Phone', 'Email', 'People', 'When', 'Needs', 'Goal', 'Format', 'Other details', 'Site language', 'My notes'];
const STATUSES = ['New', 'Contacted', 'Proposal sent', 'Won', 'Lost'];
const KINDS = { company: 'Company proposal', ai: 'AI for managers', team: 'Team session', course: 'Individual course', other: 'Something else' };
const REPLIES = ['WhatsApp', 'Phone call', 'Email'];
const LIMIT = 40; // requests an hour

function setUp() {
  const store = PropertiesService.getScriptProperties();
  if (store.getProperty('sheet')) return Logger.log('Already set up: ' + SpreadsheetApp.openById(store.getProperty('sheet')).getUrl());
  const book = SpreadsheetApp.create('Website requests'), sheet = book.getSheets()[0];
  sheet.setName('Requests');
  sheet.getRange(1, 1, 1, COLUMNS.length).setValues([COLUMNS]).setFontWeight('bold').setBackground('#0d4a50').setFontColor('#ffffff');
  sheet.setFrozenRows(1);
  sheet.getRange(2, 2, sheet.getMaxRows() - 1, 1).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(STATUSES, true).build());
  sheet.getRange(2, 1, sheet.getMaxRows() - 1, 1).setNumberFormat('d mmm yyyy, h:mm am/pm');
  sheet.getRange(2, 3, sheet.getMaxRows() - 1, COLUMNS.length - 2).setNumberFormat('@').setVerticalAlignment('top');
  [14, 16, 18].forEach(c => sheet.setColumnWidth(c, 300).getRange(2, c, sheet.getMaxRows() - 1, 1).setWrap(true));
  store.setProperty('sheet', book.getId());
  MailApp.sendEmail(TO, 'Website requests are ready', 'Each new request will be added here:\n' + book.getUrl());
  Logger.log('Ready: ' + book.getUrl());
}

function doPost(e) {
  try {
    const raw = e.postData.contents;
    if (raw.length > 20000) return answer(false);
    const data = JSON.parse(raw);
    if (data.website || Number(data.seconds) < 3) return answer(true); // filled in by a robot
    const x = key => String(data[key] == null ? '' : data[key]).trim().slice(0, 3000);
    if (!KINDS[x('kind')] || !x('name') || !REPLIES.includes(x('reply')) || !(x('phone') || x('email'))) return answer(false);
    if (busy()) return answer(false);
    const about = x('which') || x('course') || x('topic');
    const other = [['Experience', x('level')], ['Times', x('times')], ['Approved AI tool', x('tool')], ['Training language', x('language')]].filter(r => r[1]).map(r => r.join(': ')).join('\n');
    const row = [new Date(), 'New', KINDS[x('kind')], about, x('name'), x('company'), x('job'), x('reply'), x('phone'), x('email'), x('people'), x('when'), x('need'), x('goal'), x('format'), other, x('site'), ''];
    const book = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('sheet')), lock = LockService.getScriptLock();
    lock.waitLock(20000);
    try {
      const sheet = book.getSheetByName('Requests'), at = sheet.getLastRow() + 1;
      if (at > sheet.getMaxRows()) sheet.insertRowsAfter(sheet.getMaxRows(), 100);
      sheet.getRange(at, 1, 1, row.length).setValues([row.map(plain)]);
      SpreadsheetApp.flush();
    } finally { lock.releaseLock(); }
    try { tell(row, book.getUrl()); } catch (error) { console.error(error); } // the request is already in the sheet
    return answer(true);
  } catch (error) {
    console.error(error);
    return answer(false);
  }
}

// Keeps visitors' text from running as a formula.
function plain(value) {
  return typeof value === 'string' && /^[=+\-@\t\r]/.test(value) ? "'" + value : value;
}

function busy() {
  const cache = CacheService.getScriptCache(), key = 'h' + Math.floor(Date.now() / 3600000), count = Number(cache.get(key)) + 1;
  cache.put(key, String(count), 3700);
  return count > LIMIT;
}

function tell(row, url) {
  const lines = COLUMNS.map((name, i) => [name, row[i]]).slice(2, 17).filter(r => r[1]).map(r => r[0] + ': ' + r[1]);
  const phone = row[8].replace(/[^\d]/g, '').replace(/^00/, '').replace(/^0(?=1\d{9}$)/, '20');
  if (phone) lines.push('', 'WhatsApp: https://wa.me/' + phone);
  lines.push('', 'All requests: ' + url);
  const options = { name: 'Website requests' };
  if (/^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]{2,}$/.test(row[9])) options.replyTo = row[9];
  MailApp.sendEmail(TO, ('New request: ' + row[2] + ', ' + (row[5] || row[4])).replace(/\s+/g, ' ').slice(0, 150), lines.join('\n'), options);
}

function answer(ok) {
  return ContentService.createTextOutput(JSON.stringify({ ok })).setMimeType(ContentService.MimeType.JSON);
}
