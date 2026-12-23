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

    // Competitor Intelligence is kept separate from customer leads.
    const competitorRows = Array.isArray(body.competitors) ? body.competitors : [];
    if (competitorRows.length) {
      const competitorSheetName = 'Competitor Intelligence';
      let competitorSheet = ss.getSheetByName(competitorSheetName);
      if (!competitorSheet) competitorSheet = ss.insertSheet(competitorSheetName);
      const headers = [
        'Record ID','Checked Date (BDT)','Company','Category','Website',
        'Recent Web Activity','Recent Result Count','Recent Result Links',
        'Meta Ad Library Search','Meta Active Ad Count',
        'Google Ads Transparency Search','Google Active Ad Count',
        'Creative Notes','Offer / CTA','Search Error'
      ];
      if (competitorSheet.getMaxColumns() < headers.length) {
        competitorSheet.insertColumnsAfter(competitorSheet.getMaxColumns(), headers.length - competitorSheet.getMaxColumns());
      }
      if (competitorSheet.getLastRow() === 0) competitorSheet.setFrozenRows(1);
      // Keep a stable 15-column schema, including when upgrading an older 12-column tab.
      competitorSheet.getRange(1,1,1,headers.length).setValues([headers]);
      const existingLast = competitorSheet.getLastRow();
      const existingIds = {};
      if (existingLast >= 2) {
        competitorSheet.getRange(2,1,existingLast-1,1).getDisplayValues()
          .forEach((r, i) => { if (r[0]) existingIds[String(r[0])] = i + 2; });
      }
      const rowsToAppend = [];
      competitorRows.forEach(c => {
        if (!c || !c.record_id) return;
        const values = [
          c.record_id, c.checked_date_bdt || '', c.company || '', c.category || '',
          c.website || '', c.recent_web_activity || '', Number(c.recent_result_count || 0),
          c.recent_result_links || '', c.meta_ad_library_search || '',
          c.meta_active_ad_count || 'MANUAL CHECK REQUIRED',
          c.google_ads_transparency_search || '',
          c.google_active_ad_count || 'MANUAL CHECK REQUIRED',
          c.creative_notes || '', c.offer_or_cta || '', c.search_error || ''
        ];
        if (existingIds[String(c.record_id)]) {
          competitorSheet.getRange(existingIds[String(c.record_id)],1,1,15).setValues([values]);
        } else {
          rowsToAppend.push(values);
          existingIds[String(c.record_id)] = -1;
        }
      });
      if (rowsToAppend.length) {
        competitorSheet.getRange(competitorSheet.getLastRow()+1,1,rowsToAppend.length,15)
          .setValues(rowsToAppend);
      }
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
