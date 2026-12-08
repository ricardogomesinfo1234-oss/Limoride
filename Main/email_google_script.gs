// LIMORIDE: haruka email (kodigu OTP) husi Gmail rasik. GRATIS (~100 email/loron).
// 1. script.google.com > New project > hamoos kódigu hotu > tempel kódigu ne'e.
// 2. Troka SEGREDU ho segredu hanesan iha .env (GOOGLE_SCRIPT_SEGREDU).
// 3. Deploy > New deployment > tipu "Web app" > Execute as: Me > Who has access: Anyone > Deploy > Authorize.
// 4. Kopia "Web app URL" (remata ho /exec) ba .env (GOOGLE_SCRIPT_URL).
var SEGREDU = 'TROKA-HO-SEGREDU-IHA-ENV';

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
    if (d.segredu !== SEGREDU) return resposta({ ok: false, erro: 'segredu la loos' });
    var opsaun = { name: d.naran || 'LIMORIDE' };
    if (d.html) opsaun.htmlBody = d.html;
    if (d.cc) opsaun.cc = d.cc;
    if (d.bcc) opsaun.bcc = d.bcc;
    if (d.replyTo) opsaun.replyTo = d.replyTo;
    MailApp.sendEmail(d.to, d.subject, d.text || '', opsaun);
    return resposta({ ok: true, resta: MailApp.getRemainingDailyQuota() });
  } catch (err) {
    return resposta({ ok: false, erro: String(err) });
  }
}

function resposta(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

// Koko iha editor (Run > testu): haruka email ba ita-nia Gmail rasik no husu autorizasaun
function testu() {
  MailApp.sendEmail(Session.getActiveUser().getEmail(), 'Tes LIMORIDE', 'Email husi Google Apps Script la\'o ona.');
}
