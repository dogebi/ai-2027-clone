#!/usr/bin/env python3
"""한국어 글을 EN/CN/JP로 번역해 로케일 페이지(en/, cn/, jp/)를 만든다.

- index.html의 텍스트 노드 중 한글이 있는 것만 모아 중복 제거
- GLM(anthropic 호환 엔드포인트)에 배치로 번역 요청
- 번역 사전을 JSON으로 저장하고, DOM 텍스트 노드를 그대로 치환해 로케일 HTML 생성

    python tools/translate.py            # 번역 + 페이지 생성
    python tools/translate.py --rebuild  # 저장된 사전으로 페이지만 재생성
"""
import argparse
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
CACHE = ROOT / "tools" / "translations.json"

ENDPOINT = os.environ.get("ANTHROPIC_BASE_URL", "").rstrip("/") + "/v1/messages"
TOKEN = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
MODEL = os.environ.get("TRANSLATE_MODEL", "glm-5.3")

LANGS = {"en": "English", "cn": "Simplified Chinese", "jp": "Japanese"}
HANGUL = re.compile("[\uac00-\ud7a3]")
SKIP_TAGS = {"script", "style", "code", "pre", "svg"}
BATCH_CHARS = 3000


class TextCollector(HTMLParser):
    """텍스트 노드와 그 위치를 모은다(치환은 문자열 단계에서 다시 한다)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.items: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.skip:
            return
        text = data.strip()
        if len(text) >= 2 and HANGUL.search(text):
            self.items.append(text)


def request_translation(pairs: list[tuple[str, str]], language: str) -> dict:
    numbered = "\n".join(f"{i+1}. {src}" for i, (_, src) in enumerate(pairs))
    prompt = (
        f"Translate each numbered Korean sentence into {language}. "
        "Keep numbers, product names, and figures unchanged. "
        "Do not add explanations. Output exactly the same number of lines, "
        "each line as '<number>. <translation>'.\n\n" + numbered
    )
    body = {
        "model": MODEL,
        "max_tokens": 8000,
        "temperature": 0.2,
        "thinking": {"type": "disabled"},
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode(),
        headers={
            "content-type": "application/json",
            "x-api-key": TOKEN,
            "anthropic-version": "2023-06-01",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")

    out = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d+)[.)]\s*(.+)", line)
        if not m:
            continue
        idx = int(m.group(1)) - 1
        if 0 <= idx < len(pairs):
            out[pairs[idx][0]] = m.group(2).strip()
    return out


def batch(items: list[str], limit: int = BATCH_CHARS):
    chunk, size = [], 0
    for s in items:
        if chunk and size + len(s) > limit:
            yield chunk
            chunk, size = [], 0
        chunk.append(s)
        size += len(s)
    if chunk:
        yield chunk


def build_locale(html: str, mapping: dict, lang: str, title: str) -> str:
    out = html

    # 텍스트 노드 치환 (긴 문자열부터, 태그 경계 기준)
    for src in sorted(mapping, key=len, reverse=True):
        dst = htmllib.escape(mapping[src], quote=False)
        out = out.replace(">" + src + "<", ">" + dst + "<")
        out = re.sub(r">(\s*)" + re.escape(src) + r"(\s*)<", lambda m, d=dst: ">" + m.group(1) + d + m.group(2) + "<", out)

    # 로케일 하위 폴더에서 루트 자산을 참조하도록 상대 경로 보정
    for prefix in ("./_astro/", "./assets/", "./js/"):
        out = out.replace('"' + prefix, '"../' + prefix[2:])
    out = out.replace('href="./"', 'href="../"')

    html_lang = {"en": "en", "cn": "zh-CN", "jp": "ja"}[lang]
    out = out.replace('<html lang="ko"', f'<html lang="{html_lang}"')
    out = out.replace("? lg : 'ko'", f"? lg : '{lang}'")
    out = out.replace('data-lang="ko" aria-pressed="true"', 'data-lang="ko" aria-pressed="false"')
    out = out.replace(f'data-lang="{lang}"', f'data-lang="{lang}" aria-pressed="true"', 1)
    if not title:
        title = "AI 2027"
    out = re.sub(r"<title>.*?</title>", f"<title>{htmllib.escape(title)}</title>", out, count=1)

    # 제목(h1)은 <br>로 쪼개져 있어 조각 번역이 어긋난다. 로케일 제목으로 통째로 바꾼다.
    short = {"en": "Predictions checked against reality",
             "cn": "预测与现实的对照",
             "jp": "予測と現実の照合"}[lang]
    i = out.find("<h1")
    if i != -1:
        j = out.find("</h1>", i)
        if j != -1:
            head = out[i:out.find(">", i) + 1]
            out = out[:i] + head + short + out[j:]

    # 로케일 페이지에서는 언어 안내를 숨긴다(이미 번역본이므로)
    out = out.replace('<p id="lang-note" class="lang-note" hidden></p>', "")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()

    html = SRC.read_text(encoding="utf-8")
    collector = TextCollector()
    collector.feed(html)
    unique = list(dict.fromkeys(collector.items))
    print(f"text nodes: {len(collector.items)} (unique {len(unique)})")

    store = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    h1_html = m.group(1) if m else ""
    h1_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h1_html)).strip()
    titles = {"ko": h1_text}

    for lang, name in LANGS.items():
        store.setdefault(lang, {})
        if not args.rebuild:
            todo = [s for s in unique if s not in store[lang]]
            print(f"[{lang}] to translate: {len(todo)}")
            for i, chunk in enumerate(batch(todo), 1):
                pairs = [(s, s) for s in chunk]
                for attempt in range(3):
                    try:
                        got = request_translation(pairs, name)
                        break
                    except Exception as exc:  # 네트워크/모델 오류는 재시도
                        print(f"  batch {i} failed ({exc}); retry {attempt + 1}")
                        time.sleep(2)
                        got = {}
                store[lang].update(got)
                print(f"  batch {i}: +{len(got)}")
                time.sleep(0.3)
            CACHE.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")

        mapping = store[lang]
        titles_by_lang = {
            "en": "AI 2027 — predictions checked against reality",
            "cn": "AI 2027：预测与现实的对照",
            "jp": "AI 2027：予測と現実の照合",
        }
        title = titles_by_lang[lang]
        out_dir = ROOT / lang
        out_dir.mkdir(exist_ok=True)
        page = build_locale(html, mapping, lang, title)
        (out_dir / "index.html").write_text(page, encoding="utf-8")
        print(f"[{lang}] wrote {len(mapping)} strings -> {out_dir}/index.html")

    return 0


if __name__ == "__main__":
    sys.exit(main())
