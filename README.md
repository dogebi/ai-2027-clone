# AI 2027 — 정적 미러

sudoremove.com 의 글 <AI 2027, 예측을 현실에 대조하다>를 오프라인에서도 열리도록 정적 미러로 만든 페이지입니다.

- 원문: https://sudoremove.com/knowledge/articles/ai-2027/
- 배포: https://dogebi.github.io/ai-2027-clone/

## 무엇을 했나

`tools/mirror.py`가 원문 HTML을 받아 다음만 바꿉니다.

1. Astro가 뿜은 CSS·이미지·파비콘을 로컬 경로로 다시 씀(`_astro/`, `assets/`)
2. Astro 런타임 청크와 Cloudflare 이메일 난독화 스크립트 제거 → 404·추적 없이 동작
3. 내부 링크(`/knowledge`, `/about` …)는 원문 사이트 절대 URL로 변경
4. iframe(PDF·YouTube 2개)은 `loading="lazy"`로 지연 로딩
5. 맨 위에 미러 고지 배너 삽입, `<meta name="robots" content="noindex">`

```bash
python tools/mirror.py     # source.html -> index.html
python -m http.server 8260 # http://127.0.0.1:8260/
```

## 파일

```
source.html   원문 스냅샷 (2026-12 시점)
index.html    미러 결과물 (생성물, 직접 수정하지 않음)
_astro/       원문 CSS 2개 (index.css, ai-2027.css)
assets/       본문 그림 4장
tools/        mirror.py
```

## 저작권

글과 그림의 권리는 원저자와 Epoch AI(그래프, CC BY)에 있습니다. 이 저장소는 원문을 읽기 쉽게 보관하려는 개인 미러이며, 상단 배너와 푸터 출처 표기를 그대로 유지합니다. 원문이 바뀌면 `source.html`을 다시 받아 재생성하면 됩니다.
