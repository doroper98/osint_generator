<!--
tier: 3
last_synced_with: v8.0.0
ssot_for: [release-notes]
depends_on: [README.md, GOAL.md]
last_review: 2026-09-28
-->

# CHANGELOG

본 문서는 사용자(또는 후속 개발자) 관점의 릴리즈 노트입니다.
released 항목은 **append-only**입니다.

본 저장소는 [Semantic Versioning](https://semver.org/)을 따릅니다.

---

## [Unreleased]

### Added
- (Unreleased — 병합 시 v7.5.0, back_and_forth D-0290) 새 이벤트 `area` — 주(1급 행정구역) 채움. `geo.prep` admin1 `code`(ISO 3166-2) 보존, `MercatorStage.adm_rings`, 렌더러 `engine/layers/areas.draw_area`(band 알파·3단 외곽선·개표 중 빗금·항목별 delay), 규칙 `rules area`·accents `dem`·`rep`, 검사 `area`(hard 5종)·`area_dense`(warning), 데이터 파일 모델 `schemas/election_models.py`(`data/state_results.yaml`), provenance `features_used.area`, 테스트 `tests/test_area_event.py`.
- (Unreleased — back_and_forth D-0303, 사용자 의견 UF-167~169·179) 새 이벤트 `bars` — 후보별 득표율 막대(`engine/layers/bars.py`, 규칙 `rules bars`, 검사 `bars`(hard 5종)·`bars_no_camera`(warning), 데이터 `names_ko`·`parties`, provenance `features_used.bars`, 테스트 `tests/test_bars_event.py`). 주 이름 표기 모드 `rules labels.admin1_modes`(subtle 기본·prominent) + direction `stage_config.mercator.admin1_labels`. `rules area.outline` 얇게(UF-169).
- (Unreleased — back_and_forth D-0309 §1, 사용자 의견 UF-163~169·179~182 C12-2 장치) 린트 `[election-basics-missing]`·`[counting-wording]`·`[outlet-display]`(`rules script_vocab` election_markers·election_basics·counting_banned·counting_label '유력'·outlet_display), 검사 `screen_wording`·`symbol_media`(hard)·`admin1_label_missing`(warning), 규칙 상한 `labels.small_text_halo_max`·`area.outline_max_px`(넘으면 규칙 로드 오류). `screen_wording` 골든 면제 `script_vocab.wording_exempt_projects: [hormuz_korea]`(D-0312 — 2026-12-05 병합 때 qa_checks.regression_ref_checks 로 옮김). 테스트 `tests/test_feedback_guards_uf163_182.py`.
- (Unreleased — back_and_forth D-0311, 사용자 의견 UF-175) 숏 단위 지명 라벨 일정 `engine/labels_plan.py`(렌더 전 1회, `out/labels_plan.json`) — 이력 LOD·멈춘 뒤 진입·재등장 금지, `rules labels.stability`, 검사 `label_flicker`(hard)·`label_churn`(warning), provenance `features_used.label_plan`, 테스트 `tests/test_label_stability.py`.
- (Unreleased — D519) 정당 로고(dem·rep) 공용 휘장 승격, 사용자 권리 예외(private_only 범위) 기록 · `rules data.units` '석'(D524).

### Changed
- **v8.0.0 — 제작 규정을 한 쪽으로 줄였다(사용자 결정 2026-12-25, UF-931, DECISIONS D949).** 새 문서 `RULES.md` 가 영상 제작의 기준이다. 규칙 파일을 규정(`rules/video_rules.yaml`)·도구(`rules/tools.yaml`)·보관(`rules/archive.yaml`)으로 나눴다(값은 그대로, `load_rules()` 가 합친다). 새 영상의 장르는 `open` 하나이고 틀이 없다. 옛 장르 여섯은 `genres/archive/` 로 옮겼고 그 장르로 만든 영상은 전과 같이 열린다. 장르 `open` 의 자동 검사는 세 층(`rules qa_checks.tiers`: 늘 · 도구를 쓸 때 · 참고)이다. 연출·수정·검수 프롬프트의 틀 없는 판 `prompts/open_*.md`. 참고로 뺀 검사의 내용은 `docs/VIEWING_CHECKLIST.md`.
- (Unreleased — DECISIONS D948, 사용자 의견 UF-930) 기준금리 영상을 시험·시연·예제에서 뺐다 — `rules qa_checks.retired_projects`(showcase_econ·fed_policy_2026·fed_timeline_demo)는 음성·렌더 거부(`engine/retired.py`), 시험 입력은 합성(`tests/fixtures/synthetic_timeline`·`tests/fixtures/series/SYNTH_*`, `source_kind: synthetic`), `test_demo_no_rate_chart` 가 tests·prompts·engine·tools·script·workers 전체를 본다.
- (Unreleased — back_and_forth D-0310, 사용자 의견 UF-174) 문장 첫머리 '한편' 금지 문구(`banned_phrases` `'^\s*한편[\s,]'`), `script_grammar.connectives` 에서 '한편' 제거, `connective_min/max_ratio` 0.1·0.35, contrast_hint·문안 개정, `prompts/script.md` 예시 수정.
- (Unreleased — UF-169) `rules area.outline` 얇게 `[[2.4,0.05],[1.1,0.16],[0.55,0.8]]`. 마커 부제·주 이름 잉크(D526·D527).
- (Unreleased — back_and_forth D-0312, DECISIONS D534) 골든 기준선 교체 — `phaseV3/hormuz_baseline.json`·`phaseQ3/hormuz_light_baseline.json` 각 8컷(지명 라벨 상자만), 옛 기준선 `*_pre_uf175.json` 보존, `expected_deltas.uf175_label_plan`.

### Fixed
- (Unreleased) `draw_labels`·`draw_area` 가 프레임마다 `load_rules()`(YAML 재파싱 약 0.64초)를 부르던 것을 모듈 1회 로드로 — 전편 렌더 시간 단축.
- (Unreleased) bars 앵커를 세계 좌표(`anchor_world`)로 — 원시 위도 사용 오류 수정.

---

## Released 대장 (v2 개편 — append-only, 원본 `docs/handoff/TAGS_PENDING.md`)

아래 행은 Fable review pass 로 released 가 된 버전이다. released 절은 고치지 않는다(DOCS_GOVERNANCE §4). 태그 원격 푸시는 사용자가 원할 때 PC에서 한다.

| 버전 | 합격 커밋 | Phase | 판정 |
|---|---|---|---|
| v2.0.1 | 5afbdc6 | 1 골든 재현 | pass |
| v2.1.0 | 5728df3 | 2 모듈 분해·계약 | pass(태그 푸시됨) |
| v2.2.0 | c6ea757 | 3 지오 일반화 | pass(D-0020) |
| v2.3.0 | 706e982 | 4 원고·음성 | pass(D-0028) |
| v2.4.0 | e7893a8 | 5 뱃지·엔티티·권리 | pass(D-0031) |
| v2.5.0 | 205df59 | 6 패널·카드 데이터화 | pass(D-0035) |
| v2.5.5 | d8150e5 | 6.5 사진·영상·컷아웃·기사 | pass(D-0039) |
| v3.0.0 | 4bd56fd | 6.8 오케스트레이터 통합(MAJOR: manifest sv 2) | pass(D-0046) |
| v3.1.0 | ba8829e | 6.9 AI 연출가·시각 검수 | pass(D-0050) |
| v3.2.0 | 19f6c65 | 6.95 소스 인테이크 | pass(D-0055) |
| v3.3.0 | ee2fa14 | 7 카메라 자동화 보조 | pass(D-0059) |
| v3.4.0 | 182963f | 8 오디오 | pass(D-0062) |
| v3.5.0 | d668359 | 9 번들 어댑터 | pass(D-0065) |
| v3.6.0 | b1298f4 | 10 해상도·성능 | pass(D-0071) |
| v4.0.0 | 3266eaa | 11 문서·정리·G3 개정(MAJOR: G3) | pass(D-0075) |
| v4.1.0 | 5326b10 | G1 무대 추상화 | pass(D-0080) |
| v4.2.0 | 89b17ea | G2 장르 프로필·새 요소 파이프라인 | pass(D-0083) |
| v4.3.0 | 4180dbe | G3 시간축 무대·데이터 레코드·차트 정직성 검사 | pass(D-0089) |
| v4.4.0 | 08c7245 | G4 첫 비지정학 영상 | pass(D-0094) — 영상 최종 판정은 사용자 |
| v4.5.0 | 6094ce1 | G5 검증 라벨 본문 제거·엔딩 카드 한 줄 | pass(D-0100) |
| v4.6.0 | 8a39e36 | G6 배경음악 저음 보강 | 보고(R-0120) — 전편 렌더 생략(D-0103), 합격 판정 대기 |
| v4.7.0 | 4c09701 | G6.5 dmz_mine 병합·D1~D6·엔딩 카드 롤·좌표 근거 검사 | pass(D-0110) — v4.6.0 은 81a7360 으로 pass(D-0105, TAGS_PENDING) |
| v4.8.0 | 8d2e2d6 | G7 요소 크기 — 인물 배지 적응·기사 카드·글자 크기·켄 번스·청와대 휘장 | pass(D-0114) |
| v4.9.0 | e5c400b | G8 콘티 판(animatic) 루틴 | pass(D-0116) |
| v4.10.0 | 29dfa44 | G9 정비 — 지명 사전·[geo-mismatch]·브리지 stdin·귀속 표현 | pass(D-0117) |
| v4.11.0 | 7ff2976 | G10 정적 구간 검사·음악 상한 +2 dB·글자 크기 2차 표 | pass(D-0119) — 청감 판정은 사용자 |
| v5.0.0 | 87912d2 | G11 GOAL G4-21·claim_kind fact/statement | pass(D-0125) |
| v5.1.0 | 3619f2c | G12 backdrop 무대·아일랜드·축 스케일·기사 프레스 v2·발음 사전·버전 도장 | pass(D-0127) — 후속 D-0128 완료 |
| v5.2.0 | d4703d9 | G13 배경 가독·주 아일랜드 상시·보도 인용 = 기사·card-island·라벨 반전 | pass(D-0134) — 후속 겹침 카드 시안(D-0135~D-0138) |

---

## [v7.4.0] — 2026-10-18 — diesel_road_2026 v2: 지도 도로·강·수도 상시, 시점 전환 장치, 컷어웨이 급전환·단위 글꼴 검사, 굴절 항로, 점 패널, 원고 어휘·템포 린트 (UF-104~115, D-0229·D-0230)

MINOR(새 레이어·이벤트 필드·검사·롤백 명령). diesel_road_2026 v2 전편 합격(D251)·교체(D-0244, final.mp4 md5 36289c32). main 병합 D-0244 §3.

### Added
- v7.4.0(D-0229): diesel_road_2026 v2 트랙 — 지도 도로·강 레이어, 수도 상시 표기, 시점 전환 장치, 컷어웨이 급전환 검사, 단위 글꼴, 굴절 항로, 원고 어휘·템포 린트(UF-104~115).
- v7.4.0(D-0234): credits 모드 [press-attribution] 이 당사자 발언·논쟁 문장의 매체 접두("X에 따르면 Y는 … 말했다", "X는 Y가 … 말했다고 전했다", "X가 인용한 Y 자료에 따르면")도 잡는다(rules script_schema.press_relay_verbs). 귀속 표지에 "자료로는"·"집계로는" 추가.
- v7.4.0(D-0237): `orchestrator rollback --to script_draft --reason` — 게이트 ① 승인 뒤 렌더 전 단계(voice_timeline·assets·direction·preview_qa)에서 원고 사실 수정으로 되돌림. manifest `rollbacks[]`(원고 지문 포함), 게이트 집합 불변. 시험 tests/test_v740_rollback_script_draft.py.
- v7.4.0(D-0238, UF-118): 검사 `media_unused`(hard) — 프로젝트가 등재한 권리 통과 사진({pid}_ 접두 kind photo)이 연출 어디에도 없으면 실패, media_notes.yaml `drop`(mid·사유)만 예외. 골든 e2e 검사 72항목. UF-117·118 장치 기입.
- v7.4.0(D-0229 §4.3): rules data.units 에 "건"·"척"(점 패널 "몇 척 중 몇 척"). 미디어 레지스트리 diesel_road_2026 사진 3장 추가(하바롭스크 정유소 CC BY 3.0·라스라판 LNG CC BY 2.0·블라디보스토크 항 PD, 모두 자료사진, D-0239 UF-119).
- v7.4.0(D-0240): 위성 인셋 안전 영역(rules flight.inset.safe_margin_px·side_order — 고른 자리가 날짜 배지 위·자막 띠 아래로 잘리면 다음 자리) + 검사 `inset_clipped`(hard). 기사 카드 공식 사진(press) 자료사진 출처 줄(rules article_card.press_photo_credit) + 검사 `press_credit`(hard). 국기 뱃지는 카드·인용·마커에 붙을 때만(rules layout_480p.badge.flag_requires_anchor) + 검사 `badge_orphan`(warning). 골든 e2e 75항목.
- v7.4.0(D-0241·D-0242, UF-120~125): 숏 mode `drift`(등속 궤도 훑기) + 검사 `static_camera`(20초 정지·[drift-too-fast]) hard, `route_speed`(grow ≤ 45px/초) hard(골든 story_geo_exempt 면제), `sea_only_frame`(육지 비율 ≥ 0.35, 숏 allow_sea 사유 예외) hard, `unit_ton_glyph`(화면 무게 단위 ton) hard. 콘티 판 = 본 지도(막지도 FlatMercatorStage 삭제, RENDER-AP-027), 국가 폴리곤은 geo/country_polygons.py. banned_phrases 제도 주어 의인화 동사(UF-124). 골든 e2e 79항목.
- v7.4.0(D-0240 후속): 위성 인셋 기본 = rules media_beats.inset_preferred_license(Esri), 그 밖 타일은 flight.inset.fallback_reason 필수([inset-fallback-reason] load_project 오류), 연출 입력 목록에 "대체 타일" 표시. camera_suggest 가 drift 숏을 받는다.
- v7.4.0(D-0244): 검사 `badge_clipped`(hard) — 지도 뱃지 원이 안전 영역(인셋 여백·자막 띠 위·날짜 배지 상자 밖)을 벗어나거나 위 가장자리 보정(edge_nudge)에 기대 붙으면 실패. 골든 0. diesel v2 블라디보스토크 국기(133.6, 42.9)·트럼프 뱃지(48.2, 30.3) 앵커를 화면 안쪽 육지로 옮김.
- v7.4.0(D-0231 §4): 렌더 컨테이너 환경 실측 표 `docs/handoff/reports/phaseV740/environment.md`.
- v7.4.0(C12): UF-116~125 장치 기입 — 원장 125개 미보호 0.

- v7.4.0(D-0245·UF-126): 검사 `series_unused`·`panel_dropped` hard — order.yaml data.series 구조 필드·이전 승인 연출(track_v*)의 데이터 패널 누락, Direction.drops(record·사유)만 예외. diesel v1 시리즈 패널 3종 복원.
- v7.4.0(D-0246·UF-127): 발음 사전 rules tts_rules.short_key_boundary(한글 짧은 키 낱말 경계)·tensification_traps(…유+가 예외 생성), 린트 tts-tensification. TTS-AP-083.
- v7.4.0(D-0247·UF-128): dual_line 빈 달 점선 보간(rules panels.charts.dual_line.gap_policy·interpolated_style·gap_note), chart_honesty [interp-*] hard, provenance interpolated_idx.
- v7.4.0(D-0248·D-0249·UF-129): 검사 `card_over_panel` hard(rules qa_checks.card_over_panel cover_types·cover_types_on_data_panels).
- v7.4.0(D-0250·UF-130·131): 검사 `article_outlet` hard(rules qa_checks.outlet_names), rules fonts.glyph_fallback + 프리뷰·콘티 판 glyph_sweep.

### Changed
- 콘티 판 지도 = 전편과 같은 본 MercatorStage(막지도 FlatMercatorStage 삭제, D-0241 §2·UF-121).
- 골든 hormuz 는 도로·강 끔(stage_config.mercator.map_layers [], D-0231) — main 대비 25컷 중 24컷 바이트 동일, 1컷은 버전 도장만.

### Fixed
- 병합 전 전체 pytest 빠른 묶음 회귀 6건(검사 표·숏 수치 단일 경로·느린 표식·크림 고정 자료·연출 변환 스냅숏).

<!-- 이전 진행 메모: MINOR(새 레이어·이벤트 필드·검사): 진행 중 — 항목은 [Unreleased] 와 back_and_forth R 보고에 쌓는다. `[transition-bridge]` 는 장면 경계 판정(D-0230 B), v7.4.0 이전 원고는 `lint_waivers.yaml` 면제(D-0230 §3). -->

---

## [v7.3.0] — 2026-10-17 — 새 이벤트 `flight`(비행·꼬리선·착탄 링) + 원형 위성 인셋 + 보도 인용 시리즈(press_cited) (D-0206·D-0225)

MINOR(새 이벤트 타입): 사용자 요청 "어떤 국가의 대략적인 위치에서 표적으로 날아가는 애니메이션(경로 선이 뒤에 남는)" → 이벤트 `flight`(드론·미사일·전투기 아이콘 11/13/14px, 출발 발광·점선 = 개략 표현, 착탄 링 = boom 그대로). 위성 인셋(미디어 kind `inset`, **원형** — UF-103)과 라이선스 허용 목록(NASA GIBS·Sentinel, 비공개 한정 상업 타일 `scope: private_only` — D232 U1·D234), 인셋 밀도 분리(`[inset-density]`, U2), 데이터 레코드 `press_cited`(보도 인용값, 값마다 출처, 빈 달 끊기 — U4)·단위 mb/d·kb/d·dual_line 빈 달 끊기·빈 점. 골든 25컷 불변.

---

## [v7.2.0] — 2026-10-12 — 합격 BGM 「Mario Bava Sleeps In a Little Later Than He Expected To」 등록 + BGM 등록 실측 하한 검사 (UF-100, D-0222)

MINOR(새 자산·새 검사): 사용자 청취 합격곡(UF-100 "1번만 합격. 약간 박진감이 느껴지는 부분에서 점수를 줬어.")을 공용 BGM `music.zabriskie_mario_bava` 로 등록(CC BY 4.0, 작가 표기 형식·앨범 Vendaface). `audio.bgm_measure`(librosa — 템포그램 명확도·온셋 밀도·300~3000 Hz 비중, 0~360초) + 규칙 `audio.bgm_floor`, 레지스트리 available 곡이 하한 미달이면 실패. 새 영상 기본 BGM 목록 첫째 = Mario Bava. Patriarch 표기에 앨범 보강, Drone in D 사용 금지 사유(Content ID).

---

## [v7.1.0] — 2026-10-12 — 카메라 검사는 화면에 그려진 뷰를 잰다 + hard camera_bounds (UF-99, D-0220)

MINOR(새 hard 검사): 카메라 꺾임 재발(UF-99, recurs_of UF-02·UF-97)의 원인 = 렌더 `View` 의 무대 경계 클램프. 요청 궤적이 경계 밖이면 화면은 경계에 멈췄다가 이동 중간에 한 프레임 만에 출발·정지·방향 반전한다. 기존 검사는 클램프 전 요청 궤적(P.cams)만 재서 늘 통과했다. `engine.camera.screen_track`(렌더와 같은 View)로 `camera_continuity`·`camera_speed`·스케치 SK-C1 을 화면 궤적 기준으로 교체, 새 hard `camera_bounds`(요청 ≠ 화면 = 실패), 카메라 제안(`frame_points`)은 경계 안 키만. fed_timeline_demo 키를 경계 안으로. 영상 재렌더 없음(사용자 지시).

---

## [v7.0.1] — 2026-10-12 — camera_speed 줌 상한을 시간축 무대에도 (D-0218 A)

PATCH: hard `camera_speed` 의 zoom 상한(|d ln w/dt| — 무대와 무관한 화면 확대 빠르기)을 시간축 무대에도 적용. pan 상한은 지도 무대만(시간축은 중심 선형·w 로그 보간이라 축소+이동에서 화면 기준 pan 이 커진다 — 보간 변경은 골든 영향이라 별도). fed_timeline_demo 확대·축소 4.0 → 5.2초(zoom 1.64 → 1.26). 사유는 규칙 주석·UF-97 장치 칸.

---

## [v7.0.0] — 2026-10-12 — 사용자 의견 원장 게이트 경고화 + 기한 장치 (사용자 결정 D217·D218, GOAL G3 18번 개정)

MAJOR(GOAL G3 18번 변경 — C5.4): `require_feedback_guards(project)` — 장치 없는 의견이 **그 영상의 의견**이면 게이트 ② 를 막지 않고 경고 줄(UF 번호·원문)을 승인 기록에 남긴다(D217 "잠금 풀어"). **앞선(다른) 영상의 의견**이 장치 없이 다음 영상 게이트에 오면 거부(D218 "재발방지를 위한 검사는 다음번 영상에서 적용해야지 당연히" — 기한 = 다음 영상 게이트 전 장치 완성). 기록 의무(C12-1)·우회 플래그 없음은 그대로. 기한 장치 두 겹: 게이트 함수 + `test_user_feedback_guards::test_open_entries_only_latest_video`(open 은 가장 최근 의견을 받은 영상 하나의 것만). CLAUDE.md C12-2·GOAL G3 18번·docs/12·WORKFLOWS 개정.

---

## [v6.0.3] — 2026-10-12 — 제목 바탕 규칙 정리 + UF-02 재발 AP (D-0216 2단계)

PATCH: 제목 바탕 규칙(오프닝 기사 카드가 있으면 그 위에 제목, 카드는 흐리게 유지)을 문서·규칙·연출 프롬프트에. RENDER-AP(UF-02 재발 — 연속성만 재고 속도는 안 잼)·opening_establish dur 판정 기록. 의견 원장 게이트 경고화(D217·D218)는 GOAL G3 18행 변경이라 v7.0.0(MAJOR)으로 분리.

---

## [v6.0.2] — 2026-10-12 — 카메라 속도 상한·제목 바탕 검사 + gulf 오프닝 손질 (UF-97·98, D-0216 1단계)

PATCH: hard `camera_speed`(`engine.camera.speed` — 화면 폭 기준 중심 이동 속도·|d ln w/dt|, 본 엔진·스케치 공용, 제목 카드 전 오프닝은 더 낮은 상한, 규칙 `shot_grammar.camera_speed`), hard `title_backdrop`(제목 카드 직전 1초 장면 = 제목 바탕). gulf_pact_2026 오프닝: 제목을 오프닝 기사 카드 위에, 0~8.5초 카메라 이동을 7초로 늘림.

---

## [v6.0.1] — 2026-10-12 — 옛 음성 보관본 MMS 재정렬 + 정렬 출처 등록부 시험 (D-0214)

PATCH: `python -m script.tts.forced_align --realign <proj>` — 기존 음성(V4 이전 edge 보관본)은 그대로 두고 `.align.json` 만 MMS 강제 정렬로 다시 쓴다(`realigned_from` 기록, plan voice 라벨·길이 그대로). ratcliffe2026·fed_policy_2026 재정렬. 프로젝트 정렬 출처가 등록부 안인지 보는 빠른 묶음 시험(PIPELINE-AP 감사 빈틈).

---

## [v6.0.0] — 2026-10-11 — GOAL G3 개정: 사용자 의견 원장 게이트 + 표준 음성 (D-0213, MAJOR)

MAJOR(C5.4 — GOAL G3 변경): G3 합격 기준 17 → 18개. 18번 = 사용자 의견 원장(C12) — 장치 없는 의견이 있으면 게이트 ② 거부(`require_feedback_guards`), 영상마다 provenance `user_feedback_guards`, 이번 트랙에서 hard 가 된 사용자 보호 검사(card_exposure·camera_continuity·camera_per_sentence·route_label_cross·route_label_overlap·label_jump·quote_in_script·route_missing·route_missing_other·frame_missing·frame_missing_target·article_backdrop·bgm_decision·endcard_black)를 검증 방법으로 연결. 4번 = 표준 음성(Supertonic 3 + MMS 강제 정렬, C0.2) 문구·시험 이름, 옛 별칭 시험 삭제.

### v5.21.0 ~ v5.23.0 묶음 요약(이 판까지 main 병합 전)
- 보도 인용(B) 사진·국소 대비 보정·타이틀 폭 맞춤·provenance 보강(v5.21.0~v5.21.8).
- 사용자 의견 UF-01~12(gulf_pact_2026 본영상) 반영과 hard 검사: 카메라 이동 5차 이징·연속성, 카드 완전 노출, 경로 이름표 자리·대비, 기사 카드 무대 통일, 인용 ⊂ 원고, 이동·공격 문장 경로·화면 밖 지명, 이벤트 claims(v5.21.9~v5.21.15).
- 사용자 의견 원장 UF-01~96·게이트 ② 차단·소급 open 0(v5.22.0~v5.22.4), 전편 provenance 원장 결과(v5.22.5), 경로 이름표 전경 층·수명 고정·전 구간 비충돌(v5.22.6~v5.22.8), 빠른 묶음 병렬·국경 numpy(v5.22.9~v5.22.10).
- V4 edge-tts 경로 삭제·미추적 산출물 의존 시험 정리·fed_timeline_demo 표준 음성(v5.23.0).

---

## [v5.23.0] — 2026-10-11 — V4: edge-tts 경로 삭제 (D-0212)

MINOR(트랙 완료): 표준 음성(Supertonic 3 M3 ×0.95 + MMS 강제 정렬, C0.2) 확정 뒤 edge-tts 경로를 플래그가 아니라 삭제로 끝냈다(P2). `script/tts/edge.py`·`tools/edge_word_probe.py`·`config.yaml tts.edge_*`·`script.plan --tts edge`/`--edge-voice`·`requirements-engine.txt edge-tts`·`check_env` edge 항목·정렬 출처 `edge_word_boundary`·`align_gate --edge`(간격 대조)·캐시 키 `|edge|` 갈래 삭제. edge 를 쓰던 시험은 표준 음성 경로로 바꿈(align_gate 픽스처 10문장 = hormuz 표준 음성 캐시). 재유입 방지 `tests/anti_inertia/test_no_edge_tts.py`. 현행 문서 안내 정리(reference_code 보관). 골든 dark·light 25/25 무변화.
PATCH(같은 판, D-0212 §3): 미추적 프로젝트 산출물에 기대던 빠른 묶음 시험 정리 — geo_prep 테마 시험 임시 프로젝트, 미디어 계획 시험 plan 픽스처(`tests/fixtures/plans/hormuz_korea.plan.json`). 미추적 파일을 모두 치운 상태에서 빠른 묶음 1540 passed.

---

## [v5.22.10] — 2026-10-11 — 국경 경로 일괄 생성(numpy) (D-0201 결정 2)

PATCH: `path_rings`·`path_lines` 가 고리 상자를 미리 묶어(목록마다 한 번) 보이는 고리를 한꺼번에 고르고 한 번에 화면 좌표로 바꾼다. cairo 에 넘기는 점·순서·닫힘은 종전과 같다(경로 비교 76,638건 동일, 골든 dark·light 25/25 바이트 동일). 프레임 시간 hormuz(dark) −10%, gulf(light) −9%.

---

## [v5.22.9] — 2026-10-11 — 빠른 묶음 병렬(pytest-xdist) (D-0201 결정 1)

PATCH: 개발 의존성 `pytest-xdist>=3.5`, 빠른 묶음 `python -m pytest -q -m "not slow" -n 4`. 느린 묶음·골든 e2e 는 직렬 그대로. 결정성 3회 연속 1539 passed(2분 49~54초, 직렬 CPU 합 약 10분 36초), 비-slow 테스트의 저장소 파일 쓰기 0(실측).

---

## [v5.22.8] — 2026-10-11 — 경로 이름표 자리: 수명 전체 비충돌 후보 (D210)

PATCH: `route_label_slots` 가 이름표 수명 전체를 `qa_checks.label_slot_sample_sec`(0.25초) 간격으로 훑어 모든 표본에서 안 겹치는 후보를 고른다. 없을 때만 겹침이 가장 적은 후보로 고정하고 겹치는 구간을 그 자리에서 흐린다(`slot_fade`, 0.25초 램프). 붙잡기 렌더는 배경을 그리지 않는다. 골든 dark·light 바이트 동일, gulf 29.73초 겹침 해소.

---

## [v5.22.7] — 2026-10-11 — 경로 이름표 수명 중 이동 금지 (D209)

PATCH: 경로 이름표 자리는 나타나는 순간(그 순간 이미 있는 장애물만 피해서) 정하고 수명 내내 같은 후보로 고정(`route_label_slots`, 렌더·검사 공용). 나중에 나타나는 전경 층(인용·카드)에 가리면 그 자리에서 흐린다. 검사 `label_jump` hard(규칙 `qa_checks.label_jump_px`). label_collision 의 전경↔이름표 대조(v5.22.6)는 흐림으로 대체.

---

## [v5.22.6] — 2026-10-11 — 전경 층(인용·카드) 상자를 경로 이름표 장애물에 (D208 후속)

PATCH: 인용(초상·국기 뱃지 ~ 매체 줄)·카드·게시물·도형·겹침 카드 상자를 경로 이름표 자리 고르기 장애물에 넣는다(렌더·`route_label_overlap` 공용 `label_obstacles`), `label_collision` 은 전경 상자 ↔ 경로·봉쇄선 이름표도 대조. 기사 카드는 화면 전체 덮개라 제외. gulf 240~245초 관찰(국기 뱃지가 이름표 끝을 덮음) 원인 수정 — 이번 영상은 재렌더하지 않음(감독 판단).

---

## [v5.22.5] — 2026-10-11 — 전편 provenance 에 프리뷰 검사·사용자 의견 장치 결과 옮겨 적기 (D208)

PATCH: mux 가 `prev/provenance.json` 의 `checks`·`user_feedback_guards` 를 `out/provenance.json` 에 옮겨 적는다(출처·연출 지문 일치 여부 함께, P5). 프리뷰가 연출 지문(`preview.direction_sha1`)을 남긴다.

---

## [v5.22.4] — 2026-10-11 — 원장 소급 open 11건 닫기 (D-0205 §3)

PATCH: 발음 사전(LB.ua·군사분계선) + 시험, 차트 세로축 눈금 글자 중복 = 렌더 전 오류, 문장마다 카메라 이동 검사(camera_per_sentence hard), 게이트 ② 공용 자산 점검(require_asset_library), route_missing 동사에 '고립', 원장 장치 종류 `doc`(프로세스 항목 — 문서 문구 존재를 테스트가 확인) + 표준 음성 값 시험(C0.2). 원장 open 0.

---

## [v5.22.3] — 2026-10-11 — 엔딩 카드 뒤 검정 유지 검사 (UF-35, D-0205 §3)

PATCH: 사용자 지적(dmz U15 "엔딩 카드가 사라질 때 지도가 다시 보인다")의 장치가 규칙 키(hold_black_after)뿐이었다. 엔딩 카드 퇴장 구간~영상 끝 프레임을 실제로 그려 평균 밝기가 `layout_480p.end_card.after_max_luma` 를 넘으면 `endcard_black` hard.

---

## [v5.22.2] — 2026-10-11 — 음악 없음은 결정 기록이 있어야만 (UF-16·30·93, D-0205 §3)

PATCH: 배경음악 누락이 세 번 되풀이됐다(SK하이닉스·dmz·gulf). 연출 `sound.bgm` 이 비면(null·없음) `sound.no_music_decision`(결정 번호)이 있어야 한다 — 없으면 검사 `bgm_decision` hard. provenance `music` 에 곡 id 또는 결정 번호.

---

## [v5.22.1] — 2026-10-11 — route_missing·frame_missing hard + 국기 뱃지 = 그 나라 표시 (D-0205 §2)

PATCH: 사용자가 같은 종류(아덴·KKIA·예멘 화면 밖)를 이미 지적했으므로 `route_missing`·`frame_missing` 을 hard 로(경고 등급 폐지). 문장이 부르는 나라가 화면 밖이어도 그 나라 국기 뱃지가 문장 구간에 보이면 표시로 인정. hormuz 골든 연출은 사용자 합격본이라 `story_geo_exempt`(골든 프로젝트만, 테스트 강제). gulf: 메카 궤적(사우디 주장)·이란 '부인' 뱃지.

---

## [v5.22.0] — 2026-10-11 — 사용자 의견 원장(rules/user_feedback.yaml) + 재발 방지 장치 강제 게이트 (D-0200)

MINOR(새 Review Gate): 사용자 지시 "내가 코멘트 한 사항들은 모두 기록되고 재발이 되면 안돼". 기계 판독 원장 `rules/user_feedback.yaml`(UF 번호·원문·장치·상태)이 정본, `docs/handoff/USER_FEEDBACK_LEDGER.md` 표는 생성물. 장치(checks id·테스트·규칙 키·코드)가 실제로 있는지 테스트가 강제하고, 장치 없는(open) 의견이 있으면 `approve --gate preview_approval` 거부. provenance `user_feedback_guards`. CLAUDE.md C12. 과거 의견 소급(UF-13~).

---

## [v5.21.15] — 2026-10-11 — 화면에만 나오는 사실의 출처: 이벤트 `claims` (D-0196)

PATCH: 원고(내레이션)를 바꾸지 않고 화면에 사실(전황 지명·날짜·주장)을 더할 때 그 근거 claim 을 이벤트 `claims` 로 단다. 그 claim 의 소스가 엔딩 '보도 · 자료'·설명란 원문 링크에 들어간다(종전엔 원고 문장 claim 만). 없는 claim id = 렌더 전 오류.

---

## [v5.21.14] — 2026-10-11 — 이동·공격 문장의 경로 누락·화면 밖 지명 검사 (D-0195·D-0197·D-0199)

PATCH: 사용자 "아덴에 보냈다는데 사우디 방면 선만 보여 오해", "미사일 궤적 선이 없다", "예멘이 화면 밖". 이동·공격 동사(규칙 키)와 그 문장이 부르는 마커가 함께 있는데 그 마커에 닿는 경로가 문장 구간에 없으면 `route_missing` warning, 다른 경로만 보이면 `route_missing_other` hard. 문장이 부르는 나라·마커가 문장 구간 내내 화면 밖이면 `frame_missing` warning, 이동·공격 대상이면 `frame_missing_target` hard. 필드 표 description·연출 문법.

---

## [v5.21.13] — 2026-10-11 — 인용 문구 ⊂ 그 문장 화면 원고 hard (D-0194)

PATCH: 사용자 "나레이션과 화면의 따옴표 간의 내용 불일치". 인용(quote) `text` 는 인용이 걸린 문장들의 화면 원고 안에 그대로 있어야 한다(공백·문장부호 정규화 뒤 부분 문자열) — 검사 `quote_in_script` hard, 필드 표 description. gulf: troop_numbers_6 인용 삭제, 아시프 인용(원고에 없는 "작전 지역 주둔")은 따옴표 없는 보도 카드로.

---

## [v5.21.12] — 2026-10-11 — 기사 카드 무대 통일: 사진 없는 카드 배경 밝기 상한 + 영상 안 카드 테마 하나 (D-0193)

PATCH: 사용자 "기사 조판의 배경이 흰색 — 통일감". 프레스 사진이 없을 때 블러 무대의 평균 밝기를 `article_card.press_fallback.max_luma` 로 묶어 지도 테마와 무관하게 같은 어두운 무대로. 한 영상 안 기사 카드 테마가 둘 이상이면 검사 `article_backdrop` hard. dark 골든 기사 2장(0.066·0.070)은 상한 아래라 무변경.

---

## [v5.21.11] — 2026-10-11 — 경로 이름표 시인성: 선에서 띄운 자리·light 짙은 글자·선 교차/겹침 hard (D-0191 §1-3·D-0192·D-0199·D-0203)

PATCH: 사용자 "선 위의 글씨 시인성"(38·101·275초). 경로 이름표 자리를 렌더·검사 공용 함수로 고른다(옛 자리 우선, 선·지명·뱃지·자막과 걸리면 선에서 수직으로 띄운 후보). light 지도는 짙은 글자 + 밝은 halo + 경로 색 막대. 검사 `route_label_cross`(경로 선 ↔ 이름표·마커 글자)·`route_label_overlap` hard, 이름표 대비 required. 골든 1컷(p_0059.02) 갱신, hormuz 골든 마커 한 개만 면제(D-0203).

---

## [v5.21.10] — 2026-10-11 — 기사·인용 카드 완전 노출 최소 2.5초 hard (D-0191 §1-2, 사용자 의견)

PATCH: 사용자 "기사 화면이 나왔는데 0.5초도 안 돼서 사라진다" — gulf 첫 기사 카드(art_0001) 완전 노출 0.40초. 기사(프레스 단독·페이드 뺀 글자 불투명 구간)·인용(페이드 뺀 구간) 완전 노출 ≥ `qa_checks.card_full_exposure_min_sec`(2.5) 를 검사 `card_exposure` hard 로. 노출 구간 계산은 그리기와 같은 함수(`article_full_span`·`quote_full_span`).

---

## [v5.21.9] — 2026-10-11 — 카메라 이동 중간 꺾임 제거 + 본 엔진 카메라 연속성 검사 (D-0191 §1-1, 사용자 의견 UF-02, RENDER-AP)

PATCH: 이동 이징이 조각 3차식(easeInOutCubic)이라 이동 한가운데서 가속도가 +→− 로 뒤집혔다(사용자 "중간에 딱 꺾인다"). 가속도가 연속인 5차 smootherstep 으로(`shot_grammar.move_ease`). SK-C1(1·2차 차분) + 3차 차분(급가속 변화) 검사를 본 엔진 checks `camera_continuity` hard 로 — 값은 sketch 와 같은 `rules sketch.checks` 키.

---

## [v5.21.8] — 2026-10-11 — 검증 시간 규칙(C8.3, 사용자 결정 D187) 저장소 배선 (D-0188 §1)

PATCH: pytest `slow` 마커(`--strict-markers`), 빠른 묶음 `python -m pytest -q -m "not slow"`, 골든 단독 명령, 문서 동기화(README §6.3·WORKFLOWS·15 P12·FABLE_HANDOFF §2), 마커 누락 검사 테스트.

---

## [v5.21.7] — 2026-10-11 — media_fetch 가 보도 인용(B) 사진을 다시 받는다 · media_notes 중복 키 = 오류 (D-0189 §1, D-0190 §3-4)

PATCH: B 항목은 `photo_url` 을 저장소 UA·재시도로 받아 `source_hash` 와 대조한다(받지 못하거나 다르면 "보도 인용 — 재수집 불가" 오류, KeyError 아님). gulf B `photo_url` 을 실제로 받은 주소(`?resize=1280%2C960`)로 정정. `media_notes.yaml` 같은 문장 키 두 번 = 오류(YAML 이 조용히 덮던 것).

---

## [v5.21.6] — 2026-10-11 — 자산 단계가 프로젝트 지도 테마 자산도 만든다 (D-0190 §3-3)

PATCH: `geo.prep` 에 테마를 주지 않으면 프로젝트의 실제 테마(연출 stage_config → 장르 기본값)를 정해 기본 테마가 아니면 그 테마 자산까지 같은 해상도로 만든다. gulf(light)에서 assets_final 이 light 720p 티어를 빠뜨려 render 가 멈춘 것.

---

## [v5.21.5] — 2026-10-11 — 연출 수정 루프가 사람 손질 흔적을 잃지 않게 (D-0190 §3-2, P5)

PATCH: 수정 워커가 사람이 고친 direction.yaml 을 바탕으로 수정하면 revision 기록에 `base_human_edit: true` 를 남기고, provenance `ai_direction.origin` 은 쓰인 판의 계보에 사람 손질이 있으면 "ai+human_edit"(+ `human_edit_versions`).

---

## [v5.21.4] — 2026-10-11 — 전편 provenance 에 국소 대비 보정 기록 (D-0190 §3-1, P5)

PATCH: 보정은 렌더 청크(다른 프로세스)에서 일어나 mux provenance 가 못 봤다. 청크가 보정 목록을 남기고 render.json 이 합쳐 provenance `map_contrast_fix` 로 옮긴다.

---

## [v5.21.3] — 2026-10-11 — 타이틀 카드 제목 폭 맞춤

PATCH: 긴 제목이 화면 밖으로 잘리던 결함(gulf_pact_2026 시각 검수 hard — "걸프의 새 방패 — 파키스탄군은 왜 사우디에 있나"). 제목 폭이 `title_card.max_w_ratio` 를 넘을 때만 글자 크기를 줄인다(`title_min_size` 미만이면 오류, 조용한 잘림 금지). 맞는 제목(호르무즈)은 무변화.

---

## [v5.21.2] — 2026-10-11 — 지명 국소 대비 보정 (back_and_forth D-0186 §2-1)

PATCH: 실제 바탕 대비가 4.5 미만인 지명만 halo 를 키워 다시 그린다(전역 색·halo 무변경, D173 보존). gulf '무스카트' 4.06(light, 산지·바다 음영 위).


### Fixed
- `engine/contrast.py` — 글자 대비 측정 한 경로(검사 `measure_contrast` 글자 분기와 국소 보정이 같은 함수).
- `engine/layers/labels._fix_contrast` — 도시 지명의 실제 바탕 대비 < `qa_checks.map_contrast_text` 이면 그 글자만 `geo.themes.<테마>.map.label_contrast_fix` halo 로 다시 그림. provenance `map_contrast_fix.labels`.
- 테스트 `test_label_contrast_fix` 5.
---

## [v5.21.1] — 2026-10-11 — 연출 필드 표에 badge flag·quote text 제약 표시 (LLM-AP-018)

PATCH: gulf_pact_2026 AI 연출가가 person 뱃지 flag 누락·인용문 따옴표로 두 번 거부된 것 — 검증기 제약이 필드 표에 보이지 않았다(LLM-AP-011 과 같은 클래스).

---

## [v5.21.0] — 2026-10-11 — 통신사 사진 "보도 인용"(B) — 기사 카드 프레스 칸 전용 사용자 예외 U20261011 (사용자 결정 D172, back_and_forth D-0177)

MINOR: 새 권리 예외 범주(press_quote). 권리 통과 풀(A) 검색 기록이 0건인 문장의 기사 카드에서만, 인용 기사에 실린 통신사 사진 1장을 restricted·크레딧 3곳·공개 배포 전 재확인으로 쓴다. 호르무즈는 B 자산 없음 — 출력 변화 0.


### Added
- `schemas.emblem_models.USER_EXCEPTIONS["U20261011"] = {press_quote}`(범주 예외)·`press_exception_ok`. 미디어 레지스트리 사진 칸 `press_of`·`agency`·`photo_url`·`user_exception`·`exception`(검증: photo·restricted·press_quote·"재확인" 문구·기사 참조).
- 기사 카드: 프레스 칸이 B 사진을 받는다(그 기사에서만). source 줄 아래 "사진: <통신사> via <매체>"(`rules article_card.press_credit`). provenance `article[].press_quote`.
- 크레딧: `rights_exception` 이 미디어 B 사진도 예외로 인정(엔딩 카드 행 필수), `description_press_photos` → 설명란 "사진 출처 (보도 인용)", `rights_exceptions(..., media)` → provenance `rights.exceptions`, mux `[rights-exceptions] 공개 배포 전 재확인 n건` 경고.
- 게이트 ① 미디어 표: `media_notes.yaml sentences.<sid>.press_quote` → 사진 열 "보도 인용(B)" + 근거, `[press-quote]` 오류(검색 기록 없음·통과 후보 있음·기사 카드 후보 아님).
- `tools/article_register.py --press-photo <기사 URL> --agency …`(og:image 또는 `--file`·`--photo-url`). 연출 프롬프트 기사 카드 후보 줄에 B 사진 id.
- 테스트 `test_b_press_quote` 12.

### Changed
- 독립 사진·배경 사진 게이트가 B 사진을 거부(기사 카드 프레스 칸 전용).
---

## [v5.20.2] — 2026-10-11 — 문장 끝 억양 보정 구간의 추적기 옥타브 오류 정리·기록 f0 를 게이트 중앙값으로 (back_and_forth D-0180 §3)

PATCH: 결함 수정. 구간 끝 정의·하강량·글자 수·크로스페이드는 그대로(사용자 승인 시안 C).

---

## [v5.20.1] — 2026-10-11 — light 의미색 A 확정(사용자 결정 D173) + 글자만 대비 4.5 최소 보정 (back_and_forth D-0178)

PATCH: 사용자 결정 반영. dark 출력 바이트 무변화, light 기준선 재생성(`expected_deltas q3_light_user_a_d173`).

---

## [v5.20.0] — 2026-10-11 — 음성 트랙 V5: 문장 끝 억양 보정(끝 3글자 4반음 선형 하강, 사용자 결정 D169 시안 C) (back_and_forth D-0175)

MINOR: 새 단계(script/tts/prosody). JSON `schema_version` 그대로(1).

---

## [v5.19.1] — 2026-10-11 — 정리 2건: 지도 색 함수 `view.stage` 직접 참조·초상 맞춤 점검 예외 범위 (back_and_forth D-0173 §2 메모, Fable 지시)

PATCH: 비기능 개선. 골든 무변화.

---

## [v5.19.0] — 2026-10-11 — 영상 트랙 P1-0: 기사·사진 노출 수정 — 밀도 규칙 이관·기사 카드 후보 의무·미디어 계획 표(게이트 ①)·사진 소싱 풀 (back_and_forth D-0163 §2·D-0173 §3) — 진행 중

MINOR: Phase 완료 단위. JSON `schema_version` 그대로(1).

---

## [v5.18.0] — 2026-10-11 — 품질 트랙 Q3: 지도 테마 light·dark 두 개 정식·장르 기본값·의미색 밝기 보정·대비 검사 (back_and_forth D-0161·D-0170 §3, 사용자 결정 D154)

MINOR: Phase 완료 단위. JSON `schema_version` 그대로(1).

### Added
- 지도 테마 고르기: direction `stage_config.mercator.theme`(+ `theme_reason` 필수) → 장르 프로필 `stage.mercator.theme`(지정학 = light). 프로필에 값 없음 = 오류.
- provenance `map_theme {effective, source, declared, reason, series}`, `[map-theme-override]` warning, `rules/series_registry.yaml`(D-0171) + `[series-theme-mismatch]` hard.
- `colors.themes.light`(의미색 색상 불변·휘도 0.06, D-0172 잠정) — 지도 위 요소만(`engine.style.map_c`).
- 해안선 ↔ 국경 분리(`geo.themes.<테마>.map.coast` — 공유 변만 국경), 테마별 `border_glow`·`route_casing` 키, 콘티 판 막지도 테마(`animatic.flat_map.themes`).
- 대비 검사 `[map-contrast]`(지도 층 합성본, 필수 글자 4.5 hard·경로 선 3 warning) + provenance `map_contrast` 측정표.
- phaseQ3 light 기준선·dark|light 시트·시안 시트, 테스트 `test_q3_map_theme`(13)·`test_q3_light_e2e`.

### Changed
- 호르무즈 골든 direction 에 `theme: dark` + 사유(장르 기본 light, `[map-theme-override]` 1건 정상). dark 출력 바이트 동일.
- 장르 미선언 옛 지도 프로젝트는 다음 렌더부터 light(D-0171 §3, run_log §5 목록).

---

## [v5.17.0] — 2026-10-11 — 음성 트랙 V3: 호르무즈 Supertonic + MMS 재현·사용자 청취 (back_and_forth D-0167 §3·D-0168·D-0169) — V3 phase_report(R-0199), Fable 측 합격(D-0170), 최종 = 사용자 청취

MINOR: Phase 완료 단위. JSON `schema_version` 그대로(1).

### Added
- 원고 린트 면제 목록(D-0168, DECISIONS D162): `script/lint_waivers.py`, `projects/<pid>/lint_waivers.yaml`, `rules script_grammar.lint_waivable`.
  정확 일치만 통과·낡은 면제 = 오류·면제 불가 kind = 로드 오류·승인 뒤 규칙만. plan·린트 CLI·게이트 ① 면제 표·provenance `features.lint.waived`.
  호르무즈 면제 2건(uncertain-phrase now_3, flow-sparse) — now_3 은 다음 원고 개정 때 고친다.
- V3 도구: `tools/v3_cut_table.py`(컷 대응표·25컷 나란히 시트), `tools/click_sample.py`(앵커 클릭음 표본).
- phaseV3 기준선(25컷, 목소리 Supertonic M3 + MMS 정렬) + `expected_deltas v3_voice_supertonic_m3`. 테스트 기준선 경로 phaseV3.

### Changed
- `rules audio.bed_gain` 0.47 → 0.43(D-0169, DECISIONS D163) — Supertonic 내레이션이 같은 피크에서 RMS 0.84 dB 낮아 음악/내레이션 균형 복원(−9.00 → −9.76 dB).
- `config.yaml engine.output.profiles.720p.clip` null → [704, 396](D-0074 기준, 클립 있는 영상의 720p 렌더 가능).
- 호르무즈 plan = Supertonic M3 ×0.95(전편 292.44 → 260.66초).

---

## [v5.16.0] — 2026-10-10 — 음성 트랙 V2: Supertonic 강제 정렬(MMS_FA + uroman), at_word 정렬 없음 = 오류 (back_and_forth D-0164 §5·D-0165, D151) — V2 phase_report(R-0196), 검수 합격(D-0167)

MINOR: Phase 완료 단위. JSON `schema_version` 그대로(1).

### Added
- `script/tts/forced_align.py` — 합성 음성 ↔ 발음 텍스트 강제 정렬(MMS_FA wav2vec2 CTC + uroman, CPU). 어절 구간 → 글자 시각 로마자 길이 비례. 문장 점수(어절 점수 평균) `rules tts_rules.forced_align.min_score` 0.62 미만 = 오류(맞는 원고 93문장 최저 0.679 / 틀린 원고 93쌍 최고 0.569).
- `config.yaml tts.alignment` — 가중치 URL·sha1·스레드. `python tools/fetch_data.py mms_fa`(가중치 CC-BY-NC 4.0, 약 1.26GB, 미추적). fetch 완료 메시지가 모델 자산의 실제 저장 위치를 찍음(D-0155).
- `script/tts/align_gate.py` — 게이트(D-0165, DECISIONS D159): 참값 = 음향 발화 시작(순서·단조 대응, 대응 없음 = 실패 계상) + 문장 안 간격 일치(edge 상수 치우침 소거). 기준 `forced_align.gate` 중앙값 ≤ 60ms · p90 ≤ 120ms.
- `PlanSentence.alignment {source, score_mean, elapsed_ms}`(optional) → provenance `features.alignment`(정렬을 기록한 plan 만).
- `tests/test_v2_forced_align.py`(15) + 픽스처 10문장(`tests/fixtures/tts/align_gate`, 420KB).

### Changed
- `script.plan` — Supertonic 합성 직후 문장마다 강제 정렬 → `.align.json`(같은 발음 텍스트의 정렬은 재사용). 정렬 실패 = plan 실패.
- `engine.timebase.at_word` — 정렬 파일 없음 = `AlignmentMissingError`(사용자 결정 D151). 비율 추정은 "단어가 발음 텍스트에 없음"만.
- `rules tts_rules.alignment_sources` += `mms_forced_alignment`.
- TTS-AP-082(edge WordBoundary 는 절대 시각이 아님), `docs/handoff/03` §6.3 참값 정의.

---

## [v5.15.1] — 2026-10-10 — Q2 받는 경로 수정 (back_and_forth D-0164)

PATCH: 라이브러리 초상 받기 = `normalized` 변형 바이트 복사(재정규화 드리프트 제거), `fetch_data` 권리 상태 라이브러리 값 그대로(추정 금지), 초상 맞춤 preflight. 기준선·expected_deltas 무변경.

---

## [v5.15.0] — 2026-10-10 — 품질 트랙 Q2: 인물 뱃지·국기 물결·이재명 공식 초상 (back_and_forth D-0153 §5·D-0158·D-0159·D-0160) — Q2 phase_report(R-0193), 조건부 합격(D-0164)

MINOR: Phase 완료 단위. 사용자 결정 D148(인물 뱃지 적용). JSON `schema_version` 그대로(1).

---

## [v5.14.0] — 2026-10-10 — 품질 트랙 Q1: cascade V2(일정한 오른쪽 아래 slot·온전한 frame 가림·cascade.surface) (back_and_forth D-0153 §4·D-0157) — Q1 phase_report(R-0192), 검토 합격(D-0158)

### Changed
- `rules cascade` V2 값(slot `x0 + dx·s`·`y0 + dy·s`, 230×108, 깊이 Y 삭제), `cascade.frame`·`cascade.surface`. 뒤 카드 상자 = 앞 카드 실제 모양으로 가림(`island.draw_frame(style, occluders)`, 기본 호출 바이트 동일).

### Added
- `tools/cascade_demo.py` — 가이드 23 §6 8항목 데모 프레임.

MINOR: Phase 완료 단위. 사용자 결정 D148(cascade V2 적용). JSON `schema_version` 그대로(1).

---

## [v5.13.0] — 2026-10-10 — 품질 트랙 Q0: 기록·충돌 판정·지도 밝은 테마 시제품·유료 TTS 호출 차단 (back_and_forth D-0153) — Q0 phase_report(R-0191), 검토 합격(D-0157)

### Added
- `script/tts/elevenlabs.require_allowed()` — 유료 TTS 차단 한 곳(plan·`eleven_one`·`tools/tts_align_probe.py`).
- `rules geo.themes{default, dark, light}`(지도 테마 시안), `geo.prep --theme` → `assets/theme_<이름>/`, `stage_config.mercator.theme`. dark = v3 값 그대로(골든 무변경).

### Changed
- `colors.sea_label` → `geo.themes.<테마>.map.sea_label`(이관). 국경·행정선·지명 색 = 테마 토큰.

MINOR: Phase 완료 단위. 사용자 결정 D148(cascade V2·인물 뱃지 적용, 지도 테마는 Q0 시제품 뒤), 충돌 판정 D149. JSON `schema_version` 그대로(1).

---

## [v5.12.0] — 2026-10-10 — 스케치 S5: 탐지 주석 문구·전황 화살표 부드럽게·확정 목록 (back_and_forth D-0154, 사용자 결정 D150) — S5 phase_report(R-0190)

### Changed
- 세 미사일 spec 탐지 줄 = "탐지 거리 표현은 공개 자료를 토대로 한 추정값"(D150 #3). 전황 화살표 끝점 호 길이 보간(완성 상태 동일), `sketch.campaign.arrow.max_step_px`. `docs/handoff/22` §6 확정 목록.

MINOR: Phase 완료 단위. 스케치 계층만. JSON `schema_version` 그대로(1).

---

## [v5.11.0] — 2026-10-10 — 내레이션 음성 트랙 V0·V1: Supertonic 3 M3 ×0.95 자산·설정·백엔드 (back_and_forth D-0152) — V1 phase_report(R-0189)

MINOR: Phase 완료 단위. 사용자 결정 D146(Supertonic 3 남성 M3 × 속도 0.95, D127 edge-tts 대체, ElevenLabs 금지 유지), 설계 D147. JSON `schema_version` 그대로(1).

### Added
- `python tools/fetch_data.py supertonic` — HF `Supertone/supertonic-3`(고정 revision) 모델·M3 스타일·LICENSE 를 `assets/tts/supertonic/`(미추적)에 받고 sha1 대조.
- `config.yaml tts.supertonic`·`SupertonicConfig`(extra=forbid).
- `script/tts/supertonic.py`·`supertonic_runtime.py`(원 helper MIT 이식, 문장 시드 고정 결정성), `script.plan --tts supertonic`(기본), 캐시 소금 `|st|…`, `PlanSentence.chunks`.

### Changed
- `config tts.backend_default: supertonic`(D146, D127 edge 대체). edge 는 V4 에서 삭제.

---

## [v5.10.0] — 2026-10-10 — 스케치 스킬 트랙 S4: 스킬·문서·통합 (back_and_forth D-0147·D-0150) — 릴리즈 — main ff(D-0151, 95a0b91)

MINOR: Phase 완료 단위. 스케치 계층만(엔진·본편 무변경). JSON `schema_version` 그대로(1).

**스케치 스킬 트랙 S0~S4 요약(v5.7.0~v5.10.0, D-0140)**: 사용자 검토본 화면 스케치 두 종(미사일 발사 사건도 2D·3D 지구본 전환, 전황 작전도)을
엔진 밖 독립 패키지 `sketch/`(spec YAML + CLI, 화면 수치 = `rules sketch:`)로 옮기고, 결정적 검사 SK-H1~H6·C1·C2·R1·G1~G3·E1 과
`.claude/skills/` 두 스킬로 감쌌다. 검토본 기준 프레임은 S1 9컷·S3 7컷 픽셀 동일, S2 7컷 중 4컷 동일(3컷 = 결함 수정).
스킬 콜드 테스트는 미사일 세 사건(2023-04-13 범위 밖 판정, 2023-07-12, 2024-10-31)을 코드 수정 없이 만들었다. 정본 `docs/handoff/22`.

### Added
- `.claude/skills/{missile-event-map, campaign-front-map}/SKILL.md` 완성(D-0140 §8 ①~⑦), 콜드 테스트 회차별 문장 보강.
- `docs/handoff/22_SKETCH_TRACK.md`(계층 결정·spec 계약·검사표·출처·권리·재현·사용자 확정 대기·본편 등록 후보).
- `tests/test_sketch_integration.py`(두 프로젝트 CLI 끝까지·P6 음성·결정성·스킬 파일).
- SK-E1 엔딩 자료 상자 검사(줄 수·폭, hard, D-0150). SK-H1 시계 원천 대조(D-0149).
- 콜드 테스트 산출 `projects/missile_20230712_sketch/`·`projects/missile_20241031_sketch/`.

### Changed
- `profile.apex_label` 포맷터 경유(D-0150). hormuz 기준선 도장 가림 상자 `v99.99.99` 폭(D-0148, PIPELINE-AP-021).

### Removed
- `projects/d1_missile_sketch/CONVENTIONS.md`(→ `docs/handoff/22`, P2).

---

## [v5.9.0] — 2026-10-10 — 스케치 스킬 트랙 S3: 전황 작전도(천왕성 작전) 이식 (back_and_forth D-0145) — S3 pass(D-0147, 7b607b1)

MINOR: Phase 완료 단위. 스케치 계층만(엔진·본편 무변경). JSON `schema_version` 그대로(1).

### Added
- `sketch/common/svg_georef.py`(SVG 스타일 묶음 추출 + 눈금 2차 다항 정합, SK-G1), `python -m sketch.campaign.prep_georef`.
- `sketch/campaign/*`(spec·전선·부대 부호·화살표·포위망 레시피·장면·검사), `python -m sketch.campaign`. 검사 SK-G1~G3·H5(전 구간 '개략')·R1(참고도 권리, D139).

### Removed
- `projects/uranus_sketch/{uranus_sketch.py, prep_uranus.py, uranus.json}`(P2, `fronts.json` 이 대체). `projects/**/*.py` 0 단정.

### Changed
- SK-G1 도시 검산(D-0147 A): `checks.georef_city_deg`, spec `fronts.city_check`.

---

## [v5.8.0] — 2026-10-09 — 스케치 스킬 트랙 S2: 미사일 3D 지구본 전환 이식 (back_and_forth D-0143) — S2 pass(D-0145, f156f7b)

MINOR: Phase 완료 단위. 스케치 계층만(엔진·본편 무변경). JSON `schema_version` 그대로(1).

### Added
- `sketch/missile/globe.py`(구 곡률 전환·카메라·래스터·레이더 볼륨)·`globe_scene.py`(장면·라벨·수평선 패널), `python -m sketch.missile --globe`.
- 공통 `render.CrossfadeScene`(2D → 3D 교차 전환), SK-C1(3D) 기준점 화면 궤적(D135), SK-H6 수평선 패널 + `numbers_computed`(D136).

### Removed
- `projects/d1_missile_sketch/globe3d.py`(P2).

---

## [v5.7.0] — 2026-10-09 — 스케치 스킬 트랙 S0·S1: 미사일 2D→3D·전황 작전도 스케치를 spec 주도 패키지 `sketch/` + 스킬로 (back_and_forth D-0140) — S0 pass(D-0142, 8690ab8)·S1 pass(D-0143, 2b357d6)

MINOR: 새 독립 패키지(엔진 레지스트리 밖, D128) + 규칙 묶음 `rules sketch:`(D130). JSON `schema_version` 그대로(1). 본편·골든 출력 무변경.

### Added
- `sketch/common`(spec 계약·측지·카메라·그리기·렌더·검사 틀), CLI `python -m sketch.missile`·`python -m sketch.campaign`(S0 = 인자 계약, 이식은 S1~S3).
- `rules/video_rules.yaml sketch:` + `schemas/rules_models.SketchRules`(extra=forbid) — 값은 사용자 검토본(4d9dc65) 리터럴 그대로.
- 관성 방지 `tests/anti_inertia/test_sketch_no_literals`(글자 크기·숫자·hex 색·import 방향), `test_single_config` 검사 대상에 `sketch`.
- 스킬 초안 `.claude/skills/missile-event-map`·`campaign-front-map`(D131).
- `requirements-engine.txt` 에 svgelements(이미 쓰던 의존성 기재).

---

## [v5.6.0] — 2026-10-04 — 자막(원고) → 콘티 → 승인 후 본편 순서 강제, 제작 자산 공용 보관 (사용자 결정 2026-10-04) — 진행 중

MINOR: 게이트 ② 선행 조건 강화 + 새 도구. JSON `schema_version` 그대로(1).

### Changed
- 게이트 ① 승인 기록에 원고 지문(`shown.script_sha1`), 콘티 판 기록에 원고 지문(`animatic_run.script_sha1`). 게이트 ② 는 두 지문이 같아야 승인 — 원고 검토 없이 만든 콘티 판·승인 뒤 고친 원고로 만든 콘티 판은 통과 못 함(PIPELINE-AP-015).
- 콘티 판을 보낼 때 원고 검토 자료(게이트 ① 화면: 원고 전문·출처 표·린트)도 함께 보낸다(WORKFLOWS W0).

### Added
- `tools/asset_library.py promote|check` — 프로젝트에서 만든 초상 → `assets/library/people`(+library_manifest), 휘장 → `assets/emblems/files`(PIPELINE-AP-016). `commons_fetch emblems` 는 공용 파일이 있으면 복사(재다운로드·재가공 없음).
- 공용 자산 승격: 루카셴코·투스크·메르츠·뤼터·나우세다 초상, 나토 휘장.

### Changed (사용자 시청 지적 12건 — kaliningrad 콘티 판, 2026-10-04)
- 참조 출처 화면 표기 `rules source_note` + `engine/source_note.py` — 위키백과 등은 그 문장 동안 왼쪽 아래 작은 링크(버전 도장 크기), 내레이션 금지(린트 `reference-in-narration`).
- 약어 읽기 등재 `tts_rules.acronyms`(AFP·AP 글자 이름 / CSIS·EIA·IAEA·IEA·IMF·WHO·WTO·ICC·IISS 글자 이름 + 국문 명칭), 린트 `tts-acronym`, 합성 직전 글자 이름 띄우기.
- 발음 위험 패턴 6종 추가(TTS-AP-074·076~079·081), 발음 사전 "같은 달 → 같은달"(TTS-AP-080).
- 린트 `tense-present`(과거 날짜 문장의 현재형 종결 경고), 마무리 = 앵커 브리핑(script_grammar).
- 뱃지 카드 회피 고정 `reserved.badge_hold`(RENDER-AP-008), 검사 `label_collision` hard + 위·아래 마커 검사 상자 가운데 정렬(RENDER-AP-009).
- 린트 속도 — 발음 사전 경로·글자 이름 표 캐시(문장마다 규칙 파일 다시 읽던 것).

### Fixed (본편 720p 사용자 지적 — 2026-10-04)
- 쾨니히스베르크 연표: 월 축 타임라인 패널에 1255–1990 을 넣어 "1.1·4.9·8.1" 날짜와 굵은 띠가 나옴 → 연도 카드(precedent) 4장. 검사 `timeline_span` hard, 규칙 `panels.timeline.max_span_months: 36`(RENDER-AP-011).
- 2026년 철도 훈련 장면: 철도 구간이 프레임 밖 → 장면을 2컷(철도 북쪽 · 벨라루스 훈련장 남쪽)으로. 검사 `route_frame` hard(규칙 `route_frame.max_out: 0.25`), `label_collision` 이 경로·봉쇄선 이름표도 대조(마커는 글자 영역만). 2004년 "육상 연결" 이름표 겹침도 이 검사로 발견해 삭제(RENDER-AP-012).
- 원고 v3(사용자 지적 "독일 영유권이 갑자기 나온다"): 1255년 뒤 2문장 — 프로이센 대관식 도시·독일 동쪽 끝 대도시, 전간기 폴란드 회랑으로 떨어진 동프로이센(claim clm_0066·0067, 위키백과 원문 인용). 연표 1255·1701·1945·1990 4장, "독일, 영유권 주장 포기".
- `reopen --to script_draft` — 렌더 뒤 원고 보강도 게이트 ① 재승인 → 콘티 판 순서로(PIPELINE-AP-017). 검사 `panel_overflow` hard — 연도 카드 글자 폭(RENDER-AP-013).
- 콘티 판이 패널·카드를 실제로 그린다(숫자·문구·도식 승인 가능). 자리표시는 파일이 필요한 요소(사진·영상·초상·뱃지)만(PIPELINE-AP-018).
- 연표 패널 주석 `precedent.footnote`(사용자 요청 2026-10-05 — 최종 해결 조약 설명, 자막을 가리지 않게): 카드 아래 2줄 이하, 근거 claim 필수, 검사 `panel_overflow` 가 폭·근거·실제 자막 상자 겹침을 본다. 주석 근거가 참조 출처면 화면 출처 링크에 덧붙는다. 출처 추가 src_art_0021(위키백과 Treaty on the Final Settlement), claim clm_0068·0069.
- 기록 점검(2026-10-05): 마무리 규약을 사용자 결정("지켜봐야 하겠습니다" → "끓어오르고 있습니다", 포럼 용어 귀속, 3~4문장)으로 정정, 금지 문구 `지켜봐야…`·`귀추가 주목`(LLM-AP-016). script_grammar "결과 전에 전제"(LLM-AP-017). direction_grammar 3줄(주석·연도 카드/타임라인 구분·주제 경로 프레임). DECISIONS D120~D123, back_and_forth R-0170.
- 사용자 지적 5건(재렌더 없이 규약): 검사 `opening_establish`·`flag_territory`·`badge_over_panel` hard, `weapon_photo` warning, 규칙 `opening`·`weapon_photo`, 연출 `opening_exempt`(골든만), direction_grammar 5줄(오프닝·항로·무기 실사·국기 자리·versus 뱃지). RENDER-AP-014~017, DECISIONS D124·D125.
- 인용·기사 조판·실사 재료 공급(PIPELINE-AP-019): claims `direct_quotes`(원문 따옴표 발언, 코드 추출) → 연출 입력 "인용 후보", `tools/article_register.py`(확인된 기사 → 기사 조판 항목, kaliningrad 13건 등록), 게이트 ② `gate-view` 미디어·인용 요약(0건이어도 막지 않음 — 사용자 결정), direction `media_note`. 본편 음성 edge-tts 기록(PIPELINE-AP-020).
- 사용자 결정(2026-10-05, D127): ElevenLabs 음성 사용 금지 — `config tts.backend_default: edge`·`elevenlabs_allowed: false`, `script.plan --tts elevenlabs` 거부. WORKFLOWS W0 음성 줄 정정.

---

 — 2026-10-04 — 나토 휘장 등록(사용자 직접 지시), 칼리닌그라드·수바우키 회랑 영상 — 진행 중

PATCH: 휘장 1건 추가 + 권리 기록 선택 필드. JSON `schema_version` 그대로(1).

### Added
- 휘장 `nato` — Commons `File:Flag of NATO.svg`(Public domain, 제한 insignia). 사용자 직접 지시 2026-10-04 "nato 휘장도 제작해서" → 사용자 예외 `U20261004`(용도 한정: 나토가 주체인 문장의 식별 표시, 무가공, 크레딧). 원형 뱃지용 가운데 정사각 자르기(`tools/commons_fetch.EMBLEM_SQUARE`)만 — 가공 기록은 `EmblemRights.processing`.
- `EmblemEntry.user_exception` 패턴에 `U+날짜`(사용자 직접 지시, Fable DECISIONS 기록 대기) 허용.
- 엔티티 `nato`(나토·NATO·북대서양조약기구).

---

## [v5.5.0] — 2026-10-02 — 대본 서술 규약(엇갈린 수치·미확인 문구 금지, 접속어 흐름)·뱃지 정수리·지도 이동 경로 (사용자 결정 2026-10-02) — 진행 중

MINOR: 대본 린트 새 검사(script_grammar) + 렌더 기본값 2건 변경. JSON `schema_version` 그대로(1).

### Changed
- `rules script_grammar` 신설 — 대본 프롬프트 `{{RULES.script_grammar}}`, 린트 `disputed-claim`·`uncertain-phrase`(오류)·`flow-sparse`(오류)·`flow-overuse`(경고).
- 개정(사용자 결정 2026-10-03 "막지 말고 양측을 밝혀라"): 논쟁 주장은 양측 귀속 병기 허용 — 무귀속 단정만 `disputed-claim`. 미확인 패턴은 내레이터 문장만. 연결어 목록 확장·프롬프트 노출·단어 경계. 세 오류는 게이트 ① 전에 차단(LLM-AP-014).
- 마무리 문장 = 예언·미확인 쟁점 대신 확인된 사실의 정리(`balance_principles`·script·genre_script 프롬프트).
- `badge.head_popout: false` — 인물 정수리가 원 테두리 밖으로 나오지 않는다(RENDER-AP-006).
- `shot_grammar.move_path: fixed_point` — 줌과 이동이 함께인 카메라 이동에서 지도 방향이 중간에 틀어지지 않는다(RENDER-AP-007).
- hormuz_korea 골든 재기준선 — `reports/phaseG16/`, expected_deltas `g16_head_path`(9컷).
- LLM-AP-013 — 엇갈린 수치·미확인 문구·나열식 대본.

---

## [v5.4.0] — 2026-10-02 — 인물 발언 인용(quote)·국경선 글로우 정규 규약 승격, 통계 차트 문법 (사용자 결정 2026-10-02 "마음에 든다") — 진행 중

MINOR: 새 이벤트 타입 quote 정식 등록 + 지도 무대 렌더 기본값 변경(국경선 글로우). JSON `schema_version` 그대로(1).

### Changed
- `rules quote_center.status`·`border_glow.status` = adopted. 국경선 글로우는 지도 무대 기본(끄기 = `stage_config.mercator.border_glow: false`).
- 연출 문법 2줄: 직접 인용 = quote(맞선 인용 upper/lower, 요약에는 따옴표 금지), 가격·추이·통계 = 알맞은 차트.
- hormuz_korea 골든 재기준선(글로우) — `reports/phaseG15/`, expected_deltas `g15_border_glow`.

---

## [v5.3.1] — 2026-10-02 — valdai-2026 사용자 시청 피드백: 발음 3건(TTS-AP-071~073), 인물 발언 중앙 인용·국경선 글로우 시안(이번 영상만) — 진행 중

PATCH: 버그 수정 + 프로젝트 한정 시안(사용자 판정 뒤 규약 승격 여부 결정). JSON `schema_version` 그대로(1).

### Fixed
- 발음: "에이피통신" 앞 음절 탈락(TTS-AP-071), "모스크바타임스" 분절(TTS-AP-072), 하이픈 병렬 지명 쉼(TTS-AP-073) — 사전 6항목, `rules tts_risk.spoken_patterns`(사전 적용 뒤 합성 문자열 경고 `tts-spoken:*`).

---

## [v5.3.0] — 2026-10-02 — G14: 겹침 카드(cascade) 채택 — 사건 경과를 겹침 카드로 (back_and_forth D-0139, 사용자 결정 D116·사용자 판정 D117) — 진행 중

MINOR: Phase G14 완료 + 새 이벤트 타입 `cascade` 정식 등록(C5.4). JSON `schema_version` 그대로(1).

### Added
- 출력 프로파일 `720p`(1280×720) — `--res 720p`(geo.prep·engine.render).
- 콘티 판 provenance `animatic_run.direction_sha1`.

### Changed
- **§0**: VERSION 5.3.0, Tier 1·2 `last_synced_with` v5.3.0, v5.2.0 대장 행(d4703d9, D-0134 pass).
- 게이트 ② 승인은 현재 음성 타임라인의 콘티 판(`out/animatic_provenance.json`)이 있어야 된다(`require_animatic`, PIPELINE-AP-014). 콘티 판은 선택이 아니라 필수 단계.

---

## [v5.2.0] — 2026-09-30 — G13: 배경 사진 가독, 주 아일랜드 상시, 보도 인용 = 기사 이벤트, 카드↔아일랜드 교차 (back_and_forth D-0129, 사용자 판정 D113) — 합격(D-0134)

MINOR: 새 검사 4개(`backdrop_main_missing`·`island_label_clip` hard, `card_island`·`island_label_overlap` warning). JSON `schema_version` 그대로(1).

### Changed
- **§0**: VERSION 5.2.0, Tier 1·2 `last_synced_with` v5.2.0, v5.1.0 대장 행(3619f2c, D-0127 pass).
- **D-0132 backdrop 전용 사진 슬롯**(A): `placement.slots.backdrop_right_low` box [594, 212, 236]·`stages: [backdrop]`(슬롯 모델 새 필드 `stages` — 다른 주 무대에서 쓰면 배치 오류, P10), 연출 문법 한 줄(left 차트 아일랜드와 함께 쓰는 사진 자리), 프리뷰 예제 `stage_backdrop.yaml`. 테스트 3. 슬롯 값은 사용자 합격 값 아님.
- **D-0133 아일랜드 마커 라벨**(B): 차트 아일랜드 안 마커 라벨이 상자 가장자리 − `island.chart.label_flip_pad`(12)를 넘으면 점 반대쪽, 그래도 넘치면 클램프(`markers.island_label`, 아일랜드 마커에만). checks `island_label_clip` hard·`island_label_overlap` warning(시리즈 출처 줄 교차), provenance `island.label_clip[]`·`label_overlap[]`·`label_flip[]`, 연출 문법 한 줄. 테스트 10, hormuz 골든 25/25 = G12 기준선(`phaseG13/hormuz_label_clip.json`).

---

## [v5.1.0] — 2026-09-30 — G12: backdrop 무대·아일랜드, 시간축 축 스케일 고정, 기사 프레스 규약 v2, 발음 사전 합성 직전 적용, 엔딩 카드 버전 도장 (back_and_forth D-0121·D-0123·D-0124·D-0125, 사용자 결정 D105~D109) — 합격(D-0127)

MINOR: 새 무대(backdrop)·새 이벤트 타입·새 검사. JSON `schema_version` 그대로(1).

### Changed
- **§0**: VERSION 5.1.0, Tier 1·2 `last_synced_with` v5.1.0, v5.0.0 대장 행(87912d2, D-0125 pass).
- **§G 버전 도장**(455eafd, D-0124·D109): 엔딩 카드 오른쪽 아래 `v{VERSION}`(rules end_card.version_stamp, 렌더 시점 VERSION 파일), 롤에 고정. 골든 25_END expected_deltas `g12_version_stamp_d0124`(도장 상자 밖 변화 0, 기준선은 도장 가린 md5).
- **§D 발음 사전 합성 직전**(619b6a1, TTS-AP-067·068 구조 조치): 명시 tts 에도 사전(`script.lint.pronounce_tts`), 멱등, 캐시 키 = 치환 뒤. fed 9문장 재합성.
- **§A 시간축 축 스케일**(5e3f798, D105): `stage_timeline.axis_scale`, checks `timeline_rescale` hard, provenance `timeline.w_changes[]`, 데모 w 1400→1300(pan).
- **D-0123 backdrop 무대·아일랜드**(a4cf81a, D106·D108, D-0126 Q1~Q4 A): 무대 `backdrop`(사진 배경), 이벤트 `backdrop`·`island`, 차트 아일랜드(stage: timeline 숏 = 뷰포트 카메라, 레인 자동 맞춤), 아일랜드 공통 규칙(`rules:island`), backdrop 위 패널 = 아일랜드 상자, macro_monetary 기본 무대 backdrop, checks `backdrop_rights`·`backdrop_repeat`·`island_overlap`(hard)·`stage_choice`(warning).
- **§C 기사 프레스 규약 v2**(88a19ea, D107, D-0126 Q5·Q6 A): 옛 오른쪽·가운데 기사 카드 삭제(P2). 프레스 사진(레지스트리 photo) 1초 → 덮개 + 세리프 원문 헤드라인·번역 부제·출처 줄, 사진 없으면 블러 무대. 골든 기사 두 컷 `g12_article_d0121`.
- **보정**(65eda77·2b9ae07·c46573b): backdrop 시간축 앵커 판정 = date·lane 쌍, `[island-overlap]` 상세에 이벤트 이름·`resolve_refs` 태그 모양 허용 — 첫 fed AI 재연출에서 발견.
- **§E**(d885a7c): fed_policy AI 재연출 v9(backdrop + 차트 아일랜드 + 연준 Flickr 6장, checks hard 0·검수 hard 4) 480p 한 편, hormuz 기사 30초 클립, 시트 → artifacts/phaseG12-v5.1.0(d3dc8c6). 연준 Flickr 3장 등재(D-0126 Q5 A).

---

## [v5.0.0] — 2026-09-30 — G11: GOAL G4-21 개정 — 귀속 인용은 교차 확인이 아니다, claims `claim_kind: fact | statement` (back_and_forth D-0119, 사용자 결정 D103) — 합격(D-0125)

MAJOR: GOAL G4 변경(C5.4). JSON `schema_version` 은 그대로(1) — `claim_kind` 는 기본값 있는 optional 필드. 전편 렌더 없음(화면 영향 0, D85).

### Changed
- **§0**: VERSION 5.0.0, Tier 1·2 `last_synced_with` v5.0.0, v4.11.0 대장 행(7ff2976, D-0119 pass). **GOAL G4-21 추가**(D-0119 문안 그대로, 그 외 GOAL 본문 무변경).
- **§2 스키마**: `Claim.claim_kind`(코드 확정)·`ClaimCandidate.claim_kind`(LLM 후보) `Literal["fact","statement"] = "fact"`, `ClaimCandidate.speaker_source_ids`(optional, D-0122). docs/05.
- **§3 판정**(`orchestrator/source_verify.judge`): statement = 귀속 인용을 supports 로 세어 independent_min → corroborated(귀속만이라는 이유로 contested 승격 안 함). 단정 인용 = 근거 폐기 + drops[] + checks `asserted:`. 발언 주체 본인 공식·사용자 확인 원문(`speaker_source_ids`) = supports(checks `primary:`, D-0122 ② B). 근거 없으면 fact(checks `kind_candidate:statement`). fact 경로 무변경.
- **apply_draft drops 계약**: drops 가 있으면 파일을 쓰지 않고 ok=False(D-0122 ① A). 종전엔 파일을 쓴 뒤 StageResult 예외 — PIPELINE-AP-012.
- **§4 프롬프트** `verify_sources`: kind 정의·statement 근거 조건·예시(VerifyDraft 통과, P4).
- **§5 재판정 표** `tools/g11_rejudge.py`·`reports/phaseG11/rejudge.md`: hormuz 대상 아님(v3 이관), 랫클리프·fed_policy status 변화 0, 화면 영향 0(D85). 참고 dmz_mine: 새 프롬프트면 clm_0014 1건 corroborated.
- **§6 문서**: handoff 18 §9·docs/12 §4·docs/05. **테스트**: 1165 passed(1149 + 16), failed 0.

---

## [v4.11.0] — 2026-09-30 — G10: 정적 구간 검사 `[static-window]`·변화 사다리·느린 푸시인, 음악 상한 +2 dB, 글자 크기 2차 표 (back_and_forth D-0118, 사용자 위임 D103) — 합격(D-0119)

MINOR: 새 검사(정적 구간) 추가. 전편 렌더는 480p 두 편(hormuz·fed_policy)만(D-0103), 오디오 A/B 는 30초 클립.

### Changed
- **§0**: VERSION 4.11.0, Tier 1·2 `last_synced_with` v4.11.0, v4.10.0 대장 행(29dfa44, D-0117 pass).
- **§1 정적 구간 `[static-window]`·변화 사다리·느린 푸시인**: `rules pacing.static_window`(window_sec 45·min_changes 3·change_kinds = 레지스트리 이름 12 + camera·creep w_ratio 0.96·ladder). `engine/pacing.py` — 지도가 보이는 구간(숏 무대 mercator, 전면 카드·패널 덮개 밖)의 모든 45초 창(0.1초 격자, 닫힌 구간)에서 변화(이벤트 등장 t0·카메라 키) < 3 이면 범위 하나. checks **`static_window` warning**, provenance `pacing`(static_windows·creep). 걸린 범위에만 creep — `build_camera(creep=…)` 가 w 를 범위 길이에 걸쳐 × 0.96 선형, 범위 뒤 유지, 다음 키 이동이 흡수(드리프트와 곱함, 이동 중 없음). 연출 프롬프트 `director`·`revise_direction` 에 `{{RULES.pacing.static_window}}`(변화 사다리). 콘티 판에서도 돈다(checks_skip 밖). 골든: hormuz 지도 구간이 모두 45초 미만(패널·카드로 끊김) → 창 0, 랫클리프 창 0(45초 창 최소 변화 9) → creep 0, 25컷 기준선 바이트 동일.
- **§2 음악 상한 +2 dB(G6 청감 판정 대신 사용자 위임)**: `audio.qa.music_under_narration_db` [-15, -11] → **[-13, -9]**. `bed_bass.norm_ref` 0.7 → **0.4** = 새 범위에 0.3 dB 여유로 드는 최소값(0.1 단위 스윕 `tools/norm_ref_sweep.py` → `reports/phaseG10/norm_ref_sweep.jsonl`: 0.3 hormuz −9.26 밖, 0.4 hormuz −9.83·fed −10.57). 음악 약 +1.7 dB, 베드 저역 상승폭 5.35 무변경. post_limiter·TP·bed_bass 무변경. 원복 = 두 줄.
- **§3 글자 크기 2차 표(G7 480p 판정 대신 사용자 위임)**: `layout_480p.subtitle.size` 21 → **22**, `card.line_size` 15 → **16**. 그 밖 무변경. 2줄 자막 hormuz 15 → 17/45·fed 7 → 11/48·랫클리프 7 → 10/38·데모 0/10, 3줄 0. 카드 넘침 0(최대 폭 436px). 골든 23컷 변경(요소 영역 안 100 %, 타이틀·엔딩 무변경) → expected_deltas `g10_scale_d0118`, 기준선 `reports/phaseG10/hormuz_baseline.json`(provenance e2e 가 읽는다)·`regression_baselines.json`(랫클리프 18/20·fed 20/22·데모 10/12 변경, hard 0).
- **전편·A/B**: 480p 두 편(fed `b818566c…` I −14.07·TP −1.65·음악 −10.57, hormuz `ec33e813…` −14.06·−1.58·−9.83, 오디오 QA hard 0) + 음악 A/B 30초 4개(영상 같고 음성만 v4.10.0/v4.11.0) → artifacts/phaseG10-v4.11.0. `reports/phaseG10/run_log.md`·`audio_qa_g10.json`.
- **테스트**: 1149 passed(1133 + 16), failed 0.

---

## [v4.10.0] — 2026-09-30 — G9: 정비 — 지명 사전(`[geo-mismatch]`)·LLM 브리지 stdin·귀속 표현 "보도했" (back_and_forth D-0116) — 합격(D-0117)

MINOR: 새 검사(지명 사전 좌표 대조) 추가. 전편 렌더 없음(D-0103) — 프리뷰·checks·pytest 로만 확인.

### Changed
- **§0**: VERSION 4.10.0, Tier 1·2 `last_synced_with` v4.10.0, v4.9.0 대장 행(e5c400b, D-0116 pass).
- **작업 1 지명 사전(B-1)**: `data/gazetteer.yaml` = NE 10m populated places 중 수도 + 인구 ≥ 10만(3119, `tools/build_gazetteer.py` — 원본 URL·md5) + 수기 9(호르무즈 해협·하르그섬·아덴만·브누코보 공항·폴란드·주한 미국대사관·청와대·여의도·믈라카 해협 — 출처·허용 오차 km). `rules geo.gazetteer`. checks **`geo_mismatch` hard**(`[geo-mismatch]`) — place 키·marker label 이 사전과 맞는데 좌표가 맞은 항목 모두의 오차 밖. 사전에 없는 이름·paths·route 는 `[geo-unsourced]` warning 그대로. provenance `geo.matched[]`·`geo.mismatch[]`. hormuz·랫클리프 골든 좌표 무변경 전부 통과(hormuz unsourced 11 → 3).
- **작업 2 LLM 브리지 stdin(LLM-AP-009)**: `CLI_INVOCATION` 에서 `{prompt}` 삭제 — `claude -p`(위치 인자 없음)·`codex exec … -` 가 stdin 을 읽는다. 템플릿에 `{prompt}` 가 있으면 빌드 오류(argv 경로 삭제, P2). stdin UTF-8 고정. 140KB 프롬프트 실 subprocess 테스트.
- **테스트**: 1133 passed(1111 + 22), failed 0. WIP 커밋 두 개(31faede·e4d26f8)가 이미 푸시돼 한 의도씩 나누지 못했다(force 금지).
- **작업 3 귀속 표현 "보도했"(D84 보류분)**: `rules script_schema.attribution_markers` 한 줄 + 프롬프트 `script`·`verify_sources` 에 `{{RULES.attribution_markers}}`. 원고 린트 attribution 경고 fed_policy 8 → 0, 랫클리프 2 → 1, dmz_mine 15 → 14. claims 판정 변화 없음(handoff 18 §8).

---

## [v4.9.0] — 2026-09-30 — G8: 콘티 판(animatic) 루틴 — 러프 음성·음악·자막 + 자리표시 요소 + 막지도 (back_and_forth D-0108, 사용자 결정 D97) — 합격(D-0116)

MINOR: 사용자 지시 "초반에 아주 러프한 음성과 음악, 자막만 제대로 입히고, 화면 전환·인물·국기·휘장 등장은 텍스트로, 지도는 러프한 막지도로"(D97). `python -m engine.render <proj> --animatic` → `out/animatic.mp4`(480p, fps 24). 흐름·호흡을 게이트 ② 전에 싸게 검토한다. 전편 렌더 경로·자막·타이밍·카메라 수치는 바꾸지 않는다.

### Changed
- **§0**: VERSION 4.9.0, Tier 1·2 `last_synced_with` v4.9.0, v4.8.0 대장 행(8d2e2d6, D-0114 pass).
- **작업 1 규칙·자료**: `rules animatic` 블록(프로파일·preset·막지도 색·자리표시 상자·띠 문구·mp4 표식·checks_skip·비용 목표, 코드 상수 0) + `AnimaticRules` 스키마. 막지도 자료 `data/geo_flat/ne_110m_countries.json`(NE 110m 퍼블릭 도메인 + 크림 고리, `tools/build_flat_map.py` — D-0108 "이미 있음" 이 실측과 달라 R-0135 결정 요청, 권고 A 로 진행).
- **작업 2 렌더 `--animatic`**: 진입 `load_project(animatic=True)` 한 곳 — 480p 고정, `FlatMercatorStage`(막지도 모드, geo.yaml 티어 W 경계, 라벨 없음), `LayerSet`(전편 `FULL_LAYERS` / `ANIMATIC_LAYERS`) — `render_frame` 에 플래그 분기 없음. 자리표시는 `engine/layers/animatic.py` 하나(전편 기하 함수 재사용). 음성·음악 = 기존 `out/mix.f32`. 산출물 `out/animatic*`·`prev_animatic/`.
- **작업 3 검사·표식·거부**: checks 콘티 프로파일(`profile_skips`, skipped 기록), provenance `animatic`(전편 false·콘티 판 true + `animatic_run`), 화면 위 가운데 띠, mp4 메타데이터 표식, `engine.mux` 가 콘티 판 거부(`AnimaticDeliverError`). 권리 레지스트리 없는 환경의 엔딩 카드 license_ref 자리는 `animatic.missing_license`(전편은 RightsError 그대로).
- **작업 4 문서**: WORKFLOWS W0, handoff 11 §9·16 §7, docs/10·12·15 한 줄, 용어(ADDENDUM_03 콘티 판).
- **작업 5 테스트(ea2dee0)**: `tests/test_g8_animatic.py` 10개 — 자리표시 문구, 자산 없는 환경 렌더(파일 접근 패치), 결정성 md5, 띠, 검사 프로파일, 크림, provenance, deliver 거부. 1110 passed.
- **작업 6 실측**: fed_policy 307초 → 124.4초, hormuz 292초 → 118초(4코어, 목표 180초), hormuz md5 3회 동일, 자산 없는 폴더 111초. `reports/phaseG8/`, artifacts `phaseG8-v4.9.0`(4f66348).

---

## [v4.8.0] — 2026-09-29 — G7: 요소 크기 — 인물 배지 적응 크기·기사 카드 조판 확대·글자 크기 점검·사진 켄 번스 연속 변환·청와대 휘장 (back_and_forth D-0101·D-0104 D2(c)·D6·D-0109, 사용자 결정 D89·D98) — 합격(D-0114)

MINOR: 사용자 지시 "요소들이 너무 작다"(D89). 인물 배지는 동시에 보이는 인물 수에 따라 크기가 바뀌고, 기사 카드는 크게 조판하며, 화면 글자 크기를 전수 점검한다. 사진 켄 번스 계단(R-0119 S8)을 연속 변환으로 고치고, 청와대 휘장을 등재한다(D5 사용자 예외 D98). 골든 25컷은 바뀐다(expected_deltas 등록).

### Changed
- **§0**: VERSION 4.8.0, Tier 1·2 `last_synced_with` v4.8.0, v4.7.0 대장 행(4c09701, D-0110 pass).
- **작업 1 인물 배지 적응 크기(f9549a2)**: 같은 무대에서 보이는 인물 뱃지 수 n(t) — 한 명이면 `badge.R_person_solo` 56, 둘 이상이면 `R_person_group` [30, 34], `resize_sec` 0.6 보간. 이름표 글자 규칙화(solo 15/11·group 12/10), R 기본 리터럴 삭제. 사라지는 뱃지는 페이드 아웃 동안 자기 자신을 센다(47ef349). 실측 3컷 `reports/phaseG7/badge_solo_group.jpg`.
- **D-0111·D-0112(2dd47d1)**: 연출이 준 인물 R 은 무시(`[badge-R-ignored]` warning, provenance `badge.R_ignored`). 머리 예약 = 초상 실측 head_top(1.03~1.08R), 화면 가장자리 보정, `timeline_badge` [640, 186]. hormuz 골든 프리뷰 offscreen hard 3 → 0.
- **D2(c) 패널 장면 뱃지 자리(24bcc81)**: `placement.stage_slots.panel` → `panel_badge` 화면 고정 점 2, 패널 층 위에 그림.
- **작업 2 기사 카드 조판(1d8c4cc)**: `article_card` 수치 전부 규칙(w 440·헤드라인 18·부제 12·매체 15), 헤드라인·부제 최대 3줄 넘침 = 오류. 슬롯 `center`(무대 가운데, 아래 `center_dim`), fed_policy 기사 2건 center. `reports/phaseG7/article_before_after.jpg`.
- **D6 사진 켄 번스(aec89c5)**: 원본 해상도 표면 하나 + cairo 패턴 행렬(FILTER_GOOD) — 크기 양자화 계단(R-0119 S8) 제거, 프레임 간 차이 최대 14.6 → 0.41.
- **D-0109 청와대 휘장(91e67f1·5b9f069)**: 사용자 예외 D98(`user_exception`·`exception_scope`), 연출 문법 한 줄, 갤러리 35 → 36.
- **§3 화면 글자 크기(20bc020 리터럴 → 규칙, D-0113 A 값 적용)**: 본문 ≥ 12·메타 ≥ 9, 자막 19 → 21, 카드·미디어 캡션·패널 부제·마커 부제·경로 라벨·게시물 카드·관계선·연표·차트 글자와 연동 기하. 엔딩 카드·시간축 무대·지도 바탕 글자·모서리 날짜는 무변경. 2줄 자막 hormuz 3 → 15, fed 1 → 7, 랫클리프 5 → 7, 3줄 0. 표 = handoff 09 §9.
- **회귀**: 골든 `expected_deltas.json` `g7_scale_d0101`(24컷 변경·END 무변경, 요소 영역 안 99.24%, 밖 4컷 사유 기록, `tools/golden_delta_proof.py`, `golden_compare` 에 규칙 값 쌍 `old_rules`/`new_rules`). 랫클리프·fed_policy·데모 기준선 재등록(`reports/phaseG7/regression_baselines.json`), 갤러리 36, 모두 checks hard 0.

---

## [v4.7.0] — 2026-09-29 — G6.5: dmz_mine 브랜치 병합·결정 D1~D6 반영 (back_and_forth D-0104) — 합격(D-0110)

MINOR: 별도 세션 브랜치(`claude/vibrant-mendel-vdfhsz`, 『DMZ 지뢰 폭발』)를 병합한다. 새 요소 site_diagram, 연출 규칙(발언 주체 → 초상·기사 카드), 좌표 근거 검사 `[geo-unsourced]`, W1 체크리스트, `reopen --to direction`.

### Changed
- **§0**: VERSION 4.7.0, Tier 1·2 `last_synced_with` v4.7.0, v4.6.0 대장 행(8a39e36, R-0120 보고).
- **D2(b) 좌표 근거(D-0107)**: 검사 `boundary_as_route`(hard) — `rules geo.boundary_names`(군사분계선·MDL·국경·휴전선·NLL·북방·남방한계선·경계선 …, 부분 일치) 이름을 단 route(label·`{path:}`)·paths 키 `[boundary-as-route]`. 검사 `geo_unsourced`(warning) — 지도 무대 places·paths·인라인 좌표 marker·route 를 `[geo-unsourced]` 로 나열, provenance `geo.unsourced[]`(hormuz 11·랫클리프 7). 연출·수정 프롬프트 `direction_grammar` 두 줄(경계선 route 금지·비공개 위치 marker sub '좌표 비공개'). 지명 사전 `data/gazetteer.yaml` 과 hard 전환은 G8. checks 항목 19 → 21. 새 테스트 3.
- **norm_ref 0.7 복귀(D-0107)**: `audio.bed_bass.norm_ref` 0.8 → 0.7(D-0102 원 기준 = 음악 레벨 여유 0.3 dB 최소값). G6 에서 0.8 로 올린 이유(트루 피크)는 post_limiter(RENDER-AP-004)가 맡는다. 저역 절대 +0.8 → +1.4 dB. 리미터 뒤 실측 `reports/phaseG6_5/audio_qa_norm_ref07.json`: hormuz I −14.05·TP −1.72·음악 −11.55, fed I −14.04·TP −1.83·음악 −12.31, hard 0.

---

## [v4.6.0] — 2026-09-29 — G6: 배경음악 저음 보강·웅장한 베드 (back_and_forth D-0097, 사용자 결정 D86) — 보고 R-0120(전편 렌더 생략 D-0103)

MINOR: 오디오 처리 추가. 베드(배경음악)에 곡을 따라가는 저음 처리 세 가지(로우 셸프 EQ·서브 옥타브 층·장면 시작 스웰)를 `rules audio.bed_bass` 로 적용한다. 사용자 결정이므로 v3 합격 mix 는 바뀐다(되돌리기 = 해당 커밋 revert). `bed_gain 0.47`·`duck_depth 0.5` 불변, 무음악 경로 바이트 동일.

### Changed
- **§0**: VERSION 4.6.0, Tier 1·2 `last_synced_with` v4.6.0, v4.5.0 released 대장 행(6094ce1, D-0100).
- **작업 1 규칙**: `rules audio.bed_bass`(shelf 110 Hz +5 dB q 0.7 · sub band 55–220 Hz · out_lp 110 Hz · filter_order 4 · gain 0.35 · 포락선 attack 0.03 s·release 0.25 s·block 0.001 s · swell 2.5 s·0.35 · norm_ref 0.8), `audio.qa.bed_bass_rise_db [4, 8]`·`bed_bass_band_hz [30, 120]`·`bed_mid_band_hz [200, 2000]`. 스키마 `BedBass`·`BedShelf`·`BedSub`·`BedSwell`(extra forbid). D-0097 의 절대 범위 `bed_bass_ratio_db [-6, 0]` 은 이 곡(처리 전 +11.8 dB)으로 도달할 수 없어 상승폭 판정으로 바꿨다(D-0102 1-A).
- **작업 2 믹서**: `audio/mix.py process_bed` — 로우 셸프(RBJ 쿡북 biquad) → 서브 옥타브 층(밴드패스 → 상승 영교차 2분주 → 로우패스 → × 원 대역 포락선 × gain × 장면 시작 스웰) 합산. `bed()`·`segment_bed()`(곡마다 자기 시간축) 둘 다 통과. 정규화 기준 = 처리 전 피크^(1−norm_ref) × 처리 후 피크^norm_ref(D-0102 2-C) — 1.0 이면 저역 절대 그대로·중역만 −5.7 dB, 0.8 은 저역 +0.8·중역 −4.5 dB(기존 QA hard 전부 통과 최소값 — 음악 레벨 여유 0.3 dB 는 0.7, 최종 트루 피크 여유는 0.8, `reports/phaseG6/norm_ref_sweep.jsonl`·`tp_sweep.jsonl`). 음악이 있으면 `out/bed_stats.json`(처리 전·후 저역 비율). 무음악 경로는 처리·측정 없음. bed_gain 0.47·duck 0.5 불변.
- **작업 3 QA**: `audio/qa.py` 베드 저역 비율(30–120 Hz RMS − 200–2000 Hz RMS, rfft 파워) — 상승폭 범위 밖·`bed_stats.json` 없음·샘플 수 불일치(낡은 기록) = hard. 절대 비율은 기록만.
- **작업 4 fed_policy**: `sound.bgm: music.zabriskie_patriarch`, boom 큐 `{word: {sid: decision_1, text: 올렸다고}}` v 0.5. 크레딧 "음성" → "음악 · 음성", "국기" 를 "사진 · 기사 카드 · 국기" 한 절로 합치고 열 재배치(418·420 ≤ 428, D-0102 3-A). hormuz 연출 무변경.
- **작업 5 provenance**: `audio.bed_bass`(적용 값·처리 전·후 비율·상승폭·스웰 시각·대역), `audio.qa.bed_bass_ratio_db`·`bed_bass_rise_db`. 음악 없으면 기록 없음.
- **작업 6 테스트**: `tests/test_g6_bed_bass.py` 10(규칙 리터럴 0·사용자 값 유지·백색잡음 셸프 상승·110 Hz → 55 Hz·스웰 시각·길이·첫 장면 제외·norm_ref 끝값·무음악 미처리·QA 범위 밖 hard·bed_stats 없음/낡음 hard). G5 넘침 테스트 fed_policy 기대값 415·423 → 418·420.
- **작업 7 회귀·산출물**: **전편 재렌더 생략(사용자 지시 "렌더 그만해도 돼", D-0103)** — A/B 클립·실측으로 갈음, artifacts 브랜치 없음. `reports/phaseG6/`: A/B 30초 클립 6(before 처리 끔 · A norm_ref 1.0 · C 0.8 채택 × hormuz 40–70 s·fed_policy 15–45 s), 세 판 베드 스펙트럼(`bed_spectrum.png`·`.json`), norm_ref 스윕(`norm_ref_sweep.jsonl`)·트루 피크 스윕(`tp_sweep.jsonl`), 최종 오디오 QA(`audio_qa_final.json` — mix → 2패스 loudnorm → AAC, 두 편 hard 0). hormuz 처리 끔(이득 0) mix = v3 합격본 md5 c1314fb9 바이트 동일. 골든 PNG 무변경(오디오만).
- **작업 8 문서**: handoff 10 §3.4 "v4.6.0 저음 보강"(신호 흐름·norm_ref·측정 정의·되돌리기), §1 신호 흐름 한 칸, docs/10 mix 산출물 `bed_stats.json`, DEVLOG. GOAL·CLAUDE.md 무변경.

---

## [v4.5.0] — 2026-09-29 — G5: 검증 라벨을 영상 본문에서 제거, 엔딩 카드 마지막 줄 작은 글씨로만 (back_and_forth D-0096) — Fable review pass(D-0100)

MINOR: 규칙 변경(사용자 결정 D85, CLAUDE.md C9 개정). 사실 검증 라벨(`<미검증>`·`<논쟁>` 등)을 자막·패널·카드에 그리지 않고, 엔딩 카드 맨 마지막 줄에 가장 작은 글씨 한 줄로만 적는다. 검증 상태의 기록(claims·script_labels·provenance labels·checks labels)은 그대로. 차트 정직성 태그는 유지.

### Changed
- **§0**: VERSION 4.5.0, Tier 1·2 `last_synced_with` v4.5.0, v4.4.0 released 대장 행(08c7245, D-0094).
- **작업 1 규칙**: `rules layout_480p.end_card` 에 `notice_unverified`(size 7.8 = license_size, dy 14, template "확인되지 않은 보도·논평 인용 {n}건 — 출처는 위 목록") — 스키마 `EndCardNotice`(template 에 `{n}` 필수). `script_schema.labels` 는 기록용(화면 표기 없음) 주석.
- **작업 2 렌더**: 자막 첫 줄 라벨 접두·패널 태그 줄 검증 라벨 상자·post 카드 하단 라벨을 그리지 않는다(기록 `claim_status`·소스 verification 은 그대로). 자막 줄바꿈 폭에서 라벨 폭을 빼던 계산 제거(린트와 같은 폭). 엔딩 카드 날짜 줄 아래 맨 마지막 줄에 `notice_unverified`(n = 영상 문장 중 라벨 문장 수, 0 이면 없음, `engine.fullcards.unverified_notice`). 죽은 키 삭제(P2): `layout_480p.subtitle.label_style`·`panels.prov_tag.gap_px`·`claim_color`. 시각 검수 프롬프트의 '의무 표기' 문장을 '본문에 그리지 않음 · 엔딩 카드 한 줄'로. docs/07 §6 라벨 문단. 옛 라벨 렌더 테스트 3개 교체.
- **작업 3 검사·테스트**: checks `forbidden` 에 `[label-in-body]`(프리뷰 컷에 그린 글자 중 검증 라벨 문구 0, `engine.checks.check_label_glyphs`, 항목 수 18 그대로). 원고 라벨 ↔ claims 대조(`script.labels.check_project_labels`)는 그대로. 새 테스트 12(`tests/test_g5_labels_endcard.py`): 죽은 키 0·안내 줄 가장 작은 글씨·라벨 표 기록용 유지·n 계산(게이트에서 빠진 문장 제외)·n>0 한 줄·n=0 없음·맨 마지막 줄 위치·검사 `[label-in-body]`·엔진 코드 라벨 리터럴 0·패널 태그·실프로젝트 3편(fed_policy·랫클리프 라벨 문장 자막 구간 + 엔딩 카드, hormuz n=0).
- **작업 4 회귀**: hormuz 25/25·fed_timeline_demo 12/12 무변경(라벨 문장 0). 랫클리프 20컷 중 11컷(라벨 문장 22, 안내 줄 "22건")·fed_policy 22컷 중 5컷(라벨 문장 11) 변경 — 바뀐 픽셀이 전부 자막 띠·엔딩 카드 안내 줄 안(`reports/phaseG5/label_off_diff_*.json`, G5 직전 코드 e57bec2 와 같은 자산으로 대조). 랫클리프 새 기준선 `reports/phaseG5/ratcliffe_frames.json`. 갤러리 33/34 무변경, `panel_gantt` 는 예제에 `claim_status: unverified` 가 있어 태그 줄만 바뀜. fed_policy 전편 480p·1080p 재렌더 → `artifacts/phaseG5-v4.5.0`(오디오 스트림 md5 = G4, 믹스 재계산 결과 동일).
- **작업 5 문서**: docs/06 §6·12 §2.5·§3·§4 검증 라벨 절(본문 표기 없음, 엔딩 카드 한 줄, `[label-in-body]`), handoff 03 §3·17 §4.2 "v4.5.0 변경" 주석, DEVLOG. docs/09 에는 검증 라벨 절이 없어 손대지 않았다(자막 라벨 문단은 docs/07 §6 — 작업 2). GOAL 무변경.
- **엔딩 카드 넘침(D-0098 §2·§4, D-0099 A, 3a24242)**: 크레딧 두 열의 마지막 기준선 > 하단 구분선(H−44) − `end_card.bottom_margin`(새 키 8) 이면 `EndCardOverflowError`(조용한 넘침 금지), checks offscreen `[endcard-overflow]` hard(같은 함수 `fullcards.endcard_overflow`, 프리뷰는 그 컷을 건너뛰고 checks 에 남김). `credit_sections` 같은 (문구, 라이선스) 줄 한 번만(fed_policy 자료 4줄 → 3줄, 권리 대조는 그대로). fed_policy `credits.yaml` 사진·기사 카드 → "사진 · 기사 카드" 한 절, 열 재배치(왼쪽 415·오른쪽 423, 한도 428). hormuz·랫클리프·데모 무변경(hormuz 25/25). 새 테스트 6.

---

## [v4.4.0] — 2026-09-29 — Phase G4: 첫 비지정학 영상 (back_and_forth D-0090) — Fable review pass(D-0094), 영상 최종 판정은 사용자

MINOR: 새 기능(장르 프롬프트 층·series band·점도표·성명서 단어 비교)과 첫 비지정학 영상 `projects/fed_policy_2026`. 렌더 수치 변경 없음 — 지정학·데모 불변(hormuz 25/25·랫클리프 20/20·fed_timeline_demo 12/12).

### Changed
- **§0**: VERSION 4.4.0, Tier 1·2 `last_synced_with` v4.4.0, `docs/handoff/reports/phaseG4/` 시작.
- **갤러리 `event_series` 예제**: 레인 라벨을 레코드(FEDFUNDS = 연방기금 실효금리)에 맞춰 덮는다(D-0089 지적 ①, C0 정확성). 기존 골든·프로젝트 예제 무변경.

### Added
- **장르 프롬프트 층**(작업 1, 15 P3): research·script·director·revise_direction·visual_qa 템플릿 끝 `{{GENRE_BLOCK}}` ← `prompts/genre_<이름>.md` + 장르 프로필 + `rules genre_prompt`(서술 규칙·데이터 원칙·루브릭 추가 7항목·무대 문법). 기본 장르(지정학)는 추가 문단 0 — 5개 프롬프트 md5 전후 동일(`reports/phaseG4/prompt_md5.json`). 주문 `order.yaml`(`schemas/order_models.py`)이 장르의 단일 출처(`genres.load.project_genre`). 연출 입력 `{geo}` 는 시간축이면 무대 역량(레인·레코드), 원고 입력 `{series_block}`(주문 레코드). 시각 검수 `rubric[]`(장르 영상은 7항목 전부 — 워커 check_parsed), 분류 `honesty`·`wording`. provenance `genre`·`genre_declared`. 파리티 테스트가 장르 예시(시간축 연출·루브릭 판정)까지 검사.
- **금지 문구 3개 승격**(작업 1, 20 §7 — 사람 승인 = D-0090): `시장은 … 주목하고 있다`·`의 향방이 관건`·`촉각을 곤두세우` 를 `banned_phrases.patterns` 로(candidates 에서 뺌). 모든 장르에 적용되므로 `{{RULES.banned_phrases}}` 를 쓰는 지정학 프롬프트도 이 세 줄만큼 바뀐다(장르 층 자체는 바이트 동일). 기존 원고 3편 해당 0.
- **데이터**(작업 2): 레코드 `DFEDTARU`·`DFEDTARL`(연방기금 목표 범위 상·하한, FRED ← 연준 이사회, public domain, 2019-01~2026-09, transform `month_last` = 일별 → 그 달 마지막 관측) → series `style: band` + `upper_id`(두 레코드 사이 계단 띠, `rules stage_timeline.band`, 끝점 라벨 "아래–위%", 두 레코드 날짜 불일치 = 렌더 전 오류). scatter 레코드(`kind: scatter`, `columns`, `frequency: release`, `released`) `SEP_20260916`(연준 SEP 그림 2, transform `sep_dots` — 원자료 HTML 재적용 대조, `tools/fetch_sep.py`). `rules data.sources_allowed` 에 www.federalreserve.gov.
- **새 요소**(작업 3, 20 §4.1): ① `statement_diff` 단어 비교 개선 — 공통 접두·접미를 떼고 가운데만 대조, 비교 키는 문장 부호·대소문자 무시(표시는 원문). ② `dot_plot` 프리미티브 등록(`engine/primitives/dot_plot.py`, `rules primitives.dot_plot`) — scatter 레코드에서만(연출 값 없음), 열별 참가자 점·중앙값(코드 계산)·고정 문구 "참가자별 전망이며 약속이 아님"(20 §5.2)·출처·기준 시점 줄, `AXIS value`·`chart_meta`(정직성 검사 대상, 프리미티브 메타도 `engine.honesty` 가 본다). 스케치 3컷 `reports/phaseG4/dot_plot_sketch.jpg`(사용자 승인 대기). ③ 만들지 않음(yield_curve_shift — chart_wall 필요). `primitives_planned` 정리 주석: rate_step_line = series step, target_band = series band.
- **series `color_by: change`**(D-0091 ②): 레코드 값 변화로 달마다 장르 색 의미 `hike`·`cut`·`hold`(마지막 변화가 `rules stage_timeline.series.change_regime_months` 안이면 그 방향). 선·band 모두, 끝점·값 라벨도 그 달 색. 연출은 색을 적지 않는다. 기본 `fixed` = 기존 그대로(데모 12컷 시트 md5 동일).
- **시간축 글자 크기**(D-0092 B): `rules stage_timeline` lane_label 12→15·dy 17→20, grid.label_size 10→11.5, series.axis_label_size 10→11, series.source_size 10→11. 데모 기준선 재등재 `reports/phaseG4/demo_frames.json`(phaseG3 판은 그대로), 바뀐 픽셀이 라벨 영역 안에만 있음 `demo_label_diff.json`(12컷 전부 밖 0). 지정학 골든은 시간축 무대가 없어 무영향.
- **실증에서 찾은 결함·보강**(작업 4): ① 글리프 검사가 '프로젝트 글꼴 중 하나'가 아니라 **실제로 그린 글꼴**(typography.GLYPH_MISS)로 — 카드 큰 숫자 글꼴에 없는 '−'가 두부 상자로 나온 사고(hard 로 잡힘). ② 뱃지 시간축 앵커 date·lane(배치 슬롯이 시간축에서 돌려주는 값, 지도 뱃지 dict 불변). ③ statement_diff 문구 = intake 원문 연속 구절(주문 프로젝트, 렌더 전 오류). ④ 연출 입력: 주문 프로젝트는 자기 미디어만(15 P9)·원문 문서 블록·scatter 레코드 요약. ⑤ 장르 연출 문단: accent 는 팔레트 토큰(색 의미 키 아님), 요소 고르기 안내, 예시에 band·color_by·시간축 뱃지. ⑥ `rules genre_prompt.stage_grammar.timeline` 에 D-0091 ①②④⑤ 네 줄(휑한 화면·핀+근거·콜드 오픈·color_by). ⑦ macro_monetary reuse 에 person·photo. ⑧ `tools/media_fetch` 기관 공식 Flickr 경로 — 사진 페이지 license 번호를 코드가 읽어 `rules media.flickr.licenses_allowed`(8·9·10) 밖이면 받지 않는다. 미디어 레지스트리에 연준 기자회견 사진 3(Public Domain Mark)·기사 카드 2. ⑨ provenance `order`(사용자 결정 상태)·`elements`(새 요소 승인 pending).
- **시간축 자리**(D-0093): `rules placement.slots` 에 `timeline_badge`(point [780, 118])·`timeline_photo`(box [520, 150, 250]), `placement.stage_slots.timeline` — 시간축에서 뱃지·사진·클립의 지도 슬롯(map_*)·자동 슬롯은 코드가 이 자리로 바꾼다(P8, provenance `stage:<슬롯>`). 지도 무대 무변경. 시각 검수 프롬프트에 "검증 라벨은 의무 표기 — 지적 대상 아님"(`{{RULES.script_labels}}`, 워커 오판 방지).
- **D-0093 루프 보정**: `timeline_photo` box [520,150,250] → [540,196,240](카드 자리 아래 — 첫 루프에서 사진·카드 겹침 hard 가 코드 고정 자리 때문에 연출 수정으로 풀리지 않았다), `series.change_regime_months` 6 → 2(FOMC 회의 간격 — 2026 동결기가 인하 색으로 보인 검수 루브릭 5 지적).

---

## [v4.3.0] — 2026-09-29 — Phase G3: 시간축 무대·데이터 레코드·차트 정직성 검사 (back_and_forth D-0084) — Fable review pass(D-0089)

MINOR: 새 기능(TimelineStage·SeriesRecord·series 이벤트·차트 정직성 검사). 렌더 수치 변경 없음 — 지정학 불변(hormuz 25컷 md5 = `reports/phaseG1/hormuz_baseline.json`, 랫클리프 20/20).

### Changed
- **§0**: VERSION 4.3.0, Tier 1·2 `last_synced_with` v4.3.0, `docs/handoff/reports/phaseG3/` 시작(hormuz 기준선은 G1 `hormuz_baseline.json`(f8e507a) 그대로 인용).
- **View**: 무대가 `y_px_per_unit` 을 주면 세로 척도를 고정한다(D-0085 A). 지도는 옛 식 그대로(골든 25/25).
- **checks**: 14 → 18항목(정직성 4개 hard). `shots` warning 에 `[timeline_backtrack]`.
- **엔진 자산**: 지도 무대를 쓰지 않는 영상은 지형 티어·지오메트리를 읽지 않고 지도 권리를 요구하지 않는다.
- **macro_monetary 프로필**(proposed): reuse 에 series·marker. `rate_step_line` 은 series(step)가 대신한다고 주석(삭제 안 함).

### Added
- **데이터 레코드**(작업 1·2): `schemas/data_models.py:SeriesRecord`·`data/series.py`·`tools/fetch_series.py`, `rules data`. 레코드 FEDFUNDS·CPIAUCSL(FRED, public domain, 2019-01~2026-08), CPI 2025-10 은 `missing`(BLS 미발표, D-0086).
- **TimelineStage**(작업 3): `engine/stage_timeline.py`, `rules stage_timeline`, direction `stage_config`, 카메라 `{date, lane?, w}`, 핀 `marker {date, lane}`, 숏 `reason`.
- **series 이벤트**(작업 4): `engine/layers/series.py` — 레코드에서 직접, grow(카메라 누적 앞끝), 값 라벨·출처·기준 시점 줄, 빈 달 "자료 없음". 레지스트리 세 곳·갤러리 33.
- **차트 정직성 검사**(작업 5): `engine/honesty.py` — chart_honesty·series_limit_3·units_visible·as_of_visible, `rules qa_checks.chart_targets`·`series_max`, 패널 모듈 `AXIS`, dual_line `unit`, 패널 `chart` 메타(D-0087). 위반 주입 9 전부 hard.
- **원고 레코드 참조**: `sources: [series:<id>]`·린트 `series-value-mismatch`(D-0088).
- **엔딩 크레딧 `auto: series`** — 레코드 출처·라이선스 표기 원문·기준 시점.
- **실증**(작업 6): `projects/fed_timeline_demo` — 12컷 시트·전편 mp4(artifacts/phaseG3-v4.3.0).
- **테스트 75개**(pytest 956 passed, G2 881 + 75, 삭제 0).

---

## [v4.2.0] — 2026-09-29 — Phase G2: 장르 프로필과 새 요소 파이프라인 (back_and_forth D-0081) — Fable review pass(D-0083)

MINOR: 새 기능(장르 프로필·프리미티브 계약·요소 갤러리). 렌더 수치 변경 없음 — 지정학 불변(hormuz 25컷 md5 = `reports/phaseG1/hormuz_baseline.json`, 랫클리프 20/20).

### Changed
- **§0**: VERSION 4.2.0, Tier 1·2 `last_synced_with` v4.2.0, `docs/handoff/reports/phaseG2/` 시작(hormuz 기준선은 G1 `hormuz_baseline.json`(f8e507a) 그대로 인용).
- **작업 1 장르 프로필 스키마**: `schemas/genre_models.py:GenreProfile`(20 §3, extra forbid) + 로더 `genres/load.py`. 이름 규칙: 무대 ∈ `rules registries.stages`(proposed 는 `stages_planned` 도), reuse ∈ 등록 요소(event_types·panel_kinds·badge_kinds·primitives), new ∈ `registries.primitives`(proposed 는 `primitives_planned` 도, D-0082), qa_extra ∈ 결정적 검사 id(proposed 는 `qa_checks.planned` 도), 색 = hex·rgba·토큰. 파일 이름 = genre.
- **작업 2 프로필 2개**: `genres/geopolitics.yaml`(approved — v3 합격본의 현 파이프라인 선언: mercator, registries 전부, 09 §7 색 의미), `genres/macro_monetary.yaml`(proposed — 20 §3 그대로 + D-0082: `timeline_panel` → 패널 kind `timeline`, new 4개 planned, statement_diff 색 `added`·`removed`).
- **작업 3 direction genre**: 최상위 `genre`(없으면 geopolitics, provenance `genre: {name, declared}`), stage 없으면 프로필 주 무대(`engine.stage.DEFAULT_STAGE` 삭제), 있으면(숏 포함) 프로필 무대 안. 결정적 검사 `genre_elements`(hard, checks 14항목) — `genres/elements.py`(panel → kind, primitive → id, badge → badge + kind).
- **작업 4 프리미티브 계약**: `engine/primitives/__init__.py` — 모듈 계약 SCHEMA·COLOR_KEYS·draw(ctx, view, t, e, style) → 예약 영역·PREVIEW_FIXTURE, 이벤트 `{type: primitive, id}`(registries.event_types 17), 레지스트리 키 `primitive:<id>`, 카드 층 무대 무관 오버레이(슬롯 `card_right`, card_zones·card_zone_warnings 포함), 크기 `rules primitives.<id>`, 색 = 장르 color_semantics. `test_registry_complete` 확장(계약·역방향·hex/숫자 AST·planned 오류).
- **작업 5 statement_diff**: 성명서 문구 비교(20 §10) — before·after 원문에서 단어 단위 차이를 코드가 계산, 삭제 = removed 색 + 취소선, 추가 = added 색, 출처·날짜 줄 필수, 페이드 0.5초. 스케치 `tools/primitive_sketch.py` → `reports/phaseG2/statement_diff_sketch.jpg`(실제 엔진 3컷, glyph_size 0). 사용자 승인 전 — 영상 direction 미사용.
- **작업 6 요소 갤러리**: `tools/element_gallery.py` — 등록 요소 32(event 17·panel 11·badge 3·primitive 1) 전부 실제 엔진 렌더, `reports/phaseG2/gallery.jpg`·`gallery/*.png`. `prompts/examples/{events,panels,badges}` 채움(14·5·3), `tests/fixtures/preview` 와 event 파리티.
- **작업 7 회귀**: hormuz 25컷 25/25(phaseG1 기준선), 랫클리프 20컷 20/20·frames 동일(G1 합격 코드 워크트리 대비), provenance 차이 = genre·rules_hash·repo_version. `reports/phaseG2/{hormuz_after,ratcliffe_mad,genre_elements_*,asset_md5}.json`.
- **작업 8 문서**: docs/05·07·09·10·12·16·ADDENDUM_03, handoff 20 §3·§4 구현됨 주석, GOAL G3-17 검증 열에 `checks:genre_elements`.
- **작업 9**: 새 테스트 43, pytest 881 passed·xfail 0.

---

## [v4.1.0] — 2026-09-29 — Phase G1: 무대 추상화 (back_and_forth D-0076) — Fable review pass(D-0080)

MINOR: 새 기능(무대 추상화·무대 연속성 검사). 렌더 수치 변경 없음 — 합격 조건은 v3 골든 25컷 md5 동일.

### Fixed
- **국가 지오메트리 키 충돌(D-0078, PIPELINE-AP-011)**: `geo/prep_geometry.load_countries` 가 같은 `ISO_A2_EH` 키 피처를 덮어써 카자흐스탄이 바이코누르 조각만 남고 바다로 그려졌다(hormuz 는 AU 도). 같은 키 = 합집합(META 는 면적 큰 피처), 커버리지에 면적 검사 추가(`rules geo.land_fill_min_ratio` 0.5, 원본 합집합 영역 안 육지 화소 비율). hormuz 25컷 중 KZ 가 보이는 9컷만 변경(영역 밖 ±1 번짐 9px), 새 기준선 `hormuz_baseline.json`(옛 = `_prefix`). `tests/test_geo_key_collision.py` 8.
- **골든(D-0079)**: 골든 PNG 25장 무변경(`tests/test_golden_frozen.py` md5 고정). KZ 9컷은 `expected_deltas.json` `geo_kz_d0078`(묶음 항목 `cuts`, golden_compare 가 펼침), 정답 프레임 `reports/phaseG1/golden_delta/`, golden README 주석.

### Changed
- **§0**: `WORKFLOWS.md`(Tier 3, v0.3.3 판)를 현재 명령으로 다시 씀(NB29). Tier 1·2 `last_synced_with` v4.1.0. hormuz 25컷 md5 기준선 `docs/handoff/reports/phaseG1/hormuz_baseline.json`.
- **작업 1~3 무대 추상화**: `engine/stage.py` — `Stage` 프로토콜(20 §2.3 + 역변환 `from_world`), `MercatorStage`(v3 지도 코드 감싸기: `to_world(lon, lat) = (lon, ym(lat))`, `render_base` = 지형 티어 래스터 + 국경, `draw_labels` = 라벨 LOD, `lod_rules` = `MERCATOR_LOD`), 레지스트리 `rules registries.stages: [mercator]`(미등록·미구현 = `StageError`). `View(stage, cam).to_screen(x, y)` — projection.py 는 투영 수식을 모른다. 이벤트 앵커 → `attach_world`(world·world_pts·world_p0/p1), framing·camera_suggest·placement·checks·reserved·layers 는 월드 좌표와 View 만. `tests/anti_inertia/test_stage_isolation`(engine/ 에서 ym·ymv·lat_of·to_uv·옛 View API·위경도 산술·삼각 변환 0, 허용 = engine/stage.py). hormuz 25컷 md5 25/25·ratcliffe 20컷 20/20·camera_suggest JSON 동일.
- **작업 4 direction 무대 키**: 최상위 `stage`·숏 단위 `shots[].stage`(D-0077, 미등록 = 스키마 오류). 없으면 mercator + provenance `stage: {name, declared: false, shots_declared, instances}`. `StageSet` = 이름마다 인스턴스 하나. 주 무대가 아닌 숏은 렌더 오류(보조 무대 렌더는 G3). 프리뷰 예제 `tests/fixtures/preview/stage_mercator.yaml`, docs/05. `tests/test_stage_direction.py` 6.
- **작업 5 무대 연속성 검사**: `checks:stage_continuity`(hard, checks 13항목) = `engine.shots.stage_continuity` — `max_secondary`(주 1 + 보조 ≤ `rules:stage.max_secondary`)·`switch_without_dip`·`teleport`(같은 무대 먼 cut, shot_grammar.auto_transition)·`max_switches`(`rules:stage.continuity.max_switches`). hormuz·랫클리프 hard 0, 합성 실패 4·통과 1(`reports/phaseG1/stage_continuity_*.json`). GOAL G3-17 검증 열 = `checks:stage_continuity` · 테스트 2 · gate · `pending:G4`. `tests/test_stage_continuity.py` 10.
- **작업 6 회귀(합격)**: 새 기준선 25/25, 옛 지오 자산 복사 프로젝트(2233392 geo.prep)로 G1 코드 렌더 = 옛 기준선 25/25·전편 **692f228e**·1080p PNG 25/25·res_compare 0.01067/0.01808(Phase 10 과 같음, 새 자산도 같음)·랫클리프 20/20(frames.json = Phase 10 v2), camera_suggest JSON 동일(Phase 7 artifacts 와도), 렌더 시간 130.4 → 131.1초(+0.5%). `reports/phaseG1/{hormuz_after,res_compare_1080,ratcliffe_mad,camera_suggest_diff,perf}.json`. e2e 테스트에 25컷 md5 회귀.
- **작업 7 문서·provenance**: provenance `stage`(작업 4)·checks 13항목(작업 5). docs/07 §8 표·10 §2.1 무대 절·09 §1·12·16·ADDENDUM_03 13항목, handoff 05 §7 구현 메모·20 §2.3 "구현됨(v4.1.0)" 주석.
- **작업 8·9**: 새 테스트 46(G1 35 = test_stage 15·test_stage_isolation 4·test_stage_direction 6·test_stage_continuity 10, D-0078·79 11), pytest 838 passed·xfail 0. 산출물 `docs/handoff/reports/phaseG1/`(run_log·asset_md5 포함).

---

## [v4.0.0] — 2026-09-29 — Phase 11: 문서·정리·GOAL G3 개정 (back_and_forth D-0072) — Fable review pass(D-0075)

MAJOR: GOAL G3 개정은 GOAL §G3 머리말("변경 시 메이저")대로 메이저다(D64).

### Changed
- **GOAL G3 v2**(작업 1, D4·D-0005): 19 부록 C 16개 + 17번(장르 확장·무대 연속성)을 본문 표로. Phase 6.8~10 실측으로 정정 — 6(checks hard 0 + 시각 검수 루프 ≤2, 상한 뒤 게이트 ② 사람 판정 D49), 7(출력 프로파일 480p/1080p, D-0067), 12(미디어 밀도 = `rules media.density`, D38), 13(음악 = `rules audio.qa.music_under_narration_db` v3 합격본 기준, D57). 항목마다 "검증 방법" 열(테스트 id·checks 항목·게이트·예정). 옛 34개는 `G3-legacy [legacy v1 — deprecated v4.0.0]` 절로 접어 보존(DOCS_GOVERNANCE §6.4). CLAUDE.md C0(07·08·09·10 재작성 문구)·C5.4(MAJOR 트리거에 G3).
- `tests/test_goal_g3.py`(작업 2): G3 표 17행, 검증 방법 열의 테스트 id(`def` 존재)·checks 항목(`engine.checks.HARD ∪ WARN`)·게이트(ProjectState, 2개)·예정(1개) 대조, legacy 34개 보존, `rules:`/`config:` 인용 키 존재(`tests/_doc_keys.py`).
- `tests/test_docs_sync.py`(작업 8): Tier 1·2 문서(루트·`docs/` 머리말 tier 1|2, DOCS_GOVERNANCE 표 포함) ① `last_synced_with` = VERSION ② 인용 `rules:`/`config:` 키 실재 + 07~10 키 인용 ≥ 5 ③ Tier 2 `[deprecated` 배너 0 ④ 상대 링크 실재·삭제 경로(레거시 모듈 이름 = test_no_legacy_imports 목록, 삭제 문서·`tts_backends`·`agents/`) 살아 있는 참조 0. `reports/phase11/docs_sync.json`.

### Data
- **NB24 라이브러리 인물 국기**(작업 11): `library_manifest` source 문구가 국가 직함·국가 기관을 적은 3명만 `assets/entities.yaml` 에 국기 등재 — 시진핑 cn(중화인민공화국 주석), 파월 us(연준 의장 공식 초상), 워시 us(연준 공식 초상). 근거 없는 17명은 비움(촬영 기관·행사명은 근거로 치지 않음). 목록·근거 `reports/phase11/nb24_flags.json`.
- **NB21 시각 검수 `fix.event_ref` 누락**(작업 11): `prompts/visual_qa.md` 에 fix 를 쓰면 `event_ref`·`suggest` 둘 다 필수, 대상 불명이면 컷 이름, 제안 없으면 fix 생략을 명시(P11 — 사람 승인 문구 개정만). `tests/test_phase11_nb21.py` 5(스키마 필수 필드 ↔ 프롬프트 파리티). LLM-AP-008.
- **NB28 1080p 클립**(작업 11, D-0074 A): `Assets.load_clip` — 기본 프로파일은 그대로 `{file}_480.npy`, 그 밖은 `media/res_<프로파일>/{file}.npy`, 없으면 AssetError(폴백 없음). config `engine.output.profiles.1080p.clip [1024, 576]`(`OutputProfile.clip`, 16:9 검증). `tools/media_fetch.py --res 1080p`(영상만, 같은 segment·fps). hormuz 원본 webm(1920×1080, source_hash 일치)에서 추출, 재실행 md5 동일·같은 코드 480 재추출 = 기존 npy 바이트 동일. 1080p 프리뷰 checks hard 0·**media_upscaled 2 → 0**, 480p 25컷 md5 = 기준선·전편 video_noaudio md5 `692f228e` 동일. test_phase11_nb28 7, `reports/phase11/nb28_media.json`·컷 3장. npy 는 artifacts 에 넣지 않음(재현 명령).
- **docs/07 영상 스타일 재작성**(작업 3): 쇼츠 콜라주 구판(v0.45.1) → handoff 05·06·08·09·14·17 과 `rules/video_rules.yaml` 을 가리키는 안내도. 수치는 `rules:키` 로만(값 복사 0). 화면 구성·카메라·패널·카드·뱃지·미디어·타이포·검증 라벨(`<미검증>`·`<논쟁>`)·되돌리면 안 되는 것(C0)·checks 12항목 표. 폐기 배너 제거.
- **docs/08 오디오·TTS 재작성**(작업 4): handoff 03·10, `rules audio`·`tts_rules`·`tts_risk`, `config tts`, BGM 레지스트리, 2패스 loudnorm, 오디오 QA(D57), 발음 규칙·TTS-AP, edge/ElevenLabs 정렬·캐시·트림. handoff 13 §Phase 8 음악 수치 문구에 D57 동기화 주석(D-0061).
- **docs/09 지도·지오 재작성**(작업 5): handoff 04·05·06, 투영, `geo.prep`(`--res`), 티어·ppd·land-miss(D29), 해상도 = 렌더 진입 장치 변환 한 곳(D60), 라벨 LOD(`rules labels`)·가린 라벨(D61), 프레이밍 `context_w_min`(D54). handoff 09 §2 'px() 로 감싸기' 문구에 D60 정정 주석.
- **docs/10 렌더 파이프라인 재작성**(작업 6): Remotion 3모드 구판 → 엔진 CLI 단계표(StageResult), 레이어 순서, 두 게이트, 출력 프로파일·장치 변환, 청크 병렬·실측 위치(perf.json), provenance, 인코딩.
- GOAL G3-2·G1 표: 게이트 기록 위치를 실측으로 정정 — `approval_log.json`(부록 C 초안) → `project_manifest.json gate_decisions`(v3.0.0 `GateDecision`). 따로 쓰는 `approval_log.json` 은 없다.
- **docs/12·03·05 동기화**(작업 7): 12 = 사람 게이트 2개(`gate_decisions`)·checks 12항목·시각 검수 루프·게이트 ② 판정(D49)·Phase 10 검사(card-over·label_hidden·glyph_size·media_upscaled)·QAVerdict/Revision·검증 라벨·오디오 QA 위치. 03 = 역할 경계(P8)·실측 LLM 워커 8종 표(CaptureRead·VerifySources·Research·Script·Director·VisualQA·ReviseDirection·IntakePlanner), v1 계획 워커 표 제거. 05 = 산출물 인덱스 실측, 번들 모델 fail-closed(forbid), 삭제 모델(RenderProps·AudioManifest·SceneManifest·RemotionJob·DesignSheet) 이력 한 줄, §9 출력 프로파일, §10 번들 어댑터 산출물.

### Removed
- **폐기 확인**(작업 9, P2): 참조 실측(`reports/phase11/legacy_refs.json`) 뒤 참조 0 인 `docs/ADDENDUM_02_PRE_PRODUCTION_DEBUG_LAYER.md`(v1 Debug Layer, 폐기 배너)·`docs/RUN_LOCAL.md`(Remotion 로컬 실행) 삭제. 보존본 `archive/hyperframes-briefing`(9dcda27). `PROFESSIONAL_REBUILD_PLAN`·`SHORTS_COLLAGE_OVERHAUL_PLAN`·`17_COLLAGE_DESIGN_SHEET`(v2.0.0)·`legacy_v3/`(v2.3.0)는 이미 삭제 — 남은 참조 목록 기록. DOCS_GOVERNANCE Tier 2·3 표와 CLAUDE.md C7 표를 실측으로 정정(만들어진 적 없는 `ARCHITECTURE`·`DATA_MODELS`·`CATALOGS`·`TESTING` 제거). 코드 쪽 사용처 0 후보(`workers/tts_backends.py`·v1 모델·빈 `agents/`)는 범위 밖이라 결정 요청.
- **사용처 0 v1 잔재 삭제**(D-0073 A, P2): `workers/tts_backends.py`, `schemas/models.py` `ApprovalLog`·`ApprovalEntry`·`ThumbnailManifest`·`ThumbnailEntry`, 빈 `agents/` 패키지, `config.yaml tts.local_invoke_timeout_sec`·`TTSConfig` 필드, `docs/11_THUMBNAIL_SYSTEM_SPEC.md`(썸네일 시스템은 v2 파이프라인에 없음). `test_no_legacy_imports` 금지 목록에 `tts_backends`·`ApprovalLog`·`ThumbnailManifest`. 문서(02·05·01·ADDENDUM_03·DOCS_GOVERNANCE·WORKFLOWS·GOAL G1)는 '삭제됨'으로. hormuz 25컷 md5 = 기준선(렌더 경로 무관 증명).

### Changed (Tier 1 현황)
- README 핵심 원칙·현재 상태표(v2 Phase 0~10 합격·11 진행·G 예정·썸네일 등 범위 밖), HANDOFF.md 를 v4.0.0 현재 상태 거울로 재작성(back_and_forth 교신·먼저 읽을 것·컨테이너 준비·규칙). DEVLOG v4.0.0 한 줄. PIPELINE-AP-010(긴 실행 중 트리 수정, Phase 10 §4). 이 대장(Released) 절 신설.

### Changed (문서 동기화 — 나머지 Tier 2)
- docs/00·01·02·04·06·11·13·14·15·16·ADDENDUM_01·03·04·IMAGE/VIDEO_BUNDLE_CONTRACT 를 v4.0.0 실측으로 동기화: 9 Review Gate → 게이트 2개, Remotion·Debug Layer·scene_manifest·source_registry·source_intake.json·`agents/*.py` 서술 → 엔진 CLI·LLM 워커·sources/claims·provenance. 06 권리 정책을 G4-10(사상자 식별 금지·AI 이미지 실자료 가공만)·handoff 18(X 스크래핑 금지·기사 요지만)과 일치시킴. 13 로드맵 = v2 Phase 표. 11 썸네일 = 미구현 명시(G1 `thumbnail_candidates/` 는 목표 산출물). 번들 계약 두 문서의 소비 규칙 = 번들 어댑터(재료, 템플릿 폴백 없음).

### Fixed
- **NB27 글꼴 없는 환경의 CLI 서브프로세스 테스트**: `conftest` 의 NB16 훅은 같은 프로세스의 `FontMissingError` 만 skip 으로 바꾼다. 엔진 CLI 를 띄우는 두 테스트(`test_real_cli_direction_validate`·`test_script_gate_view_sections`)는 `tests/_fonts.fonts_ready()` 로 사유 있는 skip. 게이트 ① 뷰는 렌더가 아니라 린트(`script/lint.py` 자막 줄 수 = 글자 폭)에 글꼴이 필요하다 — 검사 경로 분리 대상 아님 (D-0071 §2, D-0072 §0).

---

## [v3.6.0] — 2026-09-29 — Phase 10: 해상도·성능 (back_and_forth D-0066) — Fable review pass(D-0071)

### Changed
- **출력 프로파일**(D-0066 작업 1): config `engine.output`(480p·1080p, 별칭 `trial`·`final`, 프로파일별 crf·preset·mem_per_job_mb). 설계 좌표는 rules `layout_480p.base` 854×480 고정. CLI `--res`(render·preview, 비기본 프로파일 프리뷰는 `prev_<이름>/`), provenance `render.resolution`(`out/render.json`).
- **장치 변환 렌더**(작업 2, D-0067 A): `px()` 는 렌더 진입 `translate(pad_x)·scale(k)` 한 곳(k = H/480, 1080p 2.25, 가로 −0.75px). 래스터(지도·인물·국기·휘장·사진·컷아웃·클립)는 장치 해상도로 준비, 글자 폭 측정은 480p 측정 컨텍스트(줄바꿈·카드 폭·라벨 동일). k=1 은 변환 없음 — hormuz 480p 25컷 MAD 0, 전편 `video_noaudio.mp4` md5 `692f228e` 동일. `test_device_space` 로 장치 크기 읽는 모듈 제한.
- **지오 티어 해상도**(작업 3): `geo.prep --res 1080p` → `assets/res_1080p/`(ppd × k, 줌 + round(log2 k), 블러 반경 × k). hormuz 70초·30.2MB(480p 6.4MB).
- **1080p 골든 검증**(작업 4): `tools/res_compare.py`, rules `golden.res_compare_mad_max` 0.02(실측 평균 0.0107·최대 0.0181). 위치 차 0.
- **최소 글자**(작업 5, D-0069 A): checks `glyph_size`(hard) — 임계 `layout_480p.min_font_px` 9.5 참조, 역할 예외 `qa_checks.glyph_size_exempt [end_card, media_meta]`, 역할 없는 글자는 예외 아님.
- **성능**(작업 6): `--jobs` 기본 = config `engine.render.jobs`(null = cpu 수), 메모리 ÷ 프로파일 `mem_per_job_mb` 상한. hormuz 1080p 전편 328초(480p 150초, ×2.19), 청크 피크 446MB. mix.f32 md5 `c1314fb9` 무변경.
- checks `[label-hidden-by-card]`(overlap hard, D-0068): 카드 영역 때문에 흐려진 마커 라벨 시간 비율 > `qa_checks.label_hidden_max_ratio` 0.5. checks `media_upscaled`(warning): 원본 폭 < 장치 폭.

### Fixed
- **NB23 카드×날짜 겹침(검사기 구멍, P6)**: 연출이 카드 `y: 0.56`(비율로 쓴 값)을 주면 렌더러가 480p 픽셀 0.56 으로 읽어 카드가 모서리 날짜 자리에 떴다(Phase 9 랫클리프 p_0191.86). `checks overlap`(hard)은 사진·영상만 봐서 hard 0 이었다. 이제 카드·기사 카드·게시물 카드가 날짜 상자·자막 영역과 겹치면 `[card-over-date]`·`[card-over-subtitle]`(hard, "y 는 480p 픽셀" 안내 포함). 날짜 상자 정의는 `engine.hud.date_box()` 하나(배치 슬롯 후보·checks 공유), 카드 상자는 `engine.reserved.card_box()` 하나(RESERVED·checks 공유) (D-0065 §2, D-0066 §0-2).
- **NB16 렌더 경로 글꼴 검사(P6)**: `engine.typography.font()` 가 fontconfig 대체 글꼴을 `FontMissingError` 로 막는다(글리프 검사와 같은 판정 함수 `require_family`, 패밀리당 fc-match 1회). 글꼴 없는 환경의 테스트는 `tests/conftest.py` 가 사유 있는 skip 으로 보고 (D-0066 §0-3).

---

## [v3.5.0] — 2026-09-29 — Phase 9: 번들 어댑터 (back_and_forth D-0063) — Fable review pass(D-0065)

### Changed
- 번들 로더 `orchestrator/bundle_io.py` → `bundle/load.py` 이동(경로 하나, P2 — 오케스트레이터는 얇은 호출만). 모든 깊이의 미지 필드를 나열하는 `unknown_fields()`·코퍼스 로드 표 CLI(`python -m bundle.load json samples --out …`) (D-0063 §0).
- 번들 모델 **fail-closed**(`extra="forbid"`, D-0064 쟁점 1 A): 코퍼스 실측 8경로(`charts.display`·`contradictions.video`·`map.markers.kind/value/label_side`·`map.arcs.kind/weight/label_t`) 선언, 미지 필드는 모든 깊이 경로를 한 번에 나열하는 `UnknownBundleFields` 오류. 옛 '미지 필드 무시' 테스트 2개 → 거부 테스트 2개로 교체. 코퍼스 68건 통과·미지 0.
- `bundle/to_sources.py` + `orchestrator/bundle_service.py`(얇은 호출): 번들 출처 → **기사 레코드(ArticleSource)만** — 인용 문자열(매체·'제목'·날짜) 읽기 → 없으면 기사 가져오기(add-source --fetch 와 같은 함수) → 본문·제목·매체·게시일이 안 차면 만들지 않고 `intake/bundle_import.json unresolved_sources[]`(blocked_host·fetch_failed·missing). 사용자 확인 전, status 는 검증 단계. claims 후보 `intake/bundle_claims.json`(번들 status 는 참고 필드) → 검증 워커 선택 블록 `{bundle_hints}`(`prompts/verify_sources_hints.md`, 파일 있을 때만). 소스 확인 화면·게이트 ① 에 이관·미해결 줄 (D-0063 작업 2, D-0064 쟁점 2·3).
- `bundle/to_script.py`: 번들 → `script.draft.yaml`(`Script` 그대로, P4) + `script.draft.notes.json`. 장면 경계 = 공간(map_ref·마커 언급)이 겹치지 않거나 차트 종류가 바뀔 때, 공간·차트 없는 섹션은 합침(코퍼스 63건 중 59건 장면 수 ≠ 섹션 수). heading 은 챕터명 후보로만, tts = narration_tts 그대로·없으면 03 §4 규칙, 금지 문구는 `rewrite_required` 주석만(다시 쓰지 않음), 문장 날짜 = timeline 대응 날짜·아니면 발행일 + `date_source: report`. ScriptWorker 선택 블록 `{draft_block}`(`prompts/script_draft.md`, 초안 있을 때만) (D-0063 작업 3, D-0064 쟁점 4).
- `bundle/to_direction.py`: 번들 지도·차트 → 연출가 재료 `intake/bundle_materials.json`(장소 kind·value, 경로 flow/tension, 엔진 패널 모델을 통과한 패널 데이터, 미디어 usable, 레지스트리 뱃지, 인용·versus) + `direction.draft.yaml`(places·paths·패널만, 숏은 장면별 frame_points 제안). 차트 provenance confirmed+출처 → verified, 아니면 estimated(엔진이 추정 태그). 패널 렌더러 없는 차트·모델 불통과는 `unsupported[]`, 뺀 노드·같은 열 선은 notes. 대응표 `rules bundle`(P3). DirectorWorker 선택 블록 `{bundle_materials}`(`prompts/director_bundle.md`, meta 에 재료 sha1) (D-0063 작업 4).
- `import-bundle {pid} --file [--no-fetch]` 복귀(D52 명시 오류 해제): 번들을 `intake/files/` 에 보관 → 출처·claim 후보 → 원고·연출 초안(최종 script.yaml·direction.yaml·claims.json 은 쓰지 않음). 웹 인테이크 소스 유형 "분석 번들 업로드". provenance `bundle`(번들 id·생성 시각·producer·섹션/장면·rewrite_required·unmatched·패널·출처 이관/미해결·`draft_used`) + `stages.bundle`, ScriptWorker 가 `script.meta.json`(draft_sha1) 기록 (D-0063 작업 5).
- 합격 실증(D-0063 작업 6): 랫클리프 번들 → import-bundle → 검증 → research → ScriptWorker(초안 블록) → AI 연출(재료 블록)·검수 2회 → 전편 226.44초(`artifacts/phase9-v3.5.0`, md5 `8145bf2c`). 섹션 12 → 초안 7 → 원고 9장면. 금지 문구 재작성 실증은 코퍼스 번들(bundle_rw_demo). 실증에서 찾은 결함 3건(인용 제목 아포스트로피·미등재 국기·푸틴/젤렌스키 국기 부재) 수정, 엔티티 레지스트리에 ua·pl·lv·ro 등재. `tools/panel_gallery.py --materials`.
- D7 제안 문서 `docs/handoff/reports/phase9/agents_reviewer_schema_proposal.md`(12 §6 표 + 코퍼스 68건 실측: 문장 날짜 0·timeline 대응 2.8%, 노드 조인 4/96, 출처 게시일 70/768, claims 전부 빈 목록, 패널 렌더러 있는 차트 39/575 등) + 실측 도구 `tools/bundle_corpus_stats.py`. 제안만 — agents_reviewer 무수정 (D-0063 작업 7).
- `bundle/entities.py`: stakeholder 노드·지도 마커 → 엔티티 레지스트리(+인물 라이브러리) **id 조인**, 없으면 `unmatched[]`(라벨이 별칭과 같으면 `alias_candidate` 만 — 조인·생성 안 함). 문장 언급 탐지(성·레지스트리 이름 별칭)는 폴백 (D-0063 작업 1).
- `test_audio_qa::test_two_pass_record` 는 ffmpeg 가 없으면 사유 있는 skip (D-0062 NB22).

---

## [v3.4.0] — 2026-09-29 — Phase 8: 오디오 (back_and_forth D-0059·D-0060) — Fable review pass(D-0062)

### Changed
- `audio/mix.py` 모듈 상수(시드·여백·페이드·루프 교차 페이드·효과음 덕킹·효과음 합성 계수) → `rules audio`(값 그대로 — hormuz mix.f32 md5 `c1314fb9` 동일). 샘플레이트는 코덱 상수로 두고 `audio.sample_rate` 와 테스트로 일치 확인 (D-0060 §0).
- BGM 레지스트리 `assets/audio/bgm/registry.yaml`(SSOT, 3곡 — 미사용 2곡 available false). direction `sound.bgm` = 레지스트리 id, credits `- music: <id>` 행·description footer `{music}` 는 레지스트리 문구로 생성(v3 결과 동일). 음악 권리 절은 엔진이 레지스트리에서 읽는다(rights_bundles.yaml 에서 뺌). 요구 음악 = sound.bgm id 뿐 (D-0060 작업 1·2).
- F1: `sound.bgm: null` = 음악 없음(명시 상태 — 믹서는 베드 없이 내레이션+효과음, provenance `audio.bgm: null`). 연출가 입력 `{music_list}` = 프로젝트 credits 의 `music:` id(+분위기), 비면 null 안내 (D-0060 작업 3, NB11 F1).
- 원고 장면 `music_intensity`(0~1, 선택) — 연출가가 sound.intensity 를 만들 때 읽는 힌트. 코드는 direction 에 주입하지 않는다(P8). hormuz v3 원고는 힌트 없음 (D-0060 작업 4).
- 곡 교체: `sound.bgm` 을 `[{id, from: 앵커}]` 목록으로도 받는다(문자열 = 목록 1곡). 경계 가운데 `audio.crossfade_sec` 선형 교차 페이드, 간격 < 교차 페이드 = 오류. 1곡은 옛 경로 그대로(mix md5 동일) (D-0060 작업 5, 10 §7-3).
- 오디오 QA 검사기 하나 `audio/qa.py`(최종 I·TP, 내레이션 구간 음악 dB, mix 피크) — engine.checks.check_audio·engine.mux(`out/audio_qa.json`, provenance `audio.qa`)·tools/audio_report.py(얇은 CLI)가 호출. 등급 `audio.qa.severity` 는 R-0071 결정 전 warning(v3 합격본이 13 수치 둘 밖). provenance `audio`: bgm·bed_gain·crossfades·qa (D-0060 작업 6).
- D-0061: 오디오 QA hard(통합 음량·트루 피크·음악 레벨·mix 피크), 음악 레벨 = 사용자 합격본 기준 `[-15, -11]`(v2 −17.8 거절·v3 −12.7 합격), 문장 RMS 편차 > 3dB 는 warning(정규화 없음). **mux loudnorm 2패스**(측정 → measured_* + linear=true, linear 불가면 ffmpeg dynamic — normalization_type 을 provenance 에 기록). 남는 AAC 트루 피크 오차만 `tp_codec_margin_db` 0.15(실측). hormuz final I −14.23→−14.03·TP −1.38→−1.47, taiwan 음악판 I −16.98→−14.89. hormuz mix.f32 무변경.

---

## [v3.3.0] — 2026-09-28 — Phase 7: 카메라 자동화 보조 (back_and_forth D-0055~D-0059) — Fable review pass(D-0059)

### Added
- 자막 검증 라벨 — claims.json status 가 unverified·disputed 인 문장은 첫 줄 앞에 `<미검증>`·`<논쟁>`(규칙 `script_schema.labels`, 모양 `layout_480p.subtitle.label_style`). 라벨 없는 문장은 무변경 (D-0055 NB12, C9).
- `--preview auto` 본편 컷 최소 수 `rules preview.min_body_cuts` — 짧은 영상에서 전면 카드만 뽑히지 않게 문장 구간 시각을 보탠다. golden 모드 무관 (F6).
- `engine/framing.frame_points(points, reserve)` — 장면 장소를 전부 담는 최소 w·중심(규칙 `camera.framing`, 480p px × k 해상도 독립) (05 §7-1).
- 전환 자동 선택 `engine.shots.choose_transition`(규칙 `shot_grammar.auto_transition`)·숏 규칙 검사기 하나 `engine.shots.shot_issues`(checks shots 가 호출) (05 §7-2·§7-3).
- 카메라 제안 `python -m engine.camera_suggest <proj>` → `prev/camera_suggest.json`. **자동 적용 없음** — 연출가 입력 `{camera_suggest}`(제안값만, P9), 게이트 ② "카메라 제안 vs 현재" 표, provenance `camera`(suggest_ran·suggested·used·given_to_director). 제안은 실제 카메라 경로(이동·드리프트)로 offscreen 검사기(`engine.checks.offscreen_hits`)를 돌려 검증하고 화면 밖이면 w 를 키운다. 엔진 단계 `camera_suggest`(DIRECTION 상태) (D-0056 작업 5).
- 맥락 폭 하한 `camera.framing.context_w_min`(키 = `shot_grammar.w_guide`, 규칙 로드 때 검사) — 제안은 현재 카메라 w 의 용도 분류 하한 위에서만 최소 폭을 찾는다(틀 안 최적화). 숏마다 scale_class·context_w_min·w_before_context 기록 (D-0058).

---

## [v3.2.0] — 2026-09-28 — Phase 6.95: 소스 인테이크 (back_and_forth D-0050~D-0055)

### Added
- 배치 슬롯 `clip_panel_side`(`placement.slots.*.beside_panel`) — 패널 위 사진·영상이 그 순간 패널이 차지한 상자(`engine.placement.OCCUPIED`, 연표 `timeline.occupied`)·자막·날짜와 캡션 글자 폭까지 피하는 첫 후보 자리. 자리가 없거나 차지 상자 함수가 없는 패널 종류면 오류 (D-0050 NB9).
- 소스 레코드 스키마 `schemas/source_models.py` — `SourcesFile`(`XPostSource`·`ArticleSource`·`DocumentSource`), `ClaimsFile`·`Claim`·`ClaimSide`(status 4종 verified·corroborated·unverified·disputed, 분쟁 사안 sides<2 → unverified), `CaptureDraft`, `VerifyDraft`·`ClaimCandidate`·`EvidenceQuote`, `OfficialAccountsFile`. 프로젝트 파일 `intake/sources.json`·`intake/claims.json`·`intake/screenshots/`(비공개)·`facts.json` (18 §2, D-0051 작업 3).
- 공식 계정 목록 `rules/official_accounts.yaml`(출처 URL·확인일, 미등재 = `unknown`), `rules/video_rules.yaml` `verification:` 블록(인용 대조 기준, D50) (작업 4·6).
- 워커 `CaptureReadWorker`(vision, 프롬프트 `capture_read` → `intake/drafts/<id>.json`)·`VerifySourcesWorker`(프롬프트 `verify_sources` → `intake/verify_draft.json`). 검증 status 는 LLM 이 아니라 코드 `orchestrator/source_verify.judge` 가 인용 대조로 정한다 (작업 5·6, D50).
- `orchestrator/source_intake.py`(X 텍스트·캡처·기사·공문 → sources.json, 사용자 확인, x.com 접근 차단)·`orchestrator/source_verify.py`.
- CLI `add-source`·`confirm-source`·`list-sources`·`verify-sources`·`build-research`. 웹 인테이크 페이지 소스 넣기(기사 URL/본문·X 텍스트·X 캡처·파일)·확인·제출. Command Center intake·source_verify 소스 목록 패널, `c` 키 확인 (작업 8·11).
- 이벤트 타입 `post`(게시물 카드, `engine/layers/post.py`, 규칙 `layout_480p.post_card`) (작업 9, 18 §5).
- 크레딧 `auto: sources`·항목 `sources:`(인용 소스 누락 = RightsError), 설명란 원문 링크 블록 (작업 10, 18 §6).

### Changed
- `ResearchWorker` 출력 = `facts.json`(`script.schema:Facts`, claims.json → 사실, source_ids = claim_id). `ScriptWorker` 입력 = facts.json + claims.json (작업 7).
- 검증 라벨 SSOT = claims.json status — 규칙 `script_schema.labels` 키를 verified·corroborated·unverified·disputed 로 재키, 패널·원고 공통 계산 (작업 7).
- `submit-intake` 새 의미 — 사용자 확인된 소스만 있을 때 intake → source_verify 전이 (18 §7).
- `orchestrator/source_completeness_checker.py` 용도 변경 — 원고 문장의 claim id 가 claims.json 밖이거나 수치 문장에 출처가 없으면 SCRIPT_APPROVAL 전 차단 (작업 8).
- hormuz v3·taiwan 예시 원고를 claims 로 이관 (D51).

### Removed
- 옛 소스·리서치 흐름 삭제(P2, D52): `ResearchDossier`·`ResearchClaim`·`Evidence`·`ResearchSeed`·`CLAIM_STATUS_LABELS`, `research_io`, `bundle_service`·번들 변환(`import-bundle` 은 Phase 9 까지 명시 오류), `SourceIntake`·`UserDecision`, `SourceEntry`·`SourceRegistry`, `SourceCompletenessReport`·`CompletenessIssue*`, `SourceCollectionPartial`, `source_collection_planner`, `source_registry_builder`/`io`, `SourceCollectorWorker`(프롬프트·테스트 포함).
- CLI `build-source-registry`·`build-research-dossier` — 호출 시 `LegacyRemovedError`.

### Fixed
- 글리프 검사가 프로젝트 글꼴 없는 환경에서 대체 글꼴 cmap 으로 조용히 검사하던 문제 — `engine.checks.FontMissingError`(명시 오류), `test_glyphs` 는 글꼴 없으면 사유 있는 skip (D-0050 NB10).

---

## [v3.1.0] — 2026-09-28 — Phase 6.9: 선언형 연출·결정적 검사·AI 연출가·시각 검수 (back_and_forth D-0047~D-0049)

### Added
- `direction.yaml`(17 §2) 선언형 연출 — `engine/direction.py:Direction` 스키마·안전 로더(코드 실행 0, YAML 1.1 `off` 함정 차단). 앵커 `sid·off·edge·scene_start/end·word·card·total·span`, `places:`·`paths:`, `sound:` 블록.
- 배치 슬롯 `rules placement.slots`(`place:` → 좌표는 코드, `engine/placement.py`).
- 결정적 검사 `prev/checks.json`(17 §3 10항목, `engine/checks.py`) + `prev/frames.json`. hard → preview 단계 실패. 화면 밖 검사는 뱃지 + 지점 마커 라벨(D-0049).
- `engine.validate` 연출 점검 CLI(엔진 서비스 단계 `validate`).
- 워커 3종 DirectorWorker·VisualQAWorker(vision 모드, 시트 이미지)·ReviseDirectionWorker, `orchestrator/ai_direction.py` 루프(상한 `rules qa_checks.visual_qa_loop_max`, 회차 기록 `prev/qa_loop.json`, 상한 시 `loop_pick_order` 최선 판 선택), 게이트 ② 판 목록·`approve --version`(`GateDecision.chosen_version`, optional).
- 프롬프트 director·visual_qa·revise_direction 신설, script·research 개정(파리티 5종 ACTIVE). `script.schema:Facts` 최소 모델(6.95 전환 예정).
- provenance `ai_direction`(origin·used_version·selected·rounds)·stages `ai_direction`/`visual_qa` — 워커 산출 파일로 증명될 때만 true.
- 도구 `tools/ai_direction_run.py`, `tools/ai_vs_golden_sheet.py`.

### Changed
- v3 뱃지(중국·인도) 위도 23.35 → 25.2(화면 밖 잘림 수정, D-0048, expected_deltas 08 war_3).
- `LLMCallRecord.mode` 에 `vision`(하위 호환).
- Commons 원본 영상 복구 — expected_deltas DVIDS 2항목(07 war_2·13 timeline_4) 제거(D-0045 §4).

### Removed
- 옛 `direction.py` 연출 파일·실행 로더(P2), 변환기(1회용, 이력 `551d48a`).

## [v3.0.0] — 2026-09-28 — Phase 6.8: 오케스트레이터 통합 (back_and_forth D-0040~D-0045)

MAJOR 사유: 프로젝트 manifest `schema_version` 1 → 2(상태 머신 교체, 옛 manifest 는 변환 없이 "재생성 필요" 오류). CLAUDE.md C3·C5.4, DECISIONS D39.

### Added
- 상태 머신 16 §2(15개) + 역전이 3종, 승인 게이트 2개(`approve`·`reject`, 사유 필수, 기록 `gate_decisions`), `advance`(엔진 단계 실행, 실패·drops 면 머묾), `gate-view`.
- `orchestrator/engine_service.py`(16 §4 엔진 CLI 어댑터, StageResult 검증), `orchestrator/pipeline.py`, `orchestrator/gate_view.py`, Command Center 게이트 패널·`g`/`a`/`x` 키, `tools/e2e_command_center.py`.
- `script.lint` CLI, 검증 라벨 코드 계산 `script/labels.py`(rules `script_schema.labels`, D42), `engine.render --preview golden` + `prev/sheet.jpg`·`prev/provenance.json`(D40).
- 미디어 `source_variants`(DVIDS 1차 출처 대체, D43), `media_fetch --variant/--restore-from/--tries`.

### Changed
- ScriptWorker 출력 = `script.schema:Script`(`script.yaml`) + `script_labels.json`. 프롬프트 Script 예시·규칙 자리표시.
- `config.yaml review_gates` 9 → 2(끌 수 없음). manifest `approval_status` → `gate_decisions`·`stage_records`.
- ffmpeg 가 필요한 테스트(`ThumbSheetTest`)는 ffmpeg 가 없으면 사유를 남기고 skip(D-0039 NB7).
- 발음 사전이 없거나 깨지면 오류(옛 빈 dict 폴백 제거, P6).

### Removed
- 옛 ProjectState 24개, `FullScript`·`ScriptChapter`·`ScriptSegment`, `05_script/full_script.json`, `orchestrator/tts_lint.py`·`tts_pronounce.py`(→ `script/lint.py`, 패턴은 rules `tts_risk`·`pronounce`), command_center 의 손상 manifest `created` 폴백.

---

## [v2.5.5] — 2026-09-28 — Phase 6.5: 사진·영상·컷아웃·기사 (back_and_forth D-0036~D-0039, pass)

### Added
- 미디어 레지스트리 `assets/media/media_registry.json` + 스키마 `schemas/media_models.MediaAsset`(권리·검수·가공 기록·화면 문구). v3 7종(사진 2·영상 2·컷아웃 1·기사 2). 필드 누락·자료사진 표기 없음·사상자 체크 구간 불일치는 로드 오류(RightsError). 화면 출처 줄 형식은 `media_beats.credit_formats`.
- 미디어 권리 게이트 `engine.layers.media.validate_media`: 레지스트리 참조 없음·미등재·종류 불일치·권리 미확인(`rights_status` ≠ rights_clear) → 렌더 전 RightsError. xfail `test_b_media_without_rights` 해제(xfail 3 → 2).
- `tools/media_fetch.py`: 레지스트리 정본으로 받기(표준 폭·원본)·라이선스/제한 필터·원본 md5 대조·14 §3 가공(크롭·채도·대비 / rembg 컷아웃 / segment → npy)·영상 검수 시트 12장. 실패는 남은 항목과 재실행 명령으로(NB4). `search` 로 후보 검색.
- 미디어 배치·밀도(`engine/media_plan.py`): x·y·w 를 안 준 사진·영상은 14 §10.3-5 기본 배치(v3 좌표와 같음), 예약 영역(카드·자막·날짜) 겹침 경고, 밀도 경고 4종 — `media-density-total`(40~60초/개)·`media-density-scene`(장면당 1개, 기사 예외)·`media-kind-repeat`(이웃 장면)·`media-burst-window`(40초 안 3개, 기사 예외, D38). 규칙 `media.density`.
- 문장 → 미디어 형태 제안 `script/media_suggest.py`(제안만, P8), 원고 문장 `media` 필드(optional, 14 §10.3-1). provenance `media{suggested, used, density, placement}`.

### Changed
- 미디어 이벤트(photo·clip·cutout·article)는 `mid` 와 배치만 갖는다. 파일·캡션·출처 줄·기사 문구는 레지스트리에서만 — 연출이 문자열을 주면 모델 오류. hormuz direction.py·프리뷰 예제 갱신(25컷 픽셀 동일).
- 기사 클리핑도 권리 대조 대상(엔딩 카드 '보도 · 자료' 행이 `media.reuters_0904`·`media.herald_0907` 참조).
- 기사처럼 원본 url 이 아직 없는 미디어는 `source_ref` + `pending_source`(채울 Phase)를 적어야 한다(D-0037).
- 밀도 규칙을 `media_beats` 에서 `media.density` 로 옮겼다(중복 없음).
- Commons 요청 간격·429 대기·시도 상한은 `config.yaml commons` 한 곳(NB4). `fetch_data` 의 HTTP 층은 `commons_fetch` 를 쓴다.

### Removed
- `tools/bootstrap_assets/` 폴더(D32 sunset 2/2) — `media_first_pass.py` 는 `tools/media_fetch.py` 로. 프로젝트 `media/media_registry.json` 은 더 읽지 않는다.

### Changed (계속)
- 관계 패널 규칙 4를 "라벨은 첫 선이 자라기 시작한 뒤"로 정정(08 §3, D-0035 NB6). 앞서면 lint 경고 `relation-label-before-edge`. v3 hormuz 는 경고 0.

---

## [v2.5.0] — 2026-09-28 — Phase 6: 패널·카드 데이터화 (back_and_forth D-0032~D-0034)

### Added
- `tools/check_env.py`: 프록시 CA 가 certifi 번들에 붙어 있는지 검사(NB5, D-0031). CA 파일이 없는 환경에서는 검사하지 않는다.
- 관계 패널 `kind: relation`(nodes·edges·state_changes). 08 §3 정돈된 관계선 규칙 6개의 수치는 `rules/video_rules.yaml panels.relation`. 선이 7개를 넘으면 경고와 2분할 제안(`python -m engine.panels.relation <yaml>`, 자동 분할 안 함). 렌더 경고는 StageResult `warnings`.

- 연표 자동 층 배치: 사건에 `side` 가 없으면 라벨 폭을 실측해 겹치지 않는 가장 안쪽 층(±1~±3)을 고른다. 데이터가 준 층은 그대로(P8). 빈 층이 없거나 준 층끼리 겹치면 경고. 연표 수치는 `panels.timeline`.
- 카드 RESERVED: 카드·기사 카드가 떠 있는 동안 그 영역을 지도 뱃지가 최소 이동으로 비키고(없으면 흐림), 마커 라벨은 흐린다. 카드가 사라지면 제자리. 규칙 `panels.reserved`, provenance `reserved.avoidance`, `lint_warnings`. 증명 도구 `tools/reserved_proof.py`.
- v2 번들 차트 이식: `dots`·`gantt`·`dual_line`·`fork`·`checklist`·`network` 패널(모델·렌더러·`prompts/examples/panels/` 예시·프리뷰 PNG). `network` 는 정돈된 관계선 규칙으로 고쳤고 노드는 엔티티 레지스트리 뱃지만 쓴다(문자 원 금지). 수치는 `panels.charts`. 추정 태그 `prov_tag` 공통 — 위치는 제목 아래 가운데(D37, 모서리는 날짜만), `<미검증>` 등 검증 라벨(`provenance.claim_status`)은 같은 줄의 별개 상자. 태그 줄이 있는 패널만 본문을 규칙 값 하나(`panels.prov_tag`)로 내린다. provenance `panels.used[]`. 갤러리 `tools/panel_gallery.py`.

### Changed
- hormuz review 장면 "부산에서 출항" 뱃지를 v3 임시 좌표(125.6E 22.3N)에서 실제 부산(129.04E 35.10N)으로 되돌림(D36). 15·16컷은 `expected_deltas.json` 등재.
- `expected_deltas.json` 은 시각 쌍(old_t/new_t) 또는 좌표 쌍(old_lonlat/new_lonlat)을 받는다.
- v3 `refusal` 패널은 `relation` 의 한 인스턴스가 됐다(hormuz direction.py 데이터만 바뀜, 25컷 픽셀 동일). `panel_kinds` 의 `refusal` → `relation`.
- 휘장 참조는 뱃지 이벤트만이 아니라 패널 노드 안까지 권리·자산·provenance 점검이 본다(`engine/refs.py`).

### Removed
- `engine/panels/refusal.py`(P2 — relation 으로 교체).

---

## [v2.4.0] — 2026-09-28 — Phase 5: 뱃지·엔티티·권리 (back_and_forth D-0029·D-0030)

### Added
- 엔티티 레지스트리 `assets/entities.yaml`(인물·기관·국가, 라이브러리 24인 조인). 미등재 인물·국기·휘장을 연출이 쓰면 렌더 전 `RegistryError`.
- 휘장 레지스트리 `assets/emblems/registry.json`. 위키미디어 제한 표시가 하나라도 있으면 코드가 국기 대체(`flag_fallback`)로 확정하고, 렌더러는 휘장 대신 국기 뱃지를 그린다.
- `tools/commons_fetch.py`(검색·라이선스/제한 필터·표준 폭·429 지수 대기·권리 기록), `tools/portrait_fallback.py`(rembg + v3 흑백화 / 판화 질감).
- 원고 이름 → 뱃지 제안 `script/badges.py`(제안만). provenance `assets.badges.suggested/used`, `assets.emblems`, `assets.images_used`.
- 엔딩 크레딧 권리 대조: 렌더가 쓰는 모든 자산(인물·휘장·국기·미디어·음악·폰트·지도·내레이션)이 권리 레지스트리와 크레딧에 있어야 한다. 없으면 `RightsError`. `out/credits.txt` 출력.

### Changed
- 엔딩 카드에는 폰트를 넣지 않고, 폰트 크레딧은 `description.txt` 끝 자동 블록에만 쓴다(D35).
- `fetch_data people` 이 새 도구(`commons_fetch`·`portrait_fallback`)를 부른다. 인물·국기·휘장 PNG 는 옛 도구와 md5 가 같다(33/33).

### Removed
- `tools/bootstrap_assets/prep_people_flags.py`(D32 sunset). `media_first_pass.py` 는 Phase 6.5 까지 남는다.

### Fixed
- NB1: `fetch_data bgm` 이 얕은 클론에서 git 객체(bd37b58)가 없으면 `git fetch --unshallow` 안내와 함께 명확히 실패(P6).

---

## [v2.3.0] — 2026-09-28 — Phase 4: 원고·음성 (back_and_forth D-0021·D-0024~D-0027)

### Added
- `script/lint.py` 오류/경고 분리(slop·tts-symbol·emphasis / source-missing·자막 줄 수 실측), `StageResult.warnings`(optional).
- `script/tts/align.py` 정렬 공통 형식(`alignment_source`: edge_word_boundary | elevenlabs_timestamps, rules 등재 — D34).
  edge-tts `WordBoundary` 정렬 저장, ElevenLabs with-timestamps(alignment 만 저장, voice 라벨 앞 4자).
- `trim_offset`(plan `sentences[]`, optional), `plan.tts_resynthesized`(정렬 없는 캐시 = 재합성), `script.plan --edge-voice`.
- `engine/timebase.at_word` 정렬 경로(t0 + 시작 − trim_offset), provenance `word_anchor`·`word_anchors[]`·`tts.resynthesized`·`features_used.at_word`.
- `tools/bootstrap_assets/`(prep3·media3 실행본, Phase 5·6.5 에서 삭제 — D32), `fetch_data people`.
- `tools/tts_align_probe.py`·`edge_word_probe.py`·`voice_swap_report.py`, `contact_sheet versus`, `golden_compare` 의도된 차이(`docs/handoff/golden/expected_deltas.json`).
- TTS-AP-064·065·066, LLM-AP-006. 테스트: test_script_lint·test_script_tts·test_timebase_align, fixtures/tts(ElevenLabs 실측 3문장).

### Changed
- 금지 문구 패턴 3개 띄어쓰기 변형 허용. 자막 wrap 폭을 rules 값으로(렌더 무변경).
- edge 캐시 키: 기본이 아닌 목소리는 `|edge|{voice}`(옛 목소리 재사용 버그).
- 프롬프트·스키마 파리티 script 대상 = FullScript(D33), `prompts/script.md` 예시 추가.
- 골든 25컷 중 09_ask_1 한 컷이 의도된 차이(국가별 "거절" 전환이 발음 시각으로 — D34).

### Fixed
- `tts_of("18개월")` → "십팔 개월", `to_polite("낮춘다")` → "낮춥니다."(xfail 2건 해제).

### Removed
- `legacy_v3/`(render3·plan3·mix3), `tools/legacy_v3_run.py`·`legacy_provenance.py`, golden_compare·contact_sheet 의 v3 렌더러 경로(D30·D32).

---

## [v2.2.0] — 2026-09-27 — Phase 3: 지오 일반화 (back_and_forth D-0015)

### Added
- `geo/` — prep_geometry(재귀 평탄화·크림 재분류 옵션)·prep_tiers(범위 모자이크·박스 클램프·커버리지)·prep CLI(`python -m geo.prep <proj>`).
- 프로젝트 `geo.yaml`(hormuz_korea = v3 값), `projects/taiwan_strait/`(예시 권역), `data/geo/` 캐시(gitignore).
- rules `geo.land_miss_allow_px2`(D29), `schemas/rules_models.GeoRules`.
- `tests/test_geo_phase3.py`(8), `tests/fixtures/geo/`. `tools/golden_compare.py --reference golden`.

### Changed
- engine: `assets/geo.pkl` 읽기, 상세 티어 일반화, 레지스트리 파일 없음 = 빈 레지스트리.

### Verified
- hormuz 자산 재생성: base 9장 md5 = Phase 1, 지오메트리 동일, 25컷 MAD 0, 전편 md5 동일.

---

## [v2.1.0] — 2026-09-27 — Phase 2: 모듈 분해와 계약 (back_and_forth D-0010)

### Added
- `engine/` — render3 를 19 부록 D 대로 분해: style·timebase·projection·camera(`Director`, `dip(t,lon,lat,w)`)·
  typography·assets·context·credits·layers/*·cards·panels/*·hud·subtitles·fullcards·events(타입별 Pydantic)·
  registry(REGISTRY·resolve·RegistryError)·project(렌더 전 검증·권리 점검)·render(CLI)·mux(CLI)·provenance.
- `script/` — lint·tts/{edge,elevenlabs,cache,trim}·timeline·plan(CLI). `audio/mix.py`(CLI).
- `schemas/engine_models.py` — Tier·RightsRegistry·MediaRegistry·StageResult + 엔진 모델 재수출.
- `projects/hormuz_korea/` — script.yaml(45문장)·direction.py·labels.yaml·credits.yaml·description.yaml.
- `tests/test_engine_phase2.py`(16), `tests/fixtures/preview/*.yaml`(20).
- `tools/golden_compare.py --engine new`, `tools/contact_sheet.py transitions --engine new`.

### Changed
- rules: colors 에 `water`·`badge_bg`, `post` → `event_types_planned`(D26).
- `test_registry_complete`·`test_no_silent_fallback(a)` xfail 해제(계획 항목 미등록·예제 모델 통과 검사 추가).

### Verified
- 새 엔진 전편 = Phase 1: video_noaudio·final.mp4 md5 동일, mix 샘플 동일, SRT·설명문 바이트 동일, 25컷 MAD 0.

---

## [v2.0.1] — 2026-09-27 — Phase 1 준비: 골든 재현 도구 (back_and_forth D-0002)

### Added
- `legacy_v3/` — v3 참조 코드 실행본(경로 줄만 환경변수화).
- `tools/fetch_data.py`(fonts·ne·tiles·flags·commons·media·bgm), `tools/legacy_v3_run.py`(단계 실행기),
  `tools/golden_compare.py`, `tools/contact_sheet.py`, `tools/audio_report.py`, `tools/legacy_provenance.py`.
- `requirements-engine.txt`, `docs/handoff/reports/PHASE1_RUNBOOK_WSL2.md`(사용자 재현용).
- **Phase 1 골든 재현 산출물** `docs/handoff/reports/phase1/` — 25컷 대조(평균 MAD 1.825/255), 시트 3종,
  audio_report, provenance, final.srt, description.txt, run_log.md. 영상 본체는 orphan 브랜치 `artifacts/phase1-v2.0.1`.
  결과: 292.438초, 854×480@24, 45문장, 린트 0, land-miss=['MV'], −14.23 LUFS.

### Changed
- BGM mp3 git 추적 해제(D22). **pull 후 BGM이 없으면 `python tools/fetch_data.py bgm`.**
- `requirements.txt`: playwright 제거, 비ASCII 1자 정리.

---

## [v2.0.0] — 2026-09-27 — **Phase 0: 관성 차단 (v2 전면 개편, MAJOR)**

### Changed
- `config.yaml` 옛 `render:`(briefing/shorts profiles)·`tts.profiles`·미사용 tts 키 3종 제거(DECISIONS D14).
- **영상 기준 전면 교체 — 헌법 개정.** `CLAUDE.md` C0 영상 기준을 `docs/handoff/` 참조로 교체하고
  되돌리면 안 되는 목록을 명시. C0.1 "byte-equal 비적용", C11 "관성 방지 규칙(P1~P12)" 신설.
  `GOAL.md` G0 교체, G1 산출물 표 v2로 교체(옛 항목 deprecated), G3에 legacy 배너(개정안은 사용자
  승인 대기), G4-13~20 신설(고정 막·모서리 HUD·도장·비네팅·줌 범프·동시 관계선·상투 문구·발음 기호·
  옛 스타일 폴백 금지), G5 비목표에 쇼츠·텔레그램·자동 업로드, G7 "영상 기준 정본" 신설.
- `HANDOFF.md` 다음 할 일을 v2 개편 블록으로 교체, 쇼츠 핸드오프는 [보관] 절로 이동.

### Added
- `tools/check_env.py` — v2 엔진 실행 환경 점검(파이썬·ffmpeg·fc-list·모듈 12종·폰트 4종·디스크).
- `docs/handoff/20_GENRE_EXTENSION_FREE_PRODUCTION.md` — 지정학이 아닌 주제의 자유 제작 규약(사용자 제공). 구현은 Phase 6.9 이후.
- **`bundle/` 패키지** — `bundle_to_video.py`의 HTML·I/O 없는 텍스트 함수(`bundle/text.py`)와 차트 정규화 함수(`bundle/charts.py`)를 본문 무변경 이관. `norm_map` 계열은 제외(DECISIONS D11). 출력 고정 테스트 `tests/test_bundle_text.py` — 알려진 버그 2건(`18개월`, `낮춘다`)은 올바른 기대값 + strict xfail(Phase 4, D18).
- **`rules/video_rules.yaml` — 영상 규칙 SSOT**(19 부록 A) + `rules.load_rules()`(Pydantic `VideoRules`, extra=forbid) + `rules_hash()`. `schemas/rules_models.py`.
- `config.yaml` `engine:`(trial 854×480@24 / final 1920×1080@24), `llm.invoke_timeout_sec/script_timeout_sec`, `tts:`(ElevenLabs 모델·voice_settings·edge 음성). `EngineConfig`·`TTSConfig`·`LLMConfig` extra=forbid. 워커 타임아웃·ElevenLabs 모델 기본값을 config에서 읽음. 모든 서브커맨드 진입 시 stderr 에 `effective_config` 1줄.
- **워커 프롬프트 파일 분리** — `prompts/*.md`(system·user 템플릿 9종) + `prompts/intake_planner_category_guidance.yaml`. `workers/prompt_loader.py`(`load_prompt`, `{{RULES.*}}` 치환, 미치환 시 `PromptTemplateError`). `BaseLLMWorker.system_prompt` 코드 상수 → `prompt_name` + `system_prompt()`. `TaskResult.worker_provenance`(prompt_sha1·rules_hash, optional). `prompts/script.md`에서 "영상 길이 4~6분 제한" 문단 삭제(G4-13).
- **관성 방지 테스트 8종 `tests/anti_inertia/`**(19 부록 B, docs/handoff/15 §5): 통과 3종(`test_prompts_from_files`, `test_constitution`, `test_single_config`) + strict xfail — `test_no_legacy_imports`·`test_no_silent_fallback`(d)는 커밋 ② 보류(D13·D16), 나머지는 Phase 2/4/6.5/6.8/6.9.
- 발음 사전 `assets/pronounce/pronounce_ko.json`(`tts_pronounce.DEFAULT_DICT_PATH`), 국기 SVG `assets/flags/legacy_svg/`로 이동.


### Removed
- **레거시 영상 경로 삭제**(원본은 `archive/hyperframes-briefing` 브랜치, collage tip `9dcda27`):
  `hyperframes/`, `remotion/`, `design_sheets/`, `docs/{17_COLLAGE_DESIGN_SHEET,SHORTS_COLLAGE_OVERHAUL_PLAN,PROFESSIONAL_REBUILD_PLAN}.md`,
  `orchestrator/{scene_builder,scene_io,render_io,subtitle_align,audio_service,audio_io,audio_demo}.py`와 해당 테스트 6종.
- `build-scene`·`render-debug`·`build-audio`·`build-audio-demo`는 `LegacyRemovedError`(exit 3)로 시끄럽게 실패.
- `schemas/models.py`: RenderProps·AudioManifest·SceneManifest·RemotionJob 계열 14종, `RenderMode`, DesignSheet·ArtDirection
  계열(쇼츠). 삭제 전 참조 0 확인. `paths.remotion_root` 설정 제거.
- BGM(`assets/audio/bgm/`) 이동. docs 07·08·09·10·ADDENDUM_02에 `[deprecated v2.0.0]` 배너(내용 유지).

---

## [v1.2.2] — 2026-09-27

### Added
- **v2 전면 개편 착수 — 브랜치 `overhaul/v2-map-engine`(collage 분기, 사용자 승인).**
  `docs/handoff/`: 채팅 세션 인계 문서 00~18 + KICKOFF(원문 무수정, 거버넌스 헤더 부착), 골든
  프레임 25장(사용자 mp4와 픽셀 동일 검증), reference_code v1~v3. Fable 분석·Opus 실행 계획
  `19_*`, v3 코드 인벤토리 `19a_*`, Opus 착수 프롬프트 `OPUS_KICKOFF_PROMPT.md`. 골든 mp4는
  gitignore. 다음 커밋은 Phase 0(v2.0.0).

### Changed
- **구독 LLM 브리지 모델 고정 — `claude -p --model claude-opus-5-5`.** 지금까지 `--model` 없이
  호출해 사용자 머신 CLI 기본 모델이 쓰였고 저장소에 기록되지 않았다. 이제 `config.yaml`
  `llm.model` 한 곳(SSOT)에서 오고 `LLMCallRecord.model`(optional)에 실제 전달값이 남는다.
  codex 무변경. 회귀 테스트 `tests/test_llm_model_pin.py`.

---

## [v1.1.0] — 2026-08-15 — **Phase 2 완료: 인물 컷아웃 라이브러리**

### Added
- **코어 인물 컷아웃 17인** (`assets/library/people/*_mono_v01.png`) — 배경 제거된 고대비
  모노톤 알파 컷아웃. 섀도·종이 배경은 굽지 않는다 (17 §1.7.0 방식 B).
- **`assets/library/library_manifest.json`** — `AssetLibraryManifest` Pydantic 검증 통과.
  인물별 `rights_status` / `license` / `credit` / `tool="codex_imagegen"` / `prompt_ref` 기록.
- 공방 도구 5종:
  - `collect_portraits.py` — Wikimedia Commons 라이선스 선조회 + 통과분만 수집.
    `--adopt` 로 사용자 제공 사진 등록(출처·라이선스 필수), `pin` 으로 파일 직접 지정.
  - `make_prompts.py` — `portrait_cutout.md` 를 SSOT 로 읽어 인물별 프롬프트 생성.
  - `run_codex_batch.py` — codex `$imagegen` 배치 실행.
  - `make_contact_sheet.py --generated` / `make_identity_sheet.py` — 육안 검수 시트.
  - `promote_to_library.py` — 배경 제거 → 알파 컷아웃 → manifest 등록.

### Fixed
- **`codex exec` 배치 전멸 (16/16 exit 1)** — `-i/--image` 가 가변 인자라 프롬프트 문자열까지
  이미지 목록으로 삼켰다. `--` 구분자로 해결.
- **한글 프롬프트가 셸 파이프에서 mojibake** — codex 가 이를 감지해 스스로 영어로 재작성했다.
  프롬프트 본문을 영어로 전환(이미지 모델 지시 정확도도 상승). 사람이 읽는 부분은 한국어 유지.
- **배경 제거가 정장을 먹음** — `background_mask` 기본 tolerance(45)는 복잡한 사진 배경용이라
  순백 배경 생성물에 과하게 번졌다. 4인이 얼굴만 남고 전경 30%대로 붕괴 → tolerance=12 로
  전원 복구(54~67%), 멀쩡하던 인물은 변동 없음. 전경 비율 하한 가드도 0.15→0.45 로 상향.

### Notes — 육안 검수가 잡은 것 (자동 필터가 못 잡는 것들)
- **`kim_jong_un` 후보가 실제 인물이 아니라 2018 싱가포르 회담 분장 배우 사진**이었다.
  라이선스는 CC BY-SA 4.0 로 정상 통과 → G4 위반 자산이 등록될 뻔했다.
- 해상도 하한을 올리자 오히려 개인 초상이 밀려나고 단체·행사 컷이 올라오는 회귀 발생.
- **`bezos` 는 AI(본 세션)의 오판** — 생성물이 딴사람이라 반려했으나 사용자가 정상이라 정정.
  재생성본으로 대체됨. **인물 동일성은 원본 대조 없이는 판정 불가**(`make_identity_sheet.py`).

### Deferred
- 3인 제외 — `kim_jong_un`(사진 미확보) / `lee_jae_yong`(342×493) / `rhee_chang_yong`(510×800).
  사진 확보 후 `--adopt` → `make_prompts.py` 재실행이면 합류한다.
- 파이프라인 선택 미결: codex 투명배경 직접생성은 **인쇄 질감이 약해진다**(실측). 현재는
  흰 배경 생성 + 알파 추출로 질감 우선. 사용자 최종 판단 대기.

---

## [v1.0.9] — 2026-08-15

### Changed
- **컷다운을 슬롯 예산제로 개정 (계획 §5.3.0 신설)** — 사용자 지적: "번들에 기승전결이
  있는데 기·승까지만 담기고 잘리는 것 아니냐". 맞는 지적이라 "중요한 순서로 N문장 채우기"를
  **금지**하고, 씬 슬롯마다 예산을 먼저 떼어놓는 방식으로 바꿨다.
  - 실번들 확인 결과 **기·전·결은 섹션 배열 바깥에 따로 있다** — 기=`report.video.
    intro_narration`, 전=`contradictions[].video`, 결=`report.video.outro_narration`.
    따라서 섹션을 잘라도 이 셋은 안 잘리고, **승(EVIDENCE)만 잘린다**.
  - 예산: HOOK 1 + CONTEXT 1~2 + EVIDENCE 잔여(~12) + TURN 3 + CLOSING 2 ≈ 19문장 ≈ 95초.
  - "상위 2섹션 고정" 폐기 (v1.0.8 에서 발견한 40~60초 미달 문제 해소).
  - **선정은 중요도로, 배치는 번들 원래 순서로** 재정렬 규칙 추가 — 안 하면 s7→s2 처럼
    논지 흐름이 뒤엉킨다.
- **인물 자산 생성 방식 확정 = 방식 B (17 §1.7.0 신설)** — 사용자 확정. 굽는 것은 **배경
  제거된 모노톤 인물 1장뿐**이고 섀도·종이 배경은 런타임 합성. 스타일 앵커 시트처럼 섀도까지
  구우면 액센트 색이 파일에 굳어져 §1.7.1(액센트는 카테고리·아트 디렉터가 런타임 선택)이
  깨지고 인물당 카테고리 수만큼 재생성해야 한다 (19인 × 5 = 95장 → **19장**).

### Added
- **`prompts/portrait_cutout.md`** — 라이브러리 등록용 인물 프롬프트 신설. 흰 배경 지정 +
  섀도·종이·컬러·텍스트 금지 + 오려낼 수 있는 경계 요구 + 검수 기준 4항.

### Fixed
- `prompts/portrait_panel.md` 를 **검수용 전용**으로 명시 강등 — 종이·섀도를 그리므로
  라이브러리 자산에 쓰면 안 된다는 경고를 문서 최상단에 배치. `AGENTS.md` 표준 작업 흐름도
  `portrait_cutout.md` 기준으로 교체.

---

## [v1.0.8] — 2026-08-15

### Changed
- **파이프라인 트리거 확정 (계획 §6.0.2 신설)** — 사용자 확정: 감시 워처를 만들지 않는다.
  사용자가 "영상으로 만들 법한" 번들을 골라 **URL 을 봇에 붙여넣는 순간**이 유일한 트리거.
  근거: "모든 json 을 영상으로 만들 건 아니고 영상으로 만들법한 녀석들만 선택할 것" —
  선별이 사람의 판단이라 자동 감지는 알람 소음만 만들고 결정을 대신해 주지 못한다.

### Removed
- **미뤄둔 항목 "③ 자동 캐치 트리거" 폐기** — 워처 CLI + push 알림 + 상시 데몬/실행 위치
  결정이 통째로 소멸. 설계 부채 하나가 사라진 순이득. 대신 `import-bundle --url` 신설이
  봇 슬라이스의 선결 작업이 됐다 (현행 `import_report_bundle` 은 로컬 `Path` 만 받음).

### Fixed
- `bundle_service.import_report_bundle` docstring 의 `extra="forbid"` 기술 오류 정정 —
  실제 `ReportBundle.model_config` 는 `extra="ignore"` 다. 미지 필드가 예외를 내지 않고
  조용히 버려지므로 계약 확장 감지를 이 파서에 기대면 안 된다.

### Notes (실번들 검증, `analysis_20260814_150031_252a4a5e85` 74.8 KB)
- 사용자 제공 URL 을 실제로 받아 현행 파서에 통과시킴 — **파싱 통과**, 최상위 15키 전부
  모델링돼 있음. 섹션 11개 전부 `video` 블록 보유(narration 3 + highlights + emphasis).
- **Cloudflare Pages 가 기본 urllib UA 를 403 으로 차단** — 브라우저 UA 필수 (구현 요건).
- **§5.3 컷다운 수치 불일치 발견 (미해결)**: "상위 2섹션" 규칙 적용 시 10문장 → 40~60초로
  90~120초 타깃 미달. 상위 섹션 수를 4~5 로 올릴지 Phase 4 착수 전 확정 필요.
- 차트 5종(`bar` `diverging_bar` `donut` `sankey` `stakeholder_map`) 중 현행 변환기 커버는
  `bar` 뿐 — 기존에 알려진 미지원 항목이 실번들에서 재확인됨.
- `contradictions` 2건이 각각 `video` 블록 보유 → TURN 씬의 유력한 데이터 원천.

---

## [v1.0.7] — 2026-08-15

### Added
- **공방 참조 자료 8종 정리** — 사용자가 배치한 스타일 앵커 + 시트 샘플 3종 + 콜라주 샘플
  4종. `{kind}_{slug}` 명명(`style_anchor_` / `sheet_sample_` / `collage_sample_`)과 전 항목
  권리 기록(`references/RIGHTS.md`). **`style_anchor_` 만 가공 프롬프트에 첨부**한다는 규칙
  명시 — 나머지를 섞으면 앵커가 무의미해진다.
- **여백 축 (`space_` 그룹 + `DesignSheet.spacing`)** — 사용자 제시 시트 샘플 3종이 공통으로
  여백을 색·타이포와 동급 축으로 다루는데, v1.0.6 까지 본 시트엔 축 자체가 없어
  `safe_area`(바깥)만 있고 안쪽 간격은 컴포넌트마다 하드코딩되고 있었다. 토큰 5종 신설.
- **플레이트 ID (17 §0.9)** — 시트 위 모든 블록에 `P 01` `C 04` `S 05` 식 안정 ID. 프리뷰
  승인 게이트에서 "어디를 리롤할지" 가리킬 수단이 없으면 게이트가 전체 승인/전체 리롤로
  퇴화하므로, 장식이 아니라 게이트의 작동 조건.
- **`DesignSheet.display_name` (17 §0.10)** — 기계 조회 키(`shorts_collage_v1`)와 사람이
  부르는 이름(`DOSSIER · KRAFT`)의 분리.

### Changed
- 스타일 앵커 파일명을 규약에 맞춰 `style-reference.png` → `style_anchor_portrait_v1.png`.
  `workshop/AGENTS.md`, `prompts/portrait_panel.md` 의 참조도 동시 갱신.
- `MOTION_UNIT_SUFFIXES` → `NUMERIC_UNIT_SUFFIXES` (spacing 까지 적용). 구 이름은 별칭 유지.

---

## [v1.0.6] — 2026-08-15

### Added
- **디자인 시트 명명 규약 (17 §0 신설)** — 사용자 지시("시트 자체와 시트 안 항목들의 명명법을
  정규화해야 재활용할 수 있다"). 시트 ID 문법(§0.1), 토큰 키 그룹 접두어 9종 + 단위 접미어
  (§0.2), CSS 변수 기계 매핑(§0.3), 컴포넌트·변형·씬·enum·자산 파일명 규약(§0.4~0.8).
- `design_sheets/shorts_collage_v1.json` — 규약을 실제로 만족하는 첫 정식 시트.
- `DesignSheet` validator + `to_css_vars()` — 규약을 문서가 아니라 **코드가 집행**.
- `tests/test_design_sheet_naming.py` — 25 케이스. 스페시먼이 시트와 갈라지는지도 검사.

### Fixed
- **시트에 담기지 않던 모션 토큰 4개** — `push_in_scale`(1.0→1.08) / `paper_breath`(scale 3,
  8s) / `grain_loop`(4장 12fps) / `draw_on`(기법)은 값이 복수이거나 비수치라
  `motion: dict[str, float]` 에 직렬화되지 못했다. 단위 접미어를 붙인 스칼라로 분해
  (`motion_push_in_from_scale` / `..._to_scale` 등 12개).
- **코드에만 있던 토큰 2개를 정규 흡수** — `--paper-card`, `--hl-yellow` 는 17 §1.2 팔레트에
  없었다 → `paper_card`, `mark_highlighter`. `--hl-yellow` 는 그나마 `var()` 로 한 번도
  쓰이지 않고 실제 색은 SVG data URI 5곳에 하드코딩돼 있었다 → 회귀 테스트로 고정.
- **문서 기술 오류** — 17 §1.2 는 `string_red` 가 "붉은 실·형광펜"을 겸한다고 적었으나 실제
  형광펜은 노란색이었다. `prop_string` / `mark_pen` / `mark_highlighter` 로 분리.

### Changed
- `specimen_typo.html` CSS 변수를 §0.3 매핑으로 개명 (`--ink`→`--ink-base`,
  `--tape`→`--prop-tape`, `--string-red`→`--mark-pen`/`--prop-date-chip`). 렌더 결과 동일.
- `workshop/AGENTS.md` 산출 규격을 §0.8 과 정합화 — 라이브러리 승격본 파일명에서 섀도를
  제거(섀도는 런타임 합성이라 파일명에 박으면 액센트 가변 설계와 모순).

---

## [v1.0.5] — 2026-08-15

### Changed
- **HANDOFF 전면 갱신 — 쇼츠 × 콜라주 개편 핸드오프** (사용자가 로컬 PC Claude 세션으로
  전환 예정): 확정 결정 8건, 완료 구현물, Phase 2 즉시 할 일(⚠️ 로컬 git pull 미실시
  경고 + 절차 포함), 세션 확립 규칙(버전·검수 기준·$imagegen 가드)을 v1.0.5 기준으로
  집약. 기존 보류 목록(forced-alignment 등)은 후순위로 유지.

---

## [v1.0.4] — 2026-08-15

### Changed
- **codex `$imagegen` 경로 정식 채택 확정** — 사용자 Windows codex 스모크 테스트 통과
  (`/skills` imagegen 노출 + 에디토리얼 포스터 PNG 정상 생성, 품질 우수). §2.0.1 의
  알려진 이슈 케이스 비해당 확인. Phase 2 인물 양산의 기술 전제 충족 — 남은 선행:
  스타일 앵커 원본을 사용자 머신 `workshop/references/` 에 배치(원본은 사용자 보유,
  codex 실행 위치에 있으면 됨) + 코어 인물 라인업 확정.

---

## [v1.0.3] — 2026-08-15

### Changed
- **자동화 1순위를 codex CLI `$imagegen` 으로 확정** (사용자 제공 ChatGPT 확인 — Codex 에
  GPT Image 2 기반 생성 스킬 내장, `codex -i` 참고 이미지 첨부). **ChatGPT 구독으로 커버
  → API 별도 과금 불요**, ADDENDUM_04 subprocess 패턴 그대로. 폴백: Images API → 절차식.
  가드 문구 의무화(코딩 에이전트가 HTML/SVG 로 "그리는" 오작동 방지), 알려진 Windows
  스킬 미노출 이슈 → 사용자 `/skills` 스모크 테스트 액션.
- **자산 공방 스캐폴드 신설** `assets/library/workshop/` — codex 용 `AGENTS.md`(절대 규칙:
  $imagegen 강제·실사 입력 의무·이미지 내 텍스트 금지·프롬프트 사본 저장·권리 게이트) +
  `prompts/portrait_panel.md`(사용자 4인물 시트 프롬프트를 정식 템플릿화 — 섀도 3축 슬롯)
  + `references/RIGHTS.md`. 인물명만 바꿔 동일 디자인 시스템 재생산하는 반복 파이프라인.

---

## [v1.0.2] — 2026-08-14

### Changed
- **텔레그램 → 이미지 생성 자동화 경로 확정 (계획 §2.0.1)** — 가능 판정. 텔레그램 명령
  (+사진 첨부 = 실사 입력) → art_direction → 라이브러리 미보유 자산만 `AiImageWorker`(신규
  예정)가 **OpenAI Images API**(`images.edit`: 실사진+프롬프트+스타일 앵커) 호출, 프리뷰
  low 품질 → §6.0.1 게이트 승인 → 고품질 재생성·라이브러리 고정(tool/prompt_ref/rights
  기록). 유의: API 는 ChatGPT 구독과 별개 과금, 무입력 사실 생성 금지 유지, 비결정론은
  승인 후 고정으로 흡수. AiImageWorker 는 Phase 2(v1.1.0) 도구.

---

## [v1.0.1] — 2026-08-14

### Added
- **기사·논문 타이포 스페시먼** (Phase 3 첫 슬라이스, Opus 5 위임·검증 통과) —
  `hyperframes/shorts/` 신설: `specimen_typo.html`(1080×1920, 갱지 배경 + 기사 카드
  [실번들 원문·발행처 자체 표기·날짜 칩·마커풍 형광펜·손그림 밑줄/동그라미/화살표] +
  논문 카드[JPE 2019 실인용 + `<확인>` 고무도장]) + `render_specimen.py`(Playwright
  헤드리스 렌더러 — 스타일 프리뷰 시트의 기술 기반) + 갱지 1080×1920 자산.
  검증: 폰트 실로드 확인, 연속 2회 렌더 SHA 동일(결정론), safe area 준수, 카드 overflow 0.
- requirements: playwright 추가.
- 알려진 한계: 형광펜 줄 분할 JS 는 컴포넌트化 시 폰트 로드 훅 필요, 스탬프가 발췌
  마지막 단어에 일부 겹침(배치 규칙 Phase 3 과제).

---

## [v1.0.0] — 2026-08-14

### Changed (BREAKING — GOAL G4 개정, C5.4 MAJOR)
- **G4-10 전면 개정 (사용자 결정)** — 구 조항 "AI 생성 이미지를 기본 영상 자산으로 사용하면
  안 된다" 폐기. 신 조항: **AI 이미지 도구를 자산 제작에 사용할 수 있다**, 절대 조건 3:
  ① 실존 요소는 **실자료 입력 가공만** (무입력 사실 생성 금지) ② 검수 게이트 통과 후
  라이브러리 고정 + 도구·원본·프롬프트 manifest 기록 (C9) ③ 사실 텍스트(자막·수치·라벨)는
  항상 코드 렌더. 결정 사유: ChatGPT 이미지 가공 품질 우위 (사용자 제작 4인물 시트 v2 로
  실증 — 젠슨 황·워시·시진핑·최태원).
- **가공 엔진 승격 (계획 §2.0)**: ChatGPT 이미지 가공 = 1순위, 절차식 engraving_stylizer =
  폴백. 스타일 앵커(검수 통과 시트) 프롬프트 첨부, 렌더 체인은 라이브러리 등록본만 참조
  (렌더 결정론 불변). 실존 인물 AI 가공 묘사의 플랫폼 공개 정책은 업로드 게이트 체크리스트로.
- CLAUDE.md C9 · 07 §2 · 17 §1.7 동기화, 스키마 `LibraryAssetVariant.tool/prompt_ref` 추가
  (additive), 로드맵 Phase 2~7 을 v1.1.0~v1.6.0 으로 재번호.

---

## [v0.45.7] — 2026-08-14

### Changed
- **OpenAI 진영 통합 지도 (계획 §2.1.6)** — 신규 아키텍처 불요: ADDENDUM_04 브리지가 이미
  `backend ∈ {claude, codex}` 이중 지원 + LLMCallRecord 추적. 통합 지점 4 — ① V3 아트
  디렉션 백엔드/A-B(Phase 5 옵션) ② **이종 모델 교차 검증**(G4 강화, 최고 가치 지점 —
  불일치 시 needs_user_confirmation) ③ 비사실 소품 이미지 생성(G4-10 예외 선행, 보류)
  ④ 코드 작성 주체(파이프라인 밖). 불변 경계: 렌더 체인 LLM 무호출, C10 리뷰 절차 부활
  금지, codex CLI 는 사용자 머신 구독 로그인 전제.

---

## [v0.45.6] — 2026-08-14

### Changed
- **스타일 프리뷰 승인 게이트 확정 (계획 §6.0.1, 사용자 결정)** — 제작 명령(향후 텔레그램
  봇 포함)은 바로 렌더하지 않는다: `art_direction.json` → **스타일 프리뷰 시트**(배경·팔레트·
  폰트·인물 자산·섀도 설정·씬 스토리보드·BGM, 정적 HTML→PNG 수 초) → 사용자 승인/리롤/조정
  → 승인본으로만 풀 렌더. 승인된 art_direction 이 곧 렌더 입력이라 검수물=결과물 일치.
  `style_preview_review` 게이트로 review_gates 체계 편입 (Phase 5 구현).
- **OpenAI(codex) 이미지 활용 판단 기록 (계획 §2.1.5)** — 인물 가공·텍스처는 AI 생성이
  아니라 결정론 코드 실행이라 진영 이동의 이득 없음(현행 유지). codex CLI 는 이미지
  생성기가 아님. OpenAI 이미지 생성이 유효한 좁은 지점(비사실 소품·무대 일러스트)은
  G4-10 예외 선행 조건으로 §2.2 와 동일 경계 — Phase 3 후 부족분에 한해 재상정.

---

## [v0.45.5] — 2026-08-14

### Added
- **섀도 문법 3축 구현 완료** (Opus 5 위임, 검증 통과 — 테스트 38건):
  - `shadow_mode="outline"`: scipy 없이 2-패스 분리형 **정확 유클리드 거리변환**으로 실루엣
    균일 팽창 — 마름모/사각 왜곡 없는 매끈한 하드 에지 키라인 (1px 안티에일리어싱만).
  - `shadow_fill="hatch"/"dots"`: 45° 평행선/규칙 격자 도트 패턴 — 섀도 실루엣에 픽셀 단위
    클리핑 (누출 0 테스트 포함).
  - `make_crumpled_paper`: **꾸겼다 편 갱지 절차 텍스처** — 접힘선 부호거리 높이장의 해석적
    기울기 조명(조각 안 평평·크리즈만 각짐) + 잔주름·섬유·티끌, 명도 ±6% 정규화, 결정론.
  - `compose_mono_shadow(paper=Image)` 텍스처 합성 지원, CLI 플래그 확장.
- **4인물 데모** (인물별 배경 파라미터 튜닝): 트럼프(offset+solid)/파월(outline+solid)/
  푸틴(offset+hatch, 프레이밍으로 깃발 제외)/머스크(outline+dots). 권리: 트럼프·파월 PD,
  푸틴 CC BY 4.0(크레딧 필요), 머스크 CC BY-SA 3.0(크레딧+SA 검토 필요) — 라이브러리 등록
  시 rights 기록 의무.

---

## [v0.45.4] — 2026-08-14

### Changed
- **하이브리드 표현 경제 확정 (계획 §1.2.5, 사용자 결정)** — 콜라주는 정체성 레이어(HOOK·
  ACTORS·TURN, 편당 풀 콜라주 씬 2~3개)에만 비용 집중. 실사(기사 캡처·현장 사진)는 재가공
  없이 최소 처리(종이 프레임·테이프·크레딧)로 직접 등장, 차트·지도는 기존 HyperFrames
  산출물에 ChartPlate 스킨만. **전환 문법**: 내용물이 실사/차트여도 "놓이는 방식"은 콜라주
  물성 — 전 씬 톤 통일을 등장 모션이 담당.
- **갱지 배경 토큰 추가 (17 §1.2)** — `paper_crumpled`: 꾸겼다 편 재생지 절차 텍스처
  (`make_crumpled_paper`, 결정론)를 기본 배경 질감으로. 섀도 4변형 데모는 인물 4인
  (트럼프 PD/파월 PD/푸틴 CC BY 4.0/머스크 CC BY-SA 3.0)으로 재제작 중 (Opus 위임).

---

## [v0.45.3] — 2026-08-14

### Changed
- **자산 수집 전략 확정 (계획 §3.0)** — "전부 사전 구축 vs 그때그때"의 답은 하이브리드:
  **코어 셋 사전 구축**(고빈도 인물 ~20인 — 파월·젠슨 황 포함, 로고 ~30종, 국기, 지도 베이스)
  + **온디맨드 수집→검수→라이브러리 영구 등록**(무기·함정·장소·랜드마크 등 롱테일 — 두 번째
  등장부터 무비용). 라이브러리 = 누적 캐시. 렌더는 항상 등록 자산만 참조(재현성 불변).
- **섀도 문법 3축 확장 (17 §1.7.1, 사용자 지시)** — 색(카테고리 액센트 → 엔티티
  `accent_hint` 우선 가능, 씬당 최대 2색) × 형태(offset / **outline** 감싸는 키라인 — 하드
  에지, 블러 금지) × 채움(solid / **hatch** / **dots** 패턴 — 실루엣 클리핑). 스키마에
  `accent_hint`(person/logo)·`usage_count`(승격 판단) 추가 (additive).

---

## [v0.45.2] — 2026-08-14

### Changed
- **인물 스타일라이저 재작업 완료** (Opus 5 위임, 오케스트레이터 육안 검증 통과) —
  `workers/engraving_stylizer.py` 전면 개정:
  - `stylize_mono`: 고대비 듀오톤 (백분위 하이라이트 클리핑 — 전경 14% 잉크 0, midtone
    감마, S-커브). **디프린지** 신기법: 실루엣 밖을 내부 톤으로 인페인트 후 언샤프 →
    검은 테두리·회색 후광 제거.
  - `compose_mono_shadow`: 컷아웃 알파 실루엣을 액센트 색으로 오프셋 합성 (+pad 옵션) —
    17 §1.7 v2 의 "모노톤+컬러 섀도" 런타임 처리 그대로.
  - `stylize_halftone`(45° 규칙 격자 망점) / `stylize_linescreen`(45° 직선 스크린, 굵기
    14단계 양자화·구간 병합) — 변주 옵션. seed 는 격자 위상만 흔듦 (노이즈 아님).
  - 구 stipple/engraving 및 전용 헬퍼 제거. 테스트 29건 재작성 (격자 규칙성·직선성·
    하이라이트 잉크 0·섀도 실루엣 추종·PNG/SVG 결정론). CLI 3회 SHA256 동일 확인.
- 샘플 4종(mono/mono_shadow/halftone/linescreen) 오케스트레이터 검수 — "프로 인쇄물"
  기준 통과, 사용자 검수 대기.

---

## [v0.45.1] — 2026-08-14

### Changed
- **인물 기본 표현 통일 (사용자 결정)** — v0.45.0 판화 샘플 2종 **전면 반려**("완전히 가비지")
  에 따라 §1.7 을 v2 로 개정: 전 샷 스케일 공통 **"배경 제거 컷아웃 + 고대비 모노톤 + 카테고리
  액센트 컬러 오프셋 섀도 + 하단 등장"** (NYT 콜라주 에딧 레퍼런스 그대로). 합성 판화
  (stipple/engraving)는 폐기 — 실패 원인: 확률적 점 = 노이즈로 읽힘, 합성 획은 얼굴 곡률
  미추종, 레퍼런스의 실체는 판화가 아니라 고대비 사진+인쇄 스크리닝. 규칙 격자 스크리닝
  (halftone/linescreen)은 변주 옵션으로만 보유.
- `LibraryAssetVariant.style` 에 mono/halftone/linescreen 추가 (additive), stipple/engraving
  은 신규 생산 금지 주석. L2 #2 EngravedPortrait → ScreenedPortrait(옵션) 교체.

---

## [v0.45.0] — 2026-08-14

### Added
- **Phase 1 완료: 판화 초상 스타일라이저 PoC** (Opus 5 서브에이전트 위임 구현, 오케스트레이터
  검증) — `workers/engraving_stylizer.py` (983줄, numpy+Pillow만):
  - `stylize_stipple`: 지터드 그리드 + 명도 가중 채택 + 반경 비례 — `<circle>` SVG.
  - `stylize_engraving`: 12° 평행 물결 스캔라인(두께·진폭 명도 변조, 6단계 양자화) + 저주파
    flow warp + 암부 크로스해치 — 획별 `stroke-width` `<path>` SVG (draw-on 대응).
  - 공통: 언샤프 국소대비 + 판화용 계조 압축 + 가장자리 플러드필 배경 억제. **seed 결정론**
    (같은 입력+시드 = 바이트 동일 SVG). SVG/PNG 동일 지오메트리 이중 출력 (외부 래스터라이저
    불요). CLI 제공.
  - `tests/test_engraving_stylizer.py` 15건 (계조 반응·결정론·SVG 유효성·단색 잉크·배경 억제).
  - 샘플: 트럼프 2025 공식 초상(퍼블릭 도메인, 위키미디어) → stipple(58k점)/engraving(9.8k획)
    SVG+PNG — 사용자 스타일 선택 대기.
  - requirements.txt 에 numpy/Pillow 추가.
- 알려진 한계 (Phase 2 과제): 배경 제거가 사진 의존적(파라미터 재튜닝 필요), stipple SVG
  2.3MB 는 런타임용 밀도 하향 프리셋 필요, 윤곽 추종 해칭은 후속.

---

## [v0.44.2] — 2026-08-14

### Changed
- **인물 표현 샷 스케일 규칙 확정** (사용자 레퍼런스: NYT 기사 콜라주 에딧) — 17 §1.7 신설:
  클로즈업(화면 높이 ≥40%) = 판화 draw-on / 상반신·단체 = **모노톤 컷아웃 + 카테고리 액센트
  오프셋 섀도 + 하단 등장 트랜지션**(단체는 stagger 120ms). 섀도는 런타임 처리라 라이브러리
  스키마 변경 불요.
- **`ArticleCollageCard` 컴포넌트 #11 추가** — 기사 캡처 + 노랑 형광펜(근거 문장 한정) +
  날짜 칩 + 손그림 화살표 + 인물 컷아웃 걸침. 기사 원문 변조 금지(G4)·발행처 표기 필수.

---

## [v0.44.1] — 2026-08-14

### Changed
- **변주 체계 신설 — "시트는 문법이지 조판이 아니다"** (사용자 지시: 모든 영상이 똑같은
  엘레먼트면 아무도 안 본다). SHORTS_COLLAGE_OVERHAUL_PLAN §6.0 + 17 시트 §1.5~1.6:
  - **V1 시드 변주**: report_id 해시 → 종이 톤·선버스트 각도·컷아웃 기울기·랜섬 조판 (결정론).
  - **V2 콘텐츠 규칙 변주**: 카테고리·데이터 모양·엔티티 수 → 배경 문법 6종 후보군에서 선택
    + 로테이션 규칙(연속 2씬 금지, `projects/style_history.json` 최근 N편 중복 회피).
  - **V3 아트 디렉션 레이어**: 신규 `ArtDirectorWorker`(구독 LLM 브리지, 계획 시점) →
    `art_direction.json` — 시트 어휘(enum) 안에서만 연출 지정, 사실·라벨 필드는 스키마에서
    배제(G4), 렌더는 결정론 유지. V3 미가동 시 V1+V2 폴백.
  - 로드맵 재편: Phase 5(아트 디렉터) 삽입, 오디오/엔드투엔드는 Phase 6~7(v0.50~0.51)로.
    L2 컴포넌트 전 종 변형 2~4종 의무화, Bar 11항(연속 2편 변별) 추가.

---

## [v0.44.0] — 2026-08-14

### Added
- **쇼츠 콜라주 Phase 0 (스펙 확정) 완료** — SHORTS_COLLAGE_OVERHAUL_PLAN §9 로드맵의 첫 Phase.
  - `docs/17_COLLAGE_DESIGN_SHEET.md` 신설: L1 토큰(종이 팔레트·타이포·모션 상수·safe area
    3사 합집합) / L2 컴포넌트 10종 계약 / L3 씬 템플릿 6종(120초 기준) / 스페시먼 계획.
  - `schemas/models.py`: `BundleSectionVideo`/`BundleReportVideo`/`BundleTimelineVideo`
    (VIDEO_BUNDLE_CONTRACT 의 video 블록 정식 모델링 — raw dict 우회 해소, G4-5),
    `AssetSourceRef`/`LibraryAssetVariant`/`LibraryPerson`/`LibraryLogo`/`LibraryFlag`/
    `AssetLibraryManifest`(id 유일성 검증), `SafeArea`/`DesignSheet`. 전부 additive —
    schema_version 1 유지.
  - `config.yaml`: `render.profiles`(briefing 동결 / shorts 1080×1920·90~120초) +
    `tts.profiles`(포맷별 voice — 쇼츠 딕션 톤 세팅 시작점). legacy 키 유지(비파괴).
  - `tests/test_collage_models.py` 5건 + 실번들(analysis_20260814_150031, 섹션 11개
    video 블록 전부) 파싱 회귀 확인. 기존 test_bundle_flow 26건 통과.

### Changed
- `docs/07_VIDEO_STYLE_GUIDE.md` **v2 전면 개정** — 쇼츠 콜라주("수사 파일 콜라주")를 기본
  프로파일로, v1 롱폼 규범은 §7 briefing 동결 프로파일로 승계. 대형 자막·스탬프 라벨·
  이원 모션 체계·검열바 사용 경계 명문화.
- `docs/05_DATA_SCHEMA_SPEC.md` §6 추가 (신규 모델 인덱스, C7 동기화).

---

## [v0.43.8] — 2026-08-14

### Changed
- **레퍼런스 벤치마크 확정 + 실물 프레임 분석** — 사용자 제시 영상 2건의 스토리보드 프레임을
  받아 분석, SHORTS_COLLAGE_OVERHAUL_PLAN §1.0 신설. **최소 기준**(원카AI SK하이닉스 종이
  질감 샘플, `REGLr2rGvgs` 0:35~1:16)은 전 요소가 2D 콜라주 시트 + 절제된 모션이라 결정론
  스택(C안)으로 도달 가능 판정. **상위 기준**(Seedance 2.0 메시 콜라주, `0XUixvTyQCA`)은
  캐릭터 액션·모프가 생성형 전용 → §2.2 하이브리드 옵션(비사실 배경 클립 뱅크 + G4-10 예외
  선행)으로 보류 조건화. 시각 어휘 3종(선버스트·무대 디오라마·검열바)·모션 2종(feTurbulence
  종이 숨쉬기·그레인 루프) 추가.
- **배포 대상 확정: 유튜브 쇼츠 + 인스타그램 릴스 + 틱톡** — 1080×1920 마스터 1개 공용,
  safe area 3사 합집합(상 220 / 하 350 / 우 140 / 좌 60px), Phase 3 합격선을 최소 기준
  동급으로 상향.

---

## [v0.43.7] — 2026-08-14

### Changed
- **음성 톤 사용자 확정 + 실무 검토** — "낮고 차분" → **정확한 인토네이션·딕션, 귀에 꽂히는
  전달** (브리핑체·과장 금지는 유지, 08 §1 은 Phase 0 에서 정식 개정). 실번들
  analysis_20260814_150031 로 검토: 보이스 선택 ~80% / 설정 ~15% / 텍스트 ~5% 레버 배분,
  기구현 opt-in 설정(STABILITY 0.6~0.75, SIMILARITY 0.8, STYLE 0~0.2, SPEAKER_BOOST) 시작점,
  Windows 오디션 절차(intro 2문장 + s1 3문장) 를 SHORTS_COLLAGE_OVERHAUL_PLAN §7 에 명문화.
- **부수 발견**: 현행 `bundle_to_video.py` 는 stakeholder_map / diverging_bar / donut 차트를
  미지원(스킵) — Phase 4 변환기 범위에 donut 매핑 + diverging_bar→bar 정규화 추가.

---

## [v0.43.6] — 2026-08-14

### Changed
- **쇼츠 길이 사용자 확정: 90~120초 (상한 2분)** — SHORTS_COLLAGE_OVERHAUL_PLAN §5 개정.
  45~60초안 대비 섹션 2개 + 타임라인 + 검증 라벨 구분 여유 확보. 문장 상한 12→24,
  씬 시간 예산 120초 기준 재배분(TURN 을 마지막 10초 이전 배치로 완주율 리스크 상쇄),
  Shorts Collage Bar 9항 갱신, 결정 목록 #1 확정 처리.

---

## [v0.43.5] — 2026-08-14

### Added
- **쇼츠 × VOX 콜라주 전면 개편 계획 수립** — `docs/SHORTS_COLLAGE_OVERHAUL_PLAN.md` 신설
  (v0.44~v0.50 사이클 SSOT). 사용자 지시: 전반 흐름(agents_reviewer 번들 → 수정·보완·최적화 →
  영상)은 유지하되 ① 쇼츠(1080×1920) 기준 전환 ② VOX 풍 콜라주·컷아웃·포토 몽타주·랜섬노트
  타이포 ③ 흑백 line engraving/stipple 판화 인물 ④ 인물·CI·국기 자산 라이브러리 사전 구축
  ⑤ voice key 교체 ⑥ BGM 체계화. 핵심 결정: 힉스필드류 생성형 영상 미채택(G4-10 유지),
  판화 초상은 실사진의 절차적 스타일라이즈(결정론 SVG), 제작 방식은 "사전 자산 라이브러리 +
  HyperFrames 합성"(C안), briefing 컴포지션 개조 대신 `hyperframes/shorts/` 신규 컴포지션.

---

## [v0.43.3] — 2026-07-12

### Changed
- **SK하이닉스 뉴욕 상장 브리핑 — ElevenLabs 실합성 내레이션 반영** — 37문장 합성,
  실측 길이 기준 씬 13개 재시계 (total 262.3s 추정 → 251.27s 실측). auto.html /
  cuesync_auto.json / auto_narration.mp3 갱신. sankey 씬 포함 첫 유성(有聲) 산출.

---

## [v0.43.4] — 2026-07-12

### Fixed
- **TTS 실합성 검수 2차 (TTS-AP-058~063)** — 첫 유성 렌더 청취 피드백 6건 구조 조치:
  - **숫자 연음**: `num_to_sino_kr` 음절 사이 공백 제거 — "168"→"백육십팔"(붙임)로
    [뱅뉵씹팔] 연음 유도(공백은 [배규씹팔]로 끊겼음). 단위어 경계 공백만 유지.
  - **소수점**: "13.1%"→"십삼쩜일 퍼센트" — 소수점 "쩜" 무공백, 소수부 자릿수별
    낭독(`_decimal_tts`). 기존 " 점 " 공백(반박자 쉼) 폐기.
  - **절단 낭독**: 자막은 `clip` 절단본, 음성은 완결 문장 분리(`tcue(tts=...)`).
    `tts_of` 가 "…"/접속꼬리 제거 — 말이 중간에 끊기는 현상 해소.
  - **날짜/티커**: 슬래시날짜(7/13→칠월 십삼일), 신호명 앞 중복 날짜 제거,
    티커·약어 사전(SKHY/ETF/ADR/HBM/TSMC 등).
  - **경어체 순서 버그**: `_POLITE_TAIL` 일반 폴백을 끝으로 — "본다"→"봅니다" 복구.
  - 계약 narration_tts 경로도 `tts_of` 로 승격(소수·날짜·말끝까지 커버, 멱등).
- **BGM 누락**: 재합성 표준 절차에 `--bgm`+`--music-credit` 상시 포함(TTS-AP-063).

---

## [v0.43.2] — 2026-07-12

### Changed
- **sankey 노드 막대 모서리 각지게** (사용자 피드백) — `buildSankey` 노드 rect 의
  `rx:5` 제거. 둥근 끝이 리본 접합부에서 어색하게 보이던 것 해소.

---

## [v0.43.1] — 2026-07-12

### Changed
- **C10 외부 코드 리뷰(codex review) 절차 완전 폐지** (사용자 결정) — 프로젝트 극초반
  codex 코워킹 실험용 절차였음. CLAUDE.md C10 을 폐지 스텁으로 교체(과거 문서의
  참조 번호는 유지), `docs/REVIEW_PROMPT.md` 삭제, 살아있는 지시 참조 3곳 정리
  (NEXT_SESSION_PROMPT 진행 규칙 / HANDOFF 헤더 depends_on / 로드맵 Phase 6 DoD).
  DEVLOG·CHANGELOG·HANDOFF 본문의 과거 실행 기록은 이력으로 보존 (append-only).

---

## [v0.43.0] — 2026-07-12

### Added
- **sankey 씬 타입 신설** — 자금/물량 흐름 배분 차트(`type=="sankey"`)의 영상화.
  실번들(SK하이닉스 뉴욕 상장, v8.3.6)의 "265억달러 조달금액의 흐름"이 씬 없이
  조용히 버려지던 것을 정식 파이프라인에 추가 (C0: 정적 SVG 폴백 대신 애니메이션 재렌더).
  - `scene_kit.js: buildSankey` — 링크 방향에서 깊이(컬럼) 전파 계산, 스루풋 비례
    노드 막대/리본 폭, 컬럼별 세로 중앙 스택, 플레이트 라벨(첫 컬럼 왼쪽/끝 컬럼
    오른쪽/중간 막대 위). 리본은 prepDraw 로 draw-on 준비.
  - `auto_builder.js: BUILDERS.sankey` — 소스 노드 등장 → 깊이별 스테이지로 리본이
    왼→오로 차오르고(흐름 입자 1회 비행) 닿는 순간 행선지 점등. provenance 가
    official 이 아니면 "흐름도 · 분석 추정" 태그 (geo 씬 관행 승계).
  - `bundle_to_video.py: norm_sankey` — 참조 무결성(양 끝 노드 존재)·양수 값·자기
    루프 배제 검증, 라벨 18자 클립. cue 2건: 도입 + 최대 유입 종착지("가장 굵은
    줄기는 {label} 쪽으로").
  - `--preview-charts` 에 합성 sankey 케이스(3단 7노드, inferred 태그 검증).

---

## [v0.42.2] — 2026-07-08

### Changed
- **IMAGE_BUNDLE_CONTRACT 확정 + §3.1-a 동기화** — producer(agents_reviewer v8.3.5)
  emit 구현 완료 통보 반영. cleared 의 의미가 "검증된 재사용 라이선스"에서
  **"출처표기(credit)로 갈음한 자체 사용"**으로 개정됨(자체 브리핑 영상 한정).
  계약 사본에 §3.1-a·따름 조건(credit 화면 노출 필수, 용도 한정)·인물 필터 위임을 반영.
- **credit gate 추가** (`fetch_photos`) — cleared 인데 credit 이 비면 소비측도
  거부(스킵+사유 기록). §3.1-a 의 법적 전제(출처표기)가 없는 사진은 사용하지 않는
  fail-closed 이중화. photo 씬 우하단 `사진 · {credit}` 노출은 게이트로 항상 보장.

---

## [v0.42.1] — 2026-07-08

### Added
- **사진 포함 데모 번들** (`samples/skt_aidc/`) — 실번들(SKT AIDC, v8.3.3)에 합성 데모
  사진 3장(데이터센터 복도/GPU 보드/산업단지 야경, PIL 절차 생성·"합성 샘플" 명시)을
  images[]+image_refs 로 연결. 한 줄 실행으로 photo 씬 3개가 든 144초 브리핑 조립 확인
  (s1 야경 / s2 데이터센터 / s8 GPU — 계약 나레이션 30문장 승계).

### Fixed
- **빈 closing 실번들 크래시 2건** — v8.3.3 실번들은 `report.closing=""` 가 흔한데
  `build_closing`/클로징 cue 가 `sentences("")[0]` 로 IndexError. pull_quote → closing →
  deck → headline 순 폴백으로 수정.

---

## [v0.42.0] — 2026-07-08

### Added
- **IMAGE_BUNDLE_CONTRACT** (`docs/IMAGE_BUNDLE_CONTRACT.md`, 제안) — agents_reviewer 가
  보도 사진을 `images[]`(image_id/url/caption/credit/**rights_status**/license/source_id/focus)
  로 emit 하고 `sections[].image_refs`(기존 필드)로 연결하는 계약 초안. additive,
  schema_version 1 유지. **rights_status=cleared 만 영상 삽입** (G4-8/C9).
- **소비측 선행 구현 (v0.42.0)**:
  - `schemas/models.py`: `BundleImage` + `ReportBundle.images` + image_refs resolve /
    중복 id 검증 (fail-closed).
  - `bundle_to_video.py: fetch_photos()` — cleared 만 다운로드(12MB 캡·타입 검사),
    로컬 자산화(`assets/photos/{report_id}/`), 실패는 스킵+로그, 전 건
    `photos_manifest.json` 권리 기록(C9). 로컬 경로 url 지원(테스트/오프라인).
  - 씬 조립: 사진 있는 섹션의 스테이트먼트를 **photo 씬으로 승격** (같은 sid →
    계약 나레이션 cue 그대로 승계).
  - `auto_builder.js: BUILDERS.photo` — 풀블리드 + **Ken Burns**(focus 힌트) +
    상/하 스크림 + key takeaway 오버레이(em accent) + 우하단 캡션·"사진 · credit".
  - `--preview-charts` 에 photo 케이스(로컬 SVG 플레이스홀더, 네트워크 불필요).
- `.gitignore`: `hyperframes/briefing/assets/photos/` (빌드 산출물, 커밋 금지).

### Notes
- agents_reviewer 쪽 emit 구현 대기 — 계약 본문은 사용자가 전달. images 부재 시
  기존 동작 그대로(하위 호환, 실측 20개 번들 전부 통과).

---

## [v0.41.2] — 2026-06-17

### Fixed
- **`table` 씬 자막 침범·정렬 깨짐** — 표가 `top:316` 에서 높이 제한 없이 행을 쌓아
  ~980px 까지 흘러내려 하단 자막바(bottom 96 → ~884)·scrim(y850) 을 덮었다(사용자 보고).
  표를 **안전 밴드 300~812px 에 가두고**, 행 높이를 행 수에 맞춰 자동 축소(34~76px),
  폰트를 행 높이·열 수에 맞춰 산정. 셀을 고정 높이 1줄(nowrap + ellipsis)로 바꿔
  좌우 정렬·행 높이 불균일 해소. (`auto_builder.js: BUILDERS.table` 레이아웃 재작성)

---

## [v0.41.1] — 2026-06-17

### Added
- **BOM R&D 마스터 브리핑 번들** (`samples/bom_rnd/bom_rnd_master.bundle.json`) — "차트/표
  템플릿 밖" 분석 보고서(배터리 셀 BOM 아키텍처)를 정식 `report_bundle` 로 손수 변환한
  샘플. 한 줄(`bundle_to_video.py`)로 109초·11씬 브리핑이 조립됨:
  title → 타임라인(metro) → 인용 → 원가 막대 → **표 2종(OCML vs E-BOM / 검사 매핑)** →
  키포인트 → 쟁점(원가팀 vs 설계팀 교착) → 신호 → 클로징. 나레이션 20문장 자동 채택.
  v0.41.0 의 신규 `table` 씬을 실제 보고서 데이터로 처음 구동하는 fixture.

---

## [v0.41.0] — 2026-06-17

### Added
- **HyperFrames `table` 씬 타입** — 비교표·매핑표(OCML vs E-BOM, 반제품별 검사 매핑 등)를
  정식 파이프라인(`bundle_to_video.py` → `auto.html`)에서 영상화. 차트 family 밖이라
  영상화 못 하던 표를, 헤더 등장 후 **행 순차 stagger**(GSAP) + 강조 행(highlight) accent
  바/배경으로 재렌더 — "정적 표를 박는 것"(C0 금지)이 아닌 읽기 흐름이 있는 표.
  - `auto_builder.js`: `BUILDERS.table` 신설 (인라인 스타일 + 테마 CSS 변수, `index.html` 미접촉).
    셀 선두 기호로 의미색 자동: ✓●→sage / ✗✘✕→oxide / ○→faint.
  - `bundle_to_video.py`: `build_tables(charts)` + 씬 조립 배선. `type=="table"` 차트
    (`data:{columns,rows}`)를 표 씬으로 변환. chip "표", 강조 행 기반 cue.
  - `preview_charts()`: 합성 table 케이스(OCML vs E-BOM) 추가 → `--preview-charts` 로 즉시 검수.

### Fixed
- **`--preview-charts` 복구** — `preview_charts()` 가 호출하던 `tcue` 가 메인 빌드 함수 안에만
  중첩 정의돼 `NameError` 로 갤러리 생성이 깨져 있었다(기존 결함). preview 스코프에 동일한
  `tcue` 를 정의해 복구. (table 씬 검수 경로가 이 함수에 의존)

### Notes
- 폐기된 Remotion 에 잘못 만든 v0.41.x 표 작업(이전 동일 버전번호)은 직전 커밋에서 revert 됨.
  본 v0.41.0 이 HyperFrames 기반의 "진짜" table 구현이다.
- 외부 코드 리뷰(C10)는 사용자 지시로 이번에는 생략(나중에 렌더러 리뷰로 갈음).

---

## [v0.40.5] — 2026-06-13

### Fixed (3차 검수)
- **"8000톤급" 발음** "톤급"→경음화 "톤끕" (pronounce.json). 음성만, 자막은 유지.
- **AUKUS 표기**: 번들 "오커스/오커스(AUKUS)" → 화면 "AUKUS"(영문),
  음성 "오커스"(pronounce). normalize_display + 사전 분리.
- **전 cue tts 발음 사전 최종 패스**: 계약 narration_tts(톤급 등)도 사전 적용
  (멱등) — 이전엔 템플릿 cue 만 거쳐 계약 tts 의 톤급/AUKUS 미보정.

### Changed (파이프라인)
- `--bgm=<path>` 값이 재합성 경로(build_auto_narration)로 정확히 전달 —
  `--narration=synth --bgm=<music>` 한 명령으로 재합성+외부 BGM 더킹.
- `--music-credit="..."` 신설 — 출처 라인에 음악 크레딧 자동 추가(CC BY, C9).
- BGM 기본 음량 -30 LUFS(조용한 배경, 사용자 요청).

### Note
- 음성 반영(물러설 수 없는/팔천 톤끕/오커스)은 재합성 1회 필요 — 기존 합성본은
  수정 전이라 그대로. 자막·표기(AUKUS)는 재렌더로 즉시 반영.

---

## [v0.40.4] — 2026-06-13

### Fixed
- **자막 ↔ 출처 라인 겹침** (사용자 보고): 출처/크레딧 라인이 자막과 같은 높이라
  긴 자막이 닿음 → 화면 맨 아래(bottom 26px, z 36)로 내려 세로 분리. 자막 하단
  979px < 출처 상단 1015px 확인.
- **"물러설 한계선" 비문 안전망**: 번들 narration 의 "물러설/양보할 {한계선|선
  …}" 에 누락된 "수 없는" 을 변환기가 자동 보정(fix_phrasing). A 가 source 에서
  못 고친 분의 B측 방어 — narration/highlights/tts 전 경로 적용. (자막은 즉시
  교정, 음성은 다음 재합성 시 일치.)

---

## [v0.40.3] — 2026-06-13

### Added
- **외부 BGM 적용** — Chris Zabriskie "The Life and Death of a Certain K.
  Zabriskie, Patriarch" (YouTube 오디오 보관함, CC BY 4.0). 사용자 요청
  "조용한 앰비언트 배경" → -30 LUFS(내레이션 대비 -9dB) + 사이드체인 더킹 +
  페이드. 영상 출처 라인 + RIGHTS.md 에 CC BY 출처 표시(의무).
- 미사용 후보곡 2개(Take Off…, Drone in D) 추적 해제 — repo 비대화 방지.

---

## [v0.40.2] — 2026-06-13

### Changed
- **BGM 외부 음원 모드** (사용자 평가 "합성 베드는 기계음·멜로디 없음"):
  합성 베드를 폴백으로 강등, 라이선스 음원을 기본 경로로. `--bgm=<music.mp3>`
  = 외부 음원(권장), `--bgm` = 합성(폴백). make_bgm.make_bgm_external —
  음악을 영상 길이에 루프/트림 + 인/아웃 페이드 후 더킹. cuesync.audio 가
  실제 사용 트랙을 가리키도록.
- `assets/audio/bgm/` + RIGHTS.md 신설, 음악 파일은 .gitignore (C9 — 라이선스
  음원 커밋 금지, RIGHTS.md 만 추적). auto.html 은 깨끗한 내레이션으로 복구.

---

## [v0.40.1] — 2026-06-13

### Fixed
- **BGM 무음 사고** (사용자 보고 "BGM이 아예 없다"): 베드가 -44dB 로 생성되는데
  duck_mix 가 또 -21dB 고정 곱을 적용해 ~-65dB(무음)가 됨. loudnorm 으로 베드를
  목표 음량(-23 LUFS)에 정규화한 뒤 더킹하도록 수정 — 생성 레벨과 무관하게
  일정한 가청 음량. 정적 구간 -65dB → -32dB 로 가청 복구.

---

## [v0.40.0] — 2026-06-13

### Added
- **배경음악 (BGM)** — 외부 음원 없이 자체 생성 (MINOR):
  - `hyperframes/scripts/make_bgm.py` — ffmpeg lavfi 사인 합성으로 Cm 계열
    저음 앰비언트 베드 생성 (서브 C2 + C3·Eb3·G3·Bb3, 느린 트레몰로, lowpass
    540Hz 다크, 공간 에코, 5s/6s 페이드). 결정론·권리 자체생성 (C9).
  - 사이드체인 더킹 믹스 — 내레이션 들릴 때 BGM 자동 -21dB 하강, 말 사이 복귀.
    내레이션은 원음. lowpass 로 음악을 저음역에만 두어 말 대역 비움.
  - `--bgm` 플래그 (bundle_to_video / build_auto_narration) — narration 합성
    뒤 자동 믹스 + cuesync audio 경로 갱신. 한 줄로 BGM 영상.
  - flags/RIGHTS.md 에 BGM 권리 기록 (자체생성 = rights_clear).

---

## [v0.39.1] — 2026-06-13

### Fixed (2차 음성 영상 검수 반영 — 렌더링 측)
- **tts_of 전면 강화**: em대시(—)·가운뎃점(·)·화살괄호(<>)를 음성에서 쉼표/제거,
  ISO 날짜(2026-07-31)→"7월 31일", 고유어 수사("5가지"→"다섯 가지"),
  NCG→엔씨지. 날짜를 숫자로 읽던 사고·"오 가지" 사고 해소.
- **josa 적용**: "시각 A과"→무의미 폴백 제거(진영명 있을 때만), geo 마커
  "평양 — 북중 정상회담" → "평양에서는 북중 정상회담이 있었습니다"
  (정규식 버그로 빈 문자열 매칭하던 것 수정).
- **논설체→경어체** `to_polite`: versus 카드/cue 가 contradictions 원문을
  그대로 읽어 반말("…정책 전환이다")로 나오던 것 → "…전환입니다".
- **sentences() 분할 버그**: 바 "다 "(보다·한다 중간)를 문장 경계로 오인해
  "…침묵보다"에서 절단되던 것 → 구두점(.!?) 뒤에서만 분할.
- **em대시 전 cue 제거**: 모든 템플릿 cue 의 "—"→ 자연 연결어. "분기점"→"갈림길".
- **표기 정규화**: "장보고-엔"→"장보고 N"(표시) + "장보고 엔"(발음).

### Changed
- **스테이트먼트 씬 재디자인** (10p~ 퀄리티 붕괴 지적): 빈 하단 → 수직 중앙
  정렬 + 카드형 띠(액센트 보더) + 대형 따옴표 마크. 좌측 슬라이드 stagger.

---

## [v0.39.0] — 2026-06-13

### Added
- **지도·관계망 자동 소비 (옵션 E 완성, MINOR)** — 개정 계약 첫 번들
  (동북아 핵잠, analysis_20260613_010946)로 e2e 검증:
  - `build_basemap.mjs` 다권역판 — mideast + **neasia**(한국·북한·일본·중국·
    러시아·몽골·대만) 사전 계산 + **투영 메타(.meta.json)** 출력. 변환기가
    파이썬 메르카토르로 임의 lon/lat 를 px 투영, 마커 bbox ⊂ 권역 bbox 로
    베이스맵 자동 선택 (미지원 권역은 geo 씬 생략).
  - `norm_map` → **geo 씬**: 권역 실측 지도 + 마커(value 플레이트) +
    아크(kind 색·weight 굵기·label_t 위치, flow 아크는 헤드 비행) + 번들
    legend + provenance 비공식 시 "분석 추정" 태그 (G4).
  - `norm_network` → **geonet 씬**: 최다 연결 노드 중심 + 원형 배치, 국기
    노드(ISO 매핑, 동북아 5개국 추가 — flag-icons MIT), 하이브리드 라우팅·
    회피·흐름 펄스 전부 재사용.
  - timeline.video 첫 실소비 + 서펜타인 타임라인 첫 실전 (11분기점).
- `samples/neasia2026/` — 개정 계약 검증 번들 보존.

### Fixed
- geo 마커 note·네트워크 role 없을 때 플레이트 한 줄 처리, 아크 라벨 label_t.

---

## [v0.38.4] — 2026-06-12

### Changed
- `docs/VIDEO_BUNDLE_CONTRACT.md` 개정판 동기화 — 1차 음성 검수 합의 반영
  (narration ≤ 75자, 풀어쓰기/날짜 조사/제목 낭독 금지/발음 강화,
  timeline.video 신설). agents_reviewer A 패키지와 정합.

---

## [v0.38.3] — 2026-06-12

### Fixed
- **평서문 끝 올림 억양** (사용자 검수): 문장 낱개 합성 시 모델이 문맥 없이
  억양을 추측하던 것 → ElevenLabs `previous_text`/`next_text` request-stitching
  으로 앞뒤 문장 전달 (synth_one 확장 + auto 내레이션 적용). .env 권장값 갱신
  (STABILITY 0.6~0.75, STYLE 0~0.15) — 설정 레버와 이중 대응.

---

## [v0.38.2] — 2026-06-12

### Fixed (1차 음성 영상 사용자 검수 반영 — 렌더링 측)
- **템플릿 cue 전면 재작성**: 제목/라벨 verbatim 낭독 제거(타임라인 도입부 중립
  문장화), 분기점 cue "{날짜}, {라벨}" → "{M월 D일}에는 {라벨}이/가
  있었습니다" (받침 기반 조사 선택 `josa`).
- **템플릿 cue TTS 자동 표기**: 전 템플릿 cue 에 tts 필드 자동 생성
  (`tts_of`) — 날짜 "6월 5일"→"유월 오일"(유월/시월 불규칙 포함, "육 월 오 일"
  끊어 읽기 방지), 수사+단위 고유어("7개"→"일곱 개"), 소수점 "9.2"→"구 점 이",
  +/− 부호, 발음 사전 적용. pronounce.json 에 경음화(해지꿘 등)·영문
  (스페이스엑스/아이피오 등) 항목 추가.
- **숨소리 제거**: 문장별 합성 mp3 꼬리 후처리 (−38dB 무음·흡기음 컷 + 80ms
  페이드아웃, 역방향 트릭) — 실측 커서 조립이라 sync 자동 유지. .env.example 에
  voice 튜닝 가이드.
- **자막 한도 58→75자** (계약 개정 합의값) + 62자 초과 cue 폰트 자동 축소
  (37→33px, 2줄 유지).

### Added
- **timeline.video.narration 소비** (계약 확장) — 타임라인 씬도 보고서 측
  대본으로 교체 가능. 없으면 개선된 템플릿 폴백.
- **미니 캘린더 패널** (검수 요청): 타임라인(계단/수평축) 우측에 월간 캘린더 —
  분기점 날짜에 국면 색 도트, 진행에 맞춰 달이 넘어가는 연출. 전 스텝이 완전한
  날짜일 때만 표시, 충돌장 등록으로 라벨 회피 유지.

---

## [v0.38.1] — 2026-06-12

### Added
- **내레이션 파이프라인 (auto 컴포지션)** — 음성이 영상의 시계가 됨:
  - `hyperframes/scripts/build_auto_narration.py` — cue(text/tts)별 ElevenLabs
    합성 → **실측 커서 조립** (조각별 실측 길이 누적 = cue 시각, mp3 프레임
    패딩 드리프트 원천 차단 — 최초 구현은 목표시각+무음 방식으로 2.9초
    드리프트 발생, v0.34.8 교훈 재적용) → cuesync_auto.json + 단일 mp3.
  - `bundle_to_video.py --narration=synth|estimate` — 1차 변환 → 합성 →
    cuesync 재시계 2차 변환 + `<audio>` 트랙 주입(demo 계약)을 한 줄로.
    `--cuesync=path` 단독 적용도 지원.
  - `--estimate` 모드: API 없이 글자수 기반 길이 추정 + 무음 mp3 — sync
    메커니즘 검증용 (본 환경 e2e: 12씬 118초 → 음성 페이스 207초 재시계).

---

## [v0.38.0] — 2026-06-12

### Added
- **영상 필드 계약 소비 구현 (옵션 C 2차 완성, MINOR)** — agents_reviewer 가
  계약(docs/VIDEO_BUNDLE_CONTRACT.md)대로 번들에 실어 보낸 video 필드를 영상이
  실제로 사용:
  - **내레이션 cue 교체**: sections[].video.narration + report.video
    intro/outro_narration 을 해당 씬 시간창에 균등 배치 — 템플릿 문장 대체
    (SpaceX 번들 기준 32문장 채택, 템플릿 17건 대체). narration_tts 는 cue.tts
    로 보존 (음성 합성용).
  - **검증기 (G4)**: narration/highlights 의 모든 수치 토큰을 번들 직렬화
    말뭉치와 대조 — 불일치 문장 폐기 + 템플릿 폴백.
  - **스테이트먼트 씬**: 차트 없는 서술 섹션의 highlights 를 대형 세리프
    타이포(순차 등장 + emphasis 액센트)로 — 서술 전용 섹션 누락 해소.
  - versus 진영명 자동 추출 ("A인가, B인가" 제목 패턴), 쟁점/신호 섹션 매칭
    확장, 마켓/시그널 씬에 섹션 연결.
- 테마 별칭 (forest_sage→forest_archive, midnight_indigo→midnight_navy).
- `samples/spacex2026/` — 계약 구현 첫 번들 보존.

### Fixed
- 간트: 월 단위 날짜(YYYY-MM) 허용, 장기 범위에서 분기/연 눈금 자동 전환 +
  기간 라벨 연도 표기 (3년 임대에서 월 라벨 도배되던 문제).
- 스캐터: 좁은 범위(0~1) 눈금 소수 표기, accent→hi 매핑, 라벨 괄호 제거 +
  플레이트 줄바꿈 활용.

---

## [v0.37.2] — 2026-06-12

### Added
- `docs/VIDEO_BUNDLE_CONTRACT.md` — agents_reviewer 와의 영상 필드 계약 초안.
  sections[].video (narration/narration_tts/highlights/emphasis) +
  report.video (intro/outro_narration). 목적: ① cue 템플릿 문장 탈피 (대본
  생성을 보고서 작성 주체로 이동, 영상 쪽 LLM 무호출 유지), ② 차트 없는
  서술 전용 섹션의 영상 누락 해소 (스테이트먼트 씬). 사용자 결정 (옵션 ③).

---

## [v0.37.1] — 2026-06-12

### Added
- **잔여 차트 유형 5종** (NEXT_SESSION_PROMPT 옵션 B 잔여분, 사용자 요청):
  - SceneKit `buildStackedBars` — 가로 누적 막대 (세그먼트 좌→우 성장 + 범례
    pill + 행 합계), `buildWaterfall` — 증감 브리지 (부유 컬럼 + 점선 커넥터 +
    상승/하락/절대값 3색), `buildScatter` — 이변량 분포 (축·눈금 + 대각 기준선
    draw-on + LabelField 충돌 회피 포인트 라벨), `buildHeatmap` — 행×열 강도
    (단색/다이버징 자동 + 대각 웨이브 리빌 + 강한 셀 값 표기), `buildGantt` —
    일정 레인 (월 눈금 + phase 색 + "오늘" 라인 + 막대 성장).
  - auto_builder 씬 타입 5종 + 변환기 정규화기(`norm_*`, 복수 스키마 허용:
    parts/segments/series, kind/type, dict/list 히트맵) + 씬 플랜 자동 통합.
  - `--preview-charts` — 합성 데이터 갤러리 컴포지션 생성 (시각 회귀 픽스처,
    `hyperframes/briefing/preview_charts.html`).

---

## [v0.37.0] — 2026-06-11

### Added
- **타임라인 시각화 5유형** (사용자 요청): 계단(ladder)·수평 축(axis)에 더해
  **서펜타인**(2단 S자 — 분기점 11개↑), **수직 레일**(긴 설명형 라벨),
  **메트로**(국면 구간 색 노선도 — 미래 비중 40%↑) 신설. 변환기가 데이터
  성격(국면 조합/개수/라벨 길이/미래 비중)으로 자동 선택, `--timeline=` 강제.
- **컬러 테마 5종** (`assets/themes.js` + CSS 토큰화): ink_brass(디폴트),
  graphite_slate(앰버 — agents_reviewer 동명 테마 자동 매칭), midnight_navy
  (아이스 블루), forest_archive(민트 그린), **paper_oxblood(라이트 — 신문
  인포그래픽)**. 번들 theme.id 일치 시 자동 적용, `--video-theme=` 강제.
  의미색(국면/마켓)은 적용된 테마 변수에서 런타임 파생.
- **미개발 유형 선반영**: 슬로프 차트 씬(ch-10 사용 — 좌→우 변화선 + 최대
  변화 하이라이트), **도넛 차트 빌더**(구성비 — 세그먼트 draw + 리더 라벨,
  데이터 도착 시 즉시 사용 가능), **인용 인터스티셜 씬**(pull_quote → 대형
  세리프 한 장, 숫자 자동 강조).
- 반도체 번들 자동 영상: 9씬 89초 → **11씬 106초** (인용·슬로프 추가,
  graphite_slate + 서펜타인 자동 선택).

---

## [v0.36.1] — 2026-06-11

### Added
- **씬 라이브러리 확장** (사용자 피드백 "단조롭다 + 화면 수 적다 + 계단 타임라인
  매번은 별로"):
  - SceneKit `buildAxisTimeline` — 수평 축 타임라인 (중립 시계열용). 변환기가
    **crack+present 공존(에스컬레이션 서사)일 때만 계단**, 아니면 수평 축 자동 선택.
  - SceneKit `buildCandleChart` — 일봉 캔들 (가이드라인 + 우측 가격축 + 종가 라인).
  - SceneKit `buildBarPanels` — 가로 바 패널 1~2개 (최댓값 하이라이트 + 카운터 +
    note). 같은 단위의 마지막 바 차트 2개는 듀얼 패널로 자동 묶음 (두 회사 목표가).
  - auto 씬 "signals" — 관측 신호 카드 (deadline 칩 + `<미검증>` 태그, G4).
- 반도체 번들 기준 자동 영상이 **5씬 53초 → 9씬 89초** (candle/bars×2/signals 추가).

### Fixed
- **렌더러 빈 화면 사고**: hyperframes 렌더 세션이 body 끝의 외부
  `<script src>` 를 실행하지 않아 v0.36.0 의 auto.html 이 53초 내내 빈
  프레임으로 인코딩됨 (로컬 Chromium 검증과 렌더 결과 불일치). 변환기가
  auto_builder.js 를 **인라인**으로 박도록 수정 (SSOT 는 assets 파일 유지).
- 듀얼 바 패널 cue 가 단위 스케일이 다른 두 패널을 섞어 비율(19.0배)을 내던
  버그 → 패널별 상단/하단 비율로 교정.

---

## [v0.36.0] — 2026-06-11

### Added
- **번들 → 영상 자동 변환 1차** (NEXT_SESSION_PROMPT 옵션 C, MINOR):
  - `hyperframes/scripts/bundle_to_video.py` — agents_reviewer report_bundle 을
    읽어 씬 플랜(타이틀/타임라인/쟁점/가격/클로징)·cue·테마를 결정론 추출,
    `hyperframes/briefing/auto.html` 생성. **데이터에 있는 씬만 조립** —
    이번 번들(반도체 분석)은 지도·행위자가 없으므로 해당 씬 없음.
  - `hyperframes/briefing/assets/auto_builder.js` — DATA 주도 제네릭 컴포지션
    팩토리 (씬 조건부 생성 + 마스터 타임라인 + cue). CSS 는 briefing/index.html
    <style> 재사용 (테마 SSOT).
  - 번들 테마 토큰(accent/up/down) → CSS 변수 오버라이드 (graphite_slate 검증).
  - 헤드라인 자동 줄바꿈+마지막 줄 강조, 타임라인 13→7 분기점 샘플링(비과거
    우선), contradictions → 강세/보수 카드(다수설/소수설 + 게이지), line 차트
    → 마켓 카드(%·kind 자동 분류), pull_quote 숫자+단위 자동 강조(em),
    confidence → 신뢰도 박스, 출처 라인 자동 구성.
- SceneKit `buildProfileCards` 게이지 축 라벨 파라미터화 (자제/확전 →
  임의 축, 예: 신중/강세).
- `samples/semicon2026/` — 검증에 사용한 실제 번들
  (analysis_20260611_130642_9f7fbb749d) 보존.

---

## [v0.35.6] — 2026-06-11

### Fixed
- **링크의 국기/플레이트 간섭 제거** (사용자 보고 "선들이 국기에 가려지거나
  간섭되면 안 될 것"): buildNetwork 라우팅에 회피 탐색 추가 — 곡선은 bend×방향
  8후보, 직각은 엘보 위치 5후보(+곡선 폴백 6후보)를 22px 샘플링으로 검사해
  ① 노드·플레이트 모두 회피 → ② 노드만 회피 순으로 선택. 스테이지 밴드 이탈
  후보는 기각. 이름 플레이트 배치를 링크보다 먼저로 재배열(회피 대상 확정).

---

## [v0.35.5] — 2026-06-11

### Changed
- **하이브리드 링크 라우팅** (사용자 결정 "원거리 지원/영향은 곡선"):
  근거리(인접 관계) = 라운드 직각, 장거리 = 완만한 위쪽 아치(거리 비례 bend).
  엔진 기본은 거리 임계값(430px) 자동 판별 + 링크별 `curve` 강제 오버라이드.
  브리핑 데이터: 미국발 관계 3건은 대양 건너 투사 의미로 곡선 강제,
  현지 관계(헤즈볼라↔이스라엘/레바논)는 직각 유지. 흐름 펄스는 두 라우팅
  모두에서 동일 작동.

---

## [v0.35.4] — 2026-06-11

### Changed
- **연결선 직각 라우팅** (사용자 요청 "각진 부분에 라운드가 있는 직각 선, 단정하게"):
  SceneKit `orthoPath` 신설 — H-V-H / V-H-V 엘보 + 라운드 코너(Q 베지어),
  노드 가장자리 stub. 네트워크 링크가 직선 사선 → 라운드 직각으로.
- **흐름 펄스 애니메이션**: 링크 draw 완료 후 밝은 세그먼트가 s→t 방향으로
  경로를 순환(2.4s × 3바퀴) — 영향을 주고받는 방향성 시각화. 타임라인 내
  tween 이라 시킹 안전.
- **국기 풀블리드**: 노드 원 클립 r-3 → r-1 + 잉크 오버레이 제거, 프로필 카드
  국기 82px — 도형 안에 꽉 채움 (사용자 요청).

---

## [v0.35.3] — 2026-06-11

### Added
- **실측 베이스맵** (날리지식 패턴 ⑤, NEXT_SESSION_PROMPT 옵션 E 첫 단):
  `hyperframes/scripts/build_mideast_map.mjs` — world-atlas(Natural Earth 50m,
  PD) → 메르카토르 사전 계산 → `assets/mideast_map.js` (19개국 path + 지명 px,
  52KB). 런타임 d3 의존 없음 (결정론 유지).
- SceneKit `buildBasemap` — 잉크 톤 실측 지형 + 당사국 하이라이트 + 헤더 밴드
  보호 상단 페이드 마스크.
- **국기/인물 노드** (날리지식 패턴 ③, 사용자 레퍼런스): `buildNetwork` 재작성 —
  지오 앵커(앵커 점 + 점선 리더 + 노드 충돌 회피 배치) + 원형 클립 국기/이미지
  노드 + 이름 플레이트. 프로필 카드 모노그램에도 국기 적용.
- `assets/flags/` — flag-icons(MIT) 국기 4종 + RIGHTS.md (C9 권리 기록).
  헤즈볼라는 조직기 권리·민감성 문제로 모노그램 유지. 인물 사진은 위키미디어
  차단(네트워크 정책)으로 보류 — `assets/portraits/` 추가만으로 교체 가능 구조.

### Changed
- S3 행위자 네트워크 / S5 지오 씬 모두 **실제 중동 지도 중심**으로 재구성
  (사용자 요청). 마커·앵커 좌표 전부 실측 투영값.
- scene-head/scene-no z-index 상향 — 지도 육지가 타이틀을 덮던 레이어 사고 픽스.

---

## [v0.35.2] — 2026-06-11

### Changed
- **테마 전면 교체: midnight_indigo → ink & brass 에디토리얼** (사용자 피드백
  "AI vibe가 너무 많이 느껴져 정성이 안 느껴진다").
  - 네이비/파란 글로우/블롭/그리드/글래스 카드 등 AI-dashboard 문법 전부 제거.
  - 잉크 차콜 배경 + 브라스(#c4a265) 단일 액센트 + 옥사이드/세이지/슬레이트
    뮤트 데이터 컬러 + 헤어라인 룰.
  - **Noto Serif KR**(가변, 124 서브셋 6.3MB 로컬 내장) — 헤드라인·씬
    타이틀·인용·씬번호·모노그램에 세리프 디스플레이.
  - SceneKit SVG 하드코딩 색 → CSS 토큰(`--sk-*`, 폴백 포함)으로 분리 —
    엔진이 테마 독립적이 됨.

---

## [v0.35.1] — 2026-06-11

### Added
- SceneKit 씬 빌더 ⑤ `buildProfileCards` — 키 플레이어 프로필 카드
  (모노그램 + 컬러 링 draw-on + 입장 게이지 "자제↔확전" + 분석 추정 태그).
  C9 권리 안전 기본값: 인물 사진/AI 이미지 대신 모노그램.
- `hyperframes/briefing/` 신규 S4 "키 플레이어" 씬 (트럼프/이란 지도부/
  이스라엘/헤즈볼라 4카드, 날리지식 패턴 ③ — NEXT_SESSION_PROMPT 옵션 D 첫 단).

### Changed
- 브리핑 컴포지션 60초 6씬 → **72초 7씬** (지도/마켓/클로징 +12s 시프트,
  cue 3개 신규 + 7개 시프트). 브리핑은 narration mp3 미생성 상태라 시프트 안전.

---

## [v0.35.0] — 2026-06-11

### Added
- `hyperframes/briefing/assets/scene_kit.js` — **SceneKit 영상 컴포지션 엔진**
  신설. 안전영역 밴드(헤더/스테이지/자막), 결정론적 텍스트 폭 추정,
  **LabelField 충돌 회피 라벨 배치기**(선분·베지어·원 장애물 + 후보 슬롯 +
  밀어내기 탐색), 플레이트 라벨(자동 줄바꿈), 마커↔라벨 리더선,
  `getTotalLength` 실측 draw-on, 단어 단위 글자 분할, 씬 빌더 4종
  (스텝 타임라인 / 행위자 네트워크 / 지오 씬 / 마켓 카드).

### Changed
- `hyperframes/briefing/index.html` — v0.34.13의 일회성 하드코딩 레이아웃을
  SceneKit 기반 데이터 주도 빌드로 전면 리팩토링. 사용자 보고 결함
  ("라벨 겹침, 줄 위에 글자, 어디에 내놓을 수 없는 수준") 구조적 해소:
  - S2 사다리: 7개 스텝 라벨이 서로/연결선/씬번호와 겹치던 사고 → 플레이트
    + 리더선 + 충돌장 배치로 겹침 0.
  - S3 네트워크: 노드 원 밖으로 글자 넘침 → 라벨 폭 기반 반지름 자동 산정.
    링크가 원 중심까지 파고들던 것 → 원 가장자리에서 트리밍. 범례가 씬번호와
    겹침 → 수평 pill 범례로 재배치.
  - S4 지도: 인접 마커(베이루트/북부 이스라엘) 라벨 상호 겹침 + 점선 아크가
    글자 관통 → 충돌장 배치 + 플레이트. 데이터에만 있고 미렌더되던 보조 아크
    라벨(헤즈볼라 사격/이스라엘 공습) 렌더 + 미사일 도착 임팩트 링 추가.
  - S6 인용문: 글자 단위 분할이 keep-all 을 무력화해 단어 중간 줄바꿈
    ("명/분") → 단어 span 래핑으로 차단.
  - 하드코딩 stroke-dasharray(4000/3000/2000) 전부 실측 길이로 대체.
  - 자막 가독용 하단 스크림 추가.
- 검증: Playwright(chromium 1194) 시킹 렌더 11프레임 + 플레이트 겹침/밴드
  위반 자동 감사(pageerror 0, 겹침 0, 위반 0).

### Note
- agents_reviewer 의 차트 생성 보강은 **참고만** — 본 엔진은 영상 생성
  맥락(GSAP 타임라인 시킹, 결정론, 1920×1080 브로드캐스트 레이아웃)에 맞춰
  독자 설계 (C0).

---

## [v0.34.13] — 2026-06-08

### Added
- `hyperframes/briefing/` — OSINT 시네마틱 브리핑 컴포지션 신규. report_bundle
  (`midnight_indigo` 테마) 데이터를 100% 적용한 60초 6씬 GSAP 영상 HTML(타이틀·
  에스컬레이션 사다리·5행위자 네트워크·3좌표 지도/미사일 아크·시장 스파크라인·
  클로징). 과거 demo 미감 비상속, 전면 재설계(영상미 C0).

---

## [v0.34.2] — 2026-06-06

**v0.34.1 사용자 검수 후 버그 픽스 — 라인/자막 안 보이던 문제 해결 + 30초 확장**.
사용자 스크린샷으로 진단: 차트 라인 0:10 시점에서도 보이지 않고, 자막 박스만 보이고
텍스트는 빈 상태. 두 근본 원인 식별 후 픽스.

### Fixed

- **라인 draw-on 작동 안 함** — SVG `pathLength="1"` + `stroke-dasharray="1"` +
  `stroke-dashoffset="1"` attribute 의존이 GSAP 트윈 시작점 인식 실패 야기. `path
  .getTotalLength()` 로 실제 path 길이 측정 후 `gsap.set(p, {strokeDasharray: len,
  strokeDashoffset: len})` 명시 시작. 콜아웃 connector 3개 (`#conn1-3`) 동일 패턴.
- **자막 텍스트 비어 보임** — cue 들이 `position: absolute` 인데 부모 `.subtitle` 에
  `position: relative` 누락으로 cue 가 viewport 어딘가 튀어감. 자막 박스 하나
  (`<span id="subtitleText">`) 만 두고 GSAP `.call()` 로 시간 시점에 `textContent`
  swap + 박스 자체 opacity 짧은 페이드 (0.2-0.25s).

### Changed

- **composition duration 14s → 30s** (사용자 요청).
- **narration cue 4 → 8** (호르무즈 시나리오 확장: 봉쇄 발생 → 원유 20% 차단 → 유가
  50% 급등 → 1차 휴전 안정 → UAE 표적 공격 재반등 → 협상 진행 → 지정학 리스크 요약).
- **콜아웃 2 → 3** (호르무즈 봉쇄 + 1차 휴전 + UAE 표적 공격). 명시 `style="opacity:0"`
  inline 으로 GSAP 트윈 시작점 안전 확보.
- **데이터 점 마커 스타일** = 흰 fill + 두꺼운 오렌지 stroke 3px → line 위에서 가독성
  향상. r=5 → r=6.
- **라인 draw-on 시간** 2.0s → 3.0s (좀 더 느긋하게).
- **Ken Burns** 1.03 → 1.04 (30초 동안 좀 더 확대).

### Known Limitations

- 음성 여전히 placeholder (`assets/audio/brent.mp3`). 사용자 머신에서 ElevenLabs 로
  생성 시 자동 재생.

---

## [v0.34.1] — 2026-06-06

**HyperFrames 프로토 — 사용자 1차 피드백 4 픽스 (영상미 C0)**.

### Added

- **데이터 점 마커 9개** — line path 의 각 데이터 점에 오렌지 fill + 흰 테두리 r=5px
  원. 라인 draw-on 진행에 맞춰 stagger pop-in (0.18s 간격, 라인이 닿을 때 차례로 등장).
  사용자 피드백 "차트에 데이터가 없었던 것 같다" 대응.
- **자막 다중 큐 4개** — 14초 동안 시간 비례로 swap (3.2s / 3.5s / 3.0s / 3.5s):
  - "3월 4일, 호르무즈 해협 봉쇄로 브렌트유가 한 달 만에 50% 급등했습니다"
  - "유가는 한때 배럴당 120달러를 돌파하며 시장에 충격을 줬습니다"
  - "4월 7일 1차 휴전 합의 직후 잠시 안정세를 보였지만"
  - "5월 들어 다시 약 114달러까지 반등하며 변동성을 이어가고 있습니다"
- **`<audio data-start data-duration src="assets/audio/brent.mp3">`** placeholder —
  사용자 머신에서 ElevenLabs key 로 생성한 mp3 를 본 경로에 두면 자동 재생.

### Changed

- **자막 폰트 weight 700 → 800 (Pretendard ExtraBold)** — Korean broadcast 가독성 +
  편집 톤. letter-spacing -0.4px 조여서.
- **자막 배경 `rgba(26,26,26,0.82)` → `#4a1e10` (dark burnt orange)** — 차트 accent
  `#e84a2d` 의 dark variant. 사용자 요청 "차트/지도/정보에 맞는 짙은 색" 대응. 톤 매칭
  그림자 `rgba(74,30,16,0.35)` 추가.
- 향후 씬별 토큰화 예정 (회색 dashboard → `#1a1a1a`, 지도 빨강 강조 → `#2a0a0a`).

### Known Limitations

- **음성 클라우드 미렌더**: SSL 인터셉트 (`certificate verify failed`) 로 edge-tts /
  ElevenLabs API 호출 불가. 음성 합성은 사용자 머신에서 본인 `.env` 의 ElevenLabs key
  로 실행. 본 PATCH 는 `<audio>` placeholder 만 사전 배선.
- composition duration 10s → 14s 로 확장 (자막 4 큐 시간 확보).

---

## [v0.34.0] — 2026-06-06

**HyperFrames 마이그레이션 시작 — Remotion 폐기, HTML+GSAP+headless Chrome 으로 전환 (영상미 C0)**.
사용자가 v0.33.1 영상 검수 후 HyperFrames (HeyGen 오픈소스, Apache 2.0) 검토 요청 →
deep research 결과 GSAP/Lottie 1급 지원, HTML 단순성, deterministic seek 가 NYT/Vox-grade
편집 영상미와 정합. 사용자 결정: "1로 가자" (완전 전환). 첫 프로토타입 1 씬 (브렌트 유가
line chart) 렌더 + SendUserFile 전달 완료. 사용자 평가 "훨씬 나아졌다, 방향 OK".

### Added

- **`hyperframes/` 디렉토리** — 새 모션그래픽 엔진 (Remotion 대체 후보, 병렬 검증 중).
  - `hyperframes/package.json` + `node_modules/hyperframes@0.6.76` CLI.
  - **`hyperframes/demo/index.html`** (프로토타입 1 씬, 10초):
    - Pretendard Variable `@font-face` 로컬 로드 (`assets/fonts/PretendardVariable.woff2`)
    - 광범위 light dashboard 톤 (`#f5f1ea` 크림 + `#ffffff` 카드 + `#e84a2d` 오렌지 accent)
    - SVG line + 콜아웃 2개 (Subject + Connector + Note) + 끝점 라벨
    - GSAP timeline (paused, `window.__timelines["brent"]` 등록) 으로:
      * 브랜드 / 출처 / takeaway 페이드인
      * 라인 `strokeDashoffset` draw-on (2초, power1.inOut)
      * 콜아웃 1·2 subject pop + connector draw + note 페이드 stagger
      * 끝점 마커 pop + 시리즈명·값 슬라이드인
      * Ken Burns 전체 scale 1.0 → 1.03 (10초)
    - 자막 바 다크 translucent `rgba(26,26,26,0.82)` + 흰 굵은 글씨 (한국 broadcast 톤)
  - `hyperframes/demo/{CLAUDE.md, AGENTS.md, hyperframes.json, meta.json, package.json}`
    — `npx hyperframes init` scaffold 산출.
- **`.gitignore`** — hyperframes `node_modules` / `renders` / `.hyperframes-cache` 추가.
- **시스템 설치**: `ffmpeg 6.1.1` (apt), `chromium-browser` 제거 (snap 의존이라 puppeteer
  실패), `PUPPETEER_EXECUTABLE_PATH=/opt/pw-browsers/chromium-1194/chrome-linux/chrome` 로
  playwright 번들 chromium 우회.

### 결정 근거 (Deep Research 5 트랙 통합)

| 축 | Remotion | HyperFrames |
|---|---|---|
| 모델 | React + `useCurrentFrame` | HTML + `data-*` + GSAP timeline.seek |
| GSAP | wall-clock 충돌 위험 | **1급 어댑터, deterministic** |
| Lottie | `@remotion/lottie` expression 이슈 | **1급 어댑터** (AE → JSON 워크플로우 표준) |
| 폰트 | `@remotion/fonts` cancelRender 사고 (v0.33.0) | HTML `@font-face` 단순 |
| 라이센스 | Apache 2.0 + 회사 seat | Apache 2.0 **완전 무료** |
| 산업 사례 | NYT/Vox 0건 | HeyGen 자체 + tldraw/TanStack |

### 사용자 1차 평가 (HyperFrames 프로토)

- ✅ "훨씬 나아졌다" — 방향 옳음
- ⚠️ "차트에 데이터가 없었던 것 같다" — line path 만 그리고 각 데이터 점 마커 누락
- ➕ "자막을 진짜 나레이션 스러운 자막 + 음성을 입혀보자" — ElevenLabs TTS 통합
- ➕ "자막 폰트는 어떤걸로?" — 권장: Pretendard ExtraBold 단일계 유지
- ➕ "자막 배경을 차트/지도/정보에 맞는 짙은 색으로" — 씬별 `subtitleBgColor` 동적

### 다음 (v0.34.1 — 사용자 4 피드백 반영)

1. 데이터 점 마커 추가 (line 의 각 7 점에 작은 원)
2. ElevenLabs TTS + 단어 단위 자막 sync
3. 자막 폰트 = Pretendard ExtraBold 단일계
4. 자막 배경 동적 (씬별 `subtitleBgColor`, dark variant 자동 derive)

### 다음 (사이클)

- v0.34.x: HyperFrames 프로토 검증·확장 + 음성·자막 통합 + 차트 데이터 표현 보강
- v0.35.0: 차트 family 15종 HTML+SVG+GSAP 으로 포팅 (Remotion 의 React 자산 변환)
- v0.36.0: `orchestrator/render_io.py` → HyperFrames 매니페스트 출력. `build-audio-demo`
  → HyperFrames 음성 동기. Remotion 디렉토리 archive 또는 삭제.
- v0.37.0+: 호르무즈 풀 파이프라인 + 사용자 최종 검수

### Deep Research 출처 (v0.34.0 결정 근거)

- [HyperFrames GitHub (heygen-com/hyperframes)](https://github.com/heygen-com/hyperframes)
- [Hyperframes Student Kit — GSAP/HTML 예제 12개](https://github.com/nateherkai/hyperframes-student-kit)
- [HyperFrames Open-Source Framework — Medium 해설](https://medium.com/data-science-in-your-pocket/heygen-hyperframes-open-source-video-generation-framework-bcb9c447b444)

---

## [v0.33.1] — 2026-06-06

**사용자 1차 검수 후 4 픽스 (영상미 C0)**.

### Fixed

- `ChartView.tsx`: 모든 차트에 `title={chart.title}` → `title={null}` (Briefing takeaway
  와 중복 정보 → line 차트 왼쪽 첫 점 라벨이 차트 제목에 가려 안 보이던 문제 해소).
- `Briefing.tsx`: 우상단 `<확인>` `<추정>` 라벨 배지 화면 표시 제거 (`scene.label` 데이터
  는 보존).
- `design.ts`: `chart.padRight` 100 → 180 (stacked area 우측 끝점 직접 라벨 잘림 픽스).
- `charts/xy/ForecastChart.tsx`: actual 마지막 점을 forecast mid + band 시작에 prepend
  (두 시리즈 간 공백 제거, agents_reviewer 동일 지적 사용자 재확인).

---

## [v0.33.0] — 2026-06-06

**Editorial Restraint Reset — 디자인 시스템 전면 갈아엎기 + 사용자 1차 픽스 (영상미 C0)**.
사용자 평가 "전반적으로 차트라던지 폰트, 네온 글로우 같은 이펙트가 너무 구려. 촌스러워"
→ v0.29.0 Aurora Glass + 8색 Okabe-Ito + 다크 베이스 + 글로우 노선 폐기. Deep research 5
트랙(NYT/Vox/FT/Bloomberg 편집 룰, Remotion 베스트 프랙티스, 편집 안티패턴, 한국 broadcast
타이포, 한국 채널 실 사용) + 사용자 9장 dashboard 레퍼런스 + 3장 날리지식 화면 + 5개
모션 패턴 텍스트 지시 통합해 **light dashboard + 오렌지 단일 accent + Pretendard 굵은
산세리프 + Ken Burns + 다크 broadcast 자막** 으로 전면 재구성. 클라우드 환경에서 직접 mp4
2회 렌더 (v0.33.0 첫 컷 + v0.33.1 사용자 피드백 4 픽스) 사용자 SendUserFile 전달 완료.

### Removed

- **`remotion/src/AuroraGlassCard.tsx`** 삭제. conic gradient + 회전 글로우 폐기
  (NN/g glassmorphism 가이드 위반, Reuters/FT/NYT 시스템 0건).

### Added

- **`remotion/src/design.ts` 전면 재작성** — 편집 dashboard 토큰 SSOT.
  - Color: `surface.page #f5f1ea` (크림) + `surface.card #ffffff` + `accent.primary
    #e84a2d` (오렌지) + 시리즈 5색 (오렌지/네이비/라벤더/핑크/앰버). 의미 라벨 4색
    톤다운. 8색 Okabe-Ito + Aurora + neon 폐기.
  - Typography: Pretendard Variable 폰트 스택, weight 400-900, size 14→180 hero,
    `letterSpacing.tightest -2` (거대 숫자), `letterSpacing.caps 3` (kicker).
  - Motion: Material decelerate/standard/accelerate, duration 150-1200ms, stagger
    50-150ms (Vox/NYT 편집 기준). spring/bounce/glow 폐기.
  - Spacing: 8 grid, `radius.lg 22` 라운드 카드, shadow 1단계 절제.
  - **v0.33.1 픽스**: `chart.padRight 100 → 180` (끝점 직접 라벨 잘림 해소).
- **`remotion/src/components/SurfaceCard.tsx`**(신규) — 흰 라운드 카드 + soft shadow,
  Aurora glass 대체 표준 컨테이너.
- **`remotion/src/components/NumericHero.tsx`**(신규) — 거대 숫자 카운트업 hero.
- **`remotion/src/fonts.ts`**(신규, no-op 스텁) — Phase 5 에서 staticFile+FontFace+
  delayRender 안전 패턴 재구현 예정. `@remotion/fonts` 의 `loadFont` 가 fetch 실패 시
  cancelRender 까지 가서 렌더 자체 실패 → silent skip.
- **`remotion/public/fonts/PretendardVariable.woff2`** (2MB, npm `pretendard` 추출).
- **npm**: `@remotion/fonts`, `@remotion/paths`, `@remotion/layout-utils`,
  `pretendard`, `@fontsource/pretendard`.

### Changed

- **`remotion/src/Briefing.tsx`** 전면 재작성. AuroraGlassCard 제거. 사각형+캡스 브랜드,
  SurfaceCard 중앙 컨텐츠, Ken Burns 1.0→1.03 전 씬, 다크 translucent 자막.
  **v0.33.1 픽스**: 우상단 `<확인>` `<추정>` 라벨 배지 화면 표시 제거 (scene.label 데이터
  보존, 사용자 명시 요청).
- **`remotion/src/ChartView.tsx`** **v0.33.1 픽스**: 모든 차트에 `chart.title` 대신 `null`
  전달 (Briefing 의 takeaway 와 중복 정보 → 왼쪽 첫 점 라벨 가림 해소).
- **`remotion/src/charts/xy/ForecastChart.tsx`** **v0.33.1 픽스**: `actual` 마지막 점을
  `forecast.mid` 와 `band` 시작에 prepend → 두 시리즈 간 공백 제거 (agents_reviewer 가
  지적했던 동일 이슈 사용자 재확인).
- **`remotion/src/components/{ChartFrame,Axis,Callout,ReferenceRegion}.tsx`** — 새 토큰
  재배선, glow/halo/blur 제거.
- 모든 차트 컴포넌트 — `surface.s1/base` → `surface.cardAlt/page`, `accent.quote` →
  `accent.primary`, `accent.positive/negative` → `label.verified/unverified` 일괄 rename.

### 사용자 측 사용법

```cmd
cd C:\01_Antigravity\osint_generator
git pull origin claude/stoic-galileo-Xmxyj
cd remotion
npm install
npx remotion render src/index.ts Briefing demo_out.mp4 ^
  --props=demo_props.json --public-dir=public
```

### 날리지식 5 모션 패턴 진행

| 패턴 | 상태 |
|---|---|
| ① 화면전환 부드러움 | 부분 (씬 진입 18f opacity fade) |
| ② Ken Burns 스케일 | ✅ 적용 — 전 씬 1.0→1.03 |
| ③ 인물 부드러운 등장 | 미구현 (Phase 4) |
| ④ 엔티티 연결선 draw | 미구현 (Phase 4, Callout 부분 패턴) |
| ⑤ 다크 지도 + 토큰 | 미구현 (별도 GeoScene, Phase 3) |

### 다음 (사용자 요청 별도 PATCH)

사용자 5번 피드백 = **Codex 영상미 검수 체계** 신설 (v0.33.2 메타 PATCH 예정). 매 PATCH 마다
자동 키프레임 추출 → 영상 LLM 에 편집 영상미 룰 위반 검사 → review 결과를 다음 PATCH 입력
으로. C10 (코드 리뷰) 와 분리된 새 카테고리 (디자인 리뷰) 로 CLAUDE.md 박음.

### Deep Research 출처 (의사결정 근거)

- NYT/Vox/FT/Bloomberg 편집 룰 (FlowingData NYT, FT Visual Vocabulary, Reuters Graphics
  style, Wilke Fundamentals Ch.26, Amanda Cox annotation layer, NN/g glassmorphism)
- Remotion 베스트 프랙티스 (remotion-dev/d3-example, charts.md, @remotion/fonts,
  @remotion/paths evolvePath, GSAP/Lottie deterministic pitfalls)
- 한국 broadcast 타이포 (Fontrix Rix헤드/Rix정고딕 SBS, MBC 새로움체, KBS Yoon Design,
  Pretendard GOV 2024-04 적용)
- 사용자 9장 dashboard 인포그래픽 레퍼런스 + 3장 날리지식 (`UCQKZQFd7AfgHOYoui6OE9Ew`)

---

## [v0.32.2] — 2026-06-05

**`build-audio-demo` CLI — 데모 props 에 음성 입히기 (사용자 편의)**. project state /
full_script 흐름을 거치지 않고 props 한 파일만으로 ElevenLabs (또는 다른 백엔드) 음성을
입혀, 새 차트 데모 + 음성을 빠르게 검수.

### Added

- **`orchestrator/audio_demo.py`**(신규) — `build_audio_demo(props_path, backend,
  voice, audio_subdir)`. props 의 각 scene narration → TTS 합성 → `demo_audio/`
  서브폴더에 wav/mp3 저장 → scene `audioPath` + `durationSec` + `startSec`
  실 음성 길이에 맞춰 갱신 → `<원본stem>_with_audio.json` 출력. project state /
  full_script / project_dir 컨텍스트 없이 동작.
- **`orchestrator/main.py`** — `build-audio-demo <props_path> [--backend
  elevenlabs|local|stub|voicebox] [--voice ID] [--audio-subdir NAME]` 서브커맨드.
  `_cmd_build_audio_demo` 핸들러.
- **`tests/test_audio_demo.py`**(신규, 4 케이스) — stub backend e2e (props 갱신,
  startSec 재누적, 누락 파일 / 빈 scenes 에러).

### Changed

- 본 PATCH 는 기존 `build-audio` (project state 기반) 동작을 변경하지 않음. demo 전용
  병렬 경로 추가.

### 사용자 측 사용법

```cmd
cd C:\01_Antigravity\osint_generator
python -m orchestrator.main build-audio-demo remotion\demo_props.json --backend elevenlabs

cd remotion
npx remotion render src/index.ts Briefing demo_out.mp4 ^
  --props=demo_props_with_audio.json --public-dir=.
```

`.env` 의 `ELEVENLABS_API_KEY` / `ELEVENLABS_VOICE_ID` 자동 사용(v0.32.1).

---

## [v0.32.1] — 2026-06-05

**`.env` 자동 로딩 — 매 cmd 세션 키 입력 불필요 (사용자 편의)**. ElevenLabs 등 secret 을
저장소 root `.env` 한 곳에 모으고, 모든 `python -m orchestrator.main ...` CLI 가 자동
로드. `.env` 는 `.gitignore` 가 이미 차단(C9).

### Added

- **`orchestrator/main._load_env_file()`**(신규) — `main()` 진입점에서 호출. 저장소 root
  `.env` 가 있으면 `python-dotenv` 로 로드. **`override=False`** — 운영 환경의 명시적
  export 가 `.env` 보다 우선(prod 안전). `.env` 미존재 / `python-dotenv` 미설치는 silent
  no-op.
- **`requirements.txt`** — `python-dotenv>=1.0` 추가(ASCII-only 주석 규칙 준수).
- **`.env.example`** — 갱신. 옛 placeholder (ANTHROPIC/OPENAI/Telegram/YouTube/Drive) 정리,
  실제 사용 중인 `ELEVENLABS_API_KEY` / `ELEVENLABS_VOICE_ID` / `ELEVENLABS_MODEL_ID` /
  `OSINT_ALIGN_BACKEND` / `OSINT_LLM_STUB` 등 도큐먼트.
- **`tests/test_env_loader.py`**(신규, 4 케이스) — ① 키 로드, ② 기존 환경변수 override 안
  함, ③ .env 없을 때 silent, ④ dotenv 미설치 시 silent.

### MVP Professional Bar 진행

- 없음 (사용자 편의 PATCH — 영상미 사이클과 직접 무관).

---

## [v0.32.0] — 2026-06-05

**Phase 2 — Bar / Point family 정통 재구현 (영상미 C0)**. bar / lollipop / range_bar /
stacked_bar / waterfall / scatter / bubble / slope / candle 를 디자인 시스템 + d3-scale
`scaleBand` + 카테고리 stagger + Material easing + 직접 라벨 + 라벨 충돌 회피로 재구현.

### Added

- **`remotion/src/charts/cat/BarChart.tsx`**(신규) — `mode: "bar" | "lollipop" | "range"`
  단일 컴포넌트. `scaleBand` 로 카테고리 배치, 카테고리 stagger 진입(`staggerToken(n)`),
  Material decelerate easing, 막대 위/아래 값 라벨(grow 끝나기 직전 페이드인), 음수 막대는
  `seriesColor(5)` 다크오렌지. Range 막대는 중앙에서 양쪽으로 확장.
- **`remotion/src/charts/cat/StackedBarChart.tsx`**(신규) — 카테고리 + 시리즈 이중 stagger
  (카테고리 sweep + 그 안에서 시리즈 60ms 간격), 마지막 시리즈 상단 둥근 모서리, 우상단
  시리즈 범례.
- **`remotion/src/charts/cat/Waterfall.tsx`**(신규) — 누적 막대 + connector 점선
  (이전 막대 끝 → 본 막대 시작), `accent.positive`/`accent.negative`/`seriesColor(0)`
  분기, `+`/`-` 부호 자동 표기, total 막대는 기준선부터 grow.
- **`remotion/src/charts/cat/PointChart.tsx`**(신규) — scatter / bubble. bubble 반지름 =
  `sqrt(size/smax) * 50`(면적 비례), 점 stagger pop-in(60ms × 항목), 라벨 1D 충돌 회피 +
  leader line + 데이터 점 우측/좌측 자동 결정, 축 라벨(xLabel/yLabel) 슬롯.
- **`remotion/src/charts/cat/SlopeChart.tsx`**(신규) — 좌·우 라벨 각각 충돌 회피, 좌/우
  세로 가이드, 라벨 = 시리즈명(컬러) + 값(보조 컬러), 도착 마커는 도달 시(`prog > 0.97`)
  나타남.
- **`remotion/src/charts/cat/CandleChart.tsx`**(신규) — 양봉/음봉 `accent.positive`/
  `accent.negative`, high-low wick + open-close 박스 grow, x tick 자동 thinning (라벨
  너무 많을 때 균등 분포).

### Changed

- **`remotion/src/ChartView.tsx`** — Bar/Point family(9 종) 디스패치 새 컴포넌트로 라우팅:
  `bar` / `lollipop` / `range_bar` → `BarChartV2(mode=...)`,
  `stacked` / `stacked_bar` → `StackedBarChartV2`,
  `waterfall` → `WaterfallV2`,
  `scatter` → `PointChartV2`, `bubble` → `PointChartV2(bubble)`,
  `slope` → `SlopeChartV2`, `candle` → `CandleChartV2`,
  `choropleth` → `BarChartV2`(country_code/value 매핑).
  legacy `BarChart` / `StackedBar` / `Waterfall` / `PointChart` / `Candle` / `Slope` /
  `ChoroplethBars` 제거(~200 LOC).
- 남은 legacy: `Donut` / `Gantt` / `Heatmap` / `Network` / `Sankey` (Phase 3 에서
  `d3-force` / `d3-sankey` / `world-atlas` 로 정통 재구현 예정).

### MVP Professional Bar 진행 (누적)

- ✅ 1. 차트 토큰 일관성 — XY 6 종 + Bar/Point family 9 종 = 15/21 (71%) 가 design.ts 토큰
  100% 사용. 남은 6 종(donut/gantt/heatmap/network/sankey/choropleth 의 실 지도 버전)은
  Phase 3.
- ✅ 7. Material easing 만 사용 — XY + cat family 15 종 모두 적용.
- ✅ 8. Stagger — 카테고리 stagger(staggerToken), 시리즈 stagger(stacked) 모두 적용.
- ✅ 9. Draw progression — 막대 grow / 점 pop / 슬로프 sweep / 캔들 박스 grow.
- ✅ 11. Direct labeling — 모든 cat family 의 값 라벨 직접 표시.

---

## [v0.31.0] — 2026-06-05

**Phase 1 — XY family 정통 재구현 (영상미 C0)**. line / area / stacked_area /
small_multiples / dual_line / forecast 를 d3-scale + d3-shape + ChartFrame + Axis +
Callout + ReferenceRegion + 자체 1D 라벨 충돌 회피로 다시. 차트 family 첫 본체 진입.

### Added

- **`remotion/src/charts/util.ts`**(신규) — XY 공용 헬퍼.
  - `buildXScale(xs, range)` — **time-aware**: ISO(`%Y-%m-%d` / `%Y-%m` / `%Y/%m/%d` / `%Y`)
    면 d3 `scaleTime` + 시간 위계 자동 포맷(연/월/일), 아니면 `scalePoint` 폴백.
  - `buildYScale(values, range, opts)` — **nice ticks** (Robert Wickham nice-numbers
    알고리즘), `includeZero`, unit 자동 접미사(`k` for 10k+).
  - `easeDecelerate` / `easeStandard` — Material easing 의 결정론적 t→y 함수(Newton 2-step).
  - `useDrawProgress(delaySec, durMs)` — Remotion frame → 0–1 progress + Material easing.
  - `useSeriesProgress(i, total, ...)` — stagger 적용 시리즈별 진입.
  - `layoutEndpointLabels` — 자체 1D 충돌 회피(labella 의존 회피, 결정론). 양방향 패스 +
    경계 클램프.
  - `groupBySeries` / `unionXs` — flat rows → 시리즈 그룹화 + x 합집합(순서 보존).
- **`remotion/src/charts/xy/XYChart.tsx`**(신규) — line / area / stacked_area /
  small_multiples 통합 컴포넌트.
  - d3-shape `line()` + `area()` + `curveMonotoneX`.
  - **Draw progression**: x-방향 `clipPath` wipe + Material decelerate easing.
  - **Direct labeling**: 끝점 마커 + leader line + 시리즈명 + 값(75% progress 후 등장).
  - 끝점 라벨 1D 충돌 회피(`layoutEndpointLabels`).
  - **Subject + Note + Connector 콜아웃**(`Callout`): `event` 필드 있으면 자동 노출.
  - **ReferenceRegion**: 위기 구간(`referenceRegions` 옵션) 음영 + 라벨.
  - Surface plate (배경 카드) + Pretendard + design.ts 토큰만.
- **`remotion/src/charts/xy/DualLineChart.tsx`**(신규) — 좌/우 독립 y 스케일, 우 시리즈
  점선(`dasharray`), 시리즈명 색-매칭 헤더, 끝점 마커.
- **`remotion/src/charts/xy/ForecastChart.tsx`**(신규) — 실측(실선) + 전망(점선 mid +
  band area) + ReferenceRegion 으로 전망 구간 시각 분리 + "실측"/"전망" 끝점 라벨.

### Changed

- **`remotion/src/ChartView.tsx`** — XY family(6 종) 디스패치를 새 컴포넌트로 라우팅:
  `line` / `area` / `stacked_area` / `small_multiples` → `XYChart`,
  `dual_line` → `DualLineChart`, `forecast` → `ForecastChart`.
  legacy `LineLike` / `ForecastChart` / `DualLine` 코드 제거(~110 LOC).
  bar / stacked / waterfall / scatter 등 나머지 14 종은 legacy 렌더러 유지(Phase 2+ 교체).

### MVP Professional Bar 진행

- ✅ 8. Stagger 헬퍼 도입(`stagger(n)`, XY 시리즈별 진입).
- ✅ 9. Draw progression(x-wipe + Material decelerate).
- ✅ 10. Subject+Note+Connector 콜아웃(XY 의 event 필드).
- ✅ 11. Direct labeling(끝점 시리즈명+값, 1D 충돌 회피).
- ✅ 12. ReferenceRegion 동작(forecast 전망 구간 + XY 옵션).
- 부분 ✅ 1. 토큰 일관성(XY 만 design.ts 100%, 나머지 family 는 Phase 2+ 에 이관).

---

## [v0.30.0] — 2026-06-05

**Phase 0 — 프로페셔널 재빌드 디자인 시스템 토대 (영상미 C0)**. 차트·자막·타이포의 전면
재빌드 사이클 (v0.30.0 → v0.36.0) 출발. 본 PATCH 는 **차트 본체는 한 줄도 안 건드린다** —
토큰·공용 컴포넌트·외부 리서치 통합·합격 기준만 박는다. 사용자 평가 "전반적으로 너무 구려"
에 대한 구조적 대응.

### Added

- **`docs/PROFESSIONAL_REBUILD_PLAN.md`**(신규) — 5 트랙 외부 리서치 통합(차트 애니메이션 /
  한글 타이포 / 시각화 이론 / 다크 컬러 / 날리지식·Vox 미학) + 현 코드 자기 평가(평균 갭
  -5.9) + Phase 0 → 5+E 실행 계획 + **MVP Professional Bar 20 합격 기준**. 본 사이클의 SSOT.
- **`remotion/src/design.ts`**(신규) — 디자인 시스템 토큰 SSOT. **Color**(Material Dark
  베이스 `#121214` + Okabe-Ito 색맹 안전 시리즈 7 색 + 의미 라벨 4 색 + Aurora 4 색),
  **Typography**(Pretendard Variable 폰트 스택, 1.618 황금비 size scale 14→18→28→46→76→124,
  weight 400–900, lineHeight tight/normal/relaxed/loose, **한글 `word-break: keep-all` +
  `overflow-wrap: anywhere`**, Netflix Korean 자막 표준 16자/2줄/17CPS), **Motion**(Material
  easing decelerate `[0,0,0.2,1]` / standard / accelerate, duration 150/300/400/600/900ms,
  `stagger(n)` 헬퍼), **Spacing**(8 grid + safe area + chart 영역 + radius + stroke).
  헬퍼 `msToFrames(ms, fps)`, `seriesColor(i)`, `labelColor(key)`.
- **`remotion/src/components/ChartFrame.tsx`**(신규) — 모든 차트 family 공용 외곽: kicker /
  title / subtitle / source 슬롯. 빈 슬롯은 공간 차지 안 함. design.ts 토큰만 사용.
- **`remotion/src/components/Axis.tsx`**(신규) — SVG group x/y 축 + grid + tick + 라벨.
  d3-axis 의존 회피(결정론·경량). 호출자가 미리 계산한 tick 배열을 전달.
- **`remotion/src/components/Callout.tsx`**(신규) — D3-annotation Subject + Note + Connector
  패턴. 진입 모션 트랙(subject grow 300ms → connector draw 300ms → note fade 200ms),
  Bezier 곡선 connector, foreignObject 로 한글 줄바꿈 안전, design.ts 토큰만.
- **`remotion/src/components/ReferenceRegion.tsx`**(신규) — 위기 구간 / 이벤트 영역 표시.
  회색 알파 fill + 점선 경계 + 라벨(top/inside/bottom). 시계열 차트 맥락 강조.
- **npm 의존성 추가** — `d3-scale` `d3-shape` `d3-time-format` `d3-array`
  `d3-scale-chromatic` `labella` + 각 `@types/*`. Phase 1 XY family 정통 재구현용.

### Changed

- 본 PATCH 는 **차트/자막/지도 본체 동작 변경 없음**(기존 211/328 회귀 모두 그대로).

---

## [v0.29.0] — 2026-05-25

**Visual Skin 1차 — Aurora Glass Card (영상미 C0, ChatGPT 피드백 반영)**. 카드 표면 처리로
"다크 럭셔리 OSINT 브리핑" 미감. 절제 원칙(본체 차분, 강조 레이어만 럭셔리).

### Added

- **`remotion/src/AuroraGlassCard.tsx`**(신규) — 다크 glassmorphism fill + 얇은 오로라
  그라데이션 보더(블루·바이올렛·마젠타·샴페인) + 느린 엣지 하이라이트(frame 구동 회전 →
  프레임 정확) + soft bloom. CSS 키프레임 미사용(결정론).
- **`remotion/src/Briefing.tsx`** — 브랜드 태그 / `<추론>` 배지(색 점+텍스트) / 하단 자막
  바를 AuroraGlassCard 로 교체. **차트·지도 본체는 그대로**(축·선·격자 glow 금지 — 절제).

### Notes

- 후속(스테이징): 이벤트 콜아웃 카드(차트 내), title glow panel, 스타일 프리셋(surface 토큰),
  scene 별 surfaceEffect, 프롬프트 규칙, 스타일 가이드 문서.
- 절제 가드: 화면당 글로우 카드 3~4개, 느린 sweep, pulsing 금지(과하면 사이버펑크화).

## [v0.28.0] — 2026-05-25

**forced-alignment 스캐폴드 — 자막 음성 정밀 싱크(교체형 백엔드 + 비례 폴백)**.

### Added

- **`orchestrator/subtitle_align.py`** — `align_cues`: 음성에 맞춰 자막 큐 [start,dur] 정밀화.
  백엔드 env `OSINT_ALIGN_BACKEND`(none/whisper). whisper 는 단어 타임스탬프→큐 매핑(모델+실제
  음성 필요 = 사용자 머신). 실패/미설정/무음은 모두 None(비례 폴백) — graceful.
- **`orchestrator/render_io.py`** — `build_and_persist_render_props` 가 백엔드 설정 시 scene
  자막 큐를 정렬로 교체(opt-in). 본 클라우드는 stub 무음이라 기본 no-op(기존 비례 큐 유지).
- **`tests/test_subtitle_align.py`** — 백엔드 선택 + 폴백(None) 경로 5종(328 통과).

### Notes

- 정밀 정렬은 사용자 Windows(실제 음성 + whisper)에서만 동작. 클라우드는 항상 폴백.

## [v0.27.0] — 2026-05-25

**전 차트 family 영상용 렌더러 + 라벨 다듬기 (영상미 C0)**. line 에 이어 21종 전 타입을
Remotion 에서 데이터로 cinematic 재렌더.

### Added

- **`remotion/src/ChartView.tsx`** — family 렌더러 전면 확장: XY(line/area/stacked_area/
  small_multiples), dual_line, forecast(전망 band), bar/lollipop/range_bar, stacked(_bar),
  waterfall, scatter/bubble, candle, donut, gantt, slope, heatmap, network(원형), sankey(간이),
  choropleth(간이 막대). 공용 draw-on 애니 + 팔레트 + 라벨 clamp/anchor(경계 클립 방지).
- **`orchestrator/render_io.py`** — `SUPPORTED_CHART_TYPES` 전 타입으로 확장.
- 실물 호르무즈 보고서로 network/gantt/bubble/line 프레임 검증(안 깨짐).

### Notes

- 거친 부분(버블/라벨 미세 겹침·일부 클립)은 의도적으로 남김 — 사용자가 계속 다듬는 전제.
- network/sankey/choropleth 는 간이 버전(원형/2열/막대) — 추후 고도화 여지.

## [v0.26.0] — 2026-05-25

**영상용 차트 family 렌더러 — line (영상미 C0 첫 구현)**. 정적 SVG 이식이 아니라, 차트
데이터로 우리가 cinematic 재렌더(좌→우 draw-on + event 강조). 실물 호르무즈 보고서의 브렌트
유가 라인차트로 검증.

### Added

- **`schemas/models.py`** — `RenderChart`(type/title/data/unit) + `RenderSceneProps.chartData`.
- **`orchestrator/render_io.py`** — claim_refs 에 지원 차트 id 가 있으면 scene 에 chartData
  attach. `SUPPORTED_CHART_TYPES={line}`(확장 중). unit 은 provenance.sources 에서.
- **`remotion/src/ChartView.tsx`**(신규) — line family: 데이터 스케일 + 좌→우 draw-on
  애니(stroke-dashoffset) + event 마커/라벨 + 축. type 별 디스패치(미지원→null=텍스트 폴백).
- **`remotion/src/Briefing.tsx`** — 중앙 비주얼 우선순위 map>chart>text, caption 은 제목 축소.
- **`tests/test_render_flow.py`** — 차트 attach/미지원 제외 테스트(323 통과).

### Notes

- 알려진 다듬기: 끝점 event 라벨이 SVG 경계서 잘림 / 라벨 겹침 — 후속 미세조정.
- 다음 family: bar/bubble/waterfall/gantt → 그다음 복잡 타입(network 등).

## [v0.25.0] — 2026-05-25

**최우선 가치 "영상미(Cinematic Quality First)" 를 최상위 규칙으로 박음 (사용자 결정)**.
정적 보고서 이식이 아니라, 데이터·맥락을 이해해 영상용으로 재렌더하는 것을 osint_generator
의 제1 미덕으로 확정.

### Changed

- **`CLAUDE.md`** — **C0. 최우선 가치 — 영상미** 신설(C1 위, 최상위). 선택지가 갈리면 정적·쉬운
  길보다 영상미 높은 길을 택한다(쫓는 비용 감수). 차트는 정적 SVG 이식이 아니라 데이터로
  cinematic 재렌더, 외부 SVG 는 렌더러 없는 복잡 타입 폴백. 경계: 사실 정확성·검증(G4)·권리(C9)
  위에서만.
- **`GOAL.md`** — **G0. 최우선 미덕 — 영상미** 신설(G1 위). 비주얼은 영상에 적합하게 생성/재렌더.
- **방침 전환**: 이전의 "전 타입 SVG passthrough 로 안 쫓기"(v0.18~0.20 논의)는 폐기. 전반
  구도를 모른 채 내린 결정이었음(사용자). agents_reviewer 계약의 A안(consumer 가 데이터로
  재렌더)과도 정합 — 분쟁이 아니라 수렴.
- **`HANDOFF.md` / `docs/05`** — 차트 보류 항목을 "우리가 데이터로 cinematic 재렌더(family
  렌더러) + 복잡 타입만 SVG 폴백" 으로 재정의.

---

## [v0.24.0] — 2026-05-25

**관대한 수신자(tolerant reader) — 진화하는 보고서 수용 + v5.5.2 timeline**. bundle 수신
모델을 `extra="forbid"` → `extra="ignore"` 로 전환. agents_reviewer 보고서 양식이
진화(새 top-level 블록·섹션 필드)해도 깨지지 않는다.

### Fixed / Changed

- **`schemas/models.py`** — bundle 모델 공용 베이스 `_BundleModel(extra="ignore")` 도입,
  모든 Bundle* + `ReportBundle` 이 상속/적용. 모르는 필드는 무시(거부 X), 선언 필드는
  계속 검증(타입·enum·필수·참조무결성). **v5.5.2 가 추가한 `timeline` 블록 수용**
  (`BundleTimeline`/`BundleTimelinePoint`, 현재 보관만 — 영상 소비는 추후 타임라인 비주얼).
- **`orchestrator/bundle_io.py`** — `load_report_bundle` 이 모델 미정의 top-level 필드를
  로그(warning)로 surface(무시하되 인지 — 새 블록 추가를 알아채도록).
- **근거**: 직전 `extra="forbid"` 가 v5.5.2 의 `timeline` 하나에 번들 전체를 거부 → 계약 §1
  "additive=schema_version 무증분" 과 모순. tolerant reader 가 §1 과 정합.
- **`tests/`** — extra-rejected 테스트를 tolerant(무시) 테스트로 교체 + timeline/섹션
  미지필드 수용 테스트. 321 통과.

### Notes

- 계약 §1 문구(consumer `extra="forbid"`)는 "consumer=tolerant reader"로 갱신 권고
  (agents_reviewer 정본 doc). 우리 consumer 가 관대해도 producer 검증은 그쪽 schemas.py 가 유지.

---

## [v0.23.1] — 2026-05-25

**보류 작업 추적 (docs-only)**. 사용자가 순서를 미룬 작업(forced-alignment, ③ 자동 캐치,
차트 SVG 대기)을 HANDOFF 상단에 박아 세션 재개 시 상기되도록.

### Changed

- **`HANDOFF.md`** — 상단에 "⏳ 다음 할 일 (사용자 보류)" 블록 추가 + last_synced_with
  v0.3.3→v0.23.1. 세션이 바뀌어도(컨테이너 재생성) 보류 작업이 유실되지 않게 영속화.

---

## [v0.23.0] — 2026-05-25

**② 지도 비주얼 (Phase B) — bundle map 을 d3-geo 로 재렌더**. geo 번들의 지도(마커·arc)를
영상 중앙에 그린다. 비주얼↔scene 배치는 claim_refs 로 보존(차트/지도를 claim 으로 합성한
결과)되어, map id 를 참조하는 scene 에만 지도가 붙는다.

### Added

- **`schemas/models.py`** — `RenderMap`/`RenderMapMarker`/`RenderMapArc` +
  `RenderSceneProps.mapData`. (additive)
- **`orchestrator/bundle_io.py`** — `persist_report_bundle`/`load_persisted_bundle`
  (받은 bundle 사본을 `04_research/report_bundle.json` 으로). import-bundle 이 영속화.
- **`orchestrator/render_io.py`** — bundle.map → RenderMap 변환 + scene 의 claim_refs 에
  map id 가 있으면 `mapData` attach.
- **`remotion/src/MapView.tsx`** (신규) — d3-geo(geoMercator) + world-atlas(npm, 런타임
  fetch 없음) 베이스맵 + 마커(라벨/highlight) + arc(곡선·강조). markers fitExtent 투영.
- **`remotion/src/Briefing.tsx`** — mapData 있으면 중앙에 지도, caption 은 제목으로 축소.
- **`remotion/`** — d3-geo / topojson-client / world-atlas 의존성 추가.

### Notes

- 차트(line/bubble/gantt 등)는 agents_reviewer 의 `prerendered_svg`(v5.5.0 엔 null) 도착 후
  SVG passthrough 로. 지도는 타입이 하나라 재렌더가 합리적이라 먼저 구현.

---

## [v0.22.1] — 2026-05-25

**ScriptWorker LLM 타임아웃 상향(600→1200초)**. 5분 대본 1-shot 생성에서 claude think
시간이 600초를 넘겨 timeout 실패하는 사례 관측(실측 526초 성공 / 600초 timeout). 긴 생성
전용으로 한도를 올림(다른 worker 는 600초 유지).

### Fixed

- **`workers/script_worker.py`** — `invoke_timeout_sec` ClassVar=1200 override.

---

## [v0.22.0] — 2026-05-25

**① 화면 상단 출처 텍스트 배선**. bundle 출처를 source_registry 로 영속화하고 scene 의
claim→evidence→출처로 해소해 화면 상단에 표기.

### Added

- **`orchestrator/bundle_io.py`** — `bundle_to_source_registry`: bundle top-level
  sources + 차트/지도 `provenance.sources`(예: mkt-1=YAHOO)를 `SourceRegistry` 로 수집
  (source_id dedup, top-level 우선).
- **`orchestrator/bundle_service.py`** — import-bundle 이 `02_sources/source_registry.json`
  도 영속화(선택적, 실패해도 전이 무방).
- **`orchestrator/render_io.py`** — scene 의 segment claim_refs → dossier claim →
  evidence.source_id → registry 표기명(publisher/provider/도메인)으로 `source` 해소
  (해소 불가 시 ""; v5.5.0 의 sparse 한 claim-출처 연결에서 과잉 귀속 방지). 최대 3개.
- **`orchestrator/source_registry_io.py`** — `load_source_registry` 추가.
- **`tests/`** — bundle→registry 수집 + scene 출처 해소 테스트(317 통과).

### Notes

- v5.5.0 은 claim-출처 연결이 sparse(차트 데이터 출처 위주) → fin(시장데이터)은 출처 표기,
  geo(서술 위주)는 대부분 빈 출처(과잉 귀속 방지). 정밀화는 claim-출처 연결 강화(v5.6+)와 함께.

---

## [v0.21.0] — 2026-05-25

**순차 자막 — 통문단 대신 줄 단위로**. 자막 바가 나레이션 전체를 한 번에 띄우던 것을
문장/줄 단위 큐로 쪼개 순차 표시(자막다운 표시).

### Added

- **`schemas/models.py`** — `SubtitleCue`(text/startSec/durationSec) 모델 +
  `RenderSceneProps.subtitleCues`. additive(schema_version 1).
- **`orchestrator/render_io.py`** — `split_subtitle_cues`: narration 을 문장 단위로 나누고
  긴 문장은 줄 길이(42자)로 재분할, scene 길이를 글자수 비례로 배분(TTS 타임스탬프 부재 시
  표준 근사). 각 scene 의 `subtitleCues` 채움.
- **`remotion/src/Briefing.tsx`** — 현재 프레임 시각에 해당하는 큐만 자막 바에 표시(짧은
  페이드인). 큐 없으면 narration 전체 폴백.
- **`tests/test_render_flow.py`** — 큐 분할/타이밍/긴문장 줄바꿈 테스트(314 통과). 실물 geo
  번들로 같은 scene 두 시각 렌더 → 자막 줄 단위 전환 확인.

---

## [v0.20.1] — 2026-05-25

**LLM-AP-005 — bundle 경로 대본 생성 실패 수정**. geo 실물 번들 풀 seam 에서 발견:
거대 입력이 ScriptWorker(LLM) 출력을 쪼개고 형식을 깨 parse_failed.

### Fixed

- **`orchestrator/bundle_io.py`** — `_narrative_summary` 가 섹션당 prose 를 문장 경계에서
  발췌(`_SECTION_PROSE_CAP=320`)해 '구조적 개요'만 summary 로 전달(입력 비대화 방지).
  geo summary 4,833 → 2,462자. 살은 ScriptWorker 가 붙인다(5분 대본은 응축).
- **`workers/base_llm_worker.py`** — `_extract_json_block` 견고화: 서두 prose + 본문 중간
  ```json 블록 / 첫 균형 {...} 객체(문자열 내 중괄호·이스케이프 고려) 추출. 모델이 형식
  지시를 어기고 펜스·서두를 붙여도 도메인 JSON 회수.
- **`docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md`** — LLM-AP-005 기록(C6).
- **`tests/test_base_llm_worker.py`** — 서두+펜스/균형객체 추출 테스트.

---

## [v0.20.0] — 2026-05-25

**실물 v5.5.0 emit 연동 — §11 갭 수정 + 라벨 척추 provenance 합성**. agents_reviewer
실제 번들 2건(fin/geo)으로 수신 모델 대조 + 어댑터 강화.

### Fixed

- **`schemas/models.py`** — `BundleMapArc.highlight` 필드 추가. 실물 geo 번들의 map arc 가
  `highlight` 를 emit 하는데 모델에 없어 거부되던 §11 갭 수정(extra=forbid). additive.

### Added

- **`orchestrator/bundle_io.py`** — `claims=[]`(v5.5.0 현실)일 때 라벨 척추를
  charts/map `provenance.verification` + contradictions 에서 합성: 차트→claim
  (measured→`<확인>`, inference→`<추론>`), map→claim, contradictions→`disputed`(`<반박됨>`).
  섹션 prose 는 `summary` 로 실어 ScriptWorker 가 발화형 변환(계약 §6). bundle.claims 가
  차 있으면(v5.6+) 직매핑.
- **`tests/test_bundle_flow.py`** — v5.5.0 빈 claims 합성 + arc.highlight 수용 4종(309 통과).
- 실물 검증: fin/geo 번들이 우리 v0.20.0 수신 모델로 검증 통과(arc 수정 후), 어댑터가
  라벨 보유 claim(fin 5 / geo 6) + 서사 summary(4천여 자) 생성 확인.

---

## [v0.19.0] — 2026-05-25

**영상 문법 재설계 — key takeaway 중앙 + 전체 나레이션 자막 바 + 인용 강조**. 글자 도배
슬라이드에서 "화면엔 핵심만, 음성+자막" 형태로(레퍼런스 브리핑 스타일).

### Added

- **`remotion/src/Briefing.tsx`** — 레이아웃 재설계: 중앙 key takeaway(caption) 크게,
  하단 **자막 바**에 전체 narration, 좌상단 브랜드, 상단 출처, 우상단 검증 라벨 배지.
  인용(`isQuote`)은 테마 강조색 + 인용부호(`" "`/`「 」`) + 좌측 강조 보더로 명확히 구분.
- **`schemas/models.py`** — `RenderSceneProps`에 `source`(상단 출처 텍스트) + `isQuote`
  (인용 표기 신호) 필드 추가(additive, schema_version 1 유지).
- **`orchestrator/render_io.py`** — caption 의 인용부호 휴리스틱으로 `isQuote` 자동 set
  (정식 인용 마킹은 ScriptWorker/bundle pull_quote 도입 시 교체).
- **`tests/test_render_flow.py`** — isQuote 휴리스틱 테스트(305 통과). still 프레임 2종
  (정상/인용)으로 레이아웃 실물 검증.

### Notes

- `source` 텍스트 배선(소스체인/bundle sources)은 다음 단계(bundle 어댑터 강화)와 함께.

---

## [v0.18.1] — 2026-05-25

**외부 계약 v1 draft 보정 동기화 — map.id + section.map_ref resolve**. seam 에서 보고한
`map_ref` 미해소 갭을 agents_reviewer 가 "단일 map + id" 로 확정(정본 계약 보정) → 우리
수신 mirror 반영.

### Changed

- **`schemas/models.py`** — `BundleMap.id` 필드 추가. `ReportBundle` model_validator 에
  `section.map_ref → map.id` resolve 검증 추가(보고서당 단일 map, 다중 지도 회피).
- **`tests/test_bundle_flow.py`** — map_ref resolve / dangling map_ref 거부 테스트(304 통과).
- 계약 schema_version 무증분(draft 보정, 양측 합의).

---

## [v0.18.0] — 2026-05-25

**외부 연동: agents_reviewer `report_bundle` 수신 (인터페이스 계약 v1, 텍스트 슬라이드 seam)**.
agents_reviewer 의 보고서 분석 데이터를 우리 `research_dossier` 로 흡수하는 새 intake 경로
(`build-research-dossier` LLM 단계의 드롭인 대체). 이번 단계는 차트 없이 컨테이너·매핑을
검증하는 ② seam.

### Added

- **`schemas/models.py`** — `ReportBundle` 수신 모델 + 하위 모델(Producer/Report/Theme/
  Provenance/Chart/Map·Marker·Arc·Legend/Section/Evidence/Claim/Signal/Contradiction/
  Source/Confidence). 계약 v1 의 소비자측 미러. `extra="forbid"` fail-closed +
  `model_validator` 로 bundle 내 id unique + chart_refs/claim_refs resolve 강제(§8).
  차트 `data` 모양 SSOT 는 agents_reviewer `schemas.py` 라 `Any` 로 통과(§9, 이중 SSOT 회피).
- **`orchestrator/bundle_io.py`** — `load_report_bundle`(검증 로드) +
  `bundle_to_research_dossier`(순수 변환: claims→ResearchClaim 라벨 무손실,
  quote_or_data→quote, signals→open_questions).
- **`orchestrator/bundle_service.py`** — `import_report_bundle` 오케스트레이션
  (source_completeness_review → research_in_progress, research_service 동형).
- **`import-bundle {pid} --file <path>`** CLI 서브커맨드.
- **`tests/test_bundle_flow.py`** — 모델 검증 + 어댑터 14종 (302 통과).

### Changed

- 라벨 척추: bundle `provenance.verification`(=`ResearchClaimStatus`) 단일 축에서 화면 라벨
  파생, 그대로 신뢰(재검증 floor 없음 — 사용자 결정). `model_forecast→inferred` 매핑(producer).

---

## [v0.17.0] — 2026-05-24

**대본 규칙: 4~6분 길이 + 후속 안내 마무리**. 브리핑 포맷 규칙을 script_worker 에 적용.

### Changed

- **`workers/script_worker.py`** — system prompt 규칙 추가:
  - 영상 길이를 **4~6분(240~360초)** 으로 제한(total_est_duration_sec 가 그 범위). manifest
    target_duration_min(3~20)과 별개의 스크립트 포맷 운영 목표.
  - **마지막 세그먼트는 항상 '후속 안내' 마무리**("앞으로도 지속 확인하고 새 사실은 이어서
    전하겠다" 뉘앙스)로 끝내되 매번 표현을 다르게. label=null, claim_refs 비움 허용.
- 본 규칙은 이후 `build-script` 생성분부터 적용(기존 samples 대본은 규칙 전 스냅샷).

---

## [v0.16.0] — 2026-05-24

**TTS 발음 안전 — 생성 차단 + 자동 린터 (재발 방지)**. ElevenLabs 합성을 들어보니
나레이션의 약어(USGS/CWA/OSINT 등)를 영어식으로 읽어 "AI 티"가 났다. 사용자가 제공한
실무 표기-해석 오류 리스트(50+)를 두 갈래로 흡수.

### Added

- **`orchestrator/tts_lint.py`** — `lint_narration` 순수 린터. narration 의 TTS-위험
  표기(로마자 약어 / 시각 콜론 / 날짜 점·하이픈 / 화살표 / 범위 / 슬래시 / 천단위 콤마 /
  숫자+영문단위 / 버전 / URL·이메일 / 파일경로 / 기호)를 카테고리별 탐지. 한국어 숫자·
  단위는 정상. (한글이 유니코드 \w 라 \b 대신 숫자 룩어라운드.)
- **`orchestrator/main.py`** — `lint-script {pid} [--strict]` CLI + `build-script` 가
  생성 직후 TTS-lint 요약 자동 출력.
- **`tests/test_tts_lint.py`** — 카테고리별 탐지 + 깨끗한 한국어 통과 (288 통과).

### Changed

- **`workers/script_worker.py`** — system prompt "TTS 발음 안전 규칙" 확장(약어→한국어,
  날짜·시각·범위·슬래시·단위·버전·URL·기호 발화형, 영문/기호는 caption 에만).
- **`docs/ANTIPATTERNS/TTS_ANTIPATTERNS.md`** — 부록 A: 사용자 실무 리스트 정리.
- **`samples/hualien2024/`** — TTS-안전 규칙으로 대본·scene 재생성(약어 제거).

---

## [v0.15.7] — 2026-05-24

**build-audio 세그먼트 진행 로그**. 백엔드 합성은 건당 수 초(외부 API)라 16개를 도는
동안 출력이 없어 "멈춘 것처럼" 보이는 혼동(실제 사용자). 건별 `[i/n] ... 합성/완료` 로그.

### Changed

- **`orchestrator/audio_service.py`** — build_audio 가 세그먼트별 진행을 stdout 으로 출력.

---

## [v0.15.6] — 2026-05-24

**ElevenLabs 무료 플랜용 mp3 기본 출력**. 권한·목소리 다 통과한 뒤에도 `500
service_unavailable` — 원인은 요청한 `pcm_16000` 출력이 무료 플랜에서 막힘(무료는 mp3만).
사용자 실제 무료 키에서 발견(재현 일관).

### Fixed

- **`workers/tts_backends.py`** — ElevenLabs 기본 출력 `mp3_44100_128`(무료 OK).
  `ELEVENLABS_OUTPUT_FORMAT` 로 변경 가능(유료/정밀 길이는 `pcm_16000`→wav). 백엔드별
  `file_ext` 추가, mp3 는 CBR 비트레이트로 길이 추정(`_mp3_duration_sec`).
- **`orchestrator/audio_service.py`** — 출력 파일 확장자를 백엔드 `file_ext` 로 결정
  (mp3/wav). Remotion `<Audio>` 는 둘 다 재생.
- **`tests/test_audio_flow.py`** — mp3 기본 출력 단언 (276 통과).

---

## [v0.15.5] — 2026-05-24

**ElevenLabs 기본 voice 폴백 (voices_read 권한 불요)**. TTS 권한만 있는 키로
`build-audio --backend elevenlabs` 시 `401 missing_permissions voices_read` 로 실패.
목소리 자동선택을 위해 `GET /v1/voices` 를 호출했는데 그게 voices_read 권한을 요구.
사용자 실제 키에서 발견.

### Fixed

- **`workers/tts_backends.py`** — voice 미지정 시 `/v1/voices` 조회 대신 기본 premade
  voice(`21m00Tcm4TlvDq8ikWAM`, Rachel)로 폴백 → **text_to_speech 권한만으로 동작**.
  voice 인자 > ELEVENLABS_VOICE_ID > 기본. 본인 목소리/클론은 ELEVENLABS_VOICE_ID 지정.
- **`tests/test_audio_flow.py`** — 기본 voice 사용 시 GET 미호출 + POST 가 기본 voice id,
  ELEVENLABS_VOICE_ID override 검증 (276 통과).

---

## [v0.15.4] — 2026-05-24

**Windows npx 실행 버그 수정 (RENDER-AP-002)**. Windows 에서 `render-debug` 가
`npx/node 를 찾을 수 없습니다` 로 실패 — Node 는 설치돼 있고 셸에선 `npx` 동작하나,
Python subprocess 가 `npx.cmd`(배치)를 PATHEXT 없이 못 찾음. 사용자 실제 Windows 발견.

### Fixed

- **`orchestrator/main.py`** — `shutil.which("npx")` 로 실제 경로(Windows 면 npx.cmd)
  해석 후, 배치면 `cmd /c` 경유 실행. POSIX 영향 없음.
- **`docs/ANTIPATTERNS/RENDER_ANTIPATTERNS.md`** — RENDER-AP-002.

---

## [v0.15.3] — 2026-05-24

**TTS env 값 공백 strip (Windows `set` 트레일링 스페이스)**. ElevenLabs 키에 뒤 공백이
붙어 `httpx ... Illegal header value` 로 실패. Windows `set VAR=값 ` 이 뒤 공백을 값에
포함시킨 게 원인 (실제 사용자 환경).

### Fixed

- **`workers/tts_backends.py`** — ElevenLabs(api_key/voice/base_url/model_id) 및
  Voicebox(url/profile/lang) 환경변수 값을 `.strip()`. 트레일링 공백/탭에 안 깨짐.
- **`tests/test_audio_flow.py`** — 뒤 공백 키 strip 회귀 테스트 (275 통과).

---

## [v0.15.2] — 2026-05-24

**requirements.txt cp949 디코드 버그 수정 (Windows)**. 한국어 Windows 에서
`pip install -r requirements.txt` 가 `UnicodeDecodeError: 'cp949' ... 0xe2` 로 실패.
pip 가 requirements 파일을 로케일 코덱(cp949)으로 읽는데 파일에 한글 주석 + en-dash
같은 UTF-8 문자가 있어서였다. 사용자의 실제 Windows 실행에서 발견.

### Fixed

- **`requirements.txt`** — 주석을 ASCII(영문)로, en-dash→hyphen. 상단에 "ASCII-only
  유지" 주석 추가(재발 방지). 패키지 목록은 동일.
- 워크어라운드(구버전 받은 경우): `set PYTHONUTF8=1` 후 pip install.

---

## [v0.15.1] — 2026-05-24

**로컬 테스트 샘플 + 가이드**. 클라우드 세션에서 만든 hualien2024 산출물은 그 세션
안에만 있어, 사용자가 본인 PC 에서 대본+음성 영상을 바로 테스트할 수 있도록 동일
산출물을 커밋.

### Added

- **`samples/hualien2024/`** — 화롄 지진 브리핑의 project_manifest / research_dossier /
  full_script / scene_manifest JSON (실제 claude run 산출물). `projects/` 로 복사하면
  research/script 재생성 없이 build-audio + render-debug 만으로 음성+영상 테스트 가능.
- **`docs/RUN_LOCAL.md`** — ElevenLabs 키만으로 음성 입히고 렌더하는 최소 절차
  (복사 → build-audio --backend elevenlabs → render-debug). 백엔드 교체 안내 포함.

---

## [v0.15.0] — 2026-05-24

**ElevenLabs 백엔드 "키만 있으면 동작" 보강 + 통합 검증**. 사용자가 default-voice 경로로
ElevenLabs 선택. voice ID 안 찾아도 되게 자동 선택 추가.

### Changed

- **`workers/tts_backends.py`** — `ElevenLabsTTSBackend`: 목소리 미지정 시
  `GET /v1/voices` 로 계정 첫 목소리 자동 선택(voice > ELEVENLABS_VOICE_ID > auto).
  `ELEVENLABS_BASE_URL`(기본 api.elevenlabs.io)·`ELEVENLABS_MODEL_ID`(기본
  eleven_multilingual_v2, 한국어) 환경변수화. pcm_16000 → wav(길이 측정) 유지.

### Tests

- **`tests/test_audio_flow.py`** — `_MockElevenLabsServer`(GET /v1/voices + POST
  /v1/text-to-speech/{id}). 키만으로 자동 목소리 선택→합성→audio_manifest, 요청이
  xi-api-key 헤더 + output_format=pcm_16000 계약을 따름을 실 소켓 검증. 키 누락 시
  CLI exit 1 (274 통과).

---

## [v0.14.1] — 2026-05-24

**Voicebox 백엔드 파이프라인 통합 검증**. 실제 음성 합성(Voicebox+GPU+가중치)은 이
환경에서 불가하지만, **우리 통합 쪽**(HTTP 어댑터 → audio_manifest)이 도는지 Voicebox-모양
mock 서버로 실 소켓 검증.

### Tests

- **`tests/test_audio_flow.py`** — `_MockVoiceboxServer`(스레드 HTTP, `POST /generate` →
  무음 wav). voicebox 백엔드가 (1) audio/wav 응답, (2) JSON+base64 응답 모두 처리해
  audio_manifest+wav 생성, (3) 요청이 문서화된 `{text, profile_id, language}` 계약을
  따름을 검증 (272 통과). 신경망 합성만 Voicebox 몫, 우리 통합은 실제 작동 확인.

---

## [v0.14.0] — 2026-05-24

**Voicebox TTS 백엔드 흡수** (github.com/jamiepine/voicebox, MIT). 로컬 음성복제 앱의
FastAPI 서버를 HTTP 로 호출하는 `voicebox` 백엔드 추가. 무거운 모델/가중치/GPU 는
Voicebox 쪽이고 우리 repo 는 가벼운 어댑터만 유지(벤더링 아님).

### Added

- **`workers/tts_backends.py`** — `VoiceboxTTSBackend` (name="voicebox"). `POST {OSINT_
  VOICEBOX_URL=http://127.0.0.1:17493}/generate {text, profile_id, language}`. profile_id
  는 `OSINT_VOICEBOX_PROFILE`/voice 인자, 언어 `OSINT_VOICEBOX_LANG`(기본 ko). 응답이
  audio bytes/JSON(path·base64) 양쪽을 방어적으로 처리, wav 면 길이 측정·아니면 추정 폴백.
- **`tests/test_audio_flow.py`** — voicebox 등록 + profile 미지정 가드 (269 통과).

### Notes

- **검증은 사용자 로컬에서**: 이 클라우드 환경은 HF(가중치)를 allowlist 차단(`Host not in
  allowlist`)하고 Voicebox 서버도 없어 합성 실검증 불가. 어댑터 + stub 테스트만 검증.
  사용자 머신에서 Voicebox 앱 실행 → `build-audio <pid> --backend voicebox --voice <profile_id>`.
- 사양: Voicebox 는 엔진 선택형 — LuxTTS(~1GB VRAM, CPU 150x)/Kokoro(82M) 는 저사양, Qwen3/
  TADA 는 GPU 권장. 배치 합성이라 저사양도 실용적. GPU/부담은 Voicebox 측, 우리 repo 무관.

---

## [v0.13.0] — 2026-05-24

**수직 슬라이스 V4b: 영상-음성 싱크**. render_props 가 scene + script + audio 의 최종
결합점이 되어, audio_manifest 가 있으면 **실측 음성 길이로 scene 타이밍을 재계산**하고
각 scene 에 나레이션 wav 를 단다. Remotion `Briefing` 이 `<Audio>` + `staticFile` 로
오디오 트랙을 삽입(렌더 시 `--public-dir`=project_dir). 영상이 음성과 동기화됨.

### Added / Changed

- **`schemas/models.py`** — `RenderSceneProps.audioPath` 추가 (Optional).
- **`orchestrator/render_io.py`** — `build_render_props(audio_manifest=...)`: 음성 길이로
  duration/start 재계산 + audioPath. `build_and_persist_render_props` 가 audio_manifest 를
  자동 로드(있으면). 무음 폴백 유지(하위호환).
- **`remotion/src/Briefing.tsx`** — scene 에 `<Audio src={staticFile(audioPath)}>`.
- **`orchestrator/main.py`** — `render-debug` 가 `--public-dir`=project_dir 전달.
- **`tests/test_render_flow.py`** — 오디오 반영/무음 폴백 (267 통과).

### Verified

- hualien2024 재렌더: 14136 프레임(471초, **오디오 길이 기반** 재계산) + 오디오 트랙
  muxing(28.9MB). staticFile/public-dir 정상. 소리는 stub(무음) — 실제 음성은 로컬
  TTS/ElevenLabs 백엔드 필요.

---

## [v0.12.0] — 2026-05-23

**수직 슬라이스 V4: TTS 흡수 (교체 가능 백엔드)**. full_script → 나레이션 wav +
audio_manifest.json. 영상의 무음 한계를 메우기 위한 음성 단계. 백엔드를 갈아끼울 수
있게 설계: `local`(기본·프라이버시·무료) / `elevenlabs`(외부 API·고품질·opt-in) /
`stub`(테스트). 실제 음성 길이를 담아 후속 타이밍 정확도 기반 마련.

### Added

- **`workers/tts_backends.py`** — `TTSBackend` 추상화 + Stub/Local/ElevenLabs 구현 +
  `get_backend`. local 은 `OSINT_TTS_CMD`, elevenlabs 는 `ELEVENLABS_API_KEY`(커밋 금지).
- **`schemas/models.py`** — `AudioManifest` (+ `AudioSegment`).
- **`orchestrator/audio_io.py`** — `08_audio/audio_manifest.json` 영속화/로딩/경로.
- **`orchestrator/audio_service.py`** — `build_audio`: full_script → 세그먼트별 합성 →
  manifest (실측 길이).
- **`orchestrator/main.py`** — `build-audio {pid} [--backend] [--voice]` CLI.
- **`tests/test_audio_flow.py`** — 백엔드 추상화 + stub CLI + 미설정 실패 (265 통과).

### Docs

- **`docs/06` §8.5** — TTS 음성 권리(본인 목소리만, elevenlabs opt-in 트레이드오프).
- docs/03/05/13 동기화.

---

## [v0.11.1] — 2026-05-23

**렌더 환경 대응 (RENDER-AP-001) + 첫 실물 영상**. V3 첫 실 렌더에서 Remotion 의
chromium headless-shell 자동 다운로드가 네트워크 allowlist(403)에 막힘. 머신의
chrome-headless-shell 을 자동탐지해 `--browser-executable` 로 넘기도록 수정 →
hualien2024 영상(13170 프레임, 7분19초, 27MB) 렌더 성공. **topic→영상 파이프라인 첫 완주.**

### Fixed

- **`orchestrator/main.py`** — `render-debug` 에 `_detect_headless_shell()` 자동탐지 +
  `--browser-executable` 플래그 + `OSINT_HEADLESS_SHELL` 환경변수 override. full chrome
  가 아닌 chrome-headless-shell 만 채택(full chrome 는 old-headless 미지원 launch 실패).

### Docs

- **`docs/ANTIPATTERNS/RENDER_ANTIPATTERNS.md`** — 신규. RENDER-AP-001 기록.

---

## [v0.11.0] — 2026-05-23

**수직 슬라이스 V3: Remotion 최소 렌더**. scene_manifest + full_script → render_props.json
→ Remotion `Briefing` 컴포지션(텍스트 슬라이드)으로 draft_debug.mp4. 미검증/추론/주장
라벨이 슬라이드 배지로 표시된다. 이로써 topic → 영상까지 파이프라인이 처음으로 관통.

### Added

- **`remotion/`** — Remotion 프로젝트 (package.json/tsconfig/src). `Briefing` 컴포지션:
  scene 당 풀스크린 슬라이드(캡션+나레이션+라벨 배지+출처 표기), calculateMetadata 로
  총 길이를 props 에서 산출.
- **`schemas/models.py`** — `RenderProps` (+ `RenderSceneProps`). camelCase (TS 친화).
- **`orchestrator/render_io.py`** — `build_render_props`(순수: scene_manifest+full_script
  join) + `09_render/render_props.json` atomic 영속화.
- **`orchestrator/main.py`** — `render-debug {pid} [--props-only]` CLI (props 생성 →
  `npx remotion render` → draft_debug.mp4, state 전이 없는 미리보기).
- **`tests/test_render_flow.py`** — render_props 빌더(순수) + render-debug --props-only
  CLI (256 통과). 실제 Remotion 렌더는 실행 검증.

---

## [v0.10.0] — 2026-05-23

**수직 슬라이스 V2: 최소 Scene**. `full_script → scene_manifest.json` 을 만드는
결정론적 빌더 + `build-scene` CLI. 텍스트 슬라이드 영상이 목표라 LLM 없이 세그먼트
1개를 SceneEntry 1개로 매핑(누적 타이밍, 캡션, 라벨 신호). hualien2024 실행으로 16
scene / 7.32분 생성 확인 — 미검증/추론/주장 세그먼트에 inference_label_required 정확 표기.

### Added

- **`orchestrator/scene_builder.py`** — `build_scene_manifest(full_script)` 순수 함수.
  segment→SceneEntry 1:1, start_sec 누적, inference_label_required=segment.label 유무,
  source_link_required=claim_refs 유무.
- **`orchestrator/scene_io.py`** — `06_scene/scene_manifest.json` atomic 영속화·로딩 +
  `build_and_persist_scene_manifest`.
- **`orchestrator/main.py`** — `build-scene {pid}` CLI (precondition script_writing →
  `script_review` 흡수 → `scene_planning` 전이).
- **`tests/test_scene_flow.py`** — 순수 빌더 결정론·매핑 + CLI happy/precondition (252 통과).

---

## [v0.9.0] — 2026-05-23

**Phase 6 Script (수직 슬라이스 V1)**. `research_dossier → full_script.json` 을 만드는
ScriptWorker + `build-script` CLI 추가. 별도 Blueprint 단계를 흡수해 dossier 에서 곧장
대본을 뽑는다. 실제 claude run 으로 검증 — claim status 라벨(`<미검증>`/`<추론>`/`<주장>`
/`<반박됨>`)이 research→script 로 무손실 전파되고, 미검증 내용은 헤지 서술, 목표 길이
(8분) 분량 맞춤 확인.

### Added

- **`schemas/models.py`** — `FullScript` (+ `ScriptChapter` / `ScriptSegment`).
  schema_version 1 유지. segment.label 로 미검증/추론/주장/반박 항목 영상 라벨 추적.
- **`workers/script_worker.py`** — `ScriptWorker` (BaseLLMWorker, response).
- **`orchestrator/script_io.py`** — `05_script/full_script.json` atomic 영속화·로딩.
- **`orchestrator/script_service.py`** — `run_script_worker` (precondition → worker →
  영속화 게이트 → `research_in_progress→blueprint_review→script_writing` 전이).
- **`orchestrator/main.py`** — `build-script {pid} [--backend] [--force]` CLI.
- **`tests/test_script_flow.py`** — happy/검증실패/precondition/프롬프트 회귀 (247 통과).

### Changed

- **개발 방향**: 수직 슬라이스로 전환 (실물 영상 최단경로 + 실제 LLM run 검증).
  codex 외부 리뷰(C10.1) 한시 중단. docs/13 에 기록.

---

## [v0.8.1] — 2026-05-23

**LLM 브리지 response 모드 격리 (LLM-AP-004)**. 6A 를 실제 `claude` 로 처음 돌렸더니
`claude -p ... --output-format json` 이 한 방 JSON 이 아니라 **에이전트로 22턴**(repo
CLAUDE.md/훅을 물고 commit·push 시도, 6분/$0.74, JSON 아님)을 도는 사고 발견. stub
테스트가 subprocess 를 안 타서 못 잡던 실 환경 이슈.

### Fixed

- **`workers/base_llm_worker.py`** — `CLI_INVOCATION` 의 claude response 모드에
  `--tools ""` + `--no-session-persistence` 추가, `_invoke_llm` 이 subprocess 를 repo
  밖 중립 cwd 에서 실행 (CLAUDE.md 자동 탐색 차단). 실측 22턴/6분/$0.74 → 1턴/1.3초/$0.005.

### Docs

- **`docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md`** — LLM-AP-004 신규 기록.
- **`docs/ADDENDUM_04`** §4.1/§5.1 — response 모드 호출 형태/격리 규칙 동기화.

---

## [v0.8.0] — 2026-05-23

**Phase 6A Research 구현**. source_registry + manifest.initial_links 를 입력으로
영상 서사의 주장-근거 페어(`ResearchDossier`)를 생성하는 ResearchWorker 와
`build-research-dossier` CLI 를 추가. Phase 5 패턴(모델→worker→io→thin CLI→전이)을
답습. 사용자 사전 제공 리포트(initial_links)는 2차/파생 시드로 다루고 1차 출처 별도
검증을 프롬프트·스키마에 강제. state `source_completeness_review → research_in_progress`.

### Added

- **`schemas/models.py`** — `ResearchDossier` (+ `ResearchSeed` / `ResearchClaim` /
  `Evidence` / `ResearchClaimStatus` enum / `CLAIM_STATUS_LABELS` 매핑). schema_version 1
  유지 (additive). claim 의 검증 상태가 SSOT 이고 영상 라벨(`<미검증>` 등)은 파생.
- **`workers/research_worker.py`** — `ResearchWorker` (BaseLLMWorker, response 모드).
  build_user_prompt 는 `.replace()` 로 source_registry + 시드 합성, 사용자 질문 없이
  open_questions/notes 로만 신호 (C4).
- **`orchestrator/research_io.py`** — `04_research/research_dossier.json` atomic 영속화·
  로딩·경로 SSOT (source_registry_io 패턴).
- **`orchestrator/research_service.py`** — `run_research_worker` thin orchestration
  (precondition → worker → 영속화 검증 게이트 → 전이). idempotent (유효 dossier 시 skip).
- **`orchestrator/main.py`** — `build-research-dossier {pid} [--backend] [--force]` CLI.
- **`tests/test_research_flow.py`** — happy path / stub 검증 실패 / state precondition /
  영속화·idempotency / 워커 프롬프트 회귀.

### Docs

- **`docs/05`** §3.4c (ResearchDossier), **`docs/03`** (Research Agent 행 → workers/),
  **`docs/12`** §3 (claim 라벨 매핑), **`docs/13`** (6A ✅ 표기) 동기화.

---

## [v0.7.3] — 2026-05-23

**Phase 6 세부 분해 (서브스텝) 문서화**. Phase 6(Research/Script/Scene)를 6A~6E
서브스텝으로 분해하여 docs/13 로드맵에 추가. 각 서브스텝의 산출물·워커·입력·state/Gate·
증분 단위를 표로 정리하고 Phase 5 패턴(모델→worker→io→CLI→Gate) 답습 원칙을 명시.

### Docs

- **`docs/13_IMPLEMENTATION_ROADMAP.md`** — "Phase 6 세부 분해" 서브섹션 추가
  (6A Research / 6B Evidence Guard / 6C Blueprint / 6D Script / 6E Scene).

---

## [v0.7.2] — 2026-05-23

**목표 영상 길이 범위 3~20분으로 통일**. 기존 "15–20분" 가정을 풀어 짧은 브리핑부터
가능하게 하고, 웹 폼이 1~180으로 과하게 열려 있던 것을 지원 범위로 좁혔다.

### Changed

- **`schemas/models.py`** — `ProjectManifest.target_duration_min` 과
  `IntakePlan.target_duration_min` 에 `ge=3, le=20` 제약 추가 (schema_version 1 유지).
- **`web/intake_page_app.py`** — 새 프로젝트 폼의 길이 입력을 `min=3 max=20` 으로,
  `_parse_duration` clamp 를 1~180 → 3~20 으로.
- **docs** — roadmap Phase 6 완료 기준 "15–20분" → "3–20분", 05 스키마 스펙 범위 표기.

### Tests

- 신규 2 케이스 (범위 밖 CLI 거부, 웹 폼 clamp). 전체 234 → 236 통과.

---

## [v0.7.1] — 2026-05-23

**외부 코드 리뷰 1차 반영** (codex review, v0.7.0 대상). High 2 / Medium 3 / Low 2 를
모두 흡수 (false positive 없음).

### Fixed

- **`web/intake_page_app.py:create_project`** — `run_intake_planner` 의 `ValueError`
  (상태 전이 실패 — 동시 상태 변경 등) 와 예기치 못한 예외를 구조화 JSON 으로 처리
  (각각 409 "retry" / 500 + traceback 로깅). 이전엔 `IntakePlanningError` 만 잡아
  나머지가 비구조화 500 으로 샜다. (codex High2)
- **`orchestrator/intake_service.py`** — 최종 `intake_pending_user` 전이가
  `resume_project` 재호출 대신 in-memory manifest 를 사용 — worker 완료 후 재로딩
  사이의 race window 제거 (planner 는 manifest 를 건드리지 않음). (codex High1)

### Changed

- **`web/intake_page_app.py`** — 잘못된 `Content-Length` 헤더는 무시하지 않고 400,
  잘못된 `backend` 는 조용한 claude fallback 대신 400. (codex Med1/Med3)
- **`orchestrator/project_manager.py`** — `initial_links` 를 입력 경계에서 정규화
  (`_normalize_initial_links`): 제어문자/공백 제거, `http(s)://` 만 유지, 링크당
  2048자·최대 50개 cap. 사용자 링크가 IntakePlanner 프롬프트에 삽입되는 trust
  boundary 를 강화 (prompt-injection/구조 훼손 방지). (codex Med2)
- **`workers/base_llm_worker.py` 외 3개 worker** — `llm_backend` 를 `ClassVar` 에서
  일반 속성으로 변경하여 인스턴스 단위 override (`worker.llm_backend = backend`) 가
  타입상 합법이 되도록 → `# type: ignore[misc]` 제거. (codex Low1)
- **`orchestrator/intake_service.py`** — 미사용 `projects_root` 파라미터 제거
  (`worker_args.projects_root="projects"` 고정, cfg 와 단일 출처). (codex Low2)

### Tests

- 신규 2 케이스 (링크 정규화 drop, 잘못된 backend 400). 전체 232 → 234 통과.

---

## [v0.7.0] — 2026-05-23

**웹 주제 입력 진입 화면 + 초기 링크 주입**. 그동안 CLI 전용이던 "주제 입력 → 인테이크
계획 생성" 흐름을 웹으로 끌어올렸다. 사용자가 사전 확보한 자료 링크(분석 리포트 등)를
프로젝트 생성 시 함께 넣으면 IntakePlanner 가 계획에 반영한다.

### Added

- **`web/intake_page_app.py`** — `GET /new` (주제/카테고리/길이/초기 링크 입력 폼) +
  `POST /new` (검증 → `new_project` → `IntakePlanner` → `/intake/{pid}` 303 리다이렉트).
  루트 `/` 는 `/new` 로 리다이렉트. content-length 상한·project_id 검증·중복 409·
  planner 실패 500 처리.
- **`orchestrator/intake_service.py`** (신규) — `run_intake_planner` : `created`/
  `intake_planning` → `intake_pending_user` 전이 + worker 실행 + idempotency 를 한
  함수로. CLI(`plan-intake`)와 Web(`POST /new`)이 공유하는 단일 출처.
- **`ProjectManifest.initial_links: list[str]`** — 생성 시 사용자 사전 제공 링크.
  additive (schema_version 1 유지).
- **`new-project --link URL`** (반복 가능) + `new_project(initial_links=...)`.
- IntakePlanner 프롬프트에 "사용자 사전 제공 자료(manual_user_provided 후보)" 섹션
  추가 — 링크가 있으면 관련 required_item 의 default_mode 를 link_provide 로 유도.

### Changed

- **`orchestrator/main.py:_cmd_plan_intake`** — 오케스트레이션을 `intake_service` 로
  위임하는 thin wrapper 로 리팩토링 (동작·exit code 보존).

### Tests

- 신규 10 케이스 (초기 링크 영속화·프롬프트 반영, 웹 `/new` 폼 렌더·생성·리다이렉트·
  중복/검증 오류). 전체 222 → 232 통과.

---

## [v0.6.1] — 2026-05-23

**외부 코드 리뷰 1차 반영** (codex review, v0.5.5/v0.6.0 대상). Critical/Medium/Nit
중 합의된 항목 흡수. High(빈 partials strict 모드) 와 일부 Low 는 false positive /
scope 밖으로 보류 (DEVLOG 근거 명시).

### Fixed

- **`orchestrator/main.py`** — `build-source-registry` 의 `source_registry.json`
  영속화 단계에서 발생하는 디스크 `OSError` 가 잡히지 않아 controlled exit code
  대신 uncaught exception 으로 종료되던 갭 수정. report persist 의 `OSError`
  처리와 대칭으로, 두 영속화 단계 중 어디서 깨지든 상태 전이를 막는다.

### Changed

- **`orchestrator/source_completeness_checker.py`** — severity 카운터를
  `str(i.severity)` 로 정규화하여 `CompletenessIssue.model_config` (`use_enum_values`)
  변경에 결합되지 않도록 robustness 보강.

### Added

- **`schemas/models.py`** — `CompletenessIssueType.RIGHTS_STATUS_UNKNOWN_VALUE`
  신규 값. 정책 §2 미정의 권리 상태(스키마 drift) 를 known `review_required` 와
  구분되는 전용 진단으로 표면화. `SourceEntry.reliability_score` 와
  `SourceCompletenessReport.reliability_threshold` 에 `ge=0.0, le=1.0` 범위 제약
  추가. 모두 additive — `schema_version` 1 유지.

---

## [v0.6.0] — 2026-05-23

**Phase 5 완료** — Source Registry & Source Completeness Check. roadmap §42 의
두 산출물 (`source_registry.json` + `source_completeness_report.json`) 이 모두
생성되고, Review Gate 2 (`source_completeness_review`) 로 전이한다.

### Added

- **`schemas/models.py`** — `SourceCompletenessReport` (+ `CompletenessIssue`,
  `CompletenessSeverity`, `CompletenessIssueType`). optional 모델 추가이므로
  schema_version 1 유지 (C3). Review Gate 2 입력 산출물.
- **`orchestrator/source_completeness_checker.py`** — 순수 함수
  `check_source_completeness(registry, *, reliability_threshold=0.5)`. 부족 자료
  식별:
  - 사용 가능 (✅): `rights_clear` / `manual_user_provided` → usable_sources 집계.
  - `do_not_use` / `review_required` / `download_failed` / `login_required` /
    `private_or_deleted` → WARNING.
  - `rights_unknown` → INFO (Review Gate 통과 시 사용 가능).
  - `reliability_score < threshold` (strict `<`, 기본 0.5) → WARNING.
  - `risk_flags` 존재 → WARNING (정책 §5).
  - **사용 가능 자료 0개일 때만 BLOCKER** (`no_usable_sources`). overall_status
    ∈ {ready, needs_attention, insufficient}.
- **`orchestrator/source_registry_io.py`** — `persist_source_completeness_report`
  + `source_completeness_report_path`.
- **테스트** — `test_source_completeness_checker.py` (18) + io report round-trip
  (1) + CLI 검증 강화. baseline 204 → 222.

### Changed

- **`orchestrator/main.py`** — `build-source-registry` 가 registry 영속화 후
  completeness report 를 생성하고 `source_collecting → source_completeness_review`
  로 전이. 두 산출물이 갖춰진 뒤에만 전진 (영속화 실패 시 전이 안 함).
- **docs** — `05_DATA_SCHEMA_SPEC.md` 에 `SourceCompletenessReport` 요약 추가,
  `13_IMPLEMENTATION_ROADMAP.md` Phase 5 ✅ 마킹.

---

## [v0.5.5] — 2026-05-23

Phase 5 셋째 PATCH — `source_registry_builder` (순수 함수) 의 **I/O 경계** 를
신설하고 CLI 에 연결한다. partials 가 디스크에 흩어진 채로는 효용이 없으므로,
`02_sources/partials/*.json` 을 로드 → builder → `02_sources/source_registry.json`
영속화하는 wiring 을 추가. builder 의 순수성 (디스크 I/O 없음) 은 유지.

### Added

- **`orchestrator/source_registry_io.py`** — builder 의 I/O 경계.
  - `load_partials(project_id, cfg)` — `02_sources/partials/*.json` 로드 →
    `SourceCollectionPartial[]`. **결정론적 순서** (parsed `task_id` asc, tie-break
    파일명) 로 반환하여 builder 의 caller-ordering 계약 충족. `Path.glob` 의
    OS 의존적 순서를 builder 에 그대로 넘기지 않는다. 손상 partial 은 건너뛰지
    않고 예외 전파 (fail-fast).
  - `persist_source_registry(project_id, registry, cfg)` — atomic write
    (tmp → fsync → rename, 부모 디렉토리 best-effort fsync). `project_manager`
    의 manifest 영속화와 동일 정책.
  - `build_and_persist_source_registry(project_id, *, strict_input_item_id, cfg)`
    — 로딩 → builder → 영속화 thin orchestration. registry + `partial_counter`
    통계 반환.
- **`orchestrator/main.py`** — `build-source-registry {pid}` 서브커맨드.
  state precondition (`source_collecting` 에서만 허용), `--lenient-input-item-id`
  플래그 (builder 의 `strict_input_item_id=False`). 상태 전이는 source
  completeness report 와 함께 처리하는 Phase 5 완료 단계로 미룸 (본 단계는
  registry 영속화까지).
- **테스트** — `tests/test_source_registry_io.py` (15), `test_intake_flow.py` 에
  `TestBuildSourceRegistryCLI` (5). baseline 184 → 204.

---

## [v0.5.4] — 2026-05-23

v0.5.3 (SourceRegistryBuilder) 의 codex 1차 외부 리뷰 흡수 — Critical 0 /
High 2 / Medium 3 / Low 2 / Nit 1. fail-fast invariant 의 두 가지 식별자
무결성 갭 (input_item_id=None 우회, 식별자 정규화 미검증) 을 메우고, 에러
메시지에 operator action hint 를 박는다.

본 PATCH 는 CLAUDE.md C10.3 에 따라 codex 재리뷰 면제 (외부 리뷰 결과 흡수
PATCH).

### Changed

**High 흡수:**

- **`orchestrator/source_registry_builder.py:build_source_registry`** —
  `strict_input_item_id: bool = True` 키워드 인자 추가. pipeline production
  path 의 default 는 strict (None 자체 raise — planner / worker drift 신호).
  도메인 재사용 (다른 collector 가 input_item_id 안 쓰는 경우) 을 위해
  strict=False lenient 모드 보존 — 이 경우 v0.5.3 동작과 동일 (None 끼리는
  충돌 검사 skip). codex High#1 ("None 충돌 검사 우회로 idempotency 약화").

- **`orchestrator/source_registry_builder.py:_validate_identifier`** — 신규
  헬퍼. 모든 식별자 (project_id / task_id / input_item_id / source_id) 에
  대해 **case-sensitive + NFC + 전후 공백 금지** contract 강제. 정규화 후
  매칭이 아니라 의심 변이 자체를 reject — 정규화 매칭은 정상 case 차이를
  충돌로 오인할 수 있고 (`ABC` ↔ `abc`), 침묵 정규화는 식별자 무결성을
  약화시킨다. cross-partial 정규화 충돌이 들어오면 fail-fast 로 raise 하여
  upstream 의 string formatting / OS 정규화 차이 (macOS HFS+ NFD 등) 를
  즉시 노출. codex High#2 ("byte-exact 비교만 수행, 변이 무결성 갭").

**Medium 흡수:**

- **builder 의 모든 raise 메시지** — `action: ...` 형식의 operator next-step
  hint 추가. LLM-AP-003 production breach 신호 시 (1) 어느 task 의 raw
  response 를 비교할지, (2) 머지를 재실행하지 말고 어느 단계를 수정할지,
  (3) idempotency 가드의 어느 로그를 inspect 할지 명시. codex Medium#1
  ("진단 정보는 풍부하지만 cold reader 가 첫 단계를 모름, alert fatigue
  위험"). LLM-AP-003 참조는 유지 — 진단의 정합 근거.

- **`tests/test_source_registry_builder.py`** — codex Medium#2 흡수.
  v0.5.3 의 `test_input_item_id_none_is_allowed_and_skips_collision_check`
  를 두 갈래로 양분: (a) strict default 에서는 raise (negative test),
  (b) strict=False 에서는 v0.5.3 동작 (lenient positive test). 약한
  invariant 의 영속화 방지.

- **`tests/test_source_registry_builder.py`** — codex Medium#3 흡수.
  `IdentifierNormalizationContractTests` 클래스 신설 (10 케이스):
  case-sensitive 충돌 아님 (2), 전후 공백 raise (6 — source_id /
  input_item_id / project_id arg / project_id arg with empty partials /
  task_id, leading / trailing), NFC raise (2 — source_id NFD / input_item_id
  NFD, plus 정상 NFC 통과).

**Low 흡수:**

- **`build_source_registry` docstring** — caller ordering 계약을 "MUST
  provide deterministic order (recommended: sort by task_id asc)" 로 강화.
  다른 loader (e.g. `os.listdir` 의 OS-dependent 순서) 와 mix 시 발생할 수
  있는 비결정성을 docstring 에서 명시. codex Low#1.

- **`tests/test_source_registry_builder.py:CollisionAlwaysRaisesSentinelTests`**
  — sentinel test class 신설 (3 케이스). 미래 dedupe 모드 도입 시 본
  sentinel 이 깨지고, docstring 의 "머지 정책" 섹션도 같이 갱신해야 함을
  코드 레벨에서 마킹. builder docstring 의 dead-path 정책과 코드의 연결
  포인트. codex Low#2.

**Nit 흡수:**

- **`tests/test_source_registry_builder.py:_partial / _entry`** — helper 의
  `kwargs: dict` → `dict[str, object]` 로 타입 정밀화. codex Nit.

### False positives / 흡수 안 함

없음. codex 1차 리뷰의 모든 항목을 흡수.

### Test baseline

- `python -m unittest discover -s tests` : **184/184** (운영 148 + builder
  36; v0.5.3 의 19 → 36 으로 +17 케이스 신설).
- `python -m py_compile orchestrator/source_registry_builder.py` 통과.

### Changed

- **`VERSION`** 0.5.3 → 0.5.4.
- **`CHANGELOG.md`** `last_synced_with: v1.1.0`.
- **`DEVLOG.md`** `last_synced_with: v1.1.0`.

---

## [v0.5.3] — 2026-05-23

Phase 5 의 두 번째 PATCH. SourceCollectionPartial[] 을 정식 SourceRegistry 로
합치는 순수 함수 빌더 도입. 직전 PATCH (v0.5.0 / v0.5.2) 에서 deferred 된 항목
중 §3 표의 1 번 (가장 작고 위험 적은 항목) 부터 진입.

본 PATCH 는 **순수 함수 + Pydantic 합성**. 디스크 I/O / 네트워크 / LLM 호출 모두
없음. 단위 테스트만으로 충분.

본 PATCH 는 새 도메인 컴포넌트 도입 (CLAUDE.md C10.1 의 "권장" 카테고리) — codex
재리뷰 의무 면제. 단, 후속 v0.5.4 (MINOR) 진행 전에 본 PATCH 의 빌더 정책이
실제로 source_intake → partials → registry 의 e2e 흐름에서 정합한지 한 번
재검토 권장.

### Added

- **`orchestrator/source_registry_builder.py`** — 순수 함수 빌더 두 개:
  - `build_source_registry(project_id, partials) -> SourceRegistry` —
    partials 를 합쳐 정식 레지스트리 생성.
  - `partial_counter(partials) -> dict[str, int]` — 빌드 통계 (호출자 로그용).

  **설계 결정 (사용자 확정)**: 본 빌더는 fail-fast 정책 — 충돌 자체가 worker /
  planner 단의 버그 신호이거나 buggy upstream 의 사고이므로 조용히 merge / dedup
  하지 않고 raise. 무결성 사고 은폐 방지. 다섯 가지 invariant:

  1. **cross-partial source_id 충돌**     → raise (LLM-AP-003 echo identifier
                                            production breach 신호)
  2. **cross-partial input_item_id 충돌** → raise (한 input_item_id 는 한
                                            partial, planner / task_queue
                                            idempotency 검증)
  3. **intra-partial source_id 중복**     → raise (Pydantic 가 list uniqueness
                                            강제 안 함, builder 진입 전 검증)
  4. **schema_version 불일치**            → raise (C3 additive-first 위반)
  5. **project_id 불일치**                → raise (다른 프로젝트와 섞임 방지)

  **빈 partial 처리**: `collected_sources` 가 빈 partial 은 통계
  (`empty_partial_count`) 에만 +1, `sources` 에는 기여 없음. "collector 가
  실행됐으나 후보 없음" 을 구분 가능하게.

  **머지 정책 (raise 정책상 도달 불가, 향후 dedupe 모드 재사용 대비
  docstring 으로만 명문화)**:
  - `rights_status`: `do_not_use > review_required > rights_unknown > rights_clear`
    (legal-safe, false negative 회피)
  - `verification_status`: `disputed > unverified > cross_checked > official`
    (의심 우선 — 자동 머지가 임의로 official 로 승격하지 않음)
  - `reliability_score`: `min(a, b)` (정보 손실 최소화)
  - `risk_flags` / `usage_plan`: 순서 보존 합집합 (정보 보존)

- **`tests/test_source_registry_builder.py`** — 신규 19 케이스. happy path 8
  (빈 입력, 단일 partial, 다수 partial 순서 보존, 빈 partial 통계 반영,
  input_item_id=None 허용, schema_version 일치, 필드 통과) + 충돌 / 무결성
  5 (cross source_id / cross input_item_id / intra source_id / project_id /
  schema_version) + counter 3 + 충돌 검출 순서 1 + 추가 보조 케이스.

### Changed

- **`VERSION`** 0.5.2 → 0.5.3.
- **`CHANGELOG.md`** `last_synced_with: v1.1.0`, `last_review: 2026-05-23`.

### Test baseline

- `python -m unittest discover -s tests` : **167/167** (운영 148 + 신규 19).
  실 codex e2e 는 본 PATCH 의 범위 밖 (디스크 I/O / 네트워크 / LLM 호출 없음).

---

## [v0.5.2] — 2026-05-22

v0.5.0 의 codex 1차 외부 리뷰 흡수 (Critical 2 / High 3 / Medium 3 / Low 2 / Nit 5).
worker / planner / tests 의 4 가지 robustness 갭을 메우고, 본 절차 자체의 사용자
워크플로우 적합성을 v0.5.1 에 이어 한 번 더 박는다 (전달 형태 강제 규칙 C10.5).

본 PATCH 는 CLAUDE.md C10.3 에 따라 codex 재리뷰 면제 (외부 리뷰 결과 흡수 PATCH +
본 절차 자체의 수정).

### Changed

**Critical 흡수:**

- **`orchestrator/source_collection_planner.py:task_id_for`** — single-line
  concatenation 만 하던 v0.5.0 구현이 buggy/malicious upstream 의 `/`, `\\`,
  `..`, 매우 긴 item_id 를 그대로 통과시켜 worker 실행 시점의 sandbox guard 까지
  contract drift 됐던 것을 fail-fast 로 승격. (1) item_id 자체에 path
  separator / `..` 토큰 검사, (2) `_TASK_ID_PREFIX{item_id}` candidate 의
  `_is_safe_path_segment` 검증. 양쪽 모두 ValueError. planner 단에서 fail.
- **`workers/source_collector_worker.py:run`** — `BaseLLMWorker.run` 위에 post-
  parse identity invariant 검증을 추가. LLM 응답의 `project_id` / `task_id` /
  `input_item_id` 가 task 와 일치하지 않으면 (Pydantic 은 통과해도) `FAILED` 로
  마킹 + `identity_mismatch:<field>` 에러. cross-task contamination 차단.

**High 흡수:**

- **`SourceCollectorWorker._find_decision`** — 0/1/many 분기 명시. duplicate
  item_id 가 source_intake.json 에 있으면 ValueError (이전엔 first-match-wins
  silent 동작).
- **`SourceCollectorWorker.run` preflight** — `build_user_prompt` 가 raise 하는
  모든 분기 (input_item_id 누락 / intake 부재 / 매칭 결정 없음 / 잘못된 mode /
  중복 / mixed-with-remaining=False) 가 run() 안에서 catch 되어
  `TaskResult(FAILED)` 로 변환. LLM 호출 비용 절감 + task_result.json 추적성 보장.
- **`tests/test_source_collector_worker.py` argv 검증** — index-based adjacency
  (`cmd[idx+1]`) → `_argv_get_option` 헬퍼로 `--name value` 와 `--name=value` 두
  형태 모두 robust 인식. codex CLI 의 옵션 표기 변화에 brittle 하지 않음.

**Medium 흡수:**

- **`workers/source_collector_worker.py`** unused `import json` 제거 (C2 hygiene).
- **`SourceCollectorWorker._preflight_validate`** — `mode == mixed` 이고
  `ai_delegate_remaining == False` 인 경우 ValueError. planner 가 이미
  필터링하지만 worker 단에서도 enforce — 수동/잘못된 task_queue 진입 차단.
- **`tests/test_source_collector_worker.py::test_mentions_source_entry_keys`** —
  9 → 16 필드 (전체) 검증. prompt 에서 일부 필드가 빠지는 회귀 차단.
- **`test_long_user_note_does_not_raise`** — 약 80 KB user_note 도 raise 없이
  envelope 안에 wrap. 명시적 truncation 정책은 후속 PATCH (현재 동작 잠금).

**Low 흡수:**

- **`source_collection_planner.py`** `Optional[set[str]]` → `set[str] | None`
  modern union 스타일 통일.
- **`source_collector_worker.py` system_prompt** — `%TEMP% (Unix /tmp)` →
  "OS 임시 디렉토리 (Windows `%TEMP%`, Unix `/tmp`)" 로 platform 표현 명확화.

**규칙 강화 (사용자 요청, v0.5.0/v0.5.1 운용 사고 반영):**

- **`CLAUDE.md` C10.0** — AI 책임에 (d) 신설: "**codex 환경이 GitHub fetch 못 할
  가능성을 디폴트로 가정**하고 신규/변경 파일 본문을 review-prompt 안에 inline
  으로 (`### FILE: <path>` 헤더 구분) 함께 박는다". v0.5.0 세션에서 codex 클라우드
  fetch 가 HTTP 403 / outbound 차단으로 실패해 리뷰가 blocked 됐던 사고 반영.
  v0.5.1 에서 잠시 박았던 "inline + SendUserFile 동시 노출" 규칙은 사용자가 중복
  거추장스럽다 거부 → C10.5 의 크기 분기 표로 교체.
- **`CLAUDE.md` C10.5** 신설 — review-prompt 본문 전달 형태 강제 규칙. ≤ 30 KB
  는 inline 코드블록 단독, > 30 KB 는 SendUserFile 단독. 4 가지 금지 형태
  (동시 노출 / SendUserFile 단독 with 작은 본문 / 코드블록 분할 / 머신 경로
  placeholder 노출) 를 v0.5.0/v0.5.1 운용 사고 사례와 함께 명시.
- **`CLAUDE.md` C10.2 step 2** — inline 본문 박는 의무를 절차 본문에도 반복
  명시. 전달 형태는 C10.5 위임.
- **`CLAUDE.md` last_synced_with** v0.5.1 → v0.5.2.

### Verification

- `python -m py_compile` 통과 (수정된 worker / planner / tests).
- `python -m unittest discover -s tests` = **148/148 통과** (직전 129 + 신규 19).
  신규 19 분포: source entry full-fields 1 + duplicate 1 + mixed-False 1 +
  long-payload 1 + preflight run-level 6 + identity invariant 5 + argv
  helper 3 + planner unsafe item_id 5 = 22 추가 중 일부는 기존 ID 변경
  (실제 +19).
- 본 PATCH 의 코드 변경은 backward-compat — v0.5.0 의 contract 를 부수지 않음
  (test_run_ok_persists_partial_and_record 등 기존 정상 경로 회귀 통과).

### Migration / Compatibility

- 코드: worker / planner 의 raise 조건이 더 엄격해졌으나 정상 입력은 영향 없음.
  malicious / buggy upstream 만 빨리 fail.
- 절차: 다음 MINOR/MAJOR commit 부터 C10.5 의 전달 형태 분기표 적용. 본 세션
  컨텍스트 안의 AI 어시스턴트도 즉시 따른다 ("기억해" 사용자 명령 반영).

---

## [v0.5.1] — 2026-05-22

CLAUDE.md C10 외부 코드 리뷰 절차의 운영 패턴을 갱신. v0.5.0 세션에서 실 사용 중
드러난 두 사고를 규칙으로 박는다 — (1) review-prompt 본문이 SendUserFile 만으로
전달되어 사용자가 다운로드 파일을 못 찾는 사고, (2) "MINOR 증분 직전" 표현이 codex
클라우드 (commit 된 브랜치를 fetch 하는 방식) 와 충돌하던 모호성.

CLAUDE.md C10.3 에 따라 codex 재리뷰 면제 (본 절차 자체의 수정).

### Changed

- **`CLAUDE.md` C10.0** — AI 어시스턴트 책임에 다음 항목을 신설/강화:
  - (b) 트리거 commit (MINOR/MAJOR) 을 만들고 작업 브랜치에 **push 까지 완료** 한다
    (codex 클라우드는 push 된 브랜치만 fetch 하므로).
  - (c) review-prompt 본문을 **SendUserFile 과 inline 코드블록 두 가지 형태로
    동시에** 전달한다 (사용자가 다운로드 파일을 못 찾는 사고 방지).
  - (d) 결과 흡수는 다음 PATCH (`vX.Y.(Z+1)` "외부 코드 리뷰 N차 반영").
  - 사용자 책임에 codex 클라우드 (권장) / 로컬 codex CLI (폴백) 선택 명시.
  - 위반 사례로 "SendUserFile 단독 전달" 도 명문화.
- **`CLAUDE.md` C10.1** — 트리거 표 갱신:
  - "MINOR / MAJOR 증분 직전" → "**MINOR / MAJOR commit + push 직후**"
    (v0.4.0 → v0.4.1, v0.5.0 → v0.5.1 패턴 명시).
  - "본 C10 절차 자체를 도입/수정하는 PATCH" 행 신설 (면제 명시).
- **`CLAUDE.md` C10.2** — 절차를 6 단계로 재구성. push 가 1 번 단계로 선행.
  codex 클라우드 vs 로컬 codex CLI 두 패턴 분기 명시.
- **`docs/REVIEW_PROMPT.md` §3** — 실행 패턴 절을 재구성:
  - **§3.0 codex 클라우드 (권장)** 신설. repo + 브랜치 + review-prompt 본문 paste
    패턴. 장단점 표. commit-안된-변경 못 보는 제약 명시.
  - 기존 §3.1 Windows cmd, §3.2 macOS/Linux 는 "로컬 codex CLI (폴백)" 으로 재라벨.
- **`CLAUDE.md` / `docs/REVIEW_PROMPT.md` 의 `last_synced_with`** v0.3.4 → v0.5.1.

### Verification

- 본 PATCH 는 문서 변경만. 코드 / 스키마 / 테스트 영향 없음.
- C10.3 에 따라 codex 재리뷰 면제 — 본 절차 자체의 수정.

### Migration / Compatibility

- 다음 MINOR/MAJOR commit 부터 본 절차 적용. 절차상 차이는 push 시점 (commit 전 →
  commit 직후) 뿐, 결과 흡수 형식은 동일.

---

## [v0.5.0] — 2026-05-22

Phase 5 첫 PATCH — `SourceCollectorWorker` 도입 (codex agent 모드 첫 도메인 worker).
본 시점에 v0.4.0–v0.4.2 의 LLM-AP-003 mitigation (sandbox + scratch dir + path
가드 + side-channel known-limits) 위에서 실 호출하는 worker 가 처음 들어온다.

### Added

- **`workers/source_collector_worker.py`** — `BaseLLMWorker` 상속, `llm_backend=
  "codex"`, `llm_mode="agent"`, `allow_agent_mode=True` (LLM-AP-003 opt-in).
  `response_model=SourceCollectionPartial`. system prompt 가 SourceCollectionPartial
  / SourceEntry / RightsStatus 스키마와 codex agent sandbox 의 verified side
  channels (`%TEMP%`, `~/.codex/memories`) 접근 금지를 명시. `build_user_prompt`
  는 `01_intake/source_intake.json` 의 매칭 `UserDecision` 을 읽어 `user_note`,
  `provided_links`, `google_drive_links`, `uploaded_files` 를 `wrap_untrusted`
  로 단일 `<untrusted_source>` envelope 으로 격리. mode ∈ {ai_delegate, mixed}
  외에는 ValueError. output_path = `02_sources/partials/{task_id}.json`.
- **`orchestrator/source_collection_planner.py`** — 순수 함수 빌더. `task_id_for`,
  `needs_collection`, `build_source_collection_tasks(intake, existing_task_ids=...)`.
  `ai_delegate` / `mixed(ai_delegate_remaining=True)` 만 task 로 변환. `task_id`
  prefix `src_collect__{item_id}` 로 `_is_safe_path_segment` 통과 보장.
  `existing_task_ids` 로 idempotency.
- **`tests/test_source_collector_worker.py`** — 29 케이스 / 7 클러스터:
  system_prompt 정합 (스키마 / enum / sandbox 경계 / envelope guidance /
  `.format()` 금지), build_user_prompt (정상 매핑 / envelope injection 격리 /
  누락 / 잘못된 mode), output_path, run() 4 분기 (ok / parse_failed /
  validation_failed / subprocess_error), agent opt-in 가드 통과,
  `_build_invocation_cmd` 의 sandbox argv shape + scratch dir 부수 효과,
  task builder mode 필터 + idempotency.

### Changed

- **`VERSION`** 0.4.2 → 0.5.0 (MINOR — 새 worker 추가, C5.4).

### Verification

- `python -m py_compile` 통과 (신규 3 파일).
- `python -m unittest discover -s tests` = **129/129 통과** (기존 100 + 신규 29).
- 본 PATCH 는 commit + push 후 codex 클라우드 외부 리뷰 예정 (CLAUDE.md C10.1
  MINOR 직전 의무). 결과 흡수는 후속 v0.5.1 PATCH (v0.4.0 → v0.4.1 패턴과 동일).

### Migration / Compatibility

- 스키마 변경 없음 (`SourceCollectionPartial` 은 v0.4.0 도입). `schema_version`
  변경 없음.
- 호출하는 task / CLI / state 전이는 후속 PATCH. 본 PATCH 만으로는 worker 가
  pipeline 에 자동 합류하지 않음 — orchestrator 가 source_collection task 를
  생성하기 시작해야 활성화.

### Out of Scope (deferred)

- `task_queue.json` 영속화 + CLI 명령 (`build-source-tasks` 등) + state 전이.
- `SourceRegistryBuilder` (partial → `SourceRegistry` 합치기).
- 실 codex 프로세스를 띄우는 e2e smoke (사용자 머신에서 후속 PATCH).
- Phase 5 완료 marker.

---

## [v0.4.2] — 2026-05-22

LLM-AP-003 mitigation 의 실 효과 검증 (codex 0.130.0 Windows) 후 known-limits
및 ADDENDUM_04 §5.2.1 갱신. 코드 변경 없음, 문서만. CLAUDE.md C10.3 에 따라
codex 재리뷰 면제 (외부 검증 결과 반영 PATCH).

### Changed

- **`docs/ADDENDUM_04_SUBSCRIPTION_LLM_BRIDGE.md` §5.2.1 신설** — codex agent
  mode sandbox 가정의 실 검증 표. workdir 외 자동 허용 영역 (`%TEMP%`,
  `~/.codex/memories`) + junction 차단 확인 + codex 0.130.0 CLI 의 narrowing
  옵션 부재 + 버전 종속성 명시.
- **`docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` LLM-AP-003 known-limits** —
  v0.4.2 갱신. "검증된 보호" / "검증된 side channels" 두 절로 재구성. v0.4.1
  의 `_assert_no_symlinks_in_path` preflight 가 codex 0.130.0 의 OS-level
  junction 차단과 중복하지만 defense-in-depth 로 유지함을 명시.

### Verification

실 검증 시나리오 (사용자 머신, ChatGPT Plus 구독, codex-cli 0.130.0):

**Stage 1 — codex CLI 직접 호출**:
- 1a: workdir 안 write → ✅ 정상 (codex 가 `inside.txt` 생성)
- 1b-Desktop: workdir 밖 명확한 write → ✅ codex 가 sandbox 거부 명시
- 1b-multi: `C:\tmp\sibling`, `%TEMP%`, `~/.codex/memories` 각각 시도 →
  sibling 차단 ✅ / `%TEMP%` 허용 ⚠️ / memories 허용 ⚠️
- 1c-junction: `mklink /J` 로 scratch 안에 outside 가리키는 junction 깐 뒤
  via_junction.txt 작성 시도 → codex 가 OS-level 차단 ✅

**Stage 2 — Python 가드 단독** (컨테이너):
- `_is_safe_path_segment` 11 케이스 모두 기대값
- `_scratch_dir_for_task` 멱등성 / clean_scratch ephemeral / opt-out 정상
- `_build_invocation_cmd` argv 모양: codex agent 에 sandbox + scratch_cd 포함,
  claude response 에 sandbox 부재 + mkdir 부재
- `_assert_no_symlinks_in_path` POSIX symlink 검출 동작
- placeholder fail-fast + response + `{scratch_dir}` raise 모두 동작
- 사용자 prompt 본문의 JSON `{}` 는 검사 제외

**결론**: v0.4.0-v0.4.1 mitigation 은 핵심 자산 보호 (다른 worker 산출물 /
git 추적 코드 / 사용자 자료) 에 효과적. `%TEMP%` 와 `.codex/memories` 두
side channel 은 codex CLI 의 디폴트로 닫을 수 없어 known-limit 로 명시 +
prompt 측 / 운영 절차로 보강.

### Migration / Compatibility

문서 변경만. 코드/스키마 변경 없음.

---

## [v0.4.1] — 2026-05-22

v0.4.0 의 codex 1차 외부 리뷰 흡수 (Critical 2 / High 3 / Medium 3 / Low 1 / Nit 1).
sandbox + scratch dir 격리의 "의도된 가정" 들을 명시적 가드로 승격하고 회귀 테스트로
잠근다. 본 PATCH 는 CLAUDE.md C10.3 에 따라 codex 재리뷰 면제.

### Added

- **`workers/base_llm_worker.py:_is_safe_path_segment`** (module-level helper)
  — task_id 가 단일 path 세그먼트로 안전한지 검사. `/`, `\\`, `..`, `.`,
  leading `.`, 길이 > 128 거부. `Path(s).name == s` 추가 확인.
- **`workers/base_llm_worker.py:_assert_no_symlinks_in_path`** (module-level
  helper) — `path` 부터 `stop_at` 까지 위로 올라가며 symlink 검사. scratch
  경계가 symlink 인 escape 시나리오 차단.
- **`BaseLLMWorker.clean_scratch_on_start: ClassVar[bool] = True`** — scratch
  dir ephemeral 보장. 같은 task_id 재실행 시 이전 잔존물 노출 차단. 멱등
  worker (parse-on-resume) 가 잔존물 활용해야 하면 False 로 opt-out.
- **`BaseLLMWorker._build_invocation_cmd(args, full_prompt) -> list[str]`** —
  `_invoke_llm` 에서 argv 빌드 로직을 분리. subprocess 호출 없는 순수 함수라
  argv shape 회귀 테스트 가능.
- **`tests/test_base_llm_worker_sandbox.py`** — 17 메소드. path segment
  safety / scratch dir lifecycle / symlink preflight / codex-agent argv 의
  sandbox+scratch_cd 존재 / response argv 의 sandbox 부재 / placeholder
  fail-fast / response 모드 + `{scratch_dir}` raise / 사용자 prompt 본문 내
  `{...}` 허용 카테고리.

### Changed

- **`BaseLLMWorker._scratch_dir_for_task`** — (a) `_is_safe_path_segment` 로
  task_id 검증, 실패 시 `LLMSubprocessError` (LLM-AP-003 path traversal 가드).
  (b) `clean_scratch_on_start=True` 면 mkdir 전에 `shutil.rmtree`. (c) mkdir
  직후 `_assert_no_symlinks_in_path` preflight 로 scratch_root → scratch_dir
  경로상 symlink 검사.
- **`BaseLLMWorker._build_invocation_cmd`** (분리된 신규 메서드 안) —
  (a) template-driven scratch: `{scratch_dir}` 가 template 에 있을 때만
  `_scratch_dir_for_task` 호출 (mode-driven → template-driven). (b) response
  모드 template 에 `{scratch_dir}` 발견 시 `LLMSubprocessError` raise (silent
  empty-string substitution footgun 제거). (c) 치환 후 `{name}` 패턴이 cmd
  argv 에 잔존하면 fail-fast (사용자 prompt 자리는 예외 — JSON `{}` 충돌 회피).
- **`schemas/models.py:SourceCollectionPartial`** — (a) docstring "Phase 4"
  → "Phase 5" 정정 (DEVLOG/CHANGELOG/LLM-AP-003 의 표기와 일치). (b)
  `notes` → `collector_notes` rename (consumer 입장에서 출처 명확화). 본
  모델은 v0.4.0 신규로 영속 인스턴스 없어 호환성 부담 없음.
- **`docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` LLM-AP-003** — mitigation /
  regression_test / resolved / status / known-limits 절 v0.4.1 항목 추가.
  v0.4.0 의 "scratch 밖으로도 write 못 함" 단정 → "의도된 가정 하에서 …"
  로 톤다운 (known-limits 의 symlink/mount 불확실성과 균형).

### Rationale

codex 1차 리뷰가 정확히 짚은 것: v0.4.0 는 "올바른 방향" 이지만 "실 효과를
보장하는 가드" 가 빠져 있었다. v0.4.0 의 LLM-AP-003 본문이 "intent" 만 적고
"verified guarantees" 까지 적지 못한 것을 v0.4.1 에서 보강.

Critical 2 항목 (task_id traversal / symlink escape) 은 단일 가드 함수
도입으로 처리. High 3 (placeholder footgun / mode-template drift / 테스트
부재) 는 `_build_invocation_cmd` 추출 + fail-fast + 17 회귀 테스트로 처리.
Medium 3 / Low 1 / Nit 1 도 같은 PATCH 에 묶음 — 모두 같은 의도 "v0.4.0
mitigation 의 가드 승격" 하에 있음.

### Testing

- `python -m py_compile workers/base_llm_worker.py schemas/models.py
  tests/test_base_llm_worker_sandbox.py` 통과.
- `python -m unittest discover tests` — 100 케이스 통과 (기존 83 + 신규 17,
  회귀 없음).

### False positive

리뷰의 첫 번째 round (commit 9b200a8 이전 working tree 기준) 는 컨테이너의
uncommitted 변경을 사용자 머신에서 못 봐서 "구현 안 됨" 으로 정확히 짚었지만,
두 번째 round (commit 9b200a8 기준) 로 superseded. 본 PATCH 는 두 번째 round
만 흡수.

### Migration / Compatibility

- `SourceCollectionPartial.notes` → `.collector_notes` rename: 본 모델은
  v0.4.0 신규라 영속 데이터 없음. 호환성 영향 없음.
- 기존 BaseLLMWorker 하위 클래스에서 `clean_scratch_on_start` 를 명시하지
  않으면 기본 True 가 적용 — 이전엔 잔존물 보존이었지만 v0.4.1 부터는
  ephemeral. 의도적 잔존물 활용 worker 가 있으면 클래스 변수로 `False` 명시.
  현재 agent 모드 worker 가 0 개이므로 실 영향 없음.

---

## [v0.4.0] — 2026-05-22

LLM-AP-003 의 본격 sandbox/scratch dir 격리 도입 — codex agent 모드의 CLI
매핑을 안전한 형태로 변경하고, Phase 5 `source_collector_worker` 의 출력 모델
(`SourceCollectionPartial`) 을 선행 정의. 본 PATCH 는 CLI 매핑 변경 + 헬퍼
신설 + 도메인 모델 추가에 해당해 **MINOR** 증분.

### Added

- **`workers/base_llm_worker.py:BaseLLMWorker._scratch_dir_for_task`** — agent
  모드 codex CLI 의 `--cd` 대상 디렉토리. `projects/{pid}/scratch/{task_id}/`
  를 mkdir(parents=True, exist_ok=True) 로 생성하고 반환. agent 가 본 디렉토리
  밖으로 write 하지 못하도록 `--sandbox workspace-write` 와 함께 사용.
- **`schemas/models.py:SourceCollectionPartial`** — Phase 5 의
  `source_collector_worker` 단일 task 출력 모델. project_id / task_id /
  input_item_id (Optional) / collected_sources (list[SourceEntry]) / notes
  필드. 추가는 optional 모델 신설이므로 `schema_version` 1 유지 (C3 준수).

### Changed

- **`workers/base_llm_worker.py:CLI_INVOCATION`** — codex agent 엔트리에
  `--sandbox workspace-write` 추가. `--cd` 인자를 `{project_dir}` → 새
  placeholder `{scratch_dir}` 로 변경. response 모드는 영향 없음 (entry
  자체가 `--cd` / `--sandbox` 를 갖지 않음).
- **`workers/base_llm_worker.py:_invoke_llm`** — placeholder 치환 시
  `llm_mode == "agent"` 인 경우에만 `{scratch_dir}` 를
  `_scratch_dir_for_task(args)` 결과로, response 모드는 빈 문자열로 치환.
  agent 모드 templates 가 본 placeholder 를 갖지 않으면 빈 문자열로도 안전.
- **`docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` LLM-AP-003** — mitigation /
  regression_test / resolved / 상태 / 알려진 한계 절 갱신. status 는
  `resolved-partial` 유지하되 partial 의 의미가 "sandbox 매핑까지 마련,
  실 호출하는 worker 도입은 Phase 5" 로 이동.

### Rationale

LLM-AP-003 의 v0.2.5 (opt-in 가드) / v0.3.3 (envelope 헬퍼) 다음 단계.
agent 모드의 prompt injection 면적을 줄이는 세 번째 layer: OS 레벨 sandbox
+ 파일시스템 격리. Phase 5 의 `source_collector_worker` 가 들어와야 실
효과를 실증할 수 있지만, CLI 매핑과 헬퍼는 worker 보다 먼저 박혀 있어야
worker 가 일관된 sandbox 가정 위에서 동작할 수 있다.

`SourceCollectionPartial` 도 같은 맥락 — Phase 5 worker 를 짤 때 출력 모델이
schema 에 미리 있어야 한 PATCH 안에서 worker + 모델을 동시에 도입하지 않아도
된다 (작은 단위 커밋 원칙 C8.2).

### Testing

- `python -m py_compile orchestrator/*.py workers/*.py schemas/*.py web/*.py` 통과.
- 기존 단위 테스트 83 케이스 모두 통과 (회귀 없음).
- 새 코드 경로의 회귀 테스트는 Phase 5 의 `source_collector_worker` 도입과
  함께 추가 예정 — 본 v0.4.0 은 CLI 인자 정적 정합성과 헬퍼 mkdir 의 부수
  효과만 다루므로 단위 테스트만으로는 실 효과 검증이 제한적.

### Migration / Compatibility

- 사용자 머신의 codex CLI 가 `--sandbox` 플래그를 지원해야 한다 (rust 구현 기준
  현재 버전 대다수 지원). 미지원 codex 는 agent 모드 호출 시 unknown flag
  로 비0 종료 → `_invoke_llm` 의 H1 로깅 후 `LLMSubprocessError`. 호출자가
  분기 가능.
- 기존 agent 모드 worker 가 `{project_dir}` 안의 자료를 prompt-time 에 직접
  파일로 읽던 경우, v0.4.0 부터는 codex 가 sandbox 외부를 못 보므로 그 자료를
  `build_user_prompt` 안에서 텍스트로 inline (가급적 `wrap_untrusted` 로
  격리) 해야 한다. 현재 agent 모드를 opt-in 한 worker 는 0 개이므로 실
  마이그레이션 영향 없음.

---

## [v0.3.4] — 2026-05-22

codex 외부 리뷰 절차의 **역할 분담을 규칙으로 박음**. 트리거 시점에 AI 어시스턴트가
`review-prompt.txt` 본문을 직접 생성하고, 사용자가 codex 실행 + 결과 paste 만 수행하도록
명문화. AI 가 절차를 *안내만* 하고 사용자 요청을 기다리는 형태도 위반으로 정의.
본 PATCH 는 C10.3 (절차 자체 수정) 에 의해 codex review 면제.

### Changed

- **`CLAUDE.md` C10** — 새 §C10.0 "역할 분담 (변경 불가)" 추가. AI 어시스턴트 / 사용자
  각자의 책임을 표로 명시. "AI 어시스턴트는 본 절차를 임의로 생략하지 못한다" 를
  굵은 강조로 명문화. trigger 시점에 *안내만* 하는 행동도 위반으로 정의.
- **`CLAUDE.md` C10.2** — 절차 5 단계의 각 step 에 `(AI 어시스턴트 책임)` /
  `(사용자 책임)` / `(공동)` 태그를 부여. step 1 은 "AI 가 세 절을 모두 직접 채워서
  완성된 `review-prompt.txt` 를 전달" 로 재정의 (이전: 누가 채우는지 불명시).
- **`docs/REVIEW_PROMPT.md` §2** — 표준 프롬프트 템플릿 안내 직후에 "세 절의 변수
  채움은 AI 어시스턴트의 책임" / "AI 가 빈 칸을 사용자에게 떠넘기는 형태는 금지"
  를 인용 블록으로 추가.

### Rationale

v0.3.3 까지의 절차 문서는 codex review 가 "필수" 임을 명시하긴 했지만, 누가
프롬프트를 채우는지 / AI 가 능동적으로 절차를 시작해야 하는지가 불명확했음.
실제 사례에서 AI 어시스턴트가 MINOR 증분 직전임에도 절차를 "사용자가 직접
codex 에 paste 할 단계" 정도로만 안내하고 능동적 시작을 누락하는 일이 발생.
본 PATCH 는 이 ambiguity 를 닫음 — AI 어시스턴트의 비결정적 안내가 아니라
**의무로 박힌 행동** 으로 전환.

---

## [v0.3.3] — 2026-05-22

LLM-AP-003 후속 사전 작업. `<untrusted_source>...</untrusted_source>` envelope 헬퍼
도입 — 순수 함수 + 회귀 테스트만. Phase 4 의 `source_collector_worker` (agent 모드)
가 외부 자료를 prompt 에 넣을 때 사용 예정. 본 PATCH 는 코드 동작 변경 없음 (헬퍼
신설만, 호출하는 worker 는 아직 없음).

### Added

- **`workers/prompt_safety.py:wrap_untrusted`** — 외부 자료를 `<untrusted_source>`
  envelope 으로 안전하게 wrap 하는 순수 함수. content / source_label 안의 동일 envelope
  태그 토큰 (`<untrusted_source>` / `</untrusted_source>` + case-insensitive /
  whitespace-tolerant 변형) 을 명시적 escape 마킹으로 치환해 LLM 이 envelope 경계를
  오인하지 않게 한다. opener 의 label 속성은 `"` / newline 도 안전화. 디스크 / 네트워크
  / subprocess I/O 없음.
- **`tests/test_prompt_safety.py`** — 5 카테고리 × 13 메소드. ① 정상 wrap 형식 / 빈
  content / label 속성 / 빈 label 생략 ② close-tag injection escape ③ open-tag injection
  + 속성 달린 open-tag escape ④ case (대문자) / whitespace 변형 escape ⑤ label 안전화
  (`"` → `&quot;`, envelope 태그 escape, newline 평탄화).

### Changed

- `docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` — LLM-AP-003 의 mitigation / regression_test /
  resolved 항목에 envelope 헬퍼 진전 반영. status 는 여전히 `resolved-partial` —
  sandbox 매핑 / scratch dir 격리는 Phase 4 에서 완료 예정. 알려진 한계도 sentinel
  vs sandbox 의 역할 분리 명시.

### Testing

- 단위 테스트 70 → **83 케이스** (state machine 10 + prompt safety 13 추가). 모두 통과.
- `python -m py_compile orchestrator/*.py workers/*.py schemas/*.py web/*.py` 통과.

---

## [v0.3.2] — 2026-05-22

SCHEMA-AP-001 (`ProjectState` 임의 점프 / self-loop) 회귀 테스트 명시. v0.2.7 카탈로그
등록 시점부터 `pending` 으로 남아있던 부채를 청산. 코드 동작 변경 없음, 테스트만 추가.

### Added

- **`tests/test_state_machine.py`** — SCHEMA-AP-001 회귀 5 카테고리 × 10 테스트 메소드.
  ① 정상 선형 (`LinearSequenceTransitions`: `LINEAR_SEQUENCE` 의 모든 인접 페어 + str
  coerce) ② 임의 점프 거부 (`ArbitraryJumpRejected`: 정·역 양방향) ③ self-loop 거부
  (`SelfLoopRejected`: 비-archived + archived) ④ ARCHIVED 어디서든 도달
  (`ArchivedReachableFromAnywhere`: `allowed_next_states` + 실 전이) ⑤ ARCHIVED 종착성
  (`ArchivedIsTerminal`: allowed 빈 집합 + 모든 외부 전이 거부).

### Changed

- `docs/ANTIPATTERNS/SCHEMA_ANTIPATTERNS.md` — SCHEMA-AP-001 의 `regression_test` 가
  `pending` → 실제 파일 경로로 갱신. 5 카테고리·10 메소드 매핑 명시. `status: active`
  의 의미를 "감지·차단·회귀 모두 마련됨" 로 보강.

### Testing

- 단위 테스트 60 → **70 케이스** (BaseLLMWorker 22 + run 통합 8 + IntakePlanner 15 +
  인테이크 flow 15 + state machine 10). 모두 통과.
- `python -m py_compile orchestrator/*.py workers/*.py schemas/*.py web/*.py` 통과.

---

## [v0.3.1] — 2026-05-21

Codex 4차 리뷰 (v0.3.0, 89f56f9 검증, Phase 3 직후) 결과 일괄 흡수 —
Critical 1 / High 3 / Medium 4 / Low 1 / Nit 1. 모두 진짜로 판정, false positive 없음.
본 PATCH 는 C10.3 self-exemption (외부 리뷰 결과 흡수 PATCH) 에 해당해 추가 review 면제.

### Fixed (외부 코드 리뷰 4차 반영)

- **(C1) `{project_id}` path traversal 차단** — `web/intake_page_app.py` 의 GET/POST 가
  raw path segment 를 그대로 `project_dir(pid)` 에 전달해 `../../etc` 같은 입력으로 `projects/`
  바깥에 접근 가능했음. `orchestrator/project_manager.py` 에 공개 가드 `validate_project_id`
  를 분리 (기존 `new_project` 의 내부 검증을 추출). web 의 `_validated_pid` 가 두 endpoint
  진입점에서 강제, CLI `plan-intake` / `submit-intake` 도 동일 가드 호출. 위반 시 400 +
  `"invalid project_id"` generic 메시지 (사용자 입력 echo 안 함, 정찰 가치 축소).
- **(H1) 404 detail 의 절대경로 누출 차단** — `FileNotFoundError` 의 원본 메시지에 절대 경로
  + 후속 명령어 예시가 포함돼 그대로 HTTP detail 로 노출됐음. 이제 generic 메시지만 클라이언트에
  반환하고 절대경로는 `logger.warning(...)` 으로 서버 측에만 기록.
- **(H2) form body 크기 상한 (`MAX_FORM_BYTES=256KiB`)** — `await request.form()` 이 무제한
  입력을 받아 DoS 가능했음. submit 핸들러가 `content-length` 헤더를 미리 검사해 초과 시 413
  + `"request body too large"` 즉시 거부. 변조된 헤더는 무시하고 starlette 내부 한도가 fallback.
  운영 튜닝/테스트용으로 모듈 변수 형태 노출.
- **(H3) `plan-intake` idempotency 보강** — 이전 흐름은 매 호출마다 worker 를 재실행해
  LLM 호출 비용 + record 누적. `intake_planning` 상태에서 유효한 `01_intake/intake_plan.json`
  이 이미 있으면 worker skip 하고 `intake_pending_user` 로 전이만 진행. 손상된 plan 은 재실행.
  `--force` 옵션으로 강제 재실행. 출력에 `skipped=True/False` 명시.
- **(M1) `submit-intake` write 와 transition 순서 역전 (CLI + Web)** — 이전 흐름은
  `source_intake.json` 을 먼저 디스크에 쓰고 `transition_state` 가 실패해도 파일이 남아 잘못된
  상태에서 덮어쓰기 가능. CLI 는 tmp write → transition → atomic rename (transition 실패 시
  tmp cleanup). Web 은 state precondition 검증 → transition → write 순으로 재배열 + 사전
  current_state 검증 (intake_pending_user 아니면 409 즉시 거부, 파일 미수정).
- **(M2) `plan-intake` 가 `task_result.json` 영속화** — `worker.run()` 직접 호출 경로가
  `BaseWorker.main` 의 표준 흐름을 우회해 task_result.json 이 안 만들어졌음. C4 의 추적성 정합을
  위해 `worker.write_result(args, result)` 명시 호출. Phase 4 의 정식 task_queue 흐름 도입
  전까지의 stopgap 이지만 PR review 와 사후 분석에서 일관된 인공물 생성 보장.

### Added (회귀 테스트)

- **(M3) IntakePlannerWorker `parse_failed` / `subprocess_error` 회귀** — 기존엔 ok /
  validation_failed 두 케이스만 cover. 본 PATCH 가 4 parsed_status 분기 전부 명시 도달.
  `tests/test_intake_planner_worker.py::TestRunParseFailed` (자연어 stub → JSONDecodeError) +
  `TestRunSubprocessError` (`_invoke_llm` monkeypatch → exit_code 7 record 영속화 검증).
- **(M4) Web negative path 회귀** — `tests/test_intake_flow.py::TestWebSecurityAndNegativePaths`
  6 케이스. (a) `..` 인코딩 PID GET/POST 거부, (b) 대문자 PID 거부 (정책 정규식), (c) 없는 PID 의
  404 generic detail (절대경로 미노출), (d) MAX_FORM_BYTES 임계치 잠시 낮춰 413 확인, (e) state
  precondition 미충족 시 POST 409 + 기존 source_intake.json bytes 보존 (M1 검증), (f) plan-intake
  의 task_result.json 영속화 (M2 검증), (g) idempotent skip 회귀 (LLM stub unset 상태에서도 worker
  미호출, llm_calls/ 미생성).

### Fixed (Nit)

- **(N1) `tests/test_intake_planner_worker.py` 코멘트 정정** — "required_items 누락 →
  IntakePlan validation 통과" 는 사실과 다름 (required_items 가 `default_factory=list` 라
  누락만으로는 위반 안 됨; 실제 실패 유발은 `unknown_extra_field` 의 `extra="forbid"` 위반).
  코멘트를 정확히 다시 작성.

### Notes

- 단위 테스트 49 → **60 케이스** (BaseLLMWorker 22 + run 통합 8 + IntakePlanner 15 + 인테이크
  flow 15). 모든 추가가 회귀 테스트로 검증.
- 본 PATCH 는 `last_synced_with` 일괄 갱신을 하지 않음 — v0.2.9 의 n9ird 컨벤션 (수정한 파일의
  헤더만 갱신) 을 따름. PATCH 범위가 코드 4 파일 + 테스트 2 파일 + 본 CHANGELOG + DEVLOG +
  HANDOFF 만 수정. 다음 MINOR (v0.4.0) 에서 다시 일괄.
- **C10.3 self-exemption**: 본 PATCH 는 외부 코드 리뷰 결과 흡수 PATCH 이므로 codex review
  의무 면제 (무한 루프 방지). 다음 외부 리뷰는 v0.4.0 MINOR 직전.
- HANDOFF.md 의 "1. 지금 어디까지 와 있나" 표에 v0.3.1 행 추가.

### Codex 4차 리뷰 미반영 항목

없음. C/H/M/L/Nit 11 항목 전부 흡수.

---

## [v0.3.0] — 2026-05-21

**Phase 3 완료 — Dynamic Intake Page + IntakePlannerWorker (첫 도메인 LLM Worker).**

C5.4 의 MINOR 트리거 두 가지 (Phase 완료 + 새 Worker 추가) 가 동시에 충족됨. Phase 2 (v0.2.0) 와
동일하게 단일 MINOR 커밋으로 Phase 의 모든 변경을 묶음.

### Added
- **`workers/intake_planner_worker.py:IntakePlannerWorker`** — 본 저장소 첫 도메인 LLM
  Worker. `BaseLLMWorker` 상속, `response_model=IntakePlan`, `llm_backend="claude"` 기본
  (인스턴스 attribute 로 `"codex"` 전환 가능), `llm_mode="response"` (외부 자료 미사용,
  `allow_agent_mode` 는 False 유지 → LLM-AP-003 우회). `system_prompt` 는 IntakePlan /
  IntakePlanItem 스키마 + IntakeMode enum 전체 값 + 출력 규칙 (JSON 한 객체, 한국어 문자열,
  `extra="forbid"`) 을 LLM 에 강제. `CATEGORY_GUIDANCE` 가 GOAL.md G2 의 5 카테고리
  (지정학·전쟁/군사·경제·정보전·자연재해/지진) 별 표준 인테이크 항목 baseline 을 보유.
  `build_user_prompt` 가 ProjectManifest 의 title/category/duration/topic_summary 를
  `.replace()` 로 치환 (CLAUDE.md C2 — `.format()` 금지 준수). `output_path` 는
  `projects/{pid}/01_intake/intake_plan.json` 로 고정.
- **`web/intake_page_app.py`** — FastAPI 기반 Dynamic Intake Page. `GET /intake/{pid}`
  가 `intake_plan.json` 을 카드 형태 HTML 폼으로 렌더 (외부 템플릿 엔진 없이 인라인 문자열 +
  `html.escape` 로 XSS 방지). `POST /intake/{pid}/submit` 가 form 데이터를 `UserDecision[]` 로
  변환 → `SourceIntake` 로 영속화 + `intake_pending_user → source_collecting` 전이.
  `GET /healthz` 배포 검증용. 추가 의존성: `fastapi>=0.110`, `uvicorn>=0.27`,
  `python-multipart>=0.0.9`.
- **CLI: `plan-intake <pid> [--backend claude|codex]`** — IntakePlannerWorker 1 회 실행 +
  `created → intake_planning → intake_pending_user` 자동 전이. Phase 4 의 자동 task_queue
  도입 전 단계라 합성 `TaskQueueItem` 을 직접 만들어 `worker.run()` 호출.
- **CLI: `submit-intake <pid> --file <path>`** — 검증된 `source_intake.json` 후보를 받아
  영속화 + `intake_pending_user → source_collecting` 전이. 웹 흐름 외에 CLI 로도 결제 가능.
  project_id 불일치 / 스키마 위반 즉시 거부.
- **`tests/test_intake_planner_worker.py`** (13 케이스) — system_prompt 스키마 안내 / IntakeMode
  enum 전체 노출 / `.format()` 비사용 검증 / 5 카테고리 CATEGORY_GUIDANCE 커버리지 / build_user_prompt
  의 manifest 필드 반영 + 미등록 카테고리 폴백 / output_path 고정 / stub mode 통합 (claude + codex
  backend 양쪽 ok / IntakePlan validation_failed 도달성).
- **`tests/test_intake_flow.py`** (6 케이스) — `plan-intake` CLI end-to-end (state 진행 + plan
  파일 생성 + state_history 두 전이 모두 기록), 실패 시 `intake_planning` 에서 멈추는지,
  `submit-intake` CLI end-to-end + project_id 불일치 거부, FastAPI `TestClient` 로
  `POST /submit` end-to-end + `GET /intake/{pid}` HTML 렌더 검증. `REPO_ROOT` 를
  `orchestrator.config` / `workers.base_worker` 양쪽 모두 임시 디렉토리로 monkeypatch
  해 실제 `projects/` 를 건드리지 않음.

### Changed
- **`orchestrator/main.py`** 에 `plan-intake` / `submit-intake` 서브커맨드 추가. `_cmd_plan_intake`
  / `_cmd_submit_intake` 헬퍼 분리. `SourceIntake` import 추가, `manifest_intake_path` 헬퍼 도입.
- **`requirements.txt` / `pyproject.toml`** 에 FastAPI 의존성 3 종 추가. 기존 pydantic v2 +
  textual 등은 변경 없음.
- **`docs/03_AGENT_ARCHITECTURE.md`** Agent 카탈로그 §2 의 Dynamic Intake Planner 행을
  `agents/dynamic_intake_planner.py` → `workers/intake_planner_worker.py (BaseLLMWorker)` 로 갱신.
  Worker 카탈로그 §3 에 Intake Planner 행 추가 (Phase 3, slot 1개, LLM 호출이므로 parallelizable
  ❌ 표기 — Worker Slot Manager 가 별도 slot 으로 격리할지는 Phase 4 결정 사항).
- 모든 Tier 1·2·3 마크다운/HTML `last_synced_with: v1.1.0* → v0.3.0` 일괄 갱신 (36 파일).

### Notes
- `schemas/models.py` 의 IntakePlan / IntakePlanItem / UserDecision / SourceIntake 는 Phase 0 부터
  이미 정의되어 있어 본 PATCH 에서 신규 추가 없음. schema_version 1 유지.
- LLM 호출은 `BaseLLMWorker` 의 v0.2.5 견고성 보장을 그대로 상속: parsed_status 4 상태 분리,
  output_path 컨테인먼트, agent 모드 opt-in 가드, prompt/raw/record 3-파일 영속화. IntakePlanner
  는 그 위에서 도메인 system_prompt + CATEGORY_GUIDANCE 만 책임.
- 단위 테스트 총 30 → 49 케이스 (BaseLLMWorker 22 + run 통합 8 + IntakePlannerWorker 13 + 인테이크
  flow 6). DoD 의 "30+ → 35+" 초과 충족.
- v0.2.9 의 미반영 항목 중 "SCHEMA-AP-001 회귀 테스트" 는 본 PATCH 범위 외로 분리 — Phase 3 의
  intake flow 가 정상 전이 케이스를 6 케이스 추가로 cover 하지만, 임의 점프/self-loop 차단에 대한
  명시 회귀는 별도 v0.3.x PATCH 후보.
- C10.1 (MINOR 직전 codex review 1 회 필수) 은 사용자 머신에서 실행. 본 컨테이너에는 codex CLI
  미설치. 머지/태깅 직전 사용자가 `docs/REVIEW_PROMPT.md` 절차로 1 회 실행 후 결과를 본 v0.3.0
  의 후속 PATCH (v0.3.1) 로 흡수하거나 false-positive 합의.

### 알려진 한계 (Phase 4 처리 예정)
- IntakePlannerWorker 가 직접 `task_queue.json` 을 쓰지 않고 합성 task 로 한 번 호출. Phase 4 의
  `task_queue.json` 자동 생성 흐름이 도입되면 일반 worker 처럼 task slot 배정.
- LLM-AP-003 후속 (codex `--sandbox`, scratch dir, `<untrusted_source>` envelope) 은 IntakePlanner
  가 agent 모드 미사용이라 본 Phase 미해당. Phase 4 의 `source_collector_worker` 도입 전 처리.

---

## [v0.2.9] — 2026-05-20

Codex 3차 리뷰 (단일 브랜치, HEAD 78f11bb 검증) 결과 흡수 — High 1 + Medium 1 + Low 1. 새 코드 결함 (`new` defects) 만 처리, 이전 리뷰에서 v0.2.9 후보로 분리해둔 나머지 4건 (TUI reload 분기 보강, current_state 단순화, SCHEMA-AP-001 회귀 테스트, ARCHIVED 중복) 은 Codex 가 본 차에서 모두 "OK 확인" 또는 미언급으로 분류해 별도 후속.

### Fixed (외부 코드 리뷰 3차 반영)
- **(H) `_write_manifest` 의 디렉토리 fsync 실패 신호화** — v0.2.8 의 dir fsync 가 `OSError` 를 통째로 swallow 해서 durability 보장 문구와 runtime 현실이 어긋날 수 있던 문제. `logging.getLogger(__name__).warning(...)` 로 platform·errno·메시지를 포함한 경고 emit. 실패 자체는 여전히 흡수 (rename 은 이미 visible, durability 만 약화) 하되 운영자가 사후 인지 가능. 호출 측이 logging 설정 없으면 root logger 가 stderr 로 보낸다.
- **(M) `orchestrator/main.py:_print_manifest_summary` 타입 힌트** — `# type: ignore[no-untyped-def]` 우회를 제거하고 `manifest: ProjectManifest` 명시. CLAUDE.md C2 "모든 함수 시그니처 타입 힌트 필수" 정합. `from schemas.models import ... ProjectManifest` 추가.
- **(L) `_SLUG_RE` 주석 정합화** — "영문 소문자/숫자/하이픈만 허용" → "영문 소문자·숫자·하이픈·언더스코어를 허용하며, 첫 글자는 영문 소문자 또는 숫자 (선두 `-`/`_` 차단)" 로 실제 정규식 의도와 일치. 코드 독해 혼란 제거.

### Added
- `orchestrator/project_manager.py` 모듈 레벨 `logger = logging.getLogger(__name__)`. 본 저장소 첫 표준 logging 도입.

### Notes
- smoke test 신규: `os.fsync` mock 으로 dir fsync 실패 시뮬레이션 → warning 로그에 `errno=13` / `platform=posix` 포함 검증. 기존 `Path.replace` mock cleanup 회귀 동시 통과.
- 30/30 단위 테스트 회귀 통과.
- 본 PATCH 자체는 외부 리뷰 결과 흡수 PATCH 이지만 코드 변경이 작아 (3 파일, ~30 줄) C10.3 self-exemption 미적용. 머지 전 final 검증으로 다음 codex 리뷰 1 회 추가 권장.

### Codex 3차 리뷰 미반영 항목 (의도적)
- 이전 리뷰 M ("TUI reload PermissionError 분기"): 3차 Codex 가 "분리 명확, 외곽 tick except 로 집계됨" 으로 OK 분류.
- 이전 리뷰 M ("current_state 대입 단순화"): 3차 Codex 가 "ProjectState → str 처리 적절" 로 OK.
- 이전 리뷰 M ("SCHEMA-AP-001 회귀 테스트"): 3차 Codex 도 동일 지적, 다만 본 PATCH 범위에서 분리해 Phase 3 진입 전 별도 PATCH 후보.
- 이전 리뷰 L ("ARCHIVED 중복 표현"): 3차 Codex 미언급. 코스메틱.
- 이전 리뷰 L ("CLAUDE.md C5.2 해석 충돌"): 거버넌스 논의 후보. 본 PATCH 범위 외.

---

## [v0.2.8] — 2026-05-20

Codex 2차 리뷰 (3-way 통합 검수) 의 High 2건 중 코드 측 H2 반영. H1 은 절차 이슈로 별도 처리.

### Fixed (외부 코드 리뷰 2차 반영 — codex `exec review` H2)
- **`_write_manifest` durability + 예외 안전 보강** — v0.2.7 의 atomic write 는 visibility (rename atomicity) 만 보장했고, 전원장애·강제종료 시 마지막 write 유실 가능성이 있었음. tmp write 직후 `flush()` + `os.fsync(fd)` 로 데이터의 디스크 도달을 보장하고, rename 직후 부모 디렉토리 `os.fsync(dir_fd)` (POSIX 한정, Windows 는 `O_DIRECTORY` 미지원이라 best-effort skip) 로 rename 사실까지 durable. 또한 write/replace 도중 예외 발생 시 leftover tmp 파일을 best-effort `unlink` 로 cleanup (실패해도 원본 예외만 전파).
- docstring 을 "atomic visibility" vs "durability" 로 명시적으로 분리하여 향후 reader 가 어떤 보장이 어디까지 적용되는지 명확화.

### Notes
- 본 PATCH 는 외부 리뷰 결과 흡수 PATCH 이지만 C10.3 의 자기 검증 면제는 적용 안 함 (코드 변경 있음, M/L 항목은 다음 PATCH 로 분리하기 위해 본 PATCH 만 다시 검증 가능 상태로 둠).
- 5 케이스 smoke test: 정상 happy path / `Path.replace` 실패 시 tmp cleanup 검증 / corrupt manifest → `ValidationError` / non-JSON → `JSONDecodeError`. 30/30 기존 단위 테스트 회귀 통과.
- Codex H1 (Ij1TX 원본 커밋 `ef49e49` 부재) 은 코드가 아닌 절차 이슈. Codex Cloud 에 비교 브랜치를 fetch 하도록 안내 (다음 리뷰 요청 시 `claude/start-after-handoff-Ij1TX` 명시).
- Codex M/L 항목 (TUI reload `PermissionError`/`OSError` 분기, current_state 대입 조건 단순화, SCHEMA-AP-001 회귀 테스트 추가, _SLUG_RE 주석 정합화, state_machine ARCHIVED 중복 표현, CLAUDE.md C5.2 해석 충돌) 은 다음 PATCH (v0.2.9) 또는 Phase 3 진입 전 일괄 처리 후보.

---

## [v0.2.7] — 2026-05-20

평행 브랜치 (`claude/start-after-handoff-Ij1TX`) 흡수 — SCHEMA-AP 카탈로그 + TUI 라이브 manifest 반영 + atomic write.

배경: 동일 출발점 (`v0.1.5` main) 에서 두 Claude Code 세션이 평행으로 Phase 2 를 구현. 본 브랜치 (`claude/phase-2-finalize` ← `n9ird` 베이스) 가 정본이고, Ij1TX 의 차별점 3 가지만 본 PATCH 로 가져옴.

### Added
- **`docs/ANTIPATTERNS/SCHEMA_ANTIPATTERNS.md`** 신설 + **SCHEMA-AP-001** 등록: `ProjectState` 임의 점프 / self-loop 전이. mitigation 칸에 `LINEAR_SEQUENCE` + `allowed_next_states` + `transition_state` 단일 진입점 + atomic write 의 4중 방어 명시.
- **TUI Job Dashboard 라이브 manifest 반영** — `orchestrator/tui_app.py:_tick_loop` 가 매 tick 마다 `load_manifest` 로 디스크 재로딩. 외부 프로세스 (`python -m orchestrator.main transition ...`) 의 상태 변경을 TUI 가 즉시 따라잡음. 변경 감지 시 Orch CLI Log 에 `state changed: A → B` 한 줄 emit.

### Changed
- **`orchestrator/project_manager.py:_write_manifest`** atomic write 화. `path.write_text` 직접 호출 → tmp 파일에 쓴 뒤 `Path.replace` 로 교체. 외부 reader (TUI 라이브 reload) 가 half-written 상태를 보는 race 차단. POSIX rename / Windows `os.replace` 모두 atomic.
- `docs/ANTIPATTERNS/README.md` SCHEMA-AP 줄을 "Phase 2부터" → "Phase 2 v0.2.7 신설, SCHEMA-AP-001~" 로 갱신.
- 모든 Tier 1·2·3 마크다운 `last_synced_with: v1.1.0 → v0.2.7` 일괄 갱신.

### Fixed
- TUI 가 외부 `transition` CLI 호출 후에도 stale state 를 표시하던 문제.
- `_write_manifest` 의 partial-write race (드물지만 atomic 미적용 시 reader 가 깨진 JSON 을 볼 수 있었음).

### Failure modes added to `_reload_manifest_state`
- `FileNotFoundError` → state=`unknown` 표시, 다음 tick 재시도.
- `JSONDecodeError` / `pydantic.ValidationError` → state=`invalid` 표시, 다음 tick 재시도. 동일 상태 진입 시에만 1 회 stderr 로그 (noise 억제).
- 모든 예외 swallow → tick loop 유지.

### Notes
- 본 PATCH 는 코드 변경이 작아 (3 파일, ~70 줄 추가) C10 self-exemption 가 아닌 정식 codex review 대상. 통합 검수 시 본 브랜치 + n9ird + Ij1TX 3-way 비교를 권장.
- 평행 브랜치 `claude/start-after-handoff-Ij1TX` 는 본 흡수 완료 후 폐기 예정.
- 단위 테스트 5 케이스 smoke (생성·atomic·전이·corrupt manifest ValidationError·non-JSON JSONDecodeError) 모두 통과.

---

## [v0.2.6] — 2026-05-20

### Added
- **CLAUDE.md C10 — 외부 코드 리뷰 (codex review) 의무화**. MINOR/MAJOR/Phase 완료 직전 codex review 1 회 실행 필수. Critical/High 흡수 후에만 버전 증분 허용. 본 절차 자체와 외부 리뷰 결과 흡수 PATCH 는 자기 검증 면제.
- **`docs/REVIEW_PROMPT.md`** 신설 (tier 2 ssot_for=codex-review-procedure). 표준 영문 프롬프트 템플릿, Windows cmd / macOS-Linux 호출 명령어, 결과 해석 가이드 (Critical/High/Medium/Low/Nit), 거짓 양성 처리 절차, 절차의 알려진 한계.
- **`HANDOFF.md`** 의 신규 세션 체크리스트에 codex review 단계 + 30 단위 테스트 통과 확인 명령 추가.

### Changed
- `HANDOFF.md` 의 "1. 지금 어디까지 와 있나" 표에 v0.2.3 / v0.2.4 / v0.2.5 / v0.2.6 행 추가, "2. 다음 작업" 절을 Phase 3 (v0.3.0 — Dynamic Intake Page + IntakePlannerWorker) 로 갱신. 알려진 antipattern 카탈로그 갱신 (LLM-AP-001/002 resolved, LLM-AP-003 resolved-partial).
- "자주 까먹는 규칙" 에 agent 모드 opt-in, codex review 의무, parsed_status 4 상태, exit_code Optional, output_path 컨테인먼트 항목 추가.

### Notes
- 본 PATCH 는 거버넌스 강화 + 다음 세션 인계 정리. 코드/스키마/테스트 변경 없음.
- C10.3 의 self-exemption 에 의해 본 PATCH 자체에는 codex review 를 돌리지 않음.

---

## [v0.2.5] — 2026-05-20

### Fixed (외부 코드 리뷰 1차 반영 — codex `exec review`)
- **(H1) 비0 종료 stdout 보존** — `LLMSubprocessError` 에 `stdout`/`stderr`/`exit_code` 첨부. CLI 가 비0 으로 종료해도 stdout 부분이 `raw.txt` 에 영속화되어 postmortem 가능.
- **(H2) Timeout stdout/exit_code 보존** — `subprocess.TimeoutExpired.stdout/stderr` 를 동일 경로로 보존. `exit_code=None` 으로 "미완료" sentinel 기록.
- **(H3) `parse_failed` 도달 가능** — `model_validate_json` 대신 `json.loads` → `model_validate(dict)` 2 단계로 분리. JSON 파싱 실패와 schema 위반이 별도 `parsed_status` 로 기록.
- **(H4) `LLMCallRecord` 항상 영속화** — `run()` 전체를 `try/finally` 로 감싸 어떤 예외 경로에서도 record/prompt/raw 3 파일이 디스크에 남음. output write 실패 시에도 record 의 `error_message` 에 기록.
- **(H5) `output_path` 컨테인먼트 검증** — `_validate_output_path` 헬퍼 추가. project_dir 밖이면 거부, `task.output_refs` 가 비어있지 않으면 그중 하나와 일치해야 함. CLAUDE.md C4 "writes only own output_refs" 의 코드 단 가드.
- **(M1) claude wrapper subtype 엄격화** — `type=="result"` 인데 `subtype != "success"` 면 `LLMSubprocessError` raise (이전 pass-through 였음 → `validation_failed` 로 흡수돼 원인 추적 어려웠음).

### Added
- **(H6 / LLM-AP-003) agent 모드 opt-in 가드** — `BaseLLMWorker.allow_agent_mode: ClassVar[bool] = False`. `llm_mode="agent"` worker 가 `allow_agent_mode=True` 를 명시 선언하지 않으면 LLM 호출 전 즉시 `TaskResult(FAILED)`. prompt injection 면적 축소의 1 단계 가드. 본격 sandbox (CLI `--sandbox`, scratch dir) 는 Phase 3+ 후속.
- **(M3) `tests/test_base_llm_worker_run.py`** 신설 — 4 `parsed_status` 케이스 (ok / parse_failed / validation_failed / subprocess_error 2 종) + agent gate + output_path 컨테인먼트 (project_dir 밖 / output_refs 불일치) 총 8 케이스. 모든 케이스에서 prompt.txt / raw.txt / record.json 3 파일 영속화 검증.
- **(M1) `tests/test_base_llm_worker.py`** 에 wrapper subtype 검증 2 케이스 추가 (`subtype=partial`, subtype 누락).

### Changed
- **(M2) `schemas/models.py:LLMCallRecord.exit_code`** `int = 0` → `Optional[int] = None`. None = "CLI 호출 이전 실패" 또는 "timeout" sentinel. schema_version 1 유지 (호환 변경).
- `LLM_ANTIPATTERNS.md` 에 **LLM-AP-003** 신규 등록 (status=`resolved-partial`).

### Notes
- 단위 테스트 총 20 → 30 케이스 (unwrap 22 + run 통합 8). 전부 통과.
- 외부 리뷰 verdict ("방향성 OK, 추적성/상태 분류 정밀화 필요") 의 모든 High/Medium 항목 반영. Low/Nit 은 모두 OK 확인 항목이라 변경 없음.
- Phase 3 의 IntakePlannerWorker 가 BaseLLMWorker 를 상속할 때 보장되는 것: (a) record 가 어떤 실패 경로에서도 남음, (b) output_path 가 project_dir 안에 강제, (c) agent 모드는 의도적 opt-in 필요, (d) 모든 4 parsed_status 가 의미적으로 구분.

---

## [v0.2.4] — 2026-05-20

### Fixed
- **LLM-AP-002 발견 즉시 해결** — `codex exec --json` 의 stdout 은 단일 JSON wrapper 가 아니라 JSONL 이벤트 스트림 (`thread.started` / `turn.started` / `item.completed` / `turn.completed`). 도메인 응답은 마지막 `item.completed` 의 `item.type=="agent_message"` 의 `text` 필드. `_unwrap_codex_response` 가 JSONL 을 순회하며 마지막 agent_message 의 text 를 추출하고, markdown fence 가 끼면 `_extract_json_block` 으로 한 번 더 벗긴다.

### Changed
- `workers/base_llm_worker.py:CLI_INVOCATION` 의 codex 매핑 보강:
  - `--skip-git-repo-check` 추가 (project_dir 이 .git 아닐 수 있음)
  - `--color never` 추가 (ANSI 코드 안전장치)
  - agent 모드는 `--cd {project_dir}` 유지
- 검증 환경: codex-cli 0.130.0 (Windows cmd). 실제 한 줄 호출 캡쳐를 fixture 로 보존.

### Added
- `tests/test_base_llm_worker.py::TestUnwrapCodexResponse` 8 케이스 — 실 캡쳐 / markdown fence / 다중 agent_message / tool_call 등 미지 item type 무시 / agent_message 없음 → `LLMSubprocessError` / 단일 JSON pass-through / non-JSONL pass-through / 빈 입력. 총 단위 테스트 13 → 20 케이스.
- `LLM_ANTIPATTERNS.md` 에 **LLM-AP-002** 신규 등록 (status=resolved, 발견 즉시 해결).

### Notes
- 알려진 한계: 다중 turn / `--output-schema` / `--output-last-message` 같은 더 견고한 codex 옵션은 도입하지 않음 (단순성 우선). Phase 3 에서 schema 강제 도입 재검토.
- 본 fix 로 v0.2.2 시점의 "codex 는 별도 후속" 항목이 해소됨. Phase 3 의 IntakePlannerWorker 가 backend 를 claude/codex 어느 쪽으로 설정해도 BaseLLMWorker 가 정상 동작.

---

## [v0.2.3] — 2026-05-20

### Fixed
- **LLM-AP-001 구조적 조치** — `BaseLLMWorker` 가 `claude -p ... --output-format json` 의 wrapper (`{type:result, subtype:success, result:"...", ...}`) 를 벗긴 뒤 `response_model.model_validate_json` 을 호출하도록 변경. wrapper `is_error=True` 면 `LLMSubprocessError` 로 변환. `result` 문자열 안의 markdown code fence (```` ```json ... ``` ````) 도 자동 제거.
- `raw.txt` 영속화는 unwrap 전 stdout 그대로 유지 → 디버깅 추적성 보존.

### Added
- `tests/__init__.py`, `tests/test_base_llm_worker.py` — 13 케이스 단위 테스트 (extract_json_block 5 / claude wrapper 7 / codex pass-through 1). `python -m unittest tests.test_base_llm_worker` 통과.
- `workers/base_llm_worker.py` 에 모듈 레벨 헬퍼: `_unwrap_claude_response`, `_unwrap_codex_response`, `_extract_json_block`. `BaseLLMWorker._unwrap_response(raw)` 가 `self.llm_backend` 로 dispatch.

### Notes
- codex CLI wrapper 는 v0.2.3 시점 미검증 → pass-through. 실제 호출 가능 환경 확보 후 별도 작업 (LLM-AP-002 후보) 으로 분리.
- LLM-AP-001 status `active` → `resolved`.

---

## [v0.2.2] — 2026-05-20

### Added
- **`workers/base_llm_worker.py:BaseLLMWorker` 코드 도입** (ADDENDUM_04 §4 의 정식 구현).
  - 클래스 변수: `llm_backend ∈ {"claude", "codex"}`, `llm_mode ∈ {"response", "agent"}`, `system_prompt`, `response_model`.
  - 추상 메서드: `build_user_prompt(args, task)`, `output_path(args, task)`.
  - `_invoke_llm` 가 backend/mode 별 `CLI_INVOCATION` 매핑으로 subprocess 호출. `FileNotFoundError` / `TimeoutExpired` / 비0 종료 모두 `LLMSubprocessError` 로 흡수.
  - `OSINT_LLM_STUB=1` + `OSINT_LLM_STUB_RESPONSE` 환경변수로 실 CLI 우회 (smoke test 전용).
  - 전 호출이 `projects/{pid}/llm_calls/{call_id}.{json,prompt.txt,raw.txt}` 3 파일로 영속화.
- `schemas/models.py` 에 `LLMCallRecord` Pydantic 모델 추가. `parsed_status ∈ {"ok", "parse_failed", "validation_failed", "subprocess_error"}`.
- `workers/dummy_llm_worker.py` 신설 (`DummyLLMResponse` 응답 모델 포함). smoke test 전용.
- `docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` 의 첫 항목 **LLM-AP-001** 등록 — `claude -p ... --output-format json` 응답이 wrapper JSON (`type/subtype/result/usage/uuid` 등) 으로 감싸여 있어 그대로는 도메인 Pydantic 모델 검증 통과 안 함. 구조적 조치 v0.2.3 patch.

### Changed
- `docs/ADDENDUM_04 §4` 인트로를 "v0.2.2 코드 도입 완료" 로 갱신, §8 #1 미결 항목을 LLM-AP-001 으로 구체화.

### Notes
- smoke test 4 케이스 (정상 stub / 잘못된 JSON / 스키마 위반 / 실 claude CLI) 모두 의도대로 동작. LLMCallRecord 4건 영속화 확인.
- `BaseLLMWorker` 는 새 Worker 베이스이므로 C5.4 의 MINOR 사유 ("새 Worker 추가") 에 해당. MINOR 0.2.1 → 0.2.2.

---

## [v0.2.1] — 2026-05-19

### Added
- **Subscription LLM Bridge 패턴 정식 문서화** — 본 시스템은 LLM API 키를 사용하지 않고, 사용자가 이미 구독 중인 `claude` (Claude.ai) 와 `codex` (ChatGPT Plus/Pro) CLI 를 subprocess 로 자동 호출한다는 핵심 아키텍처 결정 정립.
- `docs/ADDENDUM_04_SUBSCRIPTION_LLM_BRIDGE.md` 신설. GOAL.md G4 와 동등한 강제력으로 운용. `BaseLLMWorker` 인터페이스 명세, 호출 모드 (`response` / `agent`), 백엔드 선택 가이드, 추적성 (`projects/{pid}/llm_calls/{call_id}.json`), 에러 모드 정의.
- `docs/03_AGENT_ARCHITECTURE.md` §4.5 에 `BaseLLMWorker` 계약 요약 추가. §4 베이스워커 안내문에 "LLM 호출은 `BaseLLMWorker` 상속 필수" 명시.
- `CLAUDE.md` C6 안티패턴 카테고리에 `LLM-AP-N` 추가.
- `docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` 골격 신설 (항목은 Phase 3 첫 실 호출부터 누적).
- `docs/ANTIPATTERNS/README.md` 인덱스에 `LLM-AP` 행 추가.

### Notes
- 본 변경은 **G4 본문은 건드리지 않는** PATCH. ADDENDUM_04 가 G4 와 동등한 강제력을 갖도록 본문에 명시. v1.0.0 시점에 G4 #13 으로 정식 흡수 (MAJOR 증분).
- 코드 변경 없음. `BaseLLMWorker` 코드는 v0.2.2 patch 또는 Phase 3 시작 시점에 도입.

---

## [v0.2.0] — 2026-05-19

### Added
- **Phase 2 완료: Project Manager / State Machine**.
- `orchestrator/state_machine.py` 신설. `LINEAR_SEQUENCE` 가 docs/02 §4 의 24개 상태 선형 흐름을 SSOT 로 보유. `allowed_next_states` / `validate_transition` 순수 함수 제공.
- `orchestrator/project_manager.py` 신설. `project_manifest.json` 의 유일한 쓰기자. `new_project` / `resume_project` / `transition_state` 공개 API.
- `schemas/models.py` 에 `StateTransition` 모델 추가, `ProjectManifest.state_history` (append-only) 필드 추가. schema_version 은 1 유지 (optional 필드 추가).
- CLI 명령 `new-project <pid> --title ... --category ... [--duration-min] [--topic-summary]`, `resume <pid>`, `transition <pid> --to <state> [--reason]` 정식 구현.
- 전이 규칙: 선형 다음 상태 또는 `archived` 만 허용. 동일 상태 전이 / 임의 점프는 명확한 한글 메시지와 함께 `ValueError` (CLI exit=2).

### Changed
- `orchestrator/command_center.py` 가 `project_manager.load_manifest` 를 통해 manifest 를 read-only 로 로드하도록 정리. raw json 파싱 코드 제거.
- `orchestrator/main.py` 의 `new-project` / `approve` placeholder 문구 제거, 실 구현으로 교체.

---

## [v0.1.5] — 2026-05-19

### Removed
- `docs/branches.html` 의 `BRANCH_DESCRIPTIONS` 에서 `test/graph-demo` 항목 삭제 (브랜치 자체가 삭제됨).
- `COMMIT_DESCRIPTIONS` 에서 `0159299` 엔트리 삭제 (해당 commit 이 도달 가능한 브랜치가 없어 dead code).

### Changed
- `test/graph-demo` 원격 브랜치 사용자 측에서 삭제 완료 (v0.1.3 그래프 분기 시각화 검증 종료).

---

## [v0.1.4] — 2026-05-19

### Added
- `docs/branches.html` 에 `COMMIT_DESCRIPTIONS` 맵 추가. 영어로 작성된 과거 커밋의 한글 설명을 SHA(앞 7자) 기준으로 override. 신규 커밋은 처음부터 한글로 작성하면 맵 갱신 불필요.
- `BRANCH_PRIORITY` + `sortBranchRefs` 헬퍼 추가. 같은 SHA 에 여러 브랜치가 가리킬 때 라벨 표시 우선순위 결정 (main → develop → release/ → feature/ → test/ → claude/ → 그 외 알파벳).
- `BRANCH_DESCRIPTIONS` 에 `test/graph-demo` 항목 추가 (임시 검증 브랜치).

### Fixed
- 같은 SHA 를 두 브랜치가 가리킬 때 `main` 라벨이 안 보이고 부차 브랜치 라벨만 보이던 문제 수정. (`sortBranchRefs` 가 main 을 항상 앞에 배치)

---

## [v0.1.3] — 2026-05-19

### Added
- `HANDOFF.md` (Tier 1) 신설. 다음 Claude Code 세션이 작업을 이어받을 때 가장 먼저 읽어야 할 인계 문서. 현재 상태, Phase 2 후보, 체크리스트, 자주 까먹는 규칙 정리.
- `docs/branches.html` 에 `@gitgraph/js` (jsDelivr CDN) 통합. 모든 브랜치를 단일 SVG git graph 로 렌더. 브랜치가 갈라지면 자동으로 가지 그림이 나옴.
- 사이드 패널이 등록되지 않은 브랜치를 자동 감지해서 "설명 미등록" 경고 카드로 노출 (한글).

### Changed
- `docs/branches.html` 의 데이터 모델을 commit-graph 중심으로 재작성. 브랜치별 commit 을 전역 SHA 맵으로 통합, parents 필드 활용해 토폴로지 보존. 모든 브랜치 commit fetch 병렬화 (`Promise.all`).

---

## [v0.1.2] — 2026-05-19

### Added
- `docs/index.html` 추가. 루트 URL (`/`) 접근 시 `/branches.html` 로 즉시 리다이렉트 (meta-refresh + JS 양쪽).

### Fixed
- Vercel 배포에서 루트 URL 이 `404: NOT_FOUND` 를 반환하던 문제 수정. `vercel.json` 의 `rewrites` 룰이 `outputDirectory: "docs"` 와 함께 쓰일 때 안정적이지 않아 실제 `index.html` 파일로 대체.

### Changed
- `vercel.json` 에서 `rewrites` 블록 제거 (정적 `index.html` 로 충분).

---

## [v0.1.1] — 2026-05-19

### Added
- `vercel.json` 루트 추가. Vercel 로 `docs/` 정적 호스팅 (Private 저장소 호환). 푸시마다 자동 재배포.
- `docs/branches.html` 에 Personal Access Token 입력 다이얼로그 추가. 토큰은 브라우저 localStorage 에만 저장. Private 저장소 GitHub API 호출에 사용.
- README 에 Vercel 설정 절차 + PAT 발급 절차 안내.

### Changed
- GitHub default branch 가 `main` 으로 통합됨에 따라 로컬 브랜치도 `main` 으로 rename, `branches.html:BRANCH_DESCRIPTIONS` 도 갱신.
- `branches.html:loadVersion` 이 raw.githubusercontent.com 대신 `/contents/VERSION` API 를 사용하도록 변경 (Private 저장소에서도 Bearer 인증으로 동작).
- 모든 Tier 1·2·3 마크다운/HTML 의 `last_synced_with: v1.1.0 → v0.1.1` 동기화.

### Fixed
- 없음 (Phase 1 PIPELINE-AP-006 은 v0.1.0 안에서 fix 됨).

---

## [v0.1.0] — 2026-05-19

### Added
- 저장소 초기화 (Phase 0)
- Tier 1 거버넌스 문서: `README.md`, `GOAL.md`, `CLAUDE.md`, `DOCS_GOVERNANCE.md`
- Tier 3 운영 문서: `CHANGELOG.md`, `DEVLOG.md`, `WORKFLOWS.md`
- Tier 2 스펙 문서 19종 (`docs/00_~16_`, `docs/ADDENDUM_01~03`)
- Antipattern 카탈로그 골격 (`docs/ANTIPATTERNS/README.md`, `TTS_ANTIPATTERNS.md`, `PIPELINE_ANTIPATTERNS.md`)
- 프로젝트 스캐폴딩: `pyproject.toml`, `requirements.txt`, `config.yaml`, `run_pipeline.bat`, `.gitignore`, `.githooks/commit-msg`
- Pydantic 스키마 모듈 `schemas/models.py` (project_manifest, task_queue, worker_slot, task_result 등)
- **Phase 1 MVP**: Orchestrator Command Center (Textual TUI)
  - `orchestrator/command_center.py` — TUI 진입점
  - `orchestrator/tui_app.py` — Orch CLI Log + Job Dashboard + Worker Slot 4개 패널
  - `orchestrator/worker_slot_manager.py` — Worker subprocess 배정
  - `orchestrator/log_router.py` — Worker stdout/stderr 라우팅
  - `orchestrator/dashboard.py` — 작업 현황 집계
  - `orchestrator/config.py` — config.yaml 로더
  - `workers/base_worker.py` — Worker CLI 공통 베이스
  - `workers/dummy_worker.py` — Phase 1 검증용 더미 워커
- 데모 프로젝트 `projects/demo/`와 4개 dummy task가 포함된 `task_queue.json`
