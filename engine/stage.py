"""무대(Stage) — 월드 좌표계·배경·라벨 LOD (v4.1.0, docs/handoff/20 §2.3, back_and_forth D-0076 작업 1·2).

카메라와 `engine.projection.View` 는 무대와 무관한 월드 좌표 (x, y, w)만 안다. w = 화면 가로가 덮는 월드 폭.
연출의 앵커 좌표(지도 = 경위도)는 `stage.to_world(**anchor)` 로만 월드 좌표가 된다(D-0076 작업 3).
투영 수식(Mercator `ym`·`ymv`·`lat_of`·`to_uv`)은 **이 파일에만** 있다(tests/anti_inertia/test_stage_isolation).

무대 목록 = `rules registries.stages`. 목록에 없는 이름 = 오류, 목록에 있는데 구현이 없음 = 오류(15 P10).

`MercatorStage` 는 v3 지도 코드를 감싼 것이다 — 수식·연산 순서·그리는 순서 무변경(20 §2.3 "리팩터 후에도 v3 골든 프레임 동일").
- 월드 좌표: x = 경도, y = degrees(ln(tan(π/4 + 위도/2))). 두 축이 모두 '도'라 ppd 하나로 스케일이 정해진다(00 §5).
- 경계(bounds) = 티어 W(광역) 사각형 — 카메라 클램프.
- render_base = 지형 티어 래스터(장치 해상도) + 국경·행정구역 선, draw_labels = 해역·국가·도·도시 라벨 LOD(04 §6·§7).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Optional, Protocol, runtime_checkable

import cairo
import numpy as np
from PIL import Image

from engine.style import H_OUT, W_OUT, Output
from engine.timebase import smooth
from rules import load_rules

if TYPE_CHECKING:
    from engine.assets import Assets
    from engine.projection import View

Bounds = tuple[float, float, float, float]


class StageError(ValueError):
    """무대 레지스트리·구성 오류(15 P6·P10 — 조용히 넘기지 않는다)."""


@runtime_checkable
class Stage(Protocol):
    """무대 프로토콜(20 §2.3). `from_world` 는 월드 → 앵커 역변환 — 카메라 제안이 연출(앵커)에 되돌려 줄 값을 만든다."""

    name: str
    bounds: Bounds                                            # 월드 좌표 x0, y0, x1, y1 — 카메라 클램프

    def to_world(self, **anchor: float) -> tuple[float, float]: ...
    def from_world(self, x: float, y: float) -> dict[str, float]: ...
    def render_base(self, ctx: cairo.Context, view: "View") -> None: ...
    def draw_labels(self, ctx: cairo.Context, view: "View", reserved: list, alpha: float = 1.0, t: "float | None" = None) -> None: ...
    def lod_rules(self) -> dict[str, Any]: ...


# ------------------------------------------------------------------ Mercator 수식(v2.1.0 projection.py 에서 이동, 19 부록 D)
def ym(lat: float) -> float:
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def ymv(lat: "np.ndarray") -> "np.ndarray":
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(np.clip(lat, -85, 85)) / 2)))


def lat_of(v: float) -> float:
    """ym 의 역함수."""
    return math.degrees(2 * math.atan(math.exp(math.radians(v))) - math.pi / 2)


def split_lines(bord: dict) -> dict[str, list]:
    """국가 고리 → {"border": 두 나라 이상이 공유하는 변의 연속 구간, "coast": 나머지}(v5.18.0 D-0161 §2, 가이드 23 §14).
    공유 판정 = 꼭짓점이 같은 변(방향 무관) — Natural Earth admin0 은 국경 꼭짓점을 공유한다(거리 buffer 로 분류하지 않는다, §14).
    공유 변은 한 번만 낸다(두 나라 고리에 모두 있음). 구간 = (uv, min, max) 열린 선."""
    from collections import Counter  # noqa: PLC0415

    def key(a: np.ndarray, b: np.ndarray) -> frozenset:
        return frozenset((tuple(np.round(a, 9)), tuple(np.round(b, 9))))

    count: Counter = Counter()
    for rings in bord.values():
        count.update({key(a, b) for uv, _, _ in rings for a, b in zip(uv[:-1], uv[1:])})
    out: dict[str, list] = {"border": [], "coast": []}
    done: set = set()
    for code in sorted(bord):
        for uv, _, _ in bord[code]:
            kind = []   # 변마다 "border" | "coast" | None(이미 낸 공유 변)
            for a, b in zip(uv[:-1], uv[1:]):
                k = key(a, b)
                if count[k] < 2:
                    kind.append("coast")
                elif k in done:
                    kind.append(None)
                else:
                    done.add(k)
                    kind.append("border")
            i = 0
            while i < len(kind):
                j = i
                while j + 1 < len(kind) and kind[j + 1] == kind[i]:
                    j += 1
                if kind[i] is not None:
                    seg = uv[i:j + 2]
                    out[kind[i]].append((seg, seg.min(0), seg.max(0)))
                i = j + 1
    return out


def to_uv(rings: list) -> list:
    out = []
    for r in rings:
        uv = np.stack([r[:, 0], ymv(r[:, 1])], 1).astype(np.float64)
        out.append((uv, uv.min(0), uv.max(0)))
    return out


# 월드 폭 w 별 표시 규칙(v3 값 그대로 — 04 §6·§7). (w 초과 문턱, 값) 을 위에서부터 보고 처음 맞는 값, 없으면 마지막 값.

MERCATOR_LOD: dict[str, Any] = {
    "country_rank_max": ([(60, 2), (30, 4), (12, 6)], 9),          # 국가 라벨 rank 상한
    "city_rank_max": ([(60, 1), (25, 2), (12, 4), (5, 6)], 8),     # 도시 라벨 rank 상한(수도는 +2)
    "admin_names_below_w": 8.5,                                     # 도(道) 이름
    "borders_fine_below_w": 22,                                     # 국경 fine LOD
    "border_alpha": {"below_w": 40, "near": 0.36, "far": 0.26},
    "admin_lines_fade": {"w": 24, "span": 10, "alpha": 0.3},        # 행정구역 선 0.3·smooth((24 − w)/10)
    "tier_blend_ppd": {"from": 26, "span": 18},                     # 상세 티어 블렌딩 smooth((W_OUT/w − 26)/18)
    "tier_inside_margin": 0.05,                                     # 상세 티어는 화면이 티어 안(여백 0.05도)일 때만
    "city_labels_max": 18,
    # v7.4.0 D-0229 §2.1-2(UF-106) — 도로: w < 14° 에서 나타나 span 5° 뒤 완전(motorway 는 22° 부터). 강: 큰 강 40°, 작은 강 12° 부터 span 6°
    "roads_fade": {"w": 14, "motorway_w": 22, "span": 5},
    "rivers_fade": {"major_w": 40, "minor_w": 12, "span": 6},
    "sea_labels": "labels.yaml seas[].wmin ≤ w ≤ wmax",
}


def by_w(w: float, rule: tuple[list[tuple[float, float]], float]) -> float:
    """`MERCATOR_LOD` 계단 규칙 — `a if w > t1 else b if w > t2 else … else last` 와 같다."""
    steps, last = rule
    for th, v in steps:
        if w > th:
            return v
    return last


MERCATOR_CONFIG_KEYS = ("border_glow", "theme", "theme_reason", "map_layers", "map_layers_reason", "admin1_labels", "basemap_era")   # basemap_era = v7.4.0 전쟁사(rules geo.basemap_era)   # theme_reason = v5.18.0 D-0161 §7(direction 이 테마를 고를 때 사유). map_layers = v7.4.0 D-0231


MAP_LAYERS = ("roads", "rivers")   # v7.4.0 D-0231 — 켜고 끌 수 있는 지도 레이어(레지스트리, 그 밖 = 오류 P10)


def map_layers(config: Optional[dict]) -> tuple[str, ...]:
    """v7.4.0 D-0231 — 이 영상에 켠 지도 레이어. stage_config.mercator.map_layers(목록) 없으면 rules geo.map_layers_default.
    기본과 다르게 고르면 map_layers_reason(사유) 필수."""
    config = config or {}
    default = tuple(load_rules().geo.map_layers_default)
    if "map_layers" not in config:
        return default
    v = config["map_layers"]
    if not isinstance(v, list) or any(x not in MAP_LAYERS for x in v):
        raise StageError(f"mercator stage_config.map_layers 는 {list(MAP_LAYERS)} 의 부분 목록 — 받은 값 {v!r}")
    if tuple(v) != default and not str(config.get("map_layers_reason", "")).strip():
        raise StageError("mercator stage_config.map_layers 를 기본과 다르게 쓰면 map_layers_reason(사유)이 필요하다(D-0231)")
    return tuple(v)


def mercator_theme(config: Optional[dict]) -> str:
    """mercator stage_config 검사 + 지도 테마 이름(v5.13.0 D-0153 Q0-2). 키는 MERCATOR_CONFIG_KEYS 만(그 밖 = 오류, P10).
    theme 없음 = rules geo.themes.default. 전편 MercatorStage·콘티 막지도·engine.project(자산 테마 선택)가 같이 쓴다.
    v5.18.0(D-0161 §1): config = 장르 프로필 stage.mercator(기본 테마) 위에 direction stage_config.mercator 를 덮은 값
    (`Direction.stage_settings`) — 한 영상에 지도 설정은 하나라 숏·장면별 테마 변경은 문법상 불가."""
    config = config or {}
    bad = sorted(set(config) - set(MERCATOR_CONFIG_KEYS))
    if bad:   # v5.3.1 border_glow, v5.13.0 theme. 그 밖 = 오류
        raise StageError(f"mercator 무대 stage_config 는 {list(MERCATOR_CONFIG_KEYS)} 만 — 받은 키 {bad}")
    if not isinstance(config.get("border_glow", False), bool):
        raise StageError("mercator stage_config.border_glow 는 true|false")
    if not isinstance(config.get("theme_reason", ""), str):
        raise StageError("mercator stage_config.theme_reason 은 문자열(테마를 고른 사유)")
    map_layers(config)   # v7.4.0 D-0231 — 값 검사(없는 레이어 = 오류)
    modes = load_rules().labels.admin1_modes   # v7.4.0 D-0303 §1(UF-167) — 주 이름 표기 모드
    if "admin1_labels" in config and config["admin1_labels"] not in modes:
        raise StageError(f"mercator stage_config.admin1_labels 는 {sorted(modes)} 중 하나 — 받은 값 {config['admin1_labels']!r}")
    era = config.get("basemap_era", "modern")
    eras = load_rules().geo.basemap_era
    if eras is None or era not in ("ancient", "modern"):
        raise StageError(f"mercator stage_config.basemap_era 는 rules geo.basemap_era 의 시대 이름 — 받은 값 {era!r}")
    th = load_rules().geo.themes
    name = config.get("theme", th.default)
    if name not in th.names():
        raise StageError(f"mercator stage_config.theme 은 {th.names()} 중 하나 — 받은 값 {name!r}")
    return name


TILE_PX = 256   # v7.4.0 D-0630 §2 — 지형 타일 한 변 px(실효 원천 해상도 = 256·2^z/360 px/도)


class MercatorStage:
    """지도 무대(20 §2.1 `MercatorStage`). 앵커 = (lon, lat). assets 없이 만들면 좌표 변환만(tiers 가 있으면 경계까지) 쓴다."""

    name = "mercator"
    anchor_keys = ("lon", "lat")

    def __init__(self, assets: "Optional[Assets]" = None, *, tiers: Optional[dict] = None, out: Optional[Output] = None,
                 config: Optional[dict] = None) -> None:
        self.theme_name = mercator_theme(config)
        self.map_layers = map_layers(config)   # v7.4.0 D-0231 — 도로·강 켜기(골든 hormuz = [])
        # v7.4.0 전쟁사 — 기반 지도 시대(rules geo.basemap_era). ancient = 지형만(현대 국경·도로·강·지명 없음 — 시대 목록에 없는 층은 그리지 않는다).
        # 고대 지명은 이벤트(마커)·terrain3d forces 가 그린다. 기본 modern = 종전 그대로
        self.basemap_era = (config or {}).get("basemap_era", "modern")
        layers_era = getattr(load_rules().geo.basemap_era, self.basemap_era, None) if load_rules().geo.basemap_era else None
        self.era_layers = tuple(layers_era) if layers_era is not None else ("terrain", "borders", "places")
        if "borders" not in self.era_layers:
            self.map_layers = tuple(x for x in self.map_layers if x in self.era_layers)
        self.map_layers_reason = (config or {}).get("map_layers_reason")
        lr = load_rules().labels   # v7.4.0 D-0303 §1(UF-167) — 주 이름 표기 모드(없으면 기본 subtle = v7.3 값)
        self.admin1_mode_name = (config or {}).get("admin1_labels", lr.admin1_mode_default)
        self.admin1_mode = lr.admin1_modes.get(self.admin1_mode_name)
        self.label_plan = None   # v7.4.0 D-0311(UF-175) — engine.project 가 카메라가 정해진 뒤 채운다(engine.labels_plan.build_plan)
        from engine.style import BORDER_GLOW  # noqa: PLC0415 — style → stage 순환 회피

        self.border_glow = bool((config or {}).get("border_glow", BORDER_GLOW.default_on))   # v5.4.0 국경선 글로우 — 지도 무대 기본(rules border_glow.default_on)
        if "borders" not in self.era_layers:   # 고대 기반 지도 — 현대 국경이 없으니 국경 빛도 없다
            self.border_glow = False
        tg = load_rules().geo.themes.get(self.theme_name).map.border_glow
        if tg is not None and not tg.enabled:   # v5.18.0 D-0161 §2 — 이 테마에선 글로우를 그리지 않는다
            self.border_glow = False
        self.theme = load_rules().geo.themes.get(self.theme_name).map   # v5.13.0 D-0153 Q0-2 — 지도 선·지명 색(engine/layers/borders·labels)
        if assets is not None and getattr(assets, "geo", None) and (getattr(assets, "theme", None) or load_rules().geo.themes.default) != self.theme_name:
            raise StageError(f"지도 테마 불일치: 자산 {assets.theme} ↔ stage_config {self.theme_name} — 같은 테마 티어로 그린다")
        self.assets = assets
        self.tiers = tiers if tiers is not None else (assets.tiers if assets is not None else None)
        self.out = out
        self._bounds: Optional[Bounds] = None
        if self.tiers is not None:
            if "W" not in self.tiers:
                raise KeyError("티어 W(광역, 카메라 경계)가 없다 — geo.yaml tiers 에 name: W 를 둔다")
            tw_ = self.tiers["W"]
            self._bounds = (tw_["lon0"], ym(tw_["lat0"]), tw_["lon1"], ym(tw_["lat1"]))
        self._sea_cache: dict[str, list] = {}
        self._split: dict[str, dict[str, list]] = {}
        self.flag_codes: dict[str, float] = {}   # v7.4.0 4b — 이 프레임 국기 채움 나라(render_base 가 비운다)
        self._base_memo: Optional[tuple[tuple, Image.Image]] = None   # base_image 한 장 memo(국기 채움 지형 비침, v7.4.0 UF-900 R2)
        if assets is not None:
            geo = assets.geo
            self.bord = {lod: {k: to_uv(v) for k, v in geo[lod].items()} for lod in ("coarse", "fine")}
            self.adm = {k: [dict(name=x["name"], code=x.get("code"), xy=None if x["lx"] is None else self.to_world(lon=x["lx"], lat=x["ly"]),
                                 rings=to_uv(x["rings"])) for x in v]   # code = v7.4.0 D-0290(옛 geo.pkl = None → area 가 쓰면 StageError)
                        for k, v in geo["admin1"].items()}
            self.countries = [(k, m, None if m["lx"] is None else self.to_world(lon=m["lx"], lat=m["ly"])) for k, m in geo["meta"].items()]
            self.seas = [(s, self.to_world(lon=s.lon, lat=s.lat)) for s in assets.labels.seas]
            if "roads" not in geo or "rivers" not in geo:   # v7.4.0 D-0229 §2.1-2 — 옛 geo.pkl 로 조용히 도로·강 없이 그리지 않는다(P6)
                raise StageError("geo.pkl 에 roads·rivers 가 없다 — `python -m geo.prep <프로젝트>` 로 다시 만든다(v7.4.0)")
            self.roads = {lod: {c: to_uv(v) for c, v in geo["roads"][lod].items()} for lod in ("coarse", "fine")}
            self.rivers = {lod: {c: to_uv(v) for c, v in geo["rivers"][lod].items()} for lod in ("coarse", "fine")}
            plc = geo["places"]
            self.plc_x = np.array([p["lon"] for p in plc])
            self.plc_y = ymv(np.array([p["lat"] for p in plc]))

    # --- 좌표
    @property
    def bounds(self) -> Bounds:
        if self._bounds is None:
            raise StageError("MercatorStage: 티어가 없어 경계(bounds)를 모른다 — assets 또는 tiers 로 만든다")
        return self._bounds

    def adm_rings(self, country: str, code: str) -> list:
        """1급 행정구역 code(예 US-TX)의 월드 고리(v7.4.0 D-0290 area). 옛 geo.pkl(code 없음)·없는 나라·없는 code = StageError(P6)."""
        memo = self.__dict__.setdefault("_adm_rings", {})   # 같은 목록 객체를 돌려준다(borders._pack 캐시가 id 로 잡는다)
        if (country, code) in memo:
            return memo[(country, code)]
        lst = self.adm.get(country)
        if lst is None:
            raise StageError(f"geo.yaml admin1 에 {country!r} 가 없다 — admin1 에 넣고 `python -m geo.prep <프로젝트>` 다시")
        if any(x.get("code") is None for x in lst):
            raise StageError(f"geo.pkl admin1[{country!r}] 에 code 가 없다(옛 geo.pkl) — `python -m geo.prep <프로젝트>` 다시(v7.4.0 D-0290)")
        hit = [r for x in lst if x["code"] == code for r in x["rings"]]
        if not hit:
            raise StageError(f"admin1[{country!r}] 에 code {code!r} 가 없다")
        memo[(country, code)] = hit
        return hit

    def to_world(self, **anchor: float) -> tuple[float, float]:
        if set(anchor) != {"lon", "lat"}:
            raise StageError(f"mercator 앵커는 lon·lat: {sorted(anchor)}")
        return anchor["lon"], ym(anchor["lat"])

    def from_world(self, x: float, y: float) -> dict[str, float]:
        return {"lon": x, "lat": lat_of(y)}

    def world_box(self, lon0: float, lat0: float, lon1: float, lat1: float) -> Bounds:
        """경위도 사각형 → 월드 사각형(카메라 제안의 경계 인자 등)."""
        return (lon0, ym(lat0), lon1, ym(lat1))

    def line_split(self, lod: str) -> dict[str, list]:
        """국경(공유 변)·해안 구간(v5.18.0 D-0161 §2) — 테마에 coast 스타일이 있을 때만 쓴다. LOD 마다 한 번 계산."""
        if lod not in self._split:
            self._split[lod] = split_lines(self.bord[lod])
        return self._split[lod]

    # --- 배경
    def render_base(self, ctx: cairo.Context, view: "View") -> None:
        """지형 티어 래스터를 프레임 표면에 그대로 복사(장치 해상도, 변환 무시)하고 국경·행정구역 선을 그린다."""
        from engine.layers.borders import draw_borders  # noqa: PLC0415 — layers → stage 순환 회피

        im = self.base_image(view, self.out)
        surf = ctx.get_target()
        surf.flush()
        surf.get_data()[:] = im.tobytes("raw", "BGRX")
        surf.mark_dirty()
        self.flag_codes: dict[str, float] = {}   # v7.4.0 4b — 이 프레임 국기로 채운 나라(코드 → 알파). flag_fill 이 채우고 labels 가 읽는다(지명 = 흰 알약)
        if skin_map(self):   # v7.4.0 4b — 바다 위 월드 고정 점 격자(스튜디오 점 공간과 한 세계). 육지는 덮는다
            draw_sea_dots(ctx, self, view)
        from engine.layers.rivers import draw_rivers  # noqa: PLC0415
        from engine.layers.roads import draw_roads  # noqa: PLC0415

        if "rivers" in self.map_layers:   # v7.4.0 D-0229 §2.1-2·D-0231 — 지형 → 강 → 도로 → 국경·행정선
            draw_rivers(ctx, self, view)
        if "roads" in self.map_layers:
            draw_roads(ctx, self, view)
        if "borders" in self.era_layers:   # 고대 기반 지도(basemap_era ancient)는 현대 국경·행정선 없음
            draw_borders(ctx, self, view)

    def _inside(self, view: "View", T: dict, m: float = MERCATOR_LOD["tier_inside_margin"]) -> bool:  # noqa: N803
        return (view.x0 >= T["lon0"] + m and view.x0 + view.w <= T["lon1"] - m
                and view.y1 <= ym(T["lat1"]) - m and view.y1 - view.h >= ym(T["lat0"]) + m)

    def base_image(self, view: "View", out: Optional[Output] = None) -> Image.Image:
        """지형 베이스 — 장치 해상도(out, None = 설계 854×480). 티어 레벨은 장치 ppd 로 고르고, 상세 티어 블렌딩은
        설계 ppd 로 계산한다(해상도가 달라도 같은 순간에 같은 비율로 섞인다, v3.6.0 D-0067)."""
        key = (view.x0, view.y1, view.w, view.h, view.s, None if out is None else (out.width, out.height, out.k, out.pad_x))
        memo = getattr(self, "_base_memo", None)   # __new__ 로 만든 시험용 무대도 된다
        if memo is not None and memo[0] == key:   # v7.4.0 UF-900 R2 — 같은 view 의 지형을 국기 채움(지형 비침)이 다시 읽는다(한 장 memo, 같은 상)
            return memo[1]
        im = self._base_image(view, out)
        self._base_memo = (key, im)
        return im

    def frame_base(self, view: "View") -> Image.Image:
        """render_base 가 이 view 로 프레임 표면에 깐 지형 그대로(장치 해상도, memo) — 국기 채움 지형 비침(v7.4.0 UF-900 R2)이 읽는다.
        레이어는 출력 프로파일을 직접 읽지 않는다(D-0067, tests/anti_inertia/test_device_space)."""
        return self.base_image(view, self.out)

    def _base_image(self, view: "View", out: Optional[Output] = None) -> Image.Image:
        dev = out is not None and out.k != 1
        plan = self.tier_plan(view, out.k if dev else 1.0)
        top = max(i for i, (_, a, _) in enumerate(plan) if a >= 1.0)   # 완전히 덮는 가장 위 층부터 — 그 아래 층은 보이지 않는다(블렌드 1.0 = 위 층 그대로, 같은 화소)
        im = self._tier(view, plan[top][0], plan[top][2], out if dev else None)
        for n, a, need_dev in plan[top + 1:]:
            im = Image.blend(im, self._tier(view, n, need_dev, out if dev else None), a)
        return im

    def tier_level(self, n: str, need: float) -> int:
        """티어 n 에서 고를 레벨(장치 ppd) — v3 규칙(필요 ppd × 0.95 이상 중 가장 작은 것, 없으면 가장 큰 것)."""
        lvs = sorted(self.tiers[n]["levels"])
        return next((lv_ for lv_ in lvs if lv_ >= need * 0.95), lvs[-1])

    def source_ppd(self, n: str, need: float) -> float:
        """티어 n 의 실효 원천 ppd — 고른 레벨과 타일 줌 고유 해상도(256·2^z/360) 중 작은 값(v7.4.0 D-0630 §2)."""
        return min(float(self.tier_level(n, need)), TILE_PX * 2 ** self.tiers[n]["z"] / 360)

    def tier_plan(self, view: "View", k: float = 1.0) -> list[tuple[str, float, float]]:
        """[(티어, 섞는 비율, 장치 필요 ppd)] — W 가 먼저(비율 1), 그다음 상세 티어를 정의 순서대로. 그리기·[basemap-upscale] 같은 함수.
        블렌딩: 기본(v3) = smooth((설계 ppd − 26)/18). geo.yaml blend: relative(v7.4.0 D-0630 §2) = 아래 층 실효 ppd 대비 필요 ppd 비율로
        rules geo.tier_blend_relative from→to 동안 섞는다(겹친 티어 사이 줌 단계가 바뀌어도 튀지 않게)."""
        tb = MERCATOR_LOD["tier_blend_ppd"]
        need = W_OUT / view.w
        need_dev = need * k
        plan: list[tuple[str, float, float]] = [("W", 1.0, need_dev)]
        below = self.source_ppd("W", need_dev)
        for n in self.tiers:  # 상세 티어: W 를 뺀 전부, 정의 순서대로(v3 는 G→K). 블렌딩 규칙은 v3 그대로
            if n == "W" or not self._inside(view, self.tiers[n]):
                continue
            if self.tiers[n].get("blend") == "relative":
                rb = load_rules().geo.tier_blend_relative
                a = smooth((need_dev / below - rb.from_ratio) / (rb.to_ratio - rb.from_ratio))
            else:
                a = smooth((need - tb["from"]) / tb["span"])
            if a > 0.01:
                plan.append((n, a, need_dev))
                if a >= 0.5:
                    below = self.source_ppd(n, need_dev)
        return plan

    def upscale_ratio(self, view: "View", k: float = 1.0) -> tuple[float, str]:
        """(장치 필요 ppd ÷ 화면을 주로 채우는 층의 실효 원천 ppd, 그 층 이름) — [basemap-upscale](UF-261)."""
        plan = self.tier_plan(view, k)
        top = next((n for n, a, _ in reversed(plan) if a >= 0.5), "W")
        return plan[0][2] / self.source_ppd(top, plan[0][2]), top

    def _tier(self, view: "View", n: str, need: float, out: Optional[Output] = None) -> Image.Image:
        T = self.tiers[n]  # noqa: N806
        lv = self.tier_level(n, need)
        im = self.assets.base[(n, lv)]
        x0 = (view.x0 - T["lon0"]) * lv
        y0 = (ym(T["lat1"]) - view.y1) * lv
        if out is None:
            return im.resize((W_OUT, H_OUT), Image.BILINEAR,
                             box=(max(0.0, x0), max(0.0, y0), min(x0 + view.w * lv, im.width), min(y0 + view.h * lv, im.height)))
        # 장치 화소 X ↔ 설계 x = (X − pad_x) / k ↔ 경도 x0 + x / s. 양옆 pad_x(1080p −0.75px)만큼 설계 화면보다 넓거나 좁다
        dx = -out.pad_x / out.k / view.s * lv
        wd = out.width / out.k / view.s * lv
        return im.resize((out.width, out.height), Image.BILINEAR,
                         box=(max(0.0, x0 + dx), max(0.0, y0), min(x0 + dx + wd, im.width), min(y0 + view.h * lv, im.height)))

    # --- 라벨·LOD
    def draw_labels(self, ctx: cairo.Context, view: "View", reserved: list, alpha: float = 1.0, t: "float | None" = None) -> list:
        from engine.layers.labels import draw_labels  # noqa: PLC0415

        if "places" not in self.era_layers:   # 고대 기반 지도 — 현대 나라·도시·바다 이름 없음(고대 지명은 마커·forces)
            return []
        return draw_labels(ctx, self, view, reserved, alpha, t)   # t = v7.4.0 D-0311 숏 단위 라벨 일정(label_plan)

    def lod_rules(self) -> dict[str, Any]:
        return dict(MERCATOR_LOD)

    # --- 지도 전용 보조
    def sea_points(self, box: tuple[float, float, float, float], n: int, seed: int) -> list[tuple[float, float, float]]:
        """육지를 피한 무작위 선박 위치(v3: rng 4, 150점, 페르시아만 상자) → [(x, y, 위상)] 월드 좌표. 무대에 한 번만 만든다."""
        key = f"ships:{box}:{n}:{seed}"
        if key not in self._sea_cache:
            from shapely.geometry import Point, Polygon  # noqa: PLC0415
            from shapely.prepared import prep  # noqa: PLC0415

            land = [prep(Polygon(r)) for k, rs in self.assets.geo["fine"].items() for r in rs if len(r) > 3]
            rng = np.random.default_rng(seed)
            pts = []
            while len(pts) < n:
                lo, la = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3])
                p = Point(lo, la)
                if not any(L.contains(p) for L in land):
                    pts.append((lo, la, rng.uniform(0, 1)))
            self._sea_cache[key] = [(*self.to_world(lon=lo, lat=la), ph) for lo, la, ph in pts]
        return self._sea_cache[key]


from engine.stage_backdrop import BackdropStage  # noqa: E402 — 사진 배경 무대(v5.1.0 D-0123)
from engine.stage_timeline import TimelineStage  # noqa: E402 — 시간축 무대(v4.3.0 D-0084 작업 3)
from engine.stage_structure import StructureStage  # noqa: E402 — 구성 무대(v7.4.0 D-1003 §3)
from engine.stage_studio import StudioStage  # noqa: E402 — 스튜디오 무대(v7.4.0 UF-902·UF-903, D910)

from engine.stage_terrain3d import Terrain3DStage  # noqa: E402 — 주 무대 위 3D 구간(v7.4.0 D-0614·D-0615)

STAGE_CLASSES: dict[str, type] = {"mercator": MercatorStage, "timeline": TimelineStage,   # 구현 — rules registries.stages 와 같아야 한다(P10)
                                  "backdrop": BackdropStage, "structure": StructureStage, "studio": StudioStage, "terrain3d": Terrain3DStage}


def skin_map(stage: Any) -> bool:
    """v7.4.0 4b — 이 무대를 skin 지도로 그리나: skin 켜짐(engine.skin.apply) + 지도 테마가 rules skin.map_themes 안."""
    from engine import skin  # noqa: PLC0415 — skin → typography → style(무대 모듈 읽기 순서와 무관하게)

    return skin.active() and getattr(stage, "theme_name", None) in skin.SKIN.map_themes


def sea_dot_grid(s: float) -> tuple[float, float]:
    """(촘촘한 단 월드 간격 d, 덧점 알파 f) — 화면 간격 q = d·s 가 rules skin.map.sea_dots.spacing [lo, 2·lo) 안인 2의 거듭제곱 d.
    굵은 단(2d 격자)은 늘 다 보이고, 그 사이 덧점은 q 가 lo → 2·lo 로 커지는 동안 0 → 1 로 나타난다. q = 2·lo 에서 단이 바뀌어도
    (굵은 단 = 옛 촘촘한 단, 새 덧점 알파 0) 화면이 같다 — 줌 중 튀지 않는다."""
    from engine.style import SKIN  # noqa: PLC0415

    lo, hi = SKIN.map.sea_dots.spacing
    d = 2.0 ** math.ceil(math.log2(lo / s))
    return d, smooth((d * s - lo) / (hi - lo))


def draw_sea_dots(ctx: cairo.Context, stage: "MercatorStage", view: "View") -> None:
    """v7.4.0 4b — 바다 점: 점을 장치 화소 A8 마스크에 찍고 육지(국경 고리 전체, even-odd)를 지운 뒤 잉크 3단 × alpha 로 칠한다."""
    from engine.style import SKIN, hexc  # noqa: PLC0415
    from engine.layers.borders import path_rings  # noqa: PLC0415 — layers → stage 순환 회피

    D = SKIN.map.sea_dots  # noqa: N806
    d, f = sea_dot_grid(view.s)
    ix = np.arange(math.ceil(view.x0 / d), math.floor((view.x0 + view.w) / d) + 1)
    iy = np.arange(math.ceil((view.y1 - view.h) / d), math.floor(view.y1 / d) + 1)
    gx, gy = np.meshgrid(ix, iy)
    coarse = ((gx % 2) == 0) & ((gy % 2) == 0)
    tgt = ctx.get_target()
    mask = cairo.ImageSurface(cairo.FORMAT_A8, tgt.get_width(), tgt.get_height())
    mc = cairo.Context(mask)
    mc.set_matrix(ctx.get_matrix())
    pts = view.to_screen_arr(np.stack([gx.ravel() * d, gy.ravel() * d], axis=1))
    for sel, al in ((coarse.ravel(), 1.0), (~coarse.ravel(), f)):
        if al <= 0 or not sel.any():
            continue
        for x, y in pts[sel].tolist():
            mc.new_sub_path()
            mc.arc(x, y, D.r, 0, 2 * math.pi)
        mc.set_source_rgba(0, 0, 0, al)
        mc.fill()
    lod = "fine" if view.w < MERCATOR_LOD["borders_fine_below_w"] else "coarse"
    mc.new_path()
    for _k, rings in stage.bord[lod].items():
        path_rings(mc, view, rings)
    mc.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    mc.set_operator(cairo.OPERATOR_CLEAR)
    mc.fill()
    mask.flush()
    ctx.save()
    ctx.identity_matrix()
    ctx.set_source_rgba(*hexc(getattr(SKIN.ink, D.ink)), D.alpha)
    ctx.mask_surface(mask, 0, 0)
    ctx.restore()


def screen_stage(name: Optional[str]) -> bool:
    """화면 공간 무대인가(v7.4.0 — backdrop·studio): 월드 = 화면 설계 px, 카메라 {}, 아일랜드·카드·화면 고정 뱃지가 놓이는 무대.
    무대 클래스의 `screen_space` 표시 한 곳에서 정한다(이름 목록을 여러 곳에 두지 않는다, P3)."""
    return bool(getattr(STAGE_CLASSES.get(name or ""), "screen_space", False))


def photo_stage(name: Optional[str]) -> bool:
    """사진 배경(backdrop 이벤트)을 받는 무대인가 — backdrop 만. 스튜디오는 사진을 깔지 않는다(UF-902·UF-903)."""
    return bool(getattr(STAGE_CLASSES.get(name or ""), "photo_backdrop", False))
# direction.yaml 에 stage 가 없을 때의 무대 = 장르 프로필 stage.primary(v4.2.0 D-0081 작업 3, 기본 장르 geopolitics → mercator).


def stage_class(name: str) -> type:
    from rules import load_rules  # noqa: PLC0415

    reg = list(load_rules().registries.stages)
    if name not in reg:
        raise StageError(f"미등록 무대 {name!r} — rules registries.stages: {reg}")
    if name not in STAGE_CLASSES:
        raise StageError(f"무대 {name!r} 는 레지스트리에 있는데 구현이 없다 — engine.stage.STAGE_CLASSES: {sorted(STAGE_CLASSES)}")
    return STAGE_CLASSES[name]


def make_stage(name: str, assets: "Optional[Assets]" = None, out: Optional[Output] = None, config: Optional[dict] = None) -> Stage:
    """config = 무대 설정(direction stage_config.<이름> + 장르 프로필 기본값, Direction.stage_settings). 지도는 없음."""
    return stage_class(name)(assets, out=out, config=config)


class StageSet:
    """영상 하나의 무대 인스턴스 — 이름마다 **한 번만** 만든다(D-0077 쟁점 3 B: 장면마다 새 캔버스 금지의 구조 쪽).
    `created` = 이름별 생성 수(provenance stage.instances). 같은 이름을 다시 부르면 같은 객체를 돌려준다."""

    def __init__(self, assets: "Optional[Assets]" = None, out: Optional[Output] = None,
                 configs: Optional[dict[str, dict]] = None, modes: Optional[dict[str, Any]] = None) -> None:
        """modes = 무대 이름 → 대체 생성 함수(config) → Stage. 콘티 판의 막지도(v4.9.0 D-0108) 한 곳만 쓴다 — 이름은 레지스트리 검사를 그대로 거친다."""
        self.assets = assets
        self.out = out
        self.configs = configs or {}
        self.modes = modes or {}
        self._by_name: dict[str, Stage] = {}
        self.created: dict[str, int] = {}

    def get(self, name: str) -> Stage:
        if name not in self._by_name:
            if name in self.modes:
                stage_class(name)   # 레지스트리 검사(P10)
                self._by_name[name] = self.modes[name](self.configs.get(name))
            else:
                self._by_name[name] = make_stage(name, self.assets, self.out, self.configs.get(name))
            self.created[name] = self.created.get(name, 0) + 1
        return self._by_name[name]


def attach_world(events: list[dict], stage: Stage, chart_stage: Optional[Stage] = None) -> None:
    """이벤트의 앵커 좌표 → 월드 좌표(제자리). 레이어·검사기는 이 값과 View 만 쓴다(D-0076 작업 3).
    world = 한 점(lon·lat 또는 시간축 date·lane — v4.3.0, 앵커 키는 무대가 검사: 다른 무대의 키 = StageError, P10),
    world_pts = 경로(pts), world_p0·world_p1 = 봉쇄선 양 끝, world_origin = 비행 출발(v7.3.0)."""
    for e in events:
        if e.get("lon") is not None and e.get("lat") is not None:
            e["world"] = stage.to_world(lon=e["lon"], lat=e["lat"])
        elif e.get("date") is not None and e.get("lane") is not None:   # chart_stage = 차트 아일랜드 시간축(v5.1.0 D-0126 Q1 A)
            e["world"] = (chart_stage or stage).to_world(date=e["date"], lane=e["lane"])
        if e["type"] in ("route", "tanker_loop") and e.get("pts"):
            e["world_pts"] = [stage.to_world(lon=lo, lat=la) for lo, la in e["pts"]]
        if e["type"] == "flight":   # v7.3.0 D-0206 — 출발 발광 위치(개략)
            e["world_origin"] = stage.to_world(lon=e["origin"]["lon"], lat=e["origin"]["lat"])
        if e["type"] == "barrier":
            e["world_p0"] = stage.to_world(lon=e["p0"][0], lat=e["p0"][1])
            e["world_p1"] = stage.to_world(lon=e["p1"][0], lat=e["p1"][1])


__all__ = ["MERCATOR_LOD", "MercatorStage", "STAGE_CLASSES", "Stage", "StageError", "StageSet", "attach_world", "by_w",
           "lat_of", "make_stage", "photo_stage", "screen_stage", "stage_class", "to_uv", "ym", "ymv"]
