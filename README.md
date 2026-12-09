# 뭐라노? — 게임 화면 번역기

Windows Steam 게임 화면의 영어 텍스트를 읽어(OCR), 게임 맥락을 살린 한국어 번역을 보여주는 도구.
번역과 글자 인식은 모두 PC 안에서 무료로 돈다 (유료 API·외부 서버 없음).

## 지금 상태 (개발 중)

- 된 것: 글자 읽기(RapidOCR) → 한국어·숫자 줄 걸러내기 → 잘린 줄 문단으로 묶기 → 게임 프로필·용어집을 넣은 로컬 번역(Ollama)
- 처음 버전: F9를 누르면 맨 앞 창을 캡처해 번역을 원문 위에 띄운다 (`python -m src.app minecraft`)
- 번역 상자는 원문 배경색·글자색에 맞춰 그리고, 한 번 번역한 문장은 저장해 두었다가 바로 보여 준다
- 아직 안 된 것: 화면이 바뀌면 자동 번역, 설치 파일
- 할 일 목록과 진행 상황: `docs/tasks.md`

## 친구용: 내려받아서 쓰기

[Releases](https://github.com/Kyu-Kim0222/game-translator/releases)에서 zip을 받아 풀고 `뭐라노.exe`를 실행한다. 자세한 사용법은 zip 안의 `사용법.txt`.

## 설치 파일 만들기 (개발자용)

```
python tools/make_icon.py
python -m PyInstaller --noconfirm --windowed --icon icon.ico --name "뭐라노" --add-data "profiles;profiles" --add-data "assets;assets" --collect-data rapidocr --collect-binaries onnxruntime --exclude-module torch --exclude-module torchvision --exclude-module matplotlib --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.QtPdf --exclude-module PySide6.QtQuick --exclude-module PySide6.QtQml --exclude-module PySide6.Qt3DCore --exclude-module PySide6.QtMultimedia --exclude-module tkinter --exclude-module cryptography run_translator.py
```
그 뒤 `dist/뭐라노/_internal/cv2/opencv_videoio_ffmpeg*.dll`(동영상용, 안 씀)을 지우고 `사용법.txt`를 넣어 압축한다.

## 개발용으로 실행해 보기

1. Python 3.11, [Ollama](https://ollama.com) 설치
2. `pip install -r requirements.txt`
3. `ollama pull exaone3.5:7.8b`
4. `python -m src.app` 실행 (게임은 작업 표시줄 "번" 아이콘 메뉴에서 고른다) → 게임(테두리 없는 창 모드)에서 F9 → 번역이 원문 위에 뜬다. 다시 F9 → 지운다
   - 번역이 이상하면 번역이 떠 있을 때 F10 → `문서\게임번역기_문제저장\`에 화면과 결과가 저장된다. 이 폴더를 개발자에게 보내 주면 고친 버전을 배포한다
5. 스크린샷 파일로 시험: `python tests/demo_pipeline.py <스크린샷.png> minecraft`

참고: `tests/fixtures/minecraft/`의 스크린샷은 다른 사람이 찍은 이미지라 저장소에 올리지 않았다 (정답 파일만 있음).

## 폴더 구조

```
game-translator/
├── README.md                 ← 지금 이 파일. 구조와 읽는 순서 안내
├── CLAUDE.md                 ← AI(Claude)가 이 저장소에서 일할 때 지킬 규칙
└── docs/
    ├── spec.md               ← 무엇을, 왜 만드는가 (핵심 명세)
    ├── plan.md               ← 어떻게 만드는가 (설계·기술 선택)
    ├── tasks.md              ← 실제로 할 일 목록 (작은 단위, 검증 기준 포함)
    └── decisions/
        ├── 0001-overlay-vs-file-patch.md  ← 오버레이 vs 파일 패치
        ├── 0002-language.md               ← 개발 언어 (Python)
        └── 0003-local-model.md            ← 무료 로컬 번역 모델
```

## 각 파일의 역할

| 파일 | 역할 | 언제 고치나 |
|---|---|---|
| `CLAUDE.md` | AI에게 주는 "작업 규칙서". 코딩 원칙(Constraints), 금지 사항, 문서를 읽는 순서를 적는다. Claude Code는 이 파일을 자동으로 읽는다. | 규칙이 바뀔 때만. 자주 바꾸지 않는다. |
| `docs/spec.md` | **무엇(What)과 왜(Why)**. 사용자 문제, 목표, 기능 요구사항, 성공 기준, 범위 밖(Non-goals). 기술 이야기는 최소화. | 요구사항이 바뀔 때. 바뀌면 plan/tasks도 따라 바뀐다. |
| `docs/plan.md` | **어떻게(How)**. 구조(캡처→OCR→번역→오버레이), 기술 후보, 맥락 번역 전략, 위험 요소. spec의 각 요구사항이 plan의 어디에서 해결되는지 연결한다. | 설계를 바꿀 때. |
| `docs/tasks.md` | **할 일(Do)**. plan을 1~2시간 단위 작업으로 쪼갠 체크리스트. 각 작업에 "검증 방법"이 붙어 있다. AI에게 일을 시킬 때 이 목록의 한 줄씩 넘긴다. | 작업을 끝낼 때마다 체크. |
| `docs/decisions/` | **결정 기록(ADR)**. "왜 A 대신 B를 골랐나"를 짧게 남긴다. 나중에 같은 고민을 반복하지 않게 해 준다. | 중요한 선택을 할 때 새 파일 추가 (`0002-...md`). |

## 작업 흐름 (SDD 사이클)

1. `spec.md`를 읽고 고친다 → 무엇을 만들지 합의
2. `plan.md`를 채운다 → 어떻게 만들지 결정 (애매하면 `decisions/`에 기록)
3. `tasks.md`에서 한 줄을 골라 AI에게 맡긴다
4. 작업의 "검증 방법"으로 확인 → 체크 → 다음 줄
5. 하다가 spec이 틀렸다는 걸 알게 되면, **코드보다 spec을 먼저 고친다**

## 왜 이렇게 가볍게 했나

GitHub Spec Kit 같은 "정석" SDD는 기능마다 `specs/001-기능명/` 폴더를 만들고
그 안에 spec, plan, research, data-model, contracts, quickstart, tasks를 따로 둔다.
팀 단위 대형 프로젝트에는 맞지만, 1인이 만드는 작은 도구에는 문서 관리가 코드보다 커진다.
그래서 **spec / plan / tasks 파일 3개 + 결정 기록**만 둔다.
나중에 기능이 커지면(예: 마인크래프트 리소스팩 생성기) 그때 `docs/specs/002-기능명.md`처럼 나누면 된다.
