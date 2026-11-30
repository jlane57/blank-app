/**
 * News Archive web app for the Harrison XC site.
 *
 * Lets the website read, add, edit and delete rows of the "News Archive" tab
 * WITHOUT a Google Cloud service account. It runs as the spreadsheet owner, so
 * it is protected by a long secret that only this script and the Streamlit
 * secrets know. Install steps are in GOOGLE_SETUP.md.
 *
 * Layout it expects (row 1 = note, row 2 = headers, articles from row 3):
 *   A News Title | B Publication Date | C Image URL | D Meet Tags | E Author | F Story
 *
 * Safety: it only ever touches rows 3+ of that one tab; every write is stored as
 * plain text (so "=..." can never become a formula); edits and deletes are
 * refused if the row no longer holds what the website saw.
 */
const SHEET_NAME = "News Archive";
const HEADER_ROW = 2;
const WIDTH = 6;
const MAX_LENGTHS = [160, 60, 600, 64, 160, 5000];

function doPost(e) {
  let payload;
  try {
    payload = JSON.parse(e.postData.contents);
  } catch (error) {
    return respond({ ok: false, error: "bad_request" });
  }
  const secret = PropertiesService.getScriptProperties().getProperty("NEWS_SECRET");
  if (!secret || typeof payload.secret !== "string" || payload.secret !== secret) {
    return respond({ ok: false, error: "denied" });
  }

  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SHEET_NAME);
    if (!sheet) {
      return respond({ ok: false, error: "missing_tab" });
    }
    switch (payload.action) {
      case "list":
        return respond({ ok: true, rows: listRows(sheet) });
      case "append":
        return appendRow(sheet, cleanValues(payload.values));
      case "update":
        return changeRow(sheet, payload.row, payload.expected, cleanValues(payload.values));
      case "delete":
        return changeRow(sheet, payload.row, payload.expected, null);
      default:
        return respond({ ok: false, error: "bad_action" });
    }
  } catch (error) {
    return respond({ ok: false, error: "failed" });
  } finally {
    lock.releaseLock();
  }
}

function cleanValues(values) {
  if (!Array.isArray(values) || values.length !== WIDTH) {
    throw new Error("bad values");
  }
  return values.map(function (value, index) {
    return String(value === null || value === undefined ? "" : value)
      .replace(/\r\n?/g, "\n")
      .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u2028\u2029]/g, "")
      .trim()
      .slice(0, MAX_LENGTHS[index]);
  });
}

function rowsOf(sheet) {
  const last = sheet.getLastRow();
  if (last <= HEADER_ROW) {
    return [];
  }
  const values = sheet
    .getRange(HEADER_ROW + 1, 1, last - HEADER_ROW, WIDTH)
    .getDisplayValues();
  return values.map(function (row, index) {
    return { row: HEADER_ROW + 1 + index, values: row };
  });
}

function isBlank(values) {
  return values.every(function (value) {
    return String(value).trim() === "";
  });
}

function listRows(sheet) {
  return rowsOf(sheet).filter(function (item) {
    return !isBlank(item.values);
  });
}

function writeRow(sheet, rowNumber, values) {
  const range = sheet.getRange(rowNumber, 1, 1, WIDTH);
  range.setNumberFormat("@"); // plain text: no formulas, no date conversion
  range.setValues([values]);
}

function appendRow(sheet, values) {
  const used = listRows(sheet);
  const target = used.length ? used[used.length - 1].row + 1 : HEADER_ROW + 1;
  if (target > sheet.getMaxRows()) {
    sheet.insertRowsAfter(sheet.getMaxRows(), 1);
  }
  writeRow(sheet, target, values);
  return respond({ ok: true, row: target });
}

function changeRow(sheet, rowNumber, expected, newValues) {
  if (
    typeof rowNumber !== "number" ||
    rowNumber % 1 !== 0 ||
    rowNumber <= HEADER_ROW ||
    rowNumber > sheet.getLastRow() ||
    !Array.isArray(expected) ||
    expected.length !== WIDTH
  ) {
    return respond({ ok: false, error: "bad_request" });
  }
  const current = sheet.getRange(rowNumber, 1, 1, WIDTH).getDisplayValues()[0];
  const same = current.every(function (value, index) {
    return String(value).trim() === String(expected[index]).trim();
  });
  if (!same) {
    return respond({ ok: false, error: "changed" });
  }
  if (newValues === null) {
    sheet.deleteRow(rowNumber);
  } else {
    writeRow(sheet, rowNumber, newValues);
  }
  return respond({ ok: true });
}

function respond(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload)).setMimeType(
    ContentService.MimeType.JSON
  );
}
