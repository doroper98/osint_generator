<!--
tier: 1
last_synced_with: v8.0.0
ssot_for: [ai-assistant-rules, code-style, commit-conventions]
depends_on: [RULES.md, GOAL.md, DOCS_GOVERNANCE.md, docs/handoff/15_ANTI_INERTIA_PRINCIPLES.md]
last_review: 2026-09-29
-->

# CLAUDE.md — AI Assistant Operating Rules

본 문서는 본 저장소에서 일하는 모든 AI 어시스턴트(Claude Code 포함)와 개발자가
따라야 하는 작업 규칙을 정의합니다. 위반 시 코드 리뷰 또는 git hook에서 차단됩니다.

---

## C0. 제작 규정 — `RULES.md` 한 쪽이 먼저다 (사용자 결정 2026-12-25, UF-931·D949)

> 사용자 원문: **"아니 양식을 만들지 말자. 아주 기본적인 자막 표현법, 나레이터, 발음 규약, 정도만 규정으로 두고 나머지는 주제에 따라 만드는걸로 하면 어때?"**

1. **영상을 만들기 전에 [RULES.md](RULES.md) 를 읽는다.** 고정 규정은 자막·나레이터·발음·사실과 권리·하지 않는 것·보내기 전 한 번 보기, 여섯 가지뿐이다. 다른 문서와 부딪히면 `RULES.md` 를 따른다.
2. **형식은 정하지 않는다.** 무대·구성·길이·차트 모양·사진 배치는 주제를 보고 정한다. 이전 영상의 짜임을 본떠 채우지 않는다. 새 틀·장르·예시 영상을 만들지 않는다.
3. **새 영상의 장르는 `open` 하나다.** `new-project` 가 그렇게 만든다. 옛 장르 여섯 개(`genres/archive/`)와 형식 규칙(`rules/archive.yaml`, `docs/archive/C0_FORMAT_RULES_V7.md`)은 이미 만든 영상을 다시 열 때만 쓴다. 지우지 않는다.
4. **지도·차트·3D 는 골라 쓰는 도구다**(`rules/tools.yaml`). 도구를 쓰면 그 도구의 검사가 켜진다. 검사의 층은 `rules/video_rules.yaml` 의 `qa_checks.tiers`.
5. **새 의견을 받았다고 규정을 늘리지 않는다.** 원장(C12)에 적고 그 영상을 고친다. 규정 한 쪽에 올릴지는 사용자에게 묻는다. 한 쪽 분량은 `tests/anti_inertia/test_one_page_rules.py` 가 지킨다.

### C0.0 디자인 — 고급스러운 디자인이 먼저다 (사용자 지시 2026-11-17, UF-906·D914)

1. **첫 판정 기준은 "고급스러운가"다.** 기능과 수치가 맞아도 보기 나쁘면 불합격이다. 이것은 판정 기준이지 형식이 아니다.
2. 기준은 사용자가 준 레퍼런스다(`docs/handoff/reports/benchmark_wartech_2026-11-17.md`). 요소 모양의 합격 시안은 `docs/handoff/reports/skin_design_language_2026-11-17.md`.
3. **기준금리 영상은 시험·시연·미리보기 어디에도 쓰지 않는다(사용자 지시 2026-12-25, UF-930·D948).** 새 기능은 지금 만드는 영상이나 합성 입력(`tests/fixtures/synthetic_timeline`)으로 확인한다. 옛 금리 영상 셋은 음성·렌더가 막혀 있다(`rules qa_checks.retired_projects`). 금리를 주제로 한 영상은 사용자가 주문할 때만 새 프로젝트로 만든다.
4. **감독이 실물을 눈으로 보고 판정한 뒤에만 보낸다.** 시험 통과와 수치 일치는 합격이 아니다.

**다시 들여오지 않는 것 — 사용자가 이미 뺀 것(`docs/handoff/KICKOFF_PROMPT.md` §5):**
- 고정 막 구성
- 모서리의 브랜드명, 섹션 번호, 섹션 제목 (모서리에는 날짜만)
- 도장, 비네팅
- 문장마다 카메라 이동, 줌이 튀어 오르는 연출
- 한꺼번에 튀어나오는 관계선
- AI 상투 문구 (`docs/handoff/03` §2, `rules/video_rules.yaml banned_phrases`)
- 발음 텍스트 안의 숫자와 기호

**경계(반드시)**: 보기 좋음은 **사실 정확성·검증(GOAL G4)·권리(C9) 위에서** 추구한다. 정확성을 깨는 영상미는 영상미가 아니다.

### C0.1 byte-equal 비적용

이번 개편에는 **"기존 출력 불변(byte-equal)" 원칙을 적용하지 않는다.** 기준은 v3 골든 재현이다
(`docs/handoff/15` §3 P7). "flag OFF 면 출력이 같아야 한다"는 이유로 새 기능을 추가형·OFF 기본값에
가두지 않는다.


### C0.2 표준 음성 — 사용자 확정, 다시 묻지 않는다 (2026-10-11)

사용자 지시(2026-10-11): "내가 정한 목소리와 억양을 우리 저장소의 표준 목소리로 적용하는 거야. 앞으로 추가로 물어보지 말고."
아래가 **모든 영상의 표준 음성**이다. 새 영상마다 목소리·억양·속도를 사용자에게 다시 묻거나 청취 판정을 요청하지 않는다.
청취 자료는 결과 보고에 첨부만 한다. 바꾸는 것은 **사용자가 먼저 지적할 때만**이고, 그때도 규칙 파일 개정(사람 승인)으로 한다(C11 P11).

| 항목 | 표준 값 | 근거·정본 |
|---|---|---|
| 엔진·목소리 | Supertonic 3(오픈소스, ONNX CPU, 고정 revision) 남성 프리셋 **M3**, 속도 **0.95** | 사용자 결정 D146 · `config.yaml tts.backend_default: supertonic`·`tts.supertonic` |
| 문장 끝 억양 | 발음 텍스트가 "~니다" 로 끝나면 **끝 3글자 구간을 4반음 선형 하강**(시안 C), 그 앞은 원음 그대로. 추적기 옥타브 오류 정리 포함 | 사용자 결정 D169(시안 C) · D175 · D181 · `rules/video_rules.yaml tts_rules.prosody.final_fall`(v5.20.0·v5.20.2) |
| 단어 정렬 | MMS 강제 정렬(CC BY-NC 4.0, 수익화와 무관하게 사용) | 사용자 결정 D151 · D171 · `config.yaml tts.alignment` |
| 음악 대비 | 음악 베드는 **아주 낮게, 처음부터 끝까지 같은 높이**: `audio.bed_gain` 0.057, 내레이션 사이에서 올리지 않는다(`audio.duck_depth` 0). 내레이션 구간 음악은 내레이션보다 20.5 dB 넘게 낮아야 한다(`audio.qa.music_under_narration_db`, 넘으면 mux 실패) | 사용자 결정 UF-922·D937(2026-11-17 "배경음악이 나레이션을 방해하는 수준이야. 아예 아주 낮게 죽여놔. 나레이션의 사이사이에 볼륨을 키우는 노력을 기울일 필요 없어") — 옛 값 0.43·덕킹 0.5(D169)는 대체 |
| 금지 | ElevenLabs 등 유료 TTS(`tts.elevenlabs_allowed: false`, 호출 차단). edge-tts 백엔드는 v5.23.0 V4(D-0212)에서 삭제됨(다시 넣으면 시험 실패) | 사용자 결정 D127 · D146 |

**검토 중(2026-12-25)**: 사용자가 "목소리를 좀 더 진중하면서 의심을 갖고 있는 듯한 목소리로" 를 물어 견본을 만들고 있다. 고르기 전까지 위 값을 쓴다. 바꿀 때 고칠 곳은 `config.yaml tts.supertonic`(목소리·속도) 하나다.

이 표의 값은 **다시 들여오면 안 되는 것**(C0 목록)과 같은 무게로 고정이다 — 그 목록은 뺀 것을 다시 넣지 말라는 뜻이고, 이 표는 정한 값을 바꾸지 말라는 뜻이다. 구현은 값을 코드 상수로 두지 않고 config·규칙 파일에서만 읽는다(C11 P3).
---

## C1. 언어와 톤

- **세션 톤**: 한국어, 친절하고 평이한 문장, 어려운 개념은 풀어서 설명.
- **코드**: 식별자는 영문 snake_case / PascalCase. 주석·docstring은 한글 허용.
- **시스템 프롬프트**: 한국어 + 영어 혼용 가능.
- **commit message body**: 한글/영문 자유, 첫 줄은 영문 prefix + 한글 요약 가능.

## C2. Python 코드 규칙

| 항목 | 규칙 |
|---|---|
| Python | 3.11+ (3.10 이하 호환성 보장 안 함) |
| 타입 힌트 | **필수**. 모든 함수 시그니처에 적용 |
| 데이터 모델 | **Pydantic v2 BaseModel만 사용**. raw dict로 도메인 데이터를 다루지 않는다 |
| 문자열 포맷 | 시스템 프롬프트는 `.replace()` 사용. `.format()`은 JSON `{}`와 충돌하므로 금지 |
| import | 표준 라이브러리 → 서드파티 → 로컬, 각 블록 사이 빈 줄 1개 |
| 비동기 | TUI / subprocess 라우팅은 `asyncio` 기반 |
| 검증 | 코드 변경 후 `python -m py_compile <file>` 통과 |

## C3. JSON 계약

- 모든 JSON 산출물은 `schema_version` 필드를 가져야 합니다. (현재 v1)
- 모든 JSON 산출물은 `schemas/models.py`의 Pydantic 모델로 파싱/검증 가능해야 합니다.
- 신규 필드 추가는 호환되는 방향(optional)부터 시도. Breaking change는 `schema_version`을 올립니다.

## C4. Worker 작성 규칙

1. Worker는 **반드시 `workers/base_worker.py:BaseWorker`를 상속**합니다.
2. Worker는 **사용자에게 질문하지 않습니다**. 판단이 필요하면 task_result에 `status="needs_user_confirmation"`을 남기고 종료합니다.
3. Worker는 **다른 Worker의 산출물을 수정하지 않습니다**. 자기 자신의 `output_refs`만 씁니다.
4. Worker는 **`task_result.json`을 반드시 남기고 종료**합니다. (성공/실패/사용자필요 모두 마찬가지)
5. Worker는 **stdout 로그를 1줄 1이벤트** 원칙으로 출력합니다. Log Router가 파싱합니다.

## C5. 커밋 / 버전 규칙 (모든 곳에 버전 표기 의무)

> 사용자는 브랜치보다 **버전**을 기준으로 본 시스템과 소통합니다. 모든 산출물에 버전을 박아 둡니다.

### C5.1 버전의 단일 출처 (SSOT)

- **`VERSION` 파일** (저장소 root) 한 줄. 예: `0.1.0`.
- 모든 다른 곳은 본 파일을 읽거나 동기화됩니다.

### C5.2 버전 표기 의무 대상

| 대상 | 형식 | 갱신 책임 |
|---|---|---|
| `VERSION` 파일 | `MAJOR.MINOR.PATCH` 한 줄 | 버전 증분 시 |
| `orchestrator/__init__.py:__version__` | `"X.Y.Z"` | 버전 증분 시 |
| 모든 마크다운 YAML 헤더 `last_synced_with` | `vX.Y.Z` | 버전 증분 시 |
| 모든 JSON 산출물 `schema_version` | 정수 | schema_version 증분 시 (별개) |
| 커밋 메시지 첫 줄 | `vX.Y.Z: {summary}` | 커밋 시 |
| `docs/branches.html` 헤더 | 현재 `VERSION` 표시 | 자동 (JS가 raw 파일 fetch) |

### C5.3 커밋 prefix 검증

- `.githooks/commit-msg`가 첫 줄을 검사:
  - 정규식: `^v\d+\.\d+\.\d+: .+`
  - `VERSION` 파일과 일치하는지 확인.
- rebase/cherry-pick 시에만 `SKIP_VERSION_CHECK=1` 허용.

### C5.4 버전 증분 규칙

| 종류 | 트리거 |
|---|---|
| **MAJOR** | `GOAL.md` G1·G2·G3·G4 변경(G3 는 v4.0.0 D64 추가 — GOAL §G3 머리말), 또는 JSON `schema_version` 증분 |
| **MINOR** | Phase 완료, 새 Worker 추가, 새 Review Gate 추가 |
| **PATCH** | 버그 수정, 문서 보강, 비기능 개선 |

### C5.5 한 커밋 = 한 버전 증분 (원칙)

여러 변경을 한 커밋에 묶지 마십시오. 한 커밋 당 한 가지 의도, 한 버전 prefix.

## C6. Antipattern / Incident 기록

문제가 발생하면 다음 순서로 처리합니다.

1. **재현**: 최소 재현 절차를 확보합니다.
2. **분류**: 어느 카테고리인지 결정합니다.
   - `TTS-AP-N`: TTS 발음/억양 관련
   - `PIPELINE-AP-N`: Orchestrator·Worker·Task Queue 관련
   - `RIGHTS-AP-N`: 권리·라이선스 관련
   - `RENDER-AP-N`: Remotion·FFmpeg 관련
   - `SCHEMA-AP-N`: JSON 계약 위반
   - `LLM-AP-N`: 구독 LLM Bridge / `claude`·`codex` CLI subprocess 호출 관련 (docs/ADDENDUM_04 참조)
3. **기록**: `docs/ANTIPATTERNS/{CATEGORY}_ANTIPATTERNS.md`에 새 N번을 **append**합니다.
4. **구조적 조치**: 같은 클래스의 버그가 재발하지 않도록 검증기·테스트·git hook을 추가합니다.
5. **DEVLOG**: `DEVLOG.md`에 한 줄 요약과 AP 번호를 남깁니다.

**과거 항목 수정은 금지**입니다. 잘못된 항목은 `[superseded by TTS-AP-NN]`로 마킹만 합니다.

## C7. 문서 변경 전파

코드 변경 시 다음 문서 동기화가 필요한지 확인합니다.

| 코드 변경 | 동기화 대상 |
|---|---|
| `schemas/models.py` | `docs/05_DATA_SCHEMA_SPEC.md`, `docs/02_SYSTEM_ARCHITECTURE.md` |
| 새 Worker 클래스 | `docs/03_AGENT_ARCHITECTURE.md` |
| 새 Review Gate | `docs/12_QA_AND_REVIEW_SPEC.md`, `GOAL.md` G3 |
| `__version__` 증분 | `CHANGELOG.md`, 모든 Tier 1·2 YAML 헤더 |
| 새 카테고리 | `GOAL.md` G2, `docs/04_DYNAMIC_INTAKE_PAGE_SPEC.md` |
| `RULES.md`(사용자 승인 뒤에만) | `rules/video_rules.yaml` 값, `prompts/open_*.md` 결과 |
| `rules/video_rules.yaml`·`tools.yaml`·`archive.yaml` | `prompts/` 재생성 결과 확인, `tests/anti_inertia/` 통과 |
| 새 이벤트 타입·패널 종류·미디어 형태 | 스키마·렌더러·프리뷰 예제 **세 곳 동시** (`rules/video_rules.yaml registries`) |
| `docs/handoff/*` | `docs/handoff/19` §3 판정표, `docs/handoff/DECISIONS.md` |
| `sketch/` · `rules/video_rules.yaml sketch:` | `docs/handoff/22_SKETCH_TRACK.md`, `.claude/skills/*/SKILL.md` |

## C8. 작업 흐름 (AI 에이전트용)

0. **`docs/handoff/15`(관성 방지 원칙)를 읽지 않고 오케스트레이터·워커·엔진을 수정하지 않는다.**
1. **읽기 우선**. 기존 파일을 수정하기 전에 반드시 Read.
2. **작은 단위 커밋**. 한 커밋은 한 가지 의도.
3. **테스트 가능한 산출물**. 매 Phase는 `python -m py_compile`과 import smoke test 통과.
   **검증 시간 규칙(사용자 결정 2026-10-11, D187)**: 변경마다 전체 pytest(35~43분)를 돌리지 않는다. 변경마다는
   관련 테스트 파일 + `tests/anti_inertia` + 영향받는 테마의 골든 25컷만(3~5분). 전체 pytest 는 **하루 1회**(그날 첫 보고 또는 야간)와
   **main 병합 직전**에만. 구현 세션이 같은 커밋에서 전체를 통과했으면 감독 세션은 재실행하지 않고 타깃·골든만 확인하고 수치는
   인용으로 적는다. 느린 e2e·렌더 테스트는 pytest 마커로 분리해 빠른 묶음(`-m "not slow"`)을 둔다.
   **검증·시연은 지금 다루는 주제로만 한다(사용자 지적 2026-12-07, UF-928·D945).** 사용자 원문: "그리고 자꾸 옛날 주제로 뭐 검증좀 하지마."
   사용자에게 보내는 점검 그림·검수 시트·시연 영상은 지금 만드는 영상·기능의 주제로 만든다. 새 기능을 확인하려고 옛 프로젝트(호르무즈·칸나이·옛 미사일 사건 등)를
   손으로 다시 그려 대조하지 않는다. 보고에 옛 주제 검증 결과를 늘어놓지 않는다 — 실패나 위험이 있을 때만 한 줄로 적는다. 자동 회귀 시험(pytest·골든)은
   그대로 돌되 통과는 보고 거리가 아니다. 구현 지시서에도 옛 프로젝트 수동 대조를 넣지 않는다.
4. **무리하게 미래 기능을 만들지 않는다**. 본 Phase 범위 안에서만 구현.
5. **사용자가 명시적으로 요청하지 않은 PR 생성 금지**.
   **구현 에이전트를 둘 이상 띄우기 전에 범위와 예상 비용(토큰)을 한 줄로 먼저 알린다(사용자 지적 2026-11-17, UF-909·D921).** 끝나면 쓴 비용과 사용자가 볼 결과물(엔진 실물)을 같이 보고한다.
6. **지시를 받으면 사용자에게 다시 묻지 않고 완성 영상까지 바로 간다 — 콘티 판 단계도, 사용자 원고(자막) 승인 단계도 없다(사용자 결정 2026-11-17, UF-914·UF-915, D932·D933).**
   사용자 원문: **"콘티 단계 없애. 그냥 바로 영상 제작으로 간다. 규칙으로 적용해."** · (원고 승인 단계를 남길지 묻자) **"원고 승인도 없앤다"**
   - **사용자에게 원고를 보내 승인을 기다리지 않는다.** 게이트 ①(script_approval)은 세션이 스스로 기록하는 내부 점검이다 — 린트 오류 0, 출처 표(출처 없는 수치 0),
     미디어 계획 표를 확인한 뒤 `approve --gate script_approval` 을 기록하고 바로 음성으로 간다. 승인 기록에 원고 지문이 남고, 그 뒤 원고를 고치면 게이트 ① 을 다시
     기록한다(게이트 ② 의 `orchestrator.project_manager.require_preview` 가 원고 지문을 대조한다).
   - **콘티 판(animatic)을 만들어 사용자에게 보내 흐름 검토를 받는 단계는 폐지됐다.** 음성 → 연출 → `python -m audio.mix` → 프리뷰(검사 hard 0) → 게이트 ② → 전편으로
     바로 간다(`WORKFLOWS.md` W0). 게이트 ② 는 콘티 판 기록을 요구하지 않고 현재 연출로 만든 프리뷰 기록으로 판정한다. `engine.render --animatic` 렌더 모드는 남아 있지만
     흐름의 단계가 아니고 사용자에게 보내 검토받는 자료가 아니다.
   - **게이트 ②(preview_approval)도 사용자에게 묻지 않는다.** 감독이 프리뷰 시트를 눈으로 보고 승인한다(C0.0 §6).
   - 사용자는 **완성 영상**과 원고·출처·크레딧 자료를 받는다. 사람 검토가 빠진 만큼 정확성·검증·권리(C0 경계·GOAL G4)를 지키는 책임은 세션에 있다 — 린트·검증 hard 를
     0 으로 맞추지 못하면 영상을 보내지 않고 멈춰 보고한다(C11 P6).
   - 이 두 단계를 의무로 다시 넣지 않는다. 옛 결정 PIPELINE-AP-014("콘티 판은 건너뛰지 않는다")·PIPELINE-AP-015 의 "자막 점검 요청" 은 이 결정으로 대체됐다.
7. **제작한 자산은 공용 자산으로 보관한다(사용자 결정 2026-10-04, PIPELINE-AP-016).** 초상·휘장 등 영상 제작 중 만든 자산은 프로젝트 폴더
   (저장소 미추적)에만 두지 않고 `python tools/asset_library.py promote projects/{pid}` 로 `assets/library/people`·`assets/emblems/files` 에
   권리 기록과 함께 올린다. 다음 영상은 공용 자산을 먼저 쓴다(새로 받거나 다시 만들지 않는다). 프리뷰 전 `asset_library.py check` 가 0 이어야 한다(게이트 ② 가 확인한다).

## C9. 보안 / 권리

- `.env`, `credentials.json`, OAuth 토큰을 커밋하지 않습니다.
- X / Telegram / 기사 영상 다운로드 시 `rights_status`를 반드시 기록합니다.
- AI 이미지 가공은 GOAL G4-10(v1.0.0 개정) 조건 하에 허용: 실존 요소는 실자료 입력 가공만,
  무입력 사실 생성 금지, 도구·원본·프롬프트 기록 의무, 사실 텍스트는 코드 렌더.
- 미검증·논평 정보는 영상 본문(자막·내레이션·카드·패널)에 `<미검증>` 같은 라벨을 **넣지 않는다**(사용자 결정 2026-09-29, D85).
  표기는 엔딩 카드 맨 마지막 줄에 **가장 작은 글씨** 한 줄(`rules end_card.notice_unverified`)로만 한다. 검증 상태 자체는 claims·provenance 에 그대로 기록한다(제목·썸네일 금지는 GOAL G4-7 그대로).

## C10. (폐지) 외부 코드 리뷰 — codex review

프로젝트 극초반 codex 코워킹 실험용 절차였음. **v0.43.1 에서 사용자 결정으로 완전 폐지** —
트리거·역할 분담·review-prompt 전달 규칙 모두 효력 없음. AI 어시스턴트는 본 절차를
실행하지 않는다. (과거 실행 기록은 DEVLOG / CHANGELOG / HANDOFF 의 이력으로만 남음.)


## C11. 관성 방지 규칙 (필독 `docs/handoff/15`)

"새 기능을 만들었는데 결과물에 나타나지 않는다"를 막는 규칙이다. **주입하지 말고 교체한다.**
근거는 agents_reviewer 실제 사고(미배선 게이트, 조용한 드롭, 모델 상수 override, 파국 폴백,
byte-equal 원칙)다. 위반은 `tests/anti_inertia/`가 잡는다.

| # | 규칙 |
|---|---|
| P1 | 새 엔진(`engine/`, `script/`, `audio/`)은 오케스트레이터 밖 독립 패키지 + CLI. 오케스트레이터는 얇은 어댑터(`engine_service.py`)로 호출만 하고 입력 파일을 쓰지 않는다. |
| P2 | 옛 경로는 플래그가 아니라 **삭제**로 끝낸다. 보존은 `archive/hyperframes-briefing` 브랜치. |
| P3 | 규칙 SSOT는 `rules/video_rules.yaml` 하나. **워커 프롬프트 코드 상수 금지** → `prompts/*.md` 템플릿 + 규칙 파일에서 생성. 모델명·주요 설정은 `config.yaml` 한 곳, 모듈 상수 override 금지. |
| P4 | 프롬프트가 예시로 보여 주는 출력은 해당 Pydantic 스키마를 그대로 통과해야 한다(테스트로 강제). |
| P5 | 영상마다 `out/provenance.json`으로 "이번 영상에 실제로 쓰인 기능"을 증명한다. 돌지 않은 단계는 기록하지 않는다. |
| P6 | **조용한 드롭·폴백 금지.** 검증 실패는 오류 또는 `drops[]` 기록 후 실패. **폴백으로 옛 스타일 영상을 내보내지 않는다.** |
| P7 | 헌법(CLAUDE.md·GOAL.md)의 영상 기준이 먼저 바뀐다(C0, G7). |
| P8 | 장면 구성·연출은 LLM+사용자, 렌더 수치·검증·권리는 코드. **코드가 "정규화"로 LLM 구성을 옛 모양으로 되돌리지 않는다.** |
| P9 | 각 LLM 단계는 자기 몫의 입력만 본다. 이전 버전 산출물·옛 템플릿을 "참고"로 넣지 않는다. |
| P10 | 레지스트리에 없는 이벤트 타입·패널·미디어 형태 = 오류. 레지스트리에 있는데 렌더러가 없음 = 오류. |
| P11 | QA 판정·사용자 피드백을 live 프롬프트에 **자동 편입 금지**. 반복 지적은 규칙 파일 개정(사람 승인) → 프롬프트 재생성. |
| P12 | 변경은 한 번에 하나, 결과는 영상(프리뷰 컨택트 시트 + provenance)으로 확인. 코드 리뷰만으로 "적용됨" 판정 금지. |

개편 중 결정은 `docs/handoff/DECISIONS.md`에 한 줄씩 append 한다(판정 기준 ① 되돌릴 수 있는 선택
우선 ② 핸드오프 문서를 따름 ③ 핸드오프와 저장소 실측 규칙이 충돌하면 저장소 규칙 + 기록).
**결정 주체(2026-09-27 사용자 지시)**: 구현 세션은 결정을 혼자 내리지 않는다. `back_and_forth/`에
`decision_request`를 올리고 감독 세션(Fable)이 결정한다(`back_and_forth/README.md` §6.4). 사용자 고유 결정
(같은 문서 §7)은 Fable도 결정하지 않고 사용자에게 묻는다.

## C12. 사용자 의견 원장 — 기록·재발 방지 의무 (v5.22.0, 사용자 지시 2026-10-11, D-0200)

> 사용자 원문: **"내가 코멘트 한 사항들은 모두 기록되고 재발이 되면 안돼."**

1. **수신 즉시 기록**: 사용자가 영상·화면·소리·작업 순서에 준 의견은 받은 그 자리에서 `rules/user_feedback.yaml`(정본)에 원문 그대로 새 UF 번호로 append 한다.
   고친 뒤가 아니다. 과거 줄은 고치지 않는다(장치·상태 칸 보강만). 문서 표는 `python tools/feedback_ledger.py --write` 로 만든다.
2. **장치 기한 = 다음 영상 게이트 전**(v7.0.0, 사용자 결정 D217 "잠금 풀어"·D218 "재발방지를 위한 검사는 다음번 영상에서 적용해야지 당연히"): 각 의견에는 재발하면 실제로 실패를 내는 장치(checks id·테스트·규칙 키·검증 함수)를 단다.
   의견을 받은 **그 영상**은 고쳐서 먼저 보낸다 — 그 영상의 장치 없는(status open) 의견은 게이트 ② 를 막지 않고 경고 줄(UF 번호·원문)로 승인 기록에 남는다. 장치는 영상 전달 뒤 첫 작업으로 단다.
   **앞선 영상**의 의견이 장치 없이 다음 영상의 `approve --gate preview_approval` 에 오면 거부된다(`orchestrator.project_manager.require_feedback_guards`, 우회 플래그 없음). 기록 의무(1)는 그대로다.
   장치가 실제로 있는지는 `tests/anti_inertia/test_user_feedback_guards.py` 가 강제한다. 영상마다 provenance `user_feedback_guards` 에 돈 장치와 결과가 남는다.
3. **저장소 전체 적용**: 장치는 모든 렌더 경로(콘티 판·프리뷰·전편, 본 엔진·스케치)에 같은 규칙 키로 건다. 한 트랙에만 걸린 장치는 미보호다(UF-02 교훈).
4. **재발 = 새 번호 + recurs_of + AP 항목 + 장치 보강**: 같은 의견이 다시 나오면 원래 장치가 왜 못 잡았는지 `docs/ANTIPATTERNS/` 에 남기고 장치를 고친다.

## C13. 전달 패키지 — 제목·설명·태그·썸네일 (v7.4.0, 사용자 지시 2026-11-06, UF-177·UF-178, D540·D542)

> 사용자 원문: "이건 영상 줄때 매번 만들어서 주는 규칙으로 하자. 제목, 설명, 태그, 썸네일" · "썸네일 아주 만족해. 지정경제학적 테마와
> 전쟁사/역사물에 대한 테마는 색조만 살짝 다르게 적용할 수 있도록 저장소 최상위 규칙에 적어두고, 일관된 디자인이 유지 될 수 있도록 해."

1. **전편 전달본마다 네 가지를 함께 준다**: 제목·설명·태그·썸네일. `tools/deliver_package.py` 가 네 항목과 한도(제목 100자, 설명 5,000자,
   태그 500자, 썸네일 1280×720·2 MB 이하)를 검사하고 하나라도 없거나 넘으면 실패한다(조용한 생략 금지, C11 P6). provenance `delivery_package` 에 기록한다.
2. **썸네일 = 타이틀 카드의 확대판.** 영상 타이틀 카드와 같은 장면·같은 글꼴·같은 코드(`engine.fullcards.draw_title_card`)로 그린다. 제목만
   `thumbnail.title_scale` 배로 키우고(폭을 넘으면 띄어쓰기에서 2줄, 어절 안에서 자르지 않는다), 최외곽에서 `thumbnail.border.inset` 안쪽에 얇은 금빛 선
   한 줄을 두른다. 썸네일 전용 문구·화살표·얼굴 확대·AI 생성 그림·이중선·장식 모서리 금지. 사용자 합격 기준 = us_midterms_2026 썸네일(2026-11-06, png md5 b8830301).
3. **장르 테마는 색조만 다르다.** 두 테마가 정식이다 — 지정학·경제(`geo_econ`, 현행 한색 계열)와 전쟁사·역사(`war_history`, 살짝 따뜻한 계열).
   구도·글자 크기·줄바꿈·테두리 기하·여백은 완전히 같고, `rules/video_rules.yaml thumbnail.themes` 는 **색 값만** 가진다. 장르 프로필이 기본 테마를
   정하고(지도 테마 D154 와 같은 방식), 연출이 바꾸면 사유를 남긴다. 세 번째 테마는 사용자 결정으로만 추가한다. 테스트가 두 테마의 기하 동일성을 강제한다.
4. **제목은 검증된 사실만**(G4, 낚시 금지), 영상 타이틀과 달라도 된다(썸네일 문구는 영상 타이틀 그대로). **설명**은 `projects/{pid}/description.yaml` 에서
   도구가 만든다 — 요약 2문단, 챕터(장면마다 한 줄), 자료(매체명·날짜 요약 + 주요 링크), 실제로 쓰인 사진·음악·지도 크레딧, 표기, 해시태그 3.
   쓰지 않은 자산의 크레딧은 거짓 출처다. **태그**는 쉼표 구분, 한국어 주제어 + 영문 2~3개.
5. 배율·inset·색 등 값은 `rules/video_rules.yaml thumbnail:`·`delivery_package:` 가 정본이다. 코드 상수 금지(C11 P3). 값 변경은 사용자 판정 뒤 규칙 개정으로만.

---

본 문서를 위반하는 PR은 자동으로 차단되어야 합니다. 차단 메커니즘이 아직 없다면
관련 PR과 함께 git hook 또는 CI 검증기를 추가합니다.
