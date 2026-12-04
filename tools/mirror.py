#!/usr/bin/env python3
"""sudoremove.com 의 AI 2027 글을 정적 미러로 만든다.

- Astro 산출물(CSS·이미지·파비콘)을 로컬로 내려 경로를 다시 쓴다.
- 추적/분석 스크립트와 Astro 런타임 청크를 제거한다.
- 내부 링크는 원문 사이트 절대 URL로, 임베드는 지연 로딩으로.
- 헤더/푸터 브랜드를 새 로고로 교체하고 사이트 링크·저작권 문구를 정리한다.

    python tools/mirror.py            # source.html -> index.html
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source.html"
OUT = ROOT / "index.html"
ORIGIN = "https://sudoremove.com"

HEADER_BRAND = """<a href="./" class="logo" data-astro-cid-qlfjksao><img src="./assets/logo.svg" alt="AI 2027 대조 노트" width="40" height="40" class="logo-image" data-astro-cid-qlfjksao><span class="logo-text" data-astro-cid-qlfjksao>AI 2027<span class="cursor cursor-blink" data-astro-cid-qlfjksao>_</span></span></a>"""

FOOTER_BRAND = """<div class="footer-brand" data-astro-cid-35ed7um5><a href="./" class="logo" data-astro-cid-35ed7um5><img src="./assets/logo.svg" alt="AI 2027 대조 노트" width="32" height="32" class="logo-image" data-astro-cid-35ed7um5><span class="logo-text" data-astro-cid-35ed7um5>AI 2027</span></a><p class="tagline" data-astro-cid-35ed7um5>AI 2027 시나리오를 현실 사건과 대조한 기록</p></div>"""


def rewrite(html: str) -> str:
    # 1) 로컬 자산 경로
    html = html.replace("/_astro/index.CIvFiGjT.css", "./_astro/index.css")
    html = html.replace("/_astro/ai-2027.D9QFzXxm.css", "./_astro/ai-2027.css")
    html = html.replace('"/sudormrf.jpg"', '"./sudormrf.jpg"')
    html = html.replace('src="/assets/', 'src="./assets/')
    html = re.sub(r'srcset="([^"]*?)/assets/', r'srcset="\1./assets/', html)

    # 2) 스크립트 정리
    html = re.sub(r'<script[^>]*src="/_astro/[^"]*"[^>]*></script>', "", html)
    html = re.sub(r'<link rel="modulepreload"[^>]*>', "", html)
    html = re.sub(r"<script>\(function\(\)\{function c\(\).*?</script>", "", html, flags=re.S)

    # 3) 내부 링크 → 원문 절대 URL
    def fix(match: re.Match) -> str:
        attr, path = match.group(1), match.group(2)
        if path.startswith(("http", "#", "mailto:", "./")):
            return match.group(0)
        return f'{attr}="{ORIGIN}{path}"'

    html = re.sub(r'(href)="(/[^"]*)"', fix, html)

    # 4) 임베드 지연 로딩
    def lazy(match: re.Match) -> str:
        tag = match.group(0)
        return tag if "loading=" in tag else tag.replace("<iframe", '<iframe loading="lazy"', 1)

    html = re.sub(r"<iframe[^>]*>", lazy, html)

    # 5) 브랜드 교체 (헤더·푸터)
    html = re.sub(r'<a href="https://sudoremove\.com/" class="logo"[^>]*>.*?</a>',
                  HEADER_BRAND, html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-brand".*?</div>\s*</div>', FOOTER_BRAND + "</div>",
                  html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-links".*?</div>\s*(?=<!-- Social -->)', "", html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-social".*?</div>\s*</div>', "</div>", html, count=1, flags=re.S)

    # 6) 저작권 문구·파비콘
    html = re.sub(r"<p[^>]*>&copy; 2026 sudoremove\. All rights reserved\.</p>",
                  "<p data-astro-cid-35ed7um5>&copy; 2026 AI 2027 대조 노트</p>", html)
    html = html.replace('<link rel="icon" type="image/jpeg" href="./sudormrf.jpg">',
                        '<link rel="icon" type="image/svg+xml" href="./assets/logo.svg">')
    html = html.replace('<link rel="apple-touch-icon" href="./sudormrf.jpg">',
                        '<link rel="apple-touch-icon" href="./assets/logo.svg">')
    html = html.replace('<meta name="robots" content="noindex">', "")
    return html


def main() -> int:
    if not SRC.exists():
        sys.exit("source.html missing")
    html = rewrite(SRC.read_text(encoding="utf-8", errors="replace"))
    OUT.write_text(html, encoding="utf-8")

    missing = [p for p in ("mirror-note", "sudormrf", "sudoremove. All rights")
               if p in html]
    print(f"wrote {OUT} {OUT.stat().st_size / 1024:.0f} KiB")
    print("leftover branding:", missing or "none")
    print("logo refs:", html.count("./assets/logo.svg"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
