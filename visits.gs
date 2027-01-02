// Emails Mostafa when someone visits www.ldsolutions.win. It is told the first page and the site the visitor came from, and keeps nothing.
// Run setUp once, then deploy as a web app: execute as me, access for anyone.
const TO = 'mostafamahmoud@ldsolutions.win';
const SITE = 'https://www.ldsolutions.win';
const KEEP = 60; // Google allows about 100 emails a day for all scripts together. These stay free for requests and community posts.

function setUp() {
  MailApp.sendEmail(TO, 'Visitor emails are ready', 'This script can now email you when someone visits ' + SITE + '.', { name: 'Website visits' });
  Logger.log('Ready. A test email is on its way to ' + TO);
}

function doPost(e) {
  try {
    const raw = e.postData.contents;
    if (raw.length > 1000) return answer(false);
    const data = JSON.parse(raw), page = String(data.page || ''), from = String(data.from || '');
    if (!/^\/[a-z0-9\/.-]{0,150}$/i.test(page) || !/^[a-z0-9.-]{0,150}$/i.test(from)) return answer(false);
    const left = MailApp.getRemainingDailyQuota();
    if (left <= KEEP) return answer(false);
    const lines = ['First page: ' + SITE + page, 'Came from: ' + (from || 'typed the address, or not known')];
    if (left === KEEP + 1) lines.push('', 'This is the last visitor email for today, to leave room for request emails.');
    MailApp.sendEmail(TO, 'Website visit: ' + page, lines.join('\n'), { name: 'Website visits' });
    return answer(true);
  } catch (error) {
    console.error(error);
    return answer(false);
  }
}

function answer(ok) {
  return ContentService.createTextOutput(JSON.stringify({ ok })).setMimeType(ContentService.MimeType.JSON);
}
