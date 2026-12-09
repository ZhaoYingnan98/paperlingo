# -*- coding: utf-8 -*-
"""Optional Eudic (欧路词典) OpenAPI client.

Only used for syncing words into the user's Eudic vocabulary notebook. The app
works fully offline without it; the token is stored locally in config.json and
never sent anywhere except api.frdic.com.
"""
from __future__ import annotations

import json
import time

try:  # some Windows Python builds ship without the _ssl extension
    import urllib.request
    import urllib.error
    import ssl  # noqa: F401

    HAS_NETWORK = True
except Exception:  # pragma: no cover - depends on the local Python build
    HAS_NETWORK = False

BASE = "https://api.frdic.com/api/open/v1"
LANG = "en"


class EudicError(Exception):
    pass


def _request(method, path, token, payload=None, timeout=20):
    if not HAS_NETWORK:
        raise EudicError("当前 Python 缺少 SSL 模块，无法访问欧路 API。请用 start.bat 启动（会优先选择带 SSL 的 Python）。")
    url = BASE + path
    data = None
    headers = {"Authorization": "NIS " + token, "Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "ignore")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "ignore")[:200]
        except Exception:
            pass
        raise EudicError("欧路 API 返回 %s：%s" % (exc.code, body or exc.reason))
    except urllib.error.URLError as exc:
        raise EudicError("连接欧路失败：%s" % exc.reason)
    except Exception as exc:
        raise EudicError("连接欧路失败：%s" % exc)


def list_categories(token):
    data = _request("GET", "/studylist/category?language=%s" % LANG, token)
    items = data.get("data") or []
    out = []
    for item in items:
        if isinstance(item, dict):
            out.append(
                {
                    "id": str(item.get("id", "0")),
                    "name": item.get("name") or "默认生词本",
                    "language": item.get("language", LANG),
                }
            )
    return out


def add_words(token, words, category_id="0", pause=0.12):
    """Add words one by one (the API has no reliable batch endpoint)."""
    added = 0
    errors = []
    for item in words[:80]:
        word = (item.get("word") or "").strip()
        if not word:
            continue
        payload = {"language": LANG, "category_id": str(category_id), "word": word}
        exp = (item.get("exp") or "").strip()
        if exp:
            payload["exp"] = exp[:200]
        try:
            _request("POST", "/studylist/words", token, payload)
            added += 1
        except EudicError as exc:
            errors.append("%s: %s" % (word, exc))
            if len(errors) >= 3:
                break
        time.sleep(pause)
    return added, errors
