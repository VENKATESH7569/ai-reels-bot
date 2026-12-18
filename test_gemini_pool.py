import unittest
from unittest.mock import patch, Mock
import requests
import gemini_pool

@patch.dict("os.environ", {"GEMINI_API_KEY_2":"b","GEMINI_API_KEY_3":"c"})
class PoolTests(unittest.TestCase):
    @patch("gemini_pool.requests.post")
    def test_failover(self,post):
        post.side_effect=[Mock(status_code=429),requests.Timeout(),Mock(status_code=200)]
        self.assertEqual(gemini_pool.generate("url","a",{},25).status_code,200)
        self.assertEqual([c.kwargs["params"]["key"] for c in post.call_args_list],list("abc"))

    @patch("gemini_pool.requests.post")
    def test_invalid_input(self,post):
        post.return_value=Mock(status_code=400,text="invalid request")
        self.assertEqual(gemini_pool.generate("url","a",{},25).status_code,400)
        self.assertEqual(post.call_count,1)

    @patch("gemini_pool.requests.post")
    def test_deduplicate(self,post):
        post.return_value=Mock(status_code=503)
        self.assertEqual(gemini_pool.generate("url","b",{},25).status_code,503)
        self.assertEqual(post.call_count,2)

    @patch("gemini_pool.requests.post")
    def test_expired(self,post):
        with self.assertRaises(requests.Timeout):
            gemini_pool.generate("url","a",{},2,-1)
        post.assert_not_called()

