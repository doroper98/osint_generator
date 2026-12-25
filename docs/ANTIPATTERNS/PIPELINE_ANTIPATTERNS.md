<!--
tier: 3
last_synced_with: v4.0.0
ssot_for: [pipeline-antipatterns]
depends_on: [../02_SYSTEM_ARCHITECTURE.md, ../ADDENDUM_01_ORCHESTRATOR_COMMAND_CENTER_LAYOUT.md]
last_review: 2026-05-19
-->

# Pipeline Antipatterns

본 문서는 Orchestrator·Worker·Task Queue·Log Router 관련 안티패턴 카탈로그입니다. **append-only**.

각 항목은 [README.md](README.md)의 표준 포맷을 따릅니다.

---

## PIPELINE-AP-001 — Worker가 사용자에게 직접 stdin으로 질문
- **증상**: Worker subprocess가 `input("계속하시겠습니까?")`를 호출 → TUI가 멈춤.
- **나쁜 예**: `confirm = input(...)`
- **좋은 예**: `TaskResult(status="needs_user_confirmation", warnings=["..."])` 반환.
- **자동 조치**: `workers/base_worker.py`가 stdin을 `/dev/null`로 묶어 차단. CI lint로 `input(` 패턴 검사.
- **회귀 테스트**: pending
- **발견 버전**: v0.1.0
- **상태**: active

## PIPELINE-AP-002 — Worker가 task_queue.json을 직접 갱신
- **증상**: Worker가 자기 자신의 status를 task_queue.json에 직접 쓴다 → Orchestrator의 단일 쓰기자 원칙 깨짐.
- **좋은 예**: Worker는 `task_result.json`만 작성. Orchestrator가 task_queue.json을 동기화.
- **자동 조치**: `task_queue.json`은 Orchestrator 프로세스만 쓰기. base_worker가 의도적 검증.
- **회귀 테스트**: pending · **발견 버전**: v0.1.0 · **상태**: active

## PIPELINE-AP-003 — Worker subprocess hang 시 stale 미감지
- **증상**: 외부 API 호출이 무한 대기하면 Worker Slot이 영원히 running.
- **좋은 예**: heartbeat timeout (config: `command_center.heartbeat_timeout_sec`, 기본 60초) 후 `stale` 전환 + 재배정 옵션.
- **자동 조치**: Worker Slot Manager의 polling.
- **회귀 테스트**: pending · **발견 버전**: v0.1.0 · **상태**: active

## PIPELINE-AP-004 — depends_on 순환 의존
- **증상**: task A가 B에 의존, B가 A에 의존 → 영원히 queued.
- **자동 조치**: `task_queue.json` 로드 시 토폴로지 정렬로 사이클 검출. 사이클이면 즉시 fail.
- **회귀 테스트**: pending · **발견 버전**: v0.1.0 · **상태**: active

## PIPELINE-AP-005 — Log Router 패널 버퍼 무제한 증가
- **증상**: 긴 작업의 로그가 TUI 메모리를 잠식.
- **자동 조치**: `command_center.log_panel_max_lines` (기본 500)로 ring buffer.
- **회귀 테스트**: pending · **발견 버전**: v0.1.0 · **상태**: active

## PIPELINE-AP-006 — Worker Slot finalize 시 terminal 상태 잔존
- **증상**: Worker subprocess 종료 후 slot 상태를 `completed` / `failed` / `waiting_user` 로 두면, 다음 tick 에서 `_find_idle_slot()` 이 None 을 반환하여 후속 task (예: `depends_on` 가 충족된 task) 가 영영 `queued` 로 남는다.
- **나쁜 예**: finalize 시 slot.status 를 `completed`로 유지.
- **좋은 예**: finalize 직후 즉시 `idle` 로 환원. "지금 누가 일하는가" 는 `worker_slots.json`, "누가 무엇을 끝냈는가" 는 `task_queue.json` 으로 책임 분리.
- **자동 조치**: `orchestrator/worker_slot_manager.py:_finalize_slot` 에서 slot.status = `idle` 즉시 적용. 마지막 worker 정보는 stdout 로그가 보존.
- **회귀 테스트**: `tests/orchestrator/test_worker_slot_manager.py::test_chained_depends_on` (Phase 1 후속에서 추가)
- **발견 버전**: v0.1.0 (Phase 1 smoke test 중)
- **상태**: active

## PIPELINE-AP-007 — LLM 출력 저장 전 점검이 렌더 경로와 달라 정상 연출을 거부
- **증상**: hormuz_ai 첫 AI 연출에서 `place:` 슬롯으로 둔 뱃지가 "lon/lat 필수" 오류로 거부되고, 연출가에게 틀린 재요청이 갔다.
- **원인**: `workers/direction_io.check_direction` 이 `place` 를 버리고 모델 검증만 했다. 렌더 입력(`engine.project.load_project`)은 슬롯을 좌표로 푼 뒤 검증한다.
- **좋은 예**: 저장 전 점검 = 렌더와 **같은 함수**. `load_project(proj, direction=doc)` 로 슬롯·레지스트리·엔티티·예약영역·권리를 한 번에.
- **자동 조치**: check_direction 이 load_project 를 호출(v3.1.0).
- **회귀 테스트**: `tests/test_placement_slots.py::CheckDirectionPlaceTest`
- **발견 버전**: v3.1.0 (Phase 6.9 작업 10 실측) · **상태**: active

## PIPELINE-AP-008 — 불변 검사의 지적 표지 형식 불일치로 정당한 수정을 거부
- **증상**: 검수가 지적한 `clip:strikes`·`badge:이재명` 을 고친 연출 수정본이 "지적 없이 변경"으로 두 번 거부, 검수 루프가 0회 수정으로 멈춤.
- **원인**: 표지 `badge:이재명` 과 키 `badge|person|이재명|{앵커}` 를 부분 문자열로 비교했다. 컷 표지 `p_0136.97` 는 어떤 이벤트에도 닿지 않았다.
- **좋은 예**: 표지를 이벤트로 **해석**한다 — 타입:이름, 컷 → frames.json 활성 이벤트, 검사 id → 상세 문장 속 이름(`engine.qa.resolve_refs`).
- **교훈**: 계약 검사는 LLM 이 실제로 받는 표지 형식(프롬프트 예시)으로 단위 테스트한다. 스텁 워커 테스트만으로는 못 잡는다.
- **회귀 테스트**: `tests/test_qa_models.py` (event_ref·frame·checks id 3건)
- **발견 버전**: v3.1.0 (Phase 6.9 작업 10 실측) · **상태**: active

## PIPELINE-AP-009 — 검수 입력(frames.json)이 끝난 문장을 "진행 중"으로 적어 거짓 hard
- **증상**: taiwan_ai AI 연출(NB11)에서 엔딩 카드 컷(t=16.2)을 시각 검수가 "문장이 진행 중인데 크레딧으로 바뀌었다" order hard 2건으로 판정. 실제 문장은 9.4초에 끝났다.
- **원인**: `frames_info` 가 `cur_sentence(t)`(마지막으로 **시작한** 문장)를 sid 로 적었다. 문장이 끝난 뒤에도 sid·text 가 남는다.
- **좋은 예**: sid = 그 순간 읽는 중인 문장만. 끝난 뒤는 `after_sid`, 전면 카드는 `card`. 프롬프트에 필드 뜻을 적는다.
- **교훈**: LLM 검수의 hard 는 입력 메타데이터가 틀려도 나온다 — 판정이 흔들릴 때 입력부터 본다.
- **회귀 테스트**: `tests/test_checks.py::ChecksTest::test_frames_sid_only_while_speaking`
- **발견 버전**: v3.2.0 (Phase 6.95 NB11 실측) · **상태**: active

## PIPELINE-AP-010 — 긴 실행 중 같은 워크트리의 코드·규칙을 고쳐 실행이 반쯤 바뀐 코드를 읽음
- **증상**: Phase 10 에서 두 번. ① 480p 전편 렌더 1회차가 청크 실패로 끝났다 — 실행 중 엔진 코드를 고쳤고, 늦게 import 하는 청크 프로세스가 반쯤 바뀐 모듈을 읽었다. ② 랫클리프 AI 연출 재실행이 판 없이 멈췄다 — 실행 중 규칙(`golden`)을 옮겨, 이미 떠 있던 프로세스의 옛 스키마가 새 규칙 파일을 거부했다.
- **원인**: 청크 병렬 렌더·AI 연출 루프는 수 분~수십 분 동안 **서브프로세스를 새로 띄우며** 저장소 파일(코드·`rules/video_rules.yaml`)을 그때그때 읽는다. 같은 워크트리를 고치면 한 실행 안에서 옛 판과 새 판이 섞인다.
- **좋은 예**: 긴 실행은 고정된 워크트리에서 돌리고, 개발은 `git worktree add` 로 만든 별도 트리에서 한다. 실행 기록에 시작 커밋을 적는다.
- **교훈**: 실패가 재현되지 않으면 코드보다 먼저 "실행 중에 트리가 바뀌었나"를 본다(Phase 10 run_log §4, 단독 재실행 정상).
- **자동 조치**: 없음(운영 규칙). HANDOFF §5·docs/15 §2.3 에 규칙으로 적었다. regression_test: pending
- **발견 버전**: v3.6.0 (Phase 10 run_log §4) · **상태**: active

## PIPELINE-AP-011 — 같은 ISO 키의 국가 피처를 덮어써 나라가 바다로 그려짐(카자흐스탄)
- **증상**: 랫클리프 480p(Phase 10 v2) 모스크바 컷에서 서카자흐스탄 전역이 바다 색. hormuz W 티어(골든 25컷 포함)도 같은 결함 — KZ 는 바이코누르 조각, AU 는 애시모어·카르티에 조각만 남았다. 사용자 지적 "프랑스 때와 같은 현상".
- **원인**: `geo/prep_geometry.load_countries` 가 `G[ISO_A2_EH] = 피처` 로 넣어 **같은 키의 뒤 피처가 앞 피처를 덮어썼다**(KZ = Kazakhstan → Baykonur Cosmodrome, FR = France → Clipperton, BR·AU 부속 영토). v3 `prep3.py` 부터 있던 방식. 커버리지 검사는 G 의 대표점 한 점만 찍어 덮어쓴 작은 조각 위에서 통과했다.
- **좋은 예**: 같은 키 피처는 합집합(`unary_union`), META 는 면적이 큰 피처. 커버리지는 G 와 따로 만든 원본 합집합 영역 안의 **육지 화소 비율**로 본다(`rules geo.land_fill_min_ratio`) — 대표점 한 점이 아니라 면적.
- **교훈**: 검사기가 검사 대상(G)에서 표본을 뽑으면 G 가 틀린 경우를 못 잡는다. 기준은 조립 경로와 독립이어야 한다. 04 §3.3 의 "프랑스 버그" 도 평탄화만이 원인이 아니었을 수 있다.
- **자동 조치**: `geo.prep_tiers.fill_ratios`(면적 커버리지, 미달 = land-miss → drops), `geo_report.json` `country_area_deg2`·`fill_ratio`.
- **회귀 테스트**: `tests/test_geo_key_collision.py`(픽스처 KZ·바이코누르, 실데이터 충돌 키 전부 합집합)
- **발견 버전**: v4.1.0 (사용자 보고, back_and_forth D-0078) · **상태**: active

## PIPELINE-AP-012 — 검증 단계가 파일을 먼저 쓰고 결과 모델 검증에서 예외로 죽음(drops 있는 ok)
- **증상**: `verify-sources` 에서 근거 인용 하나만 버려져도(본문 불일치·상한 초과) CLI 가 트레이스백으로 끝났다. 그런데 `intake/claims.json`·`sources.json` 은 이미 새로 써져 있었다 — 실패인데 산출물이 남는다.
- **원인**: `orchestrator/source_verify.apply_draft` 가 파일을 쓴 뒤 `StageResult(ok=True, drops=[…])` 를 만들었다. `StageResult` 는 "drops 가 있으면 ok 일 수 없다"(15 P6)를 검증기로 막는다 → ValidationError. 테스트는 drops 없는 판정과 전부 폐기(ok=False) 판정만 다뤄 "일부 폐기" 길을 밟지 않았다. G11(v5.0.0) statement 의 단정 인용 폐기로 이 길이 흔해져 드러났다.
- **좋은 예**: 판정 → drops 가 있으면 파일을 쓰지 않고 `ok=False` + drops 사유 + 경고로 반환(재검증 1회 감수, 사용자 결정 위임 D-0122 ① A). 파일은 성공일 때만 쓴다.
- **교훈**: 결과 모델에 불변식이 있으면 그 모델을 만드는 코드의 모든 분기(특히 "부분 실패")를 테스트한다. 부작용(파일 쓰기)은 결과가 확정된 뒤에.
- **자동 조치**: `apply_draft` drops 분기(v5.0.0 G11 §3, 7cfdef6).
- **회귀 테스트**: `tests/test_g11_claim_kind.py::StatementJudgeTest::test_apply_draft_asserted_fails_with_drops_and_writes_nothing`
- **발견 버전**: v5.0.0 (G11 §3 구현 중, back_and_forth R-0143 ①) · **상태**: active

## PIPELINE-AP-013 — 검사가 라벨용 date 를 시간축 앵커로 오판해 AI 연출가를 3회 거부
- **증상**: fed_policy AI 재연출(G12 §E)에서 연출가 1~3회가 모두 "backdrop 무대의 시간축 이벤트가 차트 아일랜드 구간 밖" 오류로 거부됐다. 거부된 이벤트는 statement_diff 프리미티브였다 — 시간축에 앉지 않는 요소다.
- **원인**: `check_islands`(engine/project.py)가 이벤트에 `date` 필드만 있으면 시간축 앵커로 보았다. statement_diff 의 `date` 는 "기준 날짜" 라벨이고 `lane` 이 없다. 앵커 판정 기준을 필드 하나로 잡아 다른 뜻의 같은 이름 필드를 구별하지 못했다.
- **좋은 예**: 시간축 앵커 = `date`·`lane` 쌍. lane 없는 date 는 라벨로 본다. 연출가 거부 사유가 같은 모양으로 반복되면 LLM 보다 검사를 먼저 의심하고, llm_calls 원문과 오류 문장을 대조한다.
- **교훈**: 검사기의 오판은 LLM 재시도 비용으로 나타난다. 거부가 3회 연속이면 검사기 결함부터 본다.
- **자동 조치**: `check_islands` 앵커 판정 = date·lane 쌍(v5.1.0 G12 보정 ①, 65eda77), rules `stage_backdrop.grammar` 2줄.
- **회귀 테스트**: `tests/test_g12_island.py::WiringTest::test_timeline_events_only_inside_island`(statement_diff 라벨 date 통과·lane 있는 badge 오류)
- **발견 버전**: v5.1.0 (G12 §E fed 재연출, back_and_forth R-0148 §4·D-0127 §6) · **상태**: active

## PIPELINE-AP-014 — 콘티 판(W0)을 건너뛰고 검수 루프에서 바로 프리뷰 게이트로 감
- **증상**: hormuz-talks-2026(v5.2.0) 제작에서 연출 v1~v7 과 AI 검수 루프를 돌리는 동안 콘티 판을 한 번도 만들지 않았다. 사용자가 "콘티 짜는 것도 만들어 두지 않았었나?" 로 지적한 뒤에야 렌더했다.
- **원인**: 콘티 판은 상태가 아니라 `direction` 안의 사람 루프(handoff 16 §7)라서 `advance` 가 부르지 않고, 게이트 ② 도 확인하지 않았다. 문서(WORKFLOWS W0)에만 있는 단계는 세션이 놓치면 그대로 빠진다(15 패턴 A — 만들었지만 연결되지 않음).
- **좋은 예**: 연출 판 → `audio.mix` → `engine.render --animatic` → `out/animatic.mp4` 를 사용자에게 보내 흐름 검토 → 프리뷰 → 게이트 ②.
- **교훈**: 사람 검토 단계도 코드가 선행 조건으로 확인하지 않으면 "선택 사항" 이 된다. 문서 규칙은 게이트 검사로 받친다.
- **자동 조치**: `orchestrator.project_manager.require_animatic` — 게이트 ② 승인 전에 `out/animatic_provenance.json`(animatic_run 있음, total_sec = plan.json total ± 0.05초) 확인, 없으면 `AnimaticMissingError`(우회 플래그 없음, 사용자 결정 2026-10-01). 게이트 기록 `shown.animatic`. `engine.render --animatic` provenance 에 `animatic_run.direction_sha1`.
- **회귀 테스트**: `tests/test_gates_pipeline.py::AnimaticGateTest`(없음·미완료·옛 음성 거부, 맞으면 승인·기록)
- **발견 버전**: v5.2.0 (사용자 지적 2026-10-01) · **상태**: active [superseded by PIPELINE-AP-028 — 콘티 판 의무는 사용자 결정 2026-11-17(UF-914)로 폐지]

---

## PIPELINE-AP-015 — 원고(자막) 검토 없이 콘티 판부터 만들어 보냄
- **증상**: kaliningrad-suwalki(v5.5.1) — 원고를 내가 다듬은 뒤 게이트 ① 승인 없이 음성·연출·콘티 판을 만들어 보냈다. 사용자 결정(2026-10-04): "콘티판 제작과 더불어서 자막(대본)에 대한 점검도 요청 — 자막 → 콘티 → (승인 후) 본영상".
- **원인**: 게이트 ① 은 상태 전이로만 있었고, 엔진 CLI(`script.plan`·`engine.render --animatic`)를 직접 부르면 건너뛸 수 있었다. 게이트 ② 는 콘티 판 존재·음성 길이만 봤지, 그 콘티 판이 승인된 원고로 만들어졌는지 보지 않았다.
- **좋은 예**: 원고 → `gate-view` 자료를 사용자에게 보내 자막 점검 → `approve --gate script_approval`(원고 지문 기록) → 음성 → 연출 → 콘티 판(원고 지문 기록) → 사용자 흐름 검토 → 프리뷰 → 게이트 ② → 본편.
- **자동 조치**: 게이트 ① 승인 `shown.script_sha1`, 콘티 판 `animatic_run.script_sha1`, `require_animatic(pdir, approved_sha1)` 이 대조 — 승인 기록 없음·지문 다름 = 게이트 ② 거부(우회 플래그 없음).
- **회귀 테스트**: `tests/test_gates_pipeline.py::AnimaticGateTest::test_script_changed_after_approval_blocks_gate2`
- **발견 버전**: v5.5.1 (사용자 지적 2026-10-04) · **상태**: active [superseded by PIPELINE-AP-028 — 콘티 판과 사용자 자막 점검 요청은 사용자 결정 2026-11-17(UF-914·UF-915)로 폐지. 게이트 ① 기록과 원고 지문 대조만 남는다(`require_preview`)]

## PIPELINE-AP-016 — 제작한 자산(초상·휘장)을 프로젝트 폴더에만 두어 다음 영상에서 다시 만듦
- **증상**: kaliningrad-suwalki 에서 나토 휘장·인물 초상 5인을 만들었지만 프로젝트 `assets/`(.gitignore)에만 있었다. 다른 영상·새 세션에서는 다시 받고 다시 가공해야 했다(위키미디어 429 로 수십 분).
- **원인**: 공용 자산 자리(`assets/library`)는 사전 구축 24인만 있었고, 프로젝트에서 만든 자산을 올리는 단계가 없었다.
- **좋은 예**: 자산을 만든 뒤 `python tools/asset_library.py promote projects/{pid}` — 초상은 라이브러리(권리 기록 동반), 휘장은 `assets/emblems/files`. 다음 영상은 라이브러리·공용 파일을 먼저 쓴다.
- **자동 조치**: `tools/asset_library.py check`(승격 안 된 자산 = exit 1), `commons_fetch emblems` 가 공용 파일 우선. 권리 기록 없는 자산은 승격하지 않는다(C9).
- **회귀 테스트**: `tests/test_asset_library.py`
- **발견 버전**: v5.5.1 (사용자 지시 2026-10-04) · **상태**: active

---

> 새 패턴 발견 시 본 파일 끝에 append. 과거 항목 수정 금지.

## PIPELINE-AP-017 — 본편을 본 뒤 원고 내용을 보강할 길이 없음(reopen 은 연출로만)

- **증상(실제 현상)**: kaliningrad-suwalki 본편(v5.6.0, 2026-10-04) 사용자 지적 — "독일의 영유권이 있던 적도 없는데 갑자기 영유권 포기 이야기가 나온다, 독일 이야기가 추가돼야". 원고가 1255년(튜턴 기사단)에서 1945년(소련군 장악)으로 건너뛰어 약 700년간 독일 도시였다는 사실이 빠졌다. 원고 2문장을 더하려 했는데 `reopen` 은 렌더 이후 → direction 만 허용해 게이트 ① 로 돌아갈 수 없었다.
- **원리**: v4.7.0 D-0104 D4 의 reopen 은 "연출 다시"만 상정했다. 게이트 ② 반려는 내용 문제로 script_draft 에 갈 수 있는데, 렌더 뒤에는 같은 길이 없었다 — 원고를 손으로 고치고 게이트 ① 을 건너뛰는 우회만 남는다(PIPELINE-AP-015 위반 유도).
- **원칙**: 렌더 뒤 내용 보강도 자막 → 콘티 → 본편 순서를 그대로 탄다. 연표의 결과(1990 영유권 포기)를 말하려면 그 전제(독일 도시였던 시기)를 먼저 말한다.
- **자동 조치**: `REOPENS` 에 script_draft 추가(`reopen --to script_draft`) → transition script_approval → 게이트 ① 재승인(새 원고 지문) → 음성 → 콘티 판(지문 대조, `require_animatic`) → 게이트 ②. 테스트 `test_g65_merge.test_reopen_rules`.
- **발견 버전**: v5.6.0 · **상태**: active

## PIPELINE-AP-018 — 콘티 판이 패널·카드를 "[패널]" 상자로만 보여 줘 원고 말고는 승인할 게 없음

- **증상(실제 현상)**: kaliningrad-suwalki 콘티 판 v4(v5.6.0, 2026-10-04) 사용자 지적 — "콘티판에는 패널이라고만 나와서 대본 말고는 뭘 내가 승인할 수 있는 게 없네". 연표 카드(연도·문구)를 고친 판인데 콘티 판에는 `[패널: precedent — 쾨니히스베르크에서 칼리닌그라드로]` 상자만 나왔다. 같은 날 본편에서 "숫자나 도식화 모두 0점"(RENDER-AP-011)이 나온 것도 콘티 판에서 패널 내용을 볼 수 없었기 때문이다.
- **원리**: v4.9.0 D-0108 은 "자산 없는 환경에서 싸게 렌더"하려고 파일이 필요한 요소(사진·영상·초상)와 함께 패널·카드까지 자리표시로 바꿨다. 그런데 패널·카드는 코드가 글자·도형으로 그리는 요소라 파일이 필요 없다 — 숫자·문구·도식이라는 검토 대상 자체를 지운 셈이다.
- **원칙**: 콘티 판은 "파일이 필요한 것만" 자리표시한다. 사람이 승인해야 하는 사실 표현(숫자·날짜·문구·도식)은 콘티 판에서 실제 모양으로 보인다.
- **자동 조치**: `engine.layers.animatic.PLACEHOLDERS` 에서 card·panel 제거(전편 렌더러 그대로), 패널 안 뱃지만 `R.cache["badge_placeholder"]` 로 자리표시(초상 파일을 읽지 않음). 규칙 `animatic.placeholder.kinds` 에서 panel·card, `panel_box` 삭제(15 P2). 테스트 `test_g8_animatic`(자산 없는 렌더에 실제 패널 포함).
- **발견 버전**: v5.6.0 · **상태**: active

## PIPELINE-AP-019 — 인용·기사 조판·실사 재료가 연출 입력에 없어 화면에 0건(경고만 반복)

- **증상(실제 현상)**: kaliningrad-suwalki 본편(v5.6.0) 사용자 지적(2026-10-05) — "인물 발언을 따옴표로 표현하거나, 기사를 조판해 실제 기사처럼 보여주거나, 실사 이미지를 보여주는 장면이 이번에 없었다. 원인이 뭐지?" 연출 이벤트 quote·article·photo·clip 0건.
- **원리**: ① 인용 — 규칙은 "원문 기사에서 따옴표로 확인된 발언만 인용"인데, 연출 LLM 입력은 간접 화법 원고뿐이고 원문 따옴표("very aggressive" 등)는 추적 안 되는 verify_draft.json 에만 있었다. 확인할 길이 없어 발언 5건을 모두 "발언 요지" 카드로. (valdai 인용 8건도 사람이 넣은 것 — 연출 LLM 이 스스로 인용을 쓴 적이 없다.) ② 기사 조판·실사 — 미디어 레지스트리 등록이 손으로 하는 별도 단계라 빠졌고(44건 중 kaliningrad 0), 연출 후보가 0건이었다. ③ 매 렌더 `[media-density-total] 과소 0개` 경고가 떴지만 경고라 통과했고 나는 "결정 요청 후보"로만 적었다.
- **원칙**: 기능이 있어도 재료가 연출 입력에 없으면 화면에 나오지 않는다 — 재료 공급을 파이프라인이 한다. 0건 자체는 막지 않는다(적합한 자료가 정말 없을 수 있다 — 억지로 넣으면 사실 왜곡). 대신 0건이라는 사실과 이유를 승인하는 사람이 본다(사용자 결정 2026-10-05).
- **자동 조치**: claims `direct_quotes`(검증 단계가 본문 대조된 근거 안 따옴표 구간을 코드로 추출) → 연출 입력 "인용 후보"(`workers.direction_io.quote_candidates`). `tools/article_register.py`(확인된 기사 출처 → 기사 조판 항목, 번역 없으면 "번역 필요"로 알림). 게이트 ② `gate-view` 미디어·인용 요약(쓴 수/쓸 수 있던 수, 안 쓴 인용 후보, 무기 이름의 실사 유무, 실사 출처·라이선스, direction `media_note`). direction_grammar 2줄, WORKFLOWS W0. kaliningrad 기사 13건 등록(재렌더 없음).
- **발견 버전**: v5.6.0 · **상태**: active

## PIPELINE-AP-020 — 본편 음성을 러프 음성(edge-tts)으로 냄 · ElevenLabs 키가 있는데 "없다"고 답함

- **증상(실제 현상)**: 사용자 질문(2026-10-05) "지금 목소리는 니가 만드는 목소리야 아니면 elevenlabs 에서 api 로 불러온 목소리야" — 나는 "ElevenLabs API 키가 없어 edge-tts 로 만들었다"고 답했다. 같은 날 점검에서 환경 변수 `ELEVENLABS_API_KEY`·`ELEVENLABS_VOICE_ID`가 있고 키가 유효함(구독 조회 200, payg)을 확인 — 답이 틀렸다. WORKFLOWS W0 는 "러프 음성(edge) = 콘티 판, ElevenLabs 는 콘티 판 단계에서 쓰지 않는다"(= 본편은 ElevenLabs)인데, hormuz_korea·hormuz-talks·valdai·ratcliffe·kaliningrad 본편 모두 edge 였다.
- **원리**: 음성 단계를 매번 `--tts edge` 로 손으로 돌렸고, 본편 렌더 전에 음성 백엔드를 바꾸는 단계·검사가 없다. 키 유무를 확인하지 않고 기억으로 답했다.
- **원칙**: 환경 사실(키·설정)은 확인하고 답한다. 본편 음성 백엔드는 사용자 결정 — 유료(payg)라 비용과 함께 묻는다.
- **자동 조치**: 이 기록. 본편 음성 백엔드 강제(검사·게이트)는 사용자 결정 대기(비용).
- **발견 버전**: v5.6.0 · **상태**: active

## PIPELINE-AP-021 — 버전 자릿수가 늘자 기준선의 도장 가림 상자가 좁아 hormuz 엔딩 컷 대조 실패

- **증상(실제 현상)**: VERSION 을 5.10.0(첫 두 자리 MINOR)으로 올리자 `tests/anti_inertia/test_provenance_e2e.py::test_hormuz_preview_provenance` 가 실패했다. 25컷 중 엔딩 컷 `p_0288.44.png` 한 장만 달랐다. 엔진 코드는 바뀌지 않았다.
- **재현**: VERSION 5.10.0 으로 `python -m pytest tests/anti_inertia/test_provenance_e2e.py`. VERSION 5.9.0 으로 같은 렌더를 하면 통과한다. 두 렌더 차이는 101px, x 807~831 · y 465~469 로 도장 글자 안뿐이다.
- **원리**: 도장은 오른쪽 끝이 고정이고 왼쪽으로 자란다(`engine.fullcards.version_stamp_box`). 기준선 `stamp_box` 는 등재 당시 문자열("v5.x.0", 폭 30)의 상자를 고정 숫자로 적었다. "v5.10.0"(폭 35)이 상자 밖으로 5px 나와 가린 md5 가 달라졌다.
- **원칙**: 바뀌는 문자열을 가리는 상자는 그 문자열이 가질 수 있는 최대 폭으로 잡고, 숫자의 근거를 기준선에 적는다.
- **자동 조치**: 기준선 `stamp_box` 를 `adv("v99.99.99")` 폭(45)으로 넓히고 `stamp_box_basis` 키에 근거를 적었다. `md5_masked` 를 다시 등재했다(5.9.0·5.10.0 두 렌더가 같은 값). `tests/test_g12_version_stamp.py::test_baseline_mask_box_covers_any_version` 가 오른쪽 끝·최소 폭·현재 도장 상자 포함을 단정한다(back_and_forth D-0148).
- **발견 버전**: v5.10.0 · **상태**: resolved

## PIPELINE-AP-022 — 경로 삭제(V4) 감사가 빠른 묶음만 보고 slow 시험의 실제 프로젝트 옛 데이터를 놓침

- **증상(실제 현상)**: v5.23.0 V4(edge-tts 삭제) 뒤 병합 직전 전체 pytest 에서 3 실패(`test_g5_endcard_overflow` 2·`test_g5_labels_endcard` 1). ratcliffe2026 이 artifacts 에서 복원한 옛 edge 음성 plan 이라 `.align.json` 출처 `edge_word_boundary` 가 등록부에서 빠지자 단어 앵커 8개가 오류. 빠른 묶음(-m "not slow")·감독 빠른 묶음 모두 통과해 보이지 않았다.
- **원리**: 삭제 감사가 코드·추적 파일과 빠른 묶음만 보았다. slow 시험이 부르는 실제 프로젝트의 미추적 산출물(복원본)은 삭제한 형식의 데이터를 그대로 들고 있었다.
- **원칙**: 형식·출처를 지우는 변경은 그 형식을 담은 데이터(복원 산출물 포함)를 찾아 옮기는 단계와, 그 데이터를 보는 빠른 시험을 함께 낸다.
- **자동 조치**: `python -m script.tts.forced_align --realign <proj>`(음성·길이·voice 라벨 그대로, 정렬만 MMS, `realigned_from` 기록), 빠른 시험 `tests/test_alignment_sources_registry.py`(모든 프로젝트 정렬 출처 ⊆ 등록부 + 재정렬 함수 가짜 정렬 검사). ratcliffe2026(38)·fed_policy_2026(48) 재정렬 — 앵커 +0.11~+0.29초(옛 edge 상수 치우침, TTS-AP-082).
- **발견 버전**: v6.0.0 · **상태**: active

## PIPELINE-AP-023 — 순서 지침의 시리즈 지정을 연출 초안이 버렸고 검사가 없었다(UF-118 사진 장치의 부류 누락)

- **증상(실제 현상)**: v7.4.0 diesel_road_2026 전편 v2 — 사용자 "그래프들 왜 다 사라졌어?"(UF-126). v1 연출의 dual_line 3종(러시아 정제 처리량·경유 해상 수출·걸프 경유 순수출)이 v2 연출 재생성(AI director)에서 통째로 빠졌고 provenance drops 는 [] 였다.
- **원리**: 순서 지침 order.yaml 이 시리즈 패널을 자유 문장(instructions)으로만 적었고, 어떤 검사도 지침의 시리즈와 연출 패널을 대조하지 않았다. 같은 부류의 사진 누락에는 [media-unused](UF-118)를 달았지만 데이터 시리즈에는 장치가 없었다(장치를 사례에 걸고 부류에 걸지 않음).
- **원칙**: 연출이 그려야 할 데이터는 주문의 구조 필드(order.yaml data.series)로 적고 검사가 대조한다. 이전 승인 연출(track_v*)의 데이터 패널은 새 연출에도 있어야 한다. 빼려면 direction drops {record, reason} — 조용한 드롭 금지(P6).
- **자동 조치**: 검사 `series_unused`·`panel_dropped` hard(engine/checks.py, 콘티·프리뷰·전편 같은 run_checks), Direction.drops, director 프롬프트 규칙(rules direction_grammar 경유). 재현 시험 `tests/anti_inertia/test_series_panels_kept.py`(v2 초안 = 두 검사 실패, 복원본 = 0).
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-024 — 2차 보도 기사 카드를 원 매체(가디언)를 말하는 문장에 붙였다

- **증상(실제 현상)**: v7.4.0 diesel_road_2026 교체 3 — 사용자 "기사 조판과 자막 나래이션이 다름"(UF-130). act3_5~6 「가디언도 …」「그래서 가디언은 …」 구간에 Kyiv Independent 기사 카드(art_0001), act2_19 「이후 가디언이 …」 구간에 UNITED24 기사 카드(art_0002). 둘 다 가디언 보도를 인용한 2차 보도다.
- **원리**: 가디언 원문은 컨테이너에서 열람·권리 기록이 불가해(프록시 403) 2차 보도를 기사 카드로 등재했고, 연출이 내용이 같은 문장에 붙였다. 카드의 매체와 문장이 말하는 매체를 대조하는 검사가 없었다(article_press_missing·press_credit 은 출처 줄 유무만 본다).
- **원칙**: 문장이 매체를 이름으로 말하면 그 구간 기사 카드는 그 매체의 기사여야 한다. 2차 보도 카드는 매체 이름이 없는 문장(내용 문장)으로 옮긴다. 원 매체 기사를 확보할 수 없으면 카드를 뺀다.
- **자동 조치**: 검사 `article_outlet` hard `[article-outlet-mismatch]`(rules qa_checks.outlet_names·outlet_min_overlap_sec). 시험 `tests/test_v740_outlet_glyph.py`(현재 diesel 연출 2건 재현). 사용자 결정 D262 로 이 영상은 재렌더 없음(artifacts README 알려진 문제).
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-025 — 사용자 의견의 "고정"·"풍부하게"를 장치가 임계값·경고로 느슨하게 옮겨 재발을 통과시켰다(UF-138·139 ← UF-39·119)

- **증상(실제 현상)**: v7.4.0 showcase_econ 콘티 판 v1·v2 후보 — 사용자 "차트 액스축 스케일 고정시키라고 했지"(UF-138)·"그래프만 주구장창 … 레퍼런스 사진이나 영상 풍부하게 하란 말은 어디다 팔아먹고"(UF-139). 시간축 카메라 w 가 2400→420→330→660 으로 바뀌었고(검사 `[timeline-rescale]` hard 0 — 영상당 3회 허용), 사진 0·영상 0 이었다(`media_unused` 등은 등재 0 을 못 잡고, `photo_target_per_min` 미달은 게이트 ① 표의 사유로 통과). 감독이 Flickr 프록시 403 을 이유로 "사진 없이 진행"을 승인했다.
- **원리**: 의견을 장치로 옮길 때 감독이 원뜻("고정", "풍부하게")을 완화된 임계값(3회)·경고(사유 받고 통과)로 번역했다. 장치가 "등재된 것을 안 씀"만 보고 "애초에 없음"을 보지 않았다. 환경 차단을 공급 포기의 이유로 삼았다(Commons 는 열려 있었다).
- **원칙**: ① 사용자 원문이 절대어("고정", "하지 마")면 임계값이 아니라 0 이다. 완화는 사용자가 수치를 말할 때만. ② "부족"류 의견의 장치는 사용 비율이 아니라 **하한(밀도)** 이고 hard 다 — 사유로 통과하지 않는다. ③ 한 소스가 막히면 다른 허용 소스(Commons·미 정부)를 돌고, 그래도 0 이면 콘티 판을 만들지 않고 보고한다.
- **자동 조치**: `rules stage_timeline.axis_scale.w_changes_per_video_max` 0, 검사 `[media-density]` hard(사진+영상+컷아웃 분당 하한, 콘티·프리뷰·전편), 등재 0 프로젝트의 연출 착수 거부(`[media-none]` hard), Commons 탐색 의무(media_fetch search 기록이 provenance 에). 시험은 D-0261 §3.
- **발견 버전**: v7.4.0 · **상태**: active


## PIPELINE-AP-026 — 감독이 사용자 의견 원장에 "장치 있음 + status open" 항목을 넣어 브랜치의 모든 렌더가 막혔다

- **증상(실제 현상)**: v7.4.0 sweet-galileo de537db6(2026-11-01 16:52Z) — 감독(Fable)이 UF-207 을 `guards: [doc …]` + `status: open` 으로 append. `rules.load_user_feedback` 의 FeedbackLedger 검증("status guarded ⇔ 장치 1개 이상")이 실패해 그 브랜치의 모든 렌더가 rc=1. doc 장치의 ref 문구도 FABLE_HANDOFF 에 실제로 없었다. 쇼케이스 구현 세션이 다음 날 03:14Z 시험 묶음에서 발견(약 10시간 잠복 — 그동안 렌더가 없어 드러나지 않음).
- **원리**: 감독 컨테이너에는 cairo 가 없어 anti_inertia 시험을 돌릴 수 없다. 감독은 YAML 문법만 확인(`yaml.safe_load`)하고 스키마 검증(Pydantic)과 doc 장치 존재 확인을 건너뛰었다. 원장은 모든 렌더 경로가 읽는 파일이라 잘못 하나가 저장소 전체를 멈춘다.
- **원칙**: ① 원장(`rules/user_feedback.yaml`)을 고친 커밋은 언제나 `python -c "from rules import load_user_feedback; load_user_feedback()"` 와 doc 장치 문구 존재 확인을 거친다(cairo 없이 돈다). ② 장치를 아직 못 단 의견은 `guards` 를 비우고 open — 장치 후보는 `decision` 칸에 적는다. ③ doc 장치는 ref 문구를 같은 커밋에서 그 문서에 실제로 넣는다.
- **자동 조치**: 217c4525 로 정정(doc 문구 FABLE_HANDOFF 추가, status guarded, 원장 표 170·미보호 0). 감독 체크리스트(FABLE_HANDOFF §0-4 규칙)에 ① 을 한 줄로 추가.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-027 — 게이트 기록이 확인하지 못한 값을 숫자로 남겼다(린트 실행 실패 = '오류 6', prev/ 없음 = 컷 0)

- **증상(실제 현상)**: v7.4.0 budget_2027 — 감독 컨테이너(cairo 없음)에서 게이트 기록을 남길 때 린트 서브프로세스가 StageResult JSON 없이 죽었다. `parse_result` 는 오류 1줄 + stderr 꼬리 5줄을 errors 로 돌려주고, `script_gate_view` 가 그 개수를 세어 `lint_errors: "6"` 을 기록했다(실제 린트 오류는 0). 게이트 ② 기록(49b0e912)도 prev/ 가 없는 체크아웃이라 `cuts: "0"`, `media_used: real 5` 로 남았다(실제 프리뷰 컷 있음, 실사 11 = 배경 6 + 인셋 5).
- **원리**: 화면 요약 함수가 "읽지 못함"과 "0"을 구분하지 않았다. 실행 실패를 결과처럼 세고, 없는 폴더를 빈 폴더처럼 셌다. media_used 는 photo·clip·cutout 만 세어 밀도 검사(배경 포함)와 다른 셈을 했다.
- **원칙**: ① 서브프로세스 결과가 StageResult 가 아니면 개수가 아니라 실행 실패다 — 화면은 "확인 불가", 승인 기록은 거부(우회 플래그 없음). ② 입력 폴더·파일이 없으면 "확인 불가(사유)"로 적는다. 0 은 실제로 세어 0일 때만. ③ 같은 대상을 세는 두 곳은 같은 셈을 쓰거나 둘 다 적는다.
- **자동 조치**: `orchestrator.engine_service.is_crash`, `script_gate_view` 의 `lint_crash`·`lint_errors "확인 불가"`, `approve_gate` 거부. `preview_gate_view` cuts·sheet "확인 불가(prev/ 없음)", `media_summary` media_used 에 backdrop 수 + 밀도 검사 값(prev/provenance media_density, 없으면 확인 불가). 시험 `tests/test_gate_record_honesty.py`.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-028 — 콘티 판 의무·사용자 원고 승인 폐지(사용자 결정) — 게이트는 세션·감독이 스스로 기록하고 프리뷰 기록으로 판정한다

- **증상(실제 현상)**: v7.4.0, 2026-11-17 — 새 디자인을 main 에 병합한 뒤 감독이 "다음 영상은 첫 실전이니 콘티 판에서 눈으로 확인" 을 권하자 사용자가 결정했다: "콘티 단계 없애. 그냥 바로 영상 제작으로 간다. 규칙으로 적용해."(UF-914). 감독이 "콘티 판만 없애고 원고 승인은 남긴다" 로 읽고 범위를 묻자 사용자가 바로잡았다: "원고 승인도 없앤다"(UF-915). 그 시점의 코드는 콘티 판 기록이 없으면 게이트 ② 승인을 거부했다(PIPELINE-AP-014 의 자동 조치) — 규칙만 바꾸면 다음 영상이 게이트 ② 에서 막힌다.
- **원리**: 두 단계는 사용자 결정(2026-10-01·2026-10-04)으로 생겼고, 같은 사용자의 나중 결정으로 없어졌다. 단계를 없앨 때는 문서·규칙·코드 게이트·시험·원장 장치가 한 번에 바뀌어야 한다 — 한 곳이라도 남으면 옛 단계가 관성으로 되살아나거나(문서) 새 흐름이 막힌다(코드). 그리고 "단계를 없앤다" 는 지시의 범위는 감독이 좁게 읽고 넘어가지 말고 물어서 확정한다(이번에는 물었고, 좁은 해석이 틀렸다).
- **원칙**: ① 순서 = 원고 → 게이트 ①(세션이 스스로 기록) → 음성 → 연출 → 믹스 → 프리뷰(검사 hard 0) → 게이트 ②(감독이 프리뷰를 보고 승인) → 전편 → 사용자에게 완성 영상. 사용자에게 원고·콘티 판·프리뷰를 보내 승인을 기다리지 않는다. ② 게이트 ①·② 는 상태와 기록(누가·언제·본 것·원고 지문)으로 남는다 — 게이트 ① 기록 뒤 원고를 고치면 다시 기록한다(지문 대조). ③ 게이트 ② 의 증거는 현재 연출로 만든 프리뷰 기록이다. ④ `engine.render --animatic` 렌더 모드는 남아 있지만 어떤 게이트도 요구하지 않는다. ⑤ 사람 검토가 빠진 자리는 린트·검증 hard 0 과 감독의 프리뷰·전편 확인으로 메운다(C0 경계·C0.0 §6) — 못 맞추면 보내지 않고 멈춰 보고한다.
- **자동 조치**: `orchestrator.project_manager.require_animatic`·`AnimaticMissingError` 삭제(C11 P2), `require_preview`(게이트 ① 원고 지문 = 현재 원고, 프리뷰 연출 지문 = 현재 연출) 신설, gate packet 게이트 ② 구역을 프리뷰 기록으로. 시험 `tests/test_gates_pipeline.py::PreviewGateTest`, `tests/anti_inertia/test_no_animatic_stage.py`. CLAUDE.md C8 §6·§7, WORKFLOWS W0 개정. 원장 UF-38·UF-47 은 `superseded_by: UF-914`, UF-68 은 `superseded_by: UF-915`.
- **발견 버전**: v7.4.0 (사용자 결정 2026-11-17) · **상태**: active

## PIPELINE-AP-029 — 연출의 '비상업 곡 사용 확인'(sound.noncommercial_ok)이 믹서까지 전달되지 않았다

- **증상(실제 현상)**: v7.4.0, 2026-11-17 nvidia-chips-china-2026. 연출 `sound.noncommercial_ok: D264` 를 적고 사용자 제공 곡(`music.yk_two_instruments`, 비상업 전용)을 골랐다. 연출 검증은 통과했는데 `python -m audio.mix` 가 "비상업 전용 곡 — 결정 번호를 적는다" 로 멈췄다. 이 곡으로 믹서까지 간 영상이 처음이었다.
- **원리**: `engine.direction` 의 앵커 해석 뒤 sound dict 는 `no_music_decision` 만 옮겨 담았다. `noncommercial_ok` 칸은 연출 모델과 믹서 모델에 둘 다 있었지만 둘 사이를 잇는 한 줄이 없었다. 기존 시험은 그 dict 를 손으로 만들어 넣어 실제 전달 경로를 타지 않았다.
- **원칙**: 두 모델이 같은 칸을 가졌다고 값이 전달되는 것은 아니다. 칸을 더할 때는 실제 전달 경로(로더가 만드는 dict)를 시험이 타야 한다.
- **자동 조치**: `engine.direction.sound_decisions`·`SOUND_DECISION_KEYS`(결정 번호 칸을 한 곳에서 옮긴다). 시험 `tests/test_audio_f1.py::SoundDecisionPassThroughTest` — 연출 sound 의 결정 번호 칸 전부가 전달 목록에 있는지, 비상업 곡 연출이 믹서 모델까지 닿는지.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-030 — 받아 둔 사진이 완성 영상에 빠진다(사용자 의견 UF-916, UF-118 재발)

- **증상(실제 현상)**: 2026-11-17 사용자 의견 "보니까 제작 단계에서 저런 이미지들을 많이 찾았따가 영상완성된 후에 보면 많이 안보이더라구. 꼭 다 보이도록 해."
  - 직전 영상 china_tech_export_controls_2026: `media_notes.yaml` 에 "등록했으나 연출에서 뺌"(희토류 광산 위성 사진)이 남아 있다.
  - 이번 영상 nvidia-chips-china-2026: 받은 사진 13장 가운데 지룽항·조호르바루 두 장이 연출에 없었고, 받아 둔 공직자 초상 두 장도 쓰지 않을 참이었다. 어떤 검사도 이것을 잡지 않았다.
- **원리**: UF-118 의 장치 `[media-unused]` 는 "프로젝트 id 로 시작하는 사진"(`{pid}_…`)만 본다. 최근 두 영상은 사진 id 에 짧은 머리말(`cn_`, `nv_`)을 썼다. 그래서 등재 사진이 한 장도 검사 대상에 들지 않았다(장치가 있는데 대상이 0 — 조용한 미적용).
- **원칙**: 검사 대상을 이름 규칙으로 정하지 않는다. "이 프로젝트가 실제로 받은 것"(프로젝트 폴더의 원본 파일)으로 정한다. 받은 것을 빼려면 사유를 적는다.
- **자동 조치**: `engine.checks.received_photos` — 프로젝트 `media/` 폴더에 원본이 있는 등재 사진(머리말과 무관)을 `[media-unused]` hard 대상에 더했다. 초상은 기존 `[portrait-unused]`(이름이 나오는데 초상을 안 씀, warning)가 본다. 시험 `tests/test_v740_media_unused.py::ReceivedPhotoTest`.
- **이번 영상 조치**: 사진 15장(Commons 13 + 미 법무부 공개 2)과 초상 4장을 모두 배치했다. 지룽항 사진 자리를 내려고 한 문장의 나라 이름을 패널로 옮겼다(문장 "여러 나라를 거쳐", 패널 "인도네시아 경유 · 일본·홍콩 경유").
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-031 — 음량을 낮춰 쓰기로 한 곡이 오디오 QA '음악 레벨' 범위에 걸려 mux 가 멈췄다

- **증상(실제 현상)**: v7.4.0, 2026-11-17 nvidia-chips-china-2026. 전편 렌더 뒤 `python -m engine.mux` 가 "내레이션 구간 음악 -16.43 dB — 범위 [-13, -9]" 로 멈췄다. 곡은 사용자 제공 곡이고, 사용자 결정(D923)으로 이 곡만 음악 베드 음량을 0.56배로 낮춰 쓴다.
- **원리**: 믹서(`audio.mix`)는 곡별 배율(`bed_gain_scale`)을 곱한다. QA(`audio.qa.audio_qa`)의 판정 범위는 배율을 모르고 `rules audio.qa.music_under_narration_db` 그대로였다. 배율 0.56 은 −5.04 dB 라서, 배율을 뺀 값(−11.39 dB)은 범위 안인데도 실패했다. PIPELINE-AP-029 와 같은 부류다 — 새 칸(UF-910)이 믹서에만 배선되고 그 뒤 단계에는 닿지 않았다.
- **원칙**: 한 단계의 값을 바꾸는 설정을 더하면 그 값을 판정하는 단계도 같이 바꾼다. 사용자 결정으로 낮춘 값을 QA 가 "너무 낮다" 로 막으면 결정이 무효가 된다.
- **자동 조치**: `audio.qa.music_range(bed_scales)` — 곡별 배율만큼 판정 범위를 옮긴다(아래 끝 = 가장 작은 배율, 위 끝 = 가장 큰 배율). `engine.checks.check_audio` 가 이 영상이 쓴 곡의 배율을 넘긴다. `audio_qa.json` 에 쓴 범위(`music_range_db`)와 배율(`bed_gain_scale`)을 남긴다. 배율이 없는 곡은 종전과 같다. 시험 `tests/test_audio_qa.py::AudioQATest::test_per_track_bed_scale_moves_the_range`.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-032 — 배경음악이 내레이션을 방해했다: 문장이 끝날 때마다 음악이 솟는 표준 믹스 (사용자 의견 UF-922)

- **증상(실제 현상)**: v7.4.0, 2026-11-17 nvidia-chips-china-2026 수정본. 사용자 원문 "배경음악이 나레이션을 방해하는 수준이야. 아예 아주 낮게 죽여놔. 나레이션의 사이사이에 볼륨을 키우는 노력을 기울일 필요 없어". 오디오 QA 는 전 항목 통과였다.
- **실측**(믹스에서 내레이션을 뺀 음악 스템): 내레이션 구간 음악 = 내레이션 대비 −16.4 dB, 문장 사이 = −10.9 dB. 문장이 끝날 때마다 음악이 5.5 dB 올라갔다 내려갔다.
- **원리**: 믹서(`audio.mix`)는 내레이션 구간에서만 음악을 절반으로 낮추고(`duck_depth` 0.5) 문장이 끝나면 되돌렸다. 문장 사이 틈은 약 0.9초라 음악이 문장마다 솟았다. 선율이 있는 곡에서는 그 솟는 소리가 다음 문장 머리를 덮는다. QA 범위 [-13, -9] 는 "음악이 너무 작지 않게"를 지키던 값이라 이 높이를 통과시켰다.
- **원칙**: 음악은 내레이션 밑에 일정한 높이로 깐다. 문장 사이에서 올리지 않는다. 음악 높이의 판정은 "너무 작다"가 아니라 "너무 크다"를 막는 쪽에 둔다.
- **자동 조치**(D937, 사용자 지적에 따른 표준 변경 — CLAUDE.md C0.2):
  - `rules audio.bed_gain` 0.43 → 0.057, `audio.duck_depth` 0.5 → 0. 음악은 내레이션 구간 기준 11.5 dB, 문장 사이 기준 17.5 dB 낮아지고 문장 안팎이 같은 높이다.
  - `rules audio.qa.music_under_narration_db` [-13, -9] → [-24.5, -20.5]. 위 끝을 넘으면(음악이 크면) mux 가 멈춘다. 곡별 음량 배율(`bed_gain_scale`)만큼 범위가 내려가는 것은 종전과 같다(PIPELINE-AP-031).
  - 시험 `tests/test_v740_bed_flat_low.py`(내레이션을 무음으로 둔 믹스에서 문장 안과 사이의 음악 높이가 같다 · 옛 값이면 6 dB 차이로 잡힌다 · 범위 위 끝이 −20 dB 이하).
  - 효과음과 클립 원음의 덕킹(`fx_duck`, `audio.clip`)은 그대로다.
- **이 영상 결과**: 내레이션 구간 음악 −28.0 dB, 문장 사이 −27.7 dB(차 +0.3 dB). 완성 파일 실측으로 문장 사이 −26.8 → −42.6 dBFS, 엔딩 카드 −18.5 → −33.9 dBFS, 내레이션 −12.9 → −13.1 dBFS.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-033 — 썸네일이 전달물에 없었고, 기록 없는 규약을 한 가지 모양으로 넘겨짚어 다시 그렸다 (사용자 의견 UF-923·UF-924)

- **증상(실제 현상)**: v7.4.0, 2026-11-17 nvidia-chips-china-2026.
  - 완성 영상과 설명문·크레딧·자막은 보냈지만 썸네일이 없었다. 사용자 원문 "썸네일 이미지도 같이 줘. 제목이 표시 되는 이미지있지? … 내가 옅은 테두리를 썸네일로 하기로 규약을 정한거 같은데."
  - 1차 썸네일은 테두리를 이미지 맨 가장자리에 붙인 회색 선(4px)으로 그렸다. 사용자 원문 "저 이미지 외곽 테두리가 아니라 이미지 외곽에서 몇 px 들어와서 그려지는 고급진 테두리를 말하느거잖아".
- **원리**:
  - 썸네일은 파이프라인에 없었다(README "v2 파이프라인에 없음 — 별도 계획"). 전달 단계(`engine.mux`)의 산출물 목록에 없으니 매번 빠진다.
  - "옅은 테두리" 규약은 저장소 어디에도 기록이 없었다(규칙·원장·결정 기록·브랜치 검색 0건). 모양이 여럿으로 읽히는 말인데 한 가지(가장자리 선)로 정해 완성본처럼 보냈다.
- **원칙**:
  - 전달물은 전달 단계의 코드가 만든다. 사람이 기억해 따로 만드는 산출물은 빠진다.
  - 기록 없는 디자인 규약을 처음 그릴 때는 읽히는 모양을 나란히 놓고 고른다. 한 가지로 넘겨짚어 보내지 않는다. 사용자가 "고급스러운"을 기준으로 삼는 저장소다(C0.0).
- **자동 조치**(D938):
  - `engine/thumbnail.py`(CLI `python -m engine.thumbnail <proj>`): 제목 카드 프레임을 완성본과 같은 렌더러로 1280×720 에 그리고 안쪽 액자선을 두른다.
  - `engine.mux` 가 완성본과 함께 `out/thumbnail.png` 를 쓰고 provenance `thumbnail` 에 시각·크기·선 값을 남긴다. 제목 카드가 없으면 `[thumbnail-skipped]` 경고와 사유.
  - `rules thumbnail.border {inset, w, rgb, alpha}`: 선은 가장자리에서 `inset` 만큼 안쪽. 스키마가 가장자리 선(inset < 8)·굵은 띠·진한 선을 거부한다.
  - 시험 `tests/test_v740_thumbnail.py`(가장자리 띠 화소 불변 · 네 변 모두 선 · 가늘고 옅음 · mux 배선 · 전달 목록 문구).
  - `WORKFLOWS.md` W0 전달 목록에 `out/thumbnail.png` 추가.
## PIPELINE-AP-040 — 사용자 게이트 승인을 감독 세션에서 받고 기록은 구현 세션에 맡겨, 권한 장치에 막혀 약 7시간 멈췄다(UF-266·267 ← UF-264)

- **증상(실제 현상)**: v7.4.0 칸나이 — 사용자가 감독 세션에 "프리뷰 승인"(UF-265, 게이트 ② 사전 승인). 감독 D-0632 가 구현 세션에 `approve --gate preview_approval --by user` 기록을 지시. 구현 세션 권한 장치가 "자기 승인(Self-Approval)"으로 거부(16:43Z). 감독은 우회하지 않고 사용자에게 구현 세션으로 옮겨 직접 입력하라고 요청. 약 7시간 미입력 → "영상 내놔"(UF-266) → 사용자가 구현 세션에 입력(23:51Z) → "내가 너한테만 교신하면 되는데 왜 이렇게 됐지? 재발 방지해"(UF-267).
- **원리**: 세션 사이 메시지는 받는 쪽에서 "다른 세션이 보낸 자료"로 표시된다. 사람의 입력이 아니다. 그래서 받는 세션의 권한 장치는 그 메시지에 근거한 사람 승인 기록을 막는다. 이것은 AI 가 사람 승인을 대신 만들어 내지 못하게 하는 정상 동작이다. 잘못은 절차에 있었다. 승인을 받은 자리(감독)와 기록하는 자리(구현)를 갈라 놓았다. 막힌 뒤에는 길을 고치지 않고 사용자에게 세션 이동을 떠넘겼다.
- **원칙**: ① 사용자 게이트 승인은 사용자가 말한 세션에서 기록한다. 사용자의 교신 창구는 감독 세션 하나다. ② 구현 세션은 사용자 승인을 대신 기록하지 않는다. git 에 기록된 승인을 읽고 진행만 한다. ③ 감독이 approve 를 실행할 수 있도록, 구현은 게이트 자료와 함께 승인 검사 입력을 git 에 올린다(gate packet: 콘티 판 provenance·plan 길이·원고 지문·자산 승격 상태). ④ 권한 장치를 넓히거나 우회해서 풀지 않는다.
- **자동 조치**: (예정, back_and_forth D-0633 — 다음 영상 게이트 전) `approve` 가 gate packet 으로 require_animatic·require_asset_library 를 검사하는 경로, 시험(감독 컨테이너처럼 out/ 없는 작업 트리에서 packet 으로 승인 기록·packet 지문 불일치 거부), README §9 절차 규칙.
- **발견 버전**: v7.4.0 · **상태**: active

## PIPELINE-AP-041 — 쓰지 말라고 한 기준금리 영상이 시험과 시연에 계속 나왔다 (사용자 의견 UF-930 ← UF-906·UF-928)

- **증상(실제 현상)**: 사용자가 2026-11-17 "저놈에 금리 차트좀 예시에서 빼", 2026-12-07 "그리고 자꾸 옛날 주제로 뭐 검증좀 하지마."라고 한 뒤에도 새 기능을 만들 때마다 기준금리 영상으로 시험·시연했다. 2026-12-25 "하지 말라고 했는데 계속 하고 있고 미치겠음."
- **원리**:
  - 앞의 검사는 시연 폴더 한 종류(`projects/studio_showcase*`)만 봤다. 시험 입력·요소 예제·도구 예시 명령은 검사 밖이었고, 새 세션은 그 예시를 따라 했다.
  - 옛 주제로 검증하지 말라는 조항은 병합되지 않은 브랜치에만 있어, main 에서 시작한 세션은 읽지 못했다.
- **원칙**:
  - 어떤 소재를 쓰지 말라는 지시는 화면·시험·예제·도구 사용법에 한꺼번에 적용한다. 남겨 둔 한 곳이 다음 세션의 본보기가 된다.
  - 엔진 시험 입력에는 주제를 넣지 않는다. 합성 값과 뜻 없는 문장을 쓴다.
  - 사용자 지시의 장치는 기능 브랜치에 묶어 두지 않고 먼저 main 병합을 묻는다.
- **자동 조치**(D948): `engine.retired.refuse_retired`(음성·렌더 거부) · `rules qa_checks.retired_projects` · `tests/anti_inertia/test_demo_no_rate_chart.py`(시험·예제·도구 전체, 허용 목록 사유 필수) · 합성 입력 `tests/fixtures/synthetic_timeline`.
- **발견 버전**: v7.4.0 · **상태**: active
