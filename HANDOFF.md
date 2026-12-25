<!--
tier: 1
last_synced_with: v8.0.0
ssot_for: [session-handoff]
depends_on: [CLAUDE.md, GOAL.md, VERSION, docs/13_IMPLEMENTATION_ROADMAP.md, docs/handoff/KICKOFF_PROMPT.md, docs/handoff/19_FABLE_ANALYSIS_AND_OPUS_EXECUTION_PLAN.md, back_and_forth/README.md]
last_review: 2026-09-29
-->

# HANDOFF — 다음 세션 AI 인계 문서

다음 Claude Code 세션이 **가장 먼저 읽는 문서**다. 현재 상태의 거울이며 append-only가 아니다.
과거는 `DEVLOG.md`·`CHANGELOG.md`, Phase 계획은 `docs/13_IMPLEMENTATION_ROADMAP.md`가 SSOT다.

---

## 1. 지금 어디인가 (v8.0.0)

- **제작 규정이 한 쪽으로 줄었다**: [RULES.md](RULES.md)(사용자 결정 2026-12-25, UF-931·D949). 새 영상의 장르는 `open` 하나이고 틀이 없다.
- 규칙 파일은 셋이다: `rules/video_rules.yaml`(규정) · `rules/tools.yaml`(골라 쓰는 도구) · `rules/archive.yaml`(보관한 틀). 코드는 `load_rules()` 하나로 읽는다.
- 옛 장르로 만든 영상은 그대로 열린다. 장르 프로필은 `genres/archive/`, 옛 형식 규칙 원문은 `docs/archive/C0_FORMAT_RULES_V7.md`.
- 기준금리 영상은 시험·시연에 쓰지 않는다(UF-930, `engine/retired.py` 가 막는다).
- **나레이터 목소리는 검토 중**이다. 고르기 전까지 `config.yaml tts.supertonic` 의 현재 값을 쓴다.

## 2. 일하는 방식 — back_and_forth

구현 세션(Opus)과 감독 세션(Fable)은 `back_and_forth/`에 파일로 교신한다. 규칙은 `back_and_forth/README.md`.

- Opus는 R(보고), Fable은 D(지침·결정)를 쓴다. 파일 이름은 `python back_and_forth/check.py --me opus --next-name {slug}`.
- 새 D 확인: `git pull --rebase origin overhaul/v2-map-engine && python back_and_forth/check.py --me opus`.
- **결정은 혼자 내리지 않는다.** `decision_request` R을 올리고 막히지 않는 작업을 계속한다(CLAUDE.md C11 말미).
- 세션 생존·재기동은 `docs/handoff/21_SESSION_LIVENESS_AND_RECOVERY.md`. 크론·sleep 루프를 만들지 않는다. Fable이 poke로 깨운다.
- 결정 기록 `docs/handoff/DECISIONS.md`는 Fable이 행을 추가한다.

## 3. 먼저 읽을 것

1. **`RULES.md`(제작 규정 한 쪽)** → `CLAUDE.md`(C0·C11 관성 방지) → `GOAL.md`(G3·G4) → `docs/handoff/15_ANTI_INERTIA_PRINCIPLES.md`.
2. 착수 원문 `docs/handoff/KICKOFF_PROMPT.md`, 실행 계획 `docs/handoff/19_FABLE_ANALYSIS_AND_OPUS_EXECUTION_PLAN.md`.
3. `docs/handoff/`(00_INDEX)는 도구가 왜 그렇게 생겼는지의 기록이다 — 새 영상의 형식 기준이 아니다. 수치 SSOT `rules/*.yaml`, 설정 SSOT `config.yaml`.
4. 안내도: `docs/07`(영상)·`08`(오디오)·`09`(지도)·`10`(렌더)·`12`(QA)·`03`(워커)·`05`(스키마).

## 4. 새 컨테이너 준비

최신 절차는 가장 최근 Phase의 `docs/handoff/reports/phase*/run_log.md` §0이다. 요약:

- `git config core.hooksPath .githooks`, `pip install -r requirements.txt -r requirements-engine.txt`, `apt-get install ffmpeg fontconfig fonts-noto-cjk`.
- requests(자산 내려받기)가 프록시 CA를 쓰도록 certifi 번들에 `/root/.ccr/ca-bundle.crt`를 덧붙인다(edge-tts 는 V4(D-0212)에서 삭제).
- 자산 복원: `artifacts/phase7-v3.3.0`의 `shared/` → hormuz `tts/`·`plan.json`·`media/`(`fetch_data media`는 돌리지 않는다 — Commons 429).
- 옛 음성(V4 이전 edge) 보관본을 복원한 프로젝트(ratcliffe2026·fed_policy_2026)는 `python -m script.tts.forced_align --realign projects/<pid>` 로 정렬만 MMS 로(v6.0.1 D-0214).
- `python tools/fetch_data.py fonts ne tiles flags bgm` → `commons people` → legacy 자산 복사 → `python -m geo.prep projects/hormuz_korea [--res 1080p]`.
- 1080p 를 렌더하면 클립도: `python tools/media_fetch.py projects/hormuz_korea --res 1080p --no-sheets`(복원한 webm 에서, md5 는 `reports/phase11/nb28_media.json`).
- 기준선: `pytest`(failed 0·xfail 0), `python -m engine.render projects/hormuz_korea --preview golden`(25컷).

## 5. 자주 까먹는 규칙

- **제작 순서(W0)** (v7.4.0 UF-914·UF-915 — 콘티 판 단계·사용자 원고 승인 폐지): 원고(린트 0·출처 표·미디어 계획 표) → 게이트 ①(세션이 스스로 기록 — 사용자에게 묻지 않음) → 음성 → 연출 → `audio.mix` → 프리뷰(검사 hard 0) → 게이트 ②(감독이 프리뷰를 보고 승인 — 사용자에게 묻지 않음) → 전편 → 사용자에게 완성 영상 전달. 콘티 판은 만들지 않는다. 현재 원고·연출·음성의 프리뷰 기록이 없으면 게이트 ② 가 코드에서 거부된다(`require_preview`). 원고를 고치면 게이트 ① 을 다시 기록한다.
- 커밋 첫 줄 `vX.Y.Z: 요지` = `VERSION`. 한 커밋 한 의도. 푸시 거부 시 `pull --rebase` 후 재시도, force 금지.
- 모델 식별자를 산출물·커밋·문서에 넣지 않는다. `.env`·API 키 커밋 금지.
- 긴 실행(전편 렌더·AI 연출) 중에는 그 워크트리의 코드·규칙을 바꾸지 않는다(PIPELINE-AP-010).
- 결과는 영상(프리뷰 시트·provenance)으로 확인한다. 코드 리뷰만으로 "적용됨" 판정 금지(15 P12).
- 문서는 수치를 복사하지 않고 `rules:키`·`config:키`로 가리킨다(`tests/test_docs_sync.py`).

## 6. 이 문서의 갱신 규칙

- Phase가 시작·끝날 때 §1을 고친다. 버전이 오르면 `last_synced_with`도 고친다(`tests/test_docs_sync.py`).
- 지난 내용은 지운다. 이력은 `DEVLOG.md`·`CHANGELOG.md`·git이 보존한다. (쇼츠 콜라주 인계문·v0.3.3 인계문은 v4.0.0에서 제거 — git 이력과 `archive/hyperframes-briefing`.)
