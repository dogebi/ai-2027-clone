#!/usr/bin/env python3
"""sudoremove.com 의 AI 2027 글을 정적 미러로 만든다.

- Astro가 뿜은 HTML/CSS/이미지를 로컬로 내려 경로를 다시 쓴다.
- 추적/분석 스크립트와 Astro 런타임 청크는 제거한다(오프라인에서 404가 나지 않도록).
- 내부 링크는 원본 사이트 절대 URL로 바꾼다.
- 맨 위에 미러 고지 배너를 넣는다.

    python tools/mirror.py            # source.html -> index.html
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source.html"
OUT = ROOT / "index.html"
ORIGIN = "https://sudoremove.com"

BANNER = """<div id="mirror-note" style="position:relative;z-index:9999;background:#f3efe6;color:#2f2a22;border-bottom:1px solid #d9d2c3;font:14px/1.6 system-ui,'Malgun Gothic',sans-serif;padding:10px 16px;text-align:center">
  이 페이지는 <a href="{origin}/knowledge/articles/ai-2027/" style="color:#8a3b12;text-decoration:underline" target="_blank" rel="noopener">sudoremove.com 원문</a>의 정적 미러입니다. 글과 그림의 저작권은 원저자와 Epoch AI(CC BY)에 있습니다.
</div>
""".format(origin=ORIGIN)


def rewrite(html: str) -> str:
    # 로컬 자산으로 교체
    html = html.replace("/_astro/index.CIvFiGjT.css", "./_astro/index.css")
    html = html.replace("/_astro/ai-2027.D9QFzXxm.css", "./_astro/ai-2027.css")
    html = html.replace('"/sudormrf.jpg"', '"./sudormrf.jpg"')
    html = html.replace('src="/assets/', 'src="./assets/')
    html = re.sub(r'srcset="([^"]*?)/assets/', r'srcset="\1./assets/', html)

    # Astro 스크립트/프리로드 제거 (런타임 청크 없이 동작하도록)
    html = re.sub(r'<script[^>]*src="/_astro/[^"]*"[^>]*></script>', "", html)
    html = re.sub(r'<link rel="modulepreload"[^>]*>', "", html)

    # Cloudflare 이메일 난독화/추적 스크립트 제거
    html = re.sub(r'<script>\(function\(\)\{function c\(\).*?</script>', "", html, flags=re.S)

    # 내부 링크 → 원본 절대 URL
    def fix(match: re.Match) -> str:
        attr, path = match.group(1), match.group(2)
        if path.startswith(("http", "#", "mailto:", "./")):
            return match.group(0)
        return f'{attr}="{ORIGIN}{path}"'

    html = re.sub(r'(href)="(/[^"]*)"', fix, html)

    # 임베드는 지연 로딩 (외부 요청이 첫 화면을 막지 않도록)
    def lazy(match: re.Match) -> str:
        tag = match.group(0)
        return tag if 'loading=' in tag else tag.replace("<iframe", '<iframe loading="lazy"', 1)
    html = re.sub(r"<iframe[^>]*>", lazy, html)

    # 배너 삽입
    html = html.replace("<body", "<body", 1)
    if "<body" in html:
        html = re.sub(r"(<body[^>]*>)", r"\1\n" + BANNER, html, count=1)
    return html


def main() -> int:
    if not SRC.exists():
        sys.exit("source.html missing")
    html = SRC.read_text(encoding="utf-8", errors="replace")
    out = rewrite(html)

    # 미러 고지가 두 번 들어가지 않도록
    out = re.sub(r'(<div id="mirror-note".*?</div>\s*){2,}', r"\1", out, flags=re.S)

    # 정적 미러임을 나타내는 메타
    out = out.replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)

    OUT.write_text(out, encoding="utf-8")
    print(f"wrote {OUT} {OUT.stat().st_size / 1024:.0f} KiB")
    print("scripts left:", len(re.findall(r"<script", out)))
    print("local assets:", len(re.findall(r'(?:src|href)="\./', out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
