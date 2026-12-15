import unittest
from unittest.mock import Mock, patch

import requests

import scriptgen


def response(status, text='{"title":"demo"}'):
    result = Mock(status_code=status, ok=status == 200, headers={})
    result.json.return_value = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    return result


class GeminiRetryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(scriptgen, "MODEL_OVERRIDE", ""))
        self.enterContext(patch.object(scriptgen, "discover_models", return_value=["a", "b"]))
        self.sleep = self.enterContext(patch("scriptgen.time.sleep"))
        self.post = self.enterContext(patch("scriptgen.requests.post"))

    def generate(self):
        return scriptgen.gemini_json("sample", lambda d: d.get("title") == "demo")

    def models(self):
        return [call.args[0].split("/")[-1].split(":")[0] for call in self.post.call_args_list]

    def test_busy_model_immediately_tries_alternative(self):
        self.post.side_effect = [response(503), response(200)]
        self.assertEqual(self.generate(), {"title": "demo"})
        self.assertEqual(self.models(), ["a", "b"])
        self.sleep.assert_not_called()

    def test_timeout_then_busy_then_recovery(self):
        self.post.side_effect = [requests.ReadTimeout(), response(503), response(200)]
        self.assertEqual(self.generate(), {"title": "demo"})
        self.assertEqual(self.models(), ["a", "b", "a"])
        self.sleep.assert_called_once_with(8)

    def test_no_repeat_for_permanent_or_invalid_results(self):
        self.post.side_effect = [response(400), response(200, "{}")]
        with self.assertRaises(RuntimeError):
            self.generate()
        self.assertEqual(self.models(), ["a", "b"])
        self.sleep.assert_not_called()

    def test_override_stops_after_three_attempts(self):
        self.post.return_value = response(503)
        with patch.object(scriptgen, "MODEL_OVERRIDE", "preferred"):
            with self.assertRaises(RuntimeError):
                self.generate()
        self.assertEqual(self.models(), ["preferred"] * 3)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [8, 16])

    def test_only_transient_errors_are_retried(self):
        self.post.side_effect = [response(403), response(504), response(200)]
        self.assertEqual(self.generate(), {"title": "demo"})
        self.assertEqual(self.models(), ["a", "b", "b"])

    def test_retry_after_is_respected(self):
        busy = response(429)
        busy.headers["Retry-After"] = "30"
        self.post.side_effect = [busy, response(403), response(200)]
        self.assertEqual(self.generate(), {"title": "demo"})
        self.sleep.assert_called_once_with(30)

    def test_long_retry_after_skips_model(self):
        busy = response(503)
        busy.headers["Retry-After"] = "300"
        self.post.side_effect = [busy, response(403)]
        with self.assertRaises(RuntimeError):
            self.generate()
        self.assertEqual(self.models(), ["a", "b"])
        self.sleep.assert_not_called()
