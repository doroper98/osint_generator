<!--
tier: 3
last_synced_with: v8.0.0
ssot_for: [execution-procedures]
depends_on: [README.md, HANDOFF.md, docs/15_OPERATIONS_RUNBOOK.md, docs/handoff/16_ORCHESTRATOR_INTEGRATION.md]
last_review: 2026-09-30
-->

# WORKFLOWS

실제 운영 절차다. 명령 표의 요약본은 `docs/15_OPERATIONS_RUNBOOK.md` §1, 새 컨테이너 준비는 `HANDOFF.md` §4 다.
(v4.1.0 에서 v0.3.3 판을 현재 명령으로 다시 썼다 — NB29. 옛 `render-debug`·`build-audio` 등은 v2.0.0 에서 삭제됐다.)

---

> **v8.0.0(사용자 결정 2026-12-25, UF-931): 시작하기 전에 [RULES.md](RULES.md) 한 쪽을 읽는다.** 새 영상은 장르 `open` 이다 — `new-project` 가 `order.yaml` 에 적고,
> 연출은 `direction.yaml` 에 `genre: open` 과 주제에 맞게 고른 `stage` 를 적는다. 구성·길이·차트 모양을 정한 틀은 없다. 아래 순서와 명령은 그대로다.
> 사진 목표(분당 몇 장)는 `open` 에 적용하지 않는다. 찾아 두고 쓰지 않은 사진만 `media_notes.yaml` 에 이유를 적는다.
> 보내기 전에는 `docs/VIEWING_CHECKLIST.md` 를 펴 놓고 완성본을 처음부터 끝까지 한 번 본다.

## W0. 제작 순서 — 원고 → 게이트 ① → 음성 → 연출 → 프리뷰 → 게이트 ② → 전편 (v7.4.0 UF-914·UF-915 — 콘티 판 단계·사용자 원고 승인 폐지)

> **순서 (사용자 결정 UF-914 "콘티 단계 없애. 그냥 바로 영상 제작으로 간다", UF-915 "원고 승인도 없앤다").**
> 1. **원고** — 린트 오류 0, 출처 표(출처 없는 수치 0), 미디어 계획 표(`gate-view` 원고 검토 자료: 원고 전문·출처 표·린트·린트 면제 표(v5.17.0 D-0168)·미디어 계획 표(v5.19.0 D-0163 §2))를 세션이 확인한다. 사진 목표 미달인데 문장 사유가 없으면 게이트 ① 기록이 거부된다(`media_fetch.py search --log` 또는 `media_notes.yaml`). 보도 인용(B, v5.21.0 D-0177) 문장은 `media_notes.yaml sentences.<sid>.press_quote` 에 근거를 적는다.
> 2. **게이트 ①(세션이 스스로 기록 — 사용자에게 묻지 않는다)** — `python -m orchestrator.main approve --project {pid} --gate script_approval --by <세션> --comment "UF-915 사용자 승인 생략"`. 기록에 원고 지문 `script_sha1` 이 남는다. 원고를 사용자에게 보내 자막 점검을 기다리지 않는다.
> 3. **음성 → 연출 → 믹스 → 프리뷰**(`engine.render --preview auto`, 검사 hard 0). 콘티 판은 만들지 않는다.
> 4. **게이트 ②(감독이 프리뷰 시트를 보고 승인 — 사용자에게 묻지 않는다)** — 코드 강제(`orchestrator.project_manager.require_preview`, 우회 플래그 없음): 게이트 ① 원고 지문 = 현재 `script.yaml`, 프리뷰 기록(`prev/provenance.json`)이 현재 `direction.yaml`·현재 `plan.json` 길이로 만들어졌고 checks hard 0. 게이트 기록 `shown.preview` 에 프리뷰 폴더·컷 수·연출·원고 지문이 남는다. 사용자 의견 원장·공용 자산 확인은 그대로.
> 5. **전편 → 사용자에게 완성 영상 전달**(원고·출처·크레딧 자료, 그리고 썸네일 `out/thumbnail.png` 와 함께 — `engine.mux` 가 제목 화면에 안쪽 액자선을 둘러 같이 만든다, v7.4.0 UF-923·UF-924).
>
> 원고를 고치면 게이트 ① 을 다시 기록한다(`reopen --to script_draft` 또는 `rollback`, PIPELINE-AP-015·017) — 승인 지문과 현재 원고가 다르면 게이트 ② 가 거부된다.
>
> **자산 보관 (v5.6.0, PIPELINE-AP-016)**: 초상·휘장 등 이번 영상에서 만든 자산은 게이트 ② 전에
> `python tools/asset_library.py promote projects/{pid}` 로 공용 자산에 올린다(`check` = 0). 다음 영상은 공용 자산을 먼저 쓴다.
>
> **렌더 중 규칙·엔진 변경 금지 (v7.4.0, back_and_forth D-0284 — R-0287 사고).** 프리뷰·전편·카탈로그 렌더가 도는 동안
> `rules/`·`schemas/`·`engine/`·`audio/`·`config.yaml` 을 고치지 않는다. 청크 프로세스가 늦게 시작하면 바뀐 규칙을 옛 스키마로 읽어 조각이 실패한다(showcase_geo 콘티 판 v2 첫 렌더). 렌더가 끝난 뒤 고치고 다시 렌더한다.

연출 전에 미디어 재료를 등록한다(v5.6.0 PIPELINE-AP-019 — 등록이 빠지면 연출 후보가 0건이라 인용·기사 조판·실사가 화면에 안 나온다):
- 기사 조판: `python tools/article_register.py projects/{pid}` → 빠진 헤드라인 번역(sources.json `headline_ko`)을 채우고 `--write`.
- 실사(사진·영상): `python tools/media_fetch.py search "<무기·장소 이름>"` 로 후보(라이선스·제한 표시)를 찾고, 피사체·라이선스·촬영 시기를
  대조해 고른 것만 레지스트리에 권리 기록과 함께 올린다(무기 이름 = rules weapon_photo.terms).
- 인용: 검증 단계가 claims `direct_quotes`(원문 따옴표 발언)를 남긴다 — 연출 입력 "인용 후보"로 자동 공급.
게이트 ② 때 `gate-view` 의 **미디어·인용 요약**(쓴 수/쓸 수 있던 수, 무기 이름의 실사 유무, 실사 출처·라이선스 목록, media_note)을 함께 본다.
0건이어도 막지 않는다(사용자 결정 2026-10-05) — 이유를 media_note 에 적는다.

```bash
python -m script.plan projects/{pid}                     # 음성 = config tts.backend_default(v5.11.0 사용자 결정 D146 = Supertonic 3 M3 ×0.95). 먼저 python tools/fetch_data.py supertonic. ElevenLabs 는 쓰지 않는다(config tts.elevenlabs_allowed: false — script.plan 이 거부)
python -m audio.mix projects/{pid}                        # 음악·믹스
python -m engine.render projects/{pid} --preview auto     # → prev/ 컷·시트·checks·provenance(게이트 ② 근거)
python -m engine.render projects/{pid} --jobs 4           # 게이트 ② 뒤 전편
```

프리뷰를 보고 고칠 것이 있으면 연출을 다시 한다. 프로젝트가 아직 `direction`·`preview_qa` 상태면 연출 판(direction.vN)을 고쳐 프리뷰를 다시 돌리고,
이미 렌더 이후 상태면 `python -m orchestrator.main reopen --project {pid} --to direction --reason "…"`(D4)로 되돌린다.
원고(자막) 내용을 고칠 때는 `reopen --to script_draft` → 게이트 ① 다시 기록 → 음성 → 프리뷰 순서다(v5.6.0 PIPELINE-AP-017).

### W0.1 콘티 판 렌더 모드 (선택 도구 — 제작 단계 아님, v7.4.0 UF-914)

`python -m engine.render projects/{pid} --animatic` 렌더 모드(v4.9.0 D-0108)는 남아 있지만 **제작 단계가 아니다** — 만들지도, 사용자에게 보내지도,
게이트 ② 에서 요구하지도 않는다. 용어: **콘티 판** = animatic(스토리보드를 음성과 함께 틀어 보는 저해상 판).

| 콘티 판에서 | 전편과 |
|---|---|
| 자막·타이틀·엔딩 카드·날짜·마커·경로·타격 링·선박·국가 강조·시리즈·카메라·dip·음악 | 같다(자막이 호흡의 기준) |
| 카드·패널(숫자·문구·도식) | 같다. 패널 안 뱃지만 자리표시 |
| 뱃지(인물·국기·휘장)·사진·영상·컷아웃·기사·게시물·프리미티브 | 같은 자리·크기·타이밍의 자리표시 상자 + `[뱃지: 이름]` 같은 글자 |
| 지도 | 전편과 같은 본 지도(지형·행정선·도시·도로·강·테마, geo 자산 필요) — v7.4.0 D-0241 §2(UF-121) 막지도 삭제 |
| 표식 | 화면 위 가운데 띠 "콘티 판 · 검토용 · 배포 금지", provenance `animatic: true`, mp4 메타데이터 표식 |
| 검사 | 콘티 프로파일 — 글리프·글자 크기·권리·미디어 해상도·차트 정직성·라벨 수는 건너뛴다(`out/animatic_checks.json` skipped) |
| 배포 | `engine.mux`(deliver)는 콘티 판을 거부한다 |

산출물: `out/animatic.mp4`, `out/animatic_checks.json`, `out/animatic_provenance.json`(`animatic_run` — 시간·조각·자리표시 수·건너뛴 검사).
전편 산출물(`out/video_noaudio.mp4`·`final.mp4`·`render.json`)과 게이트가 읽는 `prev/` 는 건드리지 않는다.
자산 없는 환경(geo.prep·미디어 받기 전)에서도 돈다 — plan.json·mix.f32 만 있으면 된다.

## W0a. 단일 구현 모드 — 왕복을 줄인다 (v7.4.0 back_and_forth D-1000 S5, 사용자 UF-300·UF-301)

일상 영상은 **구현 세션 하나가 착수부터 전달본까지** 간다. 목표는 1차 완성본 4시간, 퇴고 1회 1시간, 탈락 0회다(D-1000 §0).
게이트는 빼지 않는다(C8-6). 콘티 판 단계와 사용자 원고 승인은 없다(v7.4.0 UF-914·UF-915 — 콘티 판 단계·사용자 원고 승인 폐지). 빨라지는 곳은 검출(hard 검사)·재렌더 단위(조각 캐시)·왕복이다.

| 확인점 | 누가 | 무엇을 |
|---|---|---|
| (a) 게이트 ① 원고 | 세션(사용자에게 묻지 않음) | 린트 0·출처 표·미디어 계획 표 확인 뒤 `approve --gate script_approval` 기록(UF-915) |
| (b) 게이트 ② 프리뷰 | 감독(사용자에게 묻지 않음) | `prev/sheet.jpg` + review_sheet·uf_checklist(`--src preview`, back_and_forth/README §6.3a) (UF-914) |
| (c) 사용자 전달 직전 | 감독 | 완성본 review_sheet·uf_checklist — 빈 칸·자동 fail 이 있으면 보내지 않는다. 사용자는 완성 영상을 받는다 |

- **R 은 이 셋과 막힘에만** 올린다. 중간 진행 R·작은 질문 R 을 쓰지 않는다.
- **작은 판단은 구현 세션이 정한다.** `docs/handoff/DECISIONS.md` 에 "구현 전결" 표시로 한 줄 적고 진행한다(decision_request 남발 금지).
  decision_request 는 사용자 확인점·헌법·합격 수치(v3 골든 값)·되돌리기 어려운 선택에만 쓴다(README §6.4·§7).
- **사용자 확인점**: 완성 영상 전달(원고·출처·크레딧 자료·썸네일 `out/thumbnail.png` 와 함께). 원고·콘티 판·프리뷰를 사용자에게 보내 승인을 기다리지 않는다(v7.4.0 UF-914·UF-915 — 콘티 판 단계·사용자 원고 승인 폐지).
- **검증 시간**: 변경마다 관련 시험 + `tests/anti_inertia` + 영향 골든만. 전체 pytest 는 전달 경로 밖 — 하루 1회·병합 직전(C8-3, D187).
- **부분 재렌더**: 연출을 고친 뒤 전편은 그냥 다시 돌린다 — 고정 격자 조각 캐시(`out/chunks/`, config `engine.render.chunk_sec`)가 바뀐 조각만 그린다.
  `render.json chunks[]` 의 reused·rendered 를 보고서에 인용한다. 의심스러우면 `--no-cache`.
- **단계 시간**: `out/timings.jsonl`(provenance `timings`)로 어디서 시간이 드는지 본다(D-1000 S0).
- **연출 좌표**: 연출 LLM 초안은 지명 사전 이름·좌표만 쓴다(rules `geo.director_coords`). 사전에 없는 place·marker 좌표는 연출 저장 전 점검이 오류로 돌려준다.

## W1. 새 영상 프로젝트

```bash
python -m orchestrator.main new-project {pid} --title "..." --category geopolitics --topic-summary "..." [--link URL]
python -m orchestrator.main command-center --project {pid}      # 또는 run_pipeline.bat
```

상태 흐름(`schemas/models.py ProjectState`, docs/handoff/16 §2):
`created → intake → source_verify → research → script_draft → script_approval★ → voice_timeline → assets → direction → preview_qa → preview_approval★ → render → audio_mix → deliver → done`.
★ 두 곳이 승인 게이트다 — 게이트 ① 은 세션이 스스로 기록하고, 게이트 ② 는 감독이 프리뷰를 보고 승인한다(사용자에게 묻지 않는다, v7.4.0 UF-914·UF-915 — 콘티 판 단계·사용자 원고 승인 폐지). 게이트 ② 는 현재 원고·연출·음성으로 만든 hard 0 프리뷰 기록(`prev/provenance.json`) 없이는 거부된다(W0).
게이트 ② 는 **사용자 의견 원장**(`rules/user_feedback.yaml`)을 본다(CLAUDE.md C12). 사용자 의견을 받으면 그 자리에서 원장에 원문 그대로 적는다 → `python tools/feedback_ledger.py --write`. 그 영상은 고쳐서 먼저 보낸다 — 그 영상의 장치 없는(open) 의견은 승인 기록에 경고 줄로 남고, 장치(검사·테스트·규칙 키)는 영상 전달 뒤 첫 작업으로 단다. 앞선 영상의 의견이 장치 없이 다음 영상 게이트 ② 에 오면 거부된다(v7.0.0, 사용자 결정 D217·D218).

### W1.1 새 프로젝트 준비 체크리스트 (v4.7.0, back_and_forth D-0104 D3 — dmz_mine_2026 누락 M1~M5)

| 확인 | 왜 | 어떻게 |
|---|---|---|
| credits.yaml 에 음악 행 | 연출가 입력 `{music_list}` 가 크레딧 기준이라, 음악 행이 없으면 `sound.bgm: null`(무음악)로 나온다(M1) | `- music: music.<id>`(BGM 레지스트리 `assets/audio/bgm/registry.yaml`). 무음악이 의도면 그 사실을 order.yaml 에 적는다 |
| TTS 백엔드 | 이전 Phase 명령의 `--tts` 값을 그대로 따라 하면 config 기본값(`config.yaml tts.backend_default`)과 다른 목소리가 된다(M2). edge 백엔드는 V4(D-0212)에서 삭제 | `script.plan` 전에 `backend_default` 와 키 유무를 확인하고, 다르게 쓸 때만 `--tts` 를 준다 |
| 매체명 라틴 표기 | 키릴·아랍 문자 매체명은 엔딩 크레딧 글꼴에 글리프가 없어 검사 오류가 난다(M4) | 소스 표기는 라틴(예: VZGLYAD.RU), 원 표기는 note 에 |
| 제목 길이 | 긴 제목은 타이틀 카드에서 잘린다(M3) | 첫 프리뷰 전에 타이틀 카드 한 컷(`--preview` 타이틀 시각)으로 확인, 길면 부제로 나눈다 |
| 좌표 출처 | 공개되지 않은 사건 지점을 아는 것처럼 찍으면 정확성 위반이다(M5) | 사건 지점 좌표는 출처(지명·claim 위치 수치)가 있을 때만. 없으면 marker `sub` 에 "좌표 비공개". 경계선은 `route` 로 그리지 않는다 |

## W2. 소스 접수와 원고

```bash
python -m orchestrator.main add-source {pid} --kind article --url URL --fetch     # x-text·x-capture·document 도 있다(18 §1)
python -m orchestrator.main confirm-source {pid} --id SRC_ID --by NAME           # 계정·시각 확인(18 §7)
python -m orchestrator.main submit-intake {pid}                                   # intake → source_verify
python -m orchestrator.main import-bundle {pid} --file report_bundle.json        # 번들 입력(v3.5.0)
python -m orchestrator.main lint-script {pid}                                     # 금지 문구·발음 기호·출처·검증 라벨
```

## W3. 엔진 단계 진행

```bash
python -m orchestrator.main advance --project {pid} [--jobs N]     # 현재 엔진 상태의 단계 → ok 면 다음 상태
python -m orchestrator.main gate-view --project {pid}              # 게이트 화면 텍스트
python -m orchestrator.main approve --project {pid} --gate script_approval|preview_approval --comment "..." [--version N]
python -m orchestrator.main reject  --project {pid} --gate preview_approval --to direction --comment "..."
```

게이트 기록 위치: `projects/{pid}/project_manifest.json` 의 `gate_decisions`.
Command Center 단축키: `g` advance · `a` approve · `x` reject · `c` 소스 확인 · `r` 큐 새로고침 · `s` 스냅샷 · `q` 종료.

엔진을 직접 돌릴 때(오케스트레이터는 같은 CLI 를 부른다, 15 P1):

```bash
python -m script.plan projects/{pid}                              # 원고 → TTS(기본 백엔드) → plan.json
python -m geo.prep projects/{pid} [--res 1080p]                    # 지형 티어(1080p 는 별도 티어)
python -m engine.camera_suggest projects/{pid}                     # 카메라 제안(옵션, 연출에 자동 적용 안 함)
python -m engine.render projects/{pid} --preview auto|golden       # 프리뷰 컷·시트·checks·provenance
python -m engine.render projects/{pid} --jobs 4 [--res 1080p]      # 전편 video_noaudio.mp4
python -m engine.render projects/{pid} --animatic [--jobs 4]      # (선택 도구) 콘티 판 out/animatic.mp4 — 제작 단계 아님(W0.1, v7.4.0 UF-914)
```

### W3.1 전달 — 영상 + 전달 패키지 네 항목 (v7.4.0, 사용자 지시 UF-177 "영상 줄때 매번 만들어서 주는 규칙으로 하자. 제목, 설명, 태그, 썸네일")

전달은 final_deliver 영상 하나가 아니라 **final_deliver + delivery 패키지 네 항목(제목·설명·태그·썸네일)** 이다. 넷 중 하나라도 없으면 전달하지 않는다.

```bash
python -m audio.mix projects/{pid} && python -m engine.mux projects/{pid}      # final.mp4 · description.txt · out/thumbnail.png·jpg(engine.thumbnail) · provenance
python -m engine.thumbnail projects/{pid}        # (따로 다시 만들 때만) 타이틀 카드 장면, 제목 rules thumbnail.title_scale 배, 안쪽 금빛 선
python tools/deliver_package.py projects/{pid}   # out/delivery/{title,description,tags}.txt·thumbnail.jpg·MD5SUMS(한도 = rules delivery_package)
```

원천은 프로젝트 `description.yaml`(title·alt_titles·summary·chapters·tags·hashtags·key_links). 원문 링크 전부는 `out/description_full.txt`(기록용).

## W4. Worker 추가

1. `workers/{name}_worker.py`, `BaseWorker` 상속(CLAUDE.md C4).
2. 프롬프트는 `prompts/*.md` 템플릿 + `rules/video_rules.yaml` 에서 만든다. 코드 상수 금지(15 P3).
3. `docs/03_AGENT_ARCHITECTURE.md` 워커 표에 한 줄.
4. `tests/` 에 워커 테스트, 프롬프트 예시 출력은 스키마 파리티 테스트(15 P4).
5. CHANGELOG `Added`.

## W5. Antipattern 기록

1. 재현 절차 확보.
2. 카테고리: `TTS-AP`·`PIPELINE-AP`·`RIGHTS-AP`·`RENDER-AP`·`SCHEMA-AP`·`LLM-AP`.
3. `docs/ANTIPATTERNS/{CAT}_ANTIPATTERNS.md` 끝에 새 번호 append(과거 항목 수정 금지).
4. 재발 방지 검증기·테스트·hook.
5. `DEVLOG.md` 한 줄 + AP 번호.

## W6. 커밋

```bash
git config core.hooksPath .githooks                # 첫 한 번
python -m py_compile $(git diff --cached --name-only | grep '\.py$')
git commit -m "v4.1.0: 요지"                         # 첫 줄 prefix = VERSION 파일(.githooks/commit-msg 가 검사)
```

버전 SSOT 는 `VERSION` 이고 `orchestrator/__init__.py:__version__` 을 같이 올린다(C5.1).

## W7. Phase 완료 체크리스트

- [ ] 지침(back_and_forth D)의 합격표 전부 충족, 증거 파일은 `docs/handoff/reports/phase*/`
- [ ] 검증 C8.3(D187): 변경마다 타깃 + `tests/anti_inertia`(골든 dark·light) — 전체 `pytest` failed 0 · xfail 0(D-0053 삭제 조정 기준선)은 하루 1회·main 병합 직전. 빠른 묶음 `python -m pytest -q -m "not slow" -n 4`(pytest-xdist, v5.22.9 D-0201 — 느린 묶음·골든 e2e 는 직렬)
- [ ] 영상 영향이면 프리뷰 시트 + provenance, 무변경이면 hormuz 25컷 md5
- [ ] 새 Antipattern 기록
- [ ] CHANGELOG 버전 절, Tier 1·2 `last_synced_with`(`tests/test_docs_sync.py`)
- [ ] `phase_report` R(README §6.3 다섯 항목)
