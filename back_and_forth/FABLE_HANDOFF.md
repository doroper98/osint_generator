# 감독(Fable 역할) 세션 인수인계 — 2026-10-11 (v5.21.0)

## 0-8. 2026-11-17 — 요소 디자인 전면 개편(UF-906 "최상단 규칙으로… 전면적인 리팩터링", C0.0) — 세션 브랜치 `claude/gifted-planck-o9yqi8`, **main 병합 완료(2026-11-17, D931 사용자 지시)**

**읽을 것**: `CLAUDE.md` C0.0 → `docs/handoff/reports/skin_design_language_2026-11-17.md`(규칙 9개·합격 시안 5장·단계 표) → DECISIONS D914~D921.

| 단계 | 내용 | 상태 |
|---|---|---|
| 0 | 스튜디오 무대 재조정(밝기 0.94·눕힌 바닥·타원 궤도 흐름) | 완료 D915 |
| 1 | `rules skin`·`engine/skin.py`·팔레트 porcelain·카드 면·자막·날짜 | 완료 D917 |
| 2 | 차트 안쪽·발언/인물/기사·타이틀/엔딩·밝은 페이드 | 완료 D919 |
| 4a | 지도 테마 porcelain 하나·테마 고르기 폐지 | 완료 D920 |
| 3 | 패널 11종·프리미티브 6종·겹침 카드·게시물·사진 액자·뱃지 이름표·마커, 차트 2차 | 완료 D924 |
| 4b-1 | porcelain 지도에서 skin 켜짐 — 지명·국기 채움·바다 점 | 완료 D924 |
| 4b-2 | 지도 위 요소(마커 알약·번호 마커·패널 카드·인용 가독·자막 번짐) | 완료 D925 (slate 정리는 남음) |
| 5 | 무대 전환 R9(지도 ↔ 스튜디오) 완료 D925 · 검사기 무대 인지 완료 D926 · 옛 그리기 삭제(P2)·골든 재기준은 골든을 돌릴 수 있는 환경에서 | 전환 완료, 삭제·재기준 남음 |

- **두 입장 패널 배치 셋(UF-912·UF-913, D928~D930)**: versus 패널은 `layout`(axis·sheets·piles, 기본 axis)으로 그린다 — `engine/panels/versus_layouts.py`, `rules skin.panel.versus`. 이웃한 versus 가 같은 배치면 `[versus-layout-repeat]` hard. 지도 위에서는 배치별 장막(`map_veil`). 엔진 실물 `docs/handoff/reports/skin_design_2026-11-17_versus_engine.jpg`. 바닥 그림자는 넣지 않았다.
- **제작 흐름이 바뀌었다(사용자 결정 2026-11-17, UF-914·UF-915, D932~D934, CLAUDE.md C8 §6)**: 콘티 판 단계와 사용자 원고(자막) 승인 단계가 없다. 순서 = 원고 → 게이트 ①(세션이 린트 0·출처 표·미디어 계획 확인 뒤 스스로 `approve --gate script_approval` 기록 — 사용자에게 묻지 않는다) → 음성 → 연출 → 믹스 → 프리뷰(hard 0) → 게이트 ②(감독이 프리뷰 시트를 보고 승인 — `require_preview`: 원고 지문·프리뷰 연출 지문 대조, 콘티 판 기록 불필요) → 전편 → **사용자에게 완성 영상**. 원고·콘티 판·프리뷰를 사용자에게 보내 승인을 기다리지 않는다. 린트·검증 hard 를 0 으로 못 맞추면 보내지 않고 멈춰 보고한다. `engine.render --animatic` 모드는 남아 있지만 단계가 아니다.
- **남은 일(2026-11-17 끝 기준)**: ① 실제 영상 한 편을 새 디자인으로 끝까지(원고 → 콘티 → 전편) 돌려 보기 — 지금까지는 시연 프로젝트와 스크래치 지도로만 확인했다 ② 골든 25컷을 돌릴 수 있는 환경에서 옛 테마 회귀 확인, 그 뒤 옛 그리기 삭제(P2) ③ slate 테마 정리(UF-900 장치가 가리키고 있어 남겼다) ④ 기록된 작은 흠: 미래 분기 열이 무대 끝에서 잘림, 가이던스 리더 라벨 잘림, map_cover_share·오프닝 검사의 무대 구간 미분리, 사진 꼬리표 글자 PHOTO·VIDEO, 번호 마커 프롬프트 예시 없음(문법 한 줄만) ⑤ 레퍼런스 흡수의 효과음(R6)·3D 모델 무대(R7b)는 war-history 병합 뒤 ⑥ main 병합 완료(D931) — 골든 25컷은 미확인인 채 올라갔다. **다음 영상이 새 디자인의 첫 실전**이므로 감독이 프리뷰 시트와 전편을 눈으로 확인하고, 움직이는 화면은 프레임 단위로 잰 뒤 보낸다(RENDER-AP-035)
- **새 구현은 사용자 지시 뒤에만 띄운다(UF-909·D921, C8 §5)** — 둘 이상 띄우기 전에 범위·예상 비용을 먼저 알린다. 한 건이 약 20~30만 토큰이었다.
- skin 은 주 무대가 `studio` 이거나 지도 테마가 `skin.map_themes`(porcelain)일 때 켜진다. 옛 테마(dark·light·slate)는 옛 그리기 그대로다.
- 미착수 단계의 지시서 초안(임시 폴더라 지워질 수 있다 — 필요하면 디자인 언어 문서에서 다시 쓴다): 3단계 공통·3a 패널·3b 카드/액자/뱃지·3c 프리미티브. 차트 2차 손질 목록은 D919 끝.
- 시연: `projects/studio_showcase`(인텔 3분기 차트)·`projects/studio_showcase_people`(발언·기사). 금리 차트는 시연에 쓰지 않는다(`tests/anti_inertia/test_demo_no_rate_chart.py`).
- 검증: 빠른 묶음 2295 통과·실패 3(기존 자산 부재). 골든 25컷은 이 환경에서 못 돌린다 — skin 이 꺼진 경로는 md5 동일로 확인.

## 0-6. 2026-11-17 — 레퍼런스 흡수(UF-900~902, DECISIONS D903~D909) — main 병합됨

**정본**: `docs/handoff/reports/benchmark_wartech_2026-11-17.md`(실측 §2, 차이표 §3, 단계 §4, 진행 §5.3).

| 단계 | 상태 |
|---|---|
| R1 지도 테마 `slate` | 완료(D905). `direction stage_config.mercator.theme: slate` + `theme_reason`. 장르 기본값은 아직 light |
| R2 국기 채움 | 완료(D906). `country` 이벤트 `fill: flag`·`flag`. 분쟁 지역도 허용(UF-901 — 막는 검사를 만들지 않는다) |
| R7a 지도 위 기체 편대 | 완료(D907). `flight` 이벤트 `kind: bomber\|fighter`, `look: model`, `count`·`formation` |
| R8 스튜디오 무대 | 완료(D913). 무대 `studio` — 밝은 회색 하나, 조명, 느린 연속 이동(UF-902~904). **주 무대로만 동작** |
| R9 무대 전환 렌더 | 미착수. 지도 영상 안에서 한 장면만 스튜디오로 넘어가려면 "아일랜드 없는 보조 무대 렌더"가 필요하다(지금 engine.direction.build 가 오류) |
| 지도 테마 통일 | 미착수 — UF-903 ③ open. 중립 회색 테마 하나를 모든 장르 기본값으로, 연출의 테마 선택 삭제, 헌법 C0 개정(D910) |
| R3 요소 스킨 | 미착수. 스튜디오의 큰 인물 카드·기사 조판 개선(UF-905 open), 라벨 판·숫자 배지·숫자 올라가기, 밝은 배경용 자막·날짜·카드 색(D913 (나)) |
| R4 헌법 C0 지도 테마 문단·장르 기본값 | 사용자 승인 뒤 |
| R6 효과음 · R7b 3D 모델 무대 | 전쟁사 브랜치 병합 뒤(terrain3d·녹음 효과음 레지스트리) |
| R2b 나라 안 일부 지역 국기 채움 | 1급 행정구역 폴리곤을 `geo.prep` 이 실어야 한다 |

**주의 — 게이트 ②**: 원장에 open 의견이 있는 동안 다른 영상의 `approve --gate preview_approval` 은 거부된다(C12-2, 우회 없음). 지금 open = UF-903(지도 통일)·UF-905(큰 인물 카드·기사 조판). 구현하고 장치를 달아 guarded 로 바꾼 뒤 승인한다.
**골든**: 이 흡수 작업도 골든 25컷을 돌리지 못했다(컨테이너에 골든 자산 없음). 기존 경로 불변은 단계마다 md5 로 확인했다. slate 테마 골든 기준선은 아직 없다.

## 0-5. 2026-11-16 — main 병합(사용자 지시 "잘 보고 병합해놔", DECISIONS D900~D902)

**상태**: main 은 통합 브랜치(sweet-galileo 472360c6)·이란·속도 체계·영상 분석·유튜브 업로드·경제 템플릿(610ac8a8)까지 받았다. 새 트랙은 **main 에서 가지를 친다**(sweet-galileo 는 main 에 다 들어 있다).
병합 세션 `session_017Yuw8jC9A25wdybizTBRrk`(작업 브랜치 claude/gifted-planck-o9yqi8). 번호대 = DECISIONS D900~.

### 남은 확인(골든 되는 환경에서 1회)
1. main 머리에서 `python -m pytest tests/anti_inertia/test_provenance_e2e.py tests/anti_inertia/test_q3_light_e2e.py tests/test_fed_timeline_demo.py tests/test_g12_version_stamp.py` — 병합 컨테이너는 지형 타일·Supertonic 을 못 받아 돌리지 못했다(D901 ⑤).
2. 기대: 화소 25/25(화소 경로는 통합 브랜치 머리와 같다), 검사 항목 141, hard 0. 골든의 [element-gap]·[badge-hold] 줄은 provenance `regression_waived` 에 남아야 한다(D901 ①②).
3. 141 이 아니면 실측 값으로 두 시험의 기대값을 고치고 사유를 DECISIONS 에 남긴다. hard 가 0 이 아니면 그 검사를 멈추지 말고 decision_request 로 올린다.

### 보류 1 — 미국 중간선거 `claude/vigilant-fermat-w8c2ti`(fb89f7d3, 120커밋)
이 브랜치는 옛 main(16f6ae81) 위에서 만들어져 통합 브랜치를 받은 적이 없다. 그대로 병합하면 골든이 깨진다(D902 ①). 절차:
1. main 에서 새 브랜치 → `git merge --no-ff origin/claude/vigilant-fermat-w8c2ti`. 충돌 18파일(engine/checks.py·fullcards.py·registry.py, rules 두 파일, tests 3, 문서·레지스트리).
2. 번호 충돌은 **뒤에 기록된 중간선거 쪽을 옮긴다**(이란 2026-11-01~02 가 먼저). 원장 UF-170~173(중간선거: 막대그래프·매체 라틴 표기·'개표 중' 삭제·'사실상 유력') → UF-179~182, RENDER-AP-032(무대 서명 전파 누락) → RENDER-AP-035, LLM-AP-021 → LLM-AP-024. 옮긴 항목에는 옛 번호를 적고, 그 번호를 부르는 코드 주석·규칙 주석·시험 이름·DECISIONS 행을 같이 고친다. back_and_forth 파일 번호(D-0300~0325·R-0295~0316 겹침)는 파일을 바꾸지 않고 DECISIONS 병합 행에 "중간선거 트랙 번호"임을 적는다.
3. 회귀 기준 면제는 한 곳: `badge_hold.exempt_projects`·`wording_exempt_projects` 를 지우고 검사 id 를 `qa_checks.regression_ref_checks` 에 넣는다(badge_hold 는 이미 들어 있다 — D901 ②).
4. 새 이벤트 area·bars 를 통합 쪽 표에 올린다: `registries.event_types`, `qa_checks.visual_void_types`, `element_gap.element_types`, element_hold·media_overlap·map_event_covered 의 종류 목록, 프리뷰 예제(세 곳 동시, C7). 속도 체계의 조각 캐시 키가 `engine/labels_plan` 결과를 반영하는지 확인한다(라벨 일정이 조각마다 달라지면 안 된다).
5. 골든 재기준: 시험은 phaseD0329 기준선을 읽는다. 병합본으로 dark·light 25컷을 다시 그려 phaseD0329 대비 차이가 **UF-175 라벨 일정 컷뿐**인지 실측(D534 방식)하고 새 기준선 폴더를 만든다. 다른 컷이 달라지면 멈추고 올린다.
6. 검사 수 기대값을 실측으로 고친다(141 + 중간선거 검사). CLAUDE.md C13(전달 패키지·썸네일)은 헌법 개정이라 병합 행에 따로 적는다.
7. 빠른 묶음 + anti_inertia + 골든 25컷 → 전체 pytest 1회 → main `merge --no-ff`.

### 보류 2 — 전쟁사 `claude/war-history-2026`(d577df6b, 314커밋)
진행 중 트랙이다(칸나이 v1 사용자 판정 대기). D337 조건(골든 통과 환경 재확인)이 남아 있고 충돌은 35파일이다. 사용자 판정 뒤 그 트랙 감독이 main 을 먼저 받아(`git merge origin/main`) 충돌을 풀고 올린다. 공용 엔진 개선은 지금처럼 전파 묶음(D755 방식)으로 먼저 보낸다.

### 정리 후보(사용자 결정)
- PR #3(v0.44.0, 7월)·`local-audio`·`claude/brave-bohr-hTt7E` 등 v2.0.0 이전 가지: 병합 대상 아님(구판 엔진). 닫거나 지우는 것은 사용자 몫.
- PR #4 `claude/exciting-mendel-8sebt9`(보고서 번들 백필 109건, json/ 만): 데이터 반입 여부는 사용자 결정.

## 0-4. 2026-10-31 23:40Z — 감독 승계(사용자 지시 "새로운 감독 세션을 띄워서 인수인계시켜")

이 블록이 새 감독 세션의 **출발점**이다. 옛 감독 = `session_017Yuw8kbxf9Vxri6LoH5Je4`(Fable 5.1, sweet-galileo). **새 감독(최종) = `session_017Yuw8jLMWscY9bdVXTvddr`(Fable 5.1, 2026-11-01 00:10Z 생성 — 사용자가 네트워크 허용 목록(en.wikipedia.org·www.aljazeera.com·www.cbsnews.com·apnews.com·commons.wikimedia.org·upload.wikimedia.org·fred.stlouisfed.org·doroper98.github.io·analysis-reports.pages.dev)을 추가한 뒤 띄움). 중간 승계 세션 `session_017Yuw8iKFWUG9yMqoGHN39V`(23:53Z)는 대체·보관, 그 점검 트리거 trig_011g2r2iF93joBssYXSawwdo 는 껐다.** 옛 감독 점검 트리거 `trig_011XELpyTdKrmNeGj35Y9DEk` 는 23:53Z 에 껐다. 구현 세션 3·2 에는 새 id 를 통보했다. 읽는 순서: 이 블록 → 0-3·0-2·0-1 → `back_and_forth/README.md` → `CLAUDE.md` → `docs/handoff/15` → DECISIONS D299~D312 → D-0318~D-0333.

### 세션 목록(이 감독이 잡고 있던 것)
| 역할 | 세션 id | 브랜치 | 상태(23:40Z) |
|---|---|---|---|
| 쇼케이스 구현 3(Opus 5.5) | `session_017Yuw8mZjzL9rxkApRyBCoR` | `claude/sweet-galileo-7yok3b` | **게이트 ② 사용자 답 대기**. 패키지 v5 = artifacts/showcase-v7.4.0 47427cc(프리뷰·카탈로그 hard 0, 골든 12, 검사 109). D-0325~D-0333 전부 적용·커밋(마지막 a10c1323 R-0295). 사용자 승인 + econ A/B(감독 추천 A)가 오면 D(from: user) 로 final 렌더 신호 → geo final·catalog → econ → 결합본. |
| 경제 템플릿 구현 2(Opus 5.5) | `session_017Yuw8kbeoYpfyG3k9TfnLQ` | `claude/econ-template-2026` (artifacts/econ-template-2026) | **요소 넷 사용자 승인 대기**(가이던스 인셋·slope·덤벨·diverging, 사용자에게 보냄). 바닥 조판 정본 승인됨(D-0330, 손실 막대 A = UF-204). T3 준비분 WIP 커밋 6ccea7d. 승인 오면 D(from: user) → T3 한 커밋(세 곳 등록, princess 기본값·ink_light 대안 키 삭제, surface stage·noturno 경제 기본) → T4 → T5 삼성·인텔 영상. 컨텍스트 70만/100만 — 인계 임박 시 OPUS_RESTART_PROMPT 방식. |
| 중국 트랙 감독(Fable 5.1) | `session_017Yuw8hTb2zPgG7PvjAbjyu` | `claude/china-export-controls-2026` | **완료**(사용자 95점, UF-158·D-0324). 손대지 않는다. main 병합은 사용자 지시 대기. |
| 옛 쇼케이스 구현 1·2, 옛 경제 구현 1 | `session_017Yuw8k4hDAiSpVRGtFv4Lu`·`session_017Yuw8mVchPLgYxtnfEwjjh`·`session_017Yuw8hgL1EgKn1qUsDZQz2` | — | 종료(한도·컨텍스트). 깨우지 않는다. |

### 세션 갱신(2026-11-01 02:30Z, 최종 감독)
| 역할 | 세션 id | 브랜치 | 상태 |
|---|---|---|---|
| 쇼케이스 구현 3 | `session_017Yuw8mZjzL9rxkApRyBCoR` | claude/sweet-galileo-7yok3b | D-0335(게이트 ② 승인·econ A) 수신. approve 가 `require_feedback_guards` 에 막힘(R-0296, samsung_q3_2026 open 10건) → D-0338 (a): 경제 트랙 장치 완료까지 대기, 편집 없음 |
| 경제 템플릿 구현 4(Opus 5.5) | `session_017Yuw8kfAdjmXc7uNhtwomZ` | claude/econ-template-2026 | 세션 3(`…mPogwrWT2H4raHmJ5`)이 D-0339 완료(R-0309: T3·장치 10건·원장 open 0, 머리 30d6da48) 뒤 컨텍스트 한계로 R-0310 인계. D-0342: T4(시트·골든 실측) → T5 삼성·인텔 W0(게이트 ① 사용자). 03:39Z 기동 |
| 쇼케이스 구현 3 (갱신 03:40Z) | 같은 세션 | sweet-galileo | D-0340 진행 중: econ 30d6da48 병합(DECISIONS 네 줄 보존) → open 0·골든 12·프리뷰 hard 0 → D-0335 approve·전편 |
| 전쟁사 트랙 위임 감독(Fable 5.1) | `session_017Yuw8i7EwyZ4z45Xtcvjkg` | claude/war-history-2026 | D-0337 기동. 구현 `session_017Yuw8iLVvjENvvmSwCZqkR`(Opus 5.5). D-0600 착수 지침, D700 둘째 사례 = 인천 상륙·서울 수복 1950.9. 번호 D-0600~·D700~·UF-250~. 게이트 위임 없음(사용자 판정 4자리). §0-6 은 그 브랜치에 |
| 이란 휴전안 위임 감독(Fable 5.1) | `session_017Yuw8hAgYiuiC4hYCHXB27` | claude/iran-ceasefire-2026 | 게이트 ① 감독 승인(원고 v1.2 66문장, 제목 『휴전안의 한 달 — 미국과 이란, 무엇이 먼저 풀려야 하나』, ffa57628). 콘티 판 진행. 다음 통보 = 완성본 |
- main: 중국 트랙 `merge --no-ff` 완료 0777833c(사용자 승인 UF-206·D314).
- 미결: 사용자 지시 '미국·이란 휴전 협상 분석 영상 별도 트랙' 은 D-0334 트랙과 범위 중복 → 사용자에게 (가) 기존 트랙 범위 확대 (나) 별도 2편 (다) 대체 를 물었다. 답 전까지 새 세션을 띄우지 않는다.

### 상태 갱신(2026-11-01 09:55Z, 최종 감독)
- **쇼케이스 완료**: artifacts/showcase-v7.4.0 57b4fc1a final/ (geo 4:01 md5 13348505 · econ 3:04 md5 77876ca3 · 결합본 7:05 md5 18f84216, provenance 승인 실값). 리뷰 D-0345 pass(D323). 사용자 전달 09:50Z. **main 병합은 사용자 결정 대기.** 세션 3 대기(병합 직전 전체 pytest 1회).
- 경제 구현 4(`session_017Yuw8kfAdjmXc7uNhtwomZ`): 삼성(35문장)·인텔(33문장) 게이트 ① 자료 사용자 전달(D-0343·D321) — **사용자 답 대기**. UF-170 gate-view 장치 cherry-pick, column_detail lru_cache(6299f295). 답 오면 D(from: user) + 인텔 act5_1 CNBC 귀속·삼성 act5_5 근거 같은 커밋.
- 전쟁사 위임 감독: 스케치 v1(da627244)·구상 컷 A 릴리프/B terrain3d(f0ba9edb) 사용자 전달 — **판정 대기**(테마 기본값 relief/dark·terrain3d 채택·CC BY-SA). 사용자가 그 세션에 직접 UF-250·251 줌(D-0604). 둘째 사례 인천 상륙(D700).
- 이란 위임 감독: 게이트 ① ffa57628 → 콘티 판 v1~v4 → 게이트 ② 승인 D-0460 → 720p 전편 렌더 + 전체 pytest 진행 중(09:38Z), 유튜브 문안 초안 783aaf96. 컨텍스트 67만/100만. 완성본 종료 보고가 이 세션으로 온다.
- 미결 사용자 결정: ① 삼성·인텔 게이트 ① ② 전쟁사 스케치 v1·구상 컷 ③ 이란 협상 분석 영상 범위(기존 D-0334 확대 / 별도 2편 / 대체) ④ 쇼케이스 main 병합. 다음 번호 UF-207·D-0346·DECISIONS D324.

### 상태 갱신(2026-11-01 17:05Z, 최종 감독)
- 쇼케이스: 전달본 final/(57b4fc1a) 보존. 이란 의견 UF-171·172 가 재발 상태라(R-0314 실측) 교체본 작업 — 25bc3915(이란 장치)·b69d2eb8(backdrop 제외)·bcb3f774(UF-170) 포함, 콘티 판 두 편 v2_animatic(4220c83, hard 0·120) 사용자 전달 14:20Z → **게이트 ② 재승인 대기**. 승인 오면 D(from: user) → 전편 → final_v2 → f3910e2b cherry-pick·license_tags 3건.
- 경제 구현 4: 삼성(35)·인텔(33) 게이트 ① **사용자 답 대기**. 그동안 UF-170·25bc3915·audio.mix no_music_decision·스케치 mux(6a3c4b0f) 정리. UF-207(샘플 영상) 기록 — 판정 R 에 짧은 렌더 mp4 동봉.
- 전쟁사: 사용자 D-0607("좋네")·UF-252 반영 스케치 v2(b49c90d3), 칸나이 원고 v3.1 게이트 ① 자료 사용자 전달(라벨 없는 판, 판정 자리 ②) → **답 대기**. 권리 장치 f3910e2b·RIGHTS-AP-001.
- 이란: **종료**(17:26Z 종료 보고, D329). 완성본 1차 탈락(UF-171·172) → 교체 완성본 final_v2(a3ffa45f, md5 d1c655d4) 전달. 브랜치 최신 f981ff24(공용 시험 보강 — 다른 브랜치 cherry-pick). main 병합은 사용자 결정. 위임 감독 세션은 두고, 구현 세션 session_017Yuw8kfoLTzsBrmCXnBDdk 는 보관.
- 미결 사용자 결정: ① 쇼케이스 게이트 ② 재승인 ② 삼성·인텔 게이트 ① ③ 칸나이 게이트 ① ④ 이란 협상 분석 영상 범위 ⑤ 쇼케이스 main 병합. 다음 번호 UF-208·D-0349·DECISIONS D329.

### 상태 갱신(2026-11-02 12:15Z, 최종 감독)
- 쇼케이스: v2_animatic **보류**(D-0349, UF-173 재발 실측 R-0317 — 날짜 넘김 geo 6·econ 2, econ act2 매체 94%). D-0350(67d8c714) = 장치 세 커밋 1f5e0987 → 68ac3797 → 96d0360b cherry-pick 해결법(감독 시험: 원장 171·검사 120→124) → 재설계 → 두 콘티 판 다시 → 사용자 게이트 ② 재승인 요청.
- 경제 구현 4·전쟁사 위임 감독에도 D-0350 전달(콘티 판·프리뷰 전에 가져온다). 이란 감독에 남은 주석 옛 번호 2곳(test_provenance_e2e:77·test_checks:127) 정정 요청.
- 경제 구현 4: D-0350 적용 완료(econ R-0315, 5797d2d7, 검사 124). 경제 R 보고는 다음부터 R-0400~(D335 — 쇼케이스 R-031x 와 겹침 정리).
- 쇼케이스: 재설계 콘티 판 v3_animatic(R-0318, 5aade897) 감독 pass(D-0351) → 사용자 전달(13:5xZ)·**게이트 ② 재승인 대기**. 전편 전 dmz_fence 사진 연도 처리(D-0351 §1).
- 전쟁사: 이란 장치 넷 반영(검사 131). 골든 25/25 md5 불일치는 구현 컨테이너 환경 차 — **war main 병합 전 골든이 통과하는 환경에서 재확인**(D337). 칸나이 판정 ③ 답 대기.
- 속도 트랙 sweet-galileo 병합 73713f0d(14:14Z). 새 hard [map-event-covered] 가 showcase_geo v3 3건 → D-0352(geo v4_animatic + 세 컷 mp4 + §6.3a 시트·점검표). 사용자 게이트 ② 답은 v3 로 받아도 유효, 고친 세 컷은 따로 보낸다.
- **README §6.3a(사용자 전달 전 review_sheet·uf_checklist 의무)** — 다음 전달부터 적용.
- R-0320 → D-0353(A′: 장면 첫 화면 지도 1.5초 이상 → 사진 → 사건). geo v4_animatic A′ 로 재렌더 대기.
- R-0321: A′ 뒤 geo 매체 5<7 → 사용자 결정(UF-139 대 UF-173). 비교 클립(artifacts 9d11bd07 d0353_compare/) 사용자 전달 14:28Z — **답 대기**: ① 지도 먼저(B: 이 영상만 매체 하한 면제, 5장) ② 사진 먼저(A: act2 2분할이 무대 도착을 덮음, 7장) ③ 원고 2막 도입 늘리기(게이트 ① 다시). A 를 고르면 하바롭스크 크레딧 "CC BY 3.0" 중복 표기도 고친다.
- 골든 환경: 원인 = 표준 FONTCONFIG 누락(war R-0329). 장치 RENDER-AP-032 네 브랜치 반영 완료(war fddc5526·4562b172 / sweet 1402503d·2499f012 / iran e4ad493f·e409edcf / econ 31004550·597a2c1c). econ 골든 25컷 f70904e0 에서 25/25 일치(D358). 조각 캐시 키 보강 a2c612fc 반영(D347, 종결).
- narration_clarity: 쇼케이스 3b2d1bb6·af0409ef·34dedc1c(전 장르 hard, D349). 경제(3b2d1bb6 → af0409ef → 34dedc1c)·전쟁사(af0409ef → 34dedc1c) 전파 지시, R 대기.
- **사용자 게이트 승인 기록 절차(이 세션, D363)**: 사용자 원문을 받으면 UF 기록 → 그 프로젝트가 있는 브랜치를 worktree 로 꺼낸다 → `python -m orchestrator.main approve --project {pid} --gate script_approval|preview_approval --comment "사용자 원문 \"…\" (UF-…)"` → commit(첫 줄 v7.4.0: …) → 그 브랜치에 push → 구현 세션에 "pull 해서 진행" 알림. 게이트 ② 는 gate packet 의 ② 구역이 있어야 돈다(쇼케이스 econ 은 manifest done 이라 먼저 reopen). 게이트 ① 은 packet 없이 추적 파일로 돈다(삼성·인텔 실측 통과, econ 3034bc72).
- **AP 번호대(D361)**: 통합 sweet-galileo = 현재 최대+1~039(다음 PIPELINE-028·RENDER-034·RIGHTS-004), 전쟁사 040~059, 예산안·속도 060~079, 영상 분석 080~099, 이란 100~119 — 모든 범주 공통.
- 다음 번호 UF-209·D-0359·DECISIONS D374·PIPELINE-AP-028·RENDER-AP-035·RIGHTS-AP-004.

### 상태 갱신(2026-11-02 11:10Z, 최종 감독 — 사용자가 이 세션 모델을 Opus 5.5 로 전환)
- 쇼케이스: 교체본 콘티 판 v2_animatic 게이트 ② **재승인 대기**. sweet-galileo 머리 b2d5f75a(UF-207 원장 정정 217c4525·PIPELINE-AP-026·5bdcd949·fed 데모 120).
- 경제 구현 4: 삼성·인텔 게이트 ① **답 대기**.
- 전쟁사(위임 감독 session_017Yuw8i7EwyZ4z45Xtcvjkg, Opus 전환·자동 압축 21만): 칸나이 게이트 ① 사용자 승인(UF-254) → 콘티 판 v1(78158fa8, md5 c092ee46) 사용자 전달·내 세션에서도 08:50Z → **판정 ③ 대기(흐름 + 음악 Zabriskie/코리올란)**. D-0619 결함 넷 수정 중. 승계 명세 §0-6(그 브랜치).
- 이란: **사용자가 다시 엶** — final_v2 2차 탈락(UF-173 기계적 연장·첫 화면 지도 가림·도하 사진) → 연출 v10 → final_v3b(09246f3, md5 0ec9d9f3) 전달(그 세션). 장치 커밋([credit-garbled]·library credit 9건·media-sentence-span·map-opening·map-cover-share) 대기 → 쇼케이스·경제·전쟁사 cherry-pick. 쇼케이스 교체본은 같은 연장 방식이라 보류(D-0349·D332).
- **새 트랙(옛 감독 session_017Yuw8kbxf9Vxri6LoH5Je4 이 맡음, UF-300·301)**: 제작 시간 단축 S0~S6 → 『2027년 예산안』. 브랜치 claude/speed-pipeline-2026, 번호 D-1000~·DECISIONS D600~·UF-300~·R-0600~, 절 §0-7. S 끝나면 sweet-galileo 로 merge --no-ff — 직전 통보 오면 이쪽 렌더 상태 회신(D331).
- 미결 사용자 결정: ① 쇼케이스 게이트 ② 재승인 ② 삼성·인텔 게이트 ① ③ 칸나이 콘티 판 판정(흐름·음악) ④ 이란 협상 분석 영상 범위 ⑤ 쇼케이스·이란 main 병합. 다음 번호 UF-208·D-0349·DECISIONS D332. 커밋 트레일러는 시스템 지정 값(현재 Opus 5.5).

### 사용자 결정 대기(그대로 묻지 말고, 답이 오면 바로 실행)
- **2026-11-01 00:30Z 사용자 답(UF-206) "1~4까지 승인"** → 1·2 = D-0335(세션 3 렌더)·D-0336(세션 2 T3) 발송, 3 = CLAUDE.md C0 표제 정정 커밋, 4 = 중국 브랜치 main merge --no-ff. 5 = D-0337 전쟁사 트랙 착수(위임 감독 세션은 §0-6). 추가 지시 '이란 협상 분석 영상 별도 트랙' 은 D-0334 와 범위 중복 → 사용자 확인 중.
1. 쇼케이스 게이트 ② 승인 + showcase_econ A/B(감독 추천 A = 사진 배경 + 아일랜드). → 세션 3 에 D(from: user) 로 렌더 시작.
2. 경제 템플릿 요소 넷 승인. → 세션 2 에 D(from: user) 로 T3.
3. CLAUDE.md C0 표제 정정("다시 들여오면 안 되는 것") — 헌법 개정이라 사용자 결정(LLM-AP-021).
4. 중국 브랜치 main 병합 여부.
5. 전쟁사(E9, 우선 1)·미술사(E10) 트랙 — 쇼케이스 게이트 ② 뒤 착수, 계획 D-0307, 첫 사례 칸나에 가정. 전용 구현 세션을 `claude/war-history-2026` 에 띄운다.

### 번호·규칙(충돌 방지)
- D 다음 번호 **D-0334**(sweet-galileo), DECISIONS 다음 행 **D313**, UF 다음 **UF-205**(이 트랙 UF-200~ 사용 중; 중국 트랙 UF-160~162 별도). R 은 구현 세션이 올린다(세션 3 R-0295 까지, 세션 2 R-0306 까지).
- 커밋 첫 줄 `v7.4.0: …`, 트레일러 Co-Authored-By: Claude Fable 5.1 + Claude-Session(새 세션 URL). PR 금지(C8-5), main push 금지, 모델 식별자 저장소 기록 금지, 표준 음성 재질문 금지(C0.2), 게이트 장치 우회 금지, 조용한 드롭 금지(P6).
- 사용자 의견은 받은 즉시 `rules/user_feedback.yaml` 에 원문 그대로 UF 로(C12). 보고문은 `python tools/slop_check.py <file>` 통과 뒤 보낸다(UF-145·UF-202 금지어 — "~축에 겹칩니다" 류 화면 조작 해설 포함).
- 레퍼런스는 느낌만, 요소 이식 지시 금지(LLM-AP-022). 렌더 전 구상 1프레임으로 판정. 샘플은 나오는 대로 바로 사용자에게(UF-144).
- 요소·조판 판정 요청에는 해당 컷의 짧은 실제 렌더 mp4 를 함께 보낸다(UF-207, UF-144 재발 — 정지 시트만 보내지 않는다).
- 사용자 게이트 승인은 이 감독 세션에서 `approve` 로 기록하고 push 한다(README §9, UF-267). 구현 세션에 승인 기록을 맡기지 않는다(세션 간 메시지는 사람 입력이 아니라 권한 장치가 막는다). 사용자에게 다른 세션으로 가서 입력하라고 하지 않는다. gate packet(D-0355) 전에는 감독 컨테이너에 out/ 이 없어 approve 가 못 도니 gate packet 을 먼저 갖춘다.
- 사용자에게 결정을 물을 때는 그 세션 것만이 아니라 남은 사용자 결정 전체를 번호 목록(트랙·질문·선택지·자료 위치)으로 한 번에 안내한다(UF-208 — "내가 뭘 결정 하면 되는거야?"). 구현 세션이 사용자 질문을 받으면 감독에게 넘기고, 감독이 전체 목록으로 답한다.
- 원장(`rules/user_feedback.yaml`)을 고친 커밋은 `python -c "from rules import load_user_feedback; load_user_feedback()"` 와 doc 장치 문구 존재 확인을 반드시 거친다(PIPELINE-AP-026 — 감독 컨테이너는 cairo 가 없어 시험을 못 돌린다). 장치 없는 의견은 guards 비우고 open.
- 점검: 옛 감독의 send_later 트리거 `trig_011XELpyTdKrmNeGj35Y9DEk` 는 승계 시 옛 감독이 끈다. 새 감독은 자기 점검(60~120분, 사용자 결정 대기 중엔 2~4시간)을 건다.
  - **승계 완료(2026-10-31 23:57Z)**: 새 감독이 §0-4 ·README·CLAUDE.md·15·DECISIONS D299~D312·D-0318~D-0333 을 읽고, 세션 3·2 에 새 id 통보, 자기 점검 `trig_011g2r2iF93joBssYXSawwdo`(3시간 간격, 02:58Z 첫 발화)를 걸었다. 세션 2 컨텍스트 71만/100만 — 인계 임박.
  - **승계 완료(최종, 2026-11-01 00:15Z)**: 최종 감독 `session_017Yuw8jLMWscY9bdVXTvddr` 가 §0-4·0-3·0-2·0-1·README §6·CLAUDE.md·15·DECISIONS D299~D312·R-0295·D-0321 을 읽고, 네 브랜치 fetch(sweet-galileo 5f2f5b8c·econ 6ccea7d·artifacts 47427cc·98c020b4), 세션 3·2 에 최종 id 통보(중간 세션 id 무효 명시), 자기 점검 `trig_015VQmUZd2C9VoKfnANtunEr`(03:15Z, 3시간 간격)를 걸었다. 중간 세션 트리거 `trig_011g2r2iF93joBssYXSawwdo` 는 꺼져 있음 확인. **네트워크 실측**: 허용 목록 추가 뒤에도 이 컨테이너는 commons.wikimedia.org·upload.wikimedia.org 만 200, en.wikipedia.org·www.aljazeera.com·doroper98.github.io·analysis-reports.pages.dev·fred.stlouisfed.org·www.cbsnews.com·apnews.com 은 CONNECT 403(정책 거부). 사용자에게 보고.
- 네트워크: 이 컨테이너는 doroper98.github.io·analysis-reports.pages.dev·en.wikipedia.org·www.aljazeera.com 이 막혔다(정책은 세션 시작 시 굳음). 사용자가 허용 목록에 넣은 뒤 새 세션부터 열린다. agents_reviewer 는 public 저장소라 `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/doroper98/agents_reviewer` 로 받아 로컬에서 본다(reports/*.html + src/templates/static/charts.js·charts.css·d3 를 같은 폴더에 두고 Playwright 로 스크롤 뒤 캡처).
- 최근 산출: 유튜브 문안 `docs/handoff/reports/china_youtube_meta_2026-10-31.md`, 르포 참고 캡처 `docs/handoff/reports/reportage_ref_2026-10-31/`.

### 새 감독이 처음 할 일(순서)
(1) 이 블록·README·CLAUDE.md·15·DECISIONS D299~ 읽기 (2) `git fetch` 로 sweet-galileo·econ-template-2026·artifacts 두 브랜치 확인 (3) 세션 3·세션 2 에 send_message("감독 승계, 이후 R·결정 요청은 이 세션으로") (4) 자기 점검 send_later 걸기 (5) 사용자에게 한 줄 보고(대기 중인 결정 1·2 를 다시 묻지 말고 목록만).

## 0-6-b. 2026-11-01 — (과거 트랙 기록 — 2026-12-05 main 병합, 사용자 지시) 병행 트랙: 전쟁사(E9) 『칸나이』→『인천 상륙·서울 수복』(사용자 결정 D-0337, UF-206)
- 위임 감독(Fable 5.1) `session_017Yuw8i7EwyZ4z45Xtcvjkg`(2026-11-01 01:10Z, 최종 감독 `session_017Yuw8jLMWscY9bdVXTvddr` 이 D-0337 요지로 기동). 구현 세션 `session_017Yuw8iLVvjENvvmSwCZqkR`(Opus 5.5, env_01SnvGMv3UmrvejEraZxEACo, 2026-11-01 01:18Z, B 형 기동 프롬프트 = D-0600 요지). 브랜치 `claude/war-history-2026`(sweet-galileo 919b16f7 에서 분기), artifacts `artifacts/war-history-v7.4.0`.
- 번호: 감독 D 파일 **D-0600~0699**(넘으면 D-0900~), DECISIONS 행 **D700~**, UF **UF-250~299**. ANTIPATTERNS 번호대 **040~059**(모든 범주 공통, 최종 감독 D361 — 첫 번째 = PIPELINE-AP-040 게이트 승인 기록 사고, RIGHTS-AP-001 은 그대로). 착수 지침 D-0600(d099af2). 둘째 사례 = 인천 상륙·서울 수복 1950.9(감독 결정 D700).
- **게이트 위임 없음**(D-0282 방식 아님). 사용자 판정 자리 넷: ① W4 스케치 컷(칸나이·인천 각 2~3컷) ② 칸나이 원고 gate-view ③ 콘티 판 ④ 게이트 ② 프리뷰 시트 — 위임 감독이 SendUserFile 로 보내고 최종 감독에게 send_message. 사용자 답은 어느 세션으로 와도 유효. 그 밖은 위임 감독 전결(README §6.4·§7), 사용자 의견은 UF-250~ 로 즉시 기록.
- 순서 D-0307 §5: W1 EraDate → W2 규칙·장르·부호·증거 층 → W3 고대 지도·tactical → W4 스케치 → 사용자 ① → W5 시트 → W6 칸나이 W0(② ③ ④) → W7 인천(별도 D). 화면 재료 원칙 = D-0600 §2(미술·기록·사진·영상이 살, 당대/후대 라벨, 미술사 한 문장, PD-Art·CC0·CC BY 만).
- 네트워크(감독 컨테이너 실측 2026-11-01): commons·upload 열림, en.wikipedia·pleiades 막힘 → 우회 경로 D-0600 §5(GitHub 공개 데이터 → Wikidata/Commons → 수동 입력 + 기록).
- **상태 갱신(2026-11-01 12:45Z)**: 사용자 결정 UF-250~253(릴리프 지형·3D 궤도·입체/휘장/픽토그램·"좋네") → D-0604~D-0607. 판정 ① 통과, 전쟁사 기본 테마 relief, terrain3d 등록 결정, CC BY-SA 불허 유지. 권리 사고(주화 사진 CC BY-SA, RIGHTS-AP-001) → 공용 장치 [license-mismatch](검사 123). sweet-galileo 9ccc30f5 병합 완료(40a607ca). 순서(D-0608): 스케치 v2 보정(sketch_v2) → 칸나이 원고 gate-view(판정 ②) → (검토 중) W5 시트·등록·BGM → 콘티 판(③) → 게이트 ②(④) → 전편. 구현 세션 컨텍스트 77%(압축 가능). 마지막 감독 D = D-0608, DECISIONS D711, 원장 UF-253. artifacts 머리 ce7acab8(concept_v2). 이란 장치 25bc3915 cherry-pick 지시됨.
- **상태 갱신(2026-11-02 03:00Z)**: 칸나이 원고 v3.1(a559737d, 64문장·476초) 사용자 **게이트 ① 대기**(정정본 = UF-170 라벨 제거판, script sha256 1ded8d48). 스케치 v2(b49c90d3)·디자인 시트(6534b113, PDF) 사용자 보고 완료. 등록: relief 정식·픽토그램/휘장 본편 경로·작품 contain 이관 완료, terrain3d 등록 설계 D-0614(넷 다 가) 구현 중. 전체 pytest 코드 비합격 0(R-0321). BGM 세 곡 하한 미달 → 콘티 판 Zabriskie + 코리올란 30초 견본(D-0613). 마지막 감독 D = D-0614, DECISIONS D718, 원장 UF-253(+UF-170 cherry-pick). 이 감독 세션 모델이 사용자 지시로 Opus 5.5 로 바뀜(역할·번호 그대로).
- **승계 명세(2026-11-02 06:05Z, 위임 감독 컨텍스트 약 74% — 새 위임 감독은 최종 감독이 띄운다)**:
  - 세션: 위임 감독 `session_017Yuw8i7EwyZ4z45Xtcvjkg`(모델 사용자 지시로 Opus 5.5), 구현 `session_017Yuw8iLVvjENvvmSwCZqkR`(Opus 5.5, 주간 한도 경고 단계 — 막히면 OPUS_RESTART_PROMPT B 형 재기동, 지침 D-0600~D-0617 + 최신 R 남은 일), 최종 감독 `session_017Yuw8jLMWscY9bdVXTvddr`.
  - 브랜치 `claude/war-history-2026`, artifacts `artifacts/war-history-v7.4.0`(sketch_v1·sketch_v2·concept_v1·concept_v2; 다음 = `war_history/cannae_216bc/animatic_v1/`).
  - 마지막 번호: 감독 D 파일 **D-0617**, DECISIONS **D722**, 원장 **UF-254**(+UF-170 cherry-pick 행). 구현 R 최신 R-0323.
  - 현재 단계: 칸나이(`projects/cannae_216bc`) 게이트 ① 승인(UF-254 "승인", 원고 v3.1 sha256 1ded8d48·sha1 b915c5ed, 기록 32d64473) → 표준 음성 64문장 371.6초 완료 → 연출 초안(숏 16: mercator 9·terrain3d 7, 증거 카드 6·사료 인용 2) → terrain3d 프레임 미리 렌더 중 → 콘티 판 v1.
  - **다음 사용자 판정 자리 ③ = 콘티 판**: 받으면 실물 확인(≤30MB·hard 0·element_hold·media_overlap·label_under_media·war-units-approx·license_mismatch·provenance terrain3d 구간·구간 카메라 숏 표·코리올란 30초 견본) → SendUserFile + BGM 선택 질문(Zabriskie 그대로 / 코리올란 — 코리올란이면 장르별 bgm_floor 개정, D-0613) → 부모 통보. 그 뒤 ④ 게이트 ② 프리뷰 시트 → 전편 720p → final_deliver ≤30MB.
  - 열린 결정 없음. 결정 요약: relief = 전쟁사 기본 테마(UF-253), terrain3d = mercator 위 구간·글자는 엔진·궤도는 장면 단위(D-0614·D-0615·D-0617), 진영 휘장 = 당대 상징만(타니트 재현·로마 무휘장, D-0606), CC BY-SA 불허(D-0607), 사상자 띠 = ancient_range "사료마다 다르다"(D-0610), 8월 2일 = 로마력(마크로비우스 I.16.26), BGM 세 곡 bgm_floor 미달 → 콘티 판 Zabriskie + 코리올란 견본(D-0613).
  - 함정(이 트랙에서 실제로 난 것): 다른 트랙 저장소 전체 장치가 이 브랜치에 없을 수 있다(UF-170 접미 라벨 재발 — cherry-pick 387c2925·25bc3915·f981ff24 로 해결, 다음에도 sweet-galileo·이란 장치 확인) · 원장 YAML 값에 콜론 있으면 따옴표 · 보고문·D 파일은 `tools/slop_check.py` 통과(UF-145·UF-202 금지 패턴) · 커밋 첫 줄 `v7.4.0: …`(병합 포함, hook 이 검사) · 사용자 전달 파일은 `.scratch_wh/`(git exclude) 에 복사 뒤 SendUserFile · 구현이 결정 전에 앞서 나간 적 있음(D-0603) — 판정 자리 전 렌더 금지 확인.
  - 예약 점검: `trig_016DiQUeWHhfyHoUm2Upt8TP`(06:15Z, 콘티 판 확인). 승계 뒤 옛 감독이 끈다.
  - **갱신(2026-11-02 08:48Z)**: 콘티 판 v1(artifacts 78158fa8, 371.6초·19.5MB·hard 0) 을 **판정 ③ 으로 사용자에게 보냄**(흐름 의견 + 음악 Zabriskie/코리올란). 감독 결함 D-0619(936c149b, D724): ①~④ 지금 수정(3D 경계 MAD 72.7 → `terrain3d_seam`, 카드가 진형 덮음, 긴 지명 주석, bgm 키), ⑤ 재현 고지 문장 날짜 2026.11.01 → 판정 ③ 의견과 묶어 rollback → 게이트 ① 재승인 → 콘티 판 v2. 마지막 번호: D-0626 · D733 · UF-256 · R-0330. 판정 ③ 끝(UF-255 진형 가운데 → D-0625, UF-256 "coriolan" → D-0626 장르 하한·narration_clarity). 골든 원인 = FONTCONFIG(RENDER-AP-032 fddc5526·4562b172). 다음 = 구현 R(rollback·날짜 수정 뒤 멈춤) → 감독이 사용자에게 게이트 ① 재승인 → 콘티 판 v2. 예약 점검 `trig_015KzebiqRhWb1V6PdTu7zpr`(03:45Z).
  - **갱신(2026-11-03 04:45Z)**: 판정 ③ 끝(UF-255~258). 원고 v3.2(지문 7a07b494, deployment_9 날짜만) 게이트 ① 재승인을 사용자에게 요청 중(파일 cannae_gate1_view_v3_2.txt 전달). 마지막 번호 D-0629 · D737 · UF-258 · R-0332. **콘티 판 v2 를 보낼 때 꼭 넣을 한 줄(최종 감독 조건)**: "코리올란은 목소리와 음역이 많이 겹쳐서, 내레이션이 묻히지 않게 문장 12개 구간에서 음악을 낮췄다(가장 깊은 곳 0.68배). 음악이 너무 작게 느껴지면 말해 달라 — Zabriskie 로 바꾸면 낮출 필요가 거의 없다." 받아들이면 war_history 음악 레벨 잠정 범위 [−21.5, −9] 확정. 효과음 견본(있음·없음 40초)도 함께 — 칼·질주는 CC0 단발·한 마리 녹음을 겹침(±5%, D-0629 §2). 예약 점검 `trig_01QZpZ5btynd8KAMuoUVUxyu`(05:47Z). 사용자 답이 오면 원문 그대로 UF-255~.
  - **갱신(2026-11-05 22:55Z)**: 콘티 판 v2 판정 끝(UF-260~263 → D-0630), UF-264 "빨리 내놔 완성본"(D-0631), UF-265 "프리뷰 승인"(게이트 ② 사전 승인, D-0632). 프리뷰 v1(artifacts 450de338·8a3ad3aa, R-0336) 감독 합격(D746): hard 0/140, 지도 해상도 해소, 진형 은은한 고급화, 3D 이음 MAD 2.65~6.26, 명료도 15.65 dB, 음악 −20.89 dB, 하이라이트 겹침 63%. **막힌 곳**: 구현 세션의 `approve --gate preview_approval` 이 그 세션 권한 장치(Self-Approval)에 막힘 → 감독은 대신 실행하지 않음(승인은 사용자 몫, out/ 는 구현 컨테이너에만 있음). 16:55Z 사용자에게 구현 세션에 한 줄 직접 입력 요청, 22:51Z 까지 미입력. 구현은 post_approval.sh(승인 확인 → 렌더 → mux → final_deliver ≤30MB → review_sheet --every 3·uf_checklist) 준비 완료, 미추적 자산(720p 3D 지문 7d7af5d0·7d6b91fd·e7b8887d·6215ad5c, mix md5 c6b701d5) 21:52Z 유지 확인. 전달 문구에 넣을 것: 1:50~1:54(109.9~114.0초) 표지 없는 지형 약 4초(709eb495 결과, 전달 뒤 수정 1번). 감독 검수 초안 `.scratch_wh/uf_fill_draft.md`(원고 재독·청취 불가 사유·해당 없음 분류, aftermath_8 타렌툼 귀속 메모). 전달 뒤 할 일: 음악 범위 확정, UF-260~264 장치 원장 연결, a4abe7ac 반입(tools/review_compat.py 삭제), basemap_upscale 단독 커밋, view_rows 한 프레임 어긋남 수정, visual_void 구간 수정, 인천. 마지막 번호: D-0632 · D746 · UF-265 · R-0336.
  - **갱신(2026-11-06 05:15Z)**: 칸나이 v1 전달(01:50Z, artifacts 691e9a7d, md5 712cceb0, D751). C13 패키지(제목·설명·태그·썸네일 war_history) 전달, 썸네일 교체본(b36c50e7, 바다 얼룩 제거) 05:10Z 전달(D752·D755). v1 결함 둘(바다 타일 얼룩 RENDER-AP-040 → z8 수심·[sea-tile-step] hard ee155177, 1:50~1:54 빈 지형 → 00c4d417·전쟁사 빈 구간 2초 상한) 수정 완료, 720p 3D 다시 그림(지문 match). 게이트 승인 사고 PIPELINE-AP-040(UF-266·267) → README §9 감독 세션이 approve, gate packet 반입(cf84b0d3·1ab72276). 분할 장치 137ee9e3(UF-268·269), [public-internal-id] hard 7e961440, a4abe7ac 반입 ad550367. 원장 미보호 0. **다음**: 사용자 v1 판정 → v2(프리뷰 → gate packet → **감독 세션에서 approve**(사용자 원문 comment) → 전편 → tools/final_deliver.py → 패키지). 전파 묶음(basemap_upscale+바다 이음) 단독 커밋 해시 → 최종 감독. 마지막 번호: D-0634 · D755 · UF-269 · R-0339 · AP 전쟁사 번호대 040~059.
- 승계: 위임 감독 컨텍스트 90% 에 이르면 최종 감독에게 알리고 이 절을 갱신한 뒤 §0 규칙대로 새 감독 세션을 연다. 구현 세션이 죽으면(5시간 한도) OPUS_RESTART_PROMPT B 형으로 재기동(지침 파일 = 그때의 최신 D-06xx).

## 0-7. 2026-11-02 — 병행 트랙: 제작 시간 단축 체계(S) → 『2027년 예산안 분석』(B) (사용자 결정 D-1000, UF-300·UF-301)
- 감독 = `session_017Yuw8kbxf9Vxri6LoH5Je4`(사용자가 이 세션에서 지시). 구현 = `session_017Yuw8jc17NfDj2aRZAmvTu`(Opus 5.5, 2026-11-02 10:00Z). 브랜치 `claude/speed-pipeline-2026`(sweet-galileo 935908fc 에서 분기). 번호 D-1000~(넘으면 D-1100~)·DECISIONS D600~·UF-300~·R-0600~. S 끝나면 sweet-galileo 로 merge --no-ff(골든 바이트 동일 조건), 최종 감독에 사전 통보. B 는 새 세션·새 브랜치 `claude/budget-2027-video`, 재정 출처 호스트 허용이 먼저.
- 네트워크 주의: 사용자가 허용 목록을 넣었다고 한 뒤 만든 세션들(이란 구현 R-0296, 최종 감독 실측)에서도 en.wikipedia.org·www.aljazeera.com·apnews.com·www.cbsnews.com·fred.stlouisfed.org·doroper98.github.io·analysis-reports.pages.dev 는 CONNECT 403. commons·upload.wikimedia 만 열림. 환경 env_01SnvGMv3UmrvejEraZxEACo 설정 저장 여부를 사용자가 확인해야 한다.

## 0-5. 2026-11-01 — 병행 트랙: 『미국·이란 휴전안 — 정리와 가능성 타진』(사용자 결정 D-0334, UF-205)
- 위임 감독(Fable 5.1) `session_017Yuw8hAgYiuiC4hYCHXB27`(2026-11-01 00:13Z, 옛 감독이 D-0334 요지로 기동). D-0282 방식 — 게이트 ①·② 위임, 질문 없이 완성본(final_deliver.mp4 ≤30MB + srt·description·credits·provenance·유튜브 문안)을 사용자에게 직접 전달. 브랜치 `claude/iran-ceasefire-2026`(sweet-galileo 41e00a99 에서 분기), artifacts `artifacts/iran-ceasefire-v7.4.0`. 번호 D-0450~(넘으면 D-0800~)·DECISIONS D550~·UF-170~199. 종료 보고는 최종 감독 `session_017Yuw8jLMWscY9bdVXTvddr` 로.
- **착수(2026-11-01 00:23Z)**: 기동 지시 D-0450(커밋 377561e5, DECISIONS D550·D551). 구현 세션 `session_017Yuw8kfoLTzsBrmCXnBDdk`(Opus 5.5, env_01SnvGMv3UmrvejEraZxEACo, B형 기동 문안 = D-0450 요지). 감독 자기 점검 send_later `trig_01NE5PKkJqpiU49FxtpTHP2q`(01:11Z 첫 발화, 이후 45~60분). 감독 컨테이너 네트워크: commons·upload.wikimedia 만 열림, en.wikipedia·aljazeera·cbsnews·apnews·fred 는 403 — 출처 대조는 WebSearch(크롤러 차단: apnews·bbc·reuters·mk·yna·chosun 은 allowed_domains 에 못 넣음). 조사표 D-0451 작성 중.
- **전달 완료(2026-11-01 10:56Z)**: artifacts/iran-ceasefire-v7.4.0 424fb28 `iran_ceasefire_2026/final/final_deliver.mp4`(720p·483.03초·28.9 MB·md5 fd89a455) + srt·description·credits·시트·유튜브 문안(docs/handoff/reports/iran_youtube_meta_2026-11-01.md) 사용자 전달. 경로: D-0451 조사표 → 원고 v1.2 66문장(게이트 ① D554) → 콘티 판 v1·v2·v4(D-0458·D-0459) → econ-template 병합 71a36ebb(D-0456, 원장 167 미보호 0) → 게이트 ② D-0460/D560(골든 25 환경 의존 미판정 → phase7 보존본 복원 지시) → 전편. 사용자 의견 UF-170(검증 라벨 화면·검토 자료 금지) guarded(387c2925). 취소된 결정: D-0455/D556(최종 감독 이의 D-0341 → D-0456/D557). 남은 것: 최종 R(전체 pytest·골든 3건) → 최종 감독 종료 보고, main 병합은 최종 감독 몫.
- **탈락·재작업(2026-11-01 11:10Z, UF-171·172)**: 사용자 판정 "뱃지·사진·기사 조판이 뜨자마자 사라짐 — 탈락" + "봉쇄 해제 장면 사진이 기사 카드에 묻힘". 원장 UF-171·172(open → 장치 커밋에서 guarded), D-0462(b1c212d7)·D563. 감독 실측 6초 미만 15건(direction v8×plan). 최종 감독 요청(11:24Z): 장치(규칙 키 종류별 최소 유지 시간 = 첫 아라그치 뱃지 실측 초 이상, hard [element-hold]·[media-overlap], 시험, 원장 guarded)를 **연출·프로젝트 파일 없는 커밋 하나**로 올려 해시 통보(쇼케이스 cherry-pick) — 구현 세션에 지시함. 그 뒤 reopen --to direction → 연출 v9 → 콘티 판 v5 → 감독 판정 → 프리뷰 → 게이트 ② 재승인(감독 컨테이너: pycairo 설치됨, transition preview_qa→preview_approval 뒤 approve) → 720p final_v2 → 사용자 재전달(유튜브 문안 챕터 재대조) → 최종 R → 최종 감독 종료 보고.
- **콘티 판 v5 통과(2026-11-01 13:20Z)**: 장치 커밋 25bc3915(D564) → 연출 v9 → artifacts 9a51972 animatic_v5/(md5 f2796da0, 483.0초, hard 0, element_hold·media_overlap 0, 요소 29건 완전 노출 ≥6.00초, 짧은 요소 5 제거). D-0463(85985e36)·D566, 사용자에게 v5 보고(mp4·시트·hold 표). 쇼케이스 full_types 정정(D-0348, D565)은 해시 오면 구현 세션 cherry-pick. 다음: 구현 세션 `--preview auto` → 게이트 ② 자료 R → 감독 컨테이너 transition→approve → 720p final_v2 → 재전달 → 최종 R → 종료 보고.
- **교체 완성본 전달(2026-11-01 14:30Z)**: 게이트 ② 재승인(D567, d5af94df, 13:38Z) → 720p 33분 → artifacts a3ffa45 final_v2/(md5 d1c655d4, 483.03초, 28.9MB, −14.1 LUFS, srt 66큐, provenance UF-170·171·172 장치 0). 감독 검수 D-0464(de8d8c08)·D568, 사용자에게 mp4·srt·설명·크레딧·provenance·시트·유튜브 문안 전달(첫 전달본 폐기 요청). 쇼케이스 정정 b69d2eb8 은 구현 세션이 cherry-pick 예정. 남은 것: R-0318(전체 pytest·골든·차단 호스트·미포함·지시와 다른 사실) → 최종 감독(session_017Yuw8jLMWscY9bdVXTvddr) 종료 보고. 점검 트리거 trig_0152ZPyhLvhhRuqV83EAPPSS(14:34Z).
- **트랙 종료(2026-11-01 17:30Z, D570)**: R-0318(4e3cb5ed) 수용 D-0465(4d0fb7c7) — 전체 pytest 7000초 timeout(통과 1968·F 11·E 5·s 14, 2086 중 1998) 공식 기록, 빠른 묶음 1941 passed·7 failed 재현(장치 커밋 기인 2 → f981ff24 로 시험 기대값 갱신·113 passed, 이전부터 4, 환경 1), slow 131·E 5 미확인. 성능 관찰(test_g8_animatic setUpClass · check_series_label_overlap 프레임마다 load_rules, 프레임당 45~60초)은 코드 수정 없이 다음 트랙 decision_request 후보. 쇼케이스 브랜치는 25bc3915 cherry-pick 상태라 f981ff24 도 cherry-pick 필요(최종 감독에게 통보). 구현 세션 대기 상태로 둠. 최종 감독 종료 보고 발송.
- **교체본 탈락 2차(2026-11-02 03:40Z, UF-173·D571)**: 사용자 "처음부터 사진을 띄워서 뒤에 지도가 안보이게… 도하의 시 이미지는 빼도… 무지성으로 그냥 늘리면". 감독 실측: 첫 화면 도하 사진이 테헤란→도하 경로를 덮음, 1막 82초 중 65초 매체, 날짜 어긋남 6건(v9 가 끝 앵커를 다음 문장으로 밀어 6초를 맞춤 — 감독이 노출 표만 보고 통과시킨 책임). D-0466(505ea36f): 연출 v10 원칙(지도 먼저·첫 화면 지도·자기 문장 창 안 6초·틈 4초·30초 창 덮임 15초 이하·밀도 13 유지), 요소별 결정(도하 2·테헤란·앙카라 삭제, 기사 0038 1막 제외, 1막 사진 4장 이동, 새 Commons 사진 4장), 콘티 판 전 배치 표 감독 승인 단계. 구현 세션은 보관 상태였음 → unarchive(새 컨테이너, 미디어·음성 재구축, 미디어 원본 artifacts media_src 보관 지시). 점검 트리거 trig_019sPueZVQs5GsVcu6aCv1Ci(04:19Z). 장치([media-sentence-span]·[map-opening]·[map-cover-share], burst-window hard)는 전달 뒤.
- **교체본 2 전달(2026-11-02 11:55Z, D-0466~D-0471·D571~D578)**: 연출 v10(53d1b3c2) — 첫 화면 넓은 지도·1막 영상 3개만·시간축 패널 컷어웨이·차트 안 가림·끝부분 MODIS 오른쪽 반쪽, 사진·영상 13. 콘티 판 v6(7a63dc52) 감독 58컷 통과 → 게이트 ② 재승인(d70431a7) → final_v3(87eda849)는 엔딩 카드 크레딧 깨짐(트럼프 = Commons 안내문, 하메네이 = URL)으로 검토용만 전달 → 라이브러리 정정(1f5e0987)·재승인(0be33f70) → final_v3b(09246f3, md5 0ec9d9f3) 업로드용 전달. 남은 것: 구현 세션 장치 커밋(UF-173 세 검사·credit-garbled·라이브러리 URL 크레딧 9건·RIGHTS-AP) → 최종 감독에게 해시 통보. 교훈: 감독 지시서가 '끝을 다음 문장까지 늘린다'고 쓴 것이 UF-173 의 원인(D-0462 §4) — 늘림은 같은 날짜·같은 주제 문장 창 안에서만.
- **승계 명세(이 감독이 끊기면)**: 새 감독은 이 블록 → D-0450~D-0462 → DECISIONS D550~D563 → 원장 UF-170~172 순으로 읽고, 구현 세션 `session_017Yuw8kfoLTzsBrmCXnBDdk` 에 새 id 통보, 점검 send_later(45~60분) 재설정, 최종 감독 `session_017Yuw8jLMWscY9bdVXTvddr` 에 승계 통보. 사용자에게는 샘플·완성본 전달 때만 말한다. 게이트 ② 재승인은 감독 컨테이너에서 실행(approve 는 구현 세션 권한 판정기가 self-approval 로 거부함). 유튜브 문안 docs/handoff/reports/iran_youtube_meta_2026-11-01.md 는 재전달본 챕터·크레딧으로 다시 대조.

## 0-3-b. 2026-11-05 — (과거 트랙 기록 — 2026-12-05 main 병합, 사용자 지시 "머지 안된 애들 머지 하고") 새 트랙: 『2026 미국 중간선거 — 주별 결과·격전지·역사 맥락』(사용자 요청, DECISIONS D515)
- **병합 메모(2026-12-05)**: 이 절은 브랜치 시점(11-06) 기록 그대로다. 번호 이동 — 원장 UF-170~173 → UF-179~182, RENDER-AP-032 → RENDER-AP-046, LLM-AP-021 → LLM-AP-024. 이 절과 back_and_forth 파일의 D-0290~D-0325·R-0295~R-0316 은 "중간선거 트랙 번호"(이란·경제 트랙의 같은 번호와 별개).
- **감독 세션** `session_017Yuw8ixNRzov4VpELs53Xx`(Fable 5.1, 2026-11-05 09:12 KST 기동), env_01SnvGMv3UmrvejEraZxEACo, 브랜치 `claude/vigilant-fermat-w8c2ti`(main 16f6ae8 위). 기동 지시 D-0290, 조사표 D-0291. **구현 세션** `session_017Yuw8kR9mdTJZoQZAfUKod`(Opus 5.5, 같은 env, 2026-11-05 00:27Z 생성, source_revision·outcome_branch = 이 브랜치). 감독 점검 트리거 `trig_01EdmzsHrwiWS1GWFP7kBmjm`(60분 뒤, 이후 45~60분 간격 재예약).
- 게이트 ①·② 는 **사용자 승인**(위임 없음). 감독이 gate-view·콘티 판·프리뷰 시트를 사용자에게 보내고 승인을 받아 `approve` 를 친다. 산출물은 나오는 즉시 사용자에게(UF-144).
- 핵심 설계: mercator light + 새 이벤트 `area`(주 채움) — D-0290 §2·§3. pid `us_midterms_2026`.
- **상태(2026-11-05 13:20Z)**: 전편 전달 완료 — artifacts e4e33bb6 `final/final_deliver.mp4`(md5 2e3b0c41, 592.8초, 29.8 MB), DECISIONS D515~D531, 원장 UF-163~173(open — 장치는 전달 뒤 첫 작업, D-0309 §2). 게이트 ① 사용자 승인 D520(v1.2) + 사용자 지시 D528~D530 으로 표시·문구 수정(script_sha1 760ef1f4), 게이트 ② 감독 승인 D527(위임 D521). 새 엔진 요소: area·bars·admin1_modes·정당 로고 권리 예외·단위 '석'. main 병합 보류(사용자 판정 뒤).
- **교체본 2(2026-11-05 15:55Z)**: 사용자 의견 UF-171(NBC 표기)·172/173('유력')·174(접속사)·175(라벨 깜빡임) 반영 — artifacts ff980732 `final/final_deliver.mp4`(md5 1816baa5, 584.2초, 29.35 MB), DECISIONS D528~D535, 골든 기준선 교체(UF-175, `_pre_uf175` 보존). 원장 UF-163~175 장치는 60678c5(163~173)·D-0310/0311 린트·검사(174·175). 남은 것: 전체 pytest·README·CHANGELOG·docs·DEVLOG(D-0309 §2) → 사용자 판정 → main 병합.

## 0-2. 2026-10-30 — 병행 트랙: 『중국의 기술 수출통제 확대(2026.10)』(사용자 결정 D-0282)
- **완성 확정(2026-10-31, 사용자 판정 95점 — UF-158·D-0324·D302)**. main 병합은 별도 지시 대기.
- **종결(2026-10-30 15:52Z)**: 완성본 전달 — artifacts/china-export-controls-v7.4.0 95148beb `china_tech_export_controls_2026/final/final_deliver.mp4`(720p·397.08초·md5 02ccbde3·hard 0). 원고 56문장, 게이트 ①·② 위임 승인, 콘티 판 v2 사용자 "아주 만족" + UF-160~162 반영. 교정 사실: 드론 공고 10/19 제49호(감독 메모의 10/14 는 오류), 공고 5건(10/16~10/26). 후속 후보: mercator 주 무대 + 시간축 아일랜드(D504 C안). 브랜치 claude/china-export-controls-2026 — main 병합은 사용자 결정.
- 사용자 지시로 **별도 감독(Fable) 세션**이 이 영상을 묻지 않고 완성본까지 만든다. 브랜치 `claude/china-export-controls-2026`. 감독 세션 `session_017Yuw8hTb2zPgG7PvjAbjyu`(Fable 5.1, env_01SnvGMv3UmrvejEraZxEACo, 2026-10-30 06:31Z 생성, 기동 프롬프트 = 부모 감독이 D-0282 §1~§4 요지로 작성). 쇼케이스 트랙(0-1)과 독립 — 이 세션(sweet-galileo)은 쇼케이스·E7 만.
- **D 번호 분리(충돌 방지)**: 중국 트랙 감독은 D-0285~D-0299(넘으면 D-0400~), 쇼케이스 트랙(이 세션)은 **D-0300~**(2026-10-30 D-0300 부터). 두 브랜치를 합칠 때 번호가 겹치지 않는다.
- **DECISIONS.md 행 번호도 분리**(2026-10-30): 부모 감독(이 세션) 순번 D28x~ · 경제 템플릿 트랙 D400~ · 중국 트랙 D500~. 합칠 때 행은 날짜순으로 끼워 넣는다.
- **원장 UF 번호 분리**(2026-10-30, 중국 트랙 감독 통보): 쇼케이스·경제 트랙(이 세션) UF-146~159 · 중국 트랙 UF-160~(사용자가 중국 콘티 판에 준 의견 3건 = UF-160~162). 이 세션이 159 를 넘기면 UF-200~ 으로 건너뛴다.

## 0-3. 2026-10-30 — 경제 템플릿 트랙(E3·E4·E5·E7, D-0301)
- **상태(2026-10-31 12:00Z)**: 쇼케이스 = 게이트 ② 패키지 v5 준비 완료(artifacts/showcase-v7.4.0 47427cc, 프리뷰·카탈로그 hard 0, 골든 12 통과, 검사 109; D-0325~D-0333 적용 — 전환 ×1.5·연준 band 일별·사진 교체·배지 덮임·라벨/캡션 검사). final 렌더는 **사용자 게이트 ② 승인 + econ A/B**(감독 추천 A)가 와야 시작, 세션 3 대기. 경제 템플릿 = 바닥 조판 정본 승인(D-0330, 손실 A UF-204), 요소 넷(가이던스·slope·덤벨·diverging) **사용자 승인 대기**, T3 준비분 WIP 커밋 claude/econ-template-2026 6ccea7d, 세션 2 대기. 중국 트랙 완성 확정(95점). 유튜브 문안 docs/handoff/reports/china_youtube_meta_2026-10-31.md.
- 사용자 지시로 착수. 감독 = 이 세션(별도 Fable 없음). 전용 구현 세션 `session_017Yuw8hgL1EgKn1qUsDZQz2`(Opus 5.5, 2026-10-30 08:50Z, B 형 기동 프롬프트 = D-0301 §1~§2 요지).
- **구현 세션 2(인계, 2026-10-30 18:39Z)**: `session_017Yuw8kbeoYpfyG3k9TfnLQ`(Opus 5.5). 세션 1 은 컨텍스트 한계로 d8044300(R-0297, bullet 스케치)에서 인계 — 작업 트리 깨끗, 미등록 패치는 artifacts/econ-template-2026 `t2_bullet/econ_sketch_v4.patch`. 남은 순서: 안 A(시세 2025-07~) → 덤벨 → diverging → slope → 가이던스 → (사용자 요소 승인 뒤) T3 → T5. 브랜치 `claude/econ-template-2026`. 정본 D-0251 §2·D-0278·D-0301. 쇼케이스 세션 3 은 E7 에서 손을 뗐다.

## 0-1. 2026-10-28 갱신 — E0 쇼케이스 트랙(감독 세션 `session_017Yuw8kbxf9Vxri6LoH5Je4`, Fable 5.1)
- **현재 트랙**: E0 쇼케이스 데모 2편 + 카탈로그 층(back_and_forth D-0251 §1·§5·§6·§7). 브랜치 `claude/sweet-galileo-7yok3b`(main 8d93103 위), 버전 v7.4.0.
- **구현 세션**: `session_017Yuw8k4hDAiSpVRGtFv4Lu`(Opus 5.5, env_01SnvGMv3UmrvejEraZxEACo, 2026-10-28 04:06Z 생성). 옛 구현 세션 `session_012yN5MN9eH1tBnNrQ1D8sBG` 은 diesel v2 종결·disconnected.
- **구현 세션 2(재기동, 2026-10-29 12:39Z)**: `session_017Yuw8mVchPLgYxtnfEwjjh`(Opus 5.5, 같은 env). 구현 세션 1 은 2026-10-28 09:39Z 계정 5시간 한도로 failed·disconnected(마지막 커밋 51cc7fa — 틀·UF-137 guarded까지). 남은 것: econ 콘티 판 v2 → geo 콘티 판 → 골든 25/25 → A/B → 게이트 ② → final·catalog·결합본.
- **구현 세션 3(재기동, 2026-10-30 03:33Z)**: `session_017Yuw8mZjzL9rxkApRyBCoR`(Opus 5.5, 같은 env). 세션 2 는 2026-10-30 01:18Z 계정 5시간 한도로 failed(마지막 커밋 7b6b997 — D-0274 §1·§2 완료, 연준 클립 넷 등재). 남은 것: preview_v9 확인 → 렌더 작업 수(클립 npy) → econ 원고 발언 자리 2곳 → 게이트 ① 재승인 → 연출 → 콘티 판 v3 → geo 콘티 판 v2(strikes 액자) → 게이트 ② → final·catalog·결합본.
- **사용자 결정 이 기간**: D264(비공개 시청·권리는 기록만) · D265(보완 방향·쇼케이스) · D266~D268(연준 탈락·호르무즈 미흡·diesel 기준 작품, C0 개정). 원장 UF-132~136.
- **사용자에게 갈 것(순서)**: ① showcase_geo 원고(gate-view) ② showcase_econ 원고 ③ 콘티 판 2편 ④ 게이트 ② 프리뷰 시트 + A/B 시트(D108 보정) + 카탈로그 요소 표 ⑤ final·catalog·결합본. 사용자 2026-10-28 원문 "영상은 어딨어" — 착수 지시를 기다리다 늦었다. 다음부터 계획 승인 = 착수.

## 0. 2026-10-19 갱신 — 승계 규칙(사용자 결정 D256)과 현재 상태
- **승계 규칙**: 감독 세션의 컨텍스트 사용량이 95% 에 이르거나 사용 한도가 차단되면, 감독은 `create_session(model: claude-opus-5-5, title "감독(fable) 승계 — diesel_road_2026 v2", prompt: 이 문서 §0 를 읽고 이어받으라)` 로 **별도 감독 세션**을 연다. 역할 이름은 그대로 `fable`. 구현 세션(아래)은 바꾸지 않는다. 새 감독은 이 문서 → `back_and_forth/README.md` → `CLAUDE.md` → `docs/handoff/15` → DECISIONS D238~ 순으로 읽는다.
- **현재 트랙**: diesel_road_2026 v2(브랜치 `claude/diesel-road-v2`, 버전 v7.4.0). 구현 세션 = cloud session `session_012yN5MN9eH1tBnNrQ1D8sBG`(Opus). 아티팩트 `artifacts/diesel_road_2026-v7.4.0`(교체본 2 대기). main 병합 보류 중(D-0245 §1).
- **열린 D**: D-0245(그래프 3종 복원, [series-unused]·[panel-dropped] hard), D-0246(발음 '유가' 경음화 — 발음 사전 "경유 가", tensification_traps 규칙 키, 린트 hard, TTS-AP-083), D-0247(dual_line 빈 달 점선 보간, 모든 영상). 구현 순서: 사전+보간 → 재합성·믹스 → 프리뷰 hard 0 → 콘티 판 재렌더(의무) → 게이트 ②(D-0243 위임) → 720p → artifacts 교체 2 → R → 장치(UF-126·127·128 guarded) → E 단계(빠른 묶음+영향 느린 노드, 골든 화소 비교, DEVLOG·CHANGELOG, `merge --no-ff`, PR 없음) → 최종 R.
- **사용자에게 할 일**: 교체본 2 가 오면 final.mp4(part00+part01 결합, MD5SUMS 대조)·그래프 3컷·두 문장 wav 를 한 줄로 전달. 병합이 끝나면 커밋·테스트 수 한 줄 보고.
- **예약 점검**: 감독 세션에 send_later 로 45~60분 간격 점검이 걸려 있다. 승계 시 새 세션에서 같은 점검을 다시 건다(옛 세션 트리거는 update_trigger enabled=false).
- **2026-10-19 02:45Z 승계 시점 상태(사용자 지시 "fable 한도 94%")**: 구현 세션은 8ab77fe2(짧은 사전 키 낱말 경계 + act2_35·act3_15 재합성, 두 문장만 변경 확인)까지 push, 테스트 작성 중. 남은 것: 믹스 → 프리뷰 hard 0 → 콘티 판 재렌더(~40분) → 게이트 ②(D-0243 위임) → 720p(~70분) → QA → artifacts 교체 3 → R(wav·MMS 간격 표·그래프 3컷). **artifacts 2e1fba69(md5 6d24abca, 그래프 복원만)는 사용자에게 보내지 않는다**(발음·보간·카드 겹침 미반영). 열린 D: D-0245·D-0246(+D258 보충)·D-0247·D-0248. 원장 UF-126~129 open(장치는 영상 전달 뒤). 옛 감독 세션(`session_016v5HgxdsPNKcUYQ94ZkAoo`)의 점검 트리거 `trig_01AookPVpgqVkk2F5AqWvu5W`(03:43Z)는 새 감독이 자기 점검을 건 뒤 옛 감독이 끈다. **구현 세션은 R 을 `send_message` 로 옛 감독 세션 id 에 보내고 있다 — 새 감독은 첫 메시지로 구현 세션에 새 session_id 를 알리고, 이후 R 은 새 id 로 받도록 한다.**
- **승계 세션(2026-10-19 02:49Z 생성)**: `session_01CLMApgWisjaB6TYfe7EUdx`(Opus 5.5, 사용자 요청 '높음' 노력). 구현 세션에는 옛 감독이 이미 새 id 를 알렸다(보고는 새 id 로).
- **새 감독이 처음 할 일(순서)**: (1) 이 문서·README·CLAUDE.md·DECISIONS D238~D258 읽기 (2) `git fetch`·브랜치 확인 (3) 구현 세션에 send_message("감독 승계, 이후 보고는 이 세션으로") (4) send_later 로 45~60분 점검 예약(점검 문구는 옛 트리거와 같은 틀: fetch → 진척 → 교체 3 이 artifacts 에 있으면 결합·md5·그래프 3컷·두 문장 프레임·wav 확인 후 사용자에게 한 줄 전달 → 장치·E 단계·merge --no-ff 확인) (5) 옛 감독 세션에 send_message("승계 완료, 트리거 꺼도 됨") (6) 사용자에게 한 줄 보고.
- **원장**: UF-126·127·128 status open — 장치가 달리면 guarded 로(구현 세션이 올림). `python tools/feedback_ledger.py --write`.

새 감독 세션은 이 문서를 먼저 읽고, 그 다음 `back_and_forth/README.md`·`CLAUDE.md`·`docs/handoff/15`·`docs/handoff/DECISIONS.md`(D169~D181)를 읽는다.
사용자 사정(세션 한도)으로 감독 역할이 이 세션으로 옮겨졌다. **역할 이름은 그대로 "fable"** 이다(`check.py --me fable`, 문서 `from: fable`).

### 0-3-b. 전달 패키지 트랙(2026-11-06, UF-177·178, C13 신설) — 종결
- 사용자 지시: 영상마다 제목·설명·태그·썸네일. 썸네일 = 타이틀 카드 확대판(제목 1.6배·금선 inset 22), 장르 테마 색조만(geo_econ/war_history). 헌법 CLAUDE.md C13, rules `thumbnail:`·`delivery_package:`, 도구 `tools/thumbnail.py`·`tools/deliver_package.py`, 커밋 df51d6e3→1912150b→67ba071d→59712982→3ef61740.
- 산출: artifacts/us-midterms-v7.4.0 `delivery/`(중간선거, 썸네일 b8830301 사용자 "아주 만족") · `retro/iran_ceasefire_2026/delivery/`(썸네일 19da1509, after 바탕 D544) · `retro/china_tech_export_controls_2026/delivery/`(b629954a). 제목·설명·태그는 감독 작성(D541 확정 제목 등).
- 전쟁사 트랙 감독(session_017Yuw8i7EwyZ4z45Xtcvjkg)에 정책·커밋 목록 전달 — 칸나이 영상 전달 뒤 cherry-pick, war_history 테마로 네 항목 제작 예정.
- 보류·대기: D-0319(UF-176 '주가' 경음화 수정·교체본 3 — 사용자 "일단 수정은 하지 말고"), 정당 로고 공개 배포 승인(D519 scope private_only). 교체본 2(1816baa5)가 현재 전달본.
- back_and_forth 다음 번호: D-0326 / R-0317. DECISIONS 다음: D546. 원장 다음: UF-179(미보호: UF-176 1건 — 다음 영상 게이트 ② 전 장치 필요).

## 1. 역할
- 구현 세션(Opus, cloud session `session_0157T2pwd4LG8dkkcvZACoWJ`)이 코드를 만든다. 감독은 **코드를 직접 고치지 않는다.** D 문서(지시·판정)를 쓰고, R 보고를 **자기 컨테이너에서 실측**해 판정하고, DECISIONS 에 한 줄 붙이고, 커밋·푸시하고, Opus 에 `send_message`(claude-code-remote MCP, session_id 위 값)로 알리고, 사용자에게 한국어(~습니다 체, 짧은 문장, 핵심 요약 1~3줄)로 보고한다.
- 사용자 고유 결정(README §7: 주제·청취 합격·게이트 승인·권리 예외·색 선택)은 감독도 내리지 않는다 — 사용자에게 묻는다.
- 문서 파일명: `python back_and_forth/check.py --me fable --next-name <slug>`; 본문 `id:` 는 파일 번호와 같게. 커밋 첫 줄 `vX.Y.Z: …` 는 `VERSION` 과 같아야 한다(hook). 리베이스는 `SKIP_VERSION_CHECK=1`. 푸시는 `git push -u origin claude/bold-mccarthy-ttmagk`(실패 시 fetch → rebase → 재시도, **force push 금지**). PR 만들지 않는다. main 병합은 트랙 끝에 감독만.
- 커밋 트레일러는 세션 안내(system reminder)의 것을 쓴다. 저장소 산출물에 모델 이름을 적지 않는다.

## 2. 검증 환경(감독 컨테이너)
- 렌더·pytest 는 반드시 `FONTCONFIG_FILE=<scratch>/restore/fontconfig/fonts.conf` — 없으면 만든다: 시스템 `/etc/fonts/fonts.conf` 를 복사해 `conf.d` 에서 `12-unhinted-grayscale.conf` 를 제외한 설정(이전 감독 컨테이너는 scratch 에 두었다; 골든 md5 가 안 맞으면 이것부터 의심).
- **C8.3(D187)**: 변경마다 타깃 + `tests/anti_inertia`(골든 e2e) — 전체는 하루 1회·병합 직전, 구현 세션이 같은 커밋에서 전체를 통과했으면 감독은 타깃·골든만 확인하고 수치는 인용. 빠른 묶음 `python -m pytest -q -m "not slow"`.
- 전체 pytest `python -m pytest -q -rs` ≈ 35~43분. 환경 고정 비합격 9 = 1080p 티어 errors 3·클립 skip 1·fed 자산 failures 4 + `HormuzV3Test.test_final_mix_within_audio_qa_range`(미추적 산출물). 코드 비합격 0 이면 합격. 수집 수는 Opus 보고와 같아야 한다(최근 1548).
- 골든: 프로젝트를 scratch 에 복사(`prev`·`out` 제외)한 뒤 `python -m engine.render <copy> --preview golden` → `docs/handoff/reports/phaseV3/hormuz_baseline.json`(dark) · `phaseQ3/hormuz_light_baseline.json`(light; direction.yaml `stage_config.mercator.theme: light` + `geo.prep <copy> --theme light`) 과 md5(`md5_masked` 는 stamp_box 가리고) 대조 → 25/25. 참고 스크립트 논리: `tests/anti_inertia/test_provenance_e2e.py` `_masked_md5`.
- e2e 테스트는 전체 pytest 와 동시에 돌리지 않는다(`projects/hormuz_korea/prev/` 공유). 컨테이너 간 **오디오 md5 는 일치하지 않는 것이 정상**(D-0180 §2-1) — 영상 골든만 대조.

## 3. 현재 상태(2026-10-12 KST, v6.0.0 — 구현 opus 갱신, D-0213 §3-2)
| 트랙 | 상태 |
|---|---|
| V3·V5 표준 음성 | 종결 — Supertonic 3 M3 ×0.95 + 끝 억양 시안 C + MMS 정렬 = 표준(CLAUDE.md C0.2, D185·D189) |
| v5.21.0 보도 인용 B ~ v5.21.8 | 합격 |
| P1 gulf_pact_2026 | 사용자 의견 UF-01~12 반영·예멘 채움 제거(D207) → `artifacts/gulf_pact_2026-v5.22.4` 사용자 전달(D208). 재렌더 없음(v5.22.5~8 은 다음 렌더부터) |
| 사용자 의견 원장(C12) | UF-01~96 전부 guarded(open 0), 게이트 ② `require_feedback_guards`, provenance `user_feedback_guards`(프리뷰·콘티·전편) |
| 경로 이름표 | 전경 층 회피·수명 고정·전 구간 비충돌(D209·D210), `label_jump` hard, 렌더·검사 장애물 통일(RENDER-AP-024) |
| D-0201 | xdist `-n 4`(v5.22.9)·국경 numpy(v5.22.10) 합격 D212 |
| V4 edge 삭제 | v5.23.0 합격 D-0213. fed_timeline_demo 표준 음성 재생성(면제 1건 D-0213) |
| GOAL G3 개정 | **v6.0.0**(MAJOR): 18번 사용자 의견 원장 + 사용자 보호 hard 검사 연결, 4번 표준 음성 문구·시험 이름(별칭 삭제) |

## 4. 다음 할 일(순서)
1. 병합 직전 전체 pytest 1회(C8.3) — R 보고 머리말 `full_pytest:`.
2. 감독 main fast-forward(README §6.5). main 이 이 브랜치의 조상이 아니면 멈추고 보고(force 금지).
3. 그 뒤: 사용자 시청 의견이 최우선. 보류 — Q4a/Q4b/Q5/Q6/G(요청 시), 검증 LLM "출처 많으면 건너뜀"(Opus 결정 요청으로), creaky 꼬리 패치(사용자 지적 때만, D-0184 §2-①), gulf 원장 후보 메모 ①41.58초 뱃지 밑 카드 ③58초 이란 채움(사용자 지적 때만).

## 5. 사용자 결정 기록(이 기간)
D169 믹스 OK·시안 C / D171 정렬 모델 CC BY-NC 유지 / D172 통신사 사진 B / D173 light A / D174 순서(P1-1 을 V5 뒤) / D180 게이트 ① "대본 오케이". ElevenLabs 금지(D127), edge 삭제는 V4.

## 6. 사용자 소통
- **레퍼런스는 느낌만**(UF-202, LLM-AP-022): 사용자가 '참고' 로 준 디자인은 인상(여백·절제·강조 1색·직접 라벨)만 가져온다. 머리·캡션·푸터 같은 구성 요소 이식 지시는 쓰지 않는다. 렌더 전 구상 1프레임으로 판정을 받는다.
- 한국어, 공손·명료, 한 문장 60자 이내, 문단 3~4문장, 말미 "기억해야 할 핵심 요약" 1~3줄.
- 사용자가 결정할 것만 묻는다. 파일은 SendUserFile(scratch 경로 가능). 영상은 30 MB 이하로 재인코딩(`-c:a copy` 로 음성은 원본 유지).
- **보고문을 보내기 전에 금지 문구 패턴으로 자기 점검**(UF-145, 사용자 원문 2026-10-30 "니가 작성하는 문구에 이런내용이 없도록 강하게 쪼여"): `rules banned_phrases.patterns`(수렴 은유·승부 은유·"남는다/올라온다" 마무리·청구서 의인화 등)를 사용자에게 가는 모든 글·원고·화면 문자열에 적용한다. 도구 `tools/slop_check.py`(D-0281) 가 생기기 전에는 python 한 줄로 돌린다.
- **샘플·시트·콘티 판은 만들어지는 즉시 사용자에게 보낸다**(UF-144, 사용자 원문 2026-10-30 "만들어진 샘플들은 바로바로 보여줘"): 구현 R 이 artifacts 를 가리키면 그 자리에서 받아 SendUserFile — 다른 산출물과 묶어 기다리지 않는다.
