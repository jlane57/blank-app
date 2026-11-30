import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
import unittest.mock
from unittest.mock import patch

import news
from streamlit.testing.v1 import AppTest

FILE_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"


class LocalNewsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        patches = [
            patch.object(news, "NEWS_FILE", Path(self.directory.name) / "news.json"),
            patch.object(news, "_storage_mode", return_value="local"),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def test_add_news_shows_newest_entry_first(self):
        news.add_news("Meet update", "Great race day.", "2026-10-20")
        news.add_news("Next update", "Practice details.", "2026-10-21")
        self.assertEqual(
            [entry["headline"] for entry in news.get_news()],
            ["Next update", "Meet update"],
        )

    def test_incomplete_entries_rejected(self):
        with self.assertRaises(ValueError):
            news.add_news("Missing body", "", "2026-10-20")

    def test_duplicate_publish_rejected(self):
        news.add_news("A", "B", "2026-10-20")
        with self.assertRaises(ValueError):
            news.add_news("A", "B", "2026-10-20")

    def test_update_and_delete_use_the_row_and_detect_changes(self):
        news.add_news("One", "Body one", "2026-10-20")
        news.add_news("Two", "Body two", "2026-10-21")
        entry = next(e for e in news.get_news() if e["headline"] == "One")
        news.update_news(entry, {**entry, "headline": "One edited"})
        self.assertEqual(
            sorted(e["headline"] for e in news.get_news()), ["One edited", "Two"]
        )
        with self.assertRaises(ValueError):  # stale copy of the old entry
            news.update_news(entry, {**entry, "headline": "x"})
        current = next(e for e in news.get_news() if e["headline"] == "Two")
        news.delete_news(current)
        self.assertEqual([e["headline"] for e in news.get_news()], ["One edited"])


class SheetRowTests(unittest.TestCase):
    def test_rows_follow_news_archive_columns(self):
        rows = news.news_sheet_rows(
            [
                {
                    "headline": "Header",
                    "author": "Coach",
                    "published": "2026-10-21",
                    "image": {"file_id": FILE_ID},
                    "body": "Line 1\nLine 2",
                    "meet_id": "meet_123",
                }
            ]
        )
        self.assertEqual(
            rows[0],
            ["News Title", "Publication Date", "Image URL", "Meet Tags", "Author", "Story"],
        )
        self.assertEqual(
            rows[1],
            [
                "Header",
                "2026-10-21",
                f"https://drive.google.com/file/d/{FILE_ID}/view",
                "meet_123",
                "Coach",
                "Line 1\nLine 2",
            ],
        )

    def test_row_round_trips_with_format_kept(self):
        entry = {
            "headline": "Title",
            "author": "A. Coach",
            "published": "2026-10-21",
            "image": {"file_id": FILE_ID},
            "body": "Para 1\n\nPara 2 — “quotes” & <b>tags</b>",
            "meet_id": "abc123",
        }
        back = news._entry_from_sheet_row(5, news.news_sheet_row(entry))
        self.assertEqual({k: v for k, v in back.items() if k not in ("row", "raw")}, entry)
        self.assertEqual(back["row"], 5)


class CleaningTests(unittest.TestCase):
    def test_dates_typed_in_the_sheet_become_iso(self):
        for value in ("10/21/2026", "October 21, 2026", "Oct 21, 2026", "2026-10-21",
                      46316, "46316", datetime(2026, 10, 21, 0, 0), date(2026, 10, 21)):
            self.assertEqual(news.normalize_date(value), "2026-10-21", value)
        self.assertEqual(news.normalize_date("next Tuesday"), "next Tuesday")

    def test_image_cell_only_yields_a_drive_file_id(self):
        good = [
            FILE_ID,
            f"https://drive.google.com/file/d/{FILE_ID}/view?usp=sharing",
            f"https://drive.google.com/open?id={FILE_ID}",
            f"https://drive.google.com/uc?export=view&id={FILE_ID}",
            f"https://drive.google.com/thumbnail?id={FILE_ID}&sz=w600",
        ]
        for value in good:
            self.assertEqual(news.image_file_id(value), FILE_ID, value)
        for bad in (
            "https://evil.example/x.png",
            "https://drive.google.com.evil.example/file/d/" + FILE_ID,
            "javascript:alert(1)",
            FILE_ID + "&sz=w1\"onerror=\"x",
            "short",
            "",
        ):
            self.assertEqual(news.image_file_id(bad), "", bad)

    def test_image_url_is_built_from_validated_id_only(self):
        self.assertEqual(
            news.image_url({"image": {"file_id": FILE_ID}}, 160),
            f"https://drive.google.com/thumbnail?id={FILE_ID}&sz=w160",
        )
        self.assertIsNone(news.image_url({"image": {"file_id": "x\"><script>"}}))

    def test_bad_meet_tag_and_control_characters_are_dropped(self):
        entry = news._normalize_entry(
            {"headline": "Hi\x00\x07", "body": "a\r\nb", "published": "2026-01-02",
             "meet_id": "x y<script>"}
        )
        self.assertEqual(entry["headline"], "Hi")
        self.assertEqual(entry["body"], "a\nb")
        self.assertNotIn("meet_id", entry)

    def test_markdown_text_escapes_links_and_images(self):
        escaped = news.markdown_text("[x](http://e.com) ![i](u) *b* :smile:")
        for ch in "[]()!*:":
            self.assertNotIn(ch, escaped.replace("\\" + ch, ""))

    def test_lenient_read_keeps_rows_without_story(self):
        entry = news._entry_from_sheet_row(3, ["Only title", "10/21/2026", "", "", "", ""])
        self.assertEqual(entry["published"], "2026-10-21")

    def test_newest_first_and_later_row_wins_ties(self):
        entries = [
            {"headline": "old", "published": "2026-01-01"},
            {"headline": "tie-first", "published": "2026-02-01"},
            {"headline": "tie-last", "published": "2026-02-01"},
            {"headline": "undated", "published": "someday"},
        ]
        self.assertEqual(
            [e["headline"] for e in news._sort_newest_first(entries)],
            ["tie-last", "tie-first", "old", "undated"],
        )


class WebAppModeTests(unittest.TestCase):
    def test_edit_and_delete_check_against_the_cells_as_stored(self):
        typed = ["Title", "10/21/2026", "", "", "", "Story"]  # date typed by hand
        entry = news._entry_from_sheet_row(4, typed)
        self.assertEqual(entry["published"], "2026-10-21")
        with patch.object(news, "_storage_mode", return_value="webapp"), patch.object(
            news.news_webapp, "update_row"
        ) as update, patch.object(news.news_webapp, "delete_row") as delete:
            news.update_news(entry, {**entry, "headline": "New"})
            news.delete_news(entry)
        self.assertEqual(update.call_args.args[0], 4)
        self.assertEqual(update.call_args.args[2], typed)  # expected = raw cells
        self.assertEqual(update.call_args.args[1][1], "2026-10-21")
        delete.assert_called_once_with(4, typed)


    def test_add_goes_to_the_web_app_as_plain_text_row(self):
        with patch.object(news, "_storage_mode", return_value="webapp"), patch.object(
            news.news_webapp, "list_rows", return_value=[]
        ), patch.object(news.news_webapp, "append_row") as append:
            news.add_news("=HYPERLINK(\"x\")", "Body", "2026-10-20", author="A")
        row = append.call_args.args[0]
        self.assertEqual(len(row), 6)
        self.assertEqual(row[0], '=HYPERLINK("x")')

    def test_reads_come_from_the_web_app(self):
        rows = [(3, ["Older", "2026-01-01", "", "", "", "b"]), (4, ["Newer", "2026-02-01", "", "", "", "b"])]
        with patch.object(news, "_storage_mode", return_value="webapp"), patch.object(
            news.news_webapp, "list_rows", return_value=rows
        ):
            self.assertEqual([e["headline"] for e in news.get_news()], ["Newer", "Older"])


class NewsPageImportTests(unittest.TestCase):
    def test_page_reloads_news_when_cached_module_lacks_an_export(self):
        page = Path(__file__).resolve().parents[1] / "Pages" / "8_news.py"
        image_url = news.image_url
        self.addCleanup(setattr, news, "image_url", image_url)
        del news.image_url
        app = AppTest.from_file(str(page)).run()

        self.assertEqual(len(app.exception), 0)
        self.assertTrue(callable(news.image_url))


class WebAppClientTests(unittest.TestCase):
    def test_url_must_be_an_apps_script_exec_url(self):
        import news_webapp
        with patch.object(news_webapp, "get_optional_secret", side_effect=lambda n: {
            "NEWS_WEBAPP_URL": "https://evil.example/exec", "NEWS_WEBAPP_SECRET": "s"}[n]):
            with self.assertRaises(ValueError):
                news_webapp.webapp_settings()

    def test_changed_error_becomes_value_error(self):
        import news_webapp
        fake = unittest.mock.MagicMock()
        fake.json.return_value = {"ok": False, "error": "changed"}
        with patch.object(news_webapp, "webapp_settings", return_value=("https://script.google.com/macros/s/x/exec", "s")), \
             patch.object(news_webapp.requests, "post", return_value=fake):
            with self.assertRaises(ValueError):
                news_webapp._call({"action": "delete"})


class SheetWriteTests(unittest.TestCase):
    def test_sheet_writes_use_raw_and_append_only(self):
        with patch.object(news, "_storage_mode", return_value="sheet"), patch.object(
            news, "read_table_rows", return_value=[]
        ), patch.object(news, "append_table_row") as append:
            news.add_news("=IMPORTXML(\"http://e\")", "+cmd", "2026-10-20")
        sheet, header_row, headers, row = append.call_args.args
        self.assertEqual((sheet, header_row), ("News Archive", 2))
        self.assertEqual(row[0], '=IMPORTXML("http://e")')  # stored as text by RAW

    def test_without_service_account_saving_is_refused(self):
        with patch.object(news, "_storage_mode", return_value="sheet-read-only"):
            with self.assertRaises(RuntimeError):
                news.add_news("A", "B", "2026-10-20")
            with self.assertRaises(RuntimeError):
                news.delete_news({"row": 3, "headline": "x"})


if __name__ == "__main__":
    unittest.main()
