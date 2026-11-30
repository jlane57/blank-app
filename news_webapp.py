"""Client for the News Archive Apps Script web app (news_webapp.gs).

Used when no Google service account is configured: the site talks to a small
script that runs as the spreadsheet owner. Needs two Streamlit secrets:
NEWS_WEBAPP_URL (the /exec URL) and NEWS_WEBAPP_SECRET (long random text that
is also stored in the script's properties as NEWS_SECRET).
"""

import requests
import streamlit as st

from spreadsheet_config import get_optional_secret

URL_PREFIX = "https://script.google.com/macros/s/"
WIDTH = 6


def webapp_settings():
    url = get_optional_secret("NEWS_WEBAPP_URL")
    secret = get_optional_secret("NEWS_WEBAPP_SECRET")
    if not url or not secret:
        return None
    if not url.startswith(URL_PREFIX) or not url.endswith("/exec"):
        raise ValueError(
            "NEWS_WEBAPP_URL must be the Apps Script web app URL ending in /exec."
        )
    return url, secret


def _call(payload):
    settings = webapp_settings()
    if settings is None:
        raise RuntimeError("The news web app is not configured.")
    url, secret = settings
    response = requests.post(url, json={"secret": secret, **payload}, timeout=30)
    response.raise_for_status()
    try:
        result = response.json()
    except ValueError as error:
        raise RuntimeError("The news service returned an invalid response.") from error
    if not isinstance(result, dict) or result.get("ok") is not True:
        error = result.get("error") if isinstance(result, dict) else None
        if error == "changed":
            raise ValueError(
                "This item was changed or removed by someone else. "
                "Reload the page and try again. Nothing was changed."
            )
        raise RuntimeError(f"The news service could not complete this ({error or 'error'}).")
    return result


@st.cache_data(ttl=60, show_spinner=False)
def _cached_rows():
    return _call({"action": "list"}).get("rows", [])


def _forget_cache():
    clear = getattr(_cached_rows, "clear", None)
    if callable(clear):
        clear()


def list_rows():
    """[(sheet_row_number, [six cell texts])], at most 60 seconds old."""
    rows = []
    for item in _cached_rows():
        values = [str(value) for value in item.get("values", [])][:WIDTH]
        values += [""] * (WIDTH - len(values))
        rows.append((int(item["row"]), values))
    return rows


def append_row(values):
    _call({"action": "append", "values": list(values)})
    _forget_cache()


def update_row(row_number, values, expected):
    _call({"action": "update", "row": row_number, "values": list(values), "expected": list(expected)})
    _forget_cache()


def delete_row(row_number, expected):
    _call({"action": "delete", "row": row_number, "expected": list(expected)})
    _forget_cache()
