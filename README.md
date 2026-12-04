# 상장규정 Q&A (설치형 웹앱)

Claude 아티팩트 "상장규정 Q&A"를 서버 없는 PWA로 옮긴 것입니다. 화면·원문(corpus 폴더)·검색·답변 형식은 아티팩트와 같습니다.

## 원문 파일 구성

- `corpus/index.json`: 수록 원문 목록(docs)과 조각 파일 순서(parts), 개정 전 조각 파일(legacy)
- `corpus/<문서ID>-<해시>.json`: 문서 하나의 조각 배열. 파일 이름에 내용 해시가 붙어, 원문을 바꾸면 그 문서 파일만 이름이 바뀌고 기기는 바뀐 파일만 새로 받습니다.
- 고칠 때는 `tools/corpus_tool.py`의 `load()`로 읽고 `save()`로 씁니다. 쓰지 않게 된 조각 파일은 `save()`가 지웁니다.
- 설치형 웹앱은 조각 파일을 별도 캐시(kqa-corpus)에 두므로 앱 버전(sw.js의 VER)을 올려도 원문을 다시 받지 않습니다.
- 법령과 금융위 고시 등은 `tools/mirror_import.py`로 국가법령정보 원문의 공개 미러(legalize-kr, admrule-kr) Markdown을 조각 형식으로 바꿔 교체할 수 있습니다. 내용이 같은 조문은 기존 조각 ID를 유지하고, 바뀐 조문의 예전 조각은 legacy로 옮겨 과거 답변의 칩이 계속 열리게 합니다.
- 수록 외 조회의 행정규칙 목록 `lawx_adm.json`은 `tools/build_adm_index.py`로 admrule-kr 파일 목록에서 만듭니다(금융위, 금감원, 공정위, 중기부, 산업부, 과기정통부, 식약처, 보건복지부, 재경부, 국세청, 고용노동부, 지식재산처, 개인정보위, 법무부의 고시, 예규, 훈령, 세칙).

## 바뀐 점
- AI 답변: 본인 Anthropic API 키로 브라우저에서 `api.anthropic.com`을 직접 호출합니다(`api.js`). 키는 기기의 localStorage에만 저장됩니다.
- 설정: 메뉴 > 설정 맨 위 "Claude API"에서 키 입력·연결 확인, 모델(Opus 5.5 기본, Sonnet 5.5, Fable 5.2, Haiku 5.5), 노력 수준(낮음/보통/높음)을 고릅니다.
- 설치·오프라인: `manifest.webmanifest`, `sw.js`. 원문 검색은 오프라인에서도 동작합니다. 제개정 피드는 `schung-pixel/krx-rule-feed`를 그대로 읽습니다.
- 내려받기: md/zip 내려받기는 브라우저 다운로드로 바꿨습니다.
- 수록 외 법령 조회: 앱에 없는 법률, 시행령, 시행규칙은 Claude가 `lookup_law` 도구로 공개 법령 저장소 legalize-kr(법제처 국가법령정보 원문의 비공식 미러)에서 필요한 조문만 받아 읽고, 답변에 "(수록 외 조회)"로 표시합니다. 온라인일 때만 동작하며 서버와 인증키가 필요 없습니다. 아티팩트 화면에서는 다른 호스트 호출이 막혀 있어 이 도구를 쓰지 않습니다.

## 배포
정적 파일뿐이라 GitHub Pages, Cloudflare Pages 등 어디든 올리면 됩니다. 로컬 확인은 `python3 -m http.server` 후 `http://localhost:8000`.

## 주의
- 아티팩트에 쌓인 질문 기록은 도메인이 달라 넘어오지 않습니다.
- API 키가 브라우저에 저장되므로, Console에서 이 앱 전용 키를 만들고 월 사용 한도를 걸어 두시기를 권합니다.
