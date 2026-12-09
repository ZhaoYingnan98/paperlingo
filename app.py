# -*- coding: utf-8 -*-
"""PaperLingo - a local reading desk for learning English from papers.

Pure standard library HTTP server (plus the vendored pypdf reader), so it runs
on a stock Windows Python installation without pip installs.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))

# When launched with pythonw.exe there is no console: send output to run.log.
if sys.stdout is None or sys.stderr is None:
    try:
        _log = open(os.path.join(HERE, "run.log"), "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = _log
        if sys.stderr is None:
            sys.stderr = _log
    except Exception:
        pass
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)

from lib.analyze import analyze  # noqa: E402
from lib.eudic import EudicError, add_words, list_categories  # noqa: E402
from lib.extract import extract_pdf  # noqa: E402
from lib.lexicon import Lexicon  # noqa: E402

LIB = os.path.join(HERE, "library")
STATIC = os.path.join(HERE, "static")
DATA = os.path.join(HERE, "data")
CONFIG_PATH = os.path.join(HERE, "config.json")
INDEX_PATH = os.path.join(LIB, "index.json")
MAX_UPLOAD = 60 * 1024 * 1024
LEX = Lexicon(DATA)

os.makedirs(LIB, exist_ok=True)


def load_config():
    try:
        with io.open(CONFIG_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_config(cfg):
    with io.open(CONFIG_PATH, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False)

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
}


def load_index():
    if not os.path.exists(INDEX_PATH):
        return []
    try:
        with io.open(INDEX_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return []


def save_index(items):
    tmp = INDEX_PATH + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False)
    os.replace(tmp, INDEX_PATH)


def doc_path(doc_id):
    return os.path.join(LIB, doc_id + ".json")


def safe_id(text):
    base = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()[:40] or "paper"
    return "%s-%s" % (base, hex(int(time.time() * 1000))[2:])


def parse_multipart(body, boundary):
    out = []
    delim = b"--" + boundary
    for chunk in body.split(delim):
        if not chunk or chunk.startswith(b"--"):
            continue
        chunk = chunk.lstrip(b"\r\n")
        if b"\r\n\r\n" not in chunk:
            continue
        head, data = chunk.split(b"\r\n\r\n", 1)
        if data.endswith(b"\r\n"):
            data = data[:-2]
        headers = head.decode("utf-8", "ignore")
        m = re.search(r'filename="([^"]*)"', headers)
        if not m or not data:
            continue
        name = m.group(1).replace("\\", "/").split("/")[-1]
        out.append((name, data))
    return out


def process_pdf(pdf_bytes, filename):
    doc_id = safe_id(os.path.splitext(filename)[0])
    pdf_path = os.path.join(LIB, doc_id + ".pdf")
    with open(pdf_path, "wb") as fh:
        fh.write(pdf_bytes)

    extracted = extract_pdf(pdf_path)
    if not extracted.get("sections"):
        doc = {
            "id": doc_id,
            "title": extracted.get("title") or filename,
            "filename": filename,
            "created": time.strftime("%Y-%m-%d %H:%M"),
            "pages": extracted.get("pages", 0),
            "warnings": extracted.get("warnings", []),
            "sections": [],
            "meta": {"words": 0, "sentences": 0},
            "vocab": [],
            "chunks": {"bundles": [], "verbs": [], "adjnoun": []},
            "patterns": [],
            "structure": {"outline": [], "paragraphs": [], "moves": [], "connectives": [], "skeleton": [], "thesis": None},
            "style": {"fingerprint": [], "reps": [], "labels": [], "metrics": {}, "prompt": "", "difficulty": 0, "level": "未知"},
            "lexicon": {},
        }
    else:
        analys = analyze(extracted, LEX)
        doc = {
            "id": doc_id,
            "title": extracted.get("title") or filename,
            "filename": filename,
            "created": time.strftime("%Y-%m-%d %H:%M"),
            "pages": extracted.get("pages", 0),
            "warnings": extracted.get("warnings", []),
        }
        doc.update(analys)

    with io.open(doc_path(doc_id), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False)

    items = [i for i in load_index() if i["id"] != doc_id]
    items.insert(
        0,
        {
            "id": doc_id,
            "title": doc["title"],
            "filename": filename,
            "created": doc["created"],
            "words": doc["meta"].get("words", 0),
            "sections": len(doc.get("sections", [])),
            "difficulty": doc.get("style", {}).get("difficulty", 0),
            "level": doc.get("style", {}).get("level", ""),
        },
    )
    save_index(items)
    return doc


def build_anki_csv(doc):
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["Front", "Back", "Tags"])
    for v in doc.get("vocab", []):
        front = v["w"]
        if v.get("ipa"):
            front += "\n/%s/" % v["ipa"]
        back = []
        if v.get("zh"):
            back.append(v["zh"])
        if v.get("ex"):
            back.append('<span style="color:#888">%s</span>' % v["ex"]["text"])
        back.append("— 《%s》" % doc["title"])
        writer.writerow([front, "<br>".join(back), "PaperLingo %s" % v.get("level", "")])
    return buf.getvalue()


def build_notes_md(doc):
    out = []
    out.append("# 《%s》精读笔记" % doc["title"])
    out.append("")
    out.append("> 由 PaperLingo 生成 · %s · %d 页 · %d 词 · 难度 %s" % (doc["created"], doc.get("pages", 0), doc["meta"].get("words", 0), doc["style"].get("level", "")))
    out.append("")
    out.append("## 一、词汇（%d）" % len(doc["vocab"]))
    out.append("")
    out.append("| 词 | 音标 | 释义 | 级别 | 例句 |")
    out.append("| --- | --- | --- | --- | --- |")
    for v in doc["vocab"]:
        ex = v["ex"]["text"] if v.get("ex") else ""
        out.append("| **%s** | /%s/ | %s | %s | %s |" % (v["w"], v.get("ipa", ""), v.get("zh", ""), v.get("level", ""), ex.replace("|", "\\|")[:160]))
    out.append("")
    out.append("## 二、词伙")
    out.append("")
    out.append("### 高频语块")
    for c in doc["chunks"]["bundles"]:
        out.append("- `%s` ×%d" % (c["text"], c["count"]))
    out.append("")
    out.append("### 动词 + 介词")
    for c in doc["chunks"]["verbs"]:
        out.append("- `%s` ×%d" % (c["text"], c["count"]))
    out.append("")
    out.append("### 形容词 + 名词")
    for c in doc["chunks"]["adjnoun"]:
        out.append("- `%s` ×%d" % (c["text"], c["count"]))
    out.append("")
    out.append("## 三、句型")
    out.append("")
    for p in doc["patterns"]:
        out.append("### %s（%s）" % (p["name"], p["cat"]))
        out.append("- 骨架：%s" % p["skeleton"])
        out.append("- 用法：%s" % p["note"])
        for h in p["hits"][:2]:
            out.append("- 原文：%s" % h["text"])
        out.append("")
    out.append("## 四、篇章结构")
    out.append("")
    for s in doc["structure"]["outline"]:
        out.append("- **%s**（%d 词）" % (s["heading"], s["words"]))
    out.append("")
    out.append("### 段落功能")
    for p in doc["structure"]["paragraphs"]:
        out.append("- [%s] %s" % (p["label"], p["lead"][:160]))
    out.append("")
    out.append("## 五、风格复刻提示词")
    out.append("")
    out.append("```text")
    out.append(doc["style"]["prompt"])
    out.append("```")
    out.append("")
    return "\n".join(out)


class Handler(BaseHTTPRequestHandler):
    server_version = "PaperLingo/1.0"

    def log_message(self, fmt, *args):
        try:
            with io.open(os.path.join(HERE, "run.log"), "a", encoding="utf-8") as fh:
                ua = (self.headers.get("User-Agent") or "")[:220]
                fh.write("[%s] %s %s | %s\n" % (time.strftime("%H:%M:%S"), getattr(self, "command", "-"), getattr(self, "path", "-"), ua))
        except Exception:
            pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _error(self, message, code=400):
        self._json({"error": message}, code)

    def do_GET(self):
        path = self.path.split("?")[0]
        try:
            if path in ("/", "/index.html"):
                return self._serve_file(os.path.join(STATIC, "index.html"))
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                full = os.path.abspath(os.path.join(STATIC, rel))
                if not full.startswith(os.path.abspath(STATIC)):
                    return self._error("bad path", 403)
                return self._serve_file(full)
            if path == "/api/library":
                return self._json(load_index())
            if path == "/api/health":
                return self._json({"ok": True, "docs": len(load_index())})
            if path == "/api/jslog":
                try:
                    qs = parse_qs(urlparse(self.path).query)
                    msg = (qs.get("msg") or [""])[0][:300]
                    with io.open(os.path.join(HERE, "run.log"), "a", encoding="utf-8") as fh:
                        fh.write("[js %s] %s\n" % (time.strftime("%H:%M:%S"), msg))
                except Exception:
                    pass
                return self._json({"ok": True})
            if path == "/api/eudic/status":
                return self._eudic_status()
            m = re.match(r"^/api/doc/([\w\-]+)$", path)
            if m:
                fp = doc_path(m.group(1))
                if not os.path.exists(fp):
                    return self._error("not found", 404)
                with io.open(fp, encoding="utf-8") as fh:
                    return self._send(200, fh.read())
            m = re.match(r"^/api/export/([\w\-]+)/(anki\.csv|notes\.md|style\.md)$", path)
            if m:
                doc_id, kind = m.group(1), m.group(2)
                fp = doc_path(doc_id)
                if not os.path.exists(fp):
                    return self._error("not found", 404)
                with io.open(fp, encoding="utf-8") as fh:
                    doc = json.load(fh)
                if kind == "anki.csv":
                    data = build_anki_csv(doc)
                    return self._send(200, data, "text/csv; charset=utf-8", {"Content-Disposition": 'attachment; filename="paperlingo-anki.csv"'})
                if kind == "notes.md":
                    data = build_notes_md(doc)
                    return self._send(200, data, "text/markdown; charset=utf-8", {"Content-Disposition": 'attachment; filename="paperlingo-notes.md"'})
                return self._send(200, doc["style"]["prompt"], "text/markdown; charset=utf-8", {"Content-Disposition": 'attachment; filename="paperlingo-style-prompt.md"'})
            return self._error("not found", 404)
        except Exception:
            traceback.print_exc()
            return self._error("服务器内部错误", 500)

    def _serve_file(self, full):
        if not os.path.exists(full) or not os.path.isfile(full):
            return self._error("not found", 404)
        ext = os.path.splitext(full)[1].lower()
        with open(full, "rb") as fh:
            data = fh.read()
        self._send(200, data, MIME.get(ext, "application/octet-stream"))

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            if path == "/api/upload":
                return self._handle_upload()
            if path == "/api/eudic/config":
                return self._eudic_config()
            if path == "/api/eudic/add":
                return self._eudic_add()
            if path.startswith("/api/delete/"):
                doc_id = path.rsplit("/", 1)[-1]
                items = [i for i in load_index() if i["id"] != doc_id]
                save_index(items)
                for ext in (".json", ".pdf"):
                    fp = os.path.join(LIB, doc_id + ext)
                    if os.path.exists(fp):
                        os.remove(fp)
                return self._json({"ok": True})
            return self._error("not found", 404)
        except Exception as exc:
            traceback.print_exc()
            return self._error("处理失败：%s" % exc, 500)

    # ---- Eudic OpenAPI (optional) -------------------------------------
    def _json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _eudic_status(self):
        token = (load_config().get("eudic_token") or "").strip()
        if not token:
            return self._json({"configured": False, "ok": False, "lists": []})
        try:
            lists = list_categories(token)
            return self._json({"configured": True, "ok": True, "lists": lists})
        except EudicError as exc:
            return self._json({"configured": True, "ok": False, "lists": [], "error": str(exc)})

    def _eudic_config(self):
        body = self._json_body()
        token = (body.get("token") or "").strip()
        if not token.startswith("NIS"):
            return self._json({"ok": False, "error": "Token 应以 NIS 开头"})
        try:
            lists = list_categories(token)
        except EudicError as exc:
            return self._json({"ok": False, "error": str(exc)})
        cfg = load_config()
        cfg["eudic_token"] = token
        save_config(cfg)
        return self._json({"ok": True, "lists": lists})

    def _eudic_add(self):
        token = (load_config().get("eudic_token") or "").strip()
        if not token:
            return self._json({"ok": False, "error": "尚未配置欧路 Token"})
        body = self._json_body()
        words = body.get("words") or []
        category_id = str(body.get("category_id") or "0")
        if not isinstance(words, list) or not words:
            return self._json({"ok": False, "error": "没有要添加的词"})
        try:
            added, errors = add_words(token, words, category_id)
        except EudicError as exc:
            return self._json({"ok": False, "error": str(exc)})
        return self._json({"ok": True, "added": added, "errors": errors[:3]})

    def _handle_upload(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_UPLOAD:
            return self._error("文件为空或超过 60MB 限制")
        ctype = self.headers.get("Content-Type", "")
        m = re.search(r"boundary=([^;]+)", ctype)
        if not m:
            return self._error("上传格式不正确")
        boundary = m.group(1).strip('"').encode("utf-8")
        body = self.rfile.read(length)
        files = [f for f in parse_multipart(body, boundary) if f[0].lower().endswith(".pdf")]
        if not files:
            return self._error("请选择 PDF 文件")
        name, data = files[0]
        doc = process_pdf(data, name)
        return self._json(
            {
                "id": doc["id"],
                "title": doc["title"],
                "warnings": doc["warnings"],
                "words": doc["meta"].get("words", 0),
            }
        )


def find_port(start=8765):
    for port in range(start, start + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def _windows_with_title(part):
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def callback(hwnd, lparam):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if part.lower() in buf.value.lower():
                    found.append(hwnd)
            return True

        user32.EnumWindows(callback, 0)
        return found
    except Exception:
        return []


def _close_stale_windows():
    if os.name != "nt":
        return
    try:
        import ctypes

        user32 = ctypes.windll.user32
        for hwnd in _windows_with_title("PaperLingo"):
            user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    except Exception:
        pass


def _focus_new_window():
    import time as _time

    _time.sleep(1.6)
    if os.name != "nt":
        return
    try:
        import ctypes

        user32 = ctypes.windll.user32
        for hwnd in _windows_with_title("PaperLingo"):
            user32.ShowWindow(hwnd, 9)   # SW_RESTORE
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0003)  # TOPMOST
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0003)  # NOTOPMOST
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def open_browser(url):
    """Open a clean Edge/Chrome app window and bring it to the front.

    A dedicated profile ignores the user's extensions / proxy / stale tabs, and
    closing previous PaperLingo windows prevents confusion with a stuck tab.
    """
    if os.name == "nt":
        profile = os.path.join(HERE, "browser-profile")
        candidates = [
            os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(os.environ.get("ProgramFiles", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
        ]
        _close_stale_windows()
        for path in candidates:
            if path and os.path.exists(path):
                try:
                    subprocess.Popen(
                        [
                            path,
                            "--app=" + url,
                            "--user-data-dir=" + profile,
                            "--no-first-run",
                            "--no-default-browser-check",
                            "--disable-extensions",
                            "--disable-sync",
                            "--window-size=1440,900",
                            "--window-position=40,30",
                            "--start-maximized",
                        ],
                        close_fds=True,
                    )
                    threading.Thread(target=_focus_new_window, daemon=True).start()
                    print("[%s] opened app window with %s" % (time.strftime("%H:%M:%S"), path))
                    return
                except Exception:
                    continue
    try:
        webbrowser.open(url)
        print("[%s] opened with default browser" % time.strftime("%H:%M:%S"))
    except Exception:
        pass


def _already_running():

    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:8765/api/health", timeout=0.8) as resp:
            return bool(json.loads(resp.read().decode("utf-8")).get("ok"))
    except Exception:
        return False


def main():
    if _already_running():
        open_browser("http://127.0.0.1:8765/?t=%d" % int(time.time()))
        return
    port = find_port()
    url = "http://127.0.0.1:%d" % port
    print("[%s] start pid=%s port=%s python=%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getpid(), port, sys.version.split()[0]))
    print("=" * 56)
    print("  PaperLingo 论文精读台")
    print("  %s" % url)
    print("  关闭这个窗口即可停止服务")
    print("=" * 56)
    try:
        if os.environ.get("PAPERLINGO_NO_BROWSER") != "1":
            threading.Timer(0.8, lambda: open_browser(url + "/?t=%d" % int(time.time()))).start()
    except Exception:
        pass
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        import traceback
        try:
            with io.open(os.path.join(HERE, "run.log"), "a", encoding="utf-8") as _fh:
                _fh.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + traceback.format_exc())
        except Exception:
            pass
        raise
