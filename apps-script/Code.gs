/**
 * MARS Planning — Google Sheets Bridge
 *
 * Script Properties required:
 *   SPREADSHEET_ID = target spreadsheet ID
 *   SYNC_TOKEN     = long random shared secret
 *
 * Deploy as Web App:
 *   Execute as: Me
 *   Access: Anyone (only if allowed by your Google account/admin policy)
 *
 * Never place SYNC_TOKEN in a public repository.
 */
function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    const props = PropertiesService.getScriptProperties();
    const expected = props.getProperty('SYNC_TOKEN');
    const spreadsheetId = props.getProperty('SPREADSHEET_ID');

    if (!expected || !spreadsheetId) {
      return json_({ok:false, error:'Missing SPREADSHEET_ID or SYNC_TOKEN Script Property.'});
    }

    const raw = (e && e.postData && e.postData.contents) ? e.postData.contents : '{}';
    const body = JSON.parse(raw);
    if (!body.token || !constantTimeEqual_(String(body.token), String(expected))) {
      return json_({ok:false, error:'Unauthorized'});
    }

    const ss = SpreadsheetApp.openById(spreadsheetId);
    const leadsSheet = ss.getSheetByName('All Leads');
    const dailySheet = ss.getSheetByName('Daily Reports');
    if (!leadsSheet || !dailySheet) {
      return json_({ok:false, error:'Required tabs not found: All Leads / Daily Reports'});
    }

    const incoming = Array.isArray(body.leads) ? body.leads : [];
    const lastRow = leadsSheet.getLastRow();
    const known = new Set();
    if (lastRow >= 2) {
      leadsSheet.getRange(2, 1, lastRow - 1, 1).getDisplayValues()
        .forEach(r => { if (r[0]) known.add(String(r[0])); });
    }

    const accepted = [];
    incoming.forEach(row => {
      if (!Array.isArray(row) || row.length !== 15) return;
      const id = String(row[0] || '');
      if (!id || known.has(id)) return;
      known.add(id);
      accepted.push(row);
    });

    if (accepted.length) {
      leadsSheet.getRange(leadsSheet.getLastRow() + 1, 1, accepted.length, 15)
        .setValues(accepted);
    }

    const summary = body.run_summary || {};
    dailySheet.appendRow([
      summary.date || new Date().toISOString(),
      Number(summary.total_new_leads || accepted.length),
      Number(summary.high || 0),
      Number(summary.medium || 0),
      Number(summary.low || 0),
      0,
      0,
      summary.note || 'Automated cloud run'
    ]);

    return json_({
      ok:true,
      accepted:accepted.length,
      received:incoming.length,
      duplicatesSkipped:incoming.length-accepted.length
    });
  } catch (err) {
    return json_({ok:false, error:String(err && err.message ? err.message : err)});
  } finally {
    try { lock.releaseLock(); } catch (ignored) {}
  }
}

function doGet() {
  return json_({ok:true, service:'MARS Planning Sheets Bridge', method:'POST'});
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function constantTimeEqual_(a, b) {
  if (a.length !== b.length) return false;
  let result = 0;
  for (let i = 0; i < a.length; i++) result |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return result === 0;
}
