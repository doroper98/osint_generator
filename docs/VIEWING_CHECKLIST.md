<!--
tier: 3
last_synced_with: v8.0.0
ssot_for: [final-viewing]
depends_on: [RULES.md, rules/video_rules.yaml]
last_review: 2026-12-25
-->

# 보내기 전 한 번 보기 — 참고 목록

완성본을 처음부터 끝까지 한 번 본다. 판정은 `RULES.md` 5번으로 한다. 아래는 자동 검사에서 뺀 것(`rules qa_checks.tiers.reference`)의 내용이다.
**참고이지 할당량이 아니다.** 이 주제에서 문제가 아니면 넘어간다. 괄호는 그 검사가 나온 의견 번호다.

## 볼 것

- 그래프만 길게 이어지지 않는가. 사람, 장소, 사진이 필요한 대목에 있는가. (UF-135, 139 — `chart_only_run`, `media_density`)
- 첫 화면부터 사진이 지도를 덮지 않는가. 지도가 중심인 대목에서 사진이 계속 지도를 가리지 않는가. (UF-173 — `map_opening`, `map_cover_share`)
- 처음에 어디 이야기인지 알 수 있는가. (UF-77 — `opening_establish`)
- 같은 단위의 차트가 서로 다른 축척으로 번갈아 나와 비교하기 어렵지 않은가. 축 범위가 자꾸 바뀌지 않는가. (UF-39, 135, 138 — `chart_world_split`, `timeline_rescale`)
- 한 차트에 선이나 축이 너무 많거나, 설명에 필요한 층이 빠지지 않았는가. (UF-151, 152 — `series_limit_3`, `secondary_axis_single`, `chart_layers_min`)
- 문장마다 카메라가 움직여 어지럽지 않은가. 화면이 바뀔 때 툭 끊기지 않는가. (UF-19 — `camera_per_sentence`, `stage_continuity`)
- 같은 배경 사진이 이어지거나, 배경만 있고 볼 것이 없는 구간이 없는가. (UF-42, 45 — `backdrop_repeat`, `backdrop_main_missing`)
- 두 입장을 비교하는 화면이 매번 같은 모양이 아닌가. (UF-912, 913 — `versus_layout_repeat`)
- 지도 색이 한 영상 안에서 하나로 이어지는가. (UF-903 — `map_theme_legacy`)
- 전투 장면이면 진형이 가운데에 있고 효과음이 있는가. (UF-255, 262 — `formation_centered`, `battle_sfx_missing`)

새 영상에서 뜻이 없어진 것: 장르별 요소 목록(`genre_elements`, UF-403), 틀 이름 표시 줄(`template_label`, UF-147).

## 소리

AI 는 소리를 듣지 못한다. 잴 수 있는 것만 잰다.

- `python -m audio.mix` 의 음량·음악 대비 판정(`rules audio.qa`)
- 음성과 원고의 단어 정렬 점수(`rules tts_rules.forced_align.min_score` — 낮으면 합성 단계에서 멈춘다)
- 발음, 억양, 분위기는 사용자가 듣고 판정한다. 들어 보지 않은 것을 확인했다고 적지 않는다.
