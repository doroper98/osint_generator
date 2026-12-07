<!--
tier: 2
last_synced_with: v7.4.0
ssot_for: [sketch-track, sketch-conventions, sketch-spec-contract, sketch-checks, sketch-pending-user, sketch-registration-candidates]
depends_on: [back_and_forth/261009_210629_D0140_fable_sketch-skills-track-s0-s4-kickoff.md, docs/handoff/DECISIONS.md, rules/video_rules.yaml, sketch/, .claude/skills/missile-event-map/SKILL.md, .claude/skills/campaign-front-map/SKILL.md, .claude/skills/globe-region-map/SKILL.md]
last_review: 2026-10-10
-->

# 22. 화면 스케치 트랙 — 미사일 사건도 · 전황 작전도 · 지구본 지역도

화면 스케치는 사용자 검토용 짧은 화면입니다. 자막·내레이션이 없고, 본편 엔진에 등록하지 않습니다(D128).
이 문서는 스케치의 계약·검사·출처·권리·재현·미결 항목의 정본입니다. 옛 `projects/d1_missile_sketch/CONVENTIONS.md` 의 내용도 여기로 옮겼습니다(§2.3~§2.5).
에이전트 절차서는 `.claude/skills/missile-event-map/SKILL.md`·`.claude/skills/campaign-front-map/SKILL.md`·`.claude/skills/globe-region-map/SKILL.md` 입니다. 화면 수치의 정본은 `rules/video_rules.yaml sketch:` 하나입니다(D130). 이 문서는 수치를 **규칙 키 이름으로만** 인용합니다(C0).

## 1. 계층 결정

근거 전문은 `docs/handoff/DECISIONS.md` 의 해당 행입니다.

| ID | 결정 |
|---|---|
| D128 | 스케치는 엔진 레지스트리 밖 독립 패키지 `sketch/`(spec YAML 주도 + CLI). 본편 요소 아님 |
| D129 | 트랙 작업·교신 브랜치 = `claude/bold-mccarthy-ttmagk` |
| D130 | 화면 수치 SSOT = `rules sketch:`(`SketchRules`, extra=forbid). 사실·연출 값 = `projects/<pid>/sketch.yaml`. 코드 리터럴 금지(`tests/anti_inertia/test_sketch_no_literals.py`) |
| D131 | 스킬 = `.claude/skills/<name>/SKILL.md`. CLI 를 부르는 절차서, 코드 없음 |
| D132 | SK-C1 = 1차 + 2차 차분(`checks.max_dlogw_per_frame`·`checks.max_d2logw_per_frame`), 숏 경계 예외 없음 |
| D133 | SK-R1 허용 라이선스 = `rights.allowed_licenses`. 목록 밖·항목 없음 = hard |
| D134 | 커밋 트레일러 허용, 모델 식별자 금지는 코드·문서·산출물에 적용 |
| D135 | 3D 구간 SK-C1 = 기준점 화면 궤적 2차 차분 + 초점 거리 Δ ln f |
| D222 | SK-C1 은 **화면 궤적**(`engine.camera.screen_track`, 렌더와 같은 View)을 잰다 + 경계(geo.yaml 티어 W, `sketch.common.camera.bounds_stage`) 밖 프레임 = 실패 — 본 엔진 `camera_bounds` 와 같은 식·같은 키(v7.1.0 UF-99, D-0220) |
| D136 | 비행 사실 수치 = 발표값만(SK-H1). 기하 계산값(수평선 패널)은 허용 + provenance `numbers_computed` |
| D137 | 2D→3D 이음새 = 검토본 기하 유지, 회귀 임계 `checks.seam_px` |
| D138 | 전황 강 색 = `campaign.river.rgb`(검토본 RGB 그대로) |
| D139 | 참고 작전도 SVG = 데이터 파일. spec `fronts.reference{file, rights}`, SK-R1 = 프로젝트 `RIGHTS.json` |
| D140 | SK-G2 미세 자기 교차 조각 비율 ≤ `checks.pocket_sliver_ratio` → 통과 + warning, 초과 hard. 그리기는 레시피 그대로 |
| D141 | 전황 도시 검산 ≤ `checks.georef_city_deg`, spec `fronts.city_check` 도시 전부 |
| D142 | hormuz 엔딩 컷 도장 가림 상자 = `v99.99.99` 폭(PIPELINE-AP-021) |
| D143 | 정점·비행 시간·착탄 기준점 중 하나라도 두 기관 모두 미발표면 미사일 스킬 범위 밖 — 사용자에게 표로 보고, 개념값으로 채우지 않음 |
| D144 | SK-H1 시계 원천: `track.flight_sec` = announced sec(없으면 min × 60), provenance 시계 + 원천 키 |
| D145 | SK-E1 엔딩 자료 상자 검사(hard, 미사일·전황 공통), `profile.apex_label` 포맷터 경유, §7 후보 3행 |
| D150 | 사용자 확정: 독도 표현·NLL 빗금·레이더 값 + 추정값 주석·착탄 반경·3D 볼륨·라벨 그대로, 화살표 부드럽게, 3D 탄도 궤적 = 본편 등록(트랙 G) |

## 2. spec 계약

spec 파일은 `projects/<pid>/sketch.yaml` 하나입니다. Pydantic v2, extra=forbid, `schema_version: 1` 입니다.
산출은 `projects/<pid>/out/`(미추적)입니다. 검사 ID 는 §3 을 보십시오.

### 2.1 공통(`sketch/common/spec.py SketchHead`·`SketchSpec`)

공통 머리는 둘로 나뉩니다(v7.4.0). `SketchHead` = 아래 표에서 `shots` 를 뺀 필드, `SketchSpec(SketchHead)` = `shots` 와 숏 순서 검사를 더한 2D 지도 종류의 머리(미사일·전황·전쟁사).
지구본 지역도는 `SketchHead` 에 자기 카메라(정지 구도 `stops`)를 더합니다 — 2D 숏 계약을 지구본에 끼우지 않습니다. 기존 종류의 계약·시험은 그대로입니다.

| 필드 | 필수 | 내용 | 검사 |
|---|---|---|---|
| `schema_version` | 필수 | 1 | SK-SPEC |
| `kind` | 필수 | `missile` / `campaign` / `war` / `globe` | SK-SPEC |
| `title`·`date` | 필수 | 제목, 화면 모서리 날짜(모서리 유일 요소, C0) | SK-H1 |
| `duration_sec` | 필수 | 영상 길이(초) | — |
| `sources[]` | 필수 ≥ 1 | 엔딩 자료 줄 `{text, url?}` | SK-H1·H5 |
| `shots[]` | 필수 ≥ 1(2D 지도 종류) | `{t0, t1, lon, lat, w}` — 숏 사이 이동은 앞 숏 끝 상태에서 시작. 지구본 지역도(`globe`)에는 없다(§2.8) | SK-C1 |
| `media[]` | 선택 | `{file, credit, license, caption, t0, t1}` — 파일은 `media/`, 권리는 `media/RIGHTS.json` | SK-R1 |
| `sheet_times[]` | 필수 ≥ 1 | 컨택트 시트 시각 | SK-SPEC |

### 2.2 미사일(`sketch/missile/spec.py MissileSpec`)

| 필드 | 필수 | 내용 | 검사 |
|---|---|---|---|
| `launch` | 필수 | 발표 표현 그대로의 발사 지점·시각·색 | SK-H1 |
| `track` | 필수 | 기준점 `ref`·방위·발표 거리·`approx`·`uncertainty_km`·발표 비행 시간·`hud`·`impact` | SK-H1·H2 |
| `announced{기관}` | 필수 ≥ 1 | `{who, color, values{키: Num}, rows[]}` — 화면 숫자 원천. 두 기관은 나란히 같은 무게 | SK-H1 |
| `sensors[]` | 선택 | `radar` / `ship`, `location_public`, `range_km`·`az_width_deg`, `tag`, 3D `el_deg`·`short`·`globe_name`·`globe_label` | SK-H3 |
| `eez` | 필수 | `file`(eez.json)·`nations`·`regions`(overlap/joint)·`claim_lines`·`places`·`pulse`·`prep` | SK-H4·H5 |
| `card` | **선택** | 도해 카드 `{media, title, sub, t0, t1, crop, rotate_deg}` — `media[]` 에 같은 파일 필요. 권리가 분명한 도해가 없으면 `card`·`media` 를 빼도 검사·렌더 통과 | SK-R1 |
| `profile` | 선택(`globe` 있으면 필수) | 고도 단면 — `curve` = 정점·거리를 가져올 `announced` 기관 키 | SK-H1 |
| `dim` | 필수 | 장면별 초점(층 밝기 키) | — |
| `notes` | 필수 | `source_lines[]{t0, t1, text}`·`end_title`·`end_note`·`end_sec` | SK-H5 |
| `globe` | 선택 | 3D 전환편 — `texture_project`·`center`(= 마지막 숏 중심)·키프레임·`labels`·`panel`·`hud_notes` | SK-C1(3D)·H6 |

화면 숫자는 자리표시만 씁니다. `{기관.키}`·`{track.distance_km}`·`{sensor.range_km}`·`{profile.ref_km}`·`{const.earth_radius_km}` 를 `sketch/missile/numbers.py` 포맷터가 채웁니다.

### 2.3 미사일 사실 표기 규약(옛 CONVENTIONS §2)

| 항목 | 규약 |
|---|---|
| 발사 지점 | 발표 표현 그대로("평양 순안 일대"). 발사 기호(삼각형)와 시각 |
| 착탄 지점 | 점이 아니라 **불확실성 영역**(발표가 "약 ○km" 면 반경 원, SK-H2). 발표 기준점까지 거리선을 함께 |
| 비행 거리 | **발표값만** 화면에(SK-H1). 근사 좌표로 계산한 거리를 보이지 않는다(980km 대 발표 1,000km 사고) |
| 두 기관 수치 | 합참·일본 방위성을 **나란히 같은 무게**로(고도 단면 패널) |
| 궤적 | 2D 지도에는 지상 투영(대원)만. 고도는 단면 패널 또는 3D. 곡선 모양은 "개념", 정점 고도는 발표값 |
| 미사일 이미지 | 권리가 분명한 도해 우선. 방송 화면 캡처는 라이선스가 의심되면 쓰지 않음. 없으면 카드 생략 |

### 2.4 탐지 자산 규약(옛 CONVENTIONS §3)

| 경우 | 표현 |
|---|---|
| 위치 공개(성주·샤리키·교가미사키) | 기준점 + 부채꼴 테두리 선명. 거리 = 공개 사양 |
| 위치 비공개(그린파인) | **기준점을 찍지 않음**. 여러 겹 흐림 + `tag`("위치 비공개 · 범위는 개념도") 필수(SK-H3) |
| 이동 자산(이지스함) | `kind: ship`, `tag`("함정 위치는 예시 · 탐지 거리 비공개") 필수, `range_km: null`(SK-H3) |
| 3D 방위·고각 | 공개 정밀 사양 없음 → 라벨에 "(개념)" |
| 가시 판정 | "탐지 시각" 은 쓰지 않는다(지어낸 정밀도). **레이더 수평선 최소 고도** = R(1/cos(d/R) − 1) 만(SK-H6, D136) |

### 2.5 해양 경계 규약(옛 CONVENTIONS §4)

| 경우 | 표현 |
|---|---|
| 확정·단독 EEZ | 나라 색 옅은 채움 + **바다 쪽 경계만** 점선 |
| 중첩 주장(독도·쿠릴 등) | **청구국 두 색이 번갈아 드는 사선**(SK-H4) — 한쪽 색으로 칠하지 않는다 |
| 공동 관리(한일 공동개발구역) | 합의 색 점무늬(`kind: joint`) |
| 서해 남북 | Marine Regions 남북 계산선은 **쓰지 않는다**. NLL(금색 실선)과 북한 1999 해상군사분계선(붉은 점선) 사이를 남북 두 색 빗금. 북한선 3점 이후는 "방향 미발표" 점선·태그 |
| approx 층 | NLL 처럼 개략 재구성한 층은 `approx: true` → 설명되는 동안 출처 줄과 엔딩 자료에 `checks.approx_word`(SK-H5) |
| 동해 남북 | 아직 계산선 그대로 — §7 과제 |

### 2.6 카메라 규약(옛 CONVENTIONS §5)

- 숏 전환 이동은 **앞 숏이 끝난 상태(푸시인 포함)에서 시작**합니다. 원래 값에서 다시 시작하면 첫 프레임 줌이 튑니다(멈칫 사고, SK-C1 2차 차분이 잡음).
- 큰 줌(4배 안팎) 이동은 `camera.move_min_sec` 이상 둡니다(SK-C1 이 너무 빠른 이동을 잡음).
- 2D → 3D: 접점 기준 반지름 kR 구로 k 를 줄여 평면을 지구본으로 휩니다. 궤적은 실제 축척입니다.

### 2.6.1 지구본 모양 — 석고 부조(UF-925·D939)

사용자 레퍼런스(`docs/handoff/reports/user_ref_globe_2026-12-05_a·b.jpg`) 기준입니다. 수치는 전부 `rules sketch.globe.look` 에 있습니다.

- **모양**: 따뜻한 회분홍 육지가 청록 바다 위에 살짝 떠 있는 판처럼 보입니다 — 오른쪽 아래 바다에 짙은 해안 그림자, 해 쪽(왼쪽 위) 가장자리에 밝은 모서리 빛.
  지형 음영은 은은하게, 바다는 얕을수록 밝은 청록. 구는 부드러운 확산 조명, 가장자리는 짙은 청록으로 가라앉고 바깥에 옅은 대기 빛.
  배경은 깊은 청록 세로 그라데이션 + 작은 별(월드 방향 — 카메라가 돌면 따라 움직임). **비네팅 없음**(반지름 방향 감쇠를 넣지 않는다, C0).
- **원시 층 굽기**: `python -m sketch.missile.globe_tex projects/<pid> [--res <프로파일>]` — spec `globe.texture_project` 의 전 지구 티어(k = 1)와
  프로젝트 티어(출력 프로파일 k)를 `<폴더>/assets[/res_<프로파일>]/globe_look/<티어>.npz` 로 굽습니다. 층 = 육지 마스크·육지 고도·바다 수심·육지/해저 hillshade
  (계산식은 `geo.prep_tiers.build_tier` 앞부분과 같음). 색·그림자·양각은 렌더 때 화면 공간에서 만들므로 그림자 굵기가 카메라 거리와 무관하게 같고 티어 경계에 이음이 없습니다.
  층이 없으면 3D 편은 `FileNotFoundError` 로 멈춥니다(옛 티어 PNG 로 대신 그리지 않는다, P6).
- **`look` 키**: `sun`(해 방위·고도) · `exaggeration`(지형 과장 [먼, 가까운 티어]) · `relief_blur_px`(hillshade 앞 고도 흐림, 티어 화소) · `sea_stops`·`land_stops`(수심·고도 → 색)
  · `land_shade`·`sea_shade`(hillshade 배율) · `land_soften_px`(화면 육지 마스크 흐림 — 해안선 계단 줄이기) · `coast_shadow`(해안 그림자 옮김·흐림·색·알파)
  · `bevel`(모서리 빛·그늘) · `sphere`(확산 조명) · `limb`(가장자리 가라앉음) · `rim`(안쪽 테두리 빛) · `atmos`(대기 빛) · `space`(배경 그라데이션)
  · `stars` · `marker`(발사점·착탄점 빛나는 점, provenance `globe_marker`) · `label_halo`(글자 테두리 — 짙은 청록) · `panel_rgba`(수평선 패널 청록 유리, `panel_radius: 0` 직각).
  화면 공간 px 는 `px_ref_height` 기준 장치 px 입니다.

### 2.7 전황(`sketch/campaign/spec.py CampaignSpec`)

| 필드 | 필수 | 내용 | 검사 |
|---|---|---|---|
| `nations{코드}` | 필수 | `{color, label, light_name}` | — |
| `units[]` | 선택 | `{nation, echelon, arm, name, lon, lat, t, fade[]}` — echelon ∈ XXXX/XXX/XX, arm ∈ inf/arm/cav | SK-G3 |
| `fronts` | 필수 | `file`(fronts.json)·`reference{file, rights}`·`source`·`style_map[]`·`graticule`·`layers[]`·`city_check[]` | SK-G1·R1·SPEC |
| `pockets[]` | 선택 | `{name, build[], show}` — 레시피 단계 = `piece`("층:편:번호") 또는 `points`, `lon_min`·`lon_min_of`·`start_near`·`reverse` | SK-G2 |
| `arrows` | 선택 | `{color, dim, label_end, items[]}` | — |
| `places_t`·`places[]` | 선택 | 당시 지명 `{name, now?, lon, lat}` | SK-G1(도시 검산) |
| `rivers_label[]` | 선택 | 강 이름 | — |
| `dates[]` | 필수 | 날짜 배지 `{t, text}` | — |
| `tags[]`·`pincer`·`legend` | 선택 | 국면 태그·집게·범례 | SK-H1·C2 |
| `notes` | 필수 | `source_lines[]`(전 구간 '개략')·`end_*` | SK-H5 |

전황 규약입니다.
- 현대 국경·행정구역선·현대 지명은 그리지 않습니다(`geo.yaml admin1: []`, 지명은 spec `places` 의 당시 이름).
- 전선·부대 위치는 전부 개략입니다. 화면이 열린 뒤부터 엔딩 직전까지 '개략' 출처 줄이 이어져야 합니다(SK-H5).
- 병력 등 수치는 화면 문구에 쓰지 않고 엔딩 자료에 범위로만 둡니다(SK-H1).

### 2.8 지구본 지역도(`sketch/globe/spec.py GlobeSpec`, v7.4.0 UF-926·UF-927)

석고 부조 지구본(§2.6.1) 위에서 정지 구도 사이를 "살짝 물러났다가 다가가는" 카메라로 잇고, 두 나라를 한 구도에 담습니다.
`python -m sketch.missile.globe_tex projects/<pid> --res final`(전 지구 `world` 티어 + 상세 티어 굽기) → `python -m sketch.globe projects/<pid> --res final`.
산출 = `out/sketch_globe_regions.mp4`·`_sheet.jpg`·`sketch_provenance.json`. 화면 수치 = `rules sketch.globe`(`travel`·`two_shot`·`tone`·`focus`·`party_border`·`party_label`·`point_label`·`arc`·`res_ratio`, `look.sink`), 검사 임계 = `sketch.checks.globe_*`.

| 필드 | 필수 | 내용 | 검사 |
|---|---|---|---|
| `kind` | 필수 | `globe` | SK-SPEC |
| `world.texture_project` | 필수 | 전 지구 지형 티어의 geo.prep 프로젝트(프로젝트 기준 상대 경로). 위도 ±`tex_lat_clip` 까지 굽는다 | SK-T3 |
| `parties[]` | 선택 | `{id, iso, name, anchor, fit[]}` — 마스크·테두리 = Natural Earth admin0(ISO_A3 또는 ADM0_A3), 이름은 anchor 자리, fit = 구도에 꼭 들어올 점 | SK-T2·H1 |
| `stops[]` | 필수 ≥ 1 | `{id, t0, t1, whole?, center?, k?, d?, parties[], fit[], focus[{t, party}]}` — 첫 구도 t0 = 0, 겹치지 않음, 사이 이동 ≥ `travel.move_min_sec`, 마지막 구도는 엔딩 카드 전에 끝남 | SK-SPEC·T1·T2·C3 |
| `points[]` | 선택 | `{id, lon, lat, label, side(r/l), t0, t1?}` — 빛나는 점(`look.marker`) + 이름 | SK-H1 |
| `arcs[]` | 선택 | `{from, to, t0, t1, end?, label}` — 대권을 따라 자라는 선. 라벨 숫자는 `{arc.km}`(gc_dist 계산값, `arc.round_km` 반올림)만 | SK-H1 |
| `notes` | 필수 | `{end_title, end_note, end_sec}` — 엔딩 자료 카드(2D 스케치와 같은 모양) | SK-E1 |
| `sheet_times[]` | 필수 ≥ 1 | 컨택트 시트 시각 | SK-SPEC |

**카메라**: 궤도 카메라 = 아래점(lon, lat) + 거리 D(구 중심 → 카메라 ÷ 구 반지름 kR) + 곡률 k. 화면 위 = 북, 구 중심을 정면으로 봅니다(기울임 없음, 화각 `travel.fov_deg`).
D 를 kR 단위로 재므로 구의 겉보기 반지름 = f ÷ √(D² − 1) 은 k 와 무관합니다. 전 지구 구도(`whole`)는 구 반지름 = 화면 높이 × `travel.whole_radius_frac`.

**이동(물러났다 다가가기, `sketch/globe/travel.py`)**: 구도 A 끝 → B 시작을 u ∈ [0, 1], S(u) = 6u⁵ − 15u⁴ + 10u³ 로 잇습니다.
중심 = 두 아래점의 대권 보간(S(u)), 고도 z = ln(D − 1) 은 정점 zM = min(max(zA, zB) + P, ln(d_max − 1))
(P = min(pull_max, pull_min + pull_per_deg·Δσ°), zM ≥ max(zA, zB) + pull_min/2)까지 S 로 올랐다가 S 로 내려옵니다. 정점 시각 um = clamp(la/(la + lb), um_range), la = |zM − zA|^γ.
언제나 먼저 물러나고(지구본이 작아짐), 멀리 갈수록 더 물러나며, 양 끝 속도·가속도가 0 입니다.
k 는 물러나는 동안 1(실제 지구본)로 돌아가고 다가가는 동안 도착 구도의 k 로 펴집니다 — 물러난 정점에서는 언제나 k = 1 입니다. 펴진 구를 멀리서 보면 한 바퀴 넘겨 감은 대륙 복제가 보이므로,
정점 양쪽에서 k = 1 로 머무는 몫 lag 를 0 부터 `travel.k_lag_step` 씩 올려 이동 모든 프레임이 SK-T4 를 지키는 첫 값을 씁니다(시연: 일본·중국 → 중국·미국 0.45, 중국·미국 → 미국 0.35).
그래서 k 는 이동의 짧은 몫에서만 바뀌어 `checks.globe_max_dk`·`globe_max_d2k` 가 다른 차분보다 넉넉합니다. 정지 구도 안에서는 z 를 `travel.hold_push` 만큼 S 로 줄이는 느린 다가감이 있습니다(멈춘 화면 금지, C0.0 §4).

**구도 맞춤과 "펴진 지구본"(UF-927)**: 중심 = spec `center` 또는 fit 점 단위 벡터 평균. 중심에서 fit 점 최대 각거리 σmax ≤ `two_shot.sigma_keep_deg` 면 k = 1(실제 지구본),
넘으면 k = min(`two_shot.k_max`, σmax ÷ sigma_keep_deg). D = 모든 fit 점이 안전 영역(`two_shot.safe_box` — 위 날짜 자리·아래 자막 자리를 뺀 상자) 안이고 구에 가리지 않는 가장 작은 값(이분법, 초점 기울임 중심까지 포함).
**펴진 지구본 = 동서로 펴기(원통식)** — 매핑 함수는 `sketch.common.geodesy.cyl_to_local`(정변환)·`cyl_from_normal`(역변환) 한 곳이고, 렌더(`render_globe(unroll="cylindrical")`)·
구도 맞춤(`Frame.local`·`project`·`fits`·`fit_d`)·SK-T2·SK-T3·SK-T4·호·테두리·점·라벨이 모두 이 함수를 씁니다. 포즈 (lon0, lat0, D, k):
Φc = lat0 ÷ k, a = cos(lat0) ÷ cos(Φc), 극축 p = (0, cos Φc, sin Φc), 기준 자오선 m = (0, −sin Φc, cos Φc), 동 e = (1, 0, 0).
정변환 Λ = wrap(λ − lon0)·a ÷ k, Φ = Φc + (φ − lat0) ÷ k, n = cos Φ·sin Λ·e + cos Φ·cos Λ·m + sin Φ·p, P = (kR + alt)·n − kR·Z. 역변환은 그 반대(φ_raw = lat0 + (Φ − Φc)·k).
k = 1 이면 실제 지구본과 같고(일본·중국·미국 본토 구도는 화소가 같다), 접점에서 등각이며, 같은 경도는 같은 Λ 라 북이 어디서나 큰 구의 북쪽입니다 — **나라가 돌아가지 않습니다.**
중심에서 멀수록 동서로 늘어납니다. 대권 호는 정변환 점으로 그려 북쪽으로 휜 곡선이 됩니다(정상).
**방위식(접점 기준 거리·방위 보존)은 버렸습니다**: 중심에서 먼 나라의 자오선이 기울어 나라가 돕니다(중국·미국 투샷에서 중국이 약 60° 돌아 불합격, 중심을 어디 두어도 같다).
`render_globe` 의 기본값(`unroll="azimuthal"`)은 미사일 장면용으로 남아 있고 화소가 예전과 같습니다. 등록부(`UNROLLS`)에 없는 값은 오류입니다.
유효 범위: 큰 구 |Λ| ≤ 180·a ÷ k(그 밖 = 한 바퀴 넘겨 감은 복제), |φ_raw| ≤ 90(그 밖 = 극 너머). 화면 안에서 이를 넘으면 SK-T4 hard 입니다.
`two_shot.k_max` = 2.0 — k 가 2 를 넘으면 유효 범위가 가장자리 각보다 좁아져 대륙이 두 번 보이고 지구본의 둥근 가장자리도 사라집니다.
k > 1 이면 **중심 위도가 두 나라의 세로 위치를 정합니다(낮출수록 위로)**. 시연 중국·미국 = 중심 (−175°, 24°), k = 2.0, D ≈ 3.84~4.02 — 두 나라 anchor 가 화면 높이 33~39%, 좌우에 지구본 가장자리가 보입니다.

**강조(카메라는 거의 두고 강조만 옮긴다)**: 육지 바탕색을 `render_globe(tone=…)` 훅으로 `look.sink` 색 쪽으로 섞습니다(음영·양각 앞) — 초점 나라 `tone.focus`(0, 석고색 그대로)·다른 당사국 `tone.party`·그 밖 육지 `tone.other`.
초점이 없으면 당사국 모두 0, 당사국이 없는 구도는 섞지 않습니다. 구도 진입·이탈·초점 이동은 `focus.sec` 동안 부드럽게 바뀌고, 초점이 바뀌면 중심이 초점 나라 anchor 쪽으로 `focus.lean` 만큼 기웁니다.
나라 마스크 = **Natural Earth admin0 그대로**(대만은 NE 에서 별도 항목이라 중국 마스크에 들지 않습니다). 마스크는 나라 상자만 경위도 격자에 그리고(해상도 = 그 나라를 쓰는 구도의 화면 px/° × `tone.mask_ppd_factor`) 쌍선형 표본 + 가중 격자를 화면에서 `look.sink.soften_px` 로 흐려 가장자리 계단이 없습니다.
당사국 테두리는 가는 선 하나(`party_border`). 이름·도시·거리는 바탕 없는 글씨 — 글자 상자 아래 지구본 휘도 ≥ `party_label.ink_split` 면 짙은 청록 잉크, 아니면 따뜻한 흰색, 후광은 옅게. 초점 나라 이름은 또렷하게, 다른 당사국은 `party_label.other_alpha`. 강조색(주황)은 쓰지 않습니다.

**지형 해상도**: 정지 구도 화면 중심 px/° = 중심 위아래 `two_shot.res_probe_deg` 자오선 구간을 렌더 매핑으로 투영해 잰 값(접점 등각이라 f·π ÷ (180·(D − 1)·k) 와 같다). 그 중심을 덮는 가장 세밀한 티어의 실효 ppd(티어 ppd ÷ cos 위도 — 메르카토르 티어는 높은 위도에서 경위도 1° 당 화소가 늘어난다)가
px/° × `res_ratio` 보다 작으면 SK-T3 hard 입니다(흐린 지형을 조용히 내보내지 않는다, P6). 상세 티어 가장자리는 `tone.feather_deg` 폭으로 아래 티어와 섞습니다(티어 경계 이음).

**지형 층 수정(v7.4.0, 미사일 장면과 공용 `GlobeLayer`)**: 전 지구 티어(경도 360° 를 다 덮는 티어)는 경도를 주기로 표본합니다(좌우 끝 열을 이어 붙여 보간 — 180° 세로 점선 없음).
위도 범위 밖 극지는 끝 행 값을 `tex_pole_blend_deg` 폭에 걸쳐 끝 행 평균으로 섞어 채웁니다(북극 = 바다, 남극 = 육지 — 밋밋한 원판·부채살 없음). 전 지구가 아닌 티어는 옛 동작(가장자리 제외, 밖 = 표본 없음) 그대로입니다.
지구본 지역도는 자기 전 지구 티어(±84.9°)를 가집니다. 미사일 스케치의 전 지구 티어(`projects/d1_missile_sketch/globe_tex`, ±79°)는 바꾸지 않습니다.

## 3. 검사표

`--check` 는 렌더 없이 spec 단계까지 돌립니다. 종료 코드 1 = hard 위반이고, hard 위반이면 렌더하지 않습니다(P6). 등급의 정본은 `sketch/common/checks.py CHECK_IDS` 입니다.

| ID | 판정 | 등급 | 규칙 키 | 종류 |
|---|---|---|---|---|
| SK-H1 | 화면 숫자는 포맷터만(지구본 지역도 = 호 거리 `{arc.km}` 계산값만, 나라·도시 이름에 숫자 없음). 자유 문구 단위 숫자가 발표값 표 밖이면 위반(전황 = 단위 숫자 전부 금지). 미사일 시계 `track.flight_sec` = announced sec 값(없으면 min × 60, D-0149) — 발표값의 진위는 출처 책임(사람) | hard | `numbers.units`(check) | 둘 다 |
| SK-H2 | `track.approx` → `uncertainty_km` > 0, 착탄 영역을 그림 | hard | — | 미사일 |
| SK-H3 | 비공개 레이더 tag·이동 자산 tag·범위 없음, 기준점은 위치 공개 자산만 | hard | — | 미사일 |
| SK-H4 | 중첩 수역 청구국 색 ≥ 2 | hard | — | 미사일 |
| SK-H5 | approx 층이 보이는 동안 '개략' 출처 줄, 엔딩 자료에 '개략' | hard | `checks.approx_word`·`checks.approx_note_end_gap_sec` | 둘 다 |
| SK-H6 | 수평선 패널 주석 필수 + 패널 값 = 기하 계산 ± 허용 폭 | hard | `checks.horizon_tol_km` | 미사일 3D |
| SK-C1 | 카메라 연속(1차·2차 차분, 3D 는 기준점 궤적·Δ ln f) | hard | `checks.max_dlogw_per_frame`·`checks.max_d2logw_per_frame` | 둘 다 |
| SK-C2 | 라벨 예약 상자 겹침 | warning | `checks.label_overlap_px` | 둘 다 |
| SK-R1 | 미디어·참고 데이터 권리 기록 + 허용 라이선스(지구본 지역도 = 나라 마스크 자료 Natural Earth admin0, `projects/<pid>/RIGHTS.json`) | hard | `rights.allowed_licenses` | 둘 다 |
| SK-G1 | 참고 작전도 정합 잔차 + 도시 검산 | hard | `checks.georef_residual_deg`·`checks.georef_city_deg` | 전황 |
| SK-G2 | 포위망 다각형 유효(미세 조각은 warning) | hard / warning | `checks.pocket_sliver_ratio` | 전황 |
| SK-G3 | 제대·병종 값 | hard | — | 전황 |
| SK-E1 | 엔딩 자료 줄 수: `y0` + 줄 수·`dy` 가 맺음 줄(end_note) 기준선을 넘으면 겹침. 줄 폭 > 화면 폭 − 2·`x` 면 넘침 | hard | `text.end_line`·`text.end_note`(전황 `campaign.end`) | 둘 다 |
| SK-C3 | 지구본 지역도 카메라: 프레임별 ln(D − 1)·중심 각이동·k 의 1·2차 차분, 이동 첫·끝 프레임 변화(양 끝 속도 0) | hard | `checks.globe_max_dz`·`globe_max_d2z`·`globe_max_dang_deg`·`globe_max_d2ang_deg`·`globe_max_dk`·`globe_max_d2k`·`globe_rest_eps` | 지구본 지역도 |
| SK-T1 | 모든 이동이 물러났다 다가감: 정점 D > max(DA, DB), 정점까지 단조 증가·그 뒤 단조 감소, 정점 구 겉보기 반지름 ≤ 출발 × (1 − 최소 축소) | hard | `checks.globe_min_shrink` | 지구본 지역도 |
| SK-T2 | 정지 구도 내내(다가감·초점 기울임 포함) fit 점이 안전 영역 안·구에 가리지 않음, 초점 전환이 구도 안에서 끝남, 구도 맞춤 실패 | hard | `two_shot.safe_box`·`focus.sec` | 지구본 지역도 |
| SK-T3 | 정지 구도 화면 중심 지형 해상도(실효 티어 ppd ≥ px/° × 비율) | hard | `globe.res_ratio` | 지구본 지역도 |
| SK-T4 | 동서로 펴기 감김·극 너머: 모든 프레임(이동 정점 포함) 화면 안 큰 구 \|Λ\| ≤ 180·a ÷ k − 여유(극 안쪽 점, k > 1), 정지 구도 \|φ_raw\| ≤ 90. 표본 = 성긴 격자 광선 + 구 윤곽. 문구에 조치(k 를 낮추거나 D 를 줄이라) | hard | `two_shot.wrap_margin_deg`·`wrap_grid`·`limb_n` | 지구본 지역도 |
| SK-SPEC | 그 밖 스키마·참조 오류 | hard | — | 둘 다 |

2D→3D 이음새는 검사가 아니라 회귀 테스트입니다(`checks.seam_px`, D137).

## 4. 데이터 출처 · 권리

| 자료 | 출처 | 라이선스 | 기록 위치 |
|---|---|---|---|
| EEZ 경계 | Marine Regions(VLIZ) WFS — spec `eez.prep.wfs_url` | CC BY 4.0 | spec `eez.prep.license`, provenance `data_files` |
| 미사일 도해 | Wikimedia Commons(`tools/commons_fetch.py` — UA·요청 간격 `config.yaml commons`) | `rights.allowed_licenses` 안 | `projects/<pid>/media/RIGHTS.json` |
| 참고 작전도 | Wikimedia Commons SVG(경위도 눈금이 있는 것) | 같음 | `projects/<pid>/RIGHTS.json`(D139) |
| 발사 사실 | 합참·일본 방위성 발표(보도 인용 시 매체·날짜) | 사실 — 인용 출처 표기 | spec `sources[]` |
| 레이더 사양 | 공개 사양·보도(GlobalSecurity, CSIS Missile Threat 등) | 같음 | spec `sources[]` + "사용자 확정 대기" 주석 |
| 지형 | 엔진 `geo.prep`(Natural Earth 등, `data/geo`) | 엔진 규칙 | 엔진 |
| 나라 마스크·테두리(지구본 지역도) | Natural Earth admin0 countries(`data/geo/ne`) | Public domain | `projects/<pid>/RIGHTS.json`, provenance `data_files` |

`RIGHTS.json` 형식입니다.

```json
{"schema_version": 1,
 "files": {"<파일 이름>": {"source_url": "…", "author": "…", "license": "CC BY-SA 4.0",
                           "rights_status": "cleared_with_attribution", "fetched": "YYYY-MM-DD", "use": "…"}},
 "references_not_stored": {"<대조만 한 자료>": {"source_url": "…", "author": "…", "license": "…", "use": "…"}}}
```

보도 출처 형식: `"<항목>: <기관> YYYY.MM.DD 발표(<매체> 보도)"`. 서로 다른 기관 값은 한 줄에 나란히 씁니다.

## 5. 재현 명령

글꼴은 `fonts-noto-cjk` 와 `python tools/fetch_data.py fonts` 로 준비합니다. 지형 원자료는 `data/geo` 입니다.

```bash
# 미사일 2022.11.18 화성-17형
python -m geo.prep projects/d1_missile_sketch && python -m geo.prep projects/d1_missile_sketch --res 720p
python -m geo.prep projects/d1_missile_sketch/globe_tex
python -m sketch.missile.globe_tex projects/d1_missile_sketch --res 720p   # 지구본 원시 층(UF-925) — 480p 정지 화면이면 --res 없이도
curl -o /tmp/eez.json "<spec eez.prep.wfs_url>"            # eez.json 을 다시 만들 때만
python -m sketch.missile.prep_eez /tmp/eez.json projects/d1_missile_sketch
python -m sketch.missile projects/d1_missile_sketch --check
python -m sketch.missile projects/d1_missile_sketch --res final
python -m sketch.missile projects/d1_missile_sketch --globe --res final

# 전황 1942.11 천왕성 작전
python -m geo.prep projects/uranus_sketch && python -m geo.prep projects/uranus_sketch --res 720p
python -m sketch.campaign.prep_georef projects/uranus_sketch    # fronts.json(이미 커밋됨 — 다시 만들 때만)
python -m sketch.campaign projects/uranus_sketch --check
python -m sketch.campaign projects/uranus_sketch --res final

# 지구본 지역도 시연(v7.4.0, UF-926·UF-927) — 일본·중국 / 중국·미국 / 미국 본토
python -m sketch.missile.globe_tex projects/globe_regions_sketch --res final   # 전 지구 world(±84.9°) + 상세 EA·NA 원시 층(geo.prep 이 타일·NE 를 받는다)
python -m sketch.globe projects/globe_regions_sketch --check --res final       # 구도 맞춤·이동·해상도 검사(실측 최대값을 함께 출력)
python -m sketch.globe projects/globe_regions_sketch --res final
```

검토본 대조 기록은 `docs/handoff/reports/phaseS1~S4/run_log.md` 에 있습니다.

## 6. 사용자 확정 목록(사용자 결정 D150, 2026-10-10)

확정 주체는 **사용자**입니다. 확정된 항목은 spec 주석을 "사용자 확정(D150)" 으로 둡니다. 남은 대기 항목만 "사용자 확정 대기" 주석을 씁니다.

| 항목 | 값(spec) | 확정 | 나온 곳 |
|---|---|---|---|
| 독도 문구 | "독도 주변 수역 · 일본이 영유권 주장 · 대한민국 실효 지배" | **확정** — "독도" 로 표현(다른 명칭 금지) | S1 |
| NLL 표현 | 개략선 + NLL ~ 북한 1999 선 사이 남북 두 색 빗금 | **확정**(빗금 문법). 공식 좌표 교체는 본편 전 과제(§7), 그때까지 "개략" 표기 유지 | S1 |
| 레이더 사양 값 | 사드 종말 모드 약 600km, 그린파인 블록-C 약 800km, 전진배치 1,000km | **확정** — 값 유지 + 화면 하단 주석 "탐지 거리 표현은 공개 자료를 토대로 한 추정값" | S1 |
| 착탄 반경 | `track.uncertainty_km` 25 | **확정** | S1 |
| 3D 레이더 방위·고각 | 방위 폭 120°, 고각 0~60° | **확정** — 볼륨으로 보이게(현재 렌더 유지) | S2 |
| 성주·교가미사키 라벨 밀착 | 2D t ≈ 26 | **확정** — 그대로 | S2 |
| 2D→3D 궤적선 이중 겹침 | 교차 전환 중 ≈ 12px | 본편 등록(트랙 G)에서 투영 혼합으로 해결 | S2 |
| 전황 진격 화살표 | 성장 애니메이션 | **해결(S5)** — 호 길이 보간으로 프레임마다 이어 자람 | S5 |
| 포위망 미세 조각 | (44.669, 48.918) 레시피 맞물림 | 대기(D140 warning, 본편 등록 때 레시피 다듬기) | S3 |
| 집게 예약 상자 | 태그가 사라진 뒤에도 예약(SK-C2 warning) | 그대로(원본 동작). 집게 = 남북 두 갈래 진격이 만나는 순간을 찍는 점·태그(D-0154 §4) | S3 |

### 7.x 전쟁사 스케치 `sketch/war`(v7.4.0 전쟁사 W3·W4, back_and_forth D-0600)

- `python -m sketch.war projects/<pid>` — spec `kind: war`(`sketch/war/spec.py`). 작전 지도와 전술 무대가 같은 좌표계(숏 w 로 확대), 시대 부호 세트 부대 키프레임,
  EraDate 뱃지, Pleiades 고대 지명(`tools/fetch_ancient_geo.py`), 지명 유래, 증거 카드(작품·사진·기록 — `media.json` MediaAsset, 당대/후대 라벨·미술사 한 문장), 사료 인용.
- 검사 추가: SK-W1 부호 세트(hard)·SK-W2 작품 라벨(hard)·SK-W3 증거 층(warning — 본편은 hard)·SK-W4 지명 자료(hard). 화면 수치 = `rules sketch.war`.
- 사례: `projects/cannae_sketch`(기원전 216)·`projects/inchon_sketch`(1950.9). 절차 = `.claude/skills/campaign-front-map/SKILL.md` ⑧.
- v2(D-0605, UF-252): 고대 세트 = 병종 분류(`heavy_inf`·`light_inf`·`heavy_cav`·`light_cav`·`skirmisher`·`elephant`). 지도 모양·병종 픽토그램은
  `rules war_history.symbol_sets` shapes·glyphs, 그림은 `engine/glyphs/arms.py`(코드 벡터, 갤러리 `tools/element_gallery.py --arms`).
  입체감 = 단면·바닥 그림자·위 모서리 선(`symbol_sets.depth`), 대열 격자 = 고정 간격(`rank_grid`, 병력 비례 아님). 3D(`sketch.war.terrain3d`)는 같은 윤곽의 박스·대열 기둥·병종 빌보드.

## 7. 남은 과제 = 본편 등록 후보

스케치는 본편이 아닙니다. 본편 요소로 등록하려면 엔진 레지스트리(`rules registries`)·스키마·렌더러·프리뷰 예제를 동시에 고쳐야 합니다(C7, P10).

| 후보 | 등록 시 필요한 설계 결정 |
|---|---|
| 이벤트 `arc`(탄도 궤적·고도 단면) | 원고 문장 앵커와 비행 진행률의 연결 방식, 두 기관 값 표기 위치 |
| 이벤트 `occupied`(EEZ·중첩·공동 수역 채움) | 사선·점무늬 문법을 엔진 채움 규칙에 넣을지, 나라 색 토큰 |
| 이벤트 `arrow`(전황 진격 화살표) | 성장 타이밍을 문장 앵커에 묶는 법, 라벨 위치 규칙 |
| 무대 `globe`(3D 지구본) | 엔진 무대 레지스트리 편입, 텍스처 준비를 `geo.prep` 표준 산출로 |
| 접점 kR 투영 혼합 | 메르카토르 ↔ 방위 등거리 혼합식 — 이음새(D137) 근본 해결 |
| 포위망 레시피 다듬기 | 도시 점과 북쪽 전선 맞물림 처리(미세 조각 0), 레시피 문법 고정 |
| 집게 예약 상자 | 예약을 태그 알파에 맞출지 — 지명 배치 변화 수용 여부 |
| 2D→3D 이음새 | 위 투영 혼합과 같은 결정 |
| 근접 숏 추가 | 실제 축척 옆 시점에서 레이더 볼륨이 작아 보임 — 근접 숏 카메라 규칙 |
| 동해 남북 경계 | 서해와 같은 두 주장선 방식으로 정리할지 |
| NLL 공식 좌표 | 개략 재구성을 국방부 자료·해도 좌표로 바꿀 때 출처·권리와 서해 빗금 재계산(D150 #2 — 표현은 확정, 좌표만 본편 전) |
| `launch` 라벨 위치 필드(`label_at`/`side`) | 발사 라벨이 배경 도시 이름("평양직할시")과 겹칠 때 옮길 수단 — 라벨만 옮기고 기호는 좌표에 둘지, 배경 도시 라벨을 숨길지(콜드 테스트 2·3회차·Fable 회차 공통) |
| SK-C2 메시지에 겹친 두 상자 이름 | 예약 상자에 주인(라벨 종류·이름)을 달아 warning 이 "무엇과 무엇" 을 말하게 할지 — 상자 자료형 변경(D-0150 발견 2) |
| 3D `{sensor.range_plain}` '약' 없음 | 3D 라벨이 2D 의 '약 ○km' 와 달리 '약' 을 뺀 검토본 표기 — 통일할지(검토본 값 변경이라 사용자 확인) |
| 미발표 수치 사건 표현(시계 없는 HUD · 방향만 있는 궤적 · '착탄 위치 미발표' 영역 · 고도 단면/3D 생략) | 어느 요소를 빼고 무엇을 남길지는 사용자 검토 전 새 화면 문법(D-0149, 사례 2023-04-13 화성-18형 — `reports/phaseS4/cold_r1/`) |

### 7.1 등록 완료 (본편 요소로 승격)

| 후보 | 버전 | 결과 |
|---|---|---|
| `movers`(평면 비행체) | v7.3.0 | 이벤트 `flight` 로 등록(D-0206 — 출발 발광·점선 꼬리선·아이콘 3종·착탄 링·원형 위성 인셋). `event_types_planned` 에서 `movers` 제거. `arc` 는 남김 |
