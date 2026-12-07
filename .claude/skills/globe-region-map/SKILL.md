---
name: globe-region-map
description: 석고 부조 지구본 위에서 지역을 오가는 사용자 검토용 화면 스케치를 만든다. 지구본이 살짝 물러났다가 다가가며 해당 지역을 보여 주고, 두 나라를 한 화면에 담는다(가까운 두 나라 = 보통 지구본, 먼 두 나라 = 동서로 편 "펴진 지구본"). spec YAML 만 써서 만든다. "지구본", "지역 보여 주기", "두 나라 한 화면", "일본과 중국", "중국과 미국", "지구본 지역도" 같은 요청에 쓴다.
---

# globe-region-map — 지구본 지역도 화면 스케치

이 스킬은 코드를 담지 않습니다. `python -m sketch.globe` 를 부르는 절차서입니다(D131).
코드·규칙 파일(`sketch/`·`rules/`·`schemas/`·`tests/`)은 고치지 않습니다. 주제마다 바꾸는 것은 `projects/<pid>/` 안의 spec·geo.yaml·권리 기록뿐입니다.
계약·검사·이동 식의 정본은 `docs/handoff/22_SKETCH_TRACK.md` §2.8·§3 입니다. 이 문서는 그 요약과 절차입니다. 예시 프로젝트는 `projects/globe_regions_sketch/` 입니다.

## ① 쓰는 때 · 안 쓰는 때

- **쓴다**: 지도를 보여 주는 장면을 지구본으로 검토받을 때(UF-926). 한 지역에서 다른 지역으로 넘어가거나, 두 나라를 한 화면에 담아야 할 때(UF-927).
- **쓰지 않는다**: 본편 영상입니다. 스케치는 엔진 레지스트리 밖입니다(D128). 본편 globe 무대로 올리는 것은 사용자 판정 뒤의 일입니다(§7 본편 등록 후보).
- **쓰지 않는다**: 두 나라의 "입장"을 화면 문장으로 쓰는 일입니다. 화면 글자는 사실만(나라·도시 이름, 계산 거리)입니다. 입장 문장은 출처가 있는 원고에서 다룹니다(GOAL G4).

## ② 준비할 사실

| 항목 | 출처 | spec 필드 | 표시 |
|---|---|---|---|
| 나라 | Natural Earth admin0(마스크·테두리 = NE 그대로, 대만은 별도 항목) | `parties[].iso`(ISO_A3 또는 ADM0_A3) | 이름은 한국어 통칭 |
| 나라 이름 자리·구도 점 | 지도에서 고른 경위도 | `parties[].anchor`·`fit[]` | anchor 는 그 나라 땅 위 |
| 도시 좌표 | Natural Earth 인구 밀집지(`data/geo/ne/ne_10m_populated_places.geojson`) | `points[]` | 이름만 |
| 두 도시 거리 | 좌표의 대권 거리 계산(gc_dist) | `arcs[].label` 의 `{arc.km}` | "약 {arc.km} km" — 손으로 숫자를 쓰지 않는다(SK-H1) |
| 날짜 | 사건 날짜(없으면 제작 연도) | `date` | 화면 모서리에는 날짜만(C0) |

`fit[]` 은 "이 구도에 꼭 들어와야 하는 점" 입니다. 나라 끝점(서·동·남·북 끝과 큰 반도·섬)을 5~8 개 고릅니다. 본토만 보이려면 본토 끝점만 넣습니다(예: 미국 본토 — 알래스카·하와이 제외).

## ③ 프로젝트 폴더 준비

1. `projects/globe_regions_sketch/` 에서 `.gitignore`·`geo.yaml`·`world/geo.yaml`·`RIGHTS.json` 을 복사합니다. 첫 줄 설명을 고칩니다.
2. `geo.yaml` 의 상세 티어(`tiers[]`)를 가까운 구도가 들어가게 고칩니다(거친 것 → 세밀한 것 순, 이름 자유). 전 지구 티어(`world/geo.yaml`)는 그대로 씁니다.
3. 원시 층을 굽습니다(렌더할 해상도마다 한 번, 타일·NE 는 geo.prep 이 받습니다):
   ```bash
   python -m sketch.missile.globe_tex projects/<pid> --res final
   ```
   `world/assets/globe_look/W.npz` 와 `assets/res_720p/globe_look/<티어>.npz` 가 생기면 됩니다. 없으면 렌더가 오류로 멈춥니다.

## ④ spec 작성 규칙

`projects/globe_regions_sketch/sketch.yaml` 을 복사해 출발합니다. 필드 계약은 `docs/handoff/22` §2.8 입니다.

- **정지 구도(`stops`)**: 첫 구도 `t0: 0`. 구도 사이 시간은 자동 이동입니다 — `rules sketch.globe.travel.move_min_sec` 이상 둡니다(짧으면 spec 오류). 문장마다 오가는 이동을 만들지 않습니다(C0).
  - 첫 구도는 보통 `whole: true` + `center`(전 지구).
  - 두 나라 구도는 `parties: [A, B]` 만 쓰면 중심·곡률·거리가 자동입니다. 가까운 두 나라는 k = 1(보통 지구본), 먼 두 나라는 k > 1(동서로 편 펴진 지구본, 최대 2)이 자동으로 나옵니다. 펴는 방식은 동서로 펴기(원통식) 하나라 먼 나라도 돌아가지 않습니다(북은 언제나 위).
  - 먼 두 나라는 `center` 를 직접 줍니다(fit 점 평균은 극 근처로 가서 쓰지 않습니다). **k > 1 이면 중심 위도가 두 나라의 세로 위치를 정합니다(낮출수록 위로).** 두 나라 사이 바다의 낮은 위도(예: 중국·미국 = 태평양 −175°, 24°)에서 시작해 두 나라가 화면 높이 30~50% 에 오도록 `--frames` 로 보며 맞춥니다. 위도를 너무 올리면 극 너머가 보여 SK-T4 가 실패합니다.
  - 초점(`focus`)은 그 구도의 당사국만, 구도 끝보다 `rules sketch.globe.focus.sec` 이상 먼저 둡니다(SK-T2).
  - `k`·`d` 는 자동 값이 맞지 않을 때만 씁니다. 쓰면 사유를 주석으로 남깁니다.
- **점·호**: 도시 이름이 호와 겹치면 `side: l` 로 반대편에 둡니다. 호 라벨은 `"약 {arc.km} km"` 처럼 자리표시만 씁니다.
- **화면 수치(px·알파·색·시간 상수)는 spec 에 쓰지 않습니다.** 모두 `rules/video_rules.yaml sketch.globe` 에 있습니다.

## ⑤ 실행

```bash
python -m sketch.globe projects/<pid> --check --res final            # 1. 검사만. "hard 0" 이어야 함 — 이동·구도·해상도 실측 최대값이 함께 나온다
python -m sketch.globe projects/<pid> --frames 9,24 --res final      # 2. 구도마다 정지 화면 — out/sketch_globe_regions_*.png 를 직접 본다
python -m sketch.globe projects/<pid> --res final                    # 3. 전편 → out/sketch_globe_regions.mp4 · _sheet.jpg · sketch_provenance.json
```

- SK-T2(fit 점이 안전 영역 밖) → `center` 를 옮기거나 fit 점을 줄입니다. SK-T4(감김·극 너머) → 중심 위도를 낮추거나 `k`·`d` 를 줄입니다. SK-T3(지형 흐림) → 메시지의 ppd 이상인 상세 티어를 `geo.yaml` 에 더하고 ③-3 을 다시 굽습니다.
- 2 단계에서 볼 것: 먼 두 나라가 똑바로 서 있는가, 좌우 가장자리에 같은 대륙이 두 번 보이지 않는가, 위 끝에 극 너머 띠가 없는가, 나라 가장자리 계단, 티어 경계 이음, 180° 세로선, 극지 원판, 글자 가독(석고 위 짙은 잉크 · 바다 위 흰 글씨), 이름 겹침.
- SK-C2(warning)는 렌더를 막지 않습니다. 겹친 시각을 전달물에 적습니다.

## ⑥ 사용자 전달물

- `out/sketch_globe_regions.mp4`(커밋하지 않음)·`_sheet.jpg`·`sketch_provenance.json`(`numbers_computed` = 호 거리 계산값뿐, `checks.hard` 빈 목록).
- 출처 목록: spec `sources[]` 그대로. 날짜 칸에 무엇을 썼는지.

## ⑦ 금지 · 한계

- 코드·규칙 파일을 고치지 않습니다. 막히면 그 지점을 보고합니다.
- 두 나라의 입장·주장을 화면 문장으로 지어내지 않습니다. 출처 없는 수치를 쓰지 않습니다.
- 펴진 지구본은 접점에서만 등각이고 중심에서 멀수록 동서로 늘어납니다. 모양·면적 비교 화면으로 쓰지 않습니다.
- 미사일 지구본 장면(`python -m sketch.missile --globe`)과는 다른 종류입니다. 그 장면의 화면 수치를 바꾸지 않습니다.
