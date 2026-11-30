"""News storage.

News lives in the "News Archive" tab of the team spreadsheet:

    row 1  caution note (never touched)
    row 2  headers: News Title | Publication Date | Image URL | Meet Tags | Author | Story
    row 3+ one article per row

Reading works with or without the Google service account (without it the
public spreadsheet export is used). Writing needs the service account; without
it the site refuses to save instead of quietly keeping news in a file that is
wiped on every redeploy.

Safety rules:
* every write uses valueInputOption=RAW, so text such as ``=IMPORTXML(...)`` is
  stored as plain text and is never evaluated as a formula;
* adds only append a row; edits and deletes change exactly one row and first
  check that the row still holds what the admin saw;
* everything read back (from the sheet or a person typing in it) is cleaned:
  control characters removed, dates normalised, image links reduced to a
  validated Drive file id, meet tags restricted to a safe character set, and
  all text is HTML-escaped when shown.
"""

import json
import os
import re
import tempfile
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path

import news_webapp
from spreadsheet_config import get_optional_spreadsheet_id
from spreadsheet_storage import (
    append_table_row,
    delete_table_row,
    read_table_rows,
    storage_configured,
    update_table_row,
)

NEWS_FILE = Path(__file__).with_name("news.json")
NEWS_SHEET = "News Archive"
NEWS_HEADER_ROW = 2
NEWS_SHEET_COLUMNS = [
    "News Title",
    "Publication Date",
    "Image URL",
    "Meet Tags",
    "Author",
    "Story",
]
MAX_HEADLINE_LENGTH = 160
MAX_AUTHOR_LENGTH = 160
MAX_BODY_LENGTH = 5000
MAX_ENTRIES = 100

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u2028\u2029]")
_DRIVE_ID = re.compile(r"[A-Za-z0-9_-]{15,100}")
_DRIVE_URL = re.compile(
    r"https://(?:drive|docs)\.google\.com/"
    r"(?:file/d/|open\?id=|uc\?(?:[^#\s]*&)?id=|thumbnail\?(?:[^#\s]*&)?id=)"
    r"([A-Za-z0-9_-]{15,100})(?=[/?&#]|$)"
)
_GOOGLE_USER_CONTENT = re.compile(
    r"https://lh3\.googleusercontent\.com/d/([A-Za-z0-9_-]{15,100})(?=[/?=&#]|$)"
)
_MEET_TAG = re.compile(r"[A-Za-z0-9._:-]{1,64}")
_DATE_FORMATS = (
    "%m/%d/%Y",
    "%m/%d/%y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%B %d %Y",
    "%b %d %Y",
    "%Y/%m/%d",
)


def clean_text(value, limit):
    """Plain text: normalised newlines, no control characters, length-capped."""
    text = str(value if value is not None else "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHARS.sub("", text)
    return text.strip()[:limit]


def markdown_text(value):
    """Escape text so Streamlit markdown shows it literally (no links, images,
    emphasis or emoji shortcodes from user-typed text)."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|<>~$&:])", r"\\\1", str(value))


def normalize_date(value):
    """Return an ISO ``YYYY-MM-DD`` string when the value is a recognisable
    date (including dates typed or formatted in Google Sheets); otherwise the
    text exactly as it was written."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if 20000 <= value <= 80000:
            return (date(1899, 12, 30) + timedelta(days=int(value))).isoformat()
        return str(value)
    text = clean_text(value, 60)
    if not text:
        return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            return text
    for date_format in _DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    if re.fullmatch(r"\d{5}(?:\.\d+)?", text):
        return normalize_date(float(text))
    return text


def image_file_id(value):
    """Reduce an image cell (Drive link, Drive file id, or an image dict) to a
    validated Google Drive file id, or "" when it is anything else."""
    if isinstance(value, dict):
        for key in ("file_id", "image_id", "id", "display_url", "url", "link"):
            found = image_file_id(value.get(key))
            if found:
                return found
        return image_file_id(value.get("thumbnail_url"))
    text = clean_text(value, 600)
    if not text:
        return ""
    for pattern in (_DRIVE_URL, _GOOGLE_USER_CONTENT):
        match = pattern.match(text)
        if match:
            return match.group(1)
    if _DRIVE_ID.fullmatch(text):
        return text
    return ""


def image_url(entry, width=600):
    """Thumbnail URL for an article's image (built only from a validated Drive
    file id), or None."""
    file_id = image_file_id((entry or {}).get("image"))
    if not file_id:
        return None
    return f"https://drive.google.com/thumbnail?id={file_id}&sz=w{int(width)}"


def image_cell(file_id):
    return f"https://drive.google.com/file/d/{file_id}/view" if file_id else ""


def _normalize_entry(entry, *, strict=False):
    if not isinstance(entry, dict):
        return None

    headline = clean_text(entry.get("headline") or entry.get("header"), MAX_HEADLINE_LENGTH)
    body = clean_text(entry.get("body"), MAX_BODY_LENGTH)
    published = normalize_date(entry.get("published") or entry.get("date"))
    author = clean_text(entry.get("author"), MAX_AUTHOR_LENGTH)
    image = entry.get("image")
    if image is None and entry.get("image_id"):
        image = {"file_id": entry.get("image_id")}

    if not headline:
        return None
    if strict and (not body or not published):
        return None

    normalized = {
        "headline": headline,
        "body": body,
        "published": published,
        "author": author,
    }
    file_id = image_file_id(image)
    if file_id:
        normalized["image"] = {"file_id": file_id}
    meet_id = clean_text(entry.get("meet_id"), 64)
    if meet_id and _MEET_TAG.fullmatch(meet_id):
        normalized["meet_id"] = meet_id
    if isinstance(entry.get("row"), int):
        normalized["row"] = entry["row"]
    return normalized


def news_sheet_row(entry):
    """One article as the six News Archive cells (all plain text)."""
    return [
        str(entry.get("headline", "")),
        str(entry.get("published", "")),
        image_cell(image_file_id(entry.get("image"))),
        str(entry.get("meet_id", "")),
        str(entry.get("author", "")),
        str(entry.get("body", "")),
    ]


def news_sheet_rows(entries):
    return [NEWS_SHEET_COLUMNS[:], *[news_sheet_row(entry) for entry in entries]]


def _entry_from_sheet_row(row_number, values):
    entry = _normalize_entry(
        {
            "headline": values[0],
            "published": values[1],
            "image": values[2],
            "meet_id": values[3],
            "author": values[4],
            "body": values[5],
            "row": row_number,
        }
    )
    if entry is not None:
        # The cells exactly as stored, so edits/deletes can check "unchanged".
        entry["raw"] = [str(value) for value in values]
    return entry


def _expected_cells(old_entry):
    return old_entry.get("raw") or news_sheet_row(old_entry)


def _sort_newest_first(entries):
    def key(entry):
        published = entry.get("published", "")
        return published if re.fullmatch(r"\d{4}-\d{2}-\d{2}", published) else ""

    # Stable: for the same date the row lower in the sheet (added later) wins.
    return sorted(reversed(entries), key=key, reverse=True)


def _public_export_rows():
    """Read the News Archive tab from the public spreadsheet export (used when
    no service account is configured, so reading never depends on secrets)."""
    from openpyxl import load_workbook

    from workbook_source import load_workbook_bytes

    workbook = load_workbook(
        BytesIO(load_workbook_bytes(get_optional_spreadsheet_id())),
        read_only=True,
        data_only=True,
    )
    try:
        if NEWS_SHEET not in workbook.sheetnames:
            return []
        rows = []
        width = len(NEWS_SHEET_COLUMNS)
        for number, row in enumerate(workbook[NEWS_SHEET].iter_rows(values_only=True), 1):
            if number <= NEWS_HEADER_ROW:
                continue
            values = [("" if cell is None else cell) for cell in list(row)[:width]]
            values += [""] * (width - len(values))
            if any(str(value).strip() for value in values):
                rows.append((number, values))
        return rows
    finally:
        workbook.close()


def _local_entries():
    try:
        entries = json.loads(NEWS_FILE.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError("News file must contain a list")
    except (OSError, ValueError, json.JSONDecodeError):
        return []
    result = []
    for index, entry in enumerate(entries):
        normalized = _normalize_entry({**entry, "row": index} if isinstance(entry, dict) else entry)
        if normalized is not None:
            result.append(normalized)
    return result


def _save_local(entries):
    NEWS_FILE.parent.mkdir(parents=True, exist_ok=True)
    stored = [{k: v for k, v in entry.items() if k != "row"} for entry in entries]
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=NEWS_FILE.parent, delete=False
        ) as file:
            json.dump(stored, file, indent=2)
            temp_path = Path(file.name)
        os.replace(temp_path, NEWS_FILE)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def _storage_mode():
    """'sheet' (service account), 'webapp' (Apps Script, read+write),
    'sheet-read-only' (public export only), or 'local' (development)."""
    if storage_configured():
        return "sheet"
    if news_webapp.webapp_settings() is not None:
        return "webapp"
    if get_optional_spreadsheet_id():
        return "sheet-read-only"
    return "local"


def news_storage_mode():
    return _storage_mode()


def get_news():
    mode = _storage_mode()
    if mode == "local":
        entries = _local_entries()
    else:
        if mode == "sheet":
            rows = read_table_rows(NEWS_SHEET, NEWS_HEADER_ROW, len(NEWS_SHEET_COLUMNS))
        elif mode == "webapp":
            rows = news_webapp.list_rows()
        else:
            rows = _public_export_rows()
        entries = [
            entry
            for entry in (_entry_from_sheet_row(number, values) for number, values in rows)
            if entry is not None
        ]
    return _sort_newest_first(entries)[:MAX_ENTRIES]


def _require_writable():
    mode = _storage_mode()
    if mode == "sheet-read-only":
        raise RuntimeError(
            "News can't be saved yet: set up the news web app (NEWS_WEBAPP_URL and "
            "NEWS_WEBAPP_SECRET in Streamlit secrets, see GOOGLE_SETUP.md). "
            "Nothing was changed."
        )
    return mode


def _strict(entry):
    normalized = _normalize_entry(entry, strict=True)
    if normalized is None:
        raise ValueError("Every news entry needs a headline, body, and date.")
    return normalized


def add_news(headline, body, published=None, image=None, author="", meet_id=""):
    entry = _strict(
        {
            "headline": headline,
            "body": body,
            "published": published or date.today().isoformat(),
            "author": author,
            "image": image,
            "meet_id": meet_id,
        }
    )
    mode = _require_writable()
    existing = get_news()
    if any(
        (item["headline"], item["body"], item["published"])
        == (entry["headline"], entry["body"], entry["published"])
        for item in existing
    ):
        raise ValueError("This article is already published.")
    if len(existing) >= MAX_ENTRIES:
        raise ValueError(f"The News page holds at most {MAX_ENTRIES} articles.")
    if mode == "sheet":
        append_table_row(
            NEWS_SHEET, NEWS_HEADER_ROW, NEWS_SHEET_COLUMNS, news_sheet_row(entry)
        )
        return
    if mode == "webapp":
        news_webapp.append_row(news_sheet_row(entry))
        return
    _save_local([entry, *existing])


def update_news(old_entry, new_entry):
    """Replace one article. ``old_entry`` is the entry exactly as it was loaded
    (with its ``row``); the change is refused if the stored row has since changed."""
    entry = _strict({**new_entry, "row": None})
    row = old_entry.get("row")
    if not isinstance(row, int):
        raise ValueError("This article can't be located. Reload the page.")
    mode = _require_writable()
    if mode == "sheet":
        update_table_row(
            NEWS_SHEET,
            NEWS_HEADER_ROW,
            row,
            news_sheet_row(entry),
            _expected_cells(old_entry),
        )
        return
    if mode == "webapp":
        news_webapp.update_row(row, news_sheet_row(entry), _expected_cells(old_entry))
        return
    entries = _local_entries()
    if row >= len(entries) or news_sheet_row(entries[row]) != news_sheet_row(old_entry):
        raise ValueError("This item was changed. Reload the page. Nothing was changed.")
    entries[row] = entry
    _save_local(entries)


def delete_news(old_entry):
    row = old_entry.get("row")
    if not isinstance(row, int):
        raise ValueError("This article can't be located. Reload the page.")
    mode = _require_writable()
    if mode == "sheet":
        delete_table_row(NEWS_SHEET, NEWS_HEADER_ROW, row, _expected_cells(old_entry))
        return
    if mode == "webapp":
        news_webapp.delete_row(row, _expected_cells(old_entry))
        return
    entries = _local_entries()
    if row >= len(entries) or news_sheet_row(entries[row]) != news_sheet_row(old_entry):
        raise ValueError("This item was changed. Reload the page. Nothing was changed.")
    del entries[row]
    _save_local(entries)
