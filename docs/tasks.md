# Tasks

> `plan.md`를 작은 작업으로 쪼갠 목록. 위에서부터 하나씩 진행한다.
> 각 작업은 **검증**이 통과해야 끝난 것이다. AI에게 맡길 때는 한 줄씩 넘긴다.

## Phase 0. 결정 마무리
- [x] T0.1 spec.md의 속도·비용·언어·오버레이·BO3 항목 채우기
- [x] T0.5 단계(대·중·소)별 로컬 모델 후보를 Ollama로 설치하고 fixture 문장 20개 번역 비교 → 모델 확정 — 검증: 비교표가 `decisions/0003-local-model.md`에 추가됨 (잠정: exaone3.5:7.8b, T2.5에서 재확인)
- [x] T0.2 언어 결정: Python → `decisions/0002-language.md`
- [x] T0.3a 실제 스크린샷 전에 쓸 합성 테스트 이미지 생성 (카드·툴팁·대화·한국어 섞임 12장, 정답 JSON 포함) — 검증: `python tests/test_synthetic_fixtures.py` 통과
- [ ] T0.3 게임별 샘플 스크린샷 수집 (게임당 5~10장, 마인크래프트는 툴팁·퀘스트·가이드북 각각) — 검증: `tests/fixtures/<게임>/`에 파일 존재

## Phase 1. 파이프라인 한 줄 뚫기 (MVP 최소)
- [x] T1.0 화면 변화 감지 (바뀐 뒤 멈춘 순간만 신호) (`src/watcher.py`, 가짜 게임 창 시험: 정지 중 0회, 화면 바뀐 뒤 1회. 번역 창은 캡처에서 제외) — 검증: 정지 화면에서 신호 0회, 메뉴 열 때 1회
- [ ] T1.1 단축키로 게임 창 캡처해 PNG 저장 (구현: `src/capture.py`, F9. 남은 것: 실제 게임 3개에서 확인) — 검증: 3개 게임 모두 테두리 없는 창 모드에서 캡처 성공
- [x] T1.2 저장된 이미지에서 OCR로 텍스트+좌표 추출 (`python tests/test_ocr.py`, 마인크래프트 실제 화면 8/8) — 검증: fixture 이미지에서 원문 대부분 일치 (수치 기준은 spec 성공 기준)
- [x] T1.3 한국어/숫자만 있는 줄 걸러내기 (`python tests/test_text_filter.py`) — 검증: 한글 섞인 fixture에서 한글 줄이 번역 대상에 없음
- [x] T1.3b 여러 줄로 나뉜 문장을 한 문단으로 묶기 (plan ③, `python tests/test_paragraphs.py`) — 검증: `quest_storage.png`에서 "Place it by your chest, plug in the terminal, and enjoy some simple storage!"가 한 덩어리로 번역됨
- [x] T1.4 텍스트 → 로컬 모델로 한국어 번역 (프로필 없이 기본, `python tests/test_translator.py`) — 검증: 문장 5개 번역 결과 출력, 외부 네트워크 요청 0회
- [ ] T1.5 번역 결과를 옆 말풍선으로 표시 (가장 단순한 형태) (구현: `src/overlay.py`, `python -m src.app minecraft`. 원문 위 어두운 상자로 표시. 남은 것: 실제 게임에서 클릭 통과 확인) — 검증: 게임 위에 뜨고, 마우스 클릭이 게임으로 통과됨
- [ ] T1.6 원문 위치에 배경색 상자로 덮고 한국어 그리기 (구현: `src/colors.py`. 마인크래프트 화면 3장 눈으로 확인, 나머지 확인 남음) — 검증: 마인크래프트 퀘스트·가이드북 fixture 10장 중 8장 이상 원문이 보이지 않고 번역이 상자 안에 들어감

## Phase 2. 맥락 번역
- [x] T2.1 게임 프로필 + 용어집 파일 형식 정하고 Slay the Spire 프로필 작성 (`profiles/*.json`, 마인크래프트 프로필도 추가) — 검증: 프로필 로드 테스트
- [ ] T2.2 번역 요청에 프로필·용어집 포함 (구현 완료, `python tests/test_profile_translation.py` 8/8. 남은 것: 마인크래프트 화면 전체로 성공 기준 1·2 확인) — 검증: spec 성공 기준 1 (용어집 용어 모두 지킴)
- [x] T2.3 최근 문장 N개 맥락 포함 (앞 화면의 "영어 → 한국어" + 같은 화면 앞 문단, `python tests/test_context.py`) — 검증: 연속 대사 번역에서 화자·말투 유지 확인
- [ ] T2.3a 캐릭터별 말투를 프로필에 넣고 반영 — 검증: 같은 캐릭터 대사 5개가 같은 말투
- [x] T2.4 캐시 (`src/cache.py`, `python tests/test_cache.py`: 두 번째 호출 0회, 6ms) — 검증: 같은 화면 두 번째 요청 시 API 호출 0회
- [ ] T2.6 모델 단계 설정 + VRAM 감지 후 추천 (구현: `src/settings.py`, 작업 표시줄 메뉴. EXAONE 3.5 2.4b/7.8b/32b. 2.4b 비교 완료(decisions/0003), 32b는 24GB 이상 PC에서 확인 필요) — 검증: 설정 한 줄로 모델 교체, 재시작 후 반영
- [ ] T2.5 게임 중 영향 측정 (번역할 때 프레임·VRAM) — 검증: 게임 프레임 하락이 체감 안 되는 수준

## Phase 3. 다듬기
- [ ] T3.1 지연 측정 및 개선 (2026-12-08: OCR 그래픽카드, localhost→127.0.0.1(요청마다 2초 낭비 제거), 색 계산 numpy. 마인크래프트 화면 12장 처음 평균 2.3초(최대 5.6초), 같은 화면 0.24초) — 검증: spec 성공 기준 3 (3초 이내)
- [ ] T3.2 무결성 확인 — 검증: spec 성공 기준 4 (Steam 무결성 검사 변경 0개)
- [ ] T3.3 사용 안내(README) 작성 — 검증: 처음 보는 사람이 따라 해서 실행 가능
- [ ] T3.4 (빌드 완료 v0.1.0: PyInstaller 폴더+zip 149MB, 이 PC에서 exe로 F9·F10 동작 확인. 남은 것: Python·Ollama 없는 다른 PC에서 확인) 친구용 설치 파일: .exe 하나 + 번역 모델·OCR 모델 포함 또는 자동 다운로드 (NFR-7) — 검증: Python이 없는 PC에서 설치부터 첫 번역까지 성공

## Phase 2b. 친구 배포 대비
- [x] T2.8 작업 표시줄 아이콘 메뉴 + 설정 파일 (게임 고르기, 자동 번역, 모델 크기, 끄기) — `src/app.py`, `src/settings.py`
- [x] T2.9 F8을 누르고 있는 동안 원문 보기 (FR-6a)
- [x] T2.11 Esc로 번역 중단 (FR-14), 자동 번역 기본으로 켜기 (FR-1)
- [x] T2.12 영역 선택 번역: F7 또는 메뉴로 영역 고르기, 영역 지우기 (FR-9, `src/region_picker.py`) — 검증: 영역 안 글자만 번역됨
- [x] T2.13 번역 엔진(Ollama)이 꺼져 있으면 다시 켜고 번역
- [x] T2.14 모드팩 미리 번역 (FR-15, `src/modpack.py`, `src/pretranslate.py`, `python tests/test_modpack.py`). 남은 것: 실제 CurseForge 모드팩으로 확인, "Nutrients: %s" 같은 자리표시 문장 맞추기
- [x] T2.15 번역 켜기/끄기(FR-16), 첫 실행 안내 창(FR-17, `src/welcome.py`), F7 다시 누르면 영역 해제(FR-9), 브라우저 탭·주소창 제외(FR-18, 창 주인 프로그램 이름으로 판단)
- [x] T2.16 F6 켜기/끄기, 북마크 줄 제외, 안내 창 새 디자인, 코드로 그린 아이콘 (`src/icons.py`)
- [x] T2.17 시작 방식(FR-11, `src/startup.py`), 게임 자동 인식(프로필 windows), 모드 문장 빈칸(%s) 맞추기
- [ ] (보류) 따라가기 모드: 움직이는 글씨를 F7 영역 안에서 계속 번역 — 2026-12-09 Kyu 보류
- [ ] (보류) FR-6b 용어 설명: 프로필 용어집에 설명이 있는 단어만 — 2026-12-09 방향 제안, Kyu 확인 전
- [x] T2.18 완전히 지우기 메뉴 (`src/uninstall.py`): 설정·번역 모델·프로그램 폴더·(선택) 문제 저장 폴더·Ollama, 시작 프로그램 등록 해제
- [ ] T2.10 첫 실행 준비: Ollama·모델이 없으면 설치·다운로드 (`src/setup_check.py`) — 검증: Ollama 없는 PC에서 첫 실행으로 번역까지
- [x] T2.7 F10 문제 저장 (FR-13, `src/report.py`. 가짜 게임 창으로 확인) — 검증: F9 번역 후 F10을 누르면 `문서\게임번역기_문제저장\<시각>\`에 original.png, translated.png, result.json이 생김

## 나중 (별도 spec 필요)
- 번역 수정 → 용어집 자동 저장 (FR-8)
- 자막 영역 자동 연속 번역 (FR-9)
- 마인크래프트 리소스팩 생성기 (FR-10)
- 번역 수정 기록이 수백 개 쌓이면 LoRA 미세조정 실험
