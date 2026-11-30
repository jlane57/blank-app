import unittest
from unittest.mock import MagicMock, patch

import spreadsheet_storage as storage

HEADERS = ["A", "B", "C"]


def response(payload=None):
    result = MagicMock()
    result.json.return_value = payload or {}
    return result


class TableStorageTests(unittest.TestCase):
    def setUp(self):
        for target, value in (
            ("_headers", {"Authorization": "x"}),
            ("get_spreadsheet_id", "SHEETID"),
            ("ensure_sheet", None),
        ):
            p = patch.object(storage, target, return_value=value)
            p.start()
            self.addCleanup(p.stop)

    def test_header_row_with_different_text_is_never_overwritten(self):
        with patch.object(storage, "read_rows", return_value=[["A", "Other", ""]]), patch.object(
            storage.requests, "put"
        ) as put:
            with self.assertRaises(ValueError):
                storage.ensure_table_headers("T", 2, HEADERS)
            put.assert_not_called()

    def test_blank_header_cells_are_filled_without_touching_others(self):
        with patch.object(storage, "read_rows", return_value=[["A", "B"]]), patch.object(
            storage.requests, "put", return_value=response()
        ) as put:
            storage.ensure_table_headers("T", 2, HEADERS)
        self.assertEqual(put.call_args.kwargs["json"], {"values": [["A", "B", "C"]]})
        self.assertIn("valueInputOption=RAW", put.call_args.args[0])

    def test_append_is_raw_and_insert_rows(self):
        with patch.object(storage, "ensure_table_headers"), patch.object(
            storage.requests, "post", return_value=response()
        ) as post:
            storage.append_table_row("T", 2, HEADERS, ["=1+1", "b", "c"])
        url = post.call_args.args[0]
        self.assertIn("valueInputOption=RAW", url)
        self.assertIn("INSERT_ROWS", url)
        self.assertNotIn("USER_ENTERED", url)

    def test_header_and_note_rows_cannot_be_changed_or_deleted(self):
        for row in (1, 2):
            with self.assertRaises(ValueError):
                storage.update_table_row("T", 2, row, ["a", "b", "c"], ["a", "b", "c"])
            with self.assertRaises(ValueError):
                storage.delete_table_row("T", 2, row, ["a", "b", "c"])

    def test_changed_row_is_refused(self):
        with patch.object(storage, "read_rows", return_value=[["a", "CHANGED", "c"]]), patch.object(
            storage.requests, "put"
        ) as put:
            with self.assertRaises(ValueError):
                storage.update_table_row("T", 2, 5, ["x", "y", "z"], ["a", "b", "c"])
            put.assert_not_called()

    def test_delete_removes_exactly_one_row(self):
        meta = response({"sheets": [{"properties": {"sheetId": 77, "title": "T"}}]})
        with patch.object(storage, "read_rows", return_value=[["a", "b", "c"]]), patch.object(
            storage.requests, "get", return_value=meta
        ), patch.object(storage.requests, "post", return_value=response()) as post:
            storage.delete_table_row("T", 2, 5, ["a", "b", "c"])
        rng = post.call_args.kwargs["json"]["requests"][0]["deleteDimension"]["range"]
        self.assertEqual(rng, {"sheetId": 77, "dimension": "ROWS", "startIndex": 4, "endIndex": 5})

    def test_read_table_rows_skips_notes_and_headers_and_keeps_row_numbers(self):
        with patch.object(
            storage, "read_rows", return_value=[["t1", "d", "", "", "", "s"], [], ["t3"]]
        ) as read:
            rows = storage.read_table_rows("T", 2, 6)
        self.assertEqual(read.call_args.args[1], "A3:F")
        self.assertEqual([n for n, _ in rows], [3, 5])


if __name__ == "__main__":
    unittest.main()
