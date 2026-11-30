import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from streamlit.testing.v1 import AppTest

from bug_reports import bug_report_cooldown_remaining, submit_bug_report


class BugReportTests(unittest.TestCase):
    def test_page_rejects_repeat_submission_without_clearing_the_report(self):
        response = Mock()
        response.json.return_value = {"ok": True}
        page = Path(__file__).resolve().parents[1] / "Pages" / "7_report_a_bug.py"
        with (
            patch.dict(
                os.environ,
                {
                    "BUG_REPORT_WEB_APP_URL": "https://example.test/exec",
                    "BUG_REPORT_SECRET": "test-secret",
                },
            ),
            patch("requests.post", return_value=response) as post,
        ):
            app = AppTest.from_file(str(page)).run()
            app.text_area[0].set_value("First report")
            app.button[0].click()
            app.run()
            post.assert_called_once()

            app.text_area[0].set_value("Second report")
            app.button[0].click()
            app.run()

        post.assert_called_once()
        self.assertEqual(app.text_area[0].value, "Second report")
        self.assertIn("Please wait", app.error[0].value)

    def test_cooldown_remaining_is_zero_when_expired_and_counts_down(self):
        self.assertEqual(bug_report_cooldown_remaining(None, now=100), 0)
        self.assertEqual(bug_report_cooldown_remaining(100, now=125), 35)
        self.assertEqual(bug_report_cooldown_remaining(100, now=159.5), 1)
        self.assertEqual(bug_report_cooldown_remaining(100, now=160), 0)

    @patch("bug_reports.requests.post")
    def test_submission_posts_trimmed_report_and_accepts_success(self, post):
        response = Mock()
        response.json.return_value = {"ok": True}
        post.return_value = response

        submit_bug_report("  The time is wrong.  ", " https://example.test/exec ", " token ")

        post.assert_called_once_with(
            "https://example.test/exec",
            json={"secret": "token", "message": "The time is wrong."},
            timeout=15,
        )
        response.raise_for_status.assert_called_once_with()

    @patch("bug_reports.requests.post")
    def test_submission_surfaces_service_rejection(self, post):
        response = Mock()
        response.json.return_value = {"ok": False}
        post.return_value = response

        with self.assertRaisesRegex(RuntimeError, "could not accept"):
            submit_bug_report("Something broke", "https://example.test/exec", "token")

    @patch("bug_reports.requests.post")
    def test_submission_rejects_empty_report_without_request(self, post):
        with self.assertRaisesRegex(ValueError, "Enter a description"):
            submit_bug_report("  ", "https://example.test/exec", "token")
        post.assert_not_called()

    @patch("bug_reports.requests.post")
    def test_submission_rejects_reports_over_limit_without_request(self, post):
        with self.assertRaisesRegex(ValueError, "1,000 characters"):
            submit_bug_report("x" * 1001, "https://example.test/exec", "token")
        post.assert_not_called()

    @patch("bug_reports.requests.post")
    def test_submission_propagates_http_failures(self, post):
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("service unavailable")
        post.return_value = response

        with self.assertRaisesRegex(requests.HTTPError, "service unavailable"):
            submit_bug_report("Something broke", "https://example.test/exec", "token")


if __name__ == "__main__":
    unittest.main()
