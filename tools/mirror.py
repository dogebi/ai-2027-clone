#!/usr/bin/env python3
"""sudoremove.com 의 AI 2027 글을 정적 미러 + 새 디자인(kmeans-kv-cache 계열)으로 만든다.

파이프라인
  1) Astro 산출물(CSS·이미지·파비콘)을 로컬 경로로
  2) 추적/Astro 런타임 스크립트 제거
  3) 내부 링크 → 원문 절대 URL, iframe 지연 로딩
  4) 헤더·푸터 브랜드를 새 로고로
  5) 테마 토글·언어 전환·읽기 진행 막대와 사이트 CSS 주입

    python tools/mirror.py            # source.html -> index.html
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source.html"
OUT = ROOT / "index.html"
ORIGIN = "https://sudoremove.com"
NL = chr(10)

HEADER_BRAND = (
    '<a href="./" class="logo" data-astro-cid-qlfjksao>'
    '<img src="./assets/logo.svg" alt="AI 2027 대조 노트" width="40" height="40" class="logo-image" data-astro-cid-qlfjksao>'
    '<span class="logo-text" data-astro-cid-qlfjksao>AI 2027<span class="cursor cursor-blink" data-astro-cid-qlfjksao>_</span></span></a>'
)

FOOTER_BRAND = (
    '<div class="footer-brand" data-astro-cid-35ed7um5>'
    '<a href="./" class="logo" data-astro-cid-35ed7um5>'
    '<img src="./assets/logo.svg" alt="AI 2027 대조 노트" width="32" height="32" class="logo-image" data-astro-cid-35ed7um5>'
    '<span class="logo-text" data-astro-cid-35ed7um5>AI 2027</span></a>'
    '<p class="tagline" data-astro-cid-35ed7um5 data-i18n="foot.tagline">AI 2027 시나리오를 현실 사건과 대조한 기록</p></div>'
)

NAV = (
    '<div class="nav-desktop" data-astro-cid-qlfjksao>'
    '<a href="#top" class="nav-link active" data-i18n="nav.top">처음</a>'
    '<a href="#scenes" class="nav-link" data-i18n="nav.scenes">장면</a>'
    '<a href="#sources" class="nav-link" data-i18n="nav.sources">출처</a>'
    '<div class="site-tools">'
    '<div class="languages" role="group" aria-label="언어">'
    '<button type="button" data-lang="ko" aria-pressed="true">KO</button>'
    '<button type="button" data-lang="cn" lang="zh-CN" aria-pressed="false">CN</button>'
    '<button type="button" data-lang="jp" lang="ja" aria-pressed="false">JP</button>'
    '<button type="button" data-lang="en" lang="en" aria-pressed="false">EN</button>'
    '</div>'
    '<button type="button" class="theme-btn" id="theme-toggle" aria-label="테마 바꾸기">테마</button>'
    '</div></div>'
)

HEAD_BOOT = (
    "<script>" + NL
    + "try {" + NL
    + "  var th = localStorage.getItem('a27-theme');" + NL
    + "  var lg = localStorage.getItem('a27-lang');" + NL
    + "  document.documentElement.dataset.theme = ['light','dark'].includes(th) ? th : (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');" + NL
    + "  document.documentElement.dataset.lang = ['ko','cn','jp','en'].includes(lg) ? lg : 'ko';" + NL
    + "} catch (e) {}" + NL
    + "</script>" + NL
    + '<link rel="stylesheet" href="./assets/site.css">'
)


def rewrite(html: str) -> str:
    # 1) 로컬 자산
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
        return attr + '="' + ORIGIN + path + '"'

    html = re.sub(r'(href)="(/[^"]*)"', fix, html)

    # 4) 임베드 지연 로딩
    def lazy(match: re.Match) -> str:
        tag = match.group(0)
        return tag if "loading=" in tag else tag.replace("<iframe", '<iframe loading="lazy"', 1)

    html = re.sub(r"<iframe[^>]*>", lazy, html)

    # 5) 브랜드
    html = re.sub(r'<a href="https://sudoremove\.com/" class="logo"[^>]*>.*?</a>',
                  HEADER_BRAND, html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-brand".*?</div>\s*</div>', FOOTER_BRAND + "</div>",
                  html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-links".*?</div>\s*(?=<!-- Social -->)', "", html, count=1, flags=re.S)
    html = re.sub(r'<div class="footer-social".*?</div>\s*</div>', "</div>", html, count=1, flags=re.S)
    html = re.sub(r"<p[^>]*>&copy; 2026 sudoremove\. All rights reserved\.</p>",
                  "<p data-astro-cid-35ed7um5>&copy; 2026 AI 2027 대조 노트</p>", html)
    html = html.replace('<link rel="icon" type="image/jpeg" href="./sudormrf.jpg">',
                        '<link rel="icon" type="image/svg+xml" href="./assets/logo.svg">')
    html = html.replace('<link rel="apple-touch-icon" href="./sudormrf.jpg">',
                        '<link rel="apple-touch-icon" href="./assets/logo.svg">')
    html = html.replace('<meta name="robots" content="noindex">', "")

    # 6) 새 디자인·테마·언어
    html = html.replace("</head>", HEAD_BOOT + NL + "</head>", 1)
    html = re.sub(r'<div class="nav-desktop"[^>]*>.*?</div>', NAV, html, count=1, flags=re.S)
    html = re.sub(r"<body([^>]*)>", r'<body\1>' + NL + '<div class="read-progress" id="read-progress" aria-hidden="true"></div>', html, count=1)
    html = html.replace('<main class="flex-1"', '<main class="flex-1" id="top"', 1)
    html = html.replace('<article class="a27"', '<article class="a27" id="scenes"', 1)
    html = html.replace("</body>",
                        '<p id="lang-note" class="lang-note" hidden></p>' + NL
                        + '<script src="./js/i18n.js"></script>' + NL
                        + '<script src="./js/site.js" defer></script>' + NL
                        + "</body>", 1)
    return html


def main() -> int:
    if not SRC.exists():
        sys.exit("source.html missing")
    html = rewrite(SRC.read_text(encoding="utf-8", errors="replace"))
    OUT.write_text(html, encoding="utf-8")

    checks = {
        "site.css": "assets/site.css" in html,
        "theme toggle": "theme-toggle" in html,
        "languages": 'data-lang="en"' in html,
        "progress": "read-progress" in html,
        "no sudoremove branding": "sudormrf" not in html and "sudoremove. All rights" not in html,
    }
    print("wrote", OUT, f"{OUT.stat().st_size / 1024:.0f} KiB")
    for k, v in checks.items():
        print(("ok  " if v else "FAIL") + " " + k)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
