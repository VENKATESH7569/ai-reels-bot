import json
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

import insights
import reconcile


class SyncTests(unittest.TestCase):
    def test_dispatch_only_missing_report(self):
        stamp = "2026-12-20T02:15:59Z"
        for time, status, result, dispatch in [
            ("02:01:00", "completed", "success", True),
            ("02:16:10", "completed", "failure", True),
            ("02:16:10", "completed", "cancelled", True),
            ("02:16:10", "completed", "success", False),
            ("02:16:10", "queued", None, False),
            ("02:16:10", "in_progress", None, False),
        ]:
            runs = [dict(createdAt=f"2026-12-20T{time}Z", status=status, conclusion=result)]
            with self.subTest(runs=runs), patch.object(reconcile, "gh", side_effect=[stamp, json.dumps(runs), ""]) as gh:
                reconcile.reconcile("owner/repo")
                self.assertEqual(gh.call_count, 3 if dispatch else 2)
                if dispatch:
                    gh.assert_called_with("workflow", "run", "dashboard.yml", "--ref", "main", "-R", "owner/repo")

    def test_instagram_age_window(self):
        summary = {}
        results = [dict(dimension_values=["18-24"], value=120)]
        response = dict(data=[dict(total_value=dict(breakdowns=[dict(results=results)]))])
        get = Mock(side_effect=[dict(username="owner"), response])
        with patch.dict(os.environ, {"IG_DIRECT_TOKEN": "test", "IG_EXPECTED_USERNAME": "owner"}), patch("windsor_publish.Windsor") as client:
            client.return_value.tool.return_value = {"status": "done", "data": []}
            insights.read_instagram([dict(platforms=["instagram"], igMediaId="1")],
                                    summary, datetime.now(timezone.utc), get)
        self.assertEqual(get.call_args.args[1]["timeframe"], "this_month")
        self.assertIn("this month", summary["instagram"]["label"])
