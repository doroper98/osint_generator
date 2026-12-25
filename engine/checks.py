"""결정적 사전 검사 `prev/checks.json` (v3.1.0, docs/handoff/17 §3, back_and_forth D-0047 작업 6).

LLM 시각 검수 전에 코드가 잡는 것. 임계는 `rules qa_checks`(코드 상수 금지, 15 P3). 숏 규칙 값은 `rules shot_grammar`.
hard 실패가 하나라도 있으면 시각 검수 LLM 을 부르지 않고 연출 LLM 에 오류만 돌려준다(17 §3, AP-V5-29).

| id | 등급 | 방법 |
| overlap | hard | 사진·영상 상자가 카드·자막·날짜 예약 영역과 겹침, 카드·기사·게시물 카드가 날짜·자막 영역과 겹침(v3.6.0 NB23) (`media_plan.placement_warnings`). 뱃지·마커는 RESERVED 회피가 이미 처리 |
| overlap(label) | hard | 마커 라벨이 카드 영역 때문에 흐려진(알파 < 0.5) 시간 ÷ 마커 표시 시간 > label_hidden_max_ratio `[label-hidden-by-card]`(v3.6.0 D-0068 — 설계된 hide(D36)를 연출 LLM 이 오류로 받게) |
| glyph_size | hard | 프리뷰 컷에 그린 글자 크기(설계 px) < layout_480p.min_font_px(9.5), 역할(text role=)이 qa_checks.glyph_size_exempt 밖(v3.6.0 D-0069) |
| offscreen | hard | 뱃지 상자(badge_box — 머리·이름표 포함, 17 §3 R×3.3 의 실측판)가 보이는 순간마다 화면 안(전면 카드·패널·암전 구간 제외). v4.5.0(D-0098): 엔딩 카드 크레딧 두 열의 마지막 기준선 ≤ 하단 구분선 − end_card.bottom_margin `[endcard-overflow]` — v4.7.0(D-0106) 넘치면 롤, 롤 속도 > scroll_max_px_per_sec 일 때만 |
| glyphs | hard | 화면에 그릴 문자열(이벤트·자막·날짜·크레딧)의 모든 글자가 프로젝트 글꼴 중 하나에 있음(fontTools cmap) |
| shots | warning | 숏 길이 ≥ shot_min_hold_sec, 장면당 이동 ≤ camera_moves_per_scene_max, 암전 ≤ 1/dip_max_per_sec (Phase 7 제안의 바탕), 시간축 되돌아가기 `[timeline_backtrack]`(v4.3.0, reason 있으면 통과) |
| media_beats | warning | `media_plan.density_report` 경고(D38) + `media_plan.article_candidate_usage` `[article-unused]`·`[article-density]`(v5.19.0 D-0163 §2) |
| endcard_roll | warning | v4.7.0(D-0106): 엔딩 카드 크레딧이 한도를 넘어 롤(속도 ≤ end_card.scroll_max_px_per_sec) `[endcard-roll]`. 상한 초과는 offscreen `[endcard-overflow]` hard |
| media_upscaled | warning | 사진·영상·컷아웃 원본 픽셀 폭 < 출력 프로파일의 장치 폭(설계 폭 × k) — 추측 보간 금지, 알리기만(v3.6.0 D-0067 요건 3) |
| labels | hard | 샘플 시각마다 도시 라벨 수 ≤ labels_per_frame_max |
| license_mismatch | hard | v7.4.0 D-0606 §2(RIGHTS-AP-001) — 모든 장르. 영상이 쓰는 미디어 레코드의 photo_license(없으면 license)가 Commons 라이선스 분류(license_tags)와 맞는가. 유물 나이 PD(rules war_history.rights.work_age_tags)는 사진 권리가 아니다 |
| evidence_layer · period_art_label · casualty_unsourced · symbol_set | hard | v7.4.0 전쟁사 W2(D-0600 §4, UF-150) — 장르 war_history 만. 시대별 필수 증거 층·작품 당대/후대 라벨·병력/사상자 force 인용·한 영상 한 부호 세트(schemas.war_history) |
| battle_sfx | hard | v7.4.0 D-0627 §2-5·D-0629 §2(UF-258) — 연출 sound.cues kind battle: 소리 종류가 rules audio.battle_sfx.kinds 안, 쓰는 녹음 레지스트리 항목이 녹음·허용 라이선스·파일 sha1 일치, units 가 부대 기록(forces)에 있고 그 병종 표(unit_sounds)에 이 소리가 있음(칸나이 활·투석 소리 금지), CC BY 원천은 엔딩 크레딧 sfx 행, 크레딧 sfx 행은 실제로 쓰는 원천만 `[battle-sfx]` |
| battle_sfx_missing | hard | 위와 같은 장치 — 전쟁사 terrain3d 구간이 있는데 battle 큐가 없다. v7.4.0 D-0630 §3 사용자 채택(UF-262)으로 warning → hard(전쟁사 장르만 대상) |
| bgm_highlight | warning | v7.4.0 D-0630 §4(UF-263) — 전쟁사 영상에 깔린 곡 초마다 원곡 세기(녹음 RMS)를 재어 상위 rules audio.qa.bgm_highlight.top_frac 가 전투 구간(battle 큐가 든 terrain3d 구간 처음~끝, 사이 컷어웨이 포함)에 min_overlap 미만으로 들면 `[bgm-highlight]`(프리뷰 판정 뒤 hard 여부) |
| bgm_edit_credit | hard | v7.4.0 D-0630 §4 — 연출 sound.bgm 에 곡 안 시작점(src, 악구 이어 붙이기)이 있으면 credits.yaml 그 곡 music 행에 edit(편집 사실)가 있어야 `[bgm-edit-credit]` |
| public_internal_id | hard | v7.4.0 D-0634(칸나이 v1 엔딩 카드 음악 줄 'D-0630(UF-263)') — 엔딩 카드 크레딧 줄(engine.mux 와 같은 credit_lines)·description.yaml 공개 칸에 rules qa_checks.public_internal_id.pattern(결정·의견·보고·AP 번호)이 있으면 `[public-internal-id]` |
| date_jump | hard | v7.4.0 D-0619 ⑤·D-0622 — 문장 날짜 표지가 앞뒤 문장 날짜 범위 밖으로 튀고, 그 문장 동안 뜬 작품·기록 카드의 연대(created)와도 겹치지 않으면 `[date-jump]`. 처음·끝 문장은 이웃이 하나라 대상 밖 |
| formation_centered | hard | v7.4.0 D-0625(UF-255 "진형은 중앙에") — terrain3d 구간에서 보이는 전 부대 화면 상자 중심이 화면 중심에서 rules qa_checks.formation_centered.center_tol 안, 상자 전체가 안전 영역 안. 어긋남이 max_sec 넘게 이어지면 `[formation-centered]`. 이음 창·전 부대 등장 전 제외. 스케치 전쟁사 2D 전술 축척·3D 컷도 같은 함수(SK-W7) |
| terrain3d_seam | hard | v7.4.0 D-0619 ① — terrain3d 구간 들어감·나옴 이음 창(rules stage_terrain3d.seam_sec 앞뒤)의 실제 렌더 이웃 프레임 평균 절대 화소 차 ≤ rules qa_checks.terrain3d_seam_mad_max `[terrain3d-seam]`. 컷처럼 꺾이는 경계(밝기·강·부대가 한 프레임에 바뀜)를 잡는다 |
| war_units_approx | hard | v7.4.0 D-0615 §2-1 — terrain3d 구간 부대 기록(forces) approximate·sources 필수, 구간 출처 줄에 rules sketch.checks.approx_word. 구간 없는 영상은 대상 없음. static_camera·sea_only_frame·route_frame 은 구간 프레임 해당 없음(notes 사유 기록) |
| date | hard | 문장 date 형식(rules script_schema.date_formats — 파서 schemas/era_date, 기원전·대략·기간 포함) — 날짜 배지는 이 값으로만 그린다 |
| basemap_upscale | hard | v7.4.0 D-0630 §2(UF-261 "지도가 확대될때 해상도가 크게 낮아지네") — 모든 테마·렌더 경로. 지도 무대 화면 장치 px/도 ÷ 지형 원천 실효 px/도(engine.stage.MercatorStage.upscale_ratio — 고른 티어 레벨과 타일 줌 고유 해상도 중 작은 값) > rules qa_checks.basemap_upscale.max_ratio 가 max_sec 넘게 이어지면 `[basemap-upscale]`. terrain3d 구간·패널 동안 제외 |
| sea_tile_step | hard | v7.4.0 D-0634 §2(RENDER-AP-048, 칸나이 v1 아드리아해 9~36·306~318초) — 지도 무대 베이스에서 보이는 티어 줌의 원천 타일 격자선 양옆 바다(B−R ≥ rules qa_checks.sea_tile_step.sea_blue_minus_red) 띠 밝기 차 중앙값이 max_step 을 넘는 구간이 min_run_px 넘게 이어지면 `[sea-tile-step]`. 모든 테마·렌더 경로 |
| narration_clarity | hard | v7.4.0 D-0626·D-0628 — out/mix.f32 의 문장마다 목소리 음역 내레이션 대 (음악+효과음+클립 원음) 에너지 비 최저가 rules audio.qa.narration_clarity.min_db 미만 `[narration-clarity]`. hard_genres 영상만 hard — v7.4.0 D349 부터 등록 장르 전부(tests/test_narration_clarity 가 등록 장르 ⊆ hard_genres 고정). mix.f32 가 없으면 잴 것 없음(provenance 기록) |
| narration_clarity_note | warning | 위와 같은 판정 — hard_genres 밖 장르. D349 뒤 등록 장르에서는 0(경로는 남김) |
| subtitles | hard | 자막 줄 수 ≤ subtitle_lines_max(렌더러와 같은 wrap) |
| rights | hard | 권리 점검(load_project 의 check_credits·validate_media)이 통과했으면 0 |
| forbidden | hard | 도장·비네팅·모서리 브랜드: 레지스트리 밖 이벤트 타입 0, vignette 끔, 모서리 요소 = 날짜뿐. v4.5.0(D85): 프리뷰 컷에 그린 글자 중 검증 라벨 문구(`script_schema.labels`) 0 `[label-in-body]` |
| stage_continuity | hard | 무대 연속성(v4.1.0 D-0076·D-0077, GOAL G3-17): 보조 무대 ≤ stage.max_secondary, 무대 전환은 dip 만, 같은 무대 안 먼 cut 금지, 전환 ≤ stage.continuity.max_switches (`engine.shots.stage_continuity`) |
| camera_continuity | hard | 카메라 연속성(v5.21.9 D-0191 §1-1): `engine.camera.continuity` 1·2·3차 차분 ≤ rules sketch.checks(스케치 SK-C1 과 같은 식·임계), 컷 키 제외 |
| card_exposure | hard | 기사·인용 카드 완전 노출 ≥ qa_checks.card_full_exposure_min_sec(v5.21.10 D-0191 §1-2) — `article_full_span`·`quote_full_span`(그리기와 같은 구간) |
| route_label_cross | hard | 경로 선 ↔ 경로 이름표·마커 라벨/부제 글자 교차(v5.21.11 D-0191 §1-3·D-0192) — 이름표 자리는 렌더와 같은 `route_label_layout` |
| route_label_overlap | hard | 경로 이름표 ↔ 해역 이름·다른 이름표·뱃지·마커 겹침 또는 화면 밖(v5.21.11 D-0192·D-0199). 대비는 map_contrast(이름표 required) |
| article_backdrop | hard | 한 영상 기사 카드 theme 하나(v5.21.12 D-0193). 사진 없는 카드 블러 무대 밝기 상한은 그리기(`fallback_gain`, press_fallback.max_luma) |
| quote_in_script | hard | 인용(quote) text ⊂ 그 구간 문장 화면 원고(공백·문장부호 정규화, v5.21.13 D-0194) |
| route_missing · route_missing_other | hard · hard(v5.22.1 D-0205 — 둘 다 hard) | 이동·공격 동사(qa_checks.route_missing) + 문장이 부르는 마커 → 그 마커에 끝점이 닿는 경로가 문장 구간에 있어야 한다. 다른 경로만 보이면 hard(v5.21.14 D-0195·D-0197) |
| frame_missing · frame_missing_target | hard · hard(v5.22.1, 국기 뱃지 = 표시, 골든 story_geo_exempt) | 문장이 부르는 나라(라벨 점)·마커가 문장 구간 내내 화면 밖. 이동·공격 대상이면 hard(v5.21.14 D-0199) |
| battle_geo | warning | 전황 동사 문장에 지도 마커·경로 없음(v5.22.0 D-0200 UF-08) |
| bgm_decision | hard | 배경음악 없음은 sound.no_music_decision(결정 번호) 필수(v5.22.2 UF-16·30·93) |
| endcard_black | hard | 엔딩 카드 뒤~끝 프레임을 그려 평균 밝기 ≤ end_card.after_max_luma(v5.22.3 UF-35) |
| template_label | hard | 장르 template_label 이 타이틀 카드 부제·엔딩 카드 머리 줄에 실제로 그려졌나(프레임을 그려 확인, v7.4.0 UF-147) `[template-label-missing]` |
| invest_notice | hard | 장르 invest_notice 면 엔딩 카드 맨 마지막 줄에 투자 고지(end_card.notice_invest) 가 그려졌나(v7.4.0 D-0278 §4.3) `[invest-notice-missing]` |
| camera_per_sentence | hard | 연속 shot_grammar.max_consecutive_move_sentences 문장이 모두 카메라 이동 시작(v5.22.4 UF-19, C0) |
| label_jump | hard | 경로 이름표가 보이는 중에 자리를 옮김(한 프레임 사이 상대 위치 변화 > qa_checks.label_jump_px, v5.22.7 D209) — 자리는 `route_label_slots`(나타나는 순간 고정) |
| camera_speed | hard | 카메라 pan(화면 폭/초)·zoom(|d ln w/dt|) > rules shot_grammar.camera_speed(제목 카드 전 오프닝은 더 낮은 상한) — `engine.camera.speed`, 스케치 SK-C1 같은 함수(v6.0.2 UF-97·D-0216) |
| title_backdrop | hard | 제목 카드 직전 1초 장면 ≠ 제목 바탕(기사 카드·암전·지도) — 카드 → 지도 → 제목 깜박임(v6.0.2 UF-98·D-0216) |
| cutaway_churn | hard | 전면 컷어웨이(qa_checks.cutaway_full_types) 끝 → 지도 < shot_min_hold_sec → 다음 전면 컷어웨이 `[cutaway-churn]`(v7.4.0 UF-110·D-0229 §2.3) |
| unit_glyph_font | hard | display 글꼴로 그린 문자열에 라틴 소문자(단위 t 십자형) `[unit-glyph-font]` — 단위 꼬리는 rules fonts.unit_font(v7.4.0 UF-111·D-0229 §2.4) |
| ratio_graphic | warning | "N 척 중 M" 문장 구간에 dots·versus 패널·series 없음 `[ratio-without-graphic]`(v7.4.0 UF-113·D-0229 §2.6) |
| inset_overlap | warning | 위성 인셋(원+출처 줄)이 마커·경로 이름표·카드 자리·날짜와 겹침 `[inset-overlap]`(v7.4.0 UF-107·D-0229 §2.7) |
| spoken_number_visible | hard | 데이터 무대(구성·차트 아일랜드·시간축 주 무대·값 축 패널) 위 문장이 말한 금액·비율이 그 문장 표본 프레임 라벨에 없음 `[spoken-number-visible]`(v7.4.0 UF-304·D-1008 §3, rules qa_checks.spoken_number) |
| tempo_density | warning | 1분 창 사실(귀속) 문장 > tempo.fact_sentences_per_min_max `[tempo-density]`(v7.4.0 UF-115·D-0229 §2.9, script.lint.tempo_density) |
| transition_camera | hard | 시점 전환(plan transitions) 호흡~bridge 문장 사이 카메라 이동 < transition.camera_move_min_sec `[transition-camera]`(v7.4.0 UF-105·D-0229 §2.2) |
| static_camera | hard | 20초 창 안에서 카메라가 멈추고 새 화면 요소도 없음 `[static-camera]`·drift 속도 초과 `[drift-too-fast]`(v7.4.0 D-0241 §1, UF-120) |
| route_speed | hard | 경로 grow 평균 속도 > rules route_speed.grow_speed_max_px_s `[route-too-fast]`(v7.4.0 D-0241 §4, UF-123) |
| sea_only_frame | hard | 지도 프레임 육지 비율 < rules camera.land_min_ratio `[sea-only-frame]`, 숏 allow_sea 사유 구간 예외(v7.4.0 D-0242, UF-125) |
| unit_ton_glyph | hard | 화면 문자열에 숫자 뒤 t `[unit-ton-glyph]` — ton 으로(v7.4.0 D-0241 §3, UF-122) |
| press_credit | hard | 기사 카드 press 가 공식 사진이면 자료사진 출처 줄 필수 `[press-credit-missing]`(v7.4.0 D-0240 §3) |
| inset_clipped | hard | 위성 인셋 원+출처 줄이 안전 영역(날짜 배지 아래·자막 띠 위) 밖 `[inset-clipped]` — side_order 대체 자리까지 모두 밖일 때(v7.4.0 D-0240 §2) |
| badge_clipped | hard | 지도 뱃지 원이 안전 영역(인셋과 같은 여백 — 화면 가장자리·자막 띠 위·날짜 배지 상자 밖) 밖 `[badge-clipped]` — 또는 위 가장자리 보정(edge_nudge)에 기대 붙음 — place_badge 뒤(v7.4.0 D-0244) |
| series_unused | hard | 주문 order.yaml data.series 의 시리즈를 그리는 패널이 없다 `[series-unused]` — direction drops(record·사유)만 예외(v7.4.0 D-0245·UF-126) |
| panel_dropped | hard | 이전 승인 연출(track_v*/direction.yaml)의 데이터 패널 레코드가 새 연출에 없다 `[panel-dropped]` — drops 사유만 예외(v7.4.0 D-0245·UF-126) |
| card_over_panel | hard | 패널이 페이드 뺀 구간에 떠 있는 동안 덮개(rules cover_types; 데이터 패널은 + cover_types_on_data_panels 사진·영상·컷아웃·뱃지)가 패널 상자를 덮는다(D-0249). 시간축 주 무대는 틀 안 시리즈 레인 상자도 데이터 패널로 센다(timeline_frame_cover_types, D-0259) `[card-over-panel]`(rules qa_checks.card_over_panel, v7.4.0 D-0248·UF-129) |
| media_density | hard | (photo+clip+cutout 이벤트) ÷ 영상 분 < rules media_beats.min_density_per_min(사유 통과 없음, 회귀 기준만 density_exempt_projects) `[media-density]`(v7.4.0 D-0261·UF-139) |
| flat_lane | hard | 시간축 레인: 카메라가 보여 준 날짜 구간 안 선·계단의 세로 폭 ÷ 레인 값 범위 < rules stage_timeline.lane_range.flat_lane_min_ratio `[flat-lane]`(v7.4.0 D-0263·UF-140) |
| article_outlet | hard | 기사 카드가 떠 있는 문장(겹침 ≥ outlet_min_overlap_sec)에 매체 이름이 나오는데 카드 매체(url 도메인·credit_author → rules qa_checks.outlet_names)가 다르다 `[article-outlet-mismatch]`(v7.4.0 D-0250·UF-130) |
| media_unused | hard | 프로젝트가 등재한 권리 통과 사진({pid}_ 접두 kind photo)이 연출 어디에도 없음 `[media-unused]` — media_notes drop 사유만 예외(v7.4.0 UF-118·D-0238) |
| badge_orphan | warning | 국기 뱃지가 카드·인용·마커에 붙지 않고 홀로 뜸 `[badge-orphan]`(v7.4.0 D-0240 §4) |
| article_press_missing | warning | 인물 발언·발표 문장 구간 기사 카드에 press 사진 없음 `[article-press-missing]`(v7.4.0 UF-109·D-0229 §6) |
| camera_bounds | hard | 요청 카메라가 무대 경계 밖이라 렌더 View 가 잘랐다 — 화면이 멈췄다가 이동 중간에 꺾임(지도·시간축·차트 아일랜드). camera_continuity·camera_speed 는 화면 궤적(`engine.camera.screen_track`)을 잰다(v7.1.0 UF-99·D-0220) |
| portrait_unused | warning | 인물 이름이 나오고 초상이 있는데 그 인물 뱃지·인용 없음(v5.22.0 D-0200 UF-10) |
| genre_elements | hard | 요소 등록(v4.2.0 D-0081 작업 3, GOAL G3-17 · v7.4.0 UF-403 개정): direction 이 쓴 이벤트·패널·뱃지·프리미티브 종류(genres.elements) ⊆ 등록 요소 전부. 장르 프로필 primitives 는 추천 목록(장르 = 톤 프리셋) |
| chart_honesty | hard | 차트 정직성(v4.3.0 D-0084 작업 5·D-0087, 20 §5.3): 막대 0 기준선·압축 구간 ↔ 물결 라벨·%/%p·이중 축 라벨·색·로그 척도 표기 (`engine.honesty`) |
| series_limit_3 | hard | 한 차트(레인·패널)의 계열 ≤ qa_checks.series_max |
| units_visible | hard | 화면 단위(레인 이름·패널 unit·y_prefix) ∈ rules data.units·unit_prefixes |
| boundary_as_route | hard | v4.7.0(D-0107 D2(b), M8): rules geo.boundary_names 이름을 단 route 이벤트(label·{path:})·paths 키 `[boundary-as-route]` — 경계선은 지도 경계 레이어가 그린다 |
| geo_unsourced | warning | v4.7.0(D-0107 D2(b)): 지도 무대 places·paths·인라인 좌표 marker·route 가 지명 사전과 대조되지 않음 `[geo-unsourced]`(provenance geo.unsourced[]). v4.10.0: 사전(`data/gazetteer.yaml`)에 없는 이름·paths·route 만 |
| geo_mismatch | hard | v4.10.0(D-0116 B-1): place 키·그 place 를 쓰는 marker label·인라인 marker label 이 지명 사전과 맞는데 좌표가 맞은 항목 모두의 tol_km 밖 `[geo-mismatch]`(provenance geo.mismatch[]) — `geo.gazetteer` |
| map_theme_legacy | hard | v7.4.0 UF-903 ③: 지도 테마 = 장르 기본값(porcelain) 하나. direction stage_config.mercator.theme 이 장르 기본값과 다르면 `[map-theme-legacy]` — rules qa_checks.map_theme_legacy_projects 의 옛 프로젝트만 통과 |
| versus_layout_repeat | hard | v7.4.0 UF-913("세가지 다 적용해"): skin 무대 영상에서 versus 패널이 둘 이상이면 연달아 같은 layout(axis·sheets·piles, 없으면 기본값)을 쓰지 않는다 `[versus-layout-repeat]` — 세 모양을 다 쓰라는 사용자 결정(D929). 옛 테마 영상은 보지 않는다 |
| static_window | warning | v4.11.0(D-0118 §1): 지도 무대(전면 카드·패널 덮개 밖)의 어떤 pacing.static_window.window_sec 창이든 change_kinds 변화(이벤트 등장 t0·카메라 키) < min_changes `[static-window] t0-t1 changes=n`(provenance pacing.static_windows[]). 표시된 범위에는 느린 푸시인(creep). `engine.pacing` |
| sentence_still | warning | v7.4.0(UF-400 영상 분석): min_sentence_sec 이상 문장 동안 pacing.sentence_change.change_kinds 이벤트 등장(t0 ∈ [시작 − lead_sec, 끝])이 0 `[sentence-still] sid t0-t1`. 카메라 이동은 세지 않는다(C0). `engine.pacing.still_sentences` |
| timeline_rescale | hard | v5.1.0(D-0121 §A): 시간축 무대 숏의 w 변화가 장면 안(scene_fixed)·영상당 > axis_scale.w_changes_per_video_max·비율 < w_change_ratio_min `[timeline-rescale] t w a→b (이유)`(provenance timeline.w_changes[]). 지도 무대 제외 `engine.shots` |
| backdrop_rights | hard | v5.1.0(D-0123 §3): backdrop 배경 사진이 미디어 레지스트리 kind photo·rights_clear·파일 있음이 아님 `[backdrop-rights]`(렌더 전 preflight 도 같은 게이트) `engine.layers.backdrop` |
| backdrop_repeat | hard | v5.1.0(D-0123 §3): 연속 두 배경이 같은 사진 `[backdrop-repeat]`, 서로 다른 사진 수가 stage_backdrop.min_photos~max_photos 밖 `[backdrop-photos]`(provenance backdrop.photos[]) |
| island_overlap | hard | v5.1.0(D-0126 Q3 A): backdrop 무대 아일랜드(차트 island·사진·영상·프리미티브·패널 상자) 제자리 상자끼리 같은 순간 교차 > 0, 자막 구역 교차, 동시 수 > island.max_concurrent `[island-overlap]` `engine.island` |
| backdrop_main_missing | hard | v5.2.0(D-0129 §B): backdrop 무대에서 주 아일랜드(island.main_kinds)가 하나도 보이지 않는 구간 > island.card_only_max_sec `[backdrop-main-missing] t0-t1 {n}s`(타이틀·엔딩 카드·기사 구간 제외, provenance backdrop.main_missing[]) `engine.island` |
| card_island | warning | v5.2.0(D-0129 §C): 카드·게시물 카드 제자리 상자와 같은 순간 보이는 아일랜드 상자 교차 > 0 `[card-island]`(provenance island.card_overlap[]) `engine.island` |
| island_label_clip | hard | v5.2.0(D-0133 §2): 차트 아일랜드 안 마커 라벨 글자 상자가 반전·클램프(island.chart.label_flip_pad, `markers.island_label`) 뒤에도 아일랜드 상자 밖 `[island-label-clip]`(provenance island.label_clip[]) `engine.island.label_check` |
| axis_empty_band | hard | 시간축 레인 축 범위 중 데이터 극값(실측 + 전망 점) 밖 빈 띠(한쪽) > rules stage_timeline.lane_range.empty_band_max_ratio `[axis-empty-band]`(v7.4.0 D-0277 §3·UF-142) |
| clip_date_mismatch | hard | 사진·영상 촬영일 ↔ 붙은 문장 날짜 차 ≥ rules media.file_clip_date_gap_days 인데 자료 표기(is_file_photo) 없음 `[clip-date-mismatch]`(v7.4.0 D-0283 §1) |
| text_restates_narration | hard | 화면 글자(패널·캐스케이드·핀·아일랜드)가 그 순간 원고 문장 어절을 rules qa_checks.restate_overlap_max 이상 되풀이 `[text-restates-narration]`(v7.4.0 D-0306·UF-148) |
| photo_subject_background · photo_subject_unmatched | hard · hard | photo for(문장 대상)가 레지스트리 배경에만 있음 · for 없음/어디에도 없음 `[photo-subject-background]`·`[photo-subject-unmatched]`(v7.4.0 D-0327·UF-201) |
| photo_age | warning | 문장 날짜 − 사진 촬영일 > rules media.photo_age_max_years 인데 age_reason 없음 `[photo-age]`(v7.4.0 D-0327, 장르 photo_age_check) |
| band_line_outside | hard | 레코드 within([아래, 위]) 관계를 선언한 선 값이 같은 레인 band 밖(띠 변경 달·변경일 ± rules stage_timeline.series.within_band_tolerance_days 제외) `[band-line-outside]`(v7.4.0 D-0326·UF-200) |
| series_date_convention | warning | 같은 레인에 frequency 가 다른 시리즈인데 레코드 grain 없음 `[series-date-convention]`(v7.4.0 D-0326) |
| caption_overflow | hard | 사진·영상 캡션 바 글자가 바 폭(− 좌우 pad_x)을 넘는다 — 캡션 줄 줄임표·출처 줄 접기(rules layout_480p.media_caption.overflow) 뒤에도 `[caption-overflow]`(v7.4.0 D-0333) |
| label_under_media | hard | 지도 마커 라벨(+부제) 상자가 사진·영상 상자 아래에 깔린 시간(둘 다 알파 ≥ min_alpha) > rules qa_checks.label_under_media.max_sec `[label-under-media]`(v7.4.0 R-0294 판정) |
| chart_overload | hard | 한 순간 주 차트 층 > qa_checks.chart_depth.visible_series_max · 새 층 간격 < layer_dwell_sec · 인셋 부문 > 상한 `[chart-overload]`(v7.4.0 D-0339, UF-154) |
| chart_layers_min | hard | layers_min_genres(경제) 영상의 차트 아일랜드 층 최대 < layers_min `[chart-layers-min]`(v7.4.0 D-0339, UF-151) |
| secondary_axis_single | hard | 한 레인 동시 보조 축 계열 > secondary_per_lane_max `[secondary-axis-single]`(v7.4.0 D-0339, UF-152) |
| bars_from_zero | hard | 막대·쌓임 레인 값 범위가 0 을 포함하지 않는다 `[bars-from-zero]`(v7.4.0 D-0339 T3) |
| estimate_actual_pair | hard | 예상·실제 단위·주기 다름 또는 겹치는 분기 열 없음 `[estimate-actual-pair]`(v7.4.0 D-0339 T3) |
| grid_text_cross | hard | 세로 격자선이 시간축 세계 글자 상자를 지난다 `[grid-text-cross]`(v7.4.0 D-0339, UF-155) |
| bar_border | hard | 그린 막대 가장자리 안쪽 색 ≠ 가운데 색(테두리) `[bar-border]`(v7.4.0 D-0339, UF-202) |
| element_hold | hard | rules qa_checks.element_hold.types 요소의 완전 노출(페이드 뺀 구간) < min_full_sec `[element-hold]`(v7.4.0 D-0462, UF-171) |
| panel_part_hold | hard | 패널·프리미티브 안에서 따로 나타나는 부분(항목·꼬리말·갈래·관계선·핀·연도)이 완전히 보인 뒤 패널이 사라지기 시작할 때까지 < rules qa_checks.panel_part_hold.min_sec `[panel-part-hold]`(v7.4.0 UF-917·UF-919, engine.panel_parts) |
| map_still | hard | 느린 연속 흐름을 거는 테마(rules camera.ambient.themes)의 지도가 보이는 동안 화면 이동 속도 < min_speed_px_s 가 still_max_sec 넘게 이어짐 `[map-still]`(v7.4.0 UF-920 — 지도는 멈춰 있지 않는다) |
| media_overlap | hard | 앞 요소(media_overlap.cover_types)가 완전 노출 element_hold.min_full_sec 전에 전면(full_types) 또는 겹치는 상자(box_types)에 덮임 `[media-overlap]`(v7.4.0 D-0462, UF-172) |
| media_sentence_span | hard | 덮는 요소가 앵커 문장(완전 노출 가운데)과 날짜가 다른 문장과 media_sentence_span.tol_sec 넘게 겹침 `[media-sentence-span]`(v7.4.0 D-0470, UF-173) |
| map_opening | hard | 지도 주 무대에서 첫 문장 끝(+ after_first_sentence_sec) 전에 덮는 요소 `[map-opening]`(v7.4.0 D-0470, UF-173) |
| map_cover_share | hard | 지도 무대(패널 없는 시각) window_sec 창 덮임 비율 > max_share(전면·가운데 큰 사진 1, 그 밖 상자 partial_weight, 첫 제목 카드 전 제외) `[map-cover-share]`(v7.4.0 D-0470, UF-173) |
| island_inner_pad | hard | 아일랜드 내용(구성 무대 글자·차트 뷰포트)과 상자 테두리 간격 < island.inner_pad `[island-inner-pad]`(v7.4.0 D-1010 §1, UF-305) |
| lane_empty | hard | 시간축 레인 틀이 보이는데 선(미리 보기·본 선)이 없는 구간 > 1초 `[lane-empty]`(v7.4.0 D-1010 §2, UF-306) |
| backdrop_subject | hard | 배경 사진(backdrop) for(장면 주제)가 레지스트리 main_subject 에 없음 `[backdrop-subject-background]`·`[backdrop-subject-unmatched]`(v7.4.0 감독 D621 ②, D616 ④) |
| island_text_contrast | hard | 사진 배경 위 구성·차트 아일랜드 글자색(rules island.text_colors) 대비 < qa_checks.map_contrast_text — 렌더 경로로 합성한 상자 안 밝은 쪽(97 백분위) 바탕 `[island-text-contrast]`(v7.4.0 감독 D621 ③, D619) |
| data_stage_bare_on_backdrop | hard | 사진 배경(backdrop) 위 구성·차트 아일랜드가 상자 바탕(island.fill_alpha) 없이 그려짐 `[data-stage-bare-on-backdrop]`(v7.4.0 감독 D619, UF-304) |
| structure_text_offscreen | hard | 구성 무대 글자(행 이름·금액·증감·초점 라벨·총지출 줄)가 아일랜드 상자 밖으로 잘림 `[structure-text-offscreen]`(v7.4.0 감독 D616), 글자 상자가 전년 속빈 눈금을 가로지름 `[structure-text-tick]`(R-0619 뒤) |
| sa_obligation | hard | 이 영상이 쓰는 CC BY-SA 사진·영상의 고지(작가·제목·라이선스·링크·변경 사항)가 레지스트리·화면 출처 줄·엔딩 크레딧에 없음 `[sa-obligation]`(v7.4.0 사용자 결정 D612) |
| credit_garbled | hard | 크레딧 저작자 칸(권리 author·artist, 미디어 credit_author, credits.yaml license)에 URL·Commons 안내문 또는 max_len 초과 `[credit-garbled]`(v7.4.0 D-0470, RIGHTS-AP-002) |
| badge_covered | hard | 지도 층 배지 계획 구간 중 안 보인 비율(전면 덮개로 늦춰짐·덮개 아래·상자 가림) > rules badge.covered_max_ratio `[badge-covered]`(v7.4.0 D-0329) |
| map_event_covered | hard | 지도 무대 사건(route grow·marker·badge·boom 등장·카메라 move)이 자라나거나 나타나는 창에서 상자의 rules qa_checks.map_event_covered.max_ratio 넘게 사진·영상·기사·인용에 가림 `[map-event-covered]`(v7.4.0 D-1000 S3, UF-173) |
| flight_unsourced | hard | flight 에 claim 없음·원고가 인용하지 않은 claim `[flight-unsourced]` — 비행은 출처 있는 특정 타격에만(v7.4.0 D-0316) |
| scene_visual_void | hard | 요소(rules qa_checks.visual_void_types) 없이 지도·배경만 보이는 구간 ≥ qa_checks.visual_void_max_sec(콜드 오픈·전면 카드·카메라 move 제외) `[scene-visual-void]`(v7.4.0 D-0312, provenance visual_void) |
| inset_jump | hard | 위성 인셋 원 중심 프레임 간 이동 > rules flight.inset.jump_px_max `[inset-jump]`(v7.4.0 D-0300·UF-146) |
| inset_side_change | warning | 위성 인셋 자리 옮김 횟수(보간) `[inset-side-change]`(v7.4.0 D-0300) |
| clip_frame | hard | 레퍼런스 영상(clip.role main)이 액자 슬롯 clip_frame 밖, 또는 보이는 길이가 rules media_beats.clip_show_sec[role] 밖 `[clip-frame]`(v7.4.0 D-0274 §2·UF-141) |
| plot_height | hard | 시간축 주 무대 틀·차트 아일랜드: 값 레인 세로 합 < 액자 안쪽 높이 × rules island.chart.plot_min_ratio `[plot-height]`(v7.4.0 D-0274 §1①·UF-142) |
| island_pin_collision | hard | v7.4.0(D-0267 §2 → D-0274 §1②): 값 레인 위 핀 라벨(engine.pin_labels 단 배정) ↔ 핀 라벨·점·계열 선·띠·축 값·끝값·플롯 경계 교차 `[island-pin-collision]` |
| island_label_overlap | warning | v5.2.0(D-0133 §3): 차트 아일랜드 안 마커 라벨 글자 상자 ∩ 같은 순간 시리즈 출처 줄 글자 상자 > 0 `[island-label-overlap]`(provenance island.label_overlap[]) — 고치는 것은 연출 회차 |
| cascade | hard | v5.2.0 겹침 카드(v5.3.0 D-0139 채택): `[cascade-width]`·`[cascade-back]`·`[cascade-date]`·`[cascade-overflow]`, 문장 지명(마커·at_place·경로·봉쇄선 이름표)이 카드 밑 `[cascade-label-under]`(D-0137 §2) |
| cascade_label_hidden | warning | v5.3.0(D-0139 §3): 배경 지명(gazetteer·해역)이 겹침 카드 회피로 안 그려지거나 깔림 `[cascade-label-hidden]`(provenance cascade.hidden_labels[]) |
| subtitle_overlap | hard | v5.3.1(사용자 지적 2026-10-02): 뱃지(이름표·역할 포함)·마커(부제 포함)·인용 상자 ∩ 그 순간 실제 자막 글자 상자(줄 수·폭) > 0 `[subtitle-overlap]` |
| stage_choice | warning | v5.1.0(D-0123 §2): 주 무대 ≠ 장르 기본 무대(default_stage = 장르 프로필 stage.primary)인데 direction stage_reason 없음 `[stage-choice]` |
| as_of_visible | hard | 기준 시점·출처 줄 — 시리즈는 프리뷰 컷에 그린 출처 줄, 패널은 08 §9 출처 체계. 적용 범위 = qa_checks.chart_targets(축 종류) |
"""

from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Callable

import cairo
import numpy as np

from engine.layers.media import KEN_BURNS_MAX
from engine.media_plan import article_candidate_usage, density_report, placement_warnings
from engine.projection import View
from engine.stage_spans import frame_index, frame_mask, is_switching, layer_stage, layer_stage_name, stage_cams, stage_name_at, stage_spans
from engine.style import ELEM, FONT, FPS, H_OUT, ISLAND, MOTION, TIMELINE, W_OUT
from engine.typography import FontMissingError, family_found, fc_match, require_family, tw
from rules import load_rules
from schemas.era_date import day_date, is_era_date, parse_era_date
from schemas.era_date import media_shot_date as _media_shot_date

R_ = load_rules()
QA = R_.qa_checks
SG = R_.shot_grammar
SAMPLE_SEC = 1.0          # 뱃지·라벨 샘플 간격
SHADOW_PX = 7             # badge_box 가 원 둘레에 더하는 그림자 여백 — 이만큼 잘리는 것은 허용
HARD = ("license_mismatch",   # v7.4.0 D-0606 §2(RIGHTS-AP-001) — 모든 장르: 레코드 사진 라이선스 ↔ Commons 라이선스 분류
        "evidence_layer", "period_art_label", "casualty_unsourced", "symbol_set",   # v7.4.0 전쟁사 W2(D-0600 §4) — 장르 war_history 만
        "war_units_approx",   # v7.4.0 D-0615 §2-1 — terrain3d 구간 부대 기록 개략 표기(구간 있는 영상만)
        "terrain3d_seam",     # v7.4.0 D-0619 ① — terrain3d 구간 들어감·나옴 이음(이웃 프레임 MAD)
        "formation_centered",  # v7.4.0 D-0625(UF-255) — 전술 화면 진형은 가운데·안전 영역 안
        "date_jump",           # v7.4.0 D-0619 ⑤·D-0622 — 날짜 표지가 이웃 문장 범위·화면 카드 연대 밖으로 튐
        "battle_sfx",          # v7.4.0 D-0627 §2-5·D-0629 §2(UF-258) — 녹음 효과음 큐 권리·병종·크레딧
        "battle_sfx_missing",  # v7.4.0 D-0630 §3(UF-262 "효과음까지 들리는 버전이 좋네" — 채택) — 전쟁사 terrain3d 구간에 전투 효과음 큐 없음
        "public_internal_id",  # v7.4.0 D-0634 — 공개 문안(엔딩 카드·설명문)의 내부 번호
        "bgm_edit_credit",     # v7.4.0 D-0630 §4 — 곡 편집(악구 이어 붙이기) 크레딧 표기
        "basemap_upscale",     # v7.4.0 D-0630 §2(UF-261) — 지도 확대 때 지형 원천 늘림 배율
        "sea_tile_step",       # v7.4.0 D-0634 §2(RENDER-AP-048) — 바다 면 원천 타일 경계 색 계단
        "narration_clarity",   # v7.4.0 D-0626·D-0628 — 내레이션 명료도(rules audio.qa.narration_clarity.hard_genres 장르만)
        "map_contrast", "overlap", "offscreen", "glyphs", "glyph_size", "labels", "date", "subtitles", "rights", "forbidden", "stage_continuity",
        "genre_elements", "chart_honesty", "series_limit_3", "units_visible", "as_of_visible", "boundary_as_route",
        "geo_mismatch", "timeline_rescale", "backdrop_rights", "backdrop_repeat", "island_overlap",
        "backdrop_main_missing", "island_label_clip", "cascade", "subtitle_overlap", "label_collision", "timeline_span", "route_frame", "panel_overflow", "flag_territory", "badge_over_panel", "opening_establish", "camera_continuity", "card_exposure", "route_label_cross", "route_label_overlap", "article_backdrop", "quote_in_script", "route_missing_other", "frame_missing_target", "route_missing", "frame_missing", "bgm_decision", "endcard_black", "camera_per_sentence", "label_jump", "camera_speed", "title_backdrop", "camera_bounds", "cutaway_churn", "unit_glyph_font", "transition_camera", "media_unused", "inset_clipped", "press_credit", "static_camera", "route_speed", "sea_only_frame", "unit_ton_glyph", "badge_clipped", "series_unused", "panel_dropped", "card_over_panel", "article_outlet", "catalog_label_overlap", "chart_only_run", "chart_world_split", "series_label_overlap", "chart_edge_bleed", "media_density", "flat_lane", "island_pin_collision", "plot_height", "clip_frame", "axis_empty_band", "element_gap", "label_banned_terms", "badge_hold", "clip_date_mismatch", "inset_jump", "text_restates_narration", "scene_visual_void", "flight_unsourced", "template_label", "invest_notice", "badge_covered", "band_line_outside", "photo_subject_background", "photo_subject_unmatched", "label_under_media", "caption_overflow", "chart_overload", "chart_layers_min", "secondary_axis_single", "bars_from_zero", "estimate_actual_pair", "grid_text_cross", "bar_border", "element_hold", "panel_part_hold", "map_still", "media_overlap", "media_sentence_span", "map_opening", "map_cover_share", "credit_garbled", "map_event_covered", "spoken_number_visible", "sa_obligation", "structure_text_offscreen", "data_stage_bare_on_backdrop", "island_inner_pad", "lane_empty", "backdrop_subject", "island_text_contrast", "map_theme_legacy", "versus_layout_repeat", "area", "bars", "screen_wording", "symbol_media", "label_flicker")   # area·bars·screen_wording·symbol_media·label_flicker v7.4.0 중간선거 트랙 D-0290·D-0303·D-0309·D-0311(UF-164·171~175). media_sentence_span·map_opening·map_cover_share·credit_garbled v7.4.0 D-0470(UF-173·RIGHTS-AP-002), chart_overload…bar_border v7.4.0 D-0339(UF-151·152·154·155·202, T3), element_gap·label_banned_terms·badge_hold v7.4.0 UF-160~162, cutaway_churn v7.4.0 D-0229 §2.3, island_label_clip v5.2.0 D-0133 §2, backdrop_main_missing v5.2.0 D-0129 §B, island_overlap v5.1.0 D-0126 Q3, geo_mismatch v4.10.0 D-0116, timeline_rescale v5.1.0 D-0121 §A, backdrop_* v5.1.0 D-0123
WARN = ("shots", "media_beats", "media_upscaled", "endcard_roll", "geo_unsourced",   # endcard_roll v4.7.0 D-0106, geo_unsourced D-0107
        "static_window", "stage_choice", "card_island", "island_label_overlap", "cascade_label_hidden",
        "map_contrast_shape", "battle_geo", "portrait_unused", "ratio_graphic", "inset_overlap", "tempo_density", "article_press_missing", "badge_orphan", "inset_side_change", "series_date_convention", "photo_age", "narration_clarity_note", "sentence_still", "area_dense", "bars_no_camera", "admin1_label_missing", "label_churn", "bgm_highlight")   # area_dense·bars_no_camera·admin1_label_missing·label_churn v7.4.0 중간선거 트랙 D-0290·D-0303·D-0309·D-0311. sentence_still v7.4.0 UF-400   # ratio_graphic v7.4.0 D-0229 §2.6   # v5.21.14 D-0195·D-0199. map_contrast_shape v5.18.0 D-0161 §4   # static_window v4.11.0 D-0118, stage_choice v5.1.0 D-0123, card_island v5.2.0 D-0129 §C, island_label_overlap D-0133 §3


def missing_fonts() -> list[str]:
    """`FONT` 표의 패밀리 중 fontconfig 가 그 이름으로 찾지 못하는(대체 글꼴로 넘어가는) 것. 없으면 `fetch_data fonts`."""
    return [fam for fam, _ in FONT.values() if not family_found(fam)]


@lru_cache(maxsize=None)
def _cmap(family: str) -> frozenset[int]:
    from fontTools.ttLib import TTFont  # noqa: PLC0415

    require_family(family)   # 조용한 대체 금지(P6) — 대체 글꼴 cmap 으로 검사하면 전부 '글리프 없음'
    path = fc_match(family)[1]
    f = TTFont(path, fontNumber=0, lazy=True)
    return frozenset(f.getBestCmap() or {})


def _strings(v: object) -> list[str]:
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return [s for k, x in v.items() if k not in ("type", "kind", "mid", "pid", "flag", "img", "accent", "col", "side",
                                                     "style", "group", "id", "src_id", "dst", "src", "at", "place") for s in _strings(x)]
    if isinstance(v, (list, tuple)):
        return [s for x in v for s in _strings(x)]
    return []


MEDIA_TEXT_FIELDS = ("headline", "headline_original", "sub", "caption", "file_note")   # 레지스트리에서 화면에 그리는 문자열(기사 카드·사진 캡션)


def event_strings(P, e: dict) -> list[str]:  # noqa: ANN001, N803
    """이벤트가 화면에 그리는 문자열 — 이벤트 필드 + 미디어 레지스트리 문자열(mid·press). v7.4.0 RENDER-AP-033:
    기사 카드 번역 줄(headline)의 '與' 가 이벤트 필드에 없어 글리프 검사·전수 검사(glyph_sweep)를 비켜 갔다(예산안 완성본 345초 두부)."""
    out = _strings(e)
    assets = getattr(getattr(P, "R", None), "assets", None)
    reg = getattr(assets, "media_assets", None) or {}
    for key in ("mid", "press"):
        a = reg.get(e.get(key)) if e.get(key) else None
        if a is not None:
            out += [v for f in MEDIA_TEXT_FIELDS if isinstance(v := getattr(a, f, None), str) and v]
    return out


def check_glyphs(P) -> list[str]:  # noqa: ANN001, N803
    have = frozenset().union(*(_cmap(fam) for fam, _ in FONT.values()))
    texts: list[str] = [s.text for s in P.plan.sentences] + [P.plan.title, P.plan.subtitle, P.plan.date]
    from engine.fullcards import last_notice, title_subtitle  # noqa: PLC0415

    texts += [title_subtitle(P.R, P.plan)]   # v7.4.0 — 템플릿 표시·투자 고지 줄도 글꼴에 있어야 한다
    if hasattr(P.R, "cache") and hasattr(P.R, "tb"):   # 렌더 문맥(R.cache·R.tb.order)이 있을 때만 — 검사 단독 문맥(시험)은 고지 줄 없음
        texts.append(last_notice(P.R) or "")
    for e in P.events:
        texts += event_strings(P, e)   # v7.4.0 RENDER-AP-033 — 레지스트리 문자열 포함
    miss: dict[str, str] = {}
    for s in texts:
        for ch in s:
            if not ch.isspace() and ord(ch) not in have and ch not in miss:
                miss[ch] = s[:40]
    out = [f"글리프 없음 {ch!r} U+{ord(ch):04X} — {ctx}" for ch, ctx in miss.items()]
    seen: set[tuple[str, str]] = set()
    for lab, name, ch, ctx in (getattr(getattr(P, "R", None), "cache", None) or {}).get("glyph_miss", []):   # v4.4.0 — 프리뷰 컷에서 그 글꼴에 없는 글자(실제 그린 글꼴 기준)
        if (name, ch) not in seen:
            seen.add((name, ch))
            out.append(f"글리프 없음(글꼴 {name}) {ch!r} U+{ord(ch):04X} — {lab} {ctx!r}")
    return out


def _covered(P, t: float) -> bool:  # noqa: ANN001, N803
    """지도가 가려진 순간 — 전면 카드(타이틀·엔딩)·패널·암전. 이때 지도 요소 위치는 화면에 보이지 않는다."""
    if P.R.tb.in_fullcard(t):
        return True
    return any(e["type"] in ("panel", "dip") and e["t0"] <= t <= e["t1"] for e in P.events)


CASCADE_STEP_SEC = 0.1   # 겹침 카드 샘플 간격(물러남 0.5·밀기 0.6초를 놓치지 않게)


def check_cascade(P) -> list[str]:  # noqa: ANN001, N803
    """v5.2.0 겹침 카드(cascade, 사용자 재구성 2026-10-01, v5.3.0 D-0139 채택) — 전체 폭 ≤ width_cap, 뒤 카드 ≤ max_back,
    모서리 날짜 상자와 교차 0, 글자 넘침 0, **문장 지명**(지금 보이는 마커·at_place·경로·봉쇄선 이름표)이 카드 밑에 깔리는 순간 0(hard, D-0137 §2).
    배경 지명(gazetteer)이 회피로 안 그려지거나 해역 이름이 깔리는 것은 warning(`check_cascade_label_hidden`). 문제마다 처음 시각 한 줄."""
    from engine.cascade import back_count, cascade_boxes, cascade_width, check_text  # noqa: PLC0415
    from engine.hud import date_box  # noqa: PLC0415
    from engine.style import CASCADE  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    db = date_box()
    for e in P.events:
        if e["type"] != "cascade":
            continue
        out += check_text(ctx, e)
        seen: set[str] = set()
        t = e["t0"]
        while t <= e["t1"]:
            boxes = cascade_boxes(t, e)
            w = cascade_width(t, e)
            if w > CASCADE.width_cap and "w" not in seen:
                seen.add("w")
                out.append(f"[cascade-width] t={t:.2f} 겹침 카드 폭 {w:.0f}px > width_cap {CASCADE.width_cap:.0f}")
            c = back_count(t, e)
            if c > CASCADE.max_back and "c" not in seen:
                seen.add("c")
                out.append(f"[cascade-back] t={t:.2f} 뒤 카드 {c}개 > max_back {CASCADE.max_back}")
            if any(_box_hit(b, db) for b in boxes) and "d" not in seen:
                seen.add("d")
                out.append(f"[cascade-date] t={t:.2f} 겹침 카드가 모서리 날짜 상자와 겹침")
            t += CASCADE_STEP_SEC
    return out + cascade_label_report(P)["under"]


SUB_STEP_SEC = 0.25   # 자막 겹침 표본 간격
SUB_TOL_PX = 2.0      # 자막 겹침 허용 — 경계 접촉(≤ 2px)은 겹침이 아니다(글자 상자는 근사, offscreen 의 SHADOW_PX 와 같은 취지)


def _overlap_px(a: tuple, b: tuple) -> float:
    return min(min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]))


def check_subtitle_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """v5.3.1(사용자 지적 2026-10-02 — 인물 뱃지 이름·국적이 두 줄 자막과 겹침, hormuz-talks v11 에서도 손으로만 고침) —
    뱃지(원·이름표·역할)·마커(점·라벨·부제)·인용(quote) 상자가 **그 순간 실제 자막 글자 상자**(줄 수·폭 그대로)와 교차하면 hard.
    이벤트마다 첫 시각 한 줄. 지도가 가려진 순간은 뱃지·마커를 보지 않는다(place_over 와 같은 규칙)."""
    from engine.subtitles import subtitle_boxes  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    for e in P.events:
        if e["type"] not in ("badge", "marker", "quote"):
            continue
        t = e["t0"] + 0.3
        while t < e["t1"] - 0.3:
            subs = subtitle_boxes(ctx, P.R.tb, t)
            if subs:
                if e["type"] == "quote":
                    from engine.quote import quote_box  # noqa: PLC0415

                    b = quote_box(ctx, e)
                else:
                    r = place_over(P, ctx, e, t)
                    b = r[1] if r is not None else None
                if b is not None and any(_overlap_px(b, s) > SUB_TOL_PX for s in subs):
                    who = e.get("label") or e.get("speaker") or e.get("pid") or e.get("flag")
                    out.append(f"[subtitle-overlap] {e['type']} {who!r} t={t:.2f} 상자 {tuple(round(v) for v in b)} 가 자막 글자와 겹침 — 자리(place·side·lon/lat)를 옮긴다")
                    break
            t += SUB_STEP_SEC
    return out


def route_frame_report(P) -> list[tuple[str, float, float]]:  # noqa: ANN001, N803
    """경로(route)마다 다 그려진 뒤 보이는 동안 '화면 밖 곡선 비율'의 최댓값 → [(label, 시각, 비율)]."""
    from engine.layers.routes import catmull  # noqa: PLC0415

    out: list[tuple[str, float, float]] = []
    for e in P.events:
        if e["type"] != "route":
            continue
        t, worst, wt = e["t0"] + max(e.get("grow") or 0.0, 0.0) + 0.3, 0.0, 0.0
        while t <= e["t1"] - 0.3:
            if not _covered(P, t):
                v = _layer_view(P, t)
                S_ = v.to_screen_arr(e.get("curve") if "curve" in e else catmull(e["world_pts"], 12))  # noqa: N806
                xs, ys = S_[:, 0], S_[:, 1]
                frac = float(((xs < 0) | (xs > W_OUT) | (ys < 0) | (ys > H_OUT)).mean())
                if frac > worst:
                    worst, wt = frac, t
            t += 0.5
        out.append((e.get("label") or e.get("path") or "route", wt, worst))
    return out


def check_route_frame(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 RENDER-AP-012(사용자 지적 2026-10-04 — 철도 훈련 장면의 철도 구간이 프레임 밖) — 경로 곡선의
    `rules panels... route_frame.max_out` 넘는 비율이 화면 밖이면 hard."""
    mx = R_.route_frame.max_out
    return [f"[route-frame] 경로 {nm!r} t={t:.2f} 곡선 {f:.0%} 가 화면 밖(허용 {mx:.0%}) — 카메라가 경로를 담게 하거나 경로를 문장 지역으로 줄인다"
            for nm, t, f in route_frame_report(P) if f > mx]


def check_panel_overflow(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 RENDER-AP-013 — 연도 카드(precedent) 글자가 카드 폭을 넘으면 hard(렌더 전에). 주석(footnote)은 폭·근거 claim·자막 겹침까지.
    v7.4.0 UF-913 — skin 무대의 versus 배치 셋(axis·sheets·piles)도 렌더 전에 잰다(항목 수·줄 수·폭·세로 맞춤)."""
    from engine import skin  # noqa: PLC0415
    from engine.panels.precedent import overflow  # noqa: PLC0415

    import json  # noqa: PLC0415

    from engine.panels.precedent import footnote_box  # noqa: PLC0415
    from engine.subtitles import subtitle_boxes  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    cp = P.root / "intake" / "claims.json"
    claims = {c["claim_id"] for c in json.loads(cp.read_text(encoding="utf-8"))["claims"]} if cp.exists() else set()
    for e in P.events:
        if e["type"] == "panel" and e.get("kind") == "versus" and skin.active():   # v7.4.0 UF-913 — 배치 셋(axis·sheets·piles)의 항목 수·줄 수·폭 넘침을 렌더 전에
            from engine.panels import versus as versus_panel, versus_layouts  # noqa: PLC0415

            out += versus_layouts.overflow(e, versus_panel.layout(e))
            continue
        if e["type"] != "panel" or e.get("kind") != "precedent":
            continue
        out += overflow(ctx, e)
        fn = e.get("footnote")
        if not fn:
            continue
        miss = [c for c in fn["sources"] if c not in claims]   # v5.6.0 — 주석도 출처 없는 문구 금지(C0)
        if miss:
            out.append(f"[panel-footnote] precedent 주석 근거 claim 없음: {', '.join(miss)}")
        fb = footnote_box(e)
        t = max(fn["t0"], e["t0"])
        while t < e["t1"]:   # 주석이 보이는 동안 실제 자막 글자 상자와 겹치면 오류(사용자 조건 "자막을 가리지 않는 선")
            hit = next((b for b in subtitle_boxes(ctx, P.R.tb, t) if _overlap_px(fb, b) > 0), None)
            if hit:
                out.append(f"[panel-footnote] precedent 주석이 자막과 겹침 t={t:.2f} 주석 {tuple(round(v) for v in fb)} 자막 {tuple(round(v) for v in hit)}")
                break
            t += 0.25
    return out


@lru_cache(maxsize=1)
def _land_polygons() -> dict:
    """국가 코드 → shapely 지오메트리(저장소 막지도 자료 110m, 콘티 판과 같은 자료)."""
    from shapely.geometry import MultiPolygon, Polygon  # noqa: PLC0415

    from geo.country_polygons import load_country_polygons  # noqa: PLC0415

    return {k: MultiPolygon([Polygon(q[0], q[1:]) for q in v]).buffer(0) for k, v in load_country_polygons(False).items()}


def _map_main(P) -> bool:  # noqa: ANN001, N803
    from engine.stage import MercatorStage  # noqa: PLC0415

    return isinstance(P.R.stage, MercatorStage)


def _map_shown(P) -> bool:  # noqa: ANN001, N803
    """지도 층을 그리는 무대가 지도(mercator)인가 — 주 무대든 전환 영상의 보조 렌더 무대든(v7.4.0 R9). 한 무대 영상 = _map_main."""
    from engine.stage import MercatorStage  # noqa: PLC0415

    return isinstance(layer_stage(P)[0], MercatorStage) if is_switching(P) else _map_main(P)


def _map_hidden(P, t: float) -> bool:  # noqa: ANN001, N803
    """전환 영상에서 시각 t 에 지도 층 무대가 렌더 무대가 아닌가(다른 무대가 화면 — 지도 카메라는 멈춰 있다, v7.4.0 R9). 한 무대 영상 = 늘 False."""
    return is_switching(P) and stage_name_at(P, t) != layer_stage_name(P)


def _layer_view(P, t: float) -> View:  # noqa: ANN001, N803
    """지도 층 이벤트의 시각 t View — 지도 층을 그리는 무대(engine.stage_spans.layer_stage)와 그 카메라. 한 무대 영상 = 주 무대·P.cams.
    지도 이벤트는 지도 구간 안에만 있다(project.bind_event_stages 가 강제)."""
    st, cams = layer_stage(P)
    return View(st, cams[frame_index(P, t)])


def _rendered_view(P, t: float) -> View:  # noqa: ANN001, N803
    """시각 t 에 화면에 그려진 무대의 View — render_frame 과 같은 무대 선택(engine.stage_spans.stage_name_at)."""
    st, cams = stage_cams(P, stage_name_at(P, t))
    return View(st, cams[frame_index(P, t)])


def _layer_frame(P, i: int) -> View:  # noqa: ANN001, N803
    """지도 층 무대의 프레임 i View(_layer_view 의 프레임 번호판)."""
    st, cams = layer_stage(P)
    return View(st, cams[i])


def check_flag_territory(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 사용자 지적(2026-10-05 "첫 화면에 리투아니아 지역에 러시아 국기 뱃지가 있어 헷갈린다", RENDER-AP-014) —
    국기 뱃지(kind flag) 가운데가 **다른 나라 땅** 위면 hard. 바다·자기 나라 땅(역외 영토 포함)·지도 밖은 된다."""
    if not _map_shown(P):
        return []
    from shapely.geometry import Point  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    land = _land_polygons()
    out: list[str] = []
    for e in P.events:
        if e["type"] != "badge" or e.get("kind") != "flag" or e.get("over_panel") or not e.get("flag"):
            continue
        t = e["t0"] + 0.5 * (e["t1"] - e["t0"])
        r = place_over(P, ctx, e, t)
        if r is None:
            continue
        b = r[1]
        v = _layer_view(P, t)
        wx, wy = v.to_world((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        ll = layer_stage(P)[0].from_world(wx, wy)   # 좌표 변환은 무대에만(15 P1 — 무대 격리)
        pt = Point(ll["lon"], ll["lat"])
        on = next((k for k, g in land.items() if g.contains(pt)), None)
        if on and on != e["flag"].upper():
            out.append(f"[flag-territory] 국기 뱃지 {e.get('label')!r}({e['flag'].upper()}) t={t:.1f} 가 {on} 땅 위 — 자기 나라 땅·바다·화면 가장자리로 옮긴다")
    return out


def check_badge_over_panel(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 사용자 지적(2026-10-05 "자파드 2025 두 주장 화면에서 인물 뱃지가 한 구역에 계속 떠 누구 의견인지 헷갈리고 글씨를 가린다",
    RENDER-AP-015) — 양측 비교(versus) 패널이 떠 있는 동안 뱃지가 있으면 hard. 발언자는 기둥 제목이 밝힌다(같은 무게, G4)."""
    out: list[str] = []
    vs = [e for e in P.events if e["type"] == "panel" and e.get("kind") == "versus"]
    for b in (e for e in P.events if e["type"] == "badge"):
        for p in vs:
            if min(b["t1"], p["t1"]) - max(b["t0"], p["t0"]) > 0.3:
                out.append(f"[badge-over-panel] 뱃지 {b.get('label') or b.get('pid')!r} t={max(b['t0'], p['t0']):.1f} — 양측 비교 패널 {p.get('title')!r} 위. "
                           "발언자는 기둥 제목이 밝힌다 — 뱃지는 패널 앞 문장에서 끝낸다")
    return out


def check_opening_establish(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 사용자 요청(2026-10-05 "지리를 잘 모르는 사람은 위치를 인지하기 어렵다 — 전체 지도에서 천천히 들어가는 오프닝", RENDER-AP-016) —
    지도 주 무대 영상의 첫 카메라는 넓게(rules opening.min_w 이상) 시작해, opening.max_sec 안에 opening.min_zoom 배 이상
    opening.min_move_sec 이상 걸려 천천히 들어가야 한다. 연출 opening_exempt(사유)가 있으면 건너뛴다."""
    if not _map_main(P) or not P.keys or P.R.cache.get("opening_exempt"):
        return []
    op = R_.opening
    k0 = P.keys[0]
    if k0.w < op.min_w:
        return [f"[opening-establish] 첫 화면 폭 {k0.w:.1f}° < {op.min_w}° — 넓은 지도(나라·지역이 보이는 폭)에서 시작해 대상 지역으로 들어간다"]
    for a, b in zip(P.keys, P.keys[1:]):
        if b.t > op.max_sec:
            break
        if b.w <= k0.w / op.min_zoom:
            # v6.0.2 D-0216 — 이동 길이 = 그 키의 dur(이동 키 t 는 시작 시각). 옛 식 b.t − a.t 는 앞 키부터 이동 시작까지의 머무름을 쟀다
            took = b.dur if b.mode == "move" else 0.0
            if took < op.min_move_sec:
                return [f"[opening-establish] 들어가는 이동 {took:.1f}초 < {op.min_move_sec}초 — 천천히 들어간다"]
            return []
    return [f"[opening-establish] {op.max_sec}초 안에 {op.min_zoom}배 이상 들어가지 않는다(첫 폭 {k0.w:.1f}°) — 전체 지도에서 대상 지역으로 들어가는 오프닝"]


def check_weapon_photo(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 사용자 요청(2026-10-05 "무기체계가 나올 때는 웬만하면 실사 이미지", RENDER-AP-017) — 문장에 무기체계 이름(rules weapon_photo.terms)이
    나오는데 그 문장 동안 사진·영상·컷아웃이 없으면 warning(권리 있는 실사가 없을 수 있어 경고 — 사람이 판단)."""
    media = [e for e in P.events if e["type"] in ("photo", "clip", "cutout")]
    out: list[str] = []
    for sid, s in P.R.tb.sent.items():
        hit = next((w for w in R_.weapon_photo.terms if w in s.text), None)
        if hit and not any(m["t0"] < s.t1 and s.t0 < m["t1"] for m in media):
            out.append(f"[weapon-photo] {sid} '{hit}' — 무기체계 실사 사진(권리 기록된 자료사진)이 없다")
    return out


def check_timeline_span(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0 RENDER-AP-011 — timeline 패널(월 눈금 축) 기간이 rules panels.timeline.max_span_months 를 넘으면 hard."""
    from datetime import date  # noqa: PLC0415

    mx = R_.panels.timeline.max_span_months
    out: list[str] = []
    for e in P.events:
        if e["type"] == "panel" and e.get("kind") == "timeline":
            d0, d1 = (date.fromisoformat(str(e[k])[:10]) for k in ("start", "end"))
            months = (d1.year - d0.year) * 12 + d1.month - d0.month + 1
            if months > mx:
                out.append(f"[timeline-span] '{e.get('title')}' {e['start']}~{e['end']} = {months}개월 > {mx} — 월 눈금 축이 뭉개진다. 연도 단위 경과는 precedent(연도 카드)로")
    return out


COLLIDE_STEP_SEC = 0.5   # v5.6.0 지도 글자 겹침 표본 간격


def _text_part(e: dict, box: tuple) -> tuple:
    """marker_box 에서 점·맥동 고리(점 ±14·16px)를 뺀 글자 영역. 마커가 아니면 그대로."""
    if e["type"] != "marker":
        return box
    x0, y0, x1, y1 = box
    side = e.get("side") or "right"
    if side == "right":
        return (x0 + 22, y0, x1, y1)
    if side == "left":
        return (x0, y0, x1 - 22, y1)
    if side == "top":
        return (x0, y0, x1, y1 - 24)
    return (x0, y0 + 24, x1, y1)


def label_block_hits(names: list[tuple[str, tuple, int]], blocks: list[tuple]) -> list[tuple[str, str]]:
    """전술 화면 글자 겹침 판정(v7.4.0 D-0627, UF-257) — names = (이름, 글자 상자, 자기 부대 번호), blocks = 부대마다 블록 상자.
    이름끼리 SUB_TOL_PX 넘게 교차하거나, 이름이 다른 부대 블록 위에 놓이면 (a, b) 쌍. 본편 terrain3d·스케치 공용."""
    out = []
    for i, (na, ba, ja) in enumerate(names):
        for nb, bb, _ in names[i + 1:]:
            if _overlap_px(ba, bb) > SUB_TOL_PX:
                out.append((na, nb))
        for m, blk in enumerate(blocks):
            if m != ja and _overlap_px(ba, blk) > SUB_TOL_PX:
                out.append((na, f"블록#{m}"))
    return out


def terrain3d_label_collisions(P) -> list[str]:  # noqa: ANN001, N803
    """terrain3d 구간 — 실제로 그리는 부대 이름 자리(layout_labels)와 블록 상자(labels.json block)로 label_block_hits. 쌍마다 첫 시각 한 줄."""
    from engine.layers.terrain3d import block_box, layout_labels, load_segments, seam_alpha  # noqa: PLC0415

    if not _t3_segs(P):
        return []
    segs = P.R.cache.get("terrain3d_frames")
    if segs is None:
        segs = P.R.cache["terrain3d_frames"] = load_segments(P)
    seen: set[tuple[str, str]] = set()
    out = []
    for s in segs:
        t = s.t_in
        while t < s.t_out:
            i = min(s.i1 - 1, int(t * FPS))
            if seam_alpha(s, t) >= 0.5 and not _covered(P, t):
                recs = s.labels[i - s.i0]
                units = [r for r in recs if r["k"] == "unit" and not r.get("behind")]
                placed, _ = layout_labels(P, recs)
                names = [(p.text, p.box, units.index(p.rec)) for p in placed]
                blocks = [block_box(P, r) or (0.0, 0.0, 0.0, 0.0) for r in units]
                for a, b in label_block_hits(names, blocks):
                    if (a, b) not in seen:
                        seen.add((a, b))
                        out.append(f"[label-collision] terrain3d {a!r} ↔ {b!r} t={t:.2f} — 진형 화면 이름끼리 또는 이름이 다른 블록 위(UF-257). "
                                   "rules stage_terrain3d.label_gap_px·forces short 이름·카메라 폭을 본다")
            t += COLLIDE_STEP_SEC
    return out


def check_label_collision(P) -> list[str]:  # noqa: ANN001, N803
    """v5.6.0(사용자 지적 2026-10-04 — 수바우키 장면 지명 글자가 서로 겹침, 나토 휘장이 발트해 마커의 날짜를 가림, RENDER-AP-009) —
    같은 순간 보이는 지도 뱃지·마커(점·라벨·부제)·경로/봉쇄선 이름표(RENDER-AP-012) 상자끼리 SUB_TOL_PX 넘게 교차하면 hard. 쌍마다 첫 시각 한 줄."""
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    evs = [e for e in P.events if e["type"] in ("badge", "marker") and not e.get("over_panel") and not own_pin_label(e)]   # 아일랜드 핀 = island label_check
    seen: set[tuple[int, int]] = set()
    out: list[str] = []
    lo = min((e["t0"] for e in evs), default=0.0)
    hi = max((e["t1"] for e in evs), default=0.0)
    t = lo
    while t < hi:
        live = []
        for k, e in enumerate(evs):
            if e["t0"] + 0.3 <= t <= e["t1"] - 0.3:
                r = place_over(P, ctx, e, t)
                if r is not None:
                    live.append((k, e, r[1]))
        if live and not _covered(P, t):   # v5.6.0 RENDER-AP-012 — 경로·봉쇄선 이름표도 같은 순간의 뱃지·마커와 대조
            v = _layer_view(P, t)
            for nm, lb in _place_label_boxes(ctx, P, v, t):
                rk = ("line", nm)
                if not any(e["type"] == "marker" and e.get("label") == nm for _, e, _ in live):
                    live.append((rk, {"type": "route/barrier", "label": nm}, lb))
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                (ka, ea, ba), (kb, eb, bb) = live[i], live[j]
                if "route/barrier" in (ea["type"], eb["type"]):   # 이름표 ↔ 마커는 마커 글자 영역만(점·맥동 고리는 선 위에 있는 게 정상)
                    ba, bb = _text_part(ea, ba), _text_part(eb, bb)
                if (ka, kb) not in seen and _overlap_px(ba, bb) > SUB_TOL_PX:
                    seen.add((ka, kb))
                    na = ea.get("label") or ea.get("pid") or ea.get("img")
                    nb = eb.get("label") or eb.get("pid") or eb.get("img")
                    out.append(f"[label-collision] {ea['type']} {na!r} ↔ {eb['type']} {nb!r} t={t:.2f} — 지도 글자·뱃지가 겹침. side·place·sub 길이를 바꾸거나 한쪽을 먼저 끝낸다")
        t += COLLIDE_STEP_SEC
    return out + terrain3d_label_collisions(P)   # v7.4.0 D-0627(UF-257) — terrain3d 구간 엔진 라벨도 같은 검사


def check_cascade_label_hidden(P) -> list[str]:  # noqa: ANN001, N803
    """v5.3.0 D-0139 §3(D-0137 §2) — 문장과 무관한 배경 지명(gazetteer)이 겹침 카드 회피로 안 그려지거나 카드 밑에 깔림 — warning.
    provenance cascade.hidden_labels[] 와 같은 값."""
    return cascade_label_report(P)["hidden"]


def _place_label_boxes(ctx: cairo.Context, P, v: View, t: float) -> list[tuple[str, tuple]]:  # noqa: ANN001, N803
    """지금 보이는 문장 지명 상자 — 마커(at_place 포함) 점·라벨, 항로 이름표, 봉쇄선 이름표. 렌더러와 같은 자리·같은 등장 조건."""
    from engine.layers.markers import marker_box  # noqa: PLC0415
    from engine.layers.routes import RL, catmull  # noqa: PLC0415
    from engine.timebase import ease_io, ease_out, window  # noqa: PLC0415
    from engine.typography import tw  # noqa: PLC0415

    out: list[tuple[str, tuple]] = []
    for e in P.events:
        if e["type"] not in ("marker", "route", "barrier") or not e.get("label") or not e["t0"] <= t <= e["t1"] or own_pin_label(e):
            continue   # 아일랜드 안 핀은 주 무대 지명과 겹침을 따지지 않는다(아일랜드 라벨은 island label_check)
        if e["type"] == "marker":
            if window(t, e["t0"], e["t1"], *ELEM["marker"]) <= 0.01 or t - e["t0"] < 0.2:   # 라벨은 0.2초 뒤부터(draw_marker). v7.4.0 UF-159 — 렌더와 같은 키
                continue
            x, y = v.to_screen(*e["world"])
            if -80 <= x <= W_OUT + 80 and -40 <= y <= H_OUT + 40:
                out.append((e["label"], marker_box(ctx, e, x, y)))
        elif e["type"] == "route":
            continue   # v5.21.11 — 경로 이름표는 렌더와 같은 자리 고르기(route_label_layout)로 아래에서 한꺼번에
        else:
            if ease_out((t - e["t0"]) / 0.8) <= 0.95:
                continue
            x0, y0 = v.to_screen(*e["world_p0"])
            x1, y1 = v.to_screen(*e["world_p1"])
            xr, yb = (x0 + x1) / 2 - 12, (y0 + y1) / 2 + 4
            w = tw(ctx, e["label"], RL.barrier_size, "sansb")
            out.append((e["label"], (xr - w, yb - RL.barrier_size, xr, yb + RL.barrier_size * 0.3)))
    out += [(e["label"], placed[2]) for e, placed, _ in route_label_layout(P, ctx, v, t)]
    return out


def _label_reserved(P, ctx: cairo.Context, v: View, act: list[dict], t: float) -> list:  # noqa: ANN001, N803
    """렌더 R.reserved 와 같은 예약 상자 — 뱃지(place_over)·마커 라벨·겹침 카드."""
    from engine.cascade import cascade_boxes  # noqa: PLC0415
    from engine.layers.markers import marker_box  # noqa: PLC0415

    reserved: list = []
    for e in act:
        if e["type"] == "badge" and not e.get("over_panel") and not e.get("in_island") and (r := place_over(P, ctx, e, t)) is not None:
            reserved.append(r[1])
        elif e["type"] == "marker" and not own_pin_label(e) and e["t0"] <= t <= e["t1"]:
            x, y = v.to_screen(*e["world"])
            reserved.append(marker_box(ctx, e, x, y))
        elif e["type"] == "cascade":
            reserved += cascade_boxes(t, e)
    return reserved


def _label_shown(e: dict, t: float) -> bool:
    """경로 이름표가 그려지는 조건(draw_route 와 같다) — 선이 다 자라고(≥0.99) 선이 보인다."""
    from engine.timebase import ease_io, window  # noqa: PLC0415

    return (e["t0"] <= t <= e["t1"] and (ease_io((t - e["t0"]) / e["grow"]) if e["grow"] > 0.05 else 1) >= 0.99
            and window(t, e["t0"], e["t1"], *ELEM["route"]) > 0.01)


def _capture_reserved(P, i: int) -> list:  # noqa: ANN001, N803
    """프레임 i 렌더의 예약 상자(뱃지·마커·겹침 카드) — render_frame 을 이름표 flush 에서 멈춰 R.reserved 를 그대로 받는다
    (검사 근사 아님, RENDER-AP-024). 배경은 그리지 않고 지도 글자 대비 기록도 끈다. 프레임마다 한 번(P.R.cache)."""
    memo = P.R.cache.setdefault("route_label_capture_memo", {})
    if i in memo:
        return memo[i]
    from engine import typography  # noqa: PLC0415
    from engine.layers.routes import LabelCapture  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    cap: dict = {}
    P.R.cache["route_label_capture"], clog, typography.CONTRAST_LOG = cap, typography.CONTRAST_LOG, None
    try:
        render_frame(P, i)
    except LabelCapture:
        pass
    finally:
        P.R.cache["route_label_capture"], typography.CONTRAST_LOG = None, clog
    memo[i] = cap.get("reserved", [])
    return memo[i]


def route_label_slots(P) -> dict[int, int]:  # noqa: ANN001, N803
    """v5.22.7 D209·D210 — 경로 이름표마다 고정 후보 번호 {id(이벤트): k}. 렌더(flush_route_labels)·검사 공용, 결정적.
    이름표 수명(글자 불투명도 > 0.01 인 프레임 격자) 전체를 qa_checks.label_slot_sample_sec 간격으로 훑어, 모든 표본에서
    선·예약 상자·마커 글자·해역 이름·자막·전경 층·먼저 자리 잡은 이름표와 안 겹치는 후보 중 앞 번호를 고른다.
    그런 후보가 없으면 겹치는 표본이 가장 적은 후보로 고정하고, 겹치는 구간은 그 자리에서 흐린다
    (P.R.cache["route_label_fades"] = {id: [(시작, 끝)]}, 렌더 slot_fade·검사가 같은 값)."""
    if "route_label_slots" in P.R.cache:
        return P.R.cache["route_label_slots"]
    import math  # noqa: PLC0415

    from engine.layers.routes import catmull, label_candidates, label_extent, label_obstacles, route_lines, slot_route_label  # noqa: PLC0415
    from engine.layers.routes import _bad, _box  # noqa: PLC0415
    from engine.timebase import smooth, window  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    routes = [e for e in P.events if e["type"] == "route" and e.get("label") and not e.get("in_island")]
    step = max(1, round(QA.label_slot_sample_sec * FPS))
    lives = []
    for n, e in enumerate(routes):
        fr = [i for i in range(max(0, math.floor(e["t0"] * FPS)), min(P.n_frames - 1, math.ceil(e["t1"] * FPS)) + 1)
              if _label_shown(e, i / FPS) and window(i / FPS, e["t0"], e["t1"], *ELEM["route"]) * smooth((i / FPS - e["t0"] - e["grow"]) / MOTION["route_label_in_sec"]) > 0.01]
        if fr:
            lives.append((fr[0], n, e, sorted(set(fr[::step]) | {fr[-1]})))
    slots: dict[int, int] = {}
    fades: dict[int, list[tuple[float, float]]] = {}
    P.R.cache["route_label_slots"] = slots   # render_frame(붙잡기)이 다시 부르지 않게 먼저 둔다
    P.R.cache["route_label_fades"] = fades
    half = step / FPS
    for _, _, e, samples in sorted(lives, key=lambda a: (a[0], a[1])):
        _, W = label_extent(ctx, layer_stage(P)[0], e["label"])  # noqa: N806
        bad_at: list[list[bool]] = []
        for i in samples:
            t = i / FPS
            v = _layer_frame(P, i)
            act = [x for x in P.events if x["t0"] - 0.05 <= t <= x["t1"] + 0.05]
            obstacles = label_obstacles(ctx, v, act, t, _capture_reserved(P, i), P.R.tb)
            lines = route_lines(v, act, t)
            for o in routes:   # 먼저 자리 잡은 이름표(지금 보이는 것)
                if id(o) in slots and _label_shown(o, t):
                    So = v.to_screen_arr(o["curve"] if "curve" in o else catmull(o["world_pts"], 12))  # noqa: N806
                    obstacles.append(slot_route_label(ctx, v.stage, o["label"], So, slots[id(o)], [], [])[2])
            S_ = v.to_screen_arr(e["curve"] if "curve" in e else catmull(e["world_pts"], 12))  # noqa: N806
            bad_at.append([_bad(_box(cx, by, W), obstacles, lines) > 0 for cx, by in label_candidates(S_, W)])
        n_bad = [sum(row[k] for row in bad_at) for k in range(len(bad_at[0]))]
        k = min(range(len(n_bad)), key=lambda q: (n_bad[q], q))
        slots[id(e)] = k
        spans: list[tuple[float, float]] = []
        for i, row in zip(samples, bad_at):
            if row[k]:
                t = i / FPS
                if spans and t - half <= spans[-1][1] + 1e-9:
                    spans[-1] = (spans[-1][0], t + half)
                else:
                    spans.append((t - half, t + half))
        if spans:
            fades[id(e)] = spans
    return slots


def route_label_layout(P, ctx: cairo.Context, v: View, t: float) -> list[tuple[dict, tuple, list]]:  # noqa: ANN001, N803
    """시각 t 에 보이는 경로 이름표 자리 — 렌더 flush_route_labels 와 같은 고정 후보(route_label_slots, v5.22.7 D209).
    통과 = 지금 경로 선·예약 상자·마커 글자·해역 이름·자막·다른 이름표와 안 겹침(전경 층은 흐림으로 처리 — 제외).
    → [(이벤트, (x, y, 상자, 통과), 그 순간 경로 선들)]"""
    from engine.layers.routes import catmull, label_obstacles, route_lines, slot_route_label  # noqa: PLC0415

    act = [e for e in P.events if e["t0"] - 0.05 <= t <= e["t1"] + 0.05]
    labs = [e for e in act if e["type"] == "route" and e.get("label") and not e.get("in_island") and _label_shown(e, t)]
    if not labs:
        return []
    slots = route_label_slots(P)
    obstacles = label_obstacles(ctx, v, act, t, _label_reserved(P, ctx, v, act, t), P.R.tb, foreground=False)
    lines = route_lines(v, act, t)
    out = []
    for e in labs:
        if id(e) not in slots:
            continue
        S_ = v.to_screen_arr(e["curve"] if "curve" in e else catmull(e["world_pts"], 12))  # noqa: N806
        placed = slot_route_label(ctx, v.stage, e["label"], S_, slots[id(e)], obstacles, lines)
        obstacles.append(placed[2])
        out.append((e, placed, lines))
    return out


def check_label_jump(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.7 D209 — 같은 경로 이름표가 보이는 중에 자리를 옮기면 hard(C0 "튀어 오르는 연출"과 같은 종류).
    렌더와 같은 자리(route_label_layout)를 프레임마다 재서, 이름표 상자 가운데 ↔ 가장 가까운 경로 점의 상대 위치가
    한 프레임 사이 qa_checks.label_jump_px 넘게 바뀌면 이름표마다 첫 시각 한 줄(카메라 컷 프레임은 제외)."""
    from engine.layers.routes import catmull  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    cuts = {math.ceil(k.t * FPS - 1e-9) for k in P.keys if k.mode == "cut"}
    prev: dict[int, tuple[int, np.ndarray]] = {}
    out: list[str] = []
    bad: set[int] = set()
    routes = [e for e in P.events if e["type"] == "route" and e.get("label") and not e.get("in_island")]
    if not routes:
        return out
    lo = max(0, int(min(e["t0"] for e in routes) * FPS))
    hi = min(P.n_frames - 1, int(max(e["t1"] for e in routes) * FPS) + 1)
    for i in range(lo, hi + 1):
        t = i / FPS
        if _covered(P, t):
            prev.clear()
            continue
        v = _layer_frame(P, i)
        for e, (_, _, b, _), _ in route_label_layout(P, ctx, v, t):
            S_ = v.to_screen_arr(e["curve"] if "curve" in e else catmull(e["world_pts"], 12))  # noqa: N806
            c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])
            off = c - S_[int(np.argmin(((S_ - c) ** 2).sum(axis=1)))]
            p = prev.get(id(e))
            if (p is not None and p[0] == i - 1 and i not in cuts and id(e) not in bad
                    and float(np.hypot(*(off - p[1]))) > QA.label_jump_px):
                bad.add(id(e))
                out.append(f"[label-jump] 경로 이름표 {e['label']!r} 가 보이는 중에 자리를 옮김 t={t:.2f} "
                           f"({float(np.hypot(*(off - p[1]))):.1f}px > {QA.label_jump_px}) — 이름표 자리는 나타날 때 정한 대로 고정(D209)")
            prev[id(e)] = (i, off)
    return out


def route_label_report(P) -> dict[str, list[str]]:  # noqa: ANN001, N803
    """v5.21.11 D-0191 §1-3·D-0192 — 표본 시각마다 경로 이름표 자리를 렌더와 같게 골라
    cross: 경로 선(자기·남의)이 이름표 글자 상자를 지나감 + 마커 라벨·부제 글자를 경로 선이 지나감,
    overlap: 이름표가 해역 이름·다른 이름표·뱃지·마커와 겹침(어느 후보로도 피하지 못함). 쌍마다 첫 시각 한 줄. 결과는 캐시."""
    if "route_label" in P.R.cache:
        return P.R.cache["route_label"]
    from engine.layers.markers import marker_text_boxes  # noqa: PLC0415
    from engine.layers.routes import RL, route_lines, segs_cross_box  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    rep: dict[str, list[str]] = {"cross": [], "overlap": []}
    seen: set = set()
    from engine.layers.routes import slot_fade  # noqa: PLC0415

    route_label_slots(P)
    fades = P.R.cache["route_label_fades"]
    routes = [e for e in P.events if e["type"] == "route" and not e.get("in_island")]
    lo = min((e["t0"] for e in routes), default=0.0)
    hi = max((e["t1"] for e in routes), default=0.0)
    t = lo
    while routes and t < hi:
        if not _covered(P, t):
            v = _layer_view(P, t)
            for e, (_, _, b, ok), lines in route_label_layout(P, ctx, v, t):
                if slot_fade(fades, e, t) < 0.5:   # v5.22.7 D210 — 수명 전체에 안 겹치는 자리가 없어 그 구간 흐림(겹침은 보이지 않는다)
                    continue
                if any(segs_cross_box(L_, b, RL.line_clear_px) for L_ in lines) and ("x", id(e)) not in seen:
                    seen.add(("x", id(e)))
                    rep["cross"].append(f"[route-label-cross] 경로 이름표 {e['label']!r} 를 경로 선이 지나감 t={t:.2f} — 어느 자리 후보로도 선을 피하지 못함. "
                                        "라벨을 줄이거나 경로·카메라 구도를 바꾼다")
                elif not ok and ("o", id(e)) not in seen:
                    seen.add(("o", id(e)))
                    rep["overlap"].append(f"[route-label-overlap] 경로 이름표 {e['label']!r} 가 지명·뱃지·마커·다른 이름표와 겹치거나 화면 밖 t={t:.2f} — "
                                          "라벨을 줄이거나 겹치는 요소의 시간·자리를 바꾼다")
            lines = route_lines(v, P.events, t)
            for e in P.events:
                if e["type"] != "marker" or own_pin_label(e) or not e.get("label") or e.get("route_cross_exempt") or not e["t0"] + 0.3 <= t <= e["t1"] - 0.3:
                    continue
                x, y = v.to_screen(*e["world"])
                if not (-80 <= x <= W_OUT + 80 and -40 <= y <= H_OUT + 40):
                    continue
                if any(segs_cross_box(L_, tb, 0.0) for L_ in lines for tb in marker_text_boxes(ctx, e, x, y)) and ("m", id(e)) not in seen:
                    seen.add(("m", id(e)))
                    rep["cross"].append(f"[route-label-cross] 마커 {e['label']!r} 라벨·부제 글자를 경로 선이 지나감 t={t:.2f} — 마커 side 를 바꾸거나 부제를 줄인다")
        t += COLLIDE_STEP_SEC
    P.R.cache["route_label"] = rep
    return rep


def cascade_label_report(P) -> dict:  # noqa: ANN001, N803
    """겹침 카드 ↔ 지명(v5.3.0 D-0139 §3, D-0137 §2) → {under: [hard 줄], hidden: [warning 줄], hidden_labels: [{name, kind, t}]}.
    - 문장 지명(지금 보이는 마커·at_place·경로·봉쇄선 이름표)이 카드 상자와 교차 → `[cascade-label-under]` hard.
    - 배경 지명(gazetteer 나라·도·도시)이 카드 회피로 안 그려짐, 해역 이름이 카드 밑에 깔림 → `[cascade-label-hidden]` warning.
      같은 이름의 마커가 보이면 그 이름은 마커 라벨이 보여 준다(마커 라벨이 깔리면 위 hard) — 지도 라벨은 이름으로 문장 지명을 가리지 않는다.
    렌더와 같은 `draw_labels`(카드 상자 회피 전/후)로 잰다. 지도가 가려진 순간(패널·전면 카드·암전)은 보지 않는다. P.R.cache 에 한 번만 잰다."""
    if P.R.cache.get("cascade_check") is not None:
        return P.R.cache["cascade_check"]
    from engine.cascade import cascade_boxes  # noqa: PLC0415
    from engine.style import CASCADE  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    under: list[str] = []
    hidden: list[str] = []
    names: dict[str, dict] = {}
    for e in P.events:
        if e["type"] != "cascade":
            continue
        seen: set[str] = set()
        t = e["t0"]
        while t <= e["t1"]:
            boxes = cascade_boxes(t, e)
            if boxes and not _covered(P, t):
                v = _layer_view(P, t)
                for nm, lb in _place_label_boxes(ctx, P, v, t):
                    if any(_box_hit(lb, b) for b in boxes) and f"p:{nm}" not in seen:
                        seen.add(f"p:{nm}")
                        under.append(f"[cascade-label-under] t={t:.2f} 문장 지명 {nm!r} 상자 {tuple(round(x) for x in lb)} 가 겹침 카드 밑에 깔림"
                                     " — 첫 숏 구도(camera lon·lat·w)나 마커 side 를 바꾼다")
                kept = layer_stage(P)[0].draw_labels(ctx, v, list(boxes), 0.0) or []   # 렌더와 같이 카드 상자를 회피한 뒤 그려지는 지명
                free = layer_stage(P)[0].draw_labels(ctx, v, [], 0.0) or []            # 카드가 없을 때 그려졌을 지명
                kept_names = {getattr(b, "name", None) for b in kept}
                gone = [(b, "깔림") for b in kept if any(_box_hit(b, c) for c in boxes)]
                gone += [(b, "회피") for b in free if getattr(b, "name", None) not in kept_names and any(_box_hit(b, c) for c in boxes)]
                for b, how in gone:
                    nm, kind = getattr(b, "name", "?"), getattr(b, "kind", "?")
                    if nm not in names:
                        names[nm] = {"name": nm, "kind": kind, "how": how, "t": round(t, 2)}
                        hidden.append(f"[cascade-label-hidden] t={t:.2f} 배경 지명 {nm!r}({kind}) 이 겹침 카드 때문에 안 보임({how})")
            t += CASCADE_STEP_SEC
    P.R.cache["cascade_check"] = {"under": under, "hidden": hidden, "hidden_labels": list(names.values())}
    return P.R.cache["cascade_check"]


def check_offscreen(P) -> list[str]:  # noqa: ANN001, N803
    """뱃지 상자(`badges.badge_box` — 원·그림자·인물 머리·이름표)와 지점 마커 상자(`markers.marker_box` — 점·라벨·부제,
    D-0049 쟁점 4)가 보이는 순간마다 화면 안. 그림자 여백만큼은 허용. 마커는 렌더러가 그리는 범위(화면 ±80·40px)만 본다."""
    out: list[str] = []
    for e, t, over, b in offscreen_hits(P):
        what = "마커" if e["type"] == "marker" else "뱃지"
        out.append(f"{what} {e.get('label') or e.get('pid') or e.get('flag')} t={t:.1f} 화면 밖 {over:.0f}px "
                   f"(상자 {[round(z) for z in b]})")
    return out


def check_endcard_roll(P) -> list[str]:  # noqa: ANN001, N803
    """엔딩 카드 롤(v4.7.0 back_and_forth D-0106 1-C) — 상한 안 롤은 warning(검수자가 보게). 같은 함수 `fullcards.endcard_roll`."""
    from engine.fullcards import credit_place, endcard_roll_note, notice_reserve, project_credit_sections  # noqa: PLC0415

    if P.R.credits is None or not any(c.kind == "end" for c in P.plan.cards):
        return []
    return endcard_roll_note(project_credit_sections(P.R), credit_place(P.R), notice_reserve(P.R))


def check_geo_unsourced(P) -> list[str]:  # noqa: ANN001, N803
    """지도 좌표 근거 미대조(v4.7.0 back_and_forth D-0107 D2(b)) — warning. 항목은 load_project 가 연출에서 모은 것(provenance 와 같은 값)."""
    out: list[str] = []
    for it in (P.R.cache.get("geo_check") or {}).get("unsourced") or []:
        where = it["lonlat"] if "lonlat" in it else f"{it['points']}점 {it['ends'][0]}→{it['ends'][1]}"
        out.append(f"[geo-unsourced] {it['kind']} {it['name']} {where} — 지명 사전에 없는 이름(또는 경로)이라 좌표를 대조하지 못함")
    return out


def check_geo_mismatch(P) -> list[str]:  # noqa: ANN001, N803
    """지명 사전 좌표 불일치(v4.10.0 back_and_forth D-0116 B-1) — hard. 항목은 load_project 가 `geo.gazetteer.check_doc` 로 모은 것."""
    return [f"[geo-mismatch] {it['kind']} {it['name']} {it['lonlat']} — 사전 {it['gazetteer']} 에서 {it['km']}km(허용 {it['tol_km']}km)"
            for it in (P.R.cache.get("geo_check") or {}).get("mismatch") or []]


def check_versus_layout_repeat(P) -> list[str]:  # noqa: ANN001, N803
    """[versus-layout-repeat] hard(v7.4.0 UF-913 — 사용자 "세가지 다 적용해. 뭐 하나만 정할 필요는 없잖아.", D929). skin 무대 영상의 versus 패널을
    시작 시각 순으로 놓고, 이웃한 둘이 같은 layout(없으면 rules skin.panel.versus.default)이면 실패 — 기본값만 반복해 한 모양으로 굳는 것을 막는다."""
    from engine import skin  # noqa: PLC0415
    from engine.panels.versus import layout  # noqa: PLC0415

    if not skin.active():
        return []
    vs = sorted((e for e in P.events if e["type"] == "panel" and e.get("kind") == "versus"), key=lambda e: e["t0"])
    return [f"[versus-layout-repeat] versus 패널 t0={a['t0']:.1f} 와 t0={b['t0']:.1f} 가 같은 배치 {layout(a)!r} — 이웃한 versus 는 다른 layout 을 쓴다"
            f"(axis·sheets·piles 가운데 장면에 맞는 것, rules direction_grammar)"
            for a, b in zip(vs, vs[1:]) if layout(a) == layout(b)]


def map_theme_legacy(mt: "dict | None", project_id: str) -> list[str]:
    """[map-theme-legacy] hard(v7.4.0 UF-903 ③ — 사용자 "이 테마로 할지 저 테마로 할지 고민 하지 말고"). mt = Direction.map_theme 기록
    (지도 무대 영상만, 아니면 None). direction 이 장르 기본값과 다른 테마를 고정했으면 실패 — rules qa_checks.map_theme_legacy_projects 만 통과."""
    if mt is None or not mt["declared"] or mt["effective"] == mt["genre_default"] or project_id in QA.map_theme_legacy_projects:
        return []
    return [f"[map-theme-legacy] 지도 테마 {mt['effective']} — 지도는 장르 기본값 {mt['genre_default']} 하나다. "
            "direction stage_config.mercator 의 theme·theme_reason 을 지운다(옛 프로젝트 목록 = rules qa_checks.map_theme_legacy_projects)"]


def check_static_window(P) -> list[str]:  # noqa: ANN001, N803
    """정적 구간(v4.11.0 back_and_forth D-0118 §1) — warning. 범위는 load_project 가 `engine.pacing` 으로 한 번 계산한 것(creep·provenance 와 같은 값)."""
    pc = P.R.cache.get("pacing") or {}
    return [f"[static-window] {w['t0']:.1f}-{w['t1']:.1f} changes={w['changes']} (창 {pc.get('window_sec'):g}초, 기준 ≥ {pc.get('min_changes')}; "
            f"종류 {', '.join(w['kinds']) or '없음'})" for w in pc.get("static_windows") or []]


def check_sentence_still(P) -> list[str]:  # noqa: ANN001, N803
    """문장 단위 변화(v7.4.0 UF-400) — warning. 계산은 engine.pacing.still_sentences 한 곳."""
    from engine.pacing import still_sentences  # noqa: PLC0415

    return [f"[sentence-still] {s['sid']} {s['t0']:.1f}-{s['t1']:.1f} — 문장 동안 화면 요소 변화 0(카메라 이동은 세지 않는다 — 요소 등장·강조로)"
            for s in still_sentences(P.plan.sentences, P.events)]


def check_timeline_rescale(P) -> list[str]:  # noqa: ANN001, N803
    """시간축 축 스케일(v5.1.0 D-0121 §A) — engine.shots.timeline_rescale 한 곳, 입력 = provenance timeline.w_changes 와 같은 값."""
    from engine.shots import timeline_rescale  # noqa: PLC0415

    return timeline_rescale((P.R.cache.get("timeline") or {}).get("w_changes") or [])


def check_island_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """아일랜드 겹침(v5.1.0 D-0126 Q3 A) — engine.island 한 곳. backdrop 무대가 아니면 0."""
    from engine.island import island_boxes, island_overlap  # noqa: PLC0415

    if not is_switching(P):
        return island_overlap(island_boxes(P.events, P.R.assets.media_assets, P.R.stage.name))
    boxes = []   # v7.4.0 R9 — 전환 영상: 렌더 무대 구간마다 그 무대 규칙(스튜디오 구간 = 화면 공간 무대 아일랜드), 구간 안으로 자른 수명
    for a, b, name in stage_spans(P):
        evs = [{**e, "t0": max(e["t0"], a), "t1": min(e["t1"], b)} for e in P.events if e["t0"] < b and e["t1"] > a]
        boxes += island_boxes(evs, P.R.assets.media_assets, name)
    return list(dict.fromkeys(island_overlap(boxes)))


def check_main_missing(P) -> list[str]:  # noqa: ANN001, N803
    """주 아일랜드 상시(v5.2.0 D-0129 §B) — 구간은 load_project 가 engine.island.main_missing 으로 한 번 계산(provenance 와 같은 값)."""
    from engine.island import main_missing_details  # noqa: PLC0415

    return main_missing_details(((P.R.cache.get("island_check") or {}).get("main_missing")) or [])


def check_island_label_clip(P) -> list[str]:  # noqa: ANN001, N803
    """아일랜드 마커 라벨 잘림(v5.2.0 D-0133 §2) — hard. 항목은 load_project 가 engine.island.label_check 로 잰 것(provenance 와 같은 값)."""
    from engine.island import label_clip_details  # noqa: PLC0415

    return label_clip_details(((P.R.cache.get("island_check") or {}).get("label_clip")) or [])


def own_pin_label(e: dict) -> bool:
    """자기 라벨 배치·검사 경로가 따로 있는 마커 — 차트 아일랜드 안(island label_check) 또는 값 레인 위 핀(engine.pin_labels, D-0274).
    지도 무대 기준 라벨 상자 검사(offscreen·label_collision 등)가 재지 않는다."""
    return bool(e.get("in_island")) or e.get("pin_value") is not None


def check_island_pin_collision(P) -> list[str]:  # noqa: ANN001, N803
    """[island-pin-collision] hard(v7.4.0 back_and_forth D-0267 §2 → D-0274 §1②, UF-143) — 값 레인 위 핀 라벨이 다른 핀 라벨·점, 계열 선·띠·전망 점,
    축 값 라벨, 끝값 라벨, 플롯 경계와 교차. 단은 load_project 가 engine.pin_labels.assign_pin_rows 로 골랐다(주 무대 틀·차트 아일랜드 같은 키).
    표본·자리는 렌더와 같다(engine.pin_labels.pin_label_check)."""
    rows = ((getattr(P.R, "cache", None) or {}).get("pin_labels") or {}).get("collisions") or []
    return [f"[island-pin-collision] 핀 {r['a']!r} 라벨 ↔ {r['b']} t={r['t0']:.2f}~{r['t1']:.2f} — 선 위·아래 두 단 어디에도 자리가 없다면"
            " 연출이 핀 수명을 줄여 순차로 띄운다(D-0274)" for r in rows]


def check_island_label_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """아일랜드 마커 라벨 ↔ 시리즈 출처 줄(v5.2.0 D-0133 §3) — warning."""
    from engine.island import label_overlap_details  # noqa: PLC0415

    return label_overlap_details(((P.R.cache.get("island_check") or {}).get("label_overlap")) or [])


def check_card_island(P) -> list[str]:  # noqa: ANN001, N803
    """카드 ↔ 아일랜드 교차(v5.2.0 D-0129 §C) — warning. 항목은 load_project 가 engine.island.card_overlap 으로 모은 것."""
    from engine.island import card_overlap_details  # noqa: PLC0415

    return card_overlap_details(((P.R.cache.get("island_check") or {}).get("card_overlap")) or [])


def check_endcard_overflow(P) -> list[str]:  # noqa: ANN001, N803
    """엔딩 카드 크레딧 넘침(v4.5.0 back_and_forth D-0098 §2) — draw_endcard 가 오류를 내는 것과 같은 함수(`fullcards.endcard_overflow`)."""
    from engine.fullcards import credit_place, endcard_overflow, last_notice, notice_reserve, project_credit_sections, version_stamp_overflow  # noqa: PLC0415

    if P.R.credits is None or not any(c.kind == "end" for c in P.plan.cards):
        return []
    return (endcard_overflow(project_credit_sections(P.R), credit_place(P.R), notice_reserve(P.R))
            + version_stamp_overflow(last_notice(P.R)))   # v5.1.0 D-0124 — 버전 도장 포함(v7.4.0 투자 고지 줄 포함)


def offscreen_hits(P) -> list[tuple[dict, float, float, tuple]]:  # noqa: ANN001, N803
    """check_offscreen 의 판정 본체(이벤트, 시각, 넘친 px, 상자) — 카메라 제안 검증(engine.camera_suggest)도 이 함수를 쓴다
    (검사기 하나, D-0056 §2). P.cams·P.events 를 바꾼 사본을 넘기면 그 카메라 경로(이동·드리프트 포함)로 본다."""
    out: list[tuple[dict, float, float, tuple]] = []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    for e in P.events:
        if e["type"] not in ("badge", "marker") or own_pin_label(e):   # 아일랜드 안 핀은 아일랜드 뷰로 그린다 — 주 무대 좌표로 재지 않는다(island label_check)
            continue
        t = e["t0"] + 0.5
        while t < e["t1"] - 0.5:
            r = place_over(P, ctx, e, t)
            if r is not None and r[0] > SHADOW_PX:
                out.append((e, t, r[0], r[1]))
                break
            t += SAMPLE_SEC
    return out


def place_over(P, ctx: cairo.Context, e: dict, t: float) -> tuple[float, tuple] | None:  # noqa: ANN001, N803
    """시각 t 에 뱃지·마커 상자가 화면 밖으로 넘친 px(음수 = 안쪽 여유)와 상자. 지도가 가려졌거나 렌더러가 그리지 않는
    위치(마커 화면 ±80·40px 밖)면 None. offscreen 검사와 컷별 '장소 전부 프레임 안' 보고가 같이 쓴다."""
    from engine.layers.badges import badge_box  # noqa: PLC0415
    from engine.layers.markers import marker_box  # noqa: PLC0415

    from engine.layers.badges import edge_nudge, screen_xy  # noqa: PLC0415

    if _covered(P, t) and not e.get("over_panel"):   # 패널 위 뱃지(D2(c))는 패널이 떠 있어도 보인다
        return None
    v = _layer_view(P, t)
    x, y = screen_xy(e, v)
    if e["type"] == "marker":
        if x < -80 or x > W_OUT + 80 or y < -40 or y > H_OUT + 40:   # draw_marker 가 그리지 않는 위치
            return None
        b = marker_box(ctx, e, x, y, with_sub=True)
    else:
        b = badge_box(ctx, e, x, y, t)
        ex, ey = edge_nudge(b, x, y)            # v4.8.0 D-0112 — 렌더러와 같은 가장자리 보정 뒤 상자(보정 뒤에도 밖이면 hard)
        hx, hy = e.get("push_hold", (0.0, 0.0))  # v5.6.0 — 고정 이동(badge_hold)도 렌더러와 같게
        b = (b[0] + ex + hx, b[1] + ey + hy, b[2] + ex + hx, b[3] + ey + hy)
    return max(-b[0], -b[1], b[2] - W_OUT, b[3] - H_OUT), tuple(b)


LABEL_STEP_SEC = 0.1      # label_hidden 표본 간격
HIDDEN_ALPHA = 0.5        # 이 값 미만으로 흐려진 라벨 = 숨김(D-0068 정의)


def label_hidden_ratio(P, e: dict) -> tuple[float, list[str]]:  # noqa: ANN001, N803
    """마커 e 의 (숨김 시간 ÷ 표시 시간, 숨긴 카드 ref). 표시 = 마커가 그려지는 시각(지도 가려짐·화면 ±80·40 밖 제외)."""
    from engine.layers.markers import marker_box  # noqa: PLC0415
    from engine.reserved import card_zones, marker_label_alpha  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    shown = hidden = 0
    refs: set[str] = set()
    t = e["t0"] + LABEL_STEP_SEC / 2
    while t < e["t1"]:
        if not _covered(P, t):
            v = _layer_view(P, t)
            x, y = v.to_screen(*e["world"])
            if -80 <= x <= W_OUT + 80 and -40 <= y <= H_OUT + 40:   # draw_marker 가 그리는 위치
                shown += 1
                box = marker_box(ctx, e, x, y)
                zones = card_zones(ctx, P.events, t)
                if marker_label_alpha(box, zones) < HIDDEN_ALPHA:
                    hidden += 1
                    refs |= {z.ref for z in zones if _box_hit(box, z.box)}
        t += LABEL_STEP_SEC
    return (hidden / shown if shown else 0.0), sorted(refs)


def _box_hit(a: tuple, b: tuple) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check_label_hidden(P) -> list[str]:  # noqa: ANN001, N803
    out: list[str] = []
    for e in P.events:
        if e["type"] != "marker":
            continue
        r, refs = label_hidden_ratio(P, e)
        if r > QA.label_hidden_max_ratio:
            out.append(f"[label-hidden-by-card] 마커 {e['label']!r} t0={e['t0']:.2f} 라벨이 카드 {refs} 뒤에서 표시 시간의 {r:.0%} 흐려짐"
                       f" > {QA.label_hidden_max_ratio:.0%} — 마커나 카드 자리를 옮겨라(카메라 구도·카드 y·place)")
    return out


def label_under_media(P) -> list[tuple[dict, str, float, float]]:  # noqa: ANN001, N803
    """(마커, 덮은 미디어 mid, 처음 시각, 깔린 초) — v7.4.0 R-0294 판정. 마커 라벨(부제 포함) 상자와 사진·영상 상자(캡션 바 포함)가
    둘 다 알파 rules min_alpha 이상으로 겹친 표본 × step_sec. 지도가 가려진 순간(_covered)·화면 밖 마커는 세지 않는다."""
    from engine.layers.markers import marker_box  # noqa: PLC0415
    from engine.media_plan import media_box  # noqa: PLC0415
    from engine.timebase import window  # noqa: PLC0415

    cfg = QA.label_under_media
    if cfg is None:
        return []
    assets = P.R.assets.media_assets
    media = [(m, tuple(media_box(m, assets))) for m in P.events if m["type"] in cfg.media_types and "x" in m and m.get("mid") in assets]
    if not media:
        return []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out = []
    for e in P.events:
        if e["type"] != "marker" or "world" not in e:
            continue
        hits: dict[str, list[float]] = {}
        t = e["t0"] + cfg.step_sec / 2
        while t < e["t1"]:
            live = [(m, b) for m, b in media if window(t, m["t0"], m["t1"], *ELEM[m["type"]]) >= cfg.min_alpha]
            if live and window(t, e["t0"], e["t1"], *ELEM["marker"]) >= cfg.min_alpha and not _covered(P, t):
                v = _layer_view(P, t)
                x, y = v.to_screen(*e["world"])
                if -80 <= x <= W_OUT + 80 and -40 <= y <= H_OUT + 40:
                    box = marker_box(ctx, e, x, y, with_sub=True)
                    for m, b in live:
                        if _box_hit(box, b):
                            hits.setdefault(m["mid"], []).append(t)
            t += cfg.step_sec
        out += [(e, mid, ts[0], len(ts) * cfg.step_sec) for mid, ts in hits.items() if len(ts) * cfg.step_sec > cfg.max_sec + 1e-9]
    return out


def terrain3d_labels_under_media(P) -> list[tuple[str, str, float, float]]:  # noqa: ANN001, N803
    """(부대·지명 이름, 덮은 미디어 mid, 처음 시각, 깔린 초) — v7.4.0 D-0619 ②. terrain3d 구간 프레임은 지도 마커가 아니라 엔진이 그린
    부대 라벨(병종 그림·이름 — 블록 중심부)이라 label_under_media 와 같은 규칙 키(step_sec·min_alpha·max_sec)로 labels.json 상자를 잰다."""
    from engine.layers.terrain3d import label_box, layout_labels, seam_alpha, segment_at  # noqa: PLC0415
    from engine.media_plan import media_box  # noqa: PLC0415
    from engine.timebase import window  # noqa: PLC0415

    cfg = QA.label_under_media
    if cfg is None or not _t3_segs(P):
        return []
    assets = P.R.assets.media_assets
    media = [(m, tuple(media_box(m, assets))) for m in P.events if m["type"] in cfg.media_types and "x" in m and m.get("mid") in assets]
    hits: dict[tuple[str, str], list[float]] = {}
    for m, b in media:
        t = m["t0"] + cfg.step_sec / 2
        while t < m["t1"]:
            i = min(P.n_frames - 1, int(t * FPS))
            seg = segment_at(P, i)
            if seg is not None and window(t, m["t0"], m["t1"], *ELEM[m["type"]]) >= cfg.min_alpha \
                    and seam_alpha(seg, t) >= cfg.min_alpha and not _covered(P, t):
                recs = seg.labels[i - seg.i0]
                boxes = [(rec.get("name") or "이름 없는 부대", label_box(P, rec)) for rec in recs if not rec.get("behind") and (rec["k"] == "unit" or rec.get("name"))]
                boxes += [(p.text, p.box) for p in layout_labels(P, recs)[0]]   # D-0627 — 실제 이름 글자 자리
                for name, bx in boxes:
                    if _box_hit(bx, b):
                        hits.setdefault((name, m["mid"]), []).append(t)
            t += cfg.step_sec
    return [(name, mid, ts[0], len(ts) * cfg.step_sec) for (name, mid), ts in hits.items() if len(ts) * cfg.step_sec > cfg.max_sec + 1e-9]


def check_label_under_media(P) -> list[str]:  # noqa: ANN001, N803
    """[label-under-media] hard(v7.4.0 R-0294 감독 판정 — 겹침 0 원칙) — 지도 마커 라벨이 사진·영상 아래에 깔린다."""
    return [f"[label-under-media] 마커 {e['label']!r} 라벨이 {mid} 상자 아래 {sec:.1f}초 깔림(t={t:.1f}, > {QA.label_under_media.max_sec:g}초) — "
            "사진 자리(place)를 라벨과 겹치지 않는 슬롯으로 옮기거나 마커 시각을 사진 밖으로 옮긴다" for e, mid, t, sec in label_under_media(P)] + [
        f"[label-under-media] terrain3d 부대·지명 {name!r} 라벨이 {mid} 상자 아래 {sec:.1f}초 깔림(t={t:.1f}, > {QA.label_under_media.max_sec:g}초) — "
        "카드가 나오는 숏에서 카메라가 진형을 비켜 두고 카드는 빈 쪽에 선다(D-0619 ②)" for name, mid, t, sec in terrain3d_labels_under_media(P)]


def check_caption_overflow(P) -> list[str]:  # noqa: ANN001, N803
    """[caption-overflow] hard(v7.4.0 back_and_forth D-0333 — 넘침 허용 설계 폐기) — 렌더와 같은 caption_layout 으로 재서
    캡션 줄(줄임표 뒤)·출처 줄(접기 뒤, 줄 수 ≤ source_max_lines)이 바 폭 안에 다 들어가는지."""
    from engine.layers.media import caption_layout  # noqa: PLC0415
    from engine.media_registry import media_caption_text, media_credit  # noqa: PLC0415

    assets = P.R.assets.media_assets
    out = []
    for e in P.events:
        if e["type"] not in ("photo", "clip") or "w" not in e or e.get("mid") not in assets:
            continue
        m = assets[e["mid"]]
        _, src, ok = caption_layout(media_caption_text(m), media_credit(m, e), e["w"])
        if not ok:
            out.append(f"[caption-overflow] {e['type']} {e['mid']} t0={e['t0']:.1f} 폭 {e['w']:g} — 캡션·출처 줄이 바 밖으로 넘친다"
                       f"(출처 {len(src)}줄, 상한 {R_.layout_480p.media_caption.overflow.source_max_lines}줄, 또는 낱말 하나가 바보다 길다). 더 넓은 자리로 옮긴다")
    return out


def check_labels(P, times: list[float]) -> list[str]:  # noqa: ANN001, N803
    from engine.layers import labels as L  # noqa: N812, PLC0415

    out: list[str] = []
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_OUT, H_OUT)
    for t in times:
        cnt = [0]
        orig = L.text

        def counting(ctx, s, x, y, size, *a, **k):  # noqa: ANN001, ANN002, ANN003, ANN202 — 도시 라벨(왼쪽 정렬 "l")만 센다
            if len(a) >= 4 and a[3] == "l":
                cnt[0] += 1
            return orig(ctx, s, x, y, size, *a, **k)

        L.text = counting
        try:
            P.R.reserved.clear()
            st = stage_cams(P, stage_name_at(P, t))[0]   # v7.4.0 R9 — 그 시각 렌더 무대(render_frame 과 같은 선택)
            st.draw_labels(cairo.Context(surf), _rendered_view(P, t), P.R.reserved, 1.0)
        finally:
            L.text = orig
        if cnt[0] > QA.labels_per_frame_max:
            out.append(f"t={t:.2f} 도시 라벨 {cnt[0]} > {QA.labels_per_frame_max}")
    return out


def check_shots(P) -> list[str]:  # noqa: ANN001, N803
    """숏 규칙 — engine.shots.shot_issues 한 곳(v3.3.0, 7 린트·제안과 같은 함수)."""
    from engine.shots import shot_issues, timeline_backtrack  # noqa: PLC0415

    return shot_issues(P.keys, P.plan.sentences, P.events, P.R.tb.total) + timeline_backtrack(P.shots)   # v4.3.0 시간축 되돌아가기


def _stage_cuts(P, name: str) -> list[int]:  # noqa: ANN001, N803
    """그 렌더 무대 카메라의 컷 프레임 — 주 무대 = 카메라 키(P.keys)의 cut, 보조 렌더 무대 = 그 무대 숏(아일랜드 숏 제외)의 cut·dip.
    전환 영상은 무대 전환점도 컷(dip 한가운데)."""
    if not is_switching(P) or name == getattr(P.R.stage, "name", None):
        cuts = {math.ceil(k.t * FPS - 1e-9) for k in P.keys if k.mode == "cut"}
    else:
        cuts = {math.ceil(s.t * FPS - 1e-9) for s in (getattr(P, "shots", None) or [])
                if not s.island and s.stage == name and s.mode in ("cut", "dip")}
    cuts |= {math.ceil(a * FPS - 1e-9) for a, _b, _n in stage_spans(P)[1:]}
    return sorted(cuts)


def _per_stage(P, measure: Callable, keep: "Callable[[str, str], bool] | None" = None) -> dict[str, "np.ndarray"]:  # noqa: ANN001, N803
    """렌더 무대마다 measure(무대, 카메라 트랙, 컷 프레임) → {성분: 차분 배열}을 재고, 그 무대가 렌더되는 프레임에 걸친 값만 남겨 합친다
    (v7.4.0 R9 — 지도 ↔ 스튜디오 전환 영상에서 숨은 무대의 카메라는 재지 않는다). 차분 j 는 프레임 j ~ j+차수. keep(무대, 성분)이 False 인
    성분은 그 무대 구간에서 0(전환 영상만). 한 무대 영상 = 옛 측정 그대로."""
    names = list(dict.fromkeys(n for _a, _b, n in stage_spans(P)))
    if not is_switching(P):
        return measure(P.R.stage, np.asarray(P.cams, dtype=float), _stage_cuts(P, names[0]))   # keep 은 호출자가 성분을 고른다(옛 판정 그대로)
    out: dict[str, np.ndarray] = {}
    for name in names:
        st, cams = stage_cams(P, name)
        mask = frame_mask(P, name)
        for k, v in measure(st, np.asarray(cams, dtype=float), _stage_cuts(P, name)).items():
            o = len(mask) - len(v)   # 차분 차수
            ok = np.array([mask[j:j + o + 1].all() for j in range(len(v))], dtype=bool)
            vv = np.where(ok, v, 0.0) if keep is None or keep(name, k) else np.zeros_like(v)
            out[k] = vv if k not in out else np.maximum(out[k], vv)
    return out


def check_camera_continuity(P) -> list[str]:  # noqa: ANN001, N803
    """카메라 연속성(v5.21.9 D-0191 §1-1, 사용자 의견 UF-02) — 스케치 SK-C1 과 같은 측정(engine.camera.continuity)·같은 임계
    (rules sketch.checks max_dlogw·max_d2logw·max_d3). 컷 키(암전 컷 포함)에 걸친 차분은 뺀다. 종류마다 최댓값 한 줄.
    v7.1.0 UF-99 D-0220: **화면 궤적**(engine.camera.screen_track — 렌더와 같은 View 클램프 뒤)을 잰다. 요청 궤적은 경계에서 잘리면 화면과 다르다."""
    from engine.camera import continuity, screen_track  # noqa: PLC0415

    if P.cams is None:
        return []
    th = R_.sketch.checks
    lim = {1: th.max_dlogw_per_frame, 2: th.max_d2logw_per_frame, 3: th.max_d3_per_frame}
    out = []
    for k, v in _per_stage(P, lambda st, cams, cuts: continuity(screen_track(st, cams), cuts)).items():
        o = int(k[1])
        bad = np.flatnonzero(v > lim[o])
        if bad.size:
            i = int(bad[np.argmax(v[bad])])
            out.append(f"[camera-continuity] |Δ{o} {k[3:]}| {v[i]:.4f} > {lim[o]} — t={i / FPS:.2f}s 외 {bad.size - 1}프레임"
                       f"{' (이동 중간 꺾임 — rules shot_grammar.move_ease)' if o == 3 else ''}")
    return out


def check_camera_speed(P) -> list[str]:  # noqa: ANN001, N803
    """카메라 속도 상한(v6.0.2 UF-97·D-0216, recurs_of UF-02 — camera_continuity 는 매끄러움만 재고 빠르기는 재지 않았다).
    engine.camera.speed(스케치 SK-C1 과 같은 함수)로 pan·zoom 을 재고 rules shot_grammar.camera_speed 를 넘으면 hard.
    제목 카드 전(오프닝)은 opening_* 상한. 종류·구간마다 최댓값 한 줄. 무대마다 재는 성분은 rules camera_speed.stages
    (v7.0.1 D-0218 A — 지도 = pan·zoom, 시간축 = zoom 만, 없는 무대 = 검사 안 함)."""
    from engine.camera import screen_track, speed  # noqa: PLC0415

    lim = R_.shot_grammar.camera_speed
    by_stage = {n: lim.stages.get(n, []) for n in dict.fromkeys(n for _a, _b, n in stage_spans(P))}   # v7.4.0 R9 — 렌더 무대마다 그 무대 성분만
    kinds = [k for ks in by_stage.values() for k in ks]
    if P.cams is None or not kinds:
        return []
    sp = _per_stage(P, lambda st, cams, cuts: speed(screen_track(st, cams), cuts, FPS),   # v7.1.0 D-0220 — 화면 궤적
                    keep=lambda name, key: key in by_stage[name])
    title = next((c.t0 for c in P.plan.cards if c.kind == "title"), None)
    n_open = 0 if title is None else min(len(sp["pan"]), int(title * FPS))
    out = []
    for kind, gen, opn, unit in (("pan", lim.max_pan_w_per_sec, lim.opening_max_pan_w_per_sec, "화면 폭/초"),
                                 ("zoom", lim.max_zoom_per_sec, lim.opening_max_zoom_per_sec, "/초")):
        if kind not in kinds:
            continue
        v = sp[kind]
        for lo, hi, cap, where in ((0, n_open, opn, "오프닝(제목 카드 전)"), (n_open, len(v), gen, "")):
            seg = v[lo:hi]
            bad = np.flatnonzero(seg > cap)
            if bad.size:
                i = lo + int(bad[np.argmax(seg[bad])])
                out.append(f"[camera-speed] {where}카메라 {kind} {v[i]:.3f}{unit} > {cap} — t={(i + 1) / FPS:.2f}s 외 {bad.size - 1}프레임 "
                           "— 이동을 길게(dur)·나눠서·이동 폭을 줄인다(rules shot_grammar.camera_speed)")
    return out


def _clamp_spans(d: "np.ndarray", tol: float) -> list[tuple[int, int, str]]:
    """프레임별 클램프 비율(n×3) → 넘는 구간 [(첫 프레임, 끝 프레임, 잘린 성분)]."""
    bad = np.flatnonzero(d.max(axis=1) > tol)
    out = []
    for g in (np.split(bad, np.flatnonzero(np.diff(bad) > 1) + 1) if bad.size else []):
        comp = "·".join(n for j, n in enumerate("xyw") if d[g, j].max() > tol)
        out.append((int(g[0]), int(g[-1]), comp))
    return out


def check_camera_bounds(P) -> list[str]:  # noqa: ANN001, N803
    """카메라 무대 경계(v7.1.0 UF-99 D-0220, recurs_of UF-02·UF-97) — 요청 궤적이 무대 경계 밖이라 렌더 View 가 잘랐으면 hard.
    잘린 동안 화면은 경계에 멈춰 있다가 요청 궤적이 경계 안으로 들어오는 순간 이동 중간 속도로 한 프레임 만에 출발·정지·방향을 바꾼다
    (사용자에게 "딱 꺾이는 지점"). 지도 무대·시간축 무대·차트 아일랜드 카메라 모두. 구간마다 한 줄(시각·잘린 성분·허용 최대 w)."""
    from engine.camera import bounds_excess, max_view_w  # noqa: PLC0415

    if P.cams is None:
        return []
    from engine.stage import screen_stage  # noqa: PLC0415

    tol = R_.qa_checks.camera_bounds_rel_tol
    main = getattr(P.R.stage, "name", "")
    names = list(dict.fromkeys(n for _a, _b, n in stage_spans(P)))
    tracks = [("" if n == main else f"{n} 무대 ", *stage_cams(P, n), n) for n in names]   # v7.4.0 R9 — 렌더 무대마다 그 무대가 보이는 프레임만
    chart = getattr(P.R, "cache", {}).get("island_chart") if hasattr(P.R, "cache") else None
    if chart is not None:   # 차트 아일랜드 = 화면 공간 무대 구간에만 보인다(전환 영상)
        tracks.append(("차트 아일랜드 ", chart["stage"], chart["cams"], next((n for n in names if screen_stage(n)), main)))
    out = []
    for name, st, tr, on in tracks:
        tr = np.asarray(tr, dtype=float)
        d = bounds_excess(st, tr)
        if is_switching(P):
            d[~frame_mask(P, on)[:len(d)]] = 0.0
        wmax = max_view_w(st)
        for a, b, comp in _clamp_spans(d, tol):
            out.append(f"[camera-bounds] {name}카메라가 무대 경계 밖 — t={a / FPS:.2f}~{b / FPS:.2f}s 잘린 성분 {comp}"
                       f"(요청 w 최대 {tr[a:b + 1, 2].max():.1f}, 허용 최대 w {wmax:.1f}). 렌더가 경계에서 잘라 화면이 멈췄다가 "
                       "이동 중간에 꺾인다 — 키를 경계 안(w ≤ 허용 최대, 중심 ± w/2 가 경계 안)으로 고른다(rules qa_checks.camera_bounds_rel_tol)")
    return out


def _title_backdrop(P, t: float) -> str:  # noqa: ANN001, N803
    """시각 t 에 화면 바탕 — 'black'(암전) · 'article:<mid>'(기사 카드가 화면을 덮음) · 'map'."""
    for e in P.events:
        if e["type"] == "dip" and e["t0"] <= t <= e["t1"]:
            return "black"
    for e in P.events:
        if e["type"] == "article" and e["t0"] <= t <= e["t1"]:
            return f"article:{e.get('mid')}"
    return "map"


def check_title_backdrop(P) -> list[str]:  # noqa: ANN001, N803
    """제목 카드 바탕(v6.0.2 UF-98·D-0216) — 제목 카드 바로 앞 1초 동안의 장면은 그 제목의 바탕(제목이 다 나온 순간의 장면)과 같아야 한다.
    오프닝 기사 카드 → 지도(깜박임) → 어둡게 → 제목 같은 끼어든 장면 = hard. 바탕 판정은 0.1초 간격."""
    out = []
    for c in P.plan.cards:
        if c.kind != "title":
            continue
        base = _title_backdrop(P, c.t0 + 0.7)   # 제목 덮개가 다 나온 순간(fullcards 페이드 0.7초)
        seen = [(round(c.t0 - 1.0 + 0.1 * k, 2), _title_backdrop(P, c.t0 - 1.0 + 0.1 * k)) for k in range(11)]
        bad = [(t, b) for t, b in seen if t >= 0 and b != base]
        if bad:
            out.append(f"[title-backdrop] 제목 카드(t={c.t0:.2f}) 바탕 {base!r} 인데 직전 1초에 {bad[0][1]!r}(t={bad[0][0]:.2f}) 장면이 끼어든다 "
                       "— 오프닝 기사 카드가 있으면 그 카드를 제목 끝까지 두어 제목을 그 위에 띄운다(D-0216)")
    return out


def transition_camera(transitions: list, sentences: list, keys: list) -> list[str]:
    """v7.4.0 D-0229 §2.2·§4.4(UF-105) — 시점 전환(plan transitions, 종류 있는 곳)의 호흡 시작 ~ bridge 문장 끝 사이에 시작하는 카메라 이동은
    rules transition.camera_move_min_sec 이상 걸려야 한다(느린 전환). 짧으면 hard. 이동이 없으면(암전·컷) 통과."""
    lim = R_.transition.camera_move_min_sec
    ends = {s.sid: s.t1 for s in sentences}
    out = []
    for tr in transitions:
        if not tr.kind:
            continue
        a, b = tr.pause_t0, ends.get(tr.sid, tr.pause_t0 + tr.pause_sec)
        for k in keys:
            if k.mode == "move" and a <= k.t <= b and k.dur < lim:
                out.append(f"[transition-camera] 시점 전환 {tr.sid}({'·'.join(tr.kind)}) t={k.t:.1f} 카메라 이동 {k.dur:.1f}초 < {lim}초 — 느리게(UF-105)")
    return out


def cutaway_churn(events: list[dict]) -> list[str]:
    """v7.4.0 D-0229 §2.3(UF-110) — 전면 컷어웨이(qa_checks.cutaway_full_types)가 끝난 뒤 지도로 돌아온 시간이
    shot_grammar 의 최소 머무름 초 미만인데 다음 전면 컷어웨이가 시작하면 hard. 붙어 있는(간격 ≤ 0) 둘은 한 장면이라 통과."""
    from engine.shots import min_hold_sec  # noqa: PLC0415

    min_hold = min_hold_sec()
    full = sorted((e for e in events if e["type"] in QA.cutaway_full_types), key=lambda e: e["t0"])
    out = []
    for a, b in zip(full, full[1:]):
        gap = b["t0"] - a["t1"]
        if 0 < gap < min_hold:
            out.append(f"[cutaway-churn] {a['type']} {a.get('mid') or ''}(~{a['t1']:.1f}) → 지도 {gap:.1f}초 → {b['type']} {b.get('mid') or ''}"
                       f"({b['t0']:.1f}~) — 지도 복귀 < {min_hold}초. 같은 문장 묶음이면 한 이벤트로 합치고, 아니면 지도에 머문다(UF-110)")
    return out


def ratio_graphic(sentences: list, events: list[dict]) -> list[str]:
    """v7.4.0 D-0229 §2.6(UF-113) — "N 척 중 M 척" 문장 구간에 비율 그래픽(qa_checks.ratio_graphic_kinds 패널·series)이 없으면 warning."""
    pats = [re.compile(p) for p in QA.ratio_patterns]
    out = []
    for s in sentences:
        if not any(p.search(s.text) for p in pats):
            continue
        if not any(e["t0"] < s.t1 and e["t1"] > s.t0 and (e["type"] == "series" or (e["type"] == "panel" and e.get("kind") in QA.ratio_graphic_kinds))
                   for e in events):
            out.append(f"[ratio-without-graphic] {s.sid} 'N 중 M' 문장인데 그 구간에 {QA.ratio_graphic_kinds}·series 그래픽이 없다 — 점 패널로 조판(UF-113): {s.text[:40]}")
    return out


NEW_ELEMENT_TYPES = ("photo", "clip", "cutout", "route", "panel", "flight", "badge", "article", "marker", "quote", "cascade", "boom",
                     "post", "primitive", "backdrop", "island", "ships", "barrier", "country")   # [static-camera] — 등장하면 화면이 바뀐 것


def static_windows(times: list[float], track: list[tuple[float, float, float]], starts: list[float],
                   covered: Callable[[float], bool]) -> list[tuple[float, float]]:
    """v7.4.0 D-0241 §1(UF-120) — 화면 카메라(center x·y·w)가 rules camera.static_eps 안에 머물고 새 요소 등장(starts)도 없는
    rules camera.static_max_sec 이상 구간 [(시작, 끝)]. 지도가 가려진 시각(covered)은 구간을 끊는다."""
    C = R_.camera  # noqa: N806
    out: list[tuple[float, float]] = []
    i0 = None
    for i, t in enumerate(times):
        if covered(t) or any(times[max(0, i - 1)] < s <= t for s in starts):
            i0 = None if covered(t) else i
            continue
        if i0 is None:
            i0 = i
            continue
        x0, y0, w0 = track[i0]
        x, y, w = track[i]
        if abs(w - w0) / w0 > C.static_eps.w_rel or math.hypot(x - x0, y - y0) / w0 > C.static_eps.center_rel:
            i0 = i
            continue
        if t - times[i0] >= C.static_max_sec and (not out or out[-1][0] != times[i0]):
            out.append((times[i0], t))
        elif out and out[-1][0] == times[i0]:
            out[-1] = (times[i0], t)
    return out

TERRAIN3D_NA = ("static_camera", "sea_only_frame", "route_frame")   # D-0614 §3 표 — 2D 화면 기준 검사, terrain3d 구간 프레임은 해당 없음(사유 기록)


def _t3_segs(P) -> list:  # noqa: ANN001, N803
    """terrain3d 구간 목록(v7.4.0 D-0615). 캐시가 없는 시험 고정물(SimpleNamespace R)도 '구간 없음'으로 — main 병합 2026-12-05."""
    return (getattr(getattr(P, "R", None), "cache", None) or {}).get("terrain3d_segments") or []


def in_terrain3d(P, t: float) -> bool:  # noqa: ANN001, N803
    """t 가 terrain3d 구간 안인가(v7.4.0 D-0615 — 그 프레임 화면은 미리 렌더 3D, 2D 지도 카메라는 멈춰 있다)."""
    return any(s.t_in <= t < s.t_out for s in (_t3_segs(P) or []))


def terrain3d_na_notes(P) -> list[str]:  # noqa: ANN001, N803
    return [f"[terrain3d-na] {s.sid} {s.t_in:.1f}~{s.t_out:.1f}초 — 2D 지도 화면 기준 검사라 3D 구간 프레임은 해당 없음"
            "(구간 화면 변화 = 부대 키프레임·궤도, 글자 대비는 map_contrast 가 그대로 잰다, D-0614 §3)"
            for s in (_t3_segs(P) or [])]


def check_war_units_approx(P) -> list[str]:  # noqa: ANN001, N803
    """[war-units-approx] hard(v7.4.0 D-0615 §2-1, 스케치 SK-H5 와 같은 장치) — terrain3d 구간 부대 기록은 approximate·sources 필수,
    구간 동안 그리는 출처 줄에 rules sketch.checks.approx_word 가 있어야 한다. 구간이 없으면 검사 대상 없음."""
    segs = _t3_segs(P) or []
    if not segs:
        return []
    from engine.layers.terrain3d import approx_line  # noqa: PLC0415

    f = P.R.cache["terrain3d_forces"]
    word = R_.sketch.checks.approx_word
    out = []
    if not f.approximate or not f.sources:
        out.append("[war-units-approx] forces 파일 approximate·sources 필수(위치·크기는 개략, 사료 귀속)")
    if word not in approx_line(f):
        out.append(f"[war-units-approx] terrain3d 구간 출처 줄에 '{word}' 가 없다")
    return out


def seam_report(P) -> dict[str, dict]:  # noqa: ANN001, N803
    """구간마다 들어감·나옴 이음 창의 이웃 프레임 MAD 최댓값과 그 프레임(실제 render_frame — 검사 근사 아님). P.R.cache 에 한 번.
    창 = 경계 앞 한 프레임 ~ 경계 뒤 seam_sec + 한 프레임(들어감), 거꾸로(나옴)."""
    if "terrain3d_seam" in P.R.cache:
        return P.R.cache["terrain3d_seam"]
    from engine import typography  # noqa: PLC0415
    from engine.layers.terrain3d import load_segments  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    segs = P.R.cache.get("terrain3d_frames")
    if segs is None:
        segs = P.R.cache["terrain3d_frames"] = load_segments(P)
    n = math.ceil(R_.stage_terrain3d.seam_sec * FPS) + 1
    memo: dict[int, np.ndarray] = {}
    keep_log, keep_drawn = typography.CONTRAST_LOG, P.R.cache.get("terrain3d_approx_drawn")

    def frame(i: int) -> np.ndarray:
        if i not in memo:
            _, buf = render_frame(P, i)
            o = P.R.out
            memo[i] = np.frombuffer(bytes(buf), np.uint8).reshape(o.height, o.width, 4)[..., :3].astype(np.float32)
        return memo[i]

    def worst(lo: int, hi: int) -> tuple[float, int]:
        lo, hi = max(0, lo), min(P.n_frames - 1, hi)
        best = (0.0, lo)
        for i in range(lo, hi):
            d = float(np.abs(frame(i + 1) - frame(i)).mean())
            best = max(best, (d, i))
        return best

    out: dict[str, dict] = {}
    typography.CONTRAST_LOG = None
    try:
        for s in segs:
            (mi, fi), (mo, fo) = worst(s.i0 - 1, s.i0 + n), worst(s.i1 - n - 1, s.i1)
            out[s.sid] = {"in": {"mad": round(mi, 2), "t": round(fi / FPS, 2)}, "out": {"mad": round(mo, 2), "t": round(fo / FPS, 2)}}
    finally:
        typography.CONTRAST_LOG = keep_log
        if keep_drawn is None:
            P.R.cache.pop("terrain3d_approx_drawn", None)
        else:
            P.R.cache["terrain3d_approx_drawn"] = keep_drawn
    P.R.cache["terrain3d_seam"] = out
    return out


def check_terrain3d_seam(P) -> list[str]:  # noqa: ANN001, N803
    """[terrain3d-seam] hard(v7.4.0 D-0619 ①) — 구간 경계가 컷처럼 꺾이면(지면 색조·강·부대가 한 프레임에 바뀜) 실패. 구간 없으면 대상 없음."""
    if not _t3_segs(P):
        return []
    lim = R_.qa_checks.terrain3d_seam_mad_max
    names = {"in": "들어감", "out": "나옴"}
    return [f"[terrain3d-seam] {sid} {names[k]} {r['t']:.2f}초 이웃 프레임 평균 화소 차 {r['mad']:.1f} > {lim:g} — 경계가 컷처럼 꺾인다"
            "(지면 색조를 mercator relief 와 맞추고 rules stage_terrain3d.seam_sec 이음 창에서 녹아 들게, D-0619 ①)"
            for sid, rep in seam_report(P).items() for k, r in rep.items() if r["mad"] > lim]


def narration_clarity_report(P) -> "dict | None":  # noqa: ANN001, N803
    """out/mix.f32 의 문장별 명료도(audio.qa.narration_clarity) — 한 번만 재고 P.R.cache 에. mix 가 없으면 None."""
    if "narration_clarity" in P.R.cache:
        return P.R.cache["narration_clarity"]
    from audio.qa import narration_clarity, stems  # noqa: PLC0415

    f = P.root / "out" / "mix.f32"
    rep = None
    if f.exists() and P.plan.voice != "synthetic":   # 합성 plan(시험 고정물, TTS 없음 — 문장 npy 없음) = 잴 내레이션이 없다(P5, 기록 안 함)
        mix, vo, _ = stems(f, P.plan.sentences)
        per = narration_clarity(mix, vo, P.plan.sentences)
        worst = sorted(per.items(), key=lambda kv: kv[1])
        rep = {"min_db": worst[0][1] if worst else None, "worst": worst[:3], "sentences": len(per)}
    P.R.cache["narration_clarity"] = rep
    return rep


def check_narration_clarity(P, hard: bool) -> list[str]:  # noqa: ANN001, N803
    """[narration-clarity] — 장르가 rules hard_genres 안이면 hard 쪽(hard=True)에서, 밖이면 warning 쪽(hard=False)에서만 낸다."""
    cfg = R_.audio.qa.narration_clarity
    if cfg is None:
        return []
    genre = (P.R.cache.get("genre") or {}).get("name")
    if (genre in cfg.hard_genres) != hard:
        return []
    rep = narration_clarity_report(P)
    if not rep or rep["min_db"] is None or rep["min_db"] >= cfg.min_db:
        return []
    ws = " · ".join(f"{s} {v:+.1f}" for s, v in rep["worst"])
    return [f"[narration-clarity] 목소리 음역 내레이션 대 음악·효과음 최저 {rep['min_db']:.1f} dB < {cfg.min_db:g} — 가장 낮은 문장 {ws}. "
            "bed_gain 은 그대로 두고 연출 sound.intensity·효과음 세기로 그 구간을 낮춘다(D-0626·D-0628)"]


def _year_span(d: object) -> tuple[int, int]:
    """EraDate(또는 그 문자열) → (처음, 끝) 천문 연도."""
    e = parse_era_date(d) if isinstance(d, (str, int)) else d
    end = getattr(e, "end", None)
    return e.astronomical_year, (end.astronomical_year if end is not None else e.astronomical_year)  # type: ignore[union-attr]


def date_jump_hits(sents: list[tuple[str, "str | None"]], cards: dict[str, list[object]]) -> list[str]:
    """[date-jump] 순수 판정(v7.4.0 D-0619 ⑤·D-0622) — sents = (sid, 날짜) 시각순, cards = sid → 그 문장 동안 뜬 카드의 연대(created).
    통과: 앞·뒤 문장 사이 범위 안, 또는 그 문장 카드 연대와 겹침, 또는 영상 전체(다른 문장 날짜 ∪ 모든 카드 연대) 범위 안
    (1667·1773·1856·1885 처럼 영상이 다루는 후대 기록 날짜). 실패 = 영상 어디에도 근거 없는 날짜(제작일이 새어 든 v1 '2026.11.01')."""
    spans = {i: _year_span(d) for i, (_, d) in enumerate(sents) if d}
    card_spans = [_year_span(c) for cs in cards.values() for c in cs if c is not None]
    out = []
    for i in range(1, len(sents) - 1):
        sid, d = sents[i]
        p, q = sents[i - 1][1], sents[i + 1][1]
        if not d or not p or not q or d in (p, q):
            continue
        lo, hi = spans[i]
        (plo, phi), (qlo, qhi) = spans[i - 1], spans[i + 1]
        if lo >= min(plo, qlo) and hi <= max(phi, qhi):
            continue
        if any(c is not None and (s := _year_span(c))[0] <= hi and lo <= s[1] for c in cards.get(sid, [])):
            continue
        rest = [v for j, v in spans.items() if j != i] + card_spans
        if rest and lo >= min(a for a, _ in rest) and hi <= max(b for _, b in rest):
            continue
        out.append(f"[date-jump] {sid} 날짜 표지 {d!r} — 앞({p})·뒤({q}) 문장 범위 밖이고, 그 문장 카드 연대와도, 영상 전체 날짜·카드 연대 범위와도 맞지 않는다. "
                   "제작일·다른 사건 날짜가 새어 들었는지 본다(같은 대상을 말하는 문장만 카드 연대로 맞춘다, D-0622)")
    return out


def check_date_jump(P) -> list[str]:  # noqa: ANN001, N803
    """[date-jump] hard — 콘티 판·프리뷰·전편 같은 run(C12 ③). v1 deployment_9 '2026.11.01'(제작일) 같은 새어 든 날짜를 잡는다."""
    sents = sorted(P.R.tb.sent.values(), key=lambda s: s.t0)
    assets = P.R.assets.media_assets
    cards: dict[str, list[object]] = {}
    for s in sents:
        for e in P.events:
            if e["type"] in ("photo", "clip") and e["t0"] < s.t1 and e["t1"] > s.t0 and e.get("mid") in assets:
                cards.setdefault(s.sid, []).append(getattr(assets[e["mid"]], "created", None))
    return date_jump_hits([(s.sid, getattr(s, "date", None)) for s in sents], cards)


def formation_fault(boxes: list[tuple]) -> "str | None":
    """진형 화면 상자(설계 좌표 상자들의 합집합) 판정 — 본편·스케치 공용(v7.4.0 D-0625, UF-255). 어긋나면 사유 한 줄, 맞으면 None."""
    FC = QA.formation_centered  # noqa: N806
    if FC is None or not boxes:
        return None
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    dx, dy = ((x0 + x1) / 2 - W_OUT / 2) / W_OUT, ((y0 + y1) / 2 - H_OUT / 2) / H_OUT
    bottom = R_.layout_480p.reserved_zones.subtitle.y_from
    why = []
    if abs(dx) > FC.center_tol_x or abs(dy) > FC.center_tol_y:
        why.append(f"중심 어긋남 가로 {dx:+.2f}·세로 {dy:+.2f}(허용 ±{FC.center_tol_x:g}·±{FC.center_tol_y:g})")
    if x0 < FC.safe_side_px or x1 > W_OUT - FC.safe_side_px or y0 < FC.safe_top_px or y1 > bottom:
        why.append(f"안전 영역 밖 상자 ({x0:.0f},{y0:.0f})~({x1:.0f},{y1:.0f})")
    return " · ".join(why) or None


def formation_runs(samples: list[tuple[float, list[tuple]]], step: "float | None" = None) -> list[tuple[float, float, str]]:
    """(t, 진형 상자들) 표본(시각순, 간격 = step, 없으면 rules step_sec) → 어긋남이 max_sec 넘게 이어진 구간 (처음, 끝, 첫 사유)."""
    FC = QA.formation_centered  # noqa: N806
    if FC is None:
        return []
    step = FC.step_sec if step is None else step
    out, run = [], None
    for t, boxes in samples + [(float("inf"), [])]:
        why = formation_fault(boxes) if t != float("inf") else None
        if why and run is None:
            run = [t, t, why]
        elif why:
            run[1] = t
        elif run is not None:
            if run[1] - run[0] + step > FC.max_sec + 1e-9:
                out.append((run[0], run[1], run[2]))
            run = None
    return out


def terrain3d_formation_samples(P) -> list[tuple[float, list[tuple]]]:  # noqa: ANN001, N803
    """terrain3d 구간 표본 — 부대 라벨 상자(labels.json, 가려진 점 제외). 이음 창·전 부대 등장 전은 뺀다(D-0625 §3-1)."""
    from engine.layers.terrain3d import label_box, load_segments, seam_alpha  # noqa: PLC0415

    FC = QA.formation_centered  # noqa: N806
    if FC is None or not _t3_segs(P):
        return []
    segs = P.R.cache.get("terrain3d_frames")
    if segs is None:
        segs = P.R.cache["terrain3d_frames"] = load_segments(P)
    out = []
    for s in segs:
        counts = [sum(1 for r in f if r["k"] == "unit") for f in s.labels]
        full = next(i for i, c in enumerate(counts) if c == max(counts))   # 전 부대가 다 나타난 첫 프레임
        t = max(s.t_in, (s.i0 + full) / FPS)
        while t < s.t_out:
            i = min(s.i1 - 1, int(t * FPS))
            if seam_alpha(s, t) >= 0.999:
                out.append((t, [label_box(P, r) for r in s.labels[i - s.i0] if r["k"] == "unit" and not r.get("behind")]))
            t += FC.step_sec
    return out


def check_formation_centered(P) -> list[str]:  # noqa: ANN001, N803
    """[formation-centered] hard(v7.4.0 back_and_forth D-0625, 사용자 의견 UF-255 "군대의 진형은 중앙에") — 본편 terrain3d 구간."""
    return [f"[formation-centered] terrain3d {a:.1f}~{b:.1f}초 진형이 가운데가 아니다 — {why}. 카메라가 마을·카드 자리를 위해 진형을 비키지 않는다: "
            "카드 숏은 카메라를 물려 진형을 가운데 작게 두고 카드는 옆 여백에(D-0625)" for a, b, why in formation_runs(terrain3d_formation_samples(P))]


def check_static_camera(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0241 §1 — [static-camera] hard(정지 구간) + [drift-too-fast] hard(drift 숏 속도 > rules camera.drift_speed_max)."""
    from engine.camera import screen_track, speed  # noqa: PLC0415

    if P.cams is None:
        return []
    C = R_.camera  # noqa: N806
    step = 0.5
    times = [round(k * step, 3) for k in range(int(P.plan.total / step))]
    starts = sorted(e["t0"] for e in P.events if e["type"] in NEW_ELEMENT_TYPES
                    or (e["type"] == "rank" and e.get("layer") == "focus"))   # v7.4.0 — 구성 무대 초점 이동(새 강조 라벨·accent 행)도 화면 변화
    wins: list[tuple[float, float]] = []
    for a0, b0, name in stage_spans(P):   # v7.4.0 R9 — 렌더 무대 구간마다 그 무대 카메라로(다른 무대 구간을 넘어 정지 시간을 쌓지 않는다)
        ts = [t for t in times if a0 <= t < b0] if is_switching(P) else times
        if not ts:
            continue
        st, cams = stage_cams(P, name)
        tr = screen_track(st, cams[[min(P.n_frames - 1, int(t * FPS)) for t in ts]])
        wins += static_windows(ts, [tuple(x) for x in tr], starts, lambda t: _covered(P, t) or P.R.tb.in_fullcard(t) or in_terrain3d(P, t))
    out = [f"[static-camera] {a:.1f}~{b:.1f}초({b - a:.0f}초) 카메라가 멈추고 새 화면 요소도 없다 — 숏 mode drift(느린 궤도 훑기)·카드·사진으로 "
           f"화면을 바꾼다(rules camera.static_max_sec {C.static_max_sec:g}, UF-120)" for a, b in wins]
    full = screen_track(P.R.stage, P.cams)
    sp = speed(full, (), FPS)
    for k in P.keys:
        if k.mode != "drift":
            continue
        a, b = int(k.t * FPS), min(len(sp["pan"]), int((k.t + k.dur) * FPS))
        if b <= a:
            continue
        pan, zoom = float(sp["pan"][a:b].max()), float(sp["zoom"][a:b].max())
        if pan > C.drift_speed_max.pan_w_per_sec * 1.02 or zoom > C.drift_speed_max.zoom_per_sec * 1.02:
            out.append(f"[drift-too-fast] drift t={k.t:.1f}~{k.t + k.dur:.1f}초 pan {pan:.3f}화면 폭/초·zoom {zoom:.3f}/초 > "
                       f"{C.drift_speed_max.pan_w_per_sec}·{C.drift_speed_max.zoom_per_sec} — dur 를 늘리거나 이동 폭을 줄인다")
    return out


def route_speeds(P) -> list[tuple[dict, float, float]]:  # noqa: ANN001, N803
    """경로마다 (이벤트, 화면 길이 px, 평균 grow 속도 px/초) — 길이는 grow 가 끝나는 순간의 카메라로 잰다(설계 480p 좌표)."""
    out = []
    for e in P.events:
        if e["type"] != "route" or e.get("in_island") or not e.get("world_pts") or e.get("grow", 0) <= 0.05:
            continue
        t = min(P.plan.total, e["t0"] + e["grow"])
        v = _layer_view(P, t)
        pts = [v.to_screen(*p) for p in e["world_pts"]]
        n = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        out.append((e, n, n / e["grow"]))
    return out


def check_map_still(P) -> list[str]:  # noqa: ANN001, N803
    """[map-still] hard(v7.4.0 사용자 의견 UF-920 "지도가 멈춰있으면 안된다고 했잖아. 계속 천천히 움직여야해") — 느린 연속 흐름을 거는 테마
    (rules camera.ambient.themes)의 지도가 보이는 동안, 화면에 실제로 그려진 카메라의 이동 속도(가운데 이동 + 가장자리 확대 흐름, 설계 px/초)가
    min_speed_px_s 아래로 still_max_sec 넘게 이어지면 실패. 패널·전면 카드·암전으로 지도가 가려진 순간은 세지 않는다.
    [static-camera](UF-120)는 20초 창에 새 요소가 하나라도 있으면 통과했다 — 그 사이 지도 자체는 멈춰 있었다."""
    from engine.camera import ambient_spec, screen_track, speed, still_runs  # noqa: PLC0415

    out = []
    for a0, b0, name in stage_spans(P):
        st, cams = stage_cams(P, name)
        spec = ambient_spec(st)
        if spec is None or cams is None:
            continue
        f0, f1 = max(0, int(a0 * FPS)), min(P.n_frames, int(b0 * FPS))
        if f1 - f0 < 3:
            continue
        sp = speed(screen_track(st, cams[f0:f1]), (), FPS)
        px = sp["pan"] * W_OUT + sp["zoom"] * W_OUT / 2
        skip = [_covered(P, (f0 + i) / FPS) for i in range(len(px))]
        for i0, i1 in still_runs(px, FPS, spec.min_speed_px_s, spec.still_max_sec, skip):
            out.append(f"[map-still] {(f0 + i0) / FPS:.1f}~{(f0 + i1) / FPS:.1f}초 지도가 멈춰 있다(화면 이동 {float(px[i0:i1].max()):.2f} px/초 < {spec.min_speed_px_s:g}) — "
                       "지도는 이동 사이에도 계속 천천히 움직인다(rules camera.ambient, UF-920)")
    return out


def check_route_speed(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0241 §4(UF-123) — 경로 grow 평균 속도 > rules route_speed.grow_speed_max_px_s 면 hard.
    골든 기준 연출(story_geo_exempt — 사용자 합격본만, tests/test_story_geo 가 범위 강제)은 보지 않는다(합격 경로 75~217px/초, 바꾸면 골든 컷이 바뀐다)."""
    if P.cams is None or P.R.cache.get("story_geo_exempt"):
        return []
    lim = R_.route_speed.grow_speed_max_px_s
    return [f"[route-too-fast] 경로 {e.get('label') or 'route'!r} t={e['t0']:.1f} 화면 {n:.0f}px 를 {e['grow']:.1f}초에 — {v:.0f}px/초 > {lim:g}. "
            f"grow ≥ {n / lim:.1f}초로(문장이 짧으면 end 를 다음 문장까지)"
            for e, n, v in route_speeds(P) if v > lim]


@lru_cache(maxsize=4)
def _land_world(stage_key: tuple, to_world: Callable, from_world: Callable) -> object:  # noqa: ANN001
    from shapely.geometry import box  # noqa: PLC0415
    from shapely.ops import transform, unary_union  # noqa: PLC0415

    land = unary_union(list(_land_polygons().values()))
    if stage_key:   # 무대 경계(월드) → 경위도 상자로 먼저 자른다(극지방 투영 불가·속도)
        a, b = from_world(stage_key[0] - 1, stage_key[1] - 1), from_world(stage_key[2] + 1, stage_key[3] + 1)   # 월드 여백 1
        land = land.intersection(box(a["lon"], a["lat"], b["lon"], b["lat"]))
    else:
        land = land.intersection(box(-180, -80, 180, 84))   # 메르카토르는 극지방을 그리지 않는다
    return transform(lambda xs, ys, zs=None: tuple(zip(*(to_world(lon=x, lat=y) for x, y in zip(xs, ys)))), land)


def sea_ok_windows(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """숏 allow_sea(사유) 구간 — 그 숏 시각부터 다음 숏까지(v7.4.0 D-0242)."""
    from engine.direction import load_direction_doc, resolve_anchor  # noqa: PLC0415

    p = P.root / "direction.yaml"
    if not p.exists():
        return []
    shots = sorted(((resolve_anchor(s.at, P.R.tb), s.allow_sea) for s in load_direction_doc(p).shots), key=lambda x: x[0])
    return [(t, shots[i + 1][0] if i + 1 < len(shots) else P.plan.total) for i, (t, why) in enumerate(shots) if why]


def land_ratios(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """지도 프레임 육지 비율 [(t, 비율)] — rules camera.land_sample_sec 간격, 지도가 가려진 시각·기사·인용 전면 시각은 뺀다."""
    from shapely.geometry import box  # noqa: PLC0415

    st, cams = layer_stage(P)   # v7.4.0 R9 — 지도 무대(전환 영상은 지도가 렌더되는 시각만)
    land = _land_world(tuple(getattr(st, "bounds", ()) or ()), st.to_world, st.from_world)
    out = []
    t = 0.0
    while t < P.plan.total:
        if not (_covered(P, t) or _map_hidden(P, t) or any(e["type"] in ("article", "quote") and e["t0"] <= t <= e["t1"] for e in P.events)):
            v = View(st, cams[min(P.n_frames - 1, int(t * FPS))])
            r = box(v.x0, v.y1 - v.h, v.x0 + v.w, v.y1)
            out.append((round(t, 2), land.intersection(r).area / r.area))
        t += R_.camera.land_sample_sec
    return out


def check_sea_only(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0242(UF-125) — 지도 프레임 육지 비율 < rules camera.land_min_ratio 면 hard(숏 allow_sea 사유 구간 제외). 연속 구간은 한 줄."""
    if not _map_shown(P) or P.cams is None:
        return []
    lim, ok = R_.camera.land_min_ratio, sea_ok_windows(P)
    bad = [(t, r) for t, r in land_ratios(P) if r < lim and not any(a <= t < b for a, b in ok) and not in_terrain3d(P, t)]
    out, run = [], []
    for t, r in bad + [(math.inf, 1.0)]:
        if run and t - run[-1][0] > R_.camera.land_sample_sec * 1.5:
            out.append(f"[sea-only-frame] {run[0][0]:.0f}~{run[-1][0]:.0f}초 육지 비율 최소 {min(x[1] for x in run):.2f} < {lim:g} — 해안선 쪽으로 "
                       "중심을 옮기거나(육지·도시 라벨이 화면 한쪽에) 바다가 주제면 그 숏에 allow_sea 사유")
            run = []
        if t != math.inf:
            run.append((t, r))
    return out


def unit_ton_hits(events: list[dict]) -> list[tuple[str, str]]:
    """v7.4.0 D-0241 §3(UF-122) — 연출 문자열(카드·패널·마커·경로 이름표)에 숫자 뒤 t(rules data.unit_ton_pattern)가 남은 곳 [(이벤트 종류, 문자열)]."""
    pat = R_.data.unit_ton_pattern
    if not pat:
        return []
    rx = re.compile(pat)
    skip = {"type", "mid", "pid", "img", "flag", "press", "src", "col", "accent", "side", "kind", "icon", "theme", "place"}
    out: list[tuple[str, str]] = []

    def walk(o: object, typ: str) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in skip:
                    walk(v, typ)
        elif isinstance(o, (list, tuple)):
            for v in o:
                walk(v, typ)
        elif isinstance(o, str) and rx.search(o):
            out.append((typ, o))

    for e in events:
        walk(e, e["type"])
    return out


def badge_orphans(events: list[dict]) -> list[str]:
    """v7.4.0 D-0240 §4 — 국기 뱃지(kind flag)가 카드·인용(시간 겹침 ≥ 절반)이나 같은 시각 마커(rules layout_480p.badge.anchor_marker_deg 안)에
    붙지 않고 홀로 뜨면 warning. 규칙 flag_requires_anchor 가 꺼져 있으면 보지 않는다."""
    B = R_.layout_480p.badge  # noqa: N806
    if not B.flag_requires_anchor:
        return []
    out = []
    for b in events:
        if b["type"] != "badge" or b.get("kind") != "flag" or b.get("over_panel"):
            continue
        dur = max(1e-6, b["t1"] - b["t0"])
        held = any(c["type"] == "quote" and min(b["t1"], c["t1"]) - max(b["t0"], c["t0"]) >= dur / 2 for c in events)
        bw = b.get("world")   # 무대 월드 좌표(투영은 무대만, 15 P1) — 메르카토르 월드 단위 ≈ 경도 1°
        near = bw is not None and any(
            m["type"] == "marker" and m["t0"] < b["t1"] and m["t1"] > b["t0"] and m.get("world") is not None
            and math.dist(m["world"], bw) <= B.anchor_marker_deg for m in events)
        if not (held or near):
            out.append(f"[badge-orphan] 국기 뱃지 {b.get('label')!r}({str(b.get('flag')).upper()}) t={b['t0']:.1f} — 카드·인용·마커에 붙지 않고 홀로 뜬다. "
                       "빼고 country 강조·지명 라벨로 채운다(rules layout_480p.badge.flag_requires_anchor)")
    return out


def check_inset_clipped(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0240 §2 — 위성 인셋 원+출처 줄이 안전 영역(날짜 배지 아래·자막 띠 위·좌우 여백, engine.layers.flight.inset_safe)을
    벗어나면 hard(side_order 대체 자리까지 다 벗어남). 0.5초 간격, 인셋마다 첫 시각 한 줄."""
    from engine.layers.flight import inset_alpha, inset_box, inset_fits  # noqa: PLC0415

    if not _map_shown(P):
        return []
    out: list[str] = []
    for e in P.events:
        if e["type"] != "flight" or not e.get("inset"):
            continue
        t = e["t0"]
        while t <= e["t1"]:
            if inset_alpha(t, e) > 0.5:
                v = _layer_view(P, t)
                box = inset_box(e, *v.to_screen(*e["world"]), t)
                if not inset_fits(box):
                    out.append(f"[inset-clipped] 인셋 {e['inset'].get('mid')} t={t:.1f} 원·출처 줄이 안전 영역 밖(상자 {tuple(round(x) for x in box)}) — "
                               "카메라 구도를 넓히거나 표적이 화면 가장자리에 오지 않게 한다(rules flight.inset.side_order 대체 자리도 모두 밖)")
                    break
            t += 0.5
    return out


def inset_centers(P, e: dict) -> list[tuple[int, float, float]]:  # noqa: ANN001, N803
    """인셋이 보이는 프레임마다 (프레임, 원 중심 x, y) — 렌더와 같은 inset_box(궤적 포함)."""
    from engine.layers.flight import inset_alpha, inset_box  # noqa: PLC0415

    out = []
    for i in range(max(0, int(e["t0"] * FPS)), min(P.n_frames, int(e["t1"] * FPS) + 1)):
        t = i / FPS
        if inset_alpha(t, e) > 0:
            x, y, w, h = inset_box(e, *_layer_frame(P, i).to_screen(*e["world"]), t)
            out.append((i, x + w / 2, y + h / 2))
    return out


def check_inset_jump(P) -> list[str]:  # noqa: ANN001, N803
    """[inset-jump] hard(v7.4.0 back_and_forth D-0300, 사용자 의견 UF-146 "위성사진을 보여주는 동그라미가 한순간 위치를 옮기고 사라져") —
    위성 인셋 원 중심의 연속 프레임 간 이동이 rules flight.inset.jump_px_max 를 넘으면 실패(자리 옮김은 move_sec 보간만)."""
    if not _map_shown(P) or P.cams is None:
        return []
    mx = R_.flight.inset.jump_px_max
    out = []
    for e in P.events:
        if e["type"] != "flight" or not e.get("inset"):
            continue
        c = inset_centers(P, e)
        for (fa, xa, ya), (fb, xb, yb) in zip(c, c[1:]):
            d = math.hypot(xb - xa, yb - ya)
            if fb == fa + 1 and d > mx:
                out.append(f"[inset-jump] 인셋 {e['inset'].get('mid')} t={fb / FPS:.2f} 원이 한 프레임에 {d:.0f}px 이동 > {mx:g} — 자리는 등장 때 고정, 옮기면 보간(D-0300)")
                break
    return out


def check_inset_side_change(P) -> list[str]:  # noqa: ANN001, N803
    """[inset-side-change] warning(v7.4.0 D-0300) — 인셋 자리가 바뀐 횟수(보간 이동). 카메라 구도로 줄일 수 있는지 사람이 본다."""
    return [f"[inset-side-change] 인셋 {e['inset'].get('mid')} 자리 {len(e['inset_track']['moves'])}번 옮김 "
            + ", ".join(f"t={f / FPS:.1f} {a}→{b}({mf / FPS:.2f}초)" for f, a, b, mf in e["inset_track"]["moves"])
            for e in P.events if e["type"] == "flight" and (e.get("inset_track") or {}).get("moves")]


def check_badge_clipped(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0244 — 지도 뱃지 원(R)이 안전 영역(인셋과 같은 여백 flight.inset.safe_margin_px: 화면 가장자리·자막 띠 위·날짜 배지 상자와
    겹치지 않음)을 벗어나거나, 위 가장자리 보정(edge_nudge 아래로)에 기대 화면 안에 붙어 있으면 hard — 앵커가 화면 위끝에 걸치면 보정이
    앵커 위치에 따라 꺼져 원이 반쯤 잘린다(offscreen 이 통과시킨 결함). 윗변은 날짜 배지 상자만 막고 좌우 보정은 허용한다 — 골든 v3
    인물 뱃지(상단·좌측 가장자리, 사용자 합격)가 그렇게 놓였기 때문. 위치는 렌더러와 같은 place_badge(가장자리 보정·카드 회피·고정 이동) 뒤.
    0.25초 간격+끝 프레임, 알파 > 0.5, 뱃지마다 첫 시각 한 줄."""
    from engine.layers.badges import badge_box, badge_R, edge_nudge, place_badge, screen_xy  # noqa: PLC0415
    from engine.framing import default_reserve  # noqa: PLC0415
    from engine.layers.flight import F as FL  # noqa: PLC0415
    from engine.reserved import card_zones  # noqa: PLC0415
    from engine.style import BADGE  # noqa: PLC0415
    from engine.timebase import window  # noqa: PLC0415

    if not _map_shown(P):
        return []
    m = FL.inset.safe_margin_px
    sx0, sy0, sx1, sy1 = m, m, W_OUT - m, R_.layout_480p.reserved_zones.subtitle.y_from - m
    db = default_reserve()[0]
    db = (db[0] - m, db[1], db[2], db[3] + m)
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    for e in P.events:
        if e["type"] != "badge" or e.get("over_panel"):
            continue
        ts = [e["t0"] + k * 0.25 for k in range(int((e["t1"] - e["t0"]) / 0.25) + 1)] + [e["t1"] - 1.0 / FPS]   # 끝 프레임까지(D-0244: 끝에 걸림)
        for t in ts:
            if window(t, e["t0"], e["t1"], BADGE.fade_in_sec, BADGE.fade_out_sec) > 0.5 and not _covered(P, t):
                v = _layer_view(P, t)
                x, y = screen_xy(e, v)
                dx, dy, ka = place_badge(ctx, e, x, y, t, card_zones(ctx, P.events, t))
                ey = edge_nudge(badge_box(ctx, e, x, y, t), x, y)[1]   # 위 가장자리에서 아래로 민 보정 = 앵커가 화면 위끝에 걸침(D-0244)
                cx, cy, r = x + dx, y + dy, badge_R(e, t)
                on_date = cx + r > db[0] and cy - r < db[3]
                if ka > 0.5 and (cx - r < sx0 or cy - r < sy0 or cx + r > sx1 or cy + r > sy1 or on_date or (ey > 0 and cy - ey - r < sy0)):
                    out.append(f"[badge-clipped] 뱃지 {e.get('flag') or e.get('kind')} '{e.get('label', '')}' t={t:.1f} 원이 안전 영역 밖"
                               f"{'(위 가장자리 보정에 기댐)' if ey > 0 and cy - ey - r < sy0 else ''}(중심 {cx:.0f},{cy:.0f} R {r:.0f}, 영역 {tuple(round(q) for q in (sx0, sy0, sx1, sy1))}, 날짜 배지 {tuple(round(q) for q in db)}) — 앵커를 화면 안쪽 육지로 옮기거나 구도를 넓힌다")
                    break
    return out


# v7.4.0 D-0245(UF-126 "그래프들 왜 다 사라졌어?") — 지정 시리즈·이전 승인 데이터 패널의 조용한 드롭 금지(P6)
def data_records(events: list[dict]) -> set[str]:
    """연출 이벤트가 그리는 데이터 레코드 id — 패널 series[].record·record, series 레이어 series_id."""
    out: set[str] = set()
    for e in events:
        if e.get("type") not in ("panel", "series"):
            continue
        for k in ("record", "series_id"):
            if isinstance(e.get(k), str):
                out.add(e[k])
        for ser in e.get("series") or []:
            if isinstance(ser, dict) and ser.get("record"):
                out.add(ser["record"])
    return out


def order_series(proj: "Path | None") -> list[str]:
    """프로젝트 주문 order.yaml data.series(구조 필드) — 연출이 패널로 그려야 하는 시리즈. 주문이 없으면 []."""
    if proj is None:
        return []
    from genres.load import load_order  # noqa: PLC0415

    o = load_order(proj)
    return list(o.data.series) if o is not None else []


def prior_panel_records(proj: "Path | None") -> set[str]:
    """이전 승인 연출(track_v*/direction.yaml)의 데이터 패널 레코드. 연출 초안(direction.v1.yaml 등)은 승인본이 아니라 보지 않는다."""
    import yaml  # noqa: PLC0415

    if proj is None:
        return set()
    out: set[str] = set()
    for f in sorted(proj.glob("track_v*/direction.yaml")):
        out |= data_records([e for e in yaml.safe_load(f.read_text(encoding="utf-8")).get("events", []) if e.get("type") == "panel"])
    return out


def _dropped(drops: list[dict]) -> set[str]:
    return {d["record"] for d in drops or [] if d.get("record") and (d.get("reason") or "").strip()}


def series_unused(want: list[str], events: list[dict], drops: list[dict]) -> list[str]:
    have, skip = data_records(events), _dropped(drops)
    return [r for r in want if r not in have and r not in skip]


def panels_dropped(prior: set[str], events: list[dict], drops: list[dict]) -> list[str]:
    have, skip = data_records(events), _dropped(drops)
    return sorted(r for r in prior if r not in have and r not in skip)


def check_series_unused(P) -> list[str]:  # noqa: ANN001, N803
    """[series-unused] hard — order.yaml data.series 의 시리즈가 연출 어느 패널에도 없다(direction drops 사유만 예외)."""
    miss = series_unused(order_series(P.root), P.events, P.R.cache.get("direction_drops", []))
    return [f"[series-unused] 주문 시리즈 {r} 를 그리는 패널이 없다 — 패널(dual_line 등 series.record)로 그리거나 direction.yaml drops 에 "
            f"record·사유를 적는다(UF-126)" for r in miss]


def check_panel_dropped(P) -> list[str]:  # noqa: ANN001, N803
    """[panel-dropped] hard — 이전 승인 연출(track_v*)에 있던 데이터 패널 레코드가 새 연출에 없다(direction drops 사유만 예외)."""
    miss = panels_dropped(prior_panel_records(P.root), P.events, P.R.cache.get("direction_drops", []))
    return [f"[panel-dropped] 이전 승인 연출의 데이터 패널 {r} 가 새 연출에 없다 — 다시 넣거나 direction.yaml drops 에 사유(UF-126)" for r in miss]


# v7.4.0 D-0248·D-0249 — 덮개 종류는 rules qa_checks.card_over_panel.cover_types·cover_types_on_data_panels(P3)


def panel_box() -> tuple[float, float, float, float]:
    """패널 상자(설계 좌표) — 화면 가운데 panel.min_screen_use 폭, 제목 위 ~ 자막 띠 위. 모든 kind 공통(보수값)."""
    pl = R_.layout_480p.panel
    m = W_OUT * (1 - pl.min_screen_use) / 2
    return m, pl.title_y - pl.title_size, W_OUT - m, R_.layout_480p.reserved_zones.subtitle.y_from


def placed_media_box(e: dict, media_assets: "dict | None") -> "list[tuple] | None":
    """배치된 사진·영상(x·y·w)의 제자리 상자. 배치가 없거나 레코드가 없으면 None(화면 덮개로 본다)."""
    from engine.media_plan import media_box  # noqa: PLC0415

    if e["type"] in ("photo", "clip") and "x" in e and media_assets and e.get("mid") in media_assets:
        return [tuple(media_box(e, media_assets))]
    return None


def cards_over_panel(events: list[dict], boxes: "Callable[[dict], list[tuple] | None]",
                     media_boxes: "Callable[[dict], list[tuple] | None] | None" = None) -> list[tuple[dict, dict, float]]:
    """(덮는 요소, 패널, 겹친 시작 시각). boxes(e) = 그 요소의 제자리 화면 상자들(None = 화면 전체 덮개로 본다).
    media_boxes(e) = versus 패널 위 사진·영상의 제자리 상자(v7.4.0 D-0629 §3, 없으면 화면 덮개)."""
    cfg = R_.qa_checks.card_over_panel
    if cfg is None:
        return []
    fade = R_.layout_480p.panel.fade_sec
    pad = cfg.panel_pad_px
    px0, py0, px1, py1 = panel_box()
    out = []
    for p in (e for e in events if e["type"] == "panel"):
        a, b = p["t0"] + fade, p["t1"] - fade
        kinds = set(cfg.cover_types) | (set(cfg.cover_types_on_data_panels) if data_records([p]) else set())
        versus_media = set()
        if p.get("kind") == "versus":
            kinds.discard("badge")   # badge_over_panel 이 보고한다(중복 없음)
            versus_media = set(cfg.cover_types_on_versus_panels) - kinds
            kinds |= versus_media
        wins = [(a, b, (px0, py0, px1, py1))]
        if p.get("kind") == "versus" and p.get("half_left_from") is not None:   # v7.4.0 D-0629 §3 — 왼쪽 모음 뒤 패널 상자
            from engine.panels.versus import VS, half_box  # noqa: PLC0415

            hs = p["half_left_from"] + VS.half_left.move_sec
            wins = [(a, min(b, hs), (px0, py0, px1, py1)), (max(a, hs), b, half_box())]
        for e in events:
            if e["type"] not in kinds:
                continue
            for wa, wb, (qx0, qy0, qx1, qy1) in wins:
                ov = min(wb, e["t1"]) - max(wa, e["t0"])
                if ov <= cfg.min_overlap_sec:
                    continue
                bx = (media_boxes(e) if media_boxes else None) if e["type"] in versus_media else boxes(e)
                if bx is None or any(x0 < qx1 + pad and x1 > qx0 - pad and y0 < qy1 + pad and y1 > qy0 - pad for x0, y0, x1, y1 in bx):
                    out.append((e, p, max(wa, e["t0"])))
                    break
    return out


def check_card_over_panel(P) -> list[str]:  # noqa: ANN001, N803
    """[card-over-panel] hard(v7.4.0 D-0248·UF-129) — 패널이 떠 있는 동안 카드·기사·사진 등이 패널 상자를 덮는다. 연출에서 패널 앞에 끝내거나 뒤에 시작."""
    from engine.cascade import cascade_boxes  # noqa: PLC0415
    from engine.reserved import card_box  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))

    def boxes(e: dict) -> "list[tuple] | None":
        if e["type"] == "primitive":
            return [tuple(card_box(ctx, e))]
        if e["type"] == "cascade":
            return [tuple(b) for t in (e["t0"] + 1.0, (e["t0"] + e["t1"]) / 2) for b in cascade_boxes(t, e)]
        return None   # 기사·인용·사진·영상·컷아웃·뱃지 = 화면 덮개로 본다(시간 겹침, D-0249)

    return [f"[card-over-panel] {e['type']} {e.get('tag') or e.get('mid') or e.get('title') or ''!s} t={t:.1f} — 패널 {p.get('kind')} {p.get('title')!r} 위. "
            "패널 앞에 끝내거나 뒤에 시작한다(UF-129). versus 패널이면 두 기둥을 다 보이게 한다(D-0629 §3, C0 같은 무게)"
            for e, p, t in cards_over_panel(P.events, boxes, lambda e: placed_media_box(e, P.R.assets.media_assets))] + [
        f"[card-over-panel] {e['type']} {e.get('tag') or e.get('label') or e.get('mid') or e.get('title') or ''!s} t={t:.1f} — 시간축 틀 안 시리즈 레인 "
        f"{lane} 위({ov:.1f}초). 사건 레인·틀 밖 자리로 옮기거나 뺀다(UF-129, D-0259)" for e, lane, t, ov in timeline_lanes_covered(P)]


TIMELINE_COVER_STEP_SEC = 0.1   # 시간축 틀 덮개 표본 간격(label_hidden 과 같은 값)


def timeline_cover_box(P, ctx: cairo.Context, e: dict, t: float) -> "list[tuple] | None":  # noqa: ANN001, N803
    """시간축 주 무대에서 덮개의 제자리 화면 상자(설계 px). None = 화면 덮개로 본다(컷아웃 — D-0249 와 같은 보수값)."""
    from engine.cascade import cascade_boxes  # noqa: PLC0415
    from engine.media_plan import media_box  # noqa: PLC0415
    from engine.reserved import card_box  # noqa: PLC0415

    if e["type"] == "primitive":
        return [tuple(card_box(ctx, e))]
    if e["type"] == "cascade":
        return [tuple(b) for b in cascade_boxes(t, e)]
    if e["type"] in ("photo", "clip") and "x" in e and e.get("mid") in P.R.assets.media_assets:
        return [tuple(media_box(e, P.R.assets.media_assets))]
    if e["type"] == "badge":
        r = place_over(P, ctx, e, t)
        return [] if r is None else [r[1]]
    return None


def series_lane_rects(P, t: float) -> list[tuple[str, tuple]]:  # noqa: ANN001, N803
    """시각 t 에 레코드가 그려지는 시리즈 레인의 화면 상자 — x = 틀 좌우, y = 레인 띠(시간축 주 무대에 틀이 있을 때만)."""
    st = P.R.stage
    if st.name == "timeline":
        if getattr(st, "frame", None) is None:
            return []
        lanes = list(dict.fromkeys(e["lane"] for e in P.events if e.get("type") == "series" and e.get("lane") and e["t0"] <= t <= e["t1"]))
        if not lanes:
            return []
        fx, _, fw, _ = st.frame
        v = View(st, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
        return [(ln, (fx, st.lane_screen(v, st.lane_index(ln))[0], fx + fw, st.lane_screen(v, st.lane_index(ln))[1])) for ln in lanes]
    chart = (getattr(P.R, "cache", None) or {}).get("island_chart")   # v7.4.0 — 차트 아일랜드도 같은 장치(C12 §3, UF-129)
    isl = next((e for e in P.events if e.get("type") == "island" and e.get("kind") == "chart" and e["t0"] <= t <= e["t1"]), None)
    if not chart or isl is None:
        return []
    from engine.island import chart_view, island_box  # noqa: PLC0415

    bx, by, bw, bh = island_box(isl)
    cst = chart["stage"]
    v = chart_view(chart, t, (bx, by, bw, bh))
    lanes = list(dict.fromkeys(e["lane"] for e in chart["events"] if e.get("type") == "series" and e.get("lane") and e["t0"] <= t <= e["t1"]))
    out = []
    for ln in lanes:
        top, bot = cst.lane_screen(v, cst.lane_index(ln))
        out.append((ln, (bx, by + top, bx + bw, by + bot)))
    return out


def timeline_lanes_covered(P, boxes: "Callable[[dict, float], list[tuple] | None] | None" = None) -> list[tuple[dict, str, float, float]]:  # noqa: ANN001, N803
    """(덮개, 시리즈 레인, 처음 겹친 시각, 겹친 시간) — v7.4.0 D-0259(UF-129 미보호 경로). 덮개 = rules
    qa_checks.card_over_panel.timeline_frame_cover_types, 시간 겹침 > min_overlap_sec 이면 보고. 사건 레인(레코드 없음)은 허용.
    boxes(e, t) = 덮개 제자리 상자(기본 timeline_cover_box)."""
    cfg = R_.qa_checks.card_over_panel
    if cfg is None or not cfg.timeline_frame_cover_types or chart_world(P) is None:
        return []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    pad = cfg.panel_pad_px
    out = []
    for e in P.events:
        if e["type"] not in cfg.timeline_frame_cover_types:
            continue
        hits: dict[str, list[float]] = {}
        t = e["t0"]
        while t <= e["t1"]:
            bx = boxes(e, t) if boxes else timeline_cover_box(P, ctx, e, t)
            for ln, (x0, y0, x1, y1) in series_lane_rects(P, t):
                if bx is None or any(a < x1 + pad and c > x0 - pad and b < y1 + pad and d > y0 - pad for a, b, c, d in bx):
                    hits.setdefault(ln, []).append(t)
            t += TIMELINE_COVER_STEP_SEC
        for ln, ts in hits.items():
            ov = len(ts) * TIMELINE_COVER_STEP_SEC
            if ov > cfg.min_overlap_sec:
                out.append((e, ln, ts[0], ov))
    return out


# v7.4.0 D-0250(UF-130 "기사 조판과 자막 나래이션이 다름") — 기사 카드 매체 ↔ 그 구간 문장의 매체 이름
def _outlet_pat(name: str) -> "re.Pattern[str]":
    return re.compile(rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])" if re.search("[A-Za-z]", name) else re.escape(name))


def outlet_of(asset: dict) -> "str | None":
    """미디어 레지스트리 기사 → 매체 id(rules qa_checks.outlet_names — url 도메인 우선, 다음 credit_author 이름)."""
    from urllib.parse import urlparse  # noqa: PLC0415

    host = urlparse(asset.get("url") or "").netloc.lower()
    who = asset.get("credit_author") or asset.get("author") or ""
    for oid, o in R_.qa_checks.outlet_names.items():
        if any(host == d or host.endswith("." + d) for d in o.domains):
            return oid
    for oid, o in R_.qa_checks.outlet_names.items():
        if any(_outlet_pat(n).search(who) for n in o.names):
            return oid
    return None


def outlets_named(text: str) -> set[str]:
    return {oid for oid, o in R_.qa_checks.outlet_names.items() if any(_outlet_pat(n).search(text) for n in o.names)}


def outlet_mismatches(events: list[dict], sentences: list[tuple[str, float, float, str]], assets: dict) -> list[tuple[dict, str, set, "str | None"]]:
    """(기사 이벤트, 문장 sid, 문장에 나온 매체, 카드 매체) — 문장이 매체를 말하는데 카드 매체가 그 안에 없을 때."""
    lim = R_.qa_checks.outlet_min_overlap_sec
    out = []
    for e in events:
        if e.get("type") != "article" or not e.get("mid"):
            continue
        card = outlet_of(assets.get(e["mid"]) or {})
        for sid, a, b, text in sentences:
            if min(b, e["t1"]) - max(a, e["t0"]) < lim:
                continue
            named = outlets_named(text)
            if named and card not in named:
                out.append((e, sid, named, card))
    return out


def check_article_outlet(P) -> list[str]:  # noqa: ANN001, N803
    """[article-outlet-mismatch] hard — 기사 카드가 떠 있는 문장이 다른 매체를 말한다(UF-130)."""
    from engine.media_registry import cached_registry  # noqa: PLC0415

    reg = {k: v.model_dump() for k, v in cached_registry().items()}
    sents = [(s.sid, s.t0, s.t1, s.text) for s in P.plan.sentences]
    return [f"[article-outlet-mismatch] 기사 {e['mid']}(매체 {card or '미등재'}) — {sid} 문장은 {', '.join(sorted(named))} 를 말한다. "
            "그 매체의 기사로 바꾸거나 매체 이름이 없는 문장으로 옮긴다(UF-130)" for e, sid, named, card in outlet_mismatches(P.events, sents, reg)]


def check_press_credit(P, times: list[float], drawn: list[tuple[str, float, str | None, str]]) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0240 §3 — 기사 카드 press 가 공식 사진(A)이면 자료사진 출처 줄이 있어야 한다(G4 자료사진 표기). 출처 줄을 만들 수 없거나
    (규칙 article_card.press_photo_credit 없음) 프레스 사진이 보이는 프리뷰 컷에 그 줄이 그려지지 않았으면 hard."""
    from engine.layers.article import article_phase, press_photo_credit_text  # noqa: PLC0415
    from engine.media_registry import cached_registry  # noqa: PLC0415
    from engine.style import ARTICLE  # noqa: PLC0415

    out: list[str] = []
    for e in P.events:
        if e["type"] != "article" or not e.get("press"):
            continue
        a = cached_registry().get(e["press"])
        if a is None or a.press_of is not None:
            continue
        s = press_photo_credit_text(e) if ARTICLE.press_photo_credit is not None else None
        if not s:
            out.append(f"[press-credit-missing] 기사 {e['mid']} press {e['press']} — 자료사진 출처 줄을 만들 수 없다(rules article_card.press_photo_credit)")
            continue
        for t in times:
            if article_phase(t, e)[0] > 0.5 and not any(lab == f"t={t:.2f}" and txt == s for lab, _, _, txt in drawn):
                out.append(f"[press-credit-missing] 기사 {e['mid']} t={t:.2f} press 사진에 출처 줄 {s!r} 이 그려지지 않았다")
                break
    return out


def check_inset_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0229 §2.7·§2.10(UF-107, v1 관찰 "인셋 출처 줄과 마커 라벨 겹침") — 위성 인셋 원+출처 줄이 마커·경로 이름표나
    (카드가 떠 있을 때) 카드 자리·날짜 배지와 겹치면 warning. 0.5초 간격, 인셋마다 첫 시각 한 줄. 자리는 inset.side(대각 포함)로 옮긴다."""
    from engine.framing import default_reserve  # noqa: PLC0415
    from engine.layers.flight import F as FL  # noqa: PLC0415
    from engine.layers.flight import inset_alpha, inset_box  # noqa: PLC0415

    if not _map_main(P):
        return []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    for e in P.events:
        if e["type"] != "flight" or not e.get("inset"):
            continue
        t, hit = e["t0"], None
        while t <= e["t1"] and hit is None:
            if inset_alpha(t, e) > 0.5:
                v = _layer_view(P, t)
                x, y, w, h = inset_box(e, *v.to_screen(*e["world"]), t)
                box = (x, y, x + w, y + h + FL.inset.caption_dy)
                for name, b in _place_label_boxes(ctx, P, v, t) + [("날짜 자리", b) for b in default_reserve(card=False)]:
                    if _overlap_px(box, b) > 0:
                        hit = (t, name)
                        break
            t += 0.5
        if hit is not None:
            out.append(f"[inset-overlap] 위성 인셋 {e['inset'].get('mid')} t={hit[0]:.1f} 가 {hit[1]!r} 와 겹침 — inset.side 를 빈 쪽(대각 포함)으로")
    return out


from script.lint import tempo_density  # noqa: E402 — v7.4.0(원고·검사 같은 함수)


def check_unit_glyph_font(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0229 §2.4(UF-111) — display 글꼴(GmarketSans)로 그린 문자열에 라틴 소문자가 남으면 hard(십자형 t).
    단위 꼬리는 typography.unit_split 이 rules fonts.unit_font 로 떼어 그린다. 기록 = 프리뷰 컷마다 typography.DISP_LATIN."""
    seen: dict[str, str] = {}
    for lab, s in P.R.cache.get("disp_latin") or []:
        seen.setdefault(s, lab)
    return [f"[unit-glyph-font] {lab} display 글꼴 문자열 {s[:40]!r} 에 라틴 소문자 — 단위는 숫자 뒤 꼬리로 두거나(unit_font) 한글로 쓴다(UF-111)"
            for s, lab in seen.items()]


def check_card_exposure(P) -> list[str]:  # noqa: ANN001, N803
    """기사·인용 카드 완전 노출(v5.21.10 D-0191 §1-2) — 그리기와 같은 구간 함수(article_full_span·quote_full_span)로
    완전 불투명 구간 < qa_checks.card_full_exposure_min_sec 이면 카드마다 한 줄."""
    from engine.layers.article import article_full_span  # noqa: PLC0415
    from engine.quote import quote_full_span  # noqa: PLC0415

    span = {"article": article_full_span, "quote": quote_full_span}
    out = []
    for e in sorted(P.events, key=lambda e: e["t0"]):
        if e["type"] not in span:
            continue
        a, b = span[e["type"]](e)
        if b - a < QA.card_full_exposure_min_sec:
            name = e.get("mid") or e.get("speaker") or ""
            out.append(f"[card-exposure] {e['type']} {name} 완전 노출 {max(0.0, b - a):.2f}초 < {QA.card_full_exposure_min_sec} "
                       f"(t0 {e['t0']:.2f} ~ t1 {e['t1']:.2f}) — 끝을 다음 문장까지 늘리거나 시작을 앞당긴다")
    return out


def element_full_span(e: dict) -> tuple[float, float]:
    """v7.4.0 D-0462(UF-171) — 요소가 완전히 보이는 구간(페이드 뺀 구간). 그리기와 같은 등장·퇴장 값을 쓴다."""
    from engine.layers.article import article_full_span  # noqa: PLC0415
    from engine.layers.badges import BADGE  # noqa: PLC0415
    from engine.quote import quote_full_span  # noqa: PLC0415
    from engine.style import ELEM  # noqa: PLC0415

    ty = e["type"]
    if ty == "article":
        return article_full_span(e)
    if ty == "quote":
        return quote_full_span(e)
    if ty == "badge":
        return e["t0"] + BADGE.fade_in_sec, e["t1"] - BADGE.fade_out_sec
    fi, fo = ELEM[ty] if ty in ELEM else (0.0, 0.0)
    return e["t0"] + fi, e["t1"] - fo


def _elem_name(e: dict) -> str:
    return str(e.get("mid") or e.get("pid") or e.get("speaker") or e.get("label") or "")


def check_element_hold(P) -> list[str]:  # noqa: ANN001, N803
    """[element-hold] hard(v7.4.0 back_and_forth D-0462, 사용자 의견 UF-171 "뜨자마자 사라지는것들이 너무 많아") — rules qa_checks.element_hold.types
    요소의 완전 노출(페이드 뺀 구간)이 min_full_sec 미만이면 요소마다 한 줄. 콘티 판·프리뷰·전편 같은 키(C12-3)."""
    EH = QA.element_hold  # noqa: N806
    out = []
    for e in sorted(P.events, key=lambda e: e["t0"]):
        if e["type"] not in EH.types:
            continue
        a, b = element_full_span(e)
        if b - a < EH.min_full_sec:
            out.append(f"[element-hold] {e['type']} {_elem_name(e)!r} 완전 노출 {max(0.0, b - a):.2f}초 < {EH.min_full_sec:g} "
                       f"(t0 {e['t0']:.2f} ~ t1 {e['t1']:.2f}) — 끝을 다음 문장까지 늘리거나 시작을 앞당기고, 자리가 없으면 빼고 media_notes 에 사유(UF-171)")
    return out


def check_panel_part_hold(P) -> list[str]:  # noqa: ANN001, N803
    """[panel-part-hold] hard(v7.4.0 사용자 의견 UF-917 "글씨가 나오자 마자 다음 씬으로 넘어가 사라짐"·UF-919 "네번째 항목이 나오자 마자 다음 씬으로 넘어가") —
    패널·프리미티브 안에서 따로 나타나는 부분이 완전히 보인 뒤 패널이 사라지기 시작할 때까지 rules qa_checks.panel_part_hold.min_sec 미만이면 부분마다 한 줄.
    [element-hold](UF-171)는 요소 전체만 본다 — 이 검사는 그 안에서 늦게 나타나는 부분을 본다. 모든 렌더 경로 같은 키(C12-3)."""
    from engine.panel_parts import part_holds  # noqa: PLC0415

    lo = QA.panel_part_hold.min_sec
    out = []
    for e in sorted(P.events, key=lambda e: e["t0"]):
        for name, hold in part_holds(e):
            if hold < lo:
                what = e.get("title") or e.get("kind") or e.get("id") or e["type"]
                out.append(f"[panel-part-hold] {e['type']} {what!r} 의 {name} — 완전히 보인 뒤 {max(0.0, hold):.2f}초 만에 사라지기 시작한다(하한 {lo:g}초, "
                           f"t0 {e['t0']:.2f} ~ t1 {e['t1']:.2f}). 패널 끝을 늦추거나 그 부분을 앞당긴다(UF-917)")
    return out


def _box(e: dict, aspect: float) -> "tuple[float, float, float, float] | None":
    if not all(k in e for k in ("x", "y", "w")):
        return None
    return float(e["x"]), float(e["y"]), float(e["x"]) + float(e["w"]), float(e["y"]) + float(e["w"]) * aspect


def check_media_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """[media-overlap] hard(v7.4.0 back_and_forth D-0462, 사용자 의견 UF-172 "사진 템플릿이 … 제목에 묻혀 사라졌어") — 앞 요소(cover_types)가
    완전 노출 qa_checks.element_hold.min_full_sec 를 채우기 전에 뒤 요소가 덮으면 실패. 전면(full_types)은 늘 덮고, 상자(box_types)는 상자가 겹칠 때만."""
    MO, EH = QA.media_overlap, QA.element_hold  # noqa: N806
    evs = sorted((e for e in P.events if e["type"] in set(MO.cover_types) | set(MO.full_types) | set(MO.box_types)), key=lambda e: e["t0"])
    out = []
    for i, a in enumerate(evs):
        if a["type"] in MO.full_types:   # 전면 카드가 떠 있는 동안 시작한 요소는 그 아래에 깔린다(UF-172 act1_7 사진)
            for b in evs[i + 1:]:
                if b["type"] in MO.cover_types and b["t0"] < a["t1"] - 1e-6:
                    out.append(f"[media-overlap] {b['type']} {_elem_name(b)!r}({b['t0']:.2f}~) 가 {a['type']} {_elem_name(a)!r}"
                               f"({a['t0']:.2f}~{a['t1']:.2f}) 이 떠 있는 동안 시작해 덮인다 — 전면 카드가 끝난 뒤로 옮기거나 앞으로 당긴다(UF-172)")
        if a["type"] not in MO.cover_types:
            continue
        fa0, fa1 = element_full_span(a)
        for b in evs[i + 1:]:
            if b is a or b["t0"] >= fa1:
                continue
            if b["type"] in MO.full_types:
                pass
            elif b["type"] in MO.box_types and a["type"] in MO.box_types:
                ba, bb = _box(a, MO.box_aspect), _box(b, MO.box_aspect)
                if ba is None or bb is None or not (ba[0] < bb[2] and bb[0] < ba[2] and ba[1] < bb[3] and bb[1] < ba[3]):
                    continue
            else:
                continue
            seen = b["t0"] - fa0
            if seen < EH.min_full_sec:
                out.append(f"[media-overlap] {a['type']} {_elem_name(a)!r}({a['t0']:.2f}~) 이 완전 노출 {max(0.0, seen):.2f}초 만에 "
                           f"{b['type']} {_elem_name(b)!r}({b['t0']:.2f}~)에 덮인다(< {EH.min_full_sec:g}) — 앞 요소를 먼저 끝내거나 뒤 요소를 늦춘다(UF-172)")
    return out


def media_sentence_span_hits(events: list[dict], sents: list[tuple[str, float, float, "str | None"]]) -> list[str]:
    """[media-sentence-span] 순수 판정(v7.4.0 D-0470, UF-173) — sents = (sid, t0, t1, date) 시각순. 앵커 = 완전 노출 가운데 시각의 문장."""
    MS = QA.media_sentence_span  # noqa: N806
    out = []
    for e in sorted((e for e in events if e["type"] in MS.types), key=lambda e: e["t0"]):
        a, b = element_full_span(e)
        mid = (a + b) / 2
        anchor = next((s for s in reversed(sents) if s[1] - 1e-6 <= mid), sents[0] if sents else None)
        if anchor is None or anchor[3] is None:
            continue
        for sid, s0, s1, date in sents:
            if date is None or date == anchor[3]:
                continue
            ov = min(e["t1"], s1) - max(e["t0"], s0)
            if ov > MS.tol_sec:
                out.append(f"[media-sentence-span] {e['type']} {_elem_name(e)!r}({e['t0']:.2f}~{e['t1']:.2f}) 앵커 {anchor[0]}({anchor[3]}) 인데 "
                           f"날짜가 다른 {sid}({date})와 {ov:.2f}초 겹친다(> {MS.tol_sec:g}) — 늘리지 말고 주제 맞는 문장으로 옮기거나 뺀다(UF-173)")
    return out


def map_opening_hits(events: list[dict], first_t1: float) -> list[str]:
    """[map-opening] 순수 판정(v7.4.0 D-0470, UF-173)."""
    MO = QA.map_opening  # noqa: N806
    lim = first_t1 + MO.after_first_sentence_sec
    return [f"[map-opening] {e['type']} {_elem_name(e)!r} t0 {e['t0']:.2f}초 < 첫 문장 끝 {lim:.2f}초 — 첫 화면은 지도(경로·마커)부터(UF-173)"
            for e in sorted(events, key=lambda e: e["t0"]) if e["type"] in MO.types and e["t0"] < lim]


def map_cover_share_worst(events: list[dict], total: float, title_end: float = 0.0) -> tuple[float, float]:
    """[map-cover-share] 순수 판정(v7.4.0 D-0470, UF-173) — (가장 높은 창 덮임 비율, 그 창 시작 초). 패널이 떠 있는 시각은 지도 무대가 아니다."""
    MC = QA.map_cover_share  # noqa: N806
    covers = [e for e in events if e["type"] in MC.types]
    panels = [(e["t0"], e["t1"]) for e in events if e["type"] == "panel"]
    n = int(total / MC.step_sec)
    w = np.zeros(max(n, 1))
    for i in range(n):
        t = i * MC.step_sec
        if (MC.exempt_before_title and t < title_end) or any(a <= t < b for a, b in panels):
            continue
        w[i] = max((1.0 if (e["type"] in MC.full_types or float(e.get("w") or 0) >= MC.center_min_w) else MC.partial_weight
                    for e in covers if e["t0"] <= t < e["t1"]), default=0.0)
    k = max(1, int(round(MC.window_sec / MC.step_sec)))
    if n <= k:
        return float(w.sum() * MC.step_sec / MC.window_sec), 0.0
    cs = np.concatenate([[0.0], np.cumsum(w)])
    sums = cs[k:] - cs[:-k]
    i = int(np.argmax(sums))
    return float(sums[i] * MC.step_sec / MC.window_sec), i * MC.step_sec


def credit_garbled_hits(fields: list[tuple[str, str]]) -> list[str]:
    """[credit-garbled] 순수 판정(v7.4.0 D-0470, RIGHTS-AP-002) — fields = (참조, 저작자 칸 글자)."""
    CG = QA.credit_garbled  # noqa: N806
    out = []
    for ref, who in fields:
        s = (who or "").strip()
        low = s.lower()
        hit = next((p for p in CG.patterns if p in low), None)
        if hit or len(s) > CG.max_len:
            why = f"'{hit}' 포함" if hit else f"{len(s)}자 > {CG.max_len}"
            out.append(f"[credit-garbled] {ref} 저작자 칸 {s[:60]!r}… — {why}. 저작자 이름만(원문은 credit_raw 에) 적는다(RIGHTS-AP-002)")
    return out


def check_media_sentence_span(P) -> list[str]:  # noqa: ANN001, N803
    """[media-sentence-span] hard(v7.4.0 back_and_forth D-0466 §6·D-0470, 사용자 의견 UF-173 "무지성으로 그냥 늘리면") — 콘티 판·프리뷰·전편 같은 키(C12-3)."""
    sents = sorted(((s.sid, s.t0, s.t1, getattr(s, "date", None)) for s in P.R.tb.sent.values()), key=lambda s: s[1])
    return media_sentence_span_hits(P.events, sents)


def check_map_opening(P) -> list[str]:  # noqa: ANN001, N803
    """[map-opening] hard(v7.4.0 D-0470, UF-173 "처음부터 사진을 띄워서 뒤에 지도가 안보이게") — 지도 주 무대만."""
    if not _map_main(P) or not P.R.tb.sent:
        return []
    first = min(P.R.tb.sent.values(), key=lambda s: s.t0)
    return map_opening_hits(P.events, first.t1)


def cold_open_end(P) -> float:  # noqa: ANN001, N803
    """콜드 오픈(첫 제목 카드 끝 전) 예외 끝 시각 — rules qa_checks.map_cover_share.exempt_before_title(D-0467 §3)이 켜져 있을 때만, 아니면 0.
    map_cover_share 와 map_event_covered(D-1001 §1 — 같은 규칙 키를 참조, 값 복사 금지)가 같이 쓴다."""
    if not QA.map_cover_share.exempt_before_title:
        return 0.0
    return min((c.t1 for c in (P.plan.cards or []) if getattr(c, "kind", None) == "title"), default=0.0)


def check_map_cover_share(P) -> list[str]:  # noqa: ANN001, N803
    """[map-cover-share] hard(v7.4.0 D-0470, UF-173) — 지도 주 무대만. 첫 제목 카드 끝 전은 콜드 오픈 예외(D-0467 §3)."""
    if not _map_main(P):
        return []
    MC = QA.map_cover_share  # noqa: N806
    share, at = map_cover_share_worst(P.events, P.plan.total, cold_open_end(P))
    if share <= MC.max_share:
        return []
    return [f"[map-cover-share] 지도 무대 {at:.1f}초부터 {MC.window_sec:g}초 창 덮임 {share:.0%} > {MC.max_share:.0%} — 덮는 요소 사이에 지도만 보이는 틈을 두고,"
            " 패널 장면(컷어웨이)이나 반쪽 자리로 옮기거나 뺀다(UF-173)"]


def check_credit_garbled(P) -> list[str]:  # noqa: ANN001, N803
    """[credit-garbled] hard(v7.4.0 D-0470, RIGHTS-AP-002) — 이 영상이 쓰는 권리 항목의 저작자 칸과 credits.yaml 손 행의 license 칸."""
    from engine.credits import registry_view  # noqa: PLC0415

    view = registry_view(P.R.assets.rights, P.R.assets.media)
    refs = P.R.cache.get("credit_refs") or set(view)
    fields: list[tuple[str, str]] = []
    for ref in sorted(refs):
        v = view.get(ref) or {}
        if ref.startswith("media."):
            fields += [(ref, v.get(k) or "") for k in ("credit_author",) if v.get(k)]
        else:
            fields += [(ref, v.get("author") or v.get("artist") or "")]
    for sec in getattr(P.R.credits, "sections", []) or []:
        for it in getattr(sec, "items", None) or []:
            for r in (getattr(it, "rights", None) or [])[:1]:
                lic = str(getattr(it, "license", "") or "")
                if is_sa_notice_row(r, lic, P.R.assets.media):
                    continue
                fields.append((f"credits.yaml {r}", lic.rsplit(" · ", 1)[0]))
    return credit_garbled_hits(fields)


def is_sa_notice_row(ref: str, license_cell: str, media: dict) -> bool:
    """credits.yaml 손 행의 license 칸이 그 CC BY-SA 자산의 고지 줄(engine.credits.sa_line — 저작자·제목·라이선스·링크·변경 사항, D612)과 글자 그대로 같은가.
    고지 줄은 링크가 의무라 [credit-garbled] 의 URL 패턴에서 뺀다(v7.4.0 D935, RIGHTS-AP-004). 한 글자라도 다르면 종전대로 오염 검사를 받는다."""
    from engine.credits import is_sa_entry, sa_line  # noqa: PLC0415

    kind, _, mid = ref.partition(".")
    m = media.get(mid) if kind == "media" else None
    return bool(m) and is_sa_entry(m) and license_cell == sa_line(m)


def check_sa_obligation(P) -> list[str]:  # noqa: ANN001, N803
    """[sa-obligation] hard(v7.4.0 사용자 결정 D612) — 이 영상이 쓰는 CC BY-SA 사진·영상마다 고지 의무가 화면·엔딩 크레딧에 실제로 있는가.
    ① 레지스트리 고지 필드(작가·제목·라이선스·url·변경 사항) ② 화면 출처 줄(credit_line)에 변경 사항 ③ 엔딩 크레딧 줄에 링크와 변경 사항.
    설명란 줄은 같은 sa_line 으로 mux 가 쓴다(engine.credits.description_sa_credits)."""
    from engine.credits import credit_lines, sa_line, sa_obligations  # noqa: PLC0415
    from engine.media_registry import credit_line  # noqa: PLC0415

    refs = P.R.cache.get("credit_refs") or set()
    out: list[str] = []
    obs = sa_obligations(refs, P.R.assets.media)
    if not obs:
        return out
    card = "\n".join(credit_lines(P.R.credits, P.R.assets.rights, P.R.assets.media, refs, P.R.cache.get("cited_sources"),
                                   P.R.cache.get("series_records"), P.R.cache.get("press_by_scene")))
    reg = P.R.assets.media_assets   # MediaAsset 모델(dict 판 = P.R.assets.media)
    for o in obs:
        mid = o["ref"].split(".", 1)[1]
        miss = [k for k in ("author", "title", "license", "url", "modifications") if not (o.get(k) or "").strip()]
        if miss:
            out.append(f"[sa-obligation] {o['ref']} 고지 필드 없음 {miss}(D612)")
            continue
        asset = reg.get(mid)
        if asset is not None and o["modifications"] not in credit_line(asset):
            out.append(f"[sa-obligation] {o['ref']} 화면 출처 줄에 변경 사항 {o['modifications']!r} 없음(D612)")
        line = sa_line(P.R.assets.media[mid])
        if o["url"] not in card or line not in card:
            out.append(f"[sa-obligation] {o['ref']} 엔딩 크레딧에 고지 줄(링크·변경 사항) 없음 — {line!r}(D612)")
    return out


# ---------------------------------------------------------------------------------------------------------------
# v7.4.0 back_and_forth D-1000 S3 — 탈락 유형 hard 검사(UF-171·172·173, D-0462·D-0466 의 일반화). 모든 렌더 경로 같은 규칙 키(C12 §3).

def _vis_span(e: dict) -> tuple[float, float]:
    """알파 ≥ 0.5 구간(근사) — 완전 노출 구간에서 등장·퇴장 페이드의 절반씩 넓힌다."""
    a, b = element_full_span(e)
    return (e["t0"] + a) / 2, (b + e["t1"]) / 2


def _cover_boxes(P, t: float, types: "list[str]") -> list[tuple[float, float, float, float]]:  # noqa: ANN001, N803
    """시각 t 에 알파 ≥ 0.5 로 보이는 불투명 덮개 상자(설계 좌표). 전면(기사·인용) = 화면 전체, 사진·영상 = 미디어 상자(캡션 바 포함)."""
    from engine.media_plan import media_box  # noqa: PLC0415
    from engine.reserved import FULL_COVER_TYPES  # noqa: PLC0415

    assets = P.R.assets.media_assets
    out = []
    for c in P.events:
        if c["type"] not in types or not c["t0"] <= t <= c["t1"]:
            continue
        a, b = _vis_span(c)
        if not a <= t <= b:
            continue
        if c["type"] in FULL_COVER_TYPES:
            out.append((0.0, 0.0, float(W_OUT), float(H_OUT)))
        elif c["type"] in ("photo", "clip") and "x" in c and c.get("mid") in assets:
            out.append(tuple(float(v) for v in media_box(c, assets)))
    return out


def _covered_ratio(box: tuple, covers: list[tuple]) -> float:
    """상자 중 덮개 합집합에 가린 넓이 비율."""
    from shapely.geometry import box as sbox  # noqa: PLC0415
    from shapely.ops import unary_union  # noqa: PLC0415

    b = sbox(*box)
    if b.area <= 0 or not covers:
        return 0.0
    return b.intersection(unary_union([sbox(*c) for c in covers])).area / b.area


def map_event_windows(P) -> list[tuple[str, str, float, float, "Callable[[float], tuple | None]"]]:  # noqa: ANN001, N803
    """지도 무대의 자라나는·나타나는 사건 — (종류, 이름, 창 시작, 창 끝, t → 화면 상자 또는 None).
    route = 성장 창(grow), marker·badge·boom = 등장 창(rules qa_checks.map_event_covered.appear_sec), 카메라 이동 = 키 이동 창(화면 전체)."""
    from engine.layers.routes import DECLARED_SAMPLES, catmull, grown  # noqa: PLC0415

    cfg = QA.map_event_covered
    if layer_stage_name(P) != "mercator":   # v7.4.0 R9 — 지도가 보조 렌더 무대여도
        return []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    pad = cfg.box_pad_px
    out: list = []

    def view(t: float) -> View:
        return _layer_view(P, t)

    for e in P.events:
        ty = e["type"]
        if ty not in cfg.event_types:
            continue
        if ty == "route" and e.get("world_pts"):
            grow = float(e.get("grow") or 0.0)
            end = e["t0"] + (grow if grow > 0.05 else cfg.appear_sec)
            curve = catmull(e["world_pts"], DECLARED_SAMPLES)

            def rbox(t: float, e=e, curve=curve, grow=grow) -> "tuple | None":  # noqa: ANN001
                S = view(t).to_screen_arr(curve)  # noqa: N806
                prog = min(1.0, max(0.0, (t - e["t0"]) / grow)) if grow > 0.05 else 1.0
                sub = grown(S, prog)   # 그리기와 같은 자람(UF-921)
                x0, y0 = float(sub[:, 0].min()), float(sub[:, 1].min())
                x1, y1 = float(sub[:, 0].max()), float(sub[:, 1].max())
                return (x0 - pad, y0 - pad, x1 + pad, y1 + pad)

            out.append((ty, str(e.get("label") or e.get("col") or "route"), e["t0"], min(e["t1"], end), rbox))
        elif ty in ("marker", "badge") and not e.get("over_panel") and ("world" in e or ty == "badge"):
            def pbox(t: float, e=e) -> "tuple | None":  # noqa: ANN001
                r = place_over(P, ctx, e, t)
                return None if r is None else tuple(float(v) for v in r[1])

            out.append((ty, str(e.get("label") or ""), e["t0"], min(e["t1"], e["t0"] + cfg.appear_sec), pbox))
        elif ty == "boom" and "world" in e:
            def bbox(t: float, e=e) -> "tuple | None":  # noqa: ANN001
                x, y = view(t).to_screen(*e["world"])
                return (x - cfg.boom_radius_px, y - cfg.boom_radius_px, x + cfg.boom_radius_px, y + cfg.boom_radius_px)

            out.append((ty, str(e.get("label") or "boom"), e["t0"], min(e["t1"], e["t0"] + cfg.appear_sec), bbox))
    if "camera" in cfg.event_types and getattr(P.R.stage, "name", None) == "mercator":   # P.keys = 주 무대(지도) 카메라 키
        for k in P.keys:
            if k.mode in cfg.camera_modes and k.dur > 0:
                out.append(("camera", f"{k.mode} t={k.t:.1f}", k.t, k.t + k.dur, lambda t: (0.0, 0.0, float(W_OUT), float(H_OUT))))
    return out


def map_event_covered(P) -> list[tuple[str, str, float, float, float, float]]:  # noqa: ANN001, N803
    """(종류, 이름, 창 시작, 창 끝, 최대 가림 비율, 그 시각) — 창 안 step_sec 표본마다 그 사건 상자가 덮개(cover_types, 알파 ≥ 0.5)에 가린 넓이 비율.
    지도가 다른 이유로 안 보이는 순간(전면 카드·패널·암전, _covered)과 콜드 오픈(cold_open_end, D-1001 §1)은 세지 않는다."""
    cfg = QA.map_event_covered
    cold = cold_open_end(P)
    out = []
    for ty, name, a, b, boxf in map_event_windows(P):
        worst, wt = 0.0, a
        t = a
        while t <= b + 1e-9:
            if t >= cold and not _covered(P, t):
                covers = _cover_boxes(P, t, cfg.camera_cover_types if ty == "camera" else cfg.cover_types)   # D-1002 — 카메라 이동 = 전면 덮개만
                if covers:
                    bx = boxf(t)
                    if bx is not None and -80 <= (bx[0] + bx[2]) / 2 <= W_OUT + 80 and -40 <= (bx[1] + bx[3]) / 2 <= H_OUT + 40:
                        r = _covered_ratio(bx, covers)
                        if r > worst:
                            worst, wt = r, t
            t += cfg.step_sec
        out.append((ty, name, a, b, worst, wt))
    return out


def check_map_event_covered(P) -> list[str]:  # noqa: ANN001, N803
    """[map-event-covered] hard(v7.4.0 D-1000 S3, 사용자 UF-173 "사진을 띄워서 뒤에 지도가 안보이게") — 지도 사건이 자라나거나 나타나는 동안
    그 상자의 max_ratio 넘게 사진·영상·기사·인용이 덮으면 실패. 덮는 요소를 사건 창 밖으로 옮기거나 뺀다(D-0466 §2 지도가 먼저)."""
    mx = QA.map_event_covered.max_ratio
    return [f"[map-event-covered] {ty} {name!r} {a:.1f}~{b:.1f}초 창에서 상자의 {r:.0%} 가 덮개에 가림(t={t:.1f}, > {mx:.0%}) — "
            "사진·영상·기사·인용을 이 사건 창 밖으로 옮기거나 뺀다(UF-173, D-0466 지도가 먼저)"
            for ty, name, a, b, r, t in map_event_covered(P) if r > mx + 1e-9]


def check_article_backdrop(P) -> list[str]:  # noqa: ANN001, N803
    """한 영상 안 기사 카드 무대 하나(v5.21.12 D-0193) — 기사 카드 theme(dark·light)가 둘 이상이면 hard.
    사진 없는 카드의 블러 무대 밝기는 그리기가 press_fallback.max_luma 로 묶는다(fallback_gain)."""
    from engine.layers.article import ARTICLE  # noqa: PLC0415

    by: dict[str, list[str]] = {}
    for e in P.events:
        if e["type"] == "article":
            by.setdefault(e.get("theme") or ARTICLE.theme_default, []).append(e.get("mid") or "")
    if len(by) <= 1:
        return []
    return [f"[article-backdrop] 기사 카드 무대가 {len(by)}종 — " + " · ".join(f"{k}: {', '.join(v)}" for k, v in sorted(by.items()))
            + " — 한 영상 안 기사 카드 theme 은 하나"]


def _norm_quote(s: str) -> str:
    """공백·문장부호를 뗀 비교용 글자열(한글·영숫자만)."""
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def check_quote_in_script(P) -> list[str]:  # noqa: ANN001, N803
    """인용 ⊂ 화면 원고(v5.21.13 D-0194, 사용자 의견 "나레이션과 화면 따옴표 불일치") — quote 이벤트 text 가 인용이 걸린
    문장들(t0~t1 과 겹치는 문장)의 화면 원고 text 안에 그대로 있어야 한다(정규화 뒤 부분 문자열). 번역 인용도 원고와 같은 번역."""
    out = []
    for e in P.events:
        if e["type"] != "quote":
            continue
        ss = [s for s in P.plan.sentences if s.t0 < e["t1"] and s.t1 > e["t0"]]
        if _norm_quote(e["text"]) not in "".join(_norm_quote(s.text) for s in ss):
            out.append(f"[quote-in-script] 인용 {e.get('speaker')!r} “{e['text']}” 가 그 문장 원고({', '.join(s.sid for s in ss) or '없음'})에 없다 — "
                       "내레이션이 말하는 문구를 그대로 쓰거나, 인용 대신 따옴표 없는 카드로")
    return out


def _story_markers(P, s) -> tuple[list[dict], bool]:  # noqa: ANN001, N803
    """문장 s 가 이름으로 부르는(라벨이 원고에 있는) 지도 마커들과, 문장에 이동·공격 동사가 있는지."""
    RM = QA.route_missing  # noqa: N806
    verb = any(v in s.text for v in RM.move_verbs + RM.attack_verbs)
    ms = [e for e in P.events if e["type"] == "marker" and e.get("label") and "world" in e and not own_pin_label(e)
          and e["t0"] < s.t1 and e["t1"] > s.t0 and e["label"].replace(" ", "") in s.text.replace(" ", "")]
    return ms, verb


def named_countries(flat: str, names: dict[str, tuple]) -> dict[str, tuple]:
    """문장(공백을 뗀 글)이 부르는 나라 이름 → 라벨 점. 다른 나라 이름 안에 들어 있는 이름(인도 ⊂ 인도네시아)은 그 긴 이름을 지운 자리에
    따로 나올 때만 센다 — v7.4.0 RENDER-AP-036: '인도네시아'를 말한 문장이 화면 밖 '인도' 로 [frame-missing] hard 가 됐다(nvidia-chips-china-2026)."""
    hit = [nm for nm in names if len(nm) >= 2 and nm.replace(" ", "") in flat]
    out: dict[str, tuple] = {}
    for nm in hit:
        key, rest = nm.replace(" ", ""), flat
        for other in sorted(hit, key=len, reverse=True):
            longer = other.replace(" ", "")
            if other != nm and key in longer:
                rest = rest.replace(longer, "\x00")
        if key in rest:
            out[nm] = tuple(names[nm])
    return out


def story_geo_report(P) -> dict[str, list[str]]:  # noqa: ANN001, N803
    """v5.21.14 D-0195·D-0197·D-0199 — 문장 단위 지리 정합.
    route_missing(warning)/route_missing_other(hard): 이동·공격 동사 + 문장이 부르는 마커가 있는데 그 마커에 끝점이 닿는 경로가 문장 구간에 없음
    (다른 경로만 보이면 hard — 화면이 사실 방향과 어긋나 오해).
    frame_missing(warning)/frame_missing_target(hard): 문장이 부르는 나라(라벨 점)·마커가 문장 구간 표본 시각 모두 화면 밖(이동·공격 대상이면 hard).
    지도 무대가 아니거나 문장 구간 내내 지도가 가려졌으면(전면 카드·패널·암전·기사·인용) 보지 않는다."""
    if "story_geo" in P.R.cache:
        return P.R.cache["story_geo"]
    RM, FM = QA.route_missing, QA.frame_missing  # noqa: N806
    rep: dict[str, list[str]] = {"route_missing": [], "route_missing_other": [], "frame_missing": [], "frame_missing_target": []}
    if not _map_shown(P) or P.cams is None:
        P.R.cache["story_geo"] = rep
        return rep
    if P.R.cache.get("story_geo_exempt"):   # v5.22.1 D-0205 — 골든 기준 연출(사용자 합격본)만, 사유·결정 번호와 함께(테스트가 범위 강제)
        P.R.cache["story_geo"] = rep
        return rep
    names = {}
    codes: dict[str, str] = {}
    mst = layer_stage(P)[0]
    lab = getattr(getattr(mst, "assets", None), "labels", None)
    modern_places = "places" in getattr(mst, "era_layers", ("places",))   # v7.4.0 — 고대 기반 지도(basemap_era ancient)는 현대 나라 이름을 그리지 않는다 → 문장의 현대 나라 이름은 화면 대상이 아니다(마커는 그대로 본다)
    for k, m, mw in (getattr(mst, "countries", []) if modern_places else []):
        if mw is not None:
            nm = lab.ko.get(k, m["ko"]) if lab is not None else m["ko"]
            names[nm] = mw
            codes[nm] = str(k).lower()
    for s in P.plan.sentences:
        ms, verb = _story_markers(P, s)
        routes = [e for e in P.events if e["type"] == "route" and not e.get("in_island") and e["t0"] < s.t1 and e["t1"] > s.t0]
        # v7.3.0 D-0206 — flight(출발 → 착탄)도 그 문장의 경로다. 끝점 = world_origin·world(착탄 마커 자리)
        routes += [{"world_pts": [e["world_origin"], e["world"]]} for e in P.events
                   if e["type"] == "flight" and "world_origin" in e and e["t0"] < s.t1 and e["t1"] > s.t0]
        targets = set()
        if verb:
            for m in ms:
                mx, my = m["world"]
                hit = any(min(math.hypot(r["world_pts"][j][0] - mx, r["world_pts"][j][1] - my) for j in (0, -1)) <= RM.endpoint_tol_deg
                          for r in routes)
                if hit:
                    continue
                targets.add(m["label"])
                if routes:
                    rep["route_missing_other"].append(f"[route-missing] {s.sid} 이동·공격 문장의 마커 {m['label']!r} 에 닿는 경로가 없고 다른 경로만 보인다 — "
                                                      "사실 방향과 화면이 어긋난다. 그 마커로 가는 route 를 더하고 다른 경로는 낮춘다")
                else:
                    rep["route_missing"].append(f"[route-missing] {s.sid} 이동·공격 문장의 마커 {m['label']!r} 에 닿는 경로가 없다 — route 를 더한다")
        # 화면 안 여부(문장 구간 표본)
        ts = [t for t in np.arange(s.t0, s.t1, FM.sample_sec) if not _covered(P, t) and not _map_hidden(P, t)
              and not any(e["type"] in ("article", "quote") and e["t0"] <= t <= e["t1"] for e in P.events)]
        if not ts:
            continue
        want = {m["label"]: tuple(m["world"]) for m in ms}
        flat = s.text.replace(" ", "")
        want.update({nm: w for nm, w in named_countries(flat, names).items() if nm not in want})
        flags = {str(e.get("flag")).lower() for e in P.events if e["type"] in ("badge", "quote") and e.get("flag") and e["t0"] < s.t1 and e["t1"] > s.t0}
        for nm, (wx, wy) in want.items():
            seen = codes.get(nm) in flags   # v5.22.1 D-0205 — 그 나라 국기 뱃지가 문장 구간에 보이면 표시로 인정
            for t in ts:
                v = _layer_view(P, t)
                x, y = v.to_screen(wx, wy)
                if FM.margin_px <= x <= W_OUT - FM.margin_px and FM.margin_px <= y <= H_OUT - FM.margin_px:
                    seen = True
                    break
            if not seen:
                key = "frame_missing_target" if nm in targets or (verb and nm in {m["label"] for m in ms}) else "frame_missing"
                rep[key].append(f"[frame-missing] {s.sid} 문장이 부르는 {nm!r} 가 문장 구간 내내 화면 밖 — 카메라 구도(w·중심)를 넓혀 함께 담는다")
    P.R.cache["story_geo"] = rep
    return rep


def check_battle_geo(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.0 D-0200 UF-08 — 전황 동사(qa_checks.battle_geo.verbs) 문장 구간에 지도 마커·경로가 하나도 없으면 warning.
    지도 무대가 아니거나 문장 구간 전체가 가려졌으면(전면 카드·패널·기사·인용) 보지 않는다."""
    if not _map_main(P):
        return []
    out = []
    for s in P.plan.sentences:
        if not any(v in s.text for v in QA.battle_geo.verbs):
            continue
        if all(_covered(P, t) or any(e["type"] in ("article", "quote") and e["t0"] <= t <= e["t1"] for e in P.events)
               for t in np.arange(s.t0, s.t1, 0.5)):
            continue
        if not any(e["type"] in ("marker", "route") and e["t0"] < s.t1 and e["t1"] > s.t0 for e in P.events):
            out.append(f"[battle-geo] {s.sid} 전황 문장인데 지도에 지명 마커·진격 경로가 없다 — 어느 도시를 누가 장악·탈환했는지 marker(날짜 부제)·route 로")
    return out


def received_photos(proj: Path, registry: dict) -> set[str]:
    """이 프로젝트가 실제로 받은 사진 — 프로젝트 `media/` 폴더에 원본(tool.params.source)이 있는 등재 사진(kind photo). id 머리말과 무관하다.
    v7.4.0 UF-916(UF-118 재발, PIPELINE-AP-030): 장치가 `{pid}_` 머리말만 보아, 짧은 머리말(cn_·nv_)로 등재한 사진은 한 장도 검사 대상이 아니었다."""
    media = proj / "media"
    out: set[str] = set()
    for mid, a in registry.items():
        src = (a.tool.params or {}).get("source") if a.kind == "photo" else None
        if src and (media / str(src)).exists():
            out.add(mid)
    return out


def media_unused(pid: str, events: list[dict], registry: dict, drops: dict[str, str], received: frozenset[str] | set[str] = frozenset()) -> list[str]:
    """v7.4.0 D-0238(UF-118 "사진을 고른거 같은데 그 사진들이 누락되지 않고 영상에 잘 쓰이게 챙겨") — 이 프로젝트가 등재한
    권리 통과 사진(레지스트리 mid 가 `{pid}_` 로 시작하거나 received 에 든 kind photo, rights_status rights_clear·restricted)이 어느 이벤트에도
    없으면 hard. media_notes.yaml drop(mid·사유)만 예외. received = 프로젝트가 실제로 받은 사진(received_photos — UF-916)."""
    out = []
    for mid, a in registry.items():
        if not (mid.startswith(f"{pid}_") or mid in received) or a.kind != "photo" or a.rights_status == "unverified" or mid in drops:
            continue
        if not any(f"'{mid}'" in repr(e) for e in events):   # photo mid·기사 카드 press 어디든
            out.append(f"[media-unused] 등재한 사진 {mid}({a.caption}) 이 연출에 없다 — 배치하거나 media_notes.yaml drop 에 사유(UF-118·UF-916)")
    return out


def check_media_unused(P) -> list[str]:  # noqa: ANN001, N803
    from engine.media_registry import load_media_registry  # noqa: PLC0415
    from script.media_table import load_notes  # noqa: PLC0415

    drops = {d.mid: d.reason for d in load_notes(P.root).drop}
    reg = load_media_registry()
    return media_unused(P.root.name, P.events, reg, drops, received_photos(P.root, reg))


def check_article_press_missing(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0229 §6(UF-109 "트럼프가 에너지 휴전이 끝났다고 말하는 기사의 사진을 넣어") — 인물(엔티티 person 이름)의 발언·발표
    문장(rules script_vocab.statement_verbs) 구간에 뜬 기사 카드에 press 사진이 없으면 warning. 사진이 권리상 없으면 R 에 사유(블러 무대)."""
    from engine.entities import load_entities  # noqa: PLC0415

    names = [n.replace(" ", "") for e in load_entities().of_kind("person").values() for n in e.names if len(n.replace(" ", "")) >= 2]
    verbs = R_.script_vocab.statement_verbs
    out = []
    for e in P.events:
        if e["type"] != "article" or e.get("press"):
            continue
        for s in P.plan.sentences:
            flat = s.text.replace(" ", "")
            if e["t0"] < s.t1 and e["t1"] > s.t0 and any(v in s.text for v in verbs) and any(n in flat for n in names):
                out.append(f"[article-press-missing] 기사 {e.get('mid')} — {s.sid} 인물 발언·발표 문장인데 press 사진 없음(공식 사진·보도 인용 사진, UF-109)")
                break
    return out


def check_portrait_unused(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.0 D-0200 UF-10 — 문장에 인물 이름(엔티티 별칭)이 나오고 쓸 수 있는 초상(엔티티 portrait·라이브러리)이 있는데
    그 문장 구간에 그 인물의 뱃지·인용이 없으면 warning(문장마다 인물 한 줄)."""
    from engine.entities import load_entities  # noqa: PLC0415

    persons = [(e.portrait or e.library, e.names) for e in load_entities().of_kind("person").values() if (e.portrait or e.library)]
    out = []
    for s in P.plan.sentences:
        flat = s.text.replace(" ", "")
        for pid, names in persons:
            hit = next((n for n in sorted(names, key=len, reverse=True) if len(n.replace(" ", "")) >= 2 and n.replace(" ", "") in flat), None)
            if hit is None:
                continue
            if any(e["t0"] < s.t1 and e["t1"] > s.t0 and f"'pid': '{pid}'" in repr(e) for e in P.events):   # 뱃지·인용·패널 노드 어디든
                continue
            out.append(f"[portrait-unused] {s.sid} '{hit}' 가 나오는데 초상({pid})을 쓰지 않았다 — 인물 뱃지(kind person)나 인용으로 보인다")
    return out


def check_bgm_decision(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.2 UF-16·30·93(D-0205 §3) — 배경음악이 없으면(sound.bgm null·sound 없음) sound.no_music_decision(결정 번호)이 있어야 한다.
    음악 누락이 세 번 되풀이됐다(SK하이닉스·dmz·gulf) — 연출이 조용히 음악을 빼지 못하게 한다(P6)."""
    m = P.R.cache.get("music") or {"bgm": [], "no_music_decision": None}
    if m["bgm"] or m["no_music_decision"]:
        return []
    return ["[bgm-decision] 배경음악이 없다(sound.bgm null) — 표준은 음악 있음. 음악을 넣거나(assets/audio/bgm/registry.yaml id), "
            "사용자 결정으로 뺐으면 sound.no_music_decision 에 결정 번호를 적는다"]


def endcard_black_samples(P) -> list[float]:  # noqa: ANN001, N803
    """엔딩 카드 글자가 다 빠진 뒤~영상 끝 표본 시각(카드 끝 직후·가운데·끝 직전). 카드가 끝까지 이어지면 빈 목록."""
    end = next((c for c in P.R.tb.plan.cards if c.kind == "end"), None)
    total = P.plan.total
    if end is None or end.t1 >= total - 1.0 / FPS:
        return []
    a, b = end.t1 + 1.0 / FPS, total - 1.0 / FPS
    return sorted({round(a, 4), round((a + b) / 2, 4), round(b, 4)})


def check_endcard_black(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.3 UF-35(D-0205 §3, dmz U15 "엔딩 카드가 사라질 때 지도가 다시 보인다") — 카드 퇴장 뒤~끝 프레임을 실제로 그려
    평균 밝기(Rec.709)가 end_card.after_max_luma 를 넘으면 hard. 규칙 키(hold_black_after)만으로는 회귀를 못 잡는다."""
    from engine import skin  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415
    from engine.style import END_CARD, SKIN  # noqa: PLC0415

    out = []
    for t in endcard_black_samples(P):
        i = min(P.n_frames - 1, int(round(t * FPS)))
        surf, buf = render_frame(P, i)
        a = np.frombuffer(buf, np.uint8).reshape(surf.get_height(), surf.get_width(), 4)[..., :3].astype(np.float32) / 255.0
        luma = float((0.0722 * a[..., 0] + 0.7152 * a[..., 1] + 0.2126 * a[..., 2]).mean())   # cairo RGB24 = BGRX
        if skin.active():   # v7.4.0 D919 — 디자인 시스템 무대는 끝까지 밝은 판(검정 프레임·무대 재노출 = hard). 하한 = rules skin.end_card.after_min_luma
            if luma < SKIN.end_card.after_min_luma:
                out.append(f"[endcard-black] t={t:.2f} 엔딩 카드 뒤 평균 밝기 {luma:.3f} < {SKIN.end_card.after_min_luma} — 끝까지 밝은 판이어야 한다(검정 끝·무대 재노출)")
        elif luma > END_CARD.after_max_luma:
            out.append(f"[endcard-black] t={t:.2f} 엔딩 카드 뒤 평균 밝기 {luma:.3f} > {END_CARD.after_max_luma} — 끝까지 검정이어야 한다(지도가 다시 보임)")
    return out


def card_drawn_strings(P, kind: str) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 — 전면 카드(title·end)가 다 보이는 시각의 프레임을 실제로 그려 text() 가 남긴 문자열(typography.GLYPH_LOG).
    카드가 없으면 빈 목록. 표본 = 카드 끝 1.2초 전(등장 페이드·롤 뒤, 퇴장 페이드 앞)."""
    from engine import typography  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    c = next((c for c in P.R.tb.plan.cards if c.kind == kind), None)
    if c is None:
        return []
    t = max(c.t0, c.t1 - 1.2)
    old, typography.GLYPH_LOG = typography.GLYPH_LOG, []
    try:
        render_frame(P, min(P.n_frames - 1, int(round(t * FPS))))
        return [s for _size, _role, s in typography.GLYPH_LOG]
    finally:
        typography.GLYPH_LOG = old


_NUM = r"\d[\d,]*(?:\.\d+)?"
# 조 단위 금액 한 덩이: "1조 239억"=1.0239·"4조 7천억"=4.7·"584조 4천억"=584.4·"8,189억"=0.8189·"5조"(v7.4.0 — 말과 라벨이 같은 함수)
_AMOUNT_RE = re.compile(rf"({_NUM})\s*조(?:\s*(\d[\d,]*)\s*(천|백)?\s*억)?|(\d[\d,]*)\s*(천|백)?\s*억")
_PCT_RE = re.compile(rf"({_NUM})\s*(%p|%)")
_LABEL_PCT_RE = re.compile(rf"[+−-]?({_NUM})\s*(%p|%)")


def amounts(text: str, units: "dict[str, float] | None" = None) -> list[tuple[float, str]]:
    """조 단위 금액 덩이 → [(값(조), 원문 조각)] — 말(spoken_numbers)과 화면 라벨(label_numbers)이 같은 함수를 쓴다."""
    u = units or (QA.spoken_number.amount_units if QA.spoken_number else {"조": 1.0, "억": 0.0001})
    mul = {None: 1, "": 1, "천": 1000, "백": 100}
    out = []
    for m in _AMOUNT_RE.finditer(text):
        if m.group(1) is not None:
            v = float(m.group(1).replace(",", "")) * u["조"]
            if m.group(2):
                v += int(m.group(2).replace(",", "")) * mul[m.group(3)] * u["억"]
        else:
            v = int(m.group(4).replace(",", "")) * mul[m.group(5)] * u["억"]
        out.append((round(v, 4), m.group(0).strip()))
    return out


def spoken_numbers(text: str) -> list[tuple[str, float, str]]:
    """문장이 말한 금액·비율 → [(종류 amount|pct|pp, 값, 원문 조각)]. 금액은 조 단위(rules qa_checks.spoken_number.amount_units).
    연도("2027년")·날짜·서수·개수는 단위가 달라 잡히지 않는다."""
    units = QA.spoken_number.amount_units if QA.spoken_number else {"조": 1.0, "억": 0.0001}
    out: list[tuple[str, float, str]] = [("amount", v, frag) for v, frag in amounts(text, units)]
    for m in _PCT_RE.finditer(text):
        out.append(("pp" if m.group(2) == "%p" else "pct", float(m.group(1).replace(",", "")), m.group(0)))
    return out


def label_numbers(strings: list[str]) -> list[tuple[str, float]]:
    """화면 라벨 문자열 → [(종류, 값)] — "+27.6조"·"149.0조"·"+29.7%"·"△0.1%" 등."""
    out: list[tuple[str, float]] = []
    for s in strings:
        out += [("amount", v) for v, _ in amounts(s)]
        out += [("pp" if m.group(2) == "%p" else "pct", float(m.group(1).replace(",", ""))) for m in _LABEL_PCT_RE.finditer(s)]
    return out


def data_windows(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """데이터 무대 구간 — 구성·차트 아일랜드, 값 축 패널(engine.honesty.PANEL_META), 시간축 주 무대(전 구간, 전면 카드 제외)."""
    from engine.honesty import PANEL_META  # noqa: PLC0415

    if getattr(P.R.stage, "name", "") == "timeline":
        return [(0.0, P.plan.total)]
    return [(e["t0"], e["t1"]) for e in P.events if (e["type"] == "island" and e.get("kind") in ("chart", "structure"))
            or (e["type"] == "panel" and e.get("kind") in PANEL_META)]


def check_spoken_number_visible(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 back_and_forth D-1008 §3(사용자 의견 UF-304) — 데이터 무대 위 문장이 말한 금액·비율이 그 문장 동안 화면 라벨에 보이는가.
    문장 [t0 + lead_sec, t1] 의 표본 프레임을 실제로 그려 text() 가 남긴 문자열(typography.GLYPH_LOG)에서 숫자를 찾는다(렌더와 같은 결과).
    자막 문자열은 뺀다(자막은 문장 그대로라 늘 맞는다). 없으면 `[spoken-number-visible] sid "조각" — 화면 라벨에 없음`."""
    from engine import typography  # noqa: PLC0415
    from engine.layers import structure as SL  # noqa: N812, PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    cfg = QA.spoken_number
    if cfg is None:
        return []
    wins = data_windows(P)
    out: list[str] = []
    for snt in P.plan.sentences:
        mid = (snt.t0 + snt.t1) / 2
        if P.R.tb.in_fullcard(mid) or not any(a <= mid <= b for a, b in wins):
            continue
        said = spoken_numbers(snt.text)
        if not said:
            continue
        a0 = snt.t0 + cfg.lead_sec
        times = [a0 + (snt.t1 - a0) * (k + 1) / cfg.samples for k in range(cfg.samples)]
        drawn: list[str] = []
        off: set[str] = set()
        old, typography.GLYPH_LOG = typography.GLYPH_LOG, []
        try:
            for t in times:
                SL.LAST_VIEW.clear()
                render_frame(P, min(P.n_frames - 1, int(round(t * FPS))))
                if SL.LAST_VIEW:   # 감독 D616 — 화면 밖으로 잘린 구성 무대 글자는 보인 것으로 세지 않는다
                    names = {n for n, _ in SL.offscreen_text(*SL.LAST_VIEW)}
                    off |= {s for n, s, _a in SL.DRAWN_STRINGS if n in names}
            sub = {snt.text, *(ln for ln in snt.text.split())}
            drawn = [s for _size, _role, s in typography.GLYPH_LOG if s not in sub and s.strip() not in snt.text and s not in off]
        finally:
            typography.GLYPH_LOG = old
        shown = label_numbers(drawn)
        for kind, v, frag in said:
            if not any(k == kind and abs(x - v) <= cfg.tolerance for k, x in shown):
                out.append(f"[spoken-number-visible] {snt.sid} {frag!r} — 그 문장 {snt.t0:.2f}~{snt.t1:.2f} 데이터 무대 라벨에 없음(UF-304)")
    return out


def check_structure_text_offscreen(P) -> list[str]:  # noqa: ANN001, N803
    """[structure-text-offscreen] hard(v7.4.0 감독 D616) — 구성 무대 글자(이름·금액·증감·초점 라벨·총지출 줄)가 아일랜드 상자 밖으로 잘림.
    표본 = 초점 층마다 가운데 시각 + 구성 아일랜드 구간 3초 간격. 프레임을 실제로 그려 글자 상자로 잰다(렌더와 같은 결과)."""
    from engine.layers import structure as SL  # noqa: N812, PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    isl = [e for e in P.events if e["type"] == "island" and e.get("kind") == "structure"]
    if not isl:
        return []
    step = 3.0
    times = {round((e["t0"] + e["t1"]) / 2, 2) for e in P.events if e["type"] == "rank" and e.get("layer") == "focus"}
    for e in isl:
        times |= {round(e["t0"] + 1.5 + k * step, 2) for k in range(int(max(0.0, e["t1"] - e["t0"] - 1.5) / step) + 1)}
    out: list[str] = []
    for t in sorted(times):
        SL.LAST_VIEW.clear()
        render_frame(P, min(P.n_frames - 1, int(round(t * FPS))))
        if not SL.LAST_VIEW:
            continue
        strings = {n: s for n, s, _a in SL.DRAWN_STRINGS}
        out += [f"[structure-text-offscreen] t={t:.2f} {n} {strings.get(n, '')!r} 상자 {tuple(round(v) for v in r)} ⊄ 0~{SL.LAST_VIEW[0]:.0f}"
                for n, r in SL.offscreen_text(*SL.LAST_VIEW)]
        out += [f"[structure-text-tick] t={t:.2f} {n} {strings.get(n, '')!r} 가 {rid} 행 전년 속빈 눈금을 가로지른다(감독 판정 R-0619 뒤)"
                for n, rid in SL.text_tick_overlaps()]
    return out


def check_data_stage_bare_on_backdrop(P) -> list[str]:  # noqa: ANN001, N803
    """[data-stage-bare-on-backdrop] hard(v7.4.0 감독 D619, UF-304 "직관적이고 시인성") — 사진 배경(backdrop 주 무대) 위 데이터 무대
    (구성·차트 아일랜드)가 아일랜드 상자 바탕 없이 그려짐. 렌더와 같은 함수(engine.island.draw_frame + on_backdrop)로 상자를 그려
    가운데 알파가 rules island.fill_alpha 에 못 미치면 실패(R-0618 프리뷰: 무대 표면 팔레트가 상자를 지웠다)."""
    import cairo  # noqa: PLC0415

    from engine.island import draw_frame, island_box, on_backdrop  # noqa: PLC0415

    if getattr(P.R.stage, "name", "") != "backdrop":
        return []
    out: list[str] = []
    for e in P.events:
        if e["type"] != "island" or e.get("kind") not in ("chart", "structure"):
            continue
        x, y, w, h = island_box(e)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(x + w) + 2, int(y + h) + 2)
        draw_frame(cairo.Context(surf), (x, y, w, h), 1.0, boxed=on_backdrop(P.R))
        surf.flush()
        alpha = surf.get_data()[int(y + h / 2) * surf.get_stride() + int(x + w / 2) * 4 + 3] / 255
        if alpha < ISLAND.fill_alpha * 0.9:
            out.append(f"[data-stage-bare-on-backdrop] island {e.get('kind')} t={e['t0']:.2f}~{e['t1']:.2f} 상자 바탕 알파 {alpha:.2f} < "
                       f"island.fill_alpha {ISLAND.fill_alpha:g} — 사진 배경 위 데이터 무대는 아일랜드 상자 안에(D619, UF-304)")
    return out


def check_island_inner_pad(P) -> list[str]:  # noqa: ANN001, N803
    """[island-inner-pad] hard(v7.4.0 D-1010 §1, 사용자 의견 UF-305 "외곽 라인이 너무 타이트하게 붙어") — 아일랜드 내용과 상자 테두리 간격.
    구성 아일랜드: 표본 프레임을 그려 글자 상자(내용 좌표 + 실제 여백)와 상자 테두리 간격 < island.inner_pad 면 실패.
    차트 아일랜드: 뷰포트(chart_view)가 상자에서 inner_pad 만큼 줄지 않았으면 실패."""
    from engine.island import chart_view, island_box  # noqa: PLC0415
    from engine.layers import structure as SL  # noqa: N812, PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    px, py = ISLAND.inner_pad["x"], ISLAND.inner_pad["y"]
    out: list[str] = []
    chart = P.R.cache.get("island_chart")
    for e in P.events:
        if e["type"] == "island" and e.get("kind") == "chart" and chart is not None:
            b = island_box(e)
            v = chart_view(chart, e["t0"], b)
            if v.vw > b[2] - 2 * px + 0.5 or v.vh > b[3] - 2 * py + 0.5:
                out.append(f"[island-inner-pad] chart t={e['t0']:.2f} 뷰포트 {v.vw:.0f}×{v.vh:.0f} > 상자 − 여백 {b[2] - 2 * px:.0f}×{b[3] - 2 * py:.0f}(UF-305)")
    isl = [e for e in P.events if e["type"] == "island" and e.get("kind") == "structure"]
    times = sorted({round((e["t0"] + e["t1"]) / 2, 2) for e in P.events if e["type"] == "rank" and e.get("layer") in ("focus", "total")}
                   | {round(e["t0"] + 2.0, 2) for e in isl})
    for t in times:
        SL.LAST_VIEW.clear()
        render_frame(P, min(P.n_frames - 1, int(round(t * FPS))))
        e = next((x for x in isl if x["t0"] <= t <= x["t1"]), None)
        if not SL.LAST_VIEW or e is None:
            continue
        _bx, _by, bw, bh = island_box(e)
        out += [f"[island-inner-pad] t={t:.2f} structure {n} 테두리 간격 {gap:.1f}px < {min(px, py):g}(UF-305)"
                for n, gap in inner_pad_hits(list(SL.DRAWN_TEXT), tuple(SL.LAST_VIEW), (bw, bh))]
    return out


def inner_pad_hits(drawn: list, view_wh: tuple, box_wh: tuple) -> list[tuple[str, float]]:
    """구성 무대 글자 상자(내용 좌표) → 상자 테두리 간격이 island.inner_pad 보다 작은 것 [(이름, 간격)]. 여백은 렌더가 실제로 쓴 값(상자 − 뷰포트)/2."""
    bw, bh = box_wh
    ux, uy = (bw - view_wh[0]) / 2, (bh - view_wh[1]) / 2
    lim = min(ISLAND.inner_pad["x"], ISLAND.inner_pad["y"])
    out = []
    for n, r in drawn:
        gap = min(r[0] + ux, bw - (r[2] + ux), r[1] + uy, bh - (r[3] + uy))
        if gap < lim - 0.5:
            out.append((n, gap))
    return out


def lane_empty_windows(P) -> list[tuple[str, float, float]]:  # noqa: ANN001, N803
    """시간축 레인 틀이 보이는데 선(미리 보기 또는 본 선)이 하나도 없는 구간 [(레인, t0, t1)] — [lane-empty](D-1010 §2)."""
    chart = P.R.cache.get("island_chart")
    if chart is None:
        return []
    isl = [e for e in P.events if e["type"] == "island" and e.get("kind") == "chart"]
    ser = [e for e in chart["events"] if e["type"] == "series"]
    preview = TIMELINE.lane_preview["alpha"] > 0
    out = []
    for lane in [ln.id for ln in chart["stage"].lanes]:
        mine = [e for e in ser if e["lane"] == lane]
        for i in isl:
            if preview and any(e["style"] in ("line", "step") for e in mine):
                continue   # 미리 보기 선이 아일랜드 내내 있다
            cov = sorted((max(i["t0"], e["t0"]), min(i["t1"], e["t1"])) for e in mine if e["t1"] > i["t0"] and e["t0"] < i["t1"])
            cur = i["t0"]
            for a, b in cov + [(i["t1"], i["t1"])]:
                if a - cur > 1.0:
                    out.append((lane, cur, a))
                cur = max(cur, b)
    return out


def check_lane_empty(P) -> list[str]:  # noqa: ANN001, N803
    """[lane-empty] hard(v7.4.0 D-1010 §2, 사용자 의견 UF-306 "빈 아래쪽 차트를 흐릿한 선으로라도") — 레인 틀만 있고 선 없는 구간 > 1초."""
    return [f"[lane-empty] 레인 {ln} {a:.2f}~{b:.2f}초({b - a:.1f}초) 틀만 보이고 선이 없다 — 레인 미리 보기 선(stage_timeline.lane_preview, UF-306)"
            for ln, a, b in lane_empty_windows(P)]


def check_template_label(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 UF-147(D-0302 ⑤ "어떤 주제의 템플릿으로 만든 영상인지 알 수 있게 텍스트로") — 장르 template_label 이 있으면
    타이틀 카드 부제 줄과 엔딩 카드에 실제로 그려졌는지 프레임을 그려 본다. 없거나 카드가 없으면 hard."""
    lab = P.R.cache.get("template_label")
    if not lab:
        return []
    out = []
    for kind, name in (("title", "타이틀 카드 부제"), ("end", "엔딩 카드 머리 줄")):
        drawn = card_drawn_strings(P, kind)
        if not any(lab.upper() in s.upper() for s in drawn):   # v7.4.0 D919 — 디자인 시스템 타이틀 머리 줄은 라틴 글자를 대문자로 조판한다
            out.append(f"[template-label-missing] 템플릿 표시 {lab!r} 가 {name}에 없다(카드 {'없음' if not drawn else '있음'}) — UF-147")
    return out


def check_invest_notice(P) -> list[str]:  # noqa: ANN001, N803
    """v7.4.0 D-0278 §4.3 — 장르 invest_notice 이면 엔딩 카드 맨 마지막 줄에 투자 고지(rules end_card.notice_invest.text)가
    실제로 그려졌는지 본다. 엔딩 카드가 없어도 hard(투자 고지 없는 실적 영상 금지)."""
    from engine.style import END_CARD  # noqa: PLC0415

    if not P.R.cache.get("invest_notice"):
        return []
    if any(END_CARD.notice_invest.text in s for s in card_drawn_strings(P, "end")):
        return []
    return [f"[invest-notice-missing] 엔딩 카드에 투자 고지 {END_CARD.notice_invest.text!r} 가 없다 — 장르 invest_notice(D-0278 §4.3)"]


def check_camera_per_sentence(P) -> list[str]:  # noqa: ANN001, N803
    """v5.22.4 UF-19(C0 "문장마다 카메라 이동" 금지) — shot_grammar.max_consecutive_move_sentences 만큼 연속 문장이
    모두 카메라 이동(move 키)을 시작하면 hard. 장면당 이동 수(shots warning)와 별개로 '문장마다' 패턴만 본다."""
    n = SG.max_consecutive_move_sentences
    starts = [k.t for k in P.keys if k.mode == "move"]
    run: list[str] = []
    for s in P.plan.sentences:
        if any(s.t0 - 0.05 <= t < s.t1 for t in starts):
            run.append(s.sid)
            if len(run) >= n:
                return [f"[camera-per-sentence] 연속 {len(run)}문장({', '.join(run[-n:])})이 모두 카메라 이동을 시작한다 — "
                        "문장마다 카메라를 움직이지 않는다(C0). 숏을 장면 단위로 묶는다"]
        else:
            run = []
    return []


def check_stage_continuity(P) -> list[str]:  # noqa: ANN001, N803
    """무대 연속성 — engine.shots.stage_continuity 한 곳. 상세는 "[규칙 키] 설명"(D-0077: 영문 키)."""
    from engine.shots import stage_continuity  # noqa: PLC0415

    return [f"[{k}] {msg}" for k, msg in stage_continuity(P.shots)]


def check_genre_elements(P) -> list[str]:  # noqa: ANN001, N803
    """요소 등록 — 연출이 쓴 요소가 등록 요소(registries event_types·panel_kinds·badge_kinds·primitives) 밖이면 요소마다 한 줄.
    v7.4.0 UF-403: 장르는 톤 프리셋이다 — 장르 프로필 primitives(reuse ∪ new)는 추천 목록이지 허용 목록이 아니다. 어떤 장르든 등록 요소는 모두 쓴다."""
    from genres.elements import outside  # noqa: PLC0415
    from schemas.genre_models import registered_elements  # noqa: PLC0415

    g = P.R.cache["genre"]
    return [f"[genre-element] {name!r} ×{n} — 등록 요소가 아니다(registries)"
            for name, n in outside(g["elements_used"], registered_elements()).items()]


def check_subtitles(P) -> list[str]:  # noqa: ANN001, N803
    from script.lint import subtitle_lines  # noqa: PLC0415

    return [f"{s.sid} 자막 {n}줄 > {QA.subtitle_lines_max}" for s in P.plan.sentences
            if (n := subtitle_lines(s.text)) > QA.subtitle_lines_max]


def check_forbidden(P, provenance: dict) -> list[str]:  # noqa: ANN001, N803
    out: list[str] = []
    allowed = set(R_.registries.event_types)
    out += [f"레지스트리 밖 이벤트 {e['type']}" for e in P.events if e["type"] not in allowed]
    if provenance.get("features_used", {}).get("vignette"):
        out.append("비네팅 켜짐")
    if list(R_.hud.allowed_corner_elements) != ["date_badge"]:
        out.append(f"모서리 요소 {R_.hud.allowed_corner_elements} — 날짜만 허용")
    return out


def check_label_glyphs(drawn: list[tuple[str, float, str | None, str]]) -> list[str]:
    """v4.5.0 사용자 결정 D85(C9) — 검증 라벨(<미검증> 등)은 영상 본문 어디에도 그리지 않는다. drawn = 프리뷰 컷에 그린 글자.
    엔딩 카드 안내 줄(end_card.notice_unverified)은 라벨 문구를 쓰지 않으므로 역할 예외가 필요 없다."""
    labs = [v for v in R_.script_schema.labels.values() if v]
    hits = sorted({(lab, s) for lab, _, _, s in drawn for v in labs if v in s})
    return [f"[label-in-body] {lab}: 검증 라벨 {s!r} 를 화면에 그렸다 — 본문 표기 금지(C9), 엔딩 카드 마지막 줄 건수만" for lab, s in hits]


def check_media_upscaled(P) -> list[str]:  # noqa: ANN001, N803
    """원본이 장치 해상도보다 작아 늘려 그리는 미디어(경고). 사진은 켄 번스 최대 배율까지 본다."""
    OP = P.R.out  # noqa: N806
    A = P.R.assets  # noqa: N806
    out: list[str] = []
    for e in P.events:
        if e["type"] not in ("photo", "clip", "cutout"):
            continue
        m = A.media_assets[e["mid"]]
        if e["type"] == "clip":
            A.load_clip(m.file)
            src = int(A.clips[m.file].shape[2])
        else:
            src = A.source_width(f"media:{m.file}")
        need = OP.px_i(e["w"] * (KEN_BURNS_MAX if e["type"] == "photo" else 1))
        if src < need:
            out.append(f"[media-upscaled] {e['type']} {e['mid']} 원본 폭 {src}px < {OP.name} 장치 폭 {need}px")
    return out


def check_glyph_size(drawn: list[tuple[str, float, str | None, str]]) -> list[str]:
    """drawn = [(컷 라벨, 크기, 역할, 문자열)] — 프리뷰가 컷을 그리며 모은 글자(typography.GLYPH_LOG). 같은 (크기·역할·문자열)은 한 번만."""
    lo = R_.layout_480p.min_font_px
    ex = set(QA.glyph_size_exempt)
    seen: set[tuple] = set()
    out: list[str] = []
    for lab, size, role, s in drawn:
        if size < lo and role not in ex and (size, role, s) not in seen:
            seen.add((size, role, s))
            out.append(f"[glyph-size] {lab} 글자 {size:g}px < 최소 {lo:g}px(화면 높이 {size / H_OUT:.2%}) 역할 {role or '없음'} — {s[:40]!r}")
    return out


def check_audio(P) -> tuple[list[str], list[str], dict]:  # noqa: ANN001, N803
    """오디오 QA(v3.4.0 D-0060 작업 6·D-0061) — audio/qa.py 한 경로. mux 단계(out/mix.f32·final.mp4 뒤)에서 부른다.
    (hard 지적: 통합 음량·트루 피크·음악 레벨·mix 피크, warning: 문장 RMS 편차, AudioQA dict)."""
    from audio.qa import audio_qa  # noqa: PLC0415

    from audio.registry import bed_scale  # noqa: PLC0415

    ids = sorted(r for r in (P.R.cache.get("credit_refs") or ()) if r.startswith("music."))
    scales = [bed_scale(i) for i in ids] or [1.0]   # v7.4.0 D935(PIPELINE-AP-031) — 곡별 음량 배율(D923)만큼 판정 범위를 옮긴다
    q = audio_qa(P.root / "out", P.plan.sentences, has_music=bool(ids), bed_scales=(min(scales), max(scales)))
    return q.issues(), q.warnings(), q.model_dump()


def _rel_lum(rgb: "np.ndarray") -> "np.ndarray":
    """sRGB(0~1) → 상대 휘도(WCAG)."""
    c = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def _ratio(a: float, b: float) -> float:
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def measure_contrast(snap: tuple[bytes, int, int], log: list) -> list[dict]:
    """v5.18.0 D-0161 §4 — 렌더 프레임의 실제 합성 배경 대비(가이드 23 §7: 색상 코드끼리 비교하지 않는다).
    snap = 그 프레임의 지도 층 합성본(지형·국경·지도 이벤트·지명까지, 그 위 카드·패널·사진·전면 카드 전) — 가림이 대비를 흐리지 않게.
    글자: 상자(장치 px, 1px 여유) 휘도의 중앙값 = 배경(글자 테두리·지형 합성), 글자색 쪽 극값(3·97 백분위) = 글자.
    도형(경로 선): 선 점 2px 안의 선색 쪽 극값 ↔ 법선 양쪽 7px 의 3×3 중앙값. 알파 < map_contrast_min_alpha 는 재지 않는다."""
    import numpy as np  # noqa: PLC0415

    data, w, h = snap   # 지도 층 합성본(engine.render.render_frame — 카드·패널 전), RGB24 = BGRX
    buf = np.frombuffer(data, np.uint8).reshape(h, w, 4)[:, :, :3][..., ::-1]
    L = _rel_lum(buf.astype(np.float64) / 255.0)  # noqa: N806
    out: list[dict] = []
    for kind, geom, col, a, name in log:
        if kind != "aux" and a < QA.map_contrast_min_alpha:   # 보조 지명은 처음부터 반투명(설계) — 알파로 거르지 않고 기록만
            continue
        fl = float(_rel_lum(np.asarray(col, np.float64)))
        if kind == "shape":
            px, py, nx, ny = geom
            xi, yi = int(round(px)), int(round(py))
            if not (9 <= xi < w - 9 and 9 <= yi < h - 9):
                continue
            core = L[yi - 2:yi + 3, xi - 2:xi + 3].ravel()
            side = [L[int(round(py + s * 7 * ny)) - 1:int(round(py + s * 7 * ny)) + 2,
                      int(round(px + s * 7 * nx)) - 1:int(round(px + s * 7 * nx)) + 2] for s in (-1, 1)]
            bg = float(np.median(np.concatenate([x.ravel() for x in side if x.size])))
        else:   # v5.21.2 — 글자 대비는 engine.contrast 한 경로(국소 보정과 같은 식)
            from engine.contrast import text_box_ratio  # noqa: PLC0415

            m = text_box_ratio(L, geom, col)
            if m is not None:
                out.append({"kind": kind, "name": name, **m})
            continue
        fg = float(np.percentile(core, 3 if fl < bg else 97))
        out.append({"kind": kind, "name": name, "ratio": round(_ratio(fg, bg), 2), "fg": round(fg, 3), "bg": round(bg, 3)})
    return out


def check_map_contrast(P, kind: str) -> list[str]:  # noqa: ANN001, N803
    """[map-contrast] — required 글자 < map_contrast_text(hard) | shape 경로 < map_contrast_shape(warning). 요소마다 최저값 한 줄."""
    lim = QA.map_contrast_text if kind == "required" else QA.map_contrast_shape
    if kind == "shape":   # 선은 컷·경로마다 표본 중앙값(선이 해안·다른 선과 겹치는 한 점이 판정을 흔들지 않게)
        by: dict[tuple[str, str], list[float]] = {}
        for cut, m in P.R.cache.get("map_contrast") or []:
            if m["kind"] == "shape":
                by.setdefault((m["name"], cut), []).append(m["ratio"])
        bad = sorted((float(np.median(v)), n, c) for (n, c), v in by.items() if np.median(v) < lim)
        return [f"[map-contrast] 선 {n!r} 대비 중앙값 {r:.2f} < {lim:g} ({c})" for r, n, c in bad]
    worst: dict[str, tuple[float, str]] = {}
    for cut, m in P.R.cache.get("map_contrast") or []:
        if m["kind"] == kind and m["ratio"] < lim and (m["name"] not in worst or m["ratio"] < worst[m["name"]][0]):
            worst[m["name"]] = (m["ratio"], cut)
    return [f"[map-contrast] 글자 {n!r} 대비 {r:.2f} < {lim:g} ({cut})" for n, (r, cut) in sorted(worst.items())]


def contrast_summary(P) -> dict | None:  # noqa: ANN001, N803
    """provenance map_contrast — 종류별 최저 5개(이름·값·컷)와 측정 수. 측정이 없으면 None(P5)."""
    ms = P.R.cache.get("map_contrast") or []
    if not ms:
        return None
    out: dict = {}
    for kind in ("required", "aux"):
        rows = sorted((m["ratio"], m["name"], cut) for cut, m in ms if m["kind"] == kind)
        out[kind] = {"n": len(rows), "lowest": [{"ratio": r, "name": n, "cut": c} for r, n, c in rows[:5]]}
    by: dict[tuple[str, str], list[float]] = {}
    for cut, m in ms:
        if m["kind"] == "shape":
            by.setdefault((m["name"], cut), []).append(m["ratio"])
    rows = sorted((round(float(np.median(v)), 2), n, c) for (n, c), v in by.items())
    out["shape"] = {"n": sum(len(v) for v in by.values()), "routes": len(rows), "basis": "컷·경로별 표본 중앙값",
                    "lowest": [{"ratio": r, "name": n, "cut": c} for r, n, c in rows[:5]]}
    return out


def run_checks(P, times: list[float], provenance: dict, drawn: list[tuple[str, float, str | None, str]],  # noqa: ANN001, N803
               labels: list[str] | None = None) -> dict:
    """모든 검사 → checks.json 내용. hard 합계가 0 이어야 시각 검수로 간다. drawn = 프리뷰 컷에 그린 글자(glyph_size·정직성),
    labels = 컷 라벨(drawn 의 첫 칸, 없으면 preview 기본 "t=…")."""
    from engine.honesty import judge, project_metas  # noqa: PLC0415

    skip = profile_skips(P)
    run: dict[str, Callable[[], list[str]]] = {
        "overlap": lambda: [w for w in placement_warnings(P.events, P.R.assets.media_assets)] + check_label_hidden(P),
        "offscreen": lambda: check_offscreen(P) + check_endcard_overflow(P),
        "glyphs": lambda: check_glyphs(P),
        "glyph_size": lambda: check_glyph_size(drawn),
        "shots": lambda: check_shots(P),
        "media_beats": lambda: list(density_report(P.events, P.R.tb, P.plan.total)["warnings"])
        + article_candidate_usage(P.root, P.plan, P.events)["warnings"],   # v5.19.0 D-0163 §2 — [article-unused]·[article-density]
        "media_upscaled": lambda: check_media_upscaled(P),
        "endcard_roll": lambda: check_endcard_roll(P),
        "labels": lambda: check_labels(P, times),
        "date": lambda: [f"{s.sid} 날짜 형식 {s.date!r}" for s in P.plan.sentences if not is_era_date(s.date)],
        "subtitles": lambda: check_subtitles(P),
        "rights": lambda: [],   # load_project 가 권리 점검(check_credits·validate_media)에서 실패하면 여기까지 오지 않는다
        "forbidden": lambda: check_forbidden(P, provenance) + check_label_glyphs(drawn),
        "stage_continuity": lambda: check_stage_continuity(P),
        "camera_continuity": lambda: check_camera_continuity(P),   # v5.21.9 D-0191 §1-1
        "card_exposure": lambda: check_card_exposure(P),           # v5.21.10 D-0191 §1-2
        "route_label_cross": lambda: route_label_report(P)["cross"],      # v5.21.11 D-0191 §1-3·D-0192
        "route_label_overlap": lambda: route_label_report(P)["overlap"],  # v5.21.11 D-0192·D-0199
        "article_backdrop": lambda: check_article_backdrop(P),           # v5.21.12 D-0193
        "quote_in_script": lambda: check_quote_in_script(P),             # v5.21.13 D-0194
        "route_missing": lambda: story_geo_report(P)["route_missing"],                 # v5.21.14 D-0195·D-0197(warning)
        "route_missing_other": lambda: story_geo_report(P)["route_missing_other"],     # v5.21.14 (hard — 다른 경로만 = 오해)
        "frame_missing": lambda: story_geo_report(P)["frame_missing"],                 # v5.21.14 D-0199(warning)
        "frame_missing_target": lambda: story_geo_report(P)["frame_missing_target"],   # v5.21.14 (hard — 이동·공격 대상 화면 밖)
        "battle_geo": lambda: check_battle_geo(P),            # v5.22.0 D-0200 UF-08(warning)
        "bgm_decision": lambda: check_bgm_decision(P),        # v5.22.2 UF-16·30·93(hard)
        "endcard_black": lambda: check_endcard_black(P),      # v5.22.3 UF-35(hard)
        "template_label": lambda: check_template_label(P),    # v7.4.0 UF-147 D-0302(hard)
        "spoken_number_visible": lambda: check_spoken_number_visible(P),   # v7.4.0 UF-304 D-1008 §3(hard)
        "invest_notice": lambda: check_invest_notice(P),      # v7.4.0 D-0278 §4.3(hard)
        "camera_per_sentence": lambda: check_camera_per_sentence(P),   # v5.22.4 UF-19(hard)
        "label_jump": lambda: check_label_jump(P),   # v5.22.7 D209(hard)
        "camera_speed": lambda: check_camera_speed(P),   # v6.0.2 UF-97 D-0216(hard)
        "camera_bounds": lambda: check_camera_bounds(P),   # v7.1.0 UF-99 D-0220(hard)
        "title_backdrop": lambda: check_title_backdrop(P),   # v6.0.2 UF-98 D-0216(hard)
        "cutaway_churn": lambda: cutaway_churn(P.events),     # v7.4.0 UF-110 D-0229 §2.3(hard)
        "transition_camera": lambda: transition_camera(P.plan.transitions, P.plan.sentences, P.keys),   # v7.4.0 UF-105 D-0229 §2.2(hard)
        "unit_glyph_font": lambda: check_unit_glyph_font(P),  # v7.4.0 UF-111 D-0229 §2.4(hard)
        "media_unused": lambda: check_media_unused(P),   # v7.4.0 UF-118 D-0238(hard)
        "inset_clipped": lambda: check_inset_clipped(P),   # v7.4.0 D-0240 §2(hard)
        "badge_clipped": lambda: check_badge_clipped(P),   # v7.4.0 D-0244(hard)
        "series_unused": lambda: check_series_unused(P),   # v7.4.0 D-0245(UF-126, hard)
        "panel_dropped": lambda: check_panel_dropped(P),   # v7.4.0 D-0245(UF-126, hard)
        "card_over_panel": lambda: check_card_over_panel(P),   # v7.4.0 D-0248(UF-129, hard)
        "article_outlet": lambda: check_article_outlet(P),   # v7.4.0 D-0250(UF-130, hard)
        "catalog_label_overlap": lambda: check_catalog_label_overlap(P),   # v7.4.0 D-0251 §1.1(hard, 카탈로그 판만)
        "chart_only_run": lambda: [f"[chart-only-run] {a:.1f}~{b:.1f}초 ({b - a:.1f}초) 차트·카드만 보인다 — 상한 {QA.chart_only_run.max_sec:g}초. "
                                   "사건 핀·인물·사진·기사·인용·지도 중 하나를 넣는다(UF-135)" for a, b in chart_only_runs(P)
                                   if b - a > QA.chart_only_run.max_sec],   # v7.4.0 D-0252(hard). 회귀 기준 면제 = waive_regression(D-0311)
        "scene_visual_void": lambda: check_scene_visual_void(P, provenance),   # v7.4.0 D-0312 §1-1(hard)
        "flight_unsourced": lambda: check_flight_unsourced(P),   # v7.4.0 D-0316 ①(hard)
        "badge_covered": lambda: check_badge_covered(P),   # v7.4.0 D-0329 ②(hard)
        "caption_overflow": lambda: check_caption_overflow(P),   # v7.4.0 D-0333(hard)
        "chart_overload": lambda: chart_overload(chart_world(P)[2] if chart_world(P) else []),   # v7.4.0 D-0339(hard, UF-154)
        "chart_layers_min": lambda: chart_layers_min(P.events, (P.R.cache.get("genre") or {}).get("name")),   # v7.4.0 D-0339(hard, UF-151)
        "secondary_axis_single": lambda: secondary_axis_single(P.events),   # v7.4.0 D-0339(hard, UF-152)
        "bars_from_zero": lambda: bars_from_zero(P.events, P.R.cache.get("series_range") or {}),   # v7.4.0 D-0339 T3(hard, D-0278 §4.1)
        "estimate_actual_pair": lambda: estimate_actual_pair(P.events),   # v7.4.0 D-0339 T3(hard, D-0315 ②)
        "grid_text_cross": lambda: check_grid_text_cross(P),   # v7.4.0 D-0339(hard, UF-155)
        "bar_border": lambda: check_bar_border(P),   # v7.4.0 D-0339(hard, UF-202)
        "element_hold": lambda: check_element_hold(P),     # v7.4.0 D-0462(hard, UF-171)
        "panel_part_hold": lambda: check_panel_part_hold(P),   # v7.4.0 UF-917·UF-919(hard)
        "map_still": lambda: check_map_still(P),               # v7.4.0 UF-920(hard)
        "media_overlap": lambda: check_media_overlap(P),   # v7.4.0 D-0462(hard, UF-172)
        "media_sentence_span": lambda: waive_regression(P, "media_sentence_span", check_media_sentence_span(P)),   # v7.4.0 D-0470(hard, UF-173)
        "map_opening": lambda: waive_regression(P, "map_opening", check_map_opening(P)),                         # v7.4.0 D-0470(hard, UF-173)
        "map_cover_share": lambda: waive_regression(P, "map_cover_share", check_map_cover_share(P)),             # v7.4.0 D-0470(hard, UF-173)
        "sa_obligation": lambda: check_sa_obligation(P),
        "structure_text_offscreen": lambda: check_structure_text_offscreen(P),
        "data_stage_bare_on_backdrop": lambda: check_data_stage_bare_on_backdrop(P),
        "island_inner_pad": lambda: check_island_inner_pad(P),                                                  # v7.4.0 D-1010 §1(hard, UF-305)
        "lane_empty": lambda: check_lane_empty(P),                                                              # v7.4.0 D-1010 §2(hard, UF-306)                            # v7.4.0 감독 D619(hard, UF-304)                                  # v7.4.0 감독 D616(hard)                                                          # v7.4.0 사용자 결정 D612(hard)
        "credit_garbled": lambda: check_credit_garbled(P),                                                        # v7.4.0 D-0470(hard, RIGHTS-AP-002)


        "map_event_covered": lambda: waive_regression(P, "map_event_covered", check_map_event_covered(P)),   # v7.4.0 D-1000 S3(hard, UF-173). 골든 2건 = 회귀 기준 면제
        "label_under_media": lambda: check_label_under_media(P),   # v7.4.0 R-0294 판정(hard)
        "band_line_outside": lambda: check_band_line_outside(P),   # v7.4.0 D-0326(hard, UF-200)
        "photo_subject_background": lambda: check_photo_subject_background(P),   # v7.4.0 D-0327(hard, UF-201)
        "photo_subject_unmatched": lambda: check_photo_subject_unmatched(P),     # v7.4.0 D-0327(hard)
        "backdrop_subject": lambda: check_backdrop_subject(P),                   # v7.4.0 감독 D621 ②(hard, D616 ④)
        "island_text_contrast": lambda: check_island_text_contrast(P),           # v7.4.0 감독 D621 ③(hard, D619·UF-304)
        "photo_age": lambda: check_photo_age(P),                                 # v7.4.0 D-0327(warning)
        "basemap_upscale": lambda: check_basemap_upscale(P),                      # v7.4.0 D-0630 §2 [basemap-upscale]
        "sea_tile_step": lambda: check_sea_tile_step(P),                          # v7.4.0 D-0634 §2 [sea-tile-step]
        "narration_clarity": lambda: check_narration_clarity(P, hard=True),       # v7.4.0 D-0626·D-0628 [narration-clarity]
        "narration_clarity_note": lambda: check_narration_clarity(P, hard=False),
        "evidence_layer": lambda: check_war_history(P)["evidence_layer"],         # v7.4.0 전쟁사 W2 — [evidence-layer-missing](UF-150)
        "period_art_label": lambda: check_war_history(P)["period_art_label"],     # [period-art-label-missing]
        "casualty_unsourced": lambda: check_war_history(P)["casualty_unsourced"], # [casualty-unsourced]
        "symbol_set": lambda: check_war_history(P)["symbol_set"],                 # [symbol-set-mixed]
        "license_mismatch": lambda: check_license_mismatch(P),                    # v7.4.0 D-0606 §2 [license-mismatch]
        "date_jump": lambda: check_date_jump(P),                                  # v7.4.0 D-0619 ⑤·D-0622 [date-jump]
        "battle_sfx": lambda: check_battle_sfx(P),                                # v7.4.0 D-0627 §2-5 [battle-sfx]
        "public_internal_id": lambda: check_public_internal_id(P),                # v7.4.0 D-0634 [public-internal-id]
        "bgm_highlight": lambda: check_bgm_highlight(P),                          # v7.4.0 D-0630 §4 [bgm-highlight](warning)
        "bgm_edit_credit": lambda: check_bgm_edit_credit(P),                      # v7.4.0 D-0630 §4 [bgm-edit-credit]
        "battle_sfx_missing": lambda: check_battle_sfx_missing(P),                # v7.4.0 D-0630 §3(UF-262) [battle-sfx-missing]
        "formation_centered": lambda: check_formation_centered(P),                # v7.4.0 D-0625(UF-255) [formation-centered]
        "terrain3d_seam": lambda: check_terrain3d_seam(P),                        # v7.4.0 D-0619 ① [terrain3d-seam]
        "war_units_approx": lambda: check_war_units_approx(P),                    # v7.4.0 D-0615 §2-1 [war-units-approx]
        "series_date_convention": lambda: check_series_date_convention(P),   # v7.4.0 D-0326(warning)
        "chart_world_split": lambda: check_chart_world_split(P),   # v7.4.0 D-0251 §6.2-2(hard, UF-135 ②)
        "series_label_overlap": lambda: check_series_label_overlap(P),   # v7.4.0 D-0256(hard)
        "chart_edge_bleed": lambda: check_chart_edge_bleed(P),   # v7.4.0 D-0257(hard, UF-137)
        "media_density": lambda: check_media_density(P),   # v7.4.0 D-0261(hard, UF-139)
        "element_gap": lambda: check_element_gap(P),   # v7.4.0 UF-160(hard)
        "label_banned_terms": lambda: check_label_banned_terms(P),   # v7.4.0 UF-161(hard)
        "badge_hold": lambda: check_badge_hold(P),   # v7.4.0 UF-162(hard)
        "area": lambda: check_area(P),   # v7.4.0 D-0290 §3-5(hard) — 주 채움 정직성 5종
        "area_dense": lambda: area_dense(P.events),   # v7.4.0 D-0290 §3-5(warning)
        "bars": lambda: check_bars(P),   # v7.4.0 D-0303 §3(hard, UF-179) — 득표율 막대 정직성·자리
        "bars_no_camera": lambda: bars_no_camera(P),   # v7.4.0 D-0303 §3(warning)
        "label_flicker": lambda: _label_flicker(P)[0],   # v7.4.0 D-0311(hard, UF-175) — 숏 단위 라벨 일정의 재등장·짧은 노출
        "label_churn": lambda: _label_flicker(P)[1],   # v7.4.0 D-0311(warning, UF-175)
        "screen_wording": lambda: screen_wording(P.events, _is_election(P)),   # v7.4.0 D-0309(hard, UF-180·181·182). 회귀 기준 면제 = qa_checks.regression_ref_checks(중간선거 트랙 병합 — 옛 wording_exempt_projects 삭제)
        "symbol_media": lambda: symbol_media(P.plan.sentences, P.events),   # v7.4.0 D-0309(hard, UF-164)
        "admin1_label_missing": lambda: admin1_label_missing(P),   # v7.4.0 D-0309(warning, UF-167)
        "plot_height": lambda: check_plot_height(P),
        "axis_empty_band": lambda: check_axis_empty_band(P),   # v7.4.0 D-0277 §3(hard, UF-142)
        "clip_frame": lambda: check_clip_frame(P),   # v7.4.0 D-0274 §2①②(hard, UF-141)
        "clip_date_mismatch": lambda: check_clip_date_mismatch(P),   # v7.4.0 D-0283 §1(hard)
        "text_restates_narration": lambda: check_text_restates_narration(P),   # v7.4.0 D-0306 §1.2(hard, UF-148)
        "inset_jump": lambda: check_inset_jump(P),   # v7.4.0 D-0300(hard, UF-146)
        "inset_side_change": lambda: check_inset_side_change(P),   # v7.4.0 D-0300(warning)
        "flat_lane": lambda: check_flat_lane(P),   # v7.4.0 D-0263(hard, UF-140)
        "press_credit": lambda: check_press_credit(P, times, drawn),   # v7.4.0 D-0240 §3(hard)
        "static_camera": lambda: check_static_camera(P),   # v7.4.0 D-0241 §1(hard, UF-120)
        "route_speed": lambda: check_route_speed(P),   # v7.4.0 D-0241 §4(hard, UF-123)
        "sea_only_frame": lambda: check_sea_only(P),   # v7.4.0 D-0242(hard, UF-125)
        "unit_ton_glyph": lambda: [f"[unit-ton-glyph] {k}: {s!r} — 화면 무게 단위는 ton(UF-122)" for k, s in unit_ton_hits(P.events)],   # v7.4.0 D-0241 §3(hard)
        "ratio_graphic": lambda: ratio_graphic(P.plan.sentences, P.events),   # v7.4.0 UF-113 D-0229 §2.6(warning)
        "inset_overlap": lambda: check_inset_overlap(P),   # v7.4.0 UF-107 D-0229 §2.7(warning)
        "article_press_missing": lambda: check_article_press_missing(P),   # v7.4.0 UF-109 D-0229 §6(warning)
        "badge_orphan": lambda: badge_orphans(P.events),   # v7.4.0 D-0240 §4(warning)
        "tempo_density": lambda: tempo_density(P.plan.sentences),   # v7.4.0 UF-115 D-0229 §2.9(warning, script.lint 와 같은 함수)
        "portrait_unused": lambda: check_portrait_unused(P),  # v5.22.0 D-0200 UF-10(warning)
        "genre_elements": lambda: check_genre_elements(P),
        "boundary_as_route": lambda: list((P.R.cache.get("geo_check") or {}).get("boundary") or []),
        "geo_unsourced": lambda: check_geo_unsourced(P),
        "geo_mismatch": lambda: check_geo_mismatch(P),
        "map_theme_legacy": lambda: map_theme_legacy(P.R.cache.get("map_theme_warn"), P.R.cache.get("project_id") or P.root.name),   # v7.4.0 UF-903 ③
        "versus_layout_repeat": lambda: check_versus_layout_repeat(P),   # v7.4.0 UF-913(hard)
        "static_window": lambda: check_static_window(P),
        "sentence_still": lambda: check_sentence_still(P),   # v7.4.0 UF-400(warning, 영상 분석)
        "timeline_rescale": lambda: check_timeline_rescale(P),
        "backdrop_rights": lambda: list((P.R.cache.get("backdrop") or {}).get("rights") or []),
        "backdrop_repeat": lambda: list((P.R.cache.get("backdrop") or {}).get("repeat") or []),
        "stage_choice": lambda: list(P.R.cache.get("stage_choice") or []),
        "island_overlap": lambda: check_island_overlap(P),
        "backdrop_main_missing": lambda: check_main_missing(P),
        "card_island": lambda: check_card_island(P),
        "island_label_clip": lambda: check_island_label_clip(P),
        "island_pin_collision": lambda: check_island_pin_collision(P),   # v7.4.0 D-0267(hard)
        "island_label_overlap": lambda: check_island_label_overlap(P),
        "cascade": lambda: check_cascade(P),
        "cascade_label_hidden": lambda: check_cascade_label_hidden(P),
        "subtitle_overlap": lambda: check_subtitle_overlap(P),
        "label_collision": lambda: check_label_collision(P),   # v5.6.0 RENDER-AP-009
        "timeline_span": lambda: check_timeline_span(P),       # v5.6.0 RENDER-AP-011
        "route_frame": lambda: check_route_frame(P),           # v5.6.0 RENDER-AP-012
        "panel_overflow": lambda: check_panel_overflow(P),     # v5.6.0 RENDER-AP-013
        "flag_territory": lambda: check_flag_territory(P),     # v5.6.0 RENDER-AP-014
        "badge_over_panel": lambda: check_badge_over_panel(P),  # v5.6.0 RENDER-AP-015
        "opening_establish": lambda: check_opening_establish(P),  # v5.6.0 RENDER-AP-016
        "weapon_photo": lambda: check_weapon_photo(P),         # v5.6.0 RENDER-AP-017(warning)
        "map_contrast": lambda: check_map_contrast(P, "required"),         # v5.18.0 D-0161 §4(hard)
        "map_contrast_shape": lambda: check_map_contrast(P, "shape"),      # v5.18.0 D-0161 §4(warning)
    }
    res = {k: waive_regression(P, k, f()) for k, f in run.items() if k not in skip}   # v7.4.0 D-0311 — 회귀 기준 hard 만 면제(기록)
    waived = P.R.cache.get("regression_waived") or {}
    provenance["regression_waived"] = waived   # 면제한 hard 줄(검사는 돌았다, D-0271 ②) — provenance 는 검사 전에 만들어지므로 여기서 채운다
    notes: dict[str, list[str]] = {}
    if not set(HONESTY) <= skip:
        honesty, notes = judge(project_metas(P, times, labels or [f"t={t:.2f}" for t in times], drawn))
        res.update({k: v for k, v in honesty.items() if k not in skip})
    for k in TERRAIN3D_NA:   # v7.4.0 D-0614 §3 — 해당 없음은 빈 통과가 아니라 사유 기록
        if k in res and (na := terrain3d_na_notes(P)):
            notes[k] = notes.get(k, []) + na
    items = [{"id": k, "severity": "hard" if k in HARD else "warning", "count": len(v), "details": v[:20],
              **({"notes": notes[k][:20]} if notes.get(k) else {}),
              **({"regression_waived": waived[k][:20]} if waived.get(k) else {})} for k, v in res.items()]
    items += [{"id": k, "severity": "hard" if k in HARD else "warning", "count": 0, "details": [], "skipped": True}
              for k in sorted(skip)]
    hard = sum(i["count"] for i in items if i["severity"] == "hard")
    return {"schema_version": 1, "hard": hard, "warnings": sum(i["count"] for i in items if i["severity"] == "warning"),
            "passed": hard == 0, "profile": "animatic" if getattr(P, "animatic", False) else "catalog" if getattr(P, "catalog", False) else "full", "skipped": sorted(skip),
            "tools_used": sorted(used_tools(P)) if tier_skips(P) else None,   # v8.0.0 UF-931 — 도구별 검사를 켠 근거(장르 open 만)
            "thresholds": QA.model_dump(), "items": items}


def chart_only_runs(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """차트·카드만 보이는 연속 구간(v7.4.0 D-0252, rules qa_checks.chart_only_run) — step_sec 표본. 타이틀·엔딩 카드 구간은 끊는다.
    provenance chart_only_runs 와 검사 [chart-only-run] 이 같은 값을 쓴다(P5)."""
    C = QA.chart_only_run  # noqa: N806
    shots = sorted((s for s in (getattr(P, "shots", None) or []) if not s.island), key=lambda s: s.t)

    def stage_at(t: float) -> str:
        return next((s.stage for s in reversed(shots) if s.t <= t), P.R.stage.name)

    def kind(e: dict) -> str:   # chart · neutral · other
        typ = e["type"]
        if typ == "island":
            return "chart" if e.get("kind") in C.chart_island_kinds else "neutral"
        if typ in C.chart_types or (typ == "primitive" and e.get("id") in C.chart_primitives):
            return "chart"
        return "neutral" if typ in C.neutral_types else "other"

    runs: list[tuple[float, float]] = []
    start: float | None = None
    n = int(P.plan.total / C.step_sec) + 1
    for i in range(n):
        t = i * C.step_sec
        act = [e for e in P.events if e["t0"] <= t <= e["t1"]]
        ks = {kind(e) for e in act}
        covered = any(e["type"] == "panel" for e in act)
        only = (not P.R.tb.in_fullcard(t) and "chart" in ks and "other" not in ks
                and not (stage_at(t) in C.map_stages and not covered))
        if only and start is None:
            start = t
        elif not only and start is not None:
            runs.append((round(start, 2), round(t, 2)))
            start = None
    if start is not None:
        runs.append((round(start, 2), round(P.plan.total, 2)))
    return runs


def check_chart_world_split(P) -> list[str]:  # noqa: ANN001, N803
    """[chart-world-split] hard(v7.4.0 D-0251 §6.2-2, UF-135 ② "같은 축척 혹은 같은 차트 안에서 움직이거나 보여주는게 아니니까") —
    island 이벤트가 2개 이상인 영상에서 같은 단위의 series 가 서로 다른 레인(= 다른 y 축척)에 그려지면 실패. 레인 범위는 무대가 정한다
    (engine.layers.series.lane_range — 사용자 값 아님). 같은 단위는 한 레인(한 축척) 위에서 카메라가 움직여 보여 준다."""
    if sum(1 for e in P.events if e["type"] == "island") < 2:
        return []
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import record_ids  # noqa: PLC0415

    lanes: dict[str, set[str]] = {}
    for e in P.events:
        if e["type"] == "series":
            for sid in record_ids(e):
                lanes.setdefault(load_series(sid).unit, set()).add(e["lane"])
    rng = P.R.cache.get("series_range") or {}
    out = []
    for unit, ls in sorted(lanes.items()):
        scales = {ln: tuple(round(v, 6) for v in rng[ln]) for ln in sorted(ls) if ln in rng}
        if len(set(scales.values())) > 1:
            out.append(f"[chart-world-split] 단위 {unit!r} 시계열이 레인 {sorted(ls)} 에 다른 축척 {scales} 로 그려진다 — "
                       "같은 단위는 한 레인(한 축척)에 두고 카메라가 그 안에서 움직인다(UF-135)")
    return out


def unplated_end_labels(t: float, lane: str, placed: list) -> list[str]:
    """판 없이 그린 끝값 라벨(v7.4.0 back_and_forth D-0277 §2) — 강조 띠·채움 위에서 대비가 죽는다. 기록 (기준선, 값, 글자 상자, 판 사각형|None)."""
    return [f"[series-label-overlap] t={t:.2f} 레인 {lane} 끝값 라벨 {tuple(round(v, 1) for v in p[2])} 판 없음 — 띠·강조 채움 위 대비"
            " (rules stage_timeline.series.end_label_plate, D-0277 §2)" for p in placed if len(p) < 4 or p[3] is None]


def check_series_label_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """[series-label-overlap] hard(v7.4.0 back_and_forth D-0256) — 같은 레인에 series 둘 이상이 떠 있는 순간, 실제로 그린 끝값 라벨
    글자 상자(engine.layers.series.place_end_label 기록)가 서로 교차하면 실패. 그런 구간만 1초 간격으로 프레임을 그려 잰다."""
    ser = [e for e in P.events if e.get("type") == "series" and e.get("style") != "projection"]
    if not ser:
        return []
    from engine.layers.series import axis_label_boxes  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    world = chart_world(P)
    times: set[float] = set()
    for a in ser:   # v7.4.0 — 끝값 라벨 ↔ 축 눈금 라벨(감독 지적 preview_v8)도 보므로 시리즈 하나여도 1초 간격
        times |= {round(a["t0"] + k, 2) for k in range(int(max(0.0, a["t1"] - a["t0"])) + 1)}
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    rng = P.R.cache.get("series_range") or {}
    out: list[str] = []
    for t in sorted(times):
        P.R.cache.pop("series_end_labels", None)   # 이 프레임에 그린 라벨만
        render_frame(P, min(P.n_frames - 1, max(0, int(t * FPS))))
        reg = P.R.cache.get("series_end_labels") or {}
        for lane, placed in (reg.get("lanes") or {}).items():
            boxes = [p[2] for p in placed]
            out += unplated_end_labels(t, lane, placed)   # v7.4.0 D-0277 §2 — 끝값 라벨 ↔ 띠·강조 채움: 판이 곧 장치
            out += [f"[island-pin-collision] t={t:.2f} 레인 {lane} 끝값 라벨 판 {tuple(round(v, 1) for v in p[2])} 이 핀 맥동 고리를 덮는다 — 위·왼쪽 자리도"
                    " 막혔다(D-0283 §2)" for p in placed if len(p) > 4 and p[4]]
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                        out.append(f"[series-label-overlap] t={t:.2f} 레인 {lane} 끝값 라벨 {tuple(round(v, 1) for v in a)} ↔ "
                                   f"{tuple(round(v, 1) for v in b)} — rules stage_timeline.series.end_label_min_gap_px")
            v = _series_view(P, world, t)
            if v is None or lane not in rng:
                continue
            unit = next(load_series_unit(e) for e in ser if e["lane"] == lane)
            for a in boxes:
                for b in axis_label_boxes(ctx, v, world[0], lane, rng[lane], unit, boxes):   # 그리기와 같이 겹치는 눈금 라벨은 생략된다
                    if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                        out.append(f"[series-label-overlap] t={t:.2f} 레인 {lane} 끝값 라벨 {tuple(round(x, 1) for x in a)} ↔ 축 눈금 라벨 "
                                   f"{tuple(round(x, 1) for x in b)} — 끝값 라벨이 비키지 못했다")
    return list(dict.fromkeys(out))


def load_series_unit(e: dict) -> str:
    from data.series import load_series  # noqa: PLC0415

    return load_series(e["series_id"]).unit


def _series_view(P, world, t: float) -> "View | None":  # noqa: ANN001, N803
    """끝값 라벨을 그린 좌표계의 뷰 — 시간축 주 무대(틀 원점 포함) 또는 차트 아일랜드(상자 원점 0, 그리기가 상자로 옮긴 좌표)."""
    if world is None:
        return None
    st = P.R.stage
    if st.name == "timeline":
        return View(st, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
    chart = P.R.cache.get("island_chart")
    isl = next((e for e in P.events if e.get("type") == "island" and e.get("kind") == "chart" and e["t0"] <= t <= e["t1"]), None)
    if not chart or isl is None:
        return None
    from engine.island import chart_view, island_box  # noqa: PLC0415

    return chart_view(chart, t, island_box(isl))


def chart_text_boxes(stage, v: View, events: list[dict], t: float, rng: dict, dx: float = 0.0,  # noqa: ANN001
                     dy: float = 0.0) -> list[tuple[str, tuple]]:
    """시간축 세계의 글자 상자(화면 설계 px) — 레인 이름·레인 출처 줄·축 값(그리는 함수와 같은 자리). dx·dy = 아일랜드 상자 원점.
    레인 이름·축 값 = engine.layers.series.world_text_boxes(격자선 그리기와 같은 함수 — v7.4.0 D-0339 무대 표면 글자 크기·막대 축 숫자만)."""
    import cairo  # noqa: PLC0415

    from engine.layers.series import axis_unit, source_line_boxes, source_style, world_text_boxes  # noqa: PLC0415
    from engine.typography import tw  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    fs, ff = source_style()   # v7.4.0 2a — skin 출처 글꼴(그리기와 같은 값)
    sh = lambda b: (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)  # noqa: E731
    out: list[tuple[str, tuple]] = [(n, sh(b)) for n, b in world_text_boxes(stage, v, {})]
    axes: dict = {}
    for e in events:
        if e.get("type") != "series" or not e["t0"] <= t <= e["t1"] or e.get("slot", 0):
            continue
        for k, (s, sx, by) in enumerate(source_line_boxes(ctx, v, stage, e)):   # v7.4.0 D-0265 — 접힌 줄마다(그리기와 같은 자리)
            out.append((f"출처 줄 {e['lane']}" + (f" {k + 1}" if k else ""), (sx + dx, by - fs + dy, sx + tw(ctx, s, fs, ff) + dx, by + dy)))
        if e["lane"] in rng and not e.get("detail") and not e.get("secondary"):
            axes.setdefault(e["lane"], (rng[e["lane"]], axis_unit(e)))
    out += [(n, sh(b)) for n, b in world_text_boxes(stage, v, axes) if n.startswith("축 값")]
    return out

FLAT_LANE_STEP_SEC = 0.5   # 카메라가 보여 준 날짜 구간 표본 간격


def chart_world(P) -> "tuple[object, object, list[dict]] | None":  # noqa: ANN001, N803
    """시간축 세계 (무대, 카메라 배열, 시간축 이벤트) — 시간축 주 무대, 아니면 차트 아일랜드(v7.4.0 — 같은 장치를 두 경로에, C12 §3)."""
    st = P.R.stage
    if st.name == "timeline":
        return st, P.cams, P.events
    chart = (getattr(P.R, "cache", None) or {}).get("island_chart")
    if chart:
        return chart["stage"], chart["cams"], chart["events"]
    return None


def visited_dates(st, P, cams=None) -> "tuple[date, date] | None":  # noqa: ANN001, N803
    """영상 동안 카메라가 화면에 보여 준 날짜 구간 — 프레임 표본의 보이는 x 범위 합(cams 없으면 주 무대 카메라)."""
    from datetime import timedelta  # noqa: PLC0415

    cams = P.cams if cams is None else cams
    if cams is None:
        return None
    xs0, xs1 = math.inf, -math.inf
    for i in range(0, len(cams), max(1, int(FLAT_LANE_STEP_SEC * FPS))):
        v = View(st, cams[i])
        xs0, xs1 = min(xs0, v.x0), max(xs1, v.x0 + v.w)
    if xs0 == math.inf:
        return None
    to_d = lambda x: st.cfg.start + timedelta(days=round(st.date_of(max(0.0, x))))  # noqa: E731
    return to_d(xs0), to_d(xs1)


def flat_lanes(P) -> list[tuple[str, float, tuple[float, float]]]:  # noqa: ANN001, N803
    """(레인, 그려진 세로 폭 ÷ 레인 값 범위, 보인 값 범위) — 카메라가 보여 준 날짜 구간 안의 그 레인 레코드 값으로 잰다(v7.4.0 D-0263)."""
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import record_ids  # noqa: PLC0415

    from engine.layers.series import record_points  # noqa: PLC0415

    world = chart_world(P)
    rng = P.R.cache.get("series_range") or {}
    if world is None or not rng:
        return []
    st, cams, events = world
    span = visited_dates(st, P, cams)
    out = []
    from engine.layers.series import zero_lane  # noqa: PLC0415

    for lane, (lo, hi) in rng.items():
        if zero_lane(events, lane):   # v7.4.0 감독 승인(2026-10-30) — 막대·쌓임 레인은 0 기준: 평평함이 아니라 크기 비교가 뜻([bars-from-zero])
            continue
        vs = [v for e in events if e.get("type") == "series" and e.get("lane") == lane and not e.get("secondary") for sid in record_ids(e)
              for d, v in record_points(load_series(sid)) if span is None or span[0] <= d <= span[1]]   # 전망 점(scatter)도 그려진 데이터
        if not vs or hi <= lo:
            continue
        out.append((lane, (max(vs) - min(vs)) / (hi - lo), (min(vs), max(vs))))
    return out


def plot_height(P) -> "tuple[float, float] | None":  # noqa: ANN001, N803
    """(플롯 세로 합 px, 액자 안쪽 높이 px) — 시간축 주 무대 틀 또는 차트 아일랜드 상자. series 없으면 None(P5).
    플롯 = 값 레인 띠 세로 합(레인 수 × 세로 척도). provenance plot_height 와 검사 [plot-height] 가 같은 값을 쓴다."""
    cw = chart_world(P)
    if cw is None or not any(e["type"] == "series" for e in cw[2]):
        return None
    st = cw[0]
    plot = st.n * st.y_px_per_unit
    if getattr(st, "island", False):
        from engine.island import island_box  # noqa: PLC0415

        hs = [island_box(e)[3] for e in P.events if e["type"] == "island" and e.get("kind") == "chart"]
        return (plot, max(hs)) if hs else None
    frame = getattr(st, "frame", None)
    return (plot, frame[3]) if frame is not None else None


def media_shot_date(a) -> "date | None":  # noqa: ANN001 — MediaAsset
    """사진·영상 촬영일 — 화면 출처 줄(file_note)의 연·월·일, 없으면 레지스트리 date 의 ISO 날짜. 일 단위로 못 읽으면 None(판정 안 함).
    파서는 schemas.era_date 하나(v7.4.0 전쟁사 W1)."""
    return _media_shot_date(a.file_note or "", a.date or "")


def sentence_date_at(P, t: float) -> "date | None":  # noqa: ANN001, N803
    """시각 t 에 걸린(또는 직전) 문장의 날짜(서기 일 단위만 — 월·연·대략·기간·기원전 문장은 None)."""
    sent = [s for s in P.plan.sentences if s.t0 <= t + 0.05]
    if not sent:
        return None
    return day_date(sent[-1].date)


def check_clip_date_mismatch(P) -> list[str]:  # noqa: ANN001, N803
    """[clip-date-mismatch] hard(v7.4.0 back_and_forth D-0283 §1, C0 "자료사진·자료 영상 표기") — 사진·영상 촬영일과 붙은 문장 날짜가
    rules media.file_clip_date_gap_days 이상 차이 나는데 자료사진·자료 영상 표기(is_file_photo)가 없으면 실패. geo strikes(7.7 촬영)가 2.28 공습 문장에."""
    gap = R_.media.file_clip_date_gap_days
    reg = P.R.assets.media_assets
    out = []
    for e in P.events:
        if e["type"] not in ("clip", "photo") or e.get("mid") not in reg:
            continue
        a = reg[e["mid"]]
        if a.is_file_photo:
            continue
        d_m, d_s = media_shot_date(a), sentence_date_at(P, e["t0"])
        if d_m is not None and d_s is not None and abs((d_m - d_s).days) >= gap:
            out.append(f"[clip-date-mismatch] {e['type']} {e['mid']} t={e['t0']:.2f} 촬영일 {d_m} ↔ 문장 날짜 {d_s}({abs((d_m - d_s).days)}일) — "
                       f"자료사진·자료 영상 표기 항목(is_file_photo true)으로 등재해 쓴다(D-0283 §1)")
    return out


RESTATE_TYPES = ("panel", "cascade", "marker", "island")   # 남는 화면 글자 요소(v7.4.0 D-0306 §1.2)
RESTATE_KEYS = frozenset({"title", "subtitle", "label", "sub", "line", "role", "items"})   # items = v7.4.0 D-0316 ②(checklist·cascade 목록)
WORD_RE = re.compile(r"[0-9A-Za-z가-힣%.~·]+")


def _stem(w: str) -> str:
    """어절 끝 조사 하나를 뗀다(v7.4.0 D-0316 ② — "경유의"·"경유" 를 같은 말로). 떼고 남은 글자가 1자 미만이면 그대로. 목록 = rules qa_checks.restate_particles(긴 것부터)."""
    for p in sorted(QA.restate_particles, key=len, reverse=True):
        if w.endswith(p) and len(w) - len(p) >= 1:
            return w[: -len(p)]
    return w


def _words(s: str) -> set[str]:
    return {_stem(w.strip(".·~")) for w in WORD_RE.findall(s) if len(w.strip(".·~")) >= 2}


def _screen_texts(v: object) -> list[str]:
    if isinstance(v, dict):
        return [x for k, val in v.items() for x in ([val] if k in RESTATE_KEYS and isinstance(val, str)
                                                 else [" ".join(i for i in val if isinstance(i, str))] if k in RESTATE_KEYS and isinstance(val, list) and any(isinstance(i, str) for i in val)
                                                 else _screen_texts(val) if isinstance(val, (dict, list)) else [])]
    if isinstance(v, list):
        return [x for val in v for x in _screen_texts(val)]
    return []


def check_text_restates_narration(P) -> list[str]:  # noqa: ANN001, N803
    """[text-restates-narration] hard(v7.4.0 back_and_forth D-0306 §1.2, 사용자 의견 UF-148 "어짜피 자막으로도, 음성으로도 그 이야기를 하는데 굳이 …") —
    화면 글자(패널·캐스케이드·핀·아일랜드의 제목·라벨·줄)가 그 순간 원고 문장의 어절을 rules qa_checks.restate_overlap_max 이상 되풀이하면 실패.
    rules qa_checks.restate_min_words 어절 미만의 짧은 이름표(지명·인물)는 보지 않는다."""
    mx, mn = R_.qa_checks.restate_overlap_max, R_.qa_checks.restate_min_words
    sents = [(s.t0, s.t1, _words(s.text), s.sid) for s in P.plan.sentences]
    out = []
    for e in P.events:
        if e["type"] not in RESTATE_TYPES:
            continue
        for txt in _screen_texts(e):
            ws = _words(txt)
            if len(ws) < mn:
                continue
            for t0, t1, sw, sid in sents:
                if t0 < e["t1"] and e["t0"] < t1 and len(ws & sw) / len(ws) >= mx:
                    out.append(f"[text-restates-narration] {e['type']} {txt!r} t={e['t0']:.2f} — 문장 {sid} 를 {len(ws & sw) / len(ws):.0%} 되풀이"
                               " (화면 글자는 자막에 없는 수치·이름·목록·출처만, D-0306)")
                    break
    return out


def check_clip_frame(P) -> list[str]:  # noqa: ANN001, N803
    """[clip-frame] hard(v7.4.0 back_and_forth D-0274 §2①②, 사용자 의견 UF-141 "영상도 메인 요소야 … 보충물로서 쓰지 말고") —
    main 클립(clip.role 기본)이 액자 슬롯 clip_frame 밖이거나, 보이는 길이가 역할 범위(rules media_beats.clip_show_sec)를 벗어나면 실패."""
    rng = R_.media_beats.clip_show_sec
    out = []
    for e in P.events:
        if e["type"] != "clip":
            continue
        role = e.get("role", "main")
        if role == "main" and e.get("frame") != "clip_frame":
            out.append(f"[clip-frame] 클립 {e['mid']} t={e['t0']:.2f} 이 구석 상자 — 레퍼런스 영상(role main)은 액자 clip_frame 만."
                       " 현장 보조면 role: broll(UF-141)")
        lo, hi = rng[role]
        if not lo <= e["t1"] - e["t0"] <= hi:
            out.append(f"[clip-frame] 클립 {e['mid']} t={e['t0']:.2f} 길이 {e['t1'] - e['t0']:.1f}초 — {role} 범위 {lo:g}~{hi:g}초(D-0276)")
    return out


def check_axis_empty_band(P) -> list[str]:  # noqa: ANN001, N803
    """[axis-empty-band] hard(v7.4.0 back_and_forth D-0277 §3, 사용자 의견 UF-142 "세로축을 늘리란 말이야") — 축 범위 중 데이터 극값
    (무대 기간 안 실측 + 전망 점) 밖 빈 띠가 한쪽이라도 rules stage_timeline.lane_range.empty_band_max_ratio 를 넘으면 실패.
    플롯은 커졌는데 데이터가 그 안 일부만 쓰는 반쪽 확대(econ 3~5% 의 위 0.5%p)를 잡는다."""
    from engine.layers.series import empty_bands  # noqa: PLC0415

    world = chart_world(P)
    rng = P.R.cache.get("series_range") or {}
    if world is None or not rng:
        return []
    st, _, events = world
    mx = TIMELINE.lane_range.empty_band_max_ratio
    out = []
    from engine.layers.series import zero_lane  # noqa: PLC0415

    for lane, r in rng.items():
        if TIMELINE.lane_range.mode == "zero" or zero_lane(events, lane):   # v7.4.0 감독 승인 — 막대·쌓임 레인은 0 기준이라 빈 띠 개념이 다르다
            continue
        lo_r, hi_r = empty_bands(events, lane, r, st)
        for side, v in (("아래", lo_r), ("위", hi_r)):
            if v > mx + 1e-9:
                out.append(f"[axis-empty-band] 레인 {lane}: 축 {r[0]:g}~{r[1]:g} 중 {side} 빈 띠 {v:.0%} > {mx:.0%} — 범위를 데이터 극값의"
                           " 눈금 내림·올림으로(D-0277 §3, UF-142)")
    return out


def check_plot_height(P) -> list[str]:  # noqa: ANN001, N803
    """[plot-height] hard(v7.4.0 back_and_forth D-0274 §1①, 사용자 의견 UF-142 "그 두 개를 그냥 합쳐서 세로축을 늘리란 말이야") —
    플롯 세로 합 < 액자 안쪽 높이 × rules island.chart.plot_min_ratio. 레인을 쌓아 차트가 눌리면 실패(UF-137·140 부류)."""
    ph = plot_height(P)
    mn = ISLAND.chart.plot_min_ratio
    if ph is None or ph[0] >= ph[1] * mn:
        return []
    return [f"[plot-height] 플롯 세로 {ph[0]:.0f}px = 액자 안쪽 {ph[1]:.0f}px 의 {ph[0] / ph[1]:.0%} < {mn:.0%} — 레인을 줄여(사건은 선 위 핀)"
            " 값 레인이 액자 세로를 쓰게 한다(UF-142)"]


def check_flat_lane(P) -> list[str]:  # noqa: ANN001, N803
    """[flat-lane] hard(v7.4.0 back_and_forth D-0263, 사용자 의견 UF-140 "변동이 크지 않은 데이터… 가로로 펼쳐진 직선으로밖에 안보인다") —
    화면에 보인 구간의 선·계단 세로 폭이 레인 값 범위 × rules stage_timeline.lane_range.flat_lane_min_ratio 미만. 경고로 낮추지 않는다."""
    mn = TIMELINE.lane_range.flat_lane_min_ratio
    return [f"[flat-lane] 레인 {lane}: 화면에 보인 값 {a:g}~{b:g} 가 레인 범위의 {r:.0%} < {mn:.0%} — 무대 기간(stage_config.timeline start·end)을"
            " 보이는 구간에 맞추거나(값 범위는 무대 기간 데이터로 정해진다) 그 레인을 뺀다(UF-140)" for lane, r, (a, b) in flat_lanes(P) if r < mn]


MEDIA_DENSITY_TYPES = ("photo", "clip", "cutout", "backdrop")   # v7.4.0 D-0261 — 실사 이벤트(기사·인셋·뱃지는 세지 않는다). D-0265 §5 — 배경 사진(backdrop)도 실사, 이벤트마다 1장


def _density_kind(e: dict) -> str:
    """세는 종류 이름 — quote 이벤트는 source(고대 사료)가 있을 때만 quote_source, 나머지는 이벤트 타입."""
    return "quote_source" if e.get("type") == "quote" and e.get("source") else str(e.get("type"))


def density_kinds(P) -> tuple[str, ...]:  # noqa: ANN001, N803
    """이 영상에서 세는 종류(v7.4.0 D-0618) — 장르·시대별 rules media_beats.density_count_kinds_by_genre, 없으면 기본."""
    R = getattr(P, "R", None)  # noqa: N806
    cache = R.cache if isinstance(getattr(R, "cache", None), dict) else {}
    by = R_.media_beats.density_count_kinds_by_genre.get((cache.get("genre") or {}).get("name") or "")
    if not by:
        return MEDIA_DENSITY_TYPES
    from schemas.war_history import video_era  # noqa: PLC0415

    try:
        era = video_era([s.date for s in P.plan.sentences])
    except ValueError:
        return MEDIA_DENSITY_TYPES
    return tuple(by.get(era, MEDIA_DENSITY_TYPES))


def media_density(events: list[dict], total_sec: float, kinds: tuple[str, ...] = MEDIA_DENSITY_TYPES) -> tuple[int, float]:
    """(세는 이벤트 수, 분당 개수) — provenance 와 검사 [media-density] 가 같은 값을 쓴다(P5). kinds = density_kinds(P)."""
    n = sum(1 for e in events if _density_kind(e) in kinds)
    return n, n / max(total_sec / 60.0, 1e-9)


def media_density_breakdown(events: list[dict], kinds: tuple[str, ...]) -> dict[str, int]:
    out: dict[str, int] = {}
    for e in events:
        k = _density_kind(e)
        if k in kinds:
            out[k] = out.get(k, 0) + 1
    return out


def visual_voids(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """요소(rules qa_checks.visual_void_types)가 하나도 안 보이는 연속 구간 [(t0, t1)] — 콜드 오픈(첫 타이틀 카드 전)·전면 카드·카메라 이동(move)·dip 전환 중은
    끊는다(v7.4.0 back_and_forth D-0312 §1-1). 검사 [scene-visual-void] 와 provenance visual_void 가 같은 값을 쓴다(P5)."""
    step, kinds = QA.visual_void_step_sec, set(QA.visual_void_types)
    title = [c.t0 for c in P.plan.cards if c.kind == "title"]
    start = min(title) if title else 0.0
    moves = [(k.t, k.t + k.dur) for k in (getattr(P, "keys", None) or []) if k.mode == "move" and k.dur > 0]
    moves += [(e["t0"], e["t1"]) for e in P.events if e["type"] == "dip"]   # 어둡게 넘기는 전환(dip)도 전환 — 빈 구간이 아니다
    spans = [(e["t0"], e["t1"]) for e in P.events if e["type"] in kinds]
    half = load_rules().stage_terrain3d.seam_sec / 2   # v7.4.0 D-0634 §3-2 — 부대가 반쯤 떠오른 뒤부터(들어감 이음 동안은 지형만 보인다)
    spans += [(s.t_in + half, s.t_out) for s in ((getattr(P.R, "cache", None) or {}).get("terrain3d_segments") or [])]   # v7.4.0 D-0615 — 구간 = 움직이는 부대 대형(빈 지도 아님)
    out: list[tuple[float, float]] = []
    run0 = None
    t = start
    while t <= P.plan.total:
        skip = P.R.tb.in_fullcard(t) or any(a <= t <= b for a, b in moves)
        void = not skip and not any(a <= t <= b for a, b in spans)
        if void and run0 is None:
            run0 = t
        elif not void and run0 is not None:
            out.append((round(run0, 2), round(t, 2)))
            run0 = None
        t += step
    if run0 is not None:
        out.append((round(run0, 2), round(P.plan.total, 2)))
    return out


def cited_claims(root: Path) -> set[str]:
    """원고(script.yaml) 문장이 인용한 claim id 전부 — 엔딩 크레딧 보도 출처(press_by_scene)와 같은 입력."""
    import yaml  # noqa: PLC0415

    p = root / "script.yaml"
    if not p.exists():
        return set()
    doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {c for sc in doc.get("scenes") or [] for s in sc.get("sentences") or [] for c in s.get("sources") or []}


def check_flight_unsourced(P) -> list[str]:  # noqa: ANN001, N803
    """[flight-unsourced] hard(v7.4.0 back_and_forth D-0316 ① — showcase_geo act1 "봄부터 이어진 타격" 총괄 문장에 붙은 랴잔 비행이
    특정 타격처럼 읽혔다) — flight 이벤트에 claim 이 없거나, 그 claim 을 원고 문장이 인용하지 않으면 실패. 비행은 출처 있는 특정 타격에만."""
    root = getattr(P, "root", None)
    cited = cited_claims(root) if root is not None else set()
    out = []
    for e in P.events:
        if e["type"] != "flight":
            continue
        c = e.get("claim")
        if not c:
            out.append(f"[flight-unsourced] flight({e.get('kind')}) t={e['t0']:.1f} → ({e.get('lon')}, {e.get('lat')}) — claim 없음. "
                       "출처 있는 특정 타격에만 비행을 쓰고 claim 을 단다. 총괄 문장은 날짜 있는 마커로(D-0316)")
        elif c not in cited:
            out.append(f"[flight-unsourced] flight({e.get('kind')}) t={e['t0']:.1f} claim {c} — 원고 문장이 인용하지 않은 claim(크레딧에 출처가 안 남는다)")
    return out


def check_scene_visual_void(P, provenance: dict | None = None) -> list[str]:  # noqa: ANN001, N803
    """[scene-visual-void] hard(v7.4.0 back_and_forth D-0312 §1-1 — 카드를 지운 자리가 지도+자막뿐으로 남은 showcase_geo 194·206초) —
    요소 없는 구간 ≥ rules qa_checks.visual_void_max_sec 이면 실패. 빈 자리는 연출(revise_direction)이 사실에 맞는 요소로 채운다(P8)."""
    vs = visual_voids(P)
    if provenance is not None:
        provenance["visual_void"] = [list(v) for v in vs]
    genre = ((getattr(P.R, "cache", None) or {}).get("genre") or {}).get("name")
    mx = QA.visual_void_max_sec_by_genre.get(genre or "", QA.visual_void_max_sec)   # v7.4.0 D-0634 §3-2 — 장르별 상한
    return [f"[scene-visual-void] {a:.1f}~{b:.1f}초 ({b - a:.1f}초) 지도·배경만 보인다 — 상한 {mx:g}초. 그 문장이 말하는 대상의 마커·사진·기사·패널로"
            " 채운다(D-0312, 연출 revise_direction)" for a, b in vs if b - a >= mx]


def _chart_window(P) -> "tuple | None":  # noqa: ANN001, N803
    """시간축 무대(주 무대 또는 차트 아일랜드)의 (start, end) 날짜 — 없으면 None(레코드 전 구간)."""
    st = P.R.stage if getattr(P.R.stage, "name", "") == "timeline" else (P.R.cache.get("island_chart") or {}).get("stage")
    cfg = getattr(st, "cfg", None)
    return (cfg.start, cfg.end) if cfg is not None else None


def band_line_outside(P) -> list[tuple[str, str, object, float, float, float]]:  # noqa: ANN001, N803
    """v7.4.0 back_and_forth D-0326(UF-200) — 레코드 within 관계([아래, 위] 띠)를 선언한 선(step·line)이 같은 레인 band 밖인 날.
    월별 값(달 1일 = 그 달 전체)은 그 달에 띠가 바뀌면 보지 않는다(월평균은 두 수준 사이에 선다). 일별 값은 띠 변경일 ±
    rules stage_timeline.series.within_band_tolerance_days 를 보지 않는다. 화면 기간(시간축 무대 start~end) 안만. → [(레인, 시리즈, 날짜, 값, 아래, 위)]"""
    import bisect  # noqa: PLC0415
    from datetime import date  # noqa: PLC0415

    from data.series import load_series  # noqa: PLC0415

    tol = R_.stage_timeline.series.within_band_tolerance_days
    win = _chart_window(P)
    bands = {(e["lane"], e["series_id"], e.get("upper_id")) for e in P.events if e["type"] == "series" and e.get("style") == "band"}
    out = []
    for e in P.events:
        if e["type"] != "series" or e.get("style") not in ("step", "line"):
            continue
        rec = load_series(e["series_id"])
        if len(rec.within) != 2 or (e["lane"], *rec.within) not in bands:
            continue
        lo, hi = load_series(rec.within[0]), load_series(rec.within[1])
        days = [d for d, _ in lo.values]
        lov, hiv = dict(lo.values), dict(hi.values)
        changes = [d for a, d in zip(days, days[1:]) if lov[d] != lov[a] or hiv[d] != hiv[a]]

        def band_at(d):  # noqa: ANN001, ANN202
            i = bisect.bisect_right(days, d) - 1
            return None if i < 0 else (lov[days[i]], hiv[days[i]])

        for d, v in rec.values:
            if win is not None and not win[0] <= d <= win[1]:
                continue
            if rec.frequency == "monthly":
                nxt = date(d.year + d.month // 12, d.month % 12 + 1, 1)
                if any(d <= c < nxt for c in changes):
                    continue
                span = [d]
            else:
                if any(abs((d - c).days) <= tol for c in changes):
                    continue
                span = [d]
            for dd in span:
                b = band_at(dd)
                if b is not None and not b[0] - 1e-9 <= v <= b[1] + 1e-9:
                    out.append((e["lane"], rec.series_id, dd, v, b[0], b[1]))
    return out


def check_band_line_outside(P) -> list[str]:  # noqa: ANN001, N803
    """[band-line-outside] hard(v7.4.0 back_and_forth D-0326, UF-200) — within 띠 밖에 선 값이 있는 날(띠 변경 달·변경일 근처 제외)."""
    return [f"[band-line-outside] 레인 {ln} {sid} {d} 값 {v:g} 가 띠 {a:g}~{b:g} 밖 — 날짜 규약(일별 발효일·월평균)을 맞추거나 within 관계를 고친다(UF-200)"
            for ln, sid, d, v, a, b in band_line_outside(P)]


def check_series_date_convention(P) -> list[str]:  # noqa: ANN001, N803
    """[series-date-convention] warning(v7.4.0 D-0326) — 같은 레인에 frequency 가 다른 시리즈가 있는데 레코드 grain(출처 줄 입자 문구)이 빠졌다."""
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import record_ids  # noqa: PLC0415

    lanes: dict[str, list] = {}
    for e in P.events:
        if e["type"] == "series" and e.get("style") != "projection":
            lanes.setdefault(e["lane"], []).extend(load_series(s) for s in record_ids(e))
    out = []
    for ln, recs in lanes.items():
        if len({r.frequency for r in recs}) > 1:
            miss = sorted({r.series_id for r in recs if not r.grain})
            if miss:
                out.append(f"[series-date-convention] 레인 {ln}: 입자가 다른 시리즈({'·'.join(sorted({r.frequency for r in recs}))})인데 grain 없음 {miss} — 출처 줄에 입자를 적는다(UF-200)")
    return out


def _subject_hit(term: str, items: list[str]) -> bool:
    t = term.strip()
    return any(t and (t in x or x in t) for x in items)


def photo_subject_issues(P, etype: str = "photo", key: str = "mid") -> list[tuple[str, dict]]:  # noqa: ANN001, N803
    """v7.4.0 back_and_forth D-0327(UF-201) — photo 이벤트 for(문장 대상)를 레지스트리 main_subject·background 와 대조.
    → [("background"|"unmatched", 이벤트)]. for 없음 = unmatched(연출이 고른 이유를 적는다, P8).
    etype·key = 같은 대조를 backdrop(img)에도(v7.4.0 감독 D621 ②, D616 ④)."""
    assets = P.R.assets.media_assets
    out = []
    for e in P.events:
        if e["type"] != etype:
            continue
        a = assets.get(e.get(key))
        term = e.get("for_") or e.get("for")
        main, bg = (list(getattr(a, "main_subject", []) or []), list(getattr(a, "background", []) or [])) if a is not None else ([], [])
        if term and _subject_hit(term, main):
            continue
        out.append(("background" if term and _subject_hit(term, bg) else "unmatched", e))
    return out


def check_photo_subject_background(P) -> list[str]:  # noqa: ANN001, N803
    """[photo-subject-background] hard(v7.4.0 D-0327, UF-201) — 문장 대상(for)이 사진의 배경에만 있다(주된 피사체는 다른 것 — 예인선 사진을 항구로)."""
    return [f"[photo-subject-background] 사진 {e['mid']} t={e['t0']:.1f} — for {(e.get('for_') or e.get('for'))!r} 는 배경에만 있다. 그것이 주된 피사체인 사진으로 바꾼다(UF-201)"
            for k, e in photo_subject_issues(P) if k == "background"]


def check_photo_subject_unmatched(P) -> list[str]:  # noqa: ANN001, N803
    """[photo-subject-unmatched] hard(v7.4.0 D-0327) — photo 에 for 가 없거나, 레지스트리 main_subject·background 어디에도 없다."""
    return [f"[photo-subject-unmatched] 사진 {e['mid']} t={e['t0']:.1f} — for {(e.get('for_') or e.get('for'))!r} 가 레지스트리 main_subject·background 에 없다"
            " (연출 photo 에 for 를 적고, 레지스트리 main_subject 를 실제 프레임을 보고 적는다)" for k, e in photo_subject_issues(P) if k == "unmatched"]

WAR_GENRE = "war_history"


def check_license_mismatch(P) -> list[str]:  # noqa: ANN001, N803
    """[license-mismatch] hard(v7.4.0 D-0606 §2, RIGHTS-AP-001) — 영상 photo·clip 비트가 쓰는 레코드 중 Commons 라이선스 분류(license_tags)가
    기록된 것은 사진 라이선스와 대조한다(장르 무관). 분류 기록은 tools/commons_fetch.py get·sketch.war.fetch 가 한다."""
    from schemas.war_history import license_mismatch  # noqa: PLC0415

    assets = P.R.assets.media_assets
    out: list[str] = []
    for mid in sorted({e["mid"] for e in P.events if e["type"] in ("photo", "clip") and e.get("mid") in assets}):
        a = assets[mid]
        if a.license_tags is not None:
            out += [f"{mid}: {m}" for m in license_mismatch(a.photo_license or a.license, a.license_tags)]
    return out


def check_war_history(P) -> dict[str, list[str]]:  # noqa: ANN001, N803
    """전쟁사 장르 검사 넷(v7.4.0 W2, back_and_forth D-0600 §4 — UF-150 장치). 판정은 schemas.war_history, 값은 rules war_history.
    장르가 war_history 가 아니면 모두 빈 목록. 증거 층: 연출 photo·clip 비트의 레지스트리 kind + marker toponymy.
    부호: 연출 이벤트의 unit 부호(tactical 무대 W3) — 지금은 이벤트 'symbol' 키를 모은다."""
    keys = ("evidence_layer", "period_art_label", "casualty_unsourced", "symbol_set")
    cache = P.R.cache if isinstance(getattr(P.R, "cache", None), dict) else {}
    if "war_history" in cache:
        return cache["war_history"]
    out: dict[str, list[str]] = {k: [] for k in keys}
    if (cache.get("genre") or {}).get("name") != WAR_GENRE:
        return out
    from schemas.war_history import asset_layers, evidence_missing, period_art_label_missing  # noqa: PLC0415
    from schemas.war_history import symbol_set_mixed, video_era  # noqa: PLC0415

    assets = P.R.assets.media_assets
    era = video_era([s.date for s in P.plan.sentences])
    used = {lay for e in P.events if e["type"] in ("photo", "clip") and e.get("mid") in assets for lay in asset_layers(assets[e["mid"]])}
    if any(e["type"] == "marker" and e.get("toponymy") for e in P.events):
        used.add("toponymy")
    out["evidence_layer"] = evidence_missing(era, used)

    def date_at(t: float) -> "str | None":
        sent = [s for s in P.plan.sentences if s.t0 - 0.3 <= t]
        return sent[-1].date if sent else None

    out["period_art_label"] = period_art_label_missing([e for e in P.events if e["type"] == "photo"], assets, date_at)
    import yaml  # noqa: PLC0415

    from script.lint import war_history_issues  # noqa: PLC0415
    from script.schema import Script  # noqa: PLC0415

    sp = P.root / "script.yaml"
    out["casualty_unsourced"] = ([i.detail for i in war_history_issues(P.root, Script.model_validate(yaml.safe_load(sp.read_text(encoding="utf-8"))))]
                                 if sp.exists() else [f"[casualty-unsourced] {sp} 없음 — 원고 sources 를 볼 수 없다"])
    out["symbol_set"] = symbol_set_mixed(era, [e["symbol"] for e in P.events if e.get("symbol")])
    cache["war_history"] = out
    return out


def check_backdrop_subject(P) -> list[str]:  # noqa: ANN001, N803
    """[backdrop-subject-background]·[backdrop-subject-unmatched] hard(v7.4.0 감독 D621 ②, D616 ③④) — 배경 사진(backdrop)의 for(장면 주제)가
    레지스트리 main_subject 에 없다(배경에만 있거나 어디에도 없거나 for 없음). 개수를 채우려 주제 어긋난 배경을 깔지 않는다(D617)."""
    out = []
    for k, e in photo_subject_issues(P, "backdrop", "img"):
        term = e.get("for_") or e.get("for")
        if k == "background":
            out.append(f"[backdrop-subject-background] 배경 {e['img']} t={e['t0']:.1f} — for {term!r} 는 사진의 배경에만 있다. 그것이 주된 피사체인 사진으로 바꾼다(D616)")
        else:
            out.append(f"[backdrop-subject-unmatched] 배경 {e['img']} t={e['t0']:.1f} — for {term!r} 가 레지스트리 main_subject·background 에 없다"
                       " (연출 backdrop 에 장면 주제 for 를 적고, 주제에 맞는 사진을 고른다 — D616·D617)")
    return out


def island_text_contrast(P) -> list[dict]:  # noqa: ANN001, N803
    """v7.4.0 감독 D621 ③(D619 후속, UF-304) — 사진 배경 위 구성·차트 아일랜드의 글자 대비 측정.
    렌더와 같은 경로: backdrop_surface(블러·채도·덮개) → 화면 크기로 가운데 맞춤 → draw_frame(boxed=on_backdrop) → 상자 안(모서리 반경 안쪽)
    휘도의 97 백분위 = 가장 밝은 바탕, 그 무대 글자색(rules island.text_colors[kind] + 구성 focus_text·차트 series col)과 WCAG 대비. → [{island, img, t0, t1, bg, worst, color}]."""
    from engine.contrast import ratio, rel_lum  # noqa: PLC0415
    from engine.island import draw_frame, island_box, on_backdrop  # noqa: PLC0415
    from engine.layers.backdrop import backdrop_surface  # noqa: PLC0415
    from engine.style import C  # noqa: PLC0415

    if getattr(P.R.stage, "name", "") != "backdrop" or not ISLAND.text_colors:
        return []
    from engine.style import STRUCTURE  # noqa: PLC0415

    bds = [e for e in P.events if e["type"] == "backdrop"]

    def colors(e: dict) -> list[str]:   # 감독 D622 — 그 무대가 실제로 쓰는 글자색(구성 = 목록 + focus_text, 차트 = 목록 + 그 시간 series col)
        base = list(ISLAND.text_colors.get(e["kind"], []))
        extra = [STRUCTURE.focus_text] if e["kind"] == "structure" else \
            [s["col"] for s in P.events if s["type"] == "series" and s.get("col") and s["t0"] < e["t1"] and s["t1"] > e["t0"]]
        return list(dict.fromkeys(base + extra))

    out: list[dict] = []
    for e in P.events:
        if e["type"] != "island" or e.get("kind") not in ("chart", "structure"):
            continue
        x, y, w, h = island_box(e)
        for b in bds:
            if b["t1"] <= e["t0"] or b["t0"] >= e["t1"]:
                continue
            bs, k = backdrop_surface(P.R, b["img"])
            canvas = cairo.ImageSurface(cairo.FORMAT_RGB24, W_OUT, H_OUT)
            ctx = cairo.Context(canvas)
            ctx.save()
            ctx.scale(1 / k, 1 / k)
            ctx.set_source_surface(bs, -(bs.get_width() - W_OUT * k) / 2, -(bs.get_height() - H_OUT * k) / 2)
            ctx.paint()
            ctx.restore()
            draw_frame(ctx, (x, y, w, h), 1.0, boxed=on_backdrop(P.R))
            canvas.flush()
            r = int(ISLAND.radius) + 1
            buf = np.ndarray((H_OUT, canvas.get_stride() // 4, 4), np.uint8, buffer=canvas.get_data())
            px = buf[int(y) + r:int(y + h) - r, int(x) + r:int(x + w) - r, :3][..., ::-1].astype(np.float64) / 255.0
            bg = float(np.percentile(rel_lum(px), 97))
            rs = {c: ratio(float(rel_lum(np.asarray(C[c], np.float64))), bg) for c in colors(e)}
            worst = min(rs, key=rs.get)
            out.append({"island": e.get("kind"), "img": b["img"], "t0": e["t0"], "t1": e["t1"], "bg": round(bg, 3),
                        "worst": round(rs[worst], 2), "color": worst})
    return out


def check_island_text_contrast(P) -> list[str]:  # noqa: ANN001, N803
    """[island-text-contrast] hard(v7.4.0 감독 D621 ③, D619·UF-304) — 사진 배경 위 아일랜드 글자 대비 < qa_checks.map_contrast_text."""
    return [f"[island-text-contrast] island {m['island']} t={m['t0']:.2f}~{m['t1']:.2f} 배경 {m['img']} — 글자 {m['color']} 대비 {m['worst']:.2f} < "
            f"{QA.map_contrast_text:g}(상자 안 밝은 쪽 바탕 휘도 {m['bg']:.3f}). 상자 바탕(island.fill_alpha)·배경 사진을 본다(D619)"
            for m in island_text_contrast(P) if m["worst"] < QA.map_contrast_text]


def check_photo_age(P) -> list[str]:  # noqa: ANN001, N803
    """[photo-age] warning(v7.4.0 D-0327) — 문장 날짜 − 사진 촬영일 > rules media.photo_age_max_years 인데 연출 age_reason 이 없다. 장르 photo_age_check false 면 안 본다."""
    from genres.load import load_genre  # noqa: PLC0415

    g = (P.R.cache.get("genre") or {}).get("name")
    if g and not load_genre(g).photo_age_check:
        return []
    mx = R_.media.photo_age_max_years
    assets = P.R.assets.media_assets
    out = []
    for e in P.events:
        if e["type"] != "photo" or e.get("age_reason") or e.get("mid") not in assets:
            continue
        shot = media_shot_date(assets[e["mid"]])
        sents = [s for s in P.plan.sentences if s.t0 <= e["t0"] + 1.0] or P.plan.sentences[:1]
        raw = str(getattr(sents[-1], "date", "") or "")
        if shot is None or not is_era_date(raw):
            continue
        sd = parse_era_date(raw)
        yrs = (sd.astronomical_year - shot.year) + (((sd.month or shot.month) - shot.month) / 12)
        if yrs > mx:
            out.append(f"[photo-age] 사진 {e['mid']} 촬영 {shot} — 문장보다 {yrs:.1f}년 앞(> {mx}) — 더 최근 사진을 찾거나 연출 age_reason 에 이유를 적는다(UF-201)")
    return out


def badge_covered_ratios(P) -> list[tuple[dict, float]]:  # noqa: ANN001, N803
    """지도 층 배지마다 (이벤트, 계획 구간 중 안 보인 비율) — v7.4.0 back_and_forth D-0329 ②. 안 보임 = 전면 덮개(기사·인용) 때문에 늦춰진 시간,
    그 시각 전면 덮개 아래, 또는 사진·영상·겹침 카드·게시물·프리미티브 상자에 배지 상자의 rules badge.covered_box_ratio 이상이 가림."""
    from engine.cascade import cascade_boxes  # noqa: PLC0415
    from engine.media_plan import media_box  # noqa: PLC0415
    from engine.reserved import FULL_COVER_TYPES, card_box  # noqa: PLC0415

    B = R_.layout_480p.badge  # noqa: N806
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    assets = P.R.assets.media_assets
    out = []
    for e in P.events:
        if e["type"] != "badge" or e.get("over_panel"):
            continue
        a0, a1 = e.get("t0_planned", e["t0"]), e["t1"]
        n, hid = 0, 0
        t = a0
        while t <= a1:
            n += 1
            if t < e["t0"] or any(c["type"] in FULL_COVER_TYPES and c["t0"] <= t <= c["t1"] for c in P.events):
                hid += 1
            else:
                r = place_over(P, ctx, e, t)
                if r is not None:
                    bx = r[1]
                    area = max(1e-6, (bx[2] - bx[0]) * (bx[3] - bx[1]))
                    covers = []
                    for c in P.events:
                        if not c["t0"] <= t <= c["t1"]:
                            continue
                        if c["type"] in ("photo", "clip") and "x" in c and c.get("mid") in assets:
                            covers.append(tuple(media_box(c, assets)))
                        elif c["type"] == "cascade":
                            covers += [tuple(b) for b in cascade_boxes(t, c)]
                        elif c["type"] in ("post", "primitive"):
                            covers.append(tuple(card_box(ctx, c)))
                    ov = max((max(0.0, min(bx[2], cb[2]) - max(bx[0], cb[0])) * max(0.0, min(bx[3], cb[3]) - max(bx[1], cb[1])) for cb in covers), default=0.0)
                    if ov / area >= B.covered_box_ratio:
                        hid += 1
            t += B.covered_step_sec
        out.append((e, hid / max(1, n)))
    return out


def check_badge_covered(P) -> list[str]:  # noqa: ANN001, N803
    """[badge-covered] hard(v7.4.0 back_and_forth D-0329 ② — 덮인 배지는 없는 요소, P6) — 계획 구간 중 안 보인 비율 > rules badge.covered_max_ratio."""
    mx = R_.layout_480p.badge.covered_max_ratio
    return [f"[badge-covered] 배지 {e.get('label')!r} 계획 {e.get('t0_planned', e['t0']):.1f}~{e['t1']:.1f}초 중 {r:.0%} 안 보인다(> {mx:.0%}) — "
            "전면 덮개(기사·인용)·사진·영상과 겹치지 않는 시각으로 옮긴다(D-0329)" for e, r in badge_covered_ratios(P) if r > mx]


def regression_ref(P) -> "str | None":  # noqa: ANN001, N803
    """v7.4.0 D-0311 — 회귀 기준 프로젝트 id(rules qa_checks.regression_refs) 또는 None. 판정 키 = direction project_id(load_project 가
    R.cache project_id 에 둔다), 없으면 폴더 이름 — 폴더 이름만 보면 합성 사본(demo)이 면제를 못 받는다."""
    pid = (getattr(P, "R", None) and P.R.cache.get("project_id")) or getattr(getattr(P, "root", None), "name", None)
    return pid if pid in QA.regression_refs else None


def basemap_upscale_runs(samples: list[tuple[float, float, str]]) -> list[tuple[float, float, float, str]]:
    """[basemap-upscale] 순수 판정(v7.4.0 D-0630 §2, UF-261) — samples = (초, 늘림 배율, 층). (시작, 끝, 최대 배율, 층) 중 max_sec 넘는 것."""
    cfg = QA.basemap_upscale
    if cfg is None:
        return []
    out, run = [], None
    for t, r, n in list(samples) + [(float("inf"), 0.0, "")]:
        if r > cfg.max_ratio:
            run = [t, t, r, n] if run is None else [run[0], t, max(run[2], r), n if r >= run[2] else run[3]]
        elif run is not None:
            if run[1] - run[0] + cfg.step_sec > cfg.max_sec:
                out.append((run[0], run[1], run[2], run[3]))
            run = None
    return out


def check_basemap_upscale(P) -> list[str]:  # noqa: ANN001, N803
    """[basemap-upscale] hard — 지도 무대 표본(terrain3d 구간·패널 동안 제외). 장치 배율 = 이 렌더의 출력 프로파일."""
    cfg = QA.basemap_upscale
    st, cams = layer_stage(P)   # v7.4.0 R9 — 지도 무대(전환 영상은 지도가 렌더되는 시각만)
    if cfg is None or getattr(st, "name", None) != "mercator" or not getattr(st, "tiers", None):
        return []
    k = float(getattr(getattr(P.R, "out", None), "k", 1.0) or 1.0)
    segs = _t3_segs(P) or []
    panels = [(e["t0"], e["t1"]) for e in P.events if e["type"] == "panel"]
    samples = []
    n = int(P.plan.total / cfg.step_sec)
    for i in range(n):
        t = i * cfg.step_sec
        if _map_hidden(P, t):   # 다른 렌더 무대 구간 — 늘림 구간을 끊는다(지도가 화면에 없다)
            samples.append((t, 0.0, ""))
            continue
        if any(s.t_in <= t < s.t_out for s in segs) or any(a <= t < b for a, b in panels):
            continue
        r, tier = st.upscale_ratio(View(st, cams[min(P.n_frames - 1, int(t * FPS))]), k)
        samples.append((t, r, tier))
    lines = [f"[basemap-upscale] {a:.1f}~{b:.1f}초 지형 원천 늘림 최대 {r:.1f}배 > {cfg.max_ratio:g}(층 {tier}, 장치 배율 k {k:g}) — "
             "그 확대 범위를 덮는 더 고운 티어(geo.yaml, 높은 줌 DEM)를 두고 blend: relative 로 잇는다(UF-261)"
             for a, b, r, tier in basemap_upscale_runs(samples)]
    return waive_regression(P, "basemap_upscale", lines)   # 골든 v3(회귀 기준) 지형은 화소 고정 — 기록만(D-0251·D-0271 원칙)


def tile_grid_screen(view: "View", z: int, w: int = W_OUT, h: int = H_OUT) -> tuple[list[float], list[float]]:
    """줌 z 원천 타일 경계선의 화면 좌표(설계 px) — (세로선 x 목록, 가로선 y 목록). 월드 x = 경도, y = 메르카토르 도(engine.stage.ym)."""
    n = 2 ** z
    lon0, y_top = view.to_world(0, 0)
    lon1, y_bot = view.to_world(w, h)
    xs = [view.to_screen(i / n * 360 - 180, 0)[0] for i in range(int(np.floor((lon0 + 180) / 360 * n)), int(np.ceil((lon1 + 180) / 360 * n)) + 1)]
    lo, hi = sorted((y_top, y_bot))
    ys = [view.to_screen(0, 180 * (1 - 2 * j / n))[1] for j in range(int(np.floor((1 - hi / 180) / 2 * n)), int(np.ceil((1 - lo / 180) / 2 * n)) + 1)]
    return [x for x in xs if 0 < x < w - 1], [y for y in ys if 0 < y < h - 1]


def sea_tile_steps(img: "np.ndarray", xs: list[float], ys: list[float]) -> list[tuple[str, float, int, int, float]]:
    """[sea-tile-step] 순수 판정(v7.4.0 D-0634 §2) — img(H×W×3) 격자선 양옆 띠 비교. (축, 선 위치, 구간 시작, 끝, 밝기 차 중앙값) 중 상한 넘는 것."""
    cfg = QA.sea_tile_step
    if cfg is None:
        return []
    a = np.asarray(img, np.float32)[..., :3]
    H, W = a.shape[:2]  # noqa: N806
    luma = a @ np.array([0.299, 0.587, 0.114], np.float32)
    sea = (a[..., 2] - a[..., 0]) >= cfg.sea_blue_minus_red
    for _ in range(cfg.sea_erode_px):   # 해안에서 안쪽으로 — 4방향 이웃이 모두 바다인 화소만 남긴다
        e = sea.copy()
        e[1:, :] &= sea[:-1, :]
        e[:-1, :] &= sea[1:, :]
        e[:, 1:] &= sea[:, :-1]
        e[:, :-1] &= sea[:, 1:]
        sea = e
    g, b, o = cfg.gap_px, cfg.band_px, cfg.ctrl_px
    out = []

    def diff(axis: str, c: int) -> "tuple[np.ndarray, np.ndarray] | None":
        lo0, lo1, hi0, hi1 = c - g - b, c - g, c + g + 1, c + g + 1 + b
        size = W if axis == "x" else H
        if lo0 < 0 or hi1 > size:
            return None
        if axis == "x":
            return (np.abs(luma[:, lo0:lo1].mean(1) - luma[:, hi0:hi1].mean(1)),
                    sea[:, lo0:lo1].all(1) & sea[:, hi0:hi1].all(1))
        return (np.abs(luma[lo0:lo1, :].mean(0) - luma[hi0:hi1, :].mean(0)),
                sea[lo0:lo1, :].all(0) & sea[hi0:hi1, :].all(0))

    for axis, lines in (("x", xs), ("y", ys)):
        for pos in lines:
            c = int(round(pos))
            mid, l_, r_ = diff(axis, c), diff(axis, c - o), diff(axis, c + o)
            if mid is None or l_ is None or r_ is None:
                continue
            d = mid[0] - np.maximum(l_[0], r_[0])   # 격자선에서만 뛰는 몫(자연 기울기는 대조선에도 있다)
            both = mid[1] & l_[1] & r_[1]
            i, n = 0, len(both)
            while i < n:
                if not both[i]:
                    i += 1
                    continue
                j = i
                while j < n and both[j]:
                    j += 1
                if j - i >= cfg.min_run_px:
                    m = float(np.median(d[i:j]))
                    if m > cfg.max_step:
                        out.append((axis, round(float(pos), 1), i, j, round(m, 1)))
                i = j
    return out


def internal_ids(text: str) -> list[str]:
    """공개 문안에서 내부 번호(rules qa_checks.public_internal_id.pattern)를 찾는다(v7.4.0 D-0634)."""
    cfg = QA.public_internal_id
    return [] if cfg is None else re.findall(cfg.pattern, text or "")


def public_texts(P) -> list[tuple[str, str]]:  # noqa: ANN001, N803
    """(어디, 문자열) — 엔딩 카드 크레딧 줄(engine.mux 와 같은 credit_lines)과 description.yaml 의 공개 칸."""
    from engine.credits import credit_lines  # noqa: PLC0415

    cache = getattr(P.R, "cache", None) or {}
    out = [("credits", ln) for ln in credit_lines(P.R.credits, P.R.assets.rights, P.R.assets.media, cache.get("credit_refs"),
                                                  cache.get("cited_sources"), cache.get("series_records"), cache.get("press_by_scene"))]
    dp = Path(P.root) / "description.yaml"
    if dp.exists():
        from engine.mux import load_description  # noqa: PLC0415

        d = load_description(Path(P.root))
        out += [("description.title", d.title or ""), ("description.headline", d.headline)]
        out += [("description.summary", s) for s in d.summary_paras()]
        out += [("description.chapter", c.label) for c in d.chapters] + [("description.footer", f) for f in d.footer]
        out += [("description.alt_title", a) for a in d.alt_titles] + [("description.tag", g) for g in d.tags + d.hashtags]
        if d.description_text:
            out.append(("description.text", d.description_text))
    return out


def check_public_internal_id(P) -> list[str]:  # noqa: ANN001, N803
    """[public-internal-id] hard(v7.4.0 D-0634) — 공개 문안(엔딩 카드·설명문·제목·태그)의 내부 번호."""
    if QA.public_internal_id is None:
        return []
    return [f"[public-internal-id] {where}: 내부 번호 {ids} — 공개 문안에서 빼고 주석(#)·DECISIONS 로 옮긴다: {s[:80]!r}"
            for where, s in public_texts(P) if (ids := internal_ids(s))]


def check_sea_tile_step(P) -> list[str]:  # noqa: ANN001, N803
    """[sea-tile-step] hard(v7.4.0 D-0634 §2, RENDER-AP-048) — 지도 무대 표본마다 베이스(지형만)에서 보이는 티어 줌의 타일 격자선 양옆 바다 색 계단.
    terrain3d 구간·패널 동안은 지도가 안 보여 뺀다. 모든 테마·렌더 경로(같은 베이스 함수 stage.base_image)."""
    cfg = QA.sea_tile_step
    st, cams = layer_stage(P)   # v7.4.0 R9 — 지도 무대(전환 영상은 지도가 렌더되는 시각만)
    if cfg is None or getattr(st, "name", None) != "mercator" or not getattr(st, "tiers", None):
        return []
    segs = _t3_segs(P) or []
    panels = [(e["t0"], e["t1"]) for e in P.events if e["type"] == "panel"]
    hits: list[tuple[float, int, str]] = []
    for i in range(int(P.plan.total / cfg.step_sec)):
        t = i * cfg.step_sec
        if any(s.t_in <= t < s.t_out for s in segs) or any(a <= t < b for a, b in panels) or _map_hidden(P, t):
            continue
        view = View(st, cams[min(P.n_frames - 1, int(t * FPS))])
        zs = sorted({int(st.tiers[n]["z"]) for n, a, _ in st.tier_plan(view) if a > 0.01})
        img = np.asarray(st.base_image(view).convert("RGB"))
        found = []
        for z in zs:
            xs, ys = tile_grid_screen(view, z, img.shape[1], img.shape[0])
            found += [(z, r) for r in sea_tile_steps(img, xs, ys)]
        if found:
            z, r = max(found, key=lambda f: f[1][4])
            hits.append((t, len(found), f"z{z} {r[0]}={r[1]:.0f} 밝기 차 {r[4]:.1f}"))
    lines, k = [], 0
    while k < len(hits):
        j = k
        while j + 1 < len(hits) and hits[j + 1][0] - hits[j][0] <= cfg.step_sec + 1e-6:
            j += 1
        worst = max(hits[k:j + 1], key=lambda h: h[1])
        lines.append(f"[sea-tile-step] {hits[k][0]:.0f}~{hits[j][0]:.0f}초 바다 면이 원천 타일 경계에서 색 계단 {worst[1]}곳(예 {worst[2]} > "
                     f"{cfg.max_step:g}) — 타일마다 해저 수심 원천이 다르다(geo.sea_bathymetry). 지형 티어를 다시 만든다(RENDER-AP-048)")
        k = j + 1
    return waive_regression(P, "sea_tile_step", lines)


def bgm_source_times(segs: list[dict], ts: "np.ndarray") -> "np.ndarray":
    """영상 시각 → 원곡 시각(곡 교체·이어 붙이기 목록 [{t, src}] — 경계에서 뒤 구간으로 바뀐다)."""
    starts = np.array([float(g.get("t", 0.0)) for g in segs])
    srcs = np.array([float(g.get("src", 0.0)) for g in segs])
    k = np.clip(np.searchsorted(starts, ts, side="right") - 1, 0, len(segs) - 1)
    return srcs[k] + ts - np.where(k == 0, 0.0, starts[k])


def battle_window(cues: list[tuple[float, float]], segs: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """전투 구간 — battle 큐가 든 terrain3d 구간의 처음 들어감 ~ 마지막 나옴(사이 카드 컷어웨이 포함, 한 덩어리 전투 서사).
    구간이 없으면 큐 범위 전체, 큐가 없으면 terrain3d 구간 그대로."""
    if cues and segs:
        hit = [(a, b) for a, b in segs if any(ca < b and cb > a for ca, cb in cues)]
        if hit:
            return [(min(a for a, _ in hit), max(b for _, b in hit))]
    if cues:
        return [(min(a for a, _ in cues), max(b for _, b in cues))]
    return list(segs)


def bgm_highlight_overlap(src_db: "np.ndarray", segs: list[dict], total: float, battle: list[tuple[float, float]]) -> tuple[float, list[float]]:
    """(하이라이트 중 전투 구간 안 비율, 하이라이트 영상 시각 목록). src_db = 원곡 window_sec 창 세기(dB)."""
    cfg = R_.audio.qa.bgm_highlight
    ts = np.arange(0.0, total, cfg.window_sec)
    idx = np.clip((bgm_source_times(segs, ts) / cfg.window_sec).astype(int), 0, len(src_db) - 1)
    lv = src_db[idx]
    top = ts[lv >= np.quantile(lv, 1 - cfg.top_frac)]
    inside = [t for t in top if any(a <= t < b for a, b in battle)]
    return (len(inside) / len(top) if len(top) else 0.0), [float(t) for t in top]


def check_bgm_highlight(P) -> list[str]:  # noqa: ANN001, N803
    """[bgm-highlight] warning(v7.4.0 D-0630 §4, UF-263) — 전쟁사 장르만."""
    cfg = R_.audio.qa.bgm_highlight
    genre = (P.R.cache.get("genre") or {}).get("name")
    mus = (P.R.cache.get("music") or {}).get("bgm") or []
    if cfg is None or genre not in cfg.genres or len(mus) != 1:
        return []
    from audio.mix import SR, decode_bgm  # noqa: PLC0415
    from audio.registry import bgm_path  # noqa: PLC0415

    segs = P.R.cache.get("bgm_list") or [{"t": 0.0, "src": 0.0}]
    y = decode_bgm(bgm_path(mus[0])).mean(1)
    w = int(cfg.window_sec * SR)
    n = len(y) // w
    src_db = 20 * np.log10(np.sqrt(np.mean(y[: n * w].reshape(n, w) ** 2, 1)) + 1e-9)
    battle = battle_window([(float(c["t"]), float(c["t"]) + float(c.get("dur") or 0))
                            for c in P.R.cache.get("sound_cues") or [] if c.get("kind") == "battle"],
                           [(s.t_in, s.t_out) for s in (_t3_segs(P) or [])])
    if not battle:
        return []
    frac, _ = bgm_highlight_overlap(src_db, segs, P.plan.total, battle)
    P.R.cache["bgm_highlight"] = {"overlap": round(frac, 3), "battle": [[round(a, 2), round(b, 2)] for a, b in battle]}
    if frac >= cfg.min_overlap:
        return []
    return [f"[bgm-highlight] 곡 세기 상위 {cfg.top_frac:.0%} 중 전투 구간 안 {frac:.0%} < {cfg.min_overlap:.0%} — 곡 시작점·악구 이어 붙이기(sound.bgm src)로 "
            "하이라이트를 전투에 둔다(UF-263)"]


def check_bgm_edit_credit(P) -> list[str]:  # noqa: ANN001, N803
    """[bgm-edit-credit] hard(v7.4.0 D-0630 §4) — 곡 안 시작점(src)을 쓰면 크레딧 music 행에 편집 사실."""
    edited = sorted({g["id"] for g in (P.R.cache.get("bgm_list") or []) if g.get("src")})
    cr = getattr(P.R, "credits", None)
    rows = {it.music: it for sec in (cr.sections if cr else []) for it in sec.items if getattr(it, "music", None)}
    return [f"[bgm-edit-credit] {m} 를 이어 붙여 썼는데(sound.bgm src) 크레딧 music 행에 edit 가 없다 — credits.yaml 에 편집 사실을 적는다"
            for m in edited if m in rows and not rows[m].edit] + \
           [f"[bgm-edit-credit] {m} 크레딧 music 행이 없다" for m in edited if m not in rows]


def battle_sfx_hits(cues: list[dict], units: dict[str, str], credited: set[str]) -> list[str]:
    """[battle-sfx] 순수 판정(v7.4.0 D-0627 §2-5·D-0629 §2, UF-258). units = 부대 이름(name·short) → 병종 symbol, credited = 크레딧 sfx 행 id."""
    from audio.sfx import SfxError, entry, ids_for, sfx_path  # noqa: PLC0415

    bs = R_.audio.battle_sfx
    out: list[str] = []
    used: set[str] = set()
    for c in (c for c in cues if c.get("kind") == "battle"):
        snd, where = c.get("sound"), f"t={float(c.get('t') or 0):.1f}"
        if bs is None or snd not in bs.kinds:
            out.append(f"[battle-sfx] {where} 소리 {snd!r} 가 rules audio.battle_sfx.kinds 밖")
            continue
        for u in c.get("units") or []:
            sym = units.get(u)
            if sym is None:
                out.append(f"[battle-sfx] {where} 부대 {u!r} 가 부대 기록(forces)에 없다 — 화면에 없는 병종의 소리 금지(D-0627 §2-3)")
            elif snd not in bs.unit_sounds.get(sym, []):
                out.append(f"[battle-sfx] {where} {u!r}({sym}) 에는 {snd!r} 소리가 없다 — rules audio.battle_sfx.unit_sounds(사료·부대 기록 밖 소리 금지)")
        for sid in ids_for(snd):
            used.add(sid)
            e = entry(sid)
            if e.license not in bs.licenses or not e.recorded:
                out.append(f"[battle-sfx] {sid} 권리 {e.license!r}·녹음 {e.recorded} — 허용 밖(D-0627 §2-4)")
            try:
                sfx_path(sid)
            except SfxError as ex:
                out.append(f"[battle-sfx] {ex}")
    for sid in sorted(used):
        if entry(sid).license in (bs.attribution_licenses if bs else []) and sid not in credited:
            out.append(f"[battle-sfx] {sid}({entry(sid).license}) 엔딩 크레딧 sfx 행 없음 — credits.yaml 에 'sfx: {sid}'")
    for sid in sorted(credited - used):
        out.append(f"[battle-sfx] 크레딧 sfx 행 {sid} 를 연출이 쓰지 않는다(표기와 사용 불일치)")
    return out


def _forces_units(P) -> dict[str, str]:  # noqa: ANN001, N803
    f = P.R.cache.get("terrain3d_forces")
    if f is None:
        return {}
    out: dict[str, str] = {}
    for u in f.units:
        for n in (u.name, getattr(u, "short", None)):
            if n:
                out[n] = u.symbol
    return out


def _credited_sfx(P) -> set[str]:  # noqa: ANN001, N803
    cr = getattr(P.R, "credits", None)
    return {it.sfx for sec in (cr.sections if cr else []) for it in sec.items if getattr(it, "sfx", None)}


def check_battle_sfx(P) -> list[str]:  # noqa: ANN001, N803
    """[battle-sfx] hard — 콘티 판·프리뷰·전편 같은 키(C12 ③)."""
    return battle_sfx_hits(P.R.cache.get("sound_cues") or [], _forces_units(P), _credited_sfx(P))


def check_battle_sfx_missing(P) -> list[str]:  # noqa: ANN001, N803
    """[battle-sfx-missing] hard(v7.4.0 D-0630 §3, UF-262 채택) — 전쟁사 terrain3d 구간이 있는데 battle 큐가 없다."""
    genre = (P.R.cache.get("genre") or {}).get("name")
    segs = _t3_segs(P) or []
    if genre != "war_history" or not segs or any(c.get("kind") == "battle" for c in P.R.cache.get("sound_cues") or []):
        return []
    return [f"[battle-sfx-missing] terrain3d 구간 {len(segs)}개에 전투 효과음 큐가 없다 — 3D 접전 구간에 battle 큐를 건다(UF-262 채택, D-0630 §3)"]


def waive_regression(P, cid: str, lines: list[str]) -> list[str]:  # noqa: ANN001, N803
    """회귀 기준이면 hard 줄을 provenance 용 R.cache regression_waived[cid] 로 옮기고 [] (검사는 돈다, D-0251·D-0271 원칙)."""
    if not lines or cid not in QA.regression_ref_checks or regression_ref(P) is None:
        return lines
    P.R.cache.setdefault("regression_waived", {})[cid] = lines
    return []


def check_media_density(P) -> list[str]:  # noqa: ANN001, N803
    """[media-density] hard(v7.4.0 back_and_forth D-0261, 사용자 의견 UF-139 "레퍼런스 사진이나 영상 풍부하게") — 사진·영상·컷아웃 이벤트가
    분당 rules media_beats.min_density_per_min 미만이면 실패. 사유로 통과 없음. 회귀 기준(qa_checks.regression_refs)만 hard 면제(waive_regression)."""
    MB = R_.media_beats  # noqa: N806
    kinds = density_kinds(P)
    n, d = media_density(P.events, P.plan.total, kinds)
    by = media_density_breakdown(P.events, kinds)
    out = []
    q = by.get("quote_source", 0)
    if n and q / n > MB.quote_source_max_share:   # v7.4.0 D-0618 — 기록 카드로만 채우기 금지
        out.append(f"[media-density] 사료 인용 카드 {q}/{n} = {q / n:.2f} > 몫 상한 {MB.quote_source_max_share:g} — 작품·기록 사진을 더한다(D-0618)")
    if d >= MB.min_density_per_min:
        return out
    need = math.ceil(MB.min_density_per_min * P.plan.total / 60.0)
    return out + [f"[media-density] 레퍼런스 {n}개({', '.join(f'{k} {v}' for k, v in sorted(by.items())) or '없음'}) / {P.plan.total / 60:.1f}분 = 분당 {d:.2f} < "
                  f"{MB.min_density_per_min:g} — {need}개 이상 필요. tools/media_fetch.py search 로 찾아 등재하고 연출에 넣는다(UF-139, 사유로 통과 없음)"]


def element_gaps(P) -> list[tuple[float, float]]:  # noqa: ANN001, N803
    """화면 요소 공백 구간(v7.4.0 UF-160, rules qa_checks.element_gap) — step_sec 표본. 타이틀·엔딩 카드 구간은 끊는다.
    요소 = element_types 가 떠 있음 또는 appear_types 가 나타난 뒤 appear_hold_sec 안."""
    C = QA.element_gap  # noqa: N806
    if C is None:
        return []
    fg = [(e["t0"], e["t1"]) for e in P.events if e["type"] in C.element_types]
    fg += [(e["t0"], min(e["t1"], e["t0"] + C.appear_hold_sec)) for e in P.events if e["type"] in C.appear_types]
    runs: list[tuple[float, float]] = []
    start: float | None = None
    for i in range(int(P.plan.total / C.step_sec) + 1):
        t = i * C.step_sec
        busy = P.R.tb.in_fullcard(t) or any(a <= t <= b for a, b in fg)
        if not busy and start is None:
            start = t
        elif busy and start is not None:
            runs.append((round(start, 2), round(t, 2)))
            start = None
    if start is not None:
        runs.append((round(start, 2), round(P.plan.total, 2)))
    return runs


def check_element_gap(P) -> list[str]:  # noqa: ANN001, N803
    """[element-gap] hard(v7.4.0 UF-160 "거의 아무것도 안뜨고 자막과 나레이션만 나오는 구간") — 화면 요소 공백이 max_sec 초과면 실패.
    회귀 기준 면제 = waive_regression(qa_checks.regression_ref_checks, D-0311 — 검사는 돌고 provenance regression_waived 에 남는다)."""
    C = QA.element_gap  # noqa: N806
    if C is None:
        return []
    return [f"[element-gap] {a:.1f}~{b:.1f}초 ({b - a:.1f}초) 지도·자막만 보인다 — 상한 {C.max_sec:g}초. 사진·기사·인용·패널·뱃지나 새 지도 요소를 넣는다(UF-160)"
            for a, b in element_gaps(P) if b - a > C.max_sec]


def check_label_banned_terms(P) -> list[str]:  # noqa: ANN001, N803
    """[label-banned-terms] hard(v7.4.0 UF-161 "경로 개략, 좌표 비공개 라는 문구는 빼") — 지도 라벨에 고지 낱말이 있으면 실패. 고지는 엔딩 표기 행으로."""
    C = QA.label_banned_terms  # noqa: N806
    if C is None:
        return []
    out = []
    for e in P.events:
        if e["type"] not in C.event_types:
            continue
        for f in C.fields:
            v = e.get(f)
            hit = [w for w in C.terms if isinstance(v, str) and w in v]
            if hit:
                out.append(f"[label-banned-terms] {e['type']} t={e['t0']:.1f} {f}={v!r} — 고지 낱말 {hit} 는 지도 라벨에 쓰지 않는다(엔딩 카드 표기 행으로, UF-161)")
    return out


def check_badge_hold(P) -> list[str]:  # noqa: ANN001, N803
    """[badge-hold] hard(v7.4.0 UF-162 "뱃지가 나오는데 너무 빨리 사라져") — 뱃지 노출 < min_hold_sec 면 실패.
    뱃지 끝 ±handoff_sec 안에 사진·영상(handoff_types)이 시작하면(같은 장면을 실사로 넘김) 예외."""
    C = QA.badge_hold  # noqa: N806
    if C is None:   # 회귀 기준 면제 = qa_checks.regression_ref_checks(D516 의 옛 exempt_projects 는 중간선거 트랙 병합 때 한 곳으로 — D-0311·D901)
        return []
    starts = [e["t0"] for e in P.events if e["type"] in C.handoff_types]
    out = []
    for b in (e for e in P.events if e["type"] == "badge"):
        dur = b["t1"] - b["t0"]
        if dur >= C.min_hold_sec or any(abs(s - b["t1"]) <= C.handoff_sec for s in starts):
            continue
        out.append(f"[badge-hold] 뱃지 {b.get('label') or b.get('pid')!r} t={b['t0']:.1f} 노출 {dur:.1f}초 < {C.min_hold_sec:g}초 — "
                   "다음 문장 끝이나 장면 끝까지 띄운다(UF-162)")
    return out


def area_codes(stage: object, country: str) -> "set[str] | None":
    """무대 admin1 의 code 집합 — 나라가 없으면 None, 옛 geo.pkl(code 없음)이면 빈 집합."""
    lst = getattr(stage, "adm", {}).get(country)
    return None if lst is None else {x["code"] for x in lst if x.get("code")}


def area_band(pct: "tuple[float, float] | None") -> str:
    """득표 차(포인트) → band(rules area.band_margin_pts, D518). 득표율이 없으면 lean."""
    if not pct:
        return "lean"
    m, B = pct[0] - pct[1], R_.area.band_margin_pts  # noqa: N806
    return "lean" if m < B.lean_below else ("solid" if m < B.solid_below else "landslide")


def area_report(events: list[dict], codes: "Callable[[str], set[str] | None]", results: object, data_err: "str | None") -> list[str]:
    """area 정직성 5종(v7.4.0 back_and_forth D-0290 §3-5, hard). codes(나라) → 무대 code 집합, results = StateResultsFile|None.
    [area-code-missing] 무대 admin1 에 없는 code · [area-src-missing] 출처 줄 없음 · [area-col] rules area.cols 밖 색 ·
    [area-data-mismatch] data/state_results.yaml 의 그 주·그 레이스와 색·상태가 다름(콜 없는데 칠함 포함) · [area-overlap] 같은 시각 같은 code 두 번."""
    A = R_.area  # noqa: N806
    out: list[str] = []
    ar = [e for e in events if e["type"] == "area"]
    if ar and results is None:
        out.append(f"[area-data-mismatch] area 이벤트 {len(ar)}개인데 대조할 {A.data_file} 이 없다/틀렸다: {data_err}")
    for e in ar:
        tag = f"area t={e['t0']:.1f} {e['country']} {e['race']}"
        if not str(e.get("src") or "").strip():
            out.append(f"[area-src-missing] {tag} — src(매체·집계 시각) 출처 줄이 없다")
        have = codes(e["country"])
        for it in e["items"]:
            c = it["code"]
            if have is None or c not in have:
                out.append(f"[area-code-missing] {tag} {c} — 무대 admin1 에 없다(geo.yaml admin1·geo.prep 확인)")
            if it["col"] not in A.cols:
                out.append(f"[area-col] {tag} {c} col {it['col']!r} — area 색은 {A.cols} 만")
            if results is None:
                continue
            r = results.race(c, e["race"])
            if r is None:
                out.append(f"[area-data-mismatch] {tag} {c} — {A.data_file} 에 이 주·레이스가 없다")
                continue
            want = "muted" if r.status == "counting" else r.winner_party
            wb = area_band(r.pct) if r.status == "called" else "lean"   # D518 — band 는 데이터 득표 차로(연출이 고르지 않는다)
            if it["status"] != r.status or it["col"] != want or it["band"] != wb:
                out.append(f"[area-data-mismatch] {tag} {c} — 연출 {it['col']}/{it['status']}/{it['band']} ≠ 데이터 {want}/{r.status}/{wb}"
                           f"({r.called_by or '콜 없음'}) — 콜 없는 주는 muted·counting, band = rules area.band_margin_pts")
    seen: list[tuple[str, float, float, float]] = []
    for e in ar:
        mine: set[str] = set()
        for it in e["items"]:
            c, a0 = it["code"], e["t0"] + it["delay"]
            if c in mine or any(c == c2 and a0 < b2 and a2 < e["t1"] for c2, a2, b2, _ in seen):
                out.append(f"[area-overlap] {c} t={a0:.1f} — 같은 시각에 같은 주를 두 번 칠한다")
            mine.add(c)
        seen += [(it["code"], e["t0"] + it["delay"], e["t1"], 0.0) for it in e["items"]]
    return out


def area_dense(events: list[dict]) -> list[str]:
    """[area-dense] warning — 한 area 이벤트 항목 수 > rules area.max_items_warn(한 문장 요소 2~3개 원칙, D-0290 §3-5)."""
    n = R_.area.max_items_warn
    return [f"[area-dense] area t={e['t0']:.1f} 항목 {len(e['items'])}개 > {n} — 문장을 나누거나 묶음을 줄인다"
            for e in events if e["type"] == "area" and len(e["items"]) > n]


def check_area(P) -> list[str]:  # noqa: ANN001, N803
    if not any(e["type"] == "area" for e in P.events):
        return []
    from schemas.election_models import load_state_results  # noqa: PLC0415

    results, err = None, None
    try:
        results = load_state_results(P.root / R_.area.data_file)
    except (OSError, ValueError) as ex:
        err = str(ex)[:200]
    return area_report(P.events, lambda k: area_codes(P.R.stage, k), results, err)


_MCTX = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))   # 글자 폭 측정용
BARS_COVER_TYPES = ("panel", "photo", "clip", "article", "quote", "card", "cutout")   # bars 와 같은 시각에 뜨면 안 되는 화면 요소


def bars_report(events: list[dict], results: object, data_err: "str | None") -> list[str]:
    """bars 정직성(v7.4.0 back_and_forth D-0303 §3, UF-179, hard). results = StateResultsFile|None.
    [bars-src-missing] 출처 줄 없음 · [bars-data-mismatch] rows 의 이름·정당색·득표율(소수 1자리)·status 가 data/state_results.yaml 의
    그 주·레이스(names_ko·parties·pct)와 다름 · [bars-hold] 보이는 시간 < rules bars.hold_min_sec ·
    [bars-overlap] 같은 시각 패널·사진·영상·기사·인용·카드(BARS_COVER_TYPES)와 겹침(그 요소 앞에 끝내거나 뒤에 시작)."""
    Bz = R_.bars  # noqa: N806
    out: list[str] = []
    bs = [e for e in events if e["type"] == "bars"]
    if bs and results is None:
        out.append(f"[bars-data-mismatch] bars 이벤트 {len(bs)}개인데 대조할 {Bz.data_file} 이 없다/틀렸다: {data_err}")
    for e in bs:
        tag = f"bars t={e['t0']:.1f} {e['code']} {e['race']}"
        if not str(e.get("src") or "").strip():
            out.append(f"[bars-src-missing] {tag} — src(매체·집계 시각) 출처 줄이 없다")
        if e["t1"] - e["t0"] < Bz.hold_min_sec:
            out.append(f"[bars-hold] {tag} — {e['t1'] - e['t0']:.1f}초 < {Bz.hold_min_sec:g}초(읽을 시간)")
        for r in e["rows"]:
            if r["col"] not in Bz.cols:
                out.append(f"[bars-data-mismatch] {tag} {r['name']} col {r['col']!r} — bars 색은 {Bz.cols} 만")
            nw = tw(_MCTX, r["name"], Bz.name_size, "sansb")   # 이름 칸 고정(모든 주 같은 막대 축척) — 이름이 막대를 덮으면 실패
            if nw > Bz.name_w - 4:
                out.append(f"[bars-name-clip] {tag} {r['name']!r} 폭 {nw:.0f}px > 이름 칸 {Bz.name_w - 4:g}px(rules bars.name_w)")
        for o in events:
            if o["type"] in BARS_COVER_TYPES and o["t0"] < e["t1"] and e["t0"] < o["t1"]:
                out.append(f"[bars-overlap] {tag} — {o['type']} t={o['t0']:.1f}~{o['t1']:.1f} 와 같은 시각(앞에 끝내거나 뒤에 시작)")
        if results is None:
            continue
        rr = results.race(e["code"], e["race"])
        if rr is None or rr.pct is None or rr.names_ko is None:
            out.append(f"[bars-data-mismatch] {tag} — {Bz.data_file} 에 이 주·레이스의 pct·names_ko 가 없다")
            continue
        parties = rr.parties or ((rr.winner_party, "rep" if rr.winner_party == "dem" else "dem") if rr.status == "called" else None)
        want = [(rr.names_ko[i], None if parties is None else parties[i], round(rr.pct[i], 1)) for i in range(2)]
        got = [(r["name"], r["col"], round(r["pct"], 1)) for r in e["rows"][:2]]
        if e["status"] != rr.status or any(g[0] != w[0] or g[2] != w[2] or (w[1] is not None and g[1] != w[1]) for g, w in zip(got, want)):
            out.append(f"[bars-data-mismatch] {tag} — 연출 {got}/{e['status']} ≠ 데이터 {want}/{rr.status}")
        if len(e["rows"]) > 2:
            out.append(f"[bars-data-mismatch] {tag} — 3번째 줄은 데이터 파일에 값이 없다(두 후보만)")
    return out


def check_bars(P) -> list[str]:  # noqa: ANN001, N803
    """bars hard(D-0303 §3) — bars_report + [bars-offscreen](rules bars.side_order 어느 자리도 화면 안이 아님) +
    [bars-overlap] 마커 이름표(부제 포함)와 상자 겹침(다 자란 시각·가운데 시각에 잰다)."""
    bs = [e for e in P.events if e["type"] == "bars"]
    if not bs:
        return []
    from engine.layers.bars import bars_box  # noqa: PLC0415
    from engine.layers.markers import marker_box  # noqa: PLC0415
    from schemas.election_models import load_state_results  # noqa: PLC0415

    results, err = None, None
    try:
        results = load_state_results(P.root / R_.bars.data_file)
    except (OSError, ValueError) as ex:
        err = str(ex)[:200]
    out = bars_report(P.events, results, err)
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    for e in bs:
        tag = f"bars t={e['t0']:.1f} {e['code']} {e['race']}"
        for t in (min(e["t1"], e["t0"] + R_.bars.grow_sec + R_.bars.fade_sec), (e["t0"] + e["t1"]) / 2):
            v = View(P.R.stage, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
            b, ok = bars_box(v, e)
            if not ok:
                out.append(f"[bars-offscreen] {tag} t={t:.1f} — 어느 자리({R_.bars.side_order})도 화면 안이 아니다(카메라·앵커를 고친다)")
                break
            for m in P.events:
                if m["type"] != "marker" or not (m["t0"] <= t <= m["t1"]) or m.get("world") is None:
                    continue
                mx, my = v.to_screen(*m["world"])
                mb = marker_box(ctx, m, mx, my, with_sub=True)
                if mb[0] < b[2] and b[0] < mb[2] and mb[1] < b[3] and b[1] < mb[3]:
                    out.append(f"[bars-overlap] {tag} t={t:.1f} — 마커 {m['label']!r} 이름표와 겹친다(side 를 바꾼다)")
                    break
    return out


def bars_no_camera(P) -> list[str]:  # noqa: ANN001, N803
    """[bars-no-camera] warning — bars 가운데 시각에 그 주(앵커)가 화면 밖(카메라가 그 주에 들어오지 않았다)."""
    out = []
    for e in P.events:
        if e["type"] != "bars":
            continue
        t = (e["t0"] + e["t1"]) / 2
        v = View(P.R.stage, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
        from engine.layers.bars import anchor_world  # noqa: PLC0415

        x, y = v.to_screen(*anchor_world(v, e))
        if not (0 <= x <= W_OUT and 0 <= y <= H_OUT):
            out.append(f"[bars-no-camera] bars t={e['t0']:.1f} {e['code']} — 그 주가 화면 밖({x:.0f},{y:.0f})")
    return out


SCREEN_TEXT_SKIP = ("mid", "img", "pid", "type", "kind", "code", "flag", "at_place", "accent", "side", "race", "status", "col", "band", "id", "theme")


def _event_strings(o: object, key: str = "") -> "list[str]":
    """이벤트 dict 안 화면 글자 후보 문자열(식별자 키 제외)."""
    if isinstance(o, str):
        return [] if key in SCREEN_TEXT_SKIP else [o]
    if isinstance(o, dict):
        return [x for k, v in o.items() for x in _event_strings(v, k)]
    if isinstance(o, (list, tuple)):
        return [x for v in o for x in _event_strings(v, key)]
    return []


def screen_wording(events: list[dict], election: bool) -> list[str]:
    """[screen-wording] hard(v7.4.0 D-0309, UF-180·181·182) — 화면 이벤트 글자에 매체 음차(script_vocab.outlet_display 키) 금지,
    선거 영상이면 개표 진행 표현(script_vocab.counting_banned) 금지. 자막(원고 text)은 script.lint 가 같은 값으로 잡는다."""
    V = R_.script_vocab  # noqa: N806
    out = []
    for e in events:
        for txt in _event_strings(e):
            for k, v in V.outlet_display.items():
                if k in txt:
                    out.append(f"[screen-wording] {e['type']} t={e['t0']:.1f} '{k}' → '{v}'(화면은 라틴 매체명, UF-180): {txt[:40]}")
            if election:
                for w in V.counting_banned:
                    if w in txt:
                        out.append(f"[screen-wording] {e['type']} t={e['t0']:.1f} '{w}' — 선거 영상 화면에 개표 진행 표현 금지, 선두 = '{V.counting_label}'(UF-181·182): {txt[:40]}")
    return out


def symbol_media(sentences: list, events: list[dict]) -> list[str]:
    """[symbol-media-missing] hard(v7.4.0 D-0309, UF-164 "당나귀와 코끼리 이미지도 보이게") — script_vocab.symbol_terms 가 나오는 문장 구간에
    사진·영상·컷아웃·휘장 뱃지가 하나도 없으면 실패."""
    V = R_.script_vocab  # noqa: N806
    out = []
    for s in sentences:
        hit = [w for w in V.symbol_terms if w in s.text]
        if not hit:
            continue
        ok = any(e["t0"] < s.t1 and s.t0 < e["t1"] and (e["type"] in ("photo", "clip", "cutout") or (e["type"] == "badge" and e.get("kind") == "emblem"))
                 for e in events)
        if not ok:
            out.append(f"[symbol-media-missing] {s.sid} '{'·'.join(hit)}' — 상징을 말하는 문장에 그 상징 사진·만평·휘장이 없다(UF-164)")
    return out


def admin1_label_missing(P) -> list[str]:  # noqa: ANN001, N803
    """[admin1-label-missing] warning(v7.4.0 D-0309, UF-167) — 주 이름 모드 prominent 인데 카메라 폭 ≤ 20 인 문장 가운데 시각에
    화면 안에 들어오는 주 이름 기준점이 하나도 없다(주 단위 투어인데 주 이름이 안 보인다)."""
    st = P.R.stage
    md = getattr(st, "admin1_mode_name", None)
    if md != "prominent" or P.cams is None:
        return []
    lab = getattr(getattr(st, "assets", None), "labels", None)
    countries = list(getattr(lab, "province_countries", []) or [])
    out = []
    for s in P.plan.sentences:
        t = (s.t0 + s.t1) / 2
        v = View(st, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
        if v.w > 20:
            continue
        pts = [v.to_screen(*ad["xy"]) for k in countries for ad in st.adm.get(k, []) if ad["xy"] is not None]
        if not any(20 < x < W_OUT - 20 and 60 < y < H_OUT - 70 for x, y in pts):
            out.append(f"[admin1-label-missing] {s.sid} t={t:.1f} w={v.w:.1f} — 주 이름이 화면에 없다(UF-167)")
    return out


def _label_flicker(P) -> "tuple[list[str], list[str]]":  # noqa: ANN001, N803
    """v7.4.0 D-0311(UF-175) — 렌더가 읽는 숏 단위 라벨 일정(stage.label_plan)을 잰다. 지도 무대인데 일정이 없으면 그 자체로 실패(프레임별 선택 = 깜빡임)."""
    st = P.R.stage
    plan = getattr(st, "label_plan", None)
    if st.name != "mercator" or getattr(st, "assets", None) is None or P.cams is None:
        return [], []
    if plan is None:
        return ["[label-flicker] 지도 무대인데 숏 단위 라벨 일정(label_plan)이 없다 — 프레임마다 라벨을 다시 고른다(UF-175)"], []
    from engine.labels_plan import flicker_report  # noqa: PLC0415

    return flicker_report(plan)


def _is_election(P) -> bool:  # noqa: ANN001, N803
    """원고(plan 문장)·제목에 rules script_vocab.election_markers 가 있으면 선거 영상."""
    V = R_.script_vocab  # noqa: N806
    hay = " ".join([getattr(P.plan, "title", "") or ""] + [s.text for s in P.plan.sentences])
    return any(m in hay for m in V.election_markers)


def check_chart_edge_bleed(P) -> list[str]:  # noqa: ANN001, N803
    """[chart-edge-bleed] hard(v7.4.0 back_and_forth D-0257, 사용자 의견 UF-137 "금리 차트가 화면 좌우에 다 꽉차서") — 시간축 세계(주 무대
    timeline·차트 아일랜드)의 레인 이름·출처 줄·축 값 글자 상자가 그 틀(주 무대 = rules stage_timeline.frame, 아일랜드 = 상자) 밖에 닿으면 실패.
    시간축 주 무대에 틀이 없으면(화면 가득) 그 자체로 실패. 문장마다 가운데 시각에 잰다."""
    out: list[str] = []
    st = P.R.stage
    chart = P.R.cache.get("island_chart")
    rng = P.R.cache.get("series_range") or {}
    if st.name == "timeline":
        if getattr(st, "frame", None) is None:
            return ["[chart-edge-bleed] 시간축 주 무대에 틀(rules stage_timeline.frame)이 없다 — 레인이 화면 가장자리까지 찬다(UF-137)"]
        fx, fy, fw, fh = st.frame
        for s in P.plan.sentences:
            t = (s.t0 + s.t1) / 2
            v = View(st, P.cams[min(P.n_frames - 1, max(0, int(t * FPS)))])
            for name, b in chart_text_boxes(st, v, P.events, t, rng):
                if b[0] < fx or b[2] > fx + fw or b[1] < fy or b[3] > fy + fh:
                    out.append(f"[chart-edge-bleed] t={t:.2f} {name} 상자 {tuple(round(x, 1) for x in b)} 가 틀 {st.frame} 밖에 닿는다")
        # v7.4.0 D-0259 — 덮개(카드·프리미티브·사진·뱃지 등) 상자가 틀 테두리에 걸치면(일부만 안) 실패. 완전히 밖이면 틀과 무관
        cfg = R_.qa_checks.card_over_panel
        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        for e in P.events:
            if cfg is None or e["type"] not in cfg.timeline_frame_cover_types:
                continue
            t = (e["t0"] + e["t1"]) / 2
            for b in timeline_cover_box(P, ctx, e, t) or []:
                inside = b[0] < fx + fw and b[2] > fx and b[1] < fy + fh and b[3] > fy
                within = b[0] >= fx and b[2] <= fx + fw and b[1] >= fy and b[3] <= fy + fh
                if inside and not within:
                    out.append(f"[chart-edge-bleed] t={t:.2f} {e['type']} {e.get('tag') or e.get('label') or e.get('mid') or ''!s} 상자 "
                               f"{tuple(round(x, 1) for x in b)} 가 틀 {st.frame} 테두리에 걸친다 — 틀 안에 담거나 밖에 둔다(D-0259)")
    elif chart is not None:
        from engine.island import chart_view, island_box  # noqa: PLC0415

        cst = chart["stage"]
        for e in P.events:
            if e.get("type") != "island" or e.get("kind") != "chart":
                continue
            bx, by_, bw, bh = island_box(e)
            for s in P.plan.sentences:
                t = (s.t0 + s.t1) / 2
                if not e["t0"] <= t <= e["t1"]:
                    continue
                v = chart_view(chart, t, (bx, by_, bw, bh))
                for name, b in chart_text_boxes(cst, v, chart["events"], t, rng, bx, by_):
                    if b[0] < bx or b[2] > bx + bw or b[1] < by_ or b[3] > by_ + bh:
                        out.append(f"[chart-edge-bleed] t={t:.2f} 아일랜드 {name} 상자 {tuple(round(x, 1) for x in b)} 가 상자 밖에 닿는다")
    out += projection_hold_issues(P)   # v7.4.0 D-0277 §1
    return list(dict.fromkeys(out))


PROJ_HOLD_MIN_SEC = 0.5   # v7.4.0 D-0277 §1 — 카메라가 이만큼 멈춰 있으면 "머무는 창"(이동 보간 중 통과는 허용)


def camera_holds(cams: np.ndarray) -> list[int]:
    """카메라가 PROJ_HOLD_MIN_SEC 이상 멈춘 구간마다 가운데 프레임 번호."""
    if cams is None or len(cams) < 2:
        return []
    still = np.r_[False, np.all(np.abs(np.diff(cams, axis=0)) < 1e-6, axis=1)]
    out, i, n = [], 0, len(cams)
    while i < n:
        if not still[i]:
            i += 1
            continue
        j = i
        while j < n and still[j]:
            j += 1
        if j - i + 1 >= PROJ_HOLD_MIN_SEC * FPS:
            out.append((i - 1 + j) // 2)
        i = j
    return out


def projection_hold_views(P) -> list[tuple[float, object, list[dict]]]:  # noqa: ANN001, N803
    """(시각, 그 프레임의 시간축 뷰, 시간축 이벤트) — 카메라가 머무는 창마다(주 무대 timeline 또는 그 시각 차트 아일랜드)."""
    st = P.R.stage
    if st.name == "timeline":
        return [(i / FPS, View(st, P.cams[i]), P.events) for i in camera_holds(P.cams)]
    chart = (getattr(P.R, "cache", None) or {}).get("island_chart")
    if not chart:
        return []
    from engine.island import chart_view, island_box  # noqa: PLC0415

    isl = [e for e in P.events if e.get("type") == "island" and e.get("kind") == "chart"]
    out = []
    for i in camera_holds(chart["cams"]):
        t = i / FPS
        e = next((x for x in isl if x["t0"] <= t <= x["t1"]), None)
        if e is not None:
            out.append((t, chart_view(chart, t, island_box(e)), chart["events"]))
    return out


def projection_column_issues(ctx: cairo.Context, st, v, t: float, events: list[dict], rng: dict) -> list[str]:  # noqa: ANN001
    """한 머무는 창의 전망 열 판정(v7.4.0 back_and_forth D-0277 §1) — ① 열(점 묶음)이 플롯 가장자리에 점 반지름 이상 잘리면 실패
    ② 전망 열이 하나라도 보이는데 같은 레인 마지막 실측 점이 플롯 밖이면 실패(선 → 점 연속, C0 chart_world)."""
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import _dot_rules, projection_dots, record_ids, record_points  # noqa: PLC0415
    from engine.pin_labels import plot_bounds  # noqa: PLC0415

    out = []
    r = _dot_rules().dot_r
    stag = TIMELINE.projection.column_stagger_sec
    for e in events:
        if e.get("type") != "series" or e.get("style") != "projection" or not e["t0"] <= t <= e["t1"] or e["lane"] not in rng:
            continue
        rec = load_series(e["series_id"])
        L, _, R, _ = plot_bounds(ctx, v, st, e["lane"], rng[e["lane"]], rec.unit)
        seen = False
        for i, label, x, pts, _ in projection_dots(st, e, rec, rng[e["lane"]]):
            if t < e["t0"] + i * stag:
                continue
            sx, _ = v.to_screen(x, 0.0)
            c0, c1 = sx + min(dx for dx, _ in pts) - r, sx + max(dx for dx, _ in pts) + r
            if c1 <= L or c0 >= R:
                continue
            seen = True
            cut = max(0.0, L - c0) + max(0.0, c1 - R)
            if cut >= r:
                out.append(f"[chart-edge-bleed] t={t:.2f} 전망 열 {label} 이 플롯 가장자리에 {cut:.0f}px 잘린 채 카메라가 머문다 — 완전히 안 또는"
                           " 완전히 밖으로(D-0277 §1)")
        if not seen:
            continue
        last = max((d for o in events if o.get("type") == "series" and o.get("lane") == e["lane"] and o.get("style") != "projection"
                    for sid in record_ids(o) for d, _ in record_points(load_series(sid))), default=None)
        if last is not None:
            ax, _ = v.to_screen(st.x_of(last), 0.0)
            if not L <= ax <= R:
                out.append(f"[chart-edge-bleed] t={t:.2f} 전망 열이 보이는 머무는 창에 마지막 실측 점({last})이 없다 — 선 → 점 연속이 끊긴다(D-0277 §1, C0)")
    return out


def projection_hold_issues(P) -> list[str]:  # noqa: ANN001, N803
    """[chart-edge-bleed] 전망 열 홀드 판정(v7.4.0 D-0277 §1, rules stage_timeline.projection.hold_clip)."""
    if TIMELINE.projection.hold_clip != "hard":
        return []
    rng = P.R.cache.get("series_range") or {}
    world = chart_world(P)
    if world is None or not rng:
        return []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    st = world[0]
    return [s for t, v, ev in projection_hold_views(P) for s in projection_column_issues(ctx, st, v, t, ev, rng)]


def catalog_label_times(P) -> list[float]:  # noqa: ANN001, N803
    """라벨 비교차 표본 — 문장마다 시작·가운데·끝(자막이 바뀌는 순간과 가장 긴 자막을 덮는다)."""
    return sorted({round(t, 3) for s in P.plan.sentences for t in (s.t0 + 0.05, (s.t0 + s.t1) / 2, s.t1 - 0.05) if s.t1 > s.t0})


def check_catalog_label_overlap(P) -> list[str]:  # noqa: ANN001, N803
    """[catalog-label-overlap] hard(v7.4.0 D-0251 §1.1) — 카탈로그 판 라벨 상자(그리기와 같은 label_box)가 날짜 뱃지 상자·자막 글자 상자와 교차.
    카탈로그 판만(전편·콘티 판은 라벨이 없다 → 빈 목록). 표본 시각마다 실제 프레임을 그려 그 프레임의 라벨 줄로 잰다."""
    if not getattr(P, "catalog", False):
        return []
    import cairo  # noqa: PLC0415

    from engine.hud import date_box  # noqa: PLC0415
    from engine.layers.catalog import label_box  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415
    from engine.subtitles import subtitle_boxes  # noqa: PLC0415

    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    out: list[str] = []
    for t in catalog_label_times(P):
        render_frame(P, min(P.n_frames - 1, max(0, int(t * FPS))))
        lines = P.R.cache["catalog"]["last"]["lines"]
        if not lines:   # 전면 카드 구간 — 라벨을 그리지 않는다
            continue
        lb = label_box(lines)
        others = [("날짜 뱃지", date_box())] + [("자막", b) for b in subtitle_boxes(ctx, P.R.tb, t)]
        for name, b in others:
            if lb[0] < b[2] and b[0] < lb[2] and lb[1] < b[3] and b[1] < lb[3]:
                out.append(f"[catalog-label-overlap] t={t:.2f} 라벨 {tuple(round(v, 1) for v in lb)} ↔ {name} {tuple(round(v, 1) for v in b)}")
    return out


HONESTY = ("chart_honesty", "series_limit_3", "units_visible", "as_of_visible")   # engine.honesty.judge 가 내는 id


def profile_skips(P) -> set[str]:  # noqa: ANN001, N803
    """검사 프로파일(v4.9.0 back_and_forth D-0108) — 콘티 판은 rules animatic.checks_skip 을 건너뛴다(미디어·글꼴·정직성 없음).
    전편은 빈 집합. 건너뛴 id 는 checks.json items[].skipped·skipped[] 와 provenance animatic.checks_skipped 에 남는다(조용한 생략 아님)."""
    sk = tier_skips(P)
    if getattr(P, "animatic", False):   # 검사 스텁(SimpleNamespace)은 전편
        sk |= set(R_.animatic.checks_skip)
    bad = sorted(sk - set(HARD) - set(WARN))
    if bad:
        raise ValueError(f"rules animatic.checks_skip·qa_checks.tiers 에 없는 검사 id: {bad} — engine.checks HARD·WARN")
    return sk


def used_tools(P) -> set[str]:  # noqa: ANN001, N803
    """이 영상이 쓴 도구(v8.0.0 UF-931, rules qa_checks.tiers.tool.*.used_when) — 무대·이벤트·패널·프리미티브·소리 큐로 판정."""
    stages = {getattr(getattr(P.R, "stage", None), "name", None)} | {s.stage for s in (getattr(P, "shots", None) or [])}
    ev = getattr(P, "events", None) or []
    types = {e["type"] for e in ev}
    panels = {e.get("kind") for e in ev if e["type"] == "panel"}
    prims = {e.get("id") for e in ev if e["type"] == "primitive"}
    cues = {c.get("kind") for c in ((getattr(P.R, "cache", None) or {}).get("sound_cues") or [])}
    return {name for name, t in QA.tiers.tool.items()
            if set(t.used_when.stages) & stages or set(t.used_when.events) & types or set(t.used_when.panels) & panels
            or set(t.used_when.primitives) & prims or set(t.used_when.cues) & cues}


def tier_skips(P) -> set[str]:  # noqa: ANN001, N803
    """검사 층(v8.0.0, 사용자 결정 2026-12-25 UF-931) — 장르 open 영상은 참고 층을 돌리지 않고, 쓰지 않은 도구의 검사도 건너뛴다.
    보관한 장르의 영상은 빈 집합(그때의 검사를 그대로 받는다). 건너뛴 id 는 checks.json skipped 와 tiers 에 남는다(P6)."""
    from genres.load import is_open  # noqa: PLC0415

    cache = getattr(getattr(P, "R", None), "cache", None) or {}
    if not is_open((cache.get("genre") or {}).get("name")):
        return set()
    T, used = QA.tiers, used_tools(P)  # noqa: N806
    return {*T.reference, *T.reference_warnings, *(c for n, t in T.tool.items() if n not in used for c in t.checks)}


def frames_info(P, times: list[float], names: list[str]) -> dict:  # noqa: ANN001, N803
    """prev/frames.json — 컷별 시각·문장·활성 이벤트(시각 검수 입력, 17 §4.1)."""
    tb = P.R.tb
    rows = []
    for i, (t, n) in enumerate(zip(times, names), 1):
        last = tb.cur_sentence(t)
        # 읽는 중인 문장만 sid 로 — 문장이 끝난 뒤(엔딩 카드 등)에 직전 문장을 "진행 중"으로 적으면 검수가 거짓 hard 를 낸다
        # (v3.2.0 taiwan_ai 실측: 엔딩 카드 컷을 open_1 진행 중으로 읽고 order hard 2건)
        sid = last if last and tb.sent[last].t0 - 0.3 <= t <= tb.sent[last].t1 + 0.3 else None
        card = next((c.kind for c in P.plan.cards if c.t0 <= t <= c.t1), None)
        act = [e for e in P.events if e["t0"] <= t <= e["t1"]]
        rows.append({"n": i, "file": f"p_{t:07.2f}.png", "label": n, "t": round(t, 3), "sid": sid,
                     "text": tb.sent[sid].text if sid else None, "after_sid": None if sid else last, "card": card,
                     "events": [{"type": e["type"], **{k: e[k] for k in ("kind", "label", "mid", "title", "tag") if k in e},
                                 **_article_phase(e, t)} for e in act]})
    return {"schema_version": 1, "frames": rows}


def _article_phase(e: dict, t: float) -> dict:
    """기사 이벤트 구간(v5.1.0 D-0127 §5) — 프레스 사진(블러 무대) 단독 + 헤드라인 페이드 인 동안 "press_lead", 그 뒤 "headline".
    검수는 press_lead 컷을 empty 로 지적하지 않는다(rules qa_checks.empty_exempt)."""
    if e.get("type") != "article":
        return {}
    A = R_.layout_480p.article_card  # noqa: N806
    return {"phase": "press_lead" if t < e["t0"] + A.press_lead_sec + A.overlay_fade_sec else "headline"}



# ── v7.4.0 back_and_forth D-0339 — 경제 템플릿 T3·사용자 의견 장치(UF-151·152·154·155·202) ─────────────────────────────
_CHART_EPS = 0.05   # 이어 붙인 같은 층(문장 경계에서 accent 만 옮김)의 앞뒤 틈 허용(초)


def _series_main(events: list[dict]) -> list[dict]:
    """시간축 세계의 주 차트 층(열 확대 인셋 detail 제외)."""
    return [e for e in events if e.get("type") == "series" and not e.get("detail")]


def layer_keys(e: dict) -> list[tuple]:
    """series 이벤트 하나가 화면에 더하는 층(계열) — 쌓임 = 부문마다 + 합계, 예상치 = 층 하나 더, 인셋 = 부문마다(또는 하나)."""
    base = (e["lane"], e["series_id"], e["style"])
    if e.get("parts"):
        out = [(*base, p["label"] if isinstance(p, dict) else p.label) for p in e["parts"]]
        if e["style"] == "stack" and e.get("total", True):
            out.append((*base, "total"))
    else:
        out = [base]
    if e.get("estimate_id"):
        out.append((e["lane"], e["estimate_id"], "estimate"))
    return out


def _visible(evs: list[dict], t: float) -> list[dict]:
    return [e for e in evs if e["t0"] <= t <= e["t1"]]


def chart_overload(events: list[dict]) -> list[str]:
    """[chart-overload] hard(UF-154 "너무 복잡하지 않지만 … 이해하고 소화할 수 있는 수준") — ① 한 순간 주 차트 층 수 > visible_series_max
    ② 새 층(그 순간 같은 층이 이어지지 않는 등장) 사이 간격 < layer_dwell_sec. 열 확대 인셋은 같은 열을 키운 것이라 ①② 밖, 인셋 부문 수만 ①의 상한."""
    D = QA.chart_depth  # noqa: N806
    main = _series_main(events)
    out: list[str] = []
    for e in main:
        n = len({k for x in _visible(main, e["t0"] + _CHART_EPS) for k in layer_keys(x)})
        if n > D.visible_series_max:
            out.append(f"[chart-overload] t={e['t0']:.2f} 보이는 층 {n} > {D.visible_series_max} — 층을 나누어 켠다(UF-154)")
    for e in events:
        if e.get("type") == "series" and e.get("detail") and len(e.get("parts") or []) > D.visible_series_max:
            out.append(f"[chart-overload] 열 확대 인셋 t={e['t0']:.2f} 부문 {len(e['parts'])} > {D.visible_series_max}(UF-154)")
    entries: list[tuple[float, tuple]] = []
    for e in sorted(main, key=lambda x: x["t0"]):
        before = {k for x in _visible([y for y in main if y is not e], e["t0"] - _CHART_EPS) for k in layer_keys(x)}
        new = [k for k in layer_keys(e) if k not in before]
        if new:
            entries.append((e["t0"], tuple(new)))
    for (t0, a), (t1, b) in zip(entries, entries[1:]):
        if t1 - t0 < D.layer_dwell_sec:
            out.append(f"[chart-overload] 새 층 {t0:.2f}초 → {t1:.2f}초 간격 {t1 - t0:.2f}초 < {D.layer_dwell_sec:g}초 — 층마다 설명 문장 하나(UF-154)")
    return list(dict.fromkeys(out))


def chart_layers_count(events: list[dict]) -> int:
    """차트 하나(시간축 세계)에 쌓인 층 수 — 주 차트 층 + 열 확대 인셋(부문 수). 영상의 차트 아일랜드마다 따로 센다(chart_layers_min)."""
    return len({k for e in events if e.get("type") == "series" for k in layer_keys(e)})


def chart_layers_min(events: list[dict], genre: str | None) -> list[str]:
    """[chart-layers-min] hard(UF-151 "하나의 차트에 하나의 정보만 제공하는게 아니고 … 몇가지의 정보를 한번에") — layers_min_genres 영상은
    차트 아일랜드(없으면 시간축 세계 전체) 중 하나가 층 ≥ layers_min."""
    D = QA.chart_depth  # noqa: N806
    ser = [e for e in events if e.get("type") == "series"]
    if genre not in D.layers_min_genres or not ser:
        return []
    isl = [e for e in events if e.get("type") == "island" and e.get("kind") == "chart"]
    groups = [[x for x in ser if x["t0"] < i["t1"] and x["t1"] > i["t0"]] for i in isl] or [ser]
    best = max(chart_layers_count(g) for g in groups)
    if best >= D.layers_min:
        return []
    return [f"[chart-layers-min] 장르 {genre}: 차트 층 최대 {best} < {D.layers_min} — 추이 위에 구성·예상·보조 계열·열 확대를 문장마다 하나씩 더한다(UF-151)"]


def secondary_axis_single(events: list[dict]) -> list[str]:
    """[secondary-axis-single] hard(UF-152, D-0309 §5 보조 축 1 유지) — 한 레인에 동시에 보이는 보조 축 계열 > secondary_per_lane_max."""
    mx = QA.chart_depth.secondary_per_lane_max
    sec = [e for e in events if e.get("type") == "series" and e.get("secondary")]
    out = []
    for e in sec:
        same = {x["series_id"] for x in _visible(sec, e["t0"] + _CHART_EPS) if x["lane"] == e["lane"]}
        if len(same) > mx:
            out.append(f"[secondary-axis-single] 레인 {e['lane']} t={e['t0']:.2f} 보조 계열 {sorted(same)} > {mx}(UF-152)")
    return list(dict.fromkeys(out))


def bars_from_zero(events: list[dict], ranges: dict) -> list[str]:
    """[bars-from-zero] hard(D-0278 §4.1, 20 §5.3 정직성) — 막대·쌓임 레인의 값 범위가 0 을 포함하지 않으면(막대가 0 에서 자라지 않음) 실패."""
    out = []
    for ln in sorted({e["lane"] for e in _series_main(events) if e["style"] in ("bars", "stack")}):
        lo, hi = ranges.get(ln, (0.0, 0.0))
        if not lo <= 0.0 <= hi:
            out.append(f"[bars-from-zero] 레인 {ln} 범위 {lo:g}~{hi:g} 가 0 을 포함하지 않는다 — 막대는 0 에서 자란다")
    return out


def estimate_actual_pair(events: list[dict]) -> list[str]:
    """[estimate-actual-pair] hard(D-0308 §1-1·D-0315 ②) — 예상(속빈)과 실제는 같은 단위·같은 분기 열이어야 짝이다."""
    from data.series import load_series  # noqa: PLC0415

    out = []
    for e in events:
        if e.get("type") != "series" or not e.get("estimate_id"):
            continue
        a, b = load_series(e["series_id"]), load_series(e["estimate_id"])
        if a.unit != b.unit or a.frequency != b.frequency:
            out.append(f"[estimate-actual-pair] {e['series_id']} ↔ {e['estimate_id']}: 단위·주기 다름({a.unit}/{a.frequency} ↔ {b.unit}/{b.frequency})")
            continue
        if e["style"] == "bars" and not {d for d, _ in a.values} & {d for d, _ in b.values}:
            out.append(f"[estimate-actual-pair] {e['series_id']} ↔ {e['estimate_id']}: 겹치는 분기 열이 없다 — 예상은 실제 열 안에 속빈 막대로")
    return out


def _chart_sample_times(events: list[dict]) -> list[float]:
    step = QA.chart_depth.sample_step_sec
    ts: set[float] = set()
    for e in _series_main(events):
        n = int(max(0.0, e["t1"] - e["t0"]) / step)
        ts |= {round(e["t0"] + step * (k + 0.5), 2) for k in range(n)}
    return sorted(ts)


def grid_text_crossings(segs: list[tuple[float, float, float]], t: float, boxes: list[tuple[str, tuple]],
                        occluders: list[tuple[float, tuple]] | None = None) -> list[str]:
    """그린 세로 격자선 조각 (x, 위, 아래) ↔ 글자 상자 교차(± grid_text_pad_px). occluders = 그 위에 실제로 그린 판 (알파, 상자) —
    알파 ≥ rules qa_checks.grid_text_cross.occluder_alpha_min 인 판이 교차 구간(조각 ∩ 글자 상자)을 다 덮으면 가려진 것(v7.4.0 D-0344, UF-155)."""
    pad = QA.chart_depth.grid_text_pad_px
    amin = QA.grid_text_cross.occluder_alpha_min if QA.grid_text_cross is not None else math.inf
    occ = [o for al, o in occluders or [] if al >= amin]
    out = []
    for x, ya, yb in segs:
        for name, b in boxes:
            if b[0] - pad < x < b[2] + pad and b[1] - pad < yb and b[3] + pad > ya:
                lo, hi = max(ya, b[1] - pad), min(yb, b[3] + pad)
                if any(o[0] <= x <= o[2] and o[1] <= lo and o[3] >= hi for o in occ):
                    continue
                out.append(f"[grid-text-cross] t={t:.2f} 격자선 x={x:.1f} ↔ {name} {tuple(round(q, 1) for q in b)} — 선은 글자 앞에서 끊는다(UF-155)")
    return out


def check_grid_text_cross(P) -> list[str]:  # noqa: ANN001, N803
    """[grid-text-cross] hard(UF-155 "선과 글씨가 겹치는 부분은 적용하지 말고", D-0321 §4) — 표본 시각마다 프레임을 그려, 실제로 그린 세로 격자선
    조각(engine.stage_timeline.DRAWN_GRID)이 시간축 세계의 글자 상자(레인 이름·축 값·출처 줄 — chart_text_boxes, 끝값 라벨 — place_end_label 기록)를
    지나가면 실패. 렌더러의 끊기(grid_segments)를 빼거나 새 글자를 끊기 밖에 두면 잡힌다."""
    world = chart_world(P)
    if world is None:
        return []
    stage, _cams, events = world
    rng = P.R.cache.get("series_range") or {}
    from engine.render import render_frame  # noqa: PLC0415
    from engine.stage_timeline import DRAWN_GRID  # noqa: PLC0415

    out: list[str] = []
    for t in _chart_sample_times(events):
        v = _series_view(P, world, t)
        if v is None:
            continue
        P.R.cache.pop("series_end_labels", None)
        DRAWN_GRID.clear()
        render_frame(P, min(P.n_frames - 1, max(0, int(t * FPS))))
        placed = [(ln, p) for ln, ps in ((P.R.cache.get("series_end_labels") or {}).get("lanes") or {}).items() for p in ps]
        ends = [(f"끝값 라벨({ln})", p[2]) for ln, p in placed]
        plates = [(p[5], p[3]) for _, p in placed if len(p) > 5 and p[3] is not None]   # v7.4.0 D-0344 — 그린 판 (알파, 상자)
        out += grid_text_crossings(list(DRAWN_GRID), t, chart_text_boxes(stage, v, _visible(events, t), t, rng) + ends, plates)
    return list(dict.fromkeys(out))

def bar_border_hits(img: "np.ndarray", rects: list[tuple[float, float, float, float]], t: float,
                    covers: list[tuple[float, float, float, float]] | None = None) -> list[str]:
    """막대 상자(장치 px)마다 가운데 색 ↔ 좌우 가장자리 안쪽 inset px 색 — 차이 > bar_edge_tol 이면 테두리(UF-202).
    covers(그 위에 그려진 열 확대 인셋 상자)와 겹치는 막대는 재지 않는다(가린 면은 막대 색이 아니다)."""
    D = QA.chart_depth  # noqa: N806
    out = []
    h, w = img.shape[:2]
    for x0, y0, x1, y1 in rects:
        if any(x0 < c[2] and c[0] < x1 and y0 < c[3] and c[1] < y1 for c in covers or []):
            continue
        k = D.bar_edge_inset_px
        if x1 - x0 < 2 * k + 2 or y1 - y0 < 2 * k + 2:
            continue
        y_c = int((y0 + y1) / 2)
        pts = [int((x0 + x1) / 2), int(x0 + k), int(x1 - k - 1)]
        if not (0 <= y_c < h and all(0 <= p < w for p in pts)):
            continue
        c, l, r = (img[y_c, p, :3].astype(np.float64) / 255.0 for p in pts)
        if max(np.abs(l - c).max(), np.abs(r - c).max()) > D.bar_edge_tol:
            out.append(f"[bar-border] t={t:.2f} 막대 {tuple(round(q, 1) for q in (x0, y0, x1, y1))} 가장자리 색이 가운데와 다르다 — 막대는 속 채운 면, 테두리 0(UF-202)")
    return out


def check_bar_border(P) -> list[str]:  # noqa: ANN001, N803
    """[bar-border] hard(UF-202 "막대에 테두리 없애고") — 막대(bars)를 그린 프레임을 실제로 그려, 렌더러가 기록한 막대 상자(장치 px,
    engine.layers.series.DRAWN_BARS)의 가장자리 안쪽 색이 가운데 색과 같은지 잰다. 무엇이 테두리를 그리든(새 코드·옛 키 부활) 잡힌다."""
    world = chart_world(P)
    if world is None or not any(e["style"] == "bars" for e in _series_main(world[2])):
        return []
    from engine.layers.series import DRAWN_BARS, DRAWN_INSETS  # noqa: PLC0415
    from engine.render import render_frame  # noqa: PLC0415

    out: list[str] = []
    for t in _chart_sample_times([e for e in world[2] if e.get("style") == "bars"]):
        DRAWN_BARS.clear()
        DRAWN_INSETS.clear()
        surf, _ = render_frame(P, min(P.n_frames - 1, max(0, int(t * FPS))))
        surf.flush()
        buf = np.ndarray((surf.get_height(), surf.get_stride() // 4, 4), np.uint8, surf.get_data())
        img = buf[:, :surf.get_width(), [2, 1, 0, 3]]   # cairo ARGB32(리틀 엔디언 BGRA) → RGBA
        out += bar_border_hits(img, list(DRAWN_BARS), t, list(DRAWN_INSETS))
    return list(dict.fromkeys(out))

__all__ = ["FontMissingError", "HARD", "HONESTY", "WARN", "check_audio", "frames_info", "profile_skips", "run_checks"]

