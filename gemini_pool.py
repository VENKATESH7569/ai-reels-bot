"""Fail over generation calls only. Never retry a publishing request here."""
import os
import time
import requests


def keys(primary):
    values = [primary, os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")]
    return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))


def generate(url, primary, body, seconds, deadline=None):
    stop = min(deadline or float("inf"), time.monotonic() + seconds + 10)
    pool = keys(primary) or [primary]
    for index, key in enumerate(pool):
        remaining = stop - time.monotonic()
        if remaining <= 1:
            raise requests.Timeout("Generation time budget exhausted")
        last = index == len(pool) - 1
        try:
            response = requests.post(url, params={"key": key}, json=body,
                                     timeout=(min(10, remaining), min(seconds, remaining)))
        except (requests.ConnectionError, requests.Timeout):
            if last:
                raise
            continue
        status = response.status_code
        if last or status not in (400, 401, 403, 408, 429, 500, 502, 503, 504):
            return response
        if status == 400 and "API_KEY_INVALID" not in response.text:
            return response
        print(f"[generation] HTTP {status}, trying configured backup {index+1}")
