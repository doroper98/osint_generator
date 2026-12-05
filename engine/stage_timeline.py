"""시간축 무대(TimelineStage) — x = 시간, y = 레인 (v4.3.0, docs/handoff/20 §2.1·§2.3·§6, back_and_forth D-0084 작업 3·D-0085).

월드 좌표:
- x = 무대 시작일(`start`, 기준일)로부터의 **일수**(float). 압축 구간(`compress: [{from, to, factor}]`) 안은 일수 × factor.
  `to_world`·`from_world` 가 압축을 왕복한다(경계에서 연속·단조 증가).
- y = 레인. 레인 i(위에서부터 0) 의 띠는 [n − i − 1, n − i], 가운데 n − i − 0.5. 레인 간격 1.0, bounds = [0, 0, x(end), n].
- 세로 척도는 무대가 고정한다(D-0085 A): `y_px_per_unit` = rules stage_timeline.lane_h(설계 px). 카메라 w 는 시간 폭만 바꾼다.
  레인 총높이가 레인 영역(area_top ~ area_bottom)보다 작으면 영역 가운데, 크면 카메라 y 로 세로 위치를 고른다(`frame_y1`).

그리기: render_base = 바탕·레인 띠·시간 격자(LOD)·압축 구간 물결 + "압축" 라벨(20 §2.3·§5.3 정직성).
draw_labels = 레인 이름(왼쪽 고정, 단위 포함)·날짜 눈금 라벨(LOD — 넓으면 연도, 확대하면 분기·월·일, 20 §6).
수치·색은 전부 `rules stage_timeline`(코드 리터럴 0, tests/anti_inertia/test_no_magic_numbers).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, Optional, Union

import cairo
from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine import skin
from engine.style import C, SKIN, TIMELINE, bg_rgb
from engine.typography import text, tw
from schemas.genre_models import TimelineLane

if TYPE_CHECKING:
    from engine.assets import Assets
    from engine.projection import View

DateLike = Union[str, date]
MONTHS = 12


# v7.4.0 D-0339(UF-155) — 이 프레임에 그린 세로 격자선 조각 (x, 위 y, 아래 y)(무대 좌표 = 글자 상자와 같은 좌표). checks.check_grid_text_cross 가 비우고 그린 뒤 잰다
DRAWN_GRID: list[tuple[float, float, float]] = []


def _rules() -> "VideoRules":
    """규칙 — grid_segments 는 프레임마다 격자선마다 불린다. 캐시는 load_rules 한 곳(v7.4.0 D-1000 S1, 파일이 바뀌면 다시 읽음).
    import 는 지연(순환 회피)."""
    from rules import load_rules  # noqa: PLC0415

    return load_rules()


def grid_segments(x: float, y0: float, y1: float, boxes: list[tuple[float, float, float, float]]) -> list[tuple[float, float]]:
    """세로 격자선 [y0, y1] 에서 x 를 가로로 품은 글자 상자(± rules qa_checks.chart_depth.grid_text_pad_px)의 세로 구간을 뺀 조각들."""
    pad = _rules().qa_checks.chart_depth.grid_text_pad_px
    cuts = sorted((b[1] - pad, b[3] + pad) for b in boxes if b[0] - pad < x < b[2] + pad and b[1] < y1 and b[3] > y0)
    out, y = [], y0
    for a, b in cuts:
        if a > y:
            out.append((y, min(a, y1)))
        y = max(y, b)
    if y < y1:
        out.append((y, y1))
    return out
def grid_source_band(island: bool = False) -> float:
    """레인 아래 끝에서 세로 격자선을 끊는 높이(px) — 출처 줄 띠: source_dy + (접힌 줄 수 상한 − 1) × source_step + 글자 높이 + 2.
    rules stage_timeline.grid.stop_at_source through 면 0(옛 동작).
    island = 차트 아일랜드 — 출처 줄 접기(series.source_lines)와 같은 상한 source_wrap_lines_max(v7.4.0 D-1010 — 안쪽 여백으로 폭이 줄면
    무대 표면 팔레트여도 두 줄로 접혀, 한 줄 띠면 격자선이 둘째 줄을 가로지른다 [grid-text-cross])."""
    if TIMELINE.grid.stop_at_source == "through":
        return 0.0
    from engine.style import stage_surface  # noqa: PLC0415

    isl = _rules().island
    n = isl.stage_surface.source_lines if stage_surface() and not island else isl.source_wrap_lines_max   # D-0328 — 무대 표면 주 무대는 출처 한 줄
    S = TIMELINE.series  # noqa: N806
    return S.source_dy + (n - 1) * S.source_step + S.source_size + 2

class TimelineError(ValueError):
    """시간축 무대 구성·앵커 오류(15 P6)."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Compress(_Strict):
    """압축 구간 — [from, to) 의 하루를 factor 일로 그린다(0 < factor < 1). 화면에는 물결 + "압축" 라벨이 반드시 보인다."""

    from_: date = Field(alias="from")
    to: date
    factor: float = Field(gt=0, lt=1)

    @model_validator(mode="after")
    def _order(self) -> "Compress":
        if self.to <= self.from_:
            raise ValueError(f"압축 구간 from {self.from_} ≥ to {self.to}")
        return self


class TimelineConfig(_Strict):
    """direction `stage_config.timeline`(레인은 장르 프로필 stage.timeline.lanes 가 기본값, direction 이 덮는다)."""

    start: date
    end: date
    lanes: list[TimelineLane] = Field(min_length=1)
    compress: list[Compress] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check(self) -> "TimelineConfig":
        if self.end <= self.start:
            raise ValueError(f"timeline end {self.end} ≤ start {self.start}")
        ids = [ln.id for ln in self.lanes]
        if len(set(ids)) != len(ids):
            raise ValueError(f"레인 id 중복: {ids}")
        zs = sorted(self.compress, key=lambda z: z.from_)
        for z in zs:
            if z.from_ < self.start or z.to > self.end:
                raise ValueError(f"압축 구간 {z.from_}~{z.to} 가 무대 {self.start}~{self.end} 밖")
        for a, b in zip(zs, zs[1:]):
            if b.from_ < a.to:
                raise ValueError(f"압축 구간이 겹친다: {a.from_}~{a.to} / {b.from_}~{b.to}")
        self.compress = zs
        return self


def as_date(v: DateLike) -> date:
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(v)
    except (TypeError, ValueError) as ex:
        raise TimelineError(f"날짜 앵커는 YYYY-MM-DD: {v!r}") from ex


def add_months(d: date, n: int) -> date:
    k = d.year * MONTHS + d.month - 1 + n
    return date(k // MONTHS, k % MONTHS + 1, 1)


class TimelineStage:
    """시간축 캔버스(20 §2.1 `TimelineStage`). 앵커 = (date, lane). lane = 레인 id 문자열(D-0085 — 인덱스 숫자 금지)."""

    name = "timeline"
    anchor_keys = ("date", "lane")

    def __init__(self, assets: "Optional[Assets]" = None, *, out: object = None,
                 config: "Optional[Union[TimelineConfig, dict]]" = None) -> None:
        """out(출력 프로파일)은 받기만 한다 — 벡터만 그려 장치 해상도가 필요 없다(D-0067: 변환은 렌더 진입 한 곳)."""
        if config is None:
            raise TimelineError("timeline 무대는 설정이 필요하다 — direction stage_config.timeline {start, end, lanes?, compress?}")
        self.cfg = config if isinstance(config, TimelineConfig) else TimelineConfig.model_validate(config)
        self.assets = assets
        self.lanes = list(self.cfg.lanes)
        self.n = len(self.lanes)
        self._idx = {ln.id: i for i, ln in enumerate(self.lanes)}
        self.y_px_per_unit: float = TIMELINE.lane_h
        self.area_top: float = TIMELINE.area_top         # 레인 영역(뷰포트 설계 px) — 아일랜드면 fit_island 가 상자 안으로 다시 잡는다
        self.area_bottom: float = TIMELINE.area_bottom
        self.axes: dict = {}                             # v7.4.0 D-0339(UF-155) — 레인 → (값 범위, 축 값 단위). load_project 가 채운다 — 격자선이 축 값 글자를 피한다
        self.lane_sources: dict[str, str] = {}           # v7.4.0 2a — 레인 → 출처 줄 글(load_project 가 채운다). skin 은 레인 순서대로 아래 한 덩이로 쌓는다
        self.island = False                              # v5.1.0 D-0126 Q1 A — 차트 아일랜드 뷰포트(바탕은 아일랜드 상자가 칠한다)
        self.frame: "Optional[tuple[float, float, float, float]]" = None   # v7.4.0 D-0257(UF-137) — 주 무대 틀(화면 안쪽 안전 영역)
        self._bounds = (0.0, 0.0, self.x_of(self.cfg.end), float(self.n))

    # --- 좌표
    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return self._bounds

    def x_of(self, d: DateLike) -> float:
        """날짜 → 월드 x(시작일부터 일수, 압축 적용)."""
        dd = as_date(d)
        raw = float((dd - self.cfg.start).days)
        for z in self.cfg.compress:
            a, b = float((z.from_ - self.cfg.start).days), float((z.to - self.cfg.start).days)
            inside = min(max(raw, a), b) - a
            raw -= inside * (1 - z.factor)
        return raw

    def date_of(self, x: float) -> float:
        """월드 x → 시작일부터 실제 일수(float). x_of 의 역."""
        raw = x
        for z in self.cfg.compress:
            a = self.x_of(z.from_)
            span = float((z.to - z.from_).days)
            if raw <= a:
                break
            inside = min(raw - a, span * z.factor)
            raw += inside / z.factor - inside
        return raw

    def lane_index(self, lane: str) -> int:
        if lane not in self._idx:
            raise TimelineError(f"레인 {lane!r} 없음 — 무대 레인: {list(self._idx)}")
        return self._idx[lane]

    def lane_y(self, lane: str) -> tuple[float, float]:
        """레인 띠의 월드 y 범위 (아래, 위)."""
        i = self.lane_index(lane)
        return float(self.n - i - 1), float(self.n - i)

    def to_world(self, **anchor: Any) -> tuple[float, float]:
        keys = set(anchor)
        if not keys <= set(self.anchor_keys) or "date" not in keys:
            raise TimelineError(f"timeline 앵커는 date(필수)·lane: {sorted(keys)}")
        lane = anchor.get("lane")
        if lane is None:
            y = self.n / 2
        else:
            if not isinstance(lane, str):
                raise TimelineError(f"lane 은 레인 id 문자열(인덱스 숫자 금지, D-0085): {lane!r}")
            lo, hi = self.lane_y(lane)
            y = (lo + hi) / 2
        return self.x_of(anchor["date"]), y

    def from_world(self, x: float, y: float) -> dict[str, Any]:
        d = self.cfg.start + timedelta(days=round(self.date_of(x)))
        i = min(self.n - 1, max(0, int(self.n - y)))
        return {"date": d.isoformat(), "lane": self.lanes[i].id}

    def fit_island(self, box_h: float, pad_top: float, pad_bottom: float) -> None:
        """차트 아일랜드 뷰포트로 쓴다(v5.1.0 D-0126 Q1·Q2 A). 레인 영역 = 상자 안 [pad_top, box_h − pad_bottom],
        세로 척도 = min(lane_h, 영역 ÷ 레인 수) — 넘침 0(P6), 글자 크기 불변. 무대 인스턴스는 영상당 하나라 한 번만 부른다."""
        from engine.style import ISLAND  # noqa: PLC0415

        self.island = True
        if skin.active():   # v7.4.0 2b — skin 출처 덩이는 레인마다 한 줄 이상: pad_bottom 이 담는 줄 수를 넘는 레인 수만큼 아래 자리를 늘린다
            K = SKIN.chart  # noqa: N806
            room = int((K.pad_bottom - K.source.dy) // K.source.step) + 1
            pad_bottom += max(0, self.n - room) * K.source.step
        self.area_top = pad_top
        self.area_bottom = box_h - pad_bottom
        area = (self.area_bottom - self.area_top) / self.n
        self.y_px_per_unit = area if self.n == 1 else min(ISLAND.chart.lane_h_max, area)   # v7.4.0 D-0269 상한은 레인 둘 이상만 — 하나면 액자 세로 전체(D-0274)

    def fit_frame(self, box: "tuple[float, float, float, float]", pad_top: float, pad_bottom: float) -> None:
        """시간축 주 무대를 화면 안쪽 틀(rules stage_timeline.frame) 안에 담는다(v7.4.0 back_and_forth D-0257, UF-137 "금리 차트가 화면
        좌우에 다 꽉차서"). 레인 영역 = 틀 안 [pad_top, 틀 높이 − pad_bottom](차트 아일랜드와 같은 패딩 체계 — rules island.chart),
        세로 척도 = min(lane_h, 영역 ÷ 레인 수). 세계는 하나 그대로 — 카메라가 그 안을 움직이고 틀 밖은 그리지 않는다(클립)."""
        self.frame = tuple(float(v) for v in box)  # type: ignore[assignment]
        self.area_top = pad_top
        self.area_bottom = box[3] - pad_bottom
        area = (self.area_bottom - self.area_top) / self.n
        self.y_px_per_unit = area if self.n == 1 else min(TIMELINE.lane_h, area)   # v7.4.0 D-0274 — 레인 하나면 틀 세로 전체(아일랜드와 같은 규칙, C12-3)

    def frame_y1(self, cam_y: float, h: float) -> float:
        """View 의 위 끝 월드 y(D-0085): 레인 총높이 ≤ 레인 영역이면 영역 가운데 고정, 아니면 카메라 y 를 영역 안으로 클램프."""
        s = self.y_px_per_unit
        area = self.area_bottom - self.area_top
        total = self.n * s
        if total <= area:
            return self.n + (self.area_top + (area - total) / 2) / s
        hi = self.n + self.area_top / s
        lo = hi - (total - area) / s
        return min(max(cam_y + (self.area_top + self.area_bottom) / 2 / s, lo), hi)

    # --- LOD
    def lod_rules(self) -> dict[str, Any]:
        return TIMELINE.lod.model_dump()

    def tick_unit(self, w: float) -> str:
        """화면 폭 w(일) → 눈금 단위(20 §6 LOD: 넓으면 연도 → 분기 → 월 → 일)."""
        L = TIMELINE.lod  # noqa: N806
        if w < L.day_below_w:
            return "day"
        if w < L.month_below_w:
            return "month"
        if w < L.quarter_below_w:
            return "quarter"
        return "year"

    def ticks(self, view: "View") -> list[tuple[date, str]]:
        """보이는 눈금 [(날짜, 종류)] — 종류 = year(연 경계) 또는 minor. 압축 구간 안은 연 경계만."""
        unit = self.tick_unit(view.w)
        d0 = self.cfg.start + timedelta(days=int(self.date_of(max(view.x0, 0.0))) - 1)
        d1 = self.cfg.start + timedelta(days=int(self.date_of(min(view.x0 + view.w, self._bounds[2]))) + 1)
        out: list[tuple[date, str]] = []
        if unit == "day":
            step = TIMELINE.lod.day_label_every
            d = d0
            while d <= d1:
                if d.day == 1 and d.month == 1:
                    out.append((d, "year"))
                elif (d.day - 1) % step == 0:
                    out.append((d, "minor"))
                d += timedelta(days=1)
            return out
        months = {"month": 1, "quarter": MONTHS // 4, "year": MONTHS}[unit]
        d = date(d0.year, 1, 1)
        while d <= d1:
            if d >= d0:
                out.append((d, "year" if d.month == 1 else "minor"))
            d = add_months(d, months)
        return [(d, k) for d, k in out if k == "year" or not self.in_compress(d)]

    def in_compress(self, d: date) -> bool:
        return any(z.from_ <= d < z.to for z in self.cfg.compress)

    def tick_label(self, d: date, unit: str) -> str:
        if d.month == 1 and d.day == 1:
            return f"{d.year}"
        if unit == "day":
            return f"{d.month}.{d.day}"
        if unit == "quarter":
            return f"{(d.month - 1) // (MONTHS // 4) + 1}분기"
        return f"{d.month}월"

    # --- 배경
    def lane_screen(self, view: "View", i: int) -> tuple[float, float]:
        """레인 i 띠의 화면 y (위, 아래)."""
        _, top = view.to_screen(0.0, float(self.n - i))
        _, bot = view.to_screen(0.0, float(self.n - i - 1))
        return top, bot

    def render_base(self, ctx: cairo.Context, view: "View") -> None:
        T = TIMELINE  # noqa: N806
        if not self.island:   # 아일랜드 뷰포트 바탕 = 아일랜드 상자(반투명, 배경 사진이 비친다)
            ctx.set_source_rgb(*bg_rgb(T.bg_rgb))
            ctx.paint()
        if self.frame is not None:   # v7.4.0 D-0257 — 틀 = 차트 아일랜드와 같은 상자(그림자·바탕·테두리, rules island)
            from engine.island import draw_frame  # noqa: PLC0415

            ctx.save()
            ctx.reset_clip()
            draw_frame(ctx, self.frame, 1.0)
            ctx.restore()
            ctx.save()
            ctx.rectangle(*self.frame)
            ctx.clip()
        from engine.style import stage_surface  # noqa: PLC0415

        bare = skin.active() or (self.island and stage_surface())   # v7.4.0 2a — skin: 흰 카드 위에 바로(레인 띠·레인 선·세로 격자 없음)
        for i in range(self.n if not bare else 0):   # D-0328 — 무대 표면은 레인 띠·레인 선 없음(선이 적다)
            top, bot = self.lane_screen(view, i)
            ctx.rectangle(view.ox, top, view.vw, bot - top)
            ctx.set_source_rgba(*C["white"], T.band_alpha[i % len(T.band_alpha)])
            ctx.fill()
            ctx.move_to(view.ox, bot)
            ctx.line_to(view.right, bot)
            ctx.set_source_rgba(*C["white"], T.lane_line_alpha)
            ctx.set_line_width(T.lane_line_w)
            ctx.stroke()
        from engine.layers.series import world_text_boxes  # noqa: PLC0415

        keep = [b for _, b in world_text_boxes(self, view, self.axes)] if not skin.active() else []
        for d, kind in (self.ticks(view) if not skin.active() else []):   # skin — 세로 격자 없음(시점은 눈금 글자가 맡는다)
            x, _ = view.to_screen(self.x_of(d), 0.0)
            for i in range(self.n):   # 레인마다 — 출처 줄 띠 위에서 끊는다(v7.4.0 D-0321 §4, rules stage_timeline.grid.stop_at_source)
                ltop, lbot = self.lane_screen(view, i)
                for ya, yb in grid_segments(x, ltop, lbot - grid_source_band(bool(self.island)), keep):   # v7.4.0 D-0339(UF-155) — 글자 상자 앞에서 끊는다
                    ctx.move_to(x, ya)
                    ctx.line_to(x, yb)
                    DRAWN_GRID.append((x, ya, yb))
            from engine.style import PALETTE  # noqa: PLC0415

            gmax = PALETTE.get("grid_alpha", 1.0)   # v7.4.0 D-0322 정정 — 팔레트 격자 알파 상한(르포 ≤ 0.06)
            ctx.set_source_rgba(*C["white"], min(gmax, T.grid.year_alpha if kind == "year" else T.grid.minor_alpha))
            ctx.set_line_width(T.grid.line_w)
            ctx.stroke()
        top, _ = self.lane_screen(view, 0)
        _, bot = self.lane_screen(view, self.n - 1)
        for z in self.cfg.compress:
            self._draw_compress(ctx, view, z, top, bot)
        if self.frame is not None:
            ctx.restore()

    def _draw_compress(self, ctx: cairo.Context, view: "View", z: Compress, top: float, bot: float) -> None:
        """압축 구간: 옅은 가림 + 양 끝 물결 선 + "압축" 라벨(정직성 — 압축 메타가 있으면 화면에 반드시 보인다)."""
        W = TIMELINE.wave  # noqa: N806
        xa, _ = view.to_screen(self.x_of(z.from_), 0.0)
        xb, _ = view.to_screen(self.x_of(z.to), 0.0)
        if xb < view.ox or xa > view.right:
            return
        if skin.active():
            self._draw_compress_skin(ctx, view, xa, xb, top, bot)
            return
        ctx.rectangle(xa, top, xb - xa, bot - top)
        ctx.set_source_rgba(*bg_rgb(TIMELINE.bg_rgb), W.shade_alpha)
        ctx.fill()
        for x in (xa, xb):
            ctx.new_path()
            y = top
            k = 0
            ctx.move_to(x, y)
            while y < bot:
                y = min(bot, y + W.period_px / 2)
                k += 1
                ctx.line_to(x + (W.amp_px if k % 2 else -W.amp_px), y)
            ctx.set_source_rgba(*C[W.color], W.alpha)
            ctx.set_line_width(W.line_w)
            ctx.stroke()
        cx = min(max((max(xa, view.ox) + min(xb, view.right)) / 2, view.ox + W.label_margin_px), view.right - W.label_margin_px)
        text(ctx, W.label, cx, top + W.label_dy, W.label_size, W.label_font, C[W.color], W.alpha, W.label_halo, "c")

    def _draw_compress_skin(self, ctx: cairo.Context, view: "View", xa: float, xb: float, top: float, bot: float) -> None:
        """v7.4.0 2b — skin 압축 구간: 흰 가림 + 양 끝 가는 물결(잉크 tertiary) + 라벨(mono 잉크 secondary, 물결 위 끝 안쪽).
        물결은 첫 레인 제목 줄 아래부터 — "압축" 라벨이 레인 제목과 겹치지 않는다(정직성 표시는 그대로)."""
        W, K = TIMELINE.wave, SKIN.chart  # noqa: N806
        T, Z = K.title, K.wave  # noqa: N806
        top = top + T.dy + T.size * (1 - TIMELINE.text_metrics.ascent) + Z.top_gap
        ctx.rectangle(xa, top, xb - xa, bot - top)
        ctx.set_source_rgba(*skin.FILL, W.shade_alpha)
        ctx.fill()
        for x in (xa, xb):
            ctx.new_path()
            y = top
            k = 0
            ctx.move_to(x, y)
            while y < bot:
                y = min(bot, y + W.period_px / 2)
                k += 1
                ctx.line_to(x + (W.amp_px if k % 2 else -W.amp_px), y)
            ctx.set_source_rgba(*skin.INK3, Z.alpha)
            ctx.set_line_width(Z.line_w)
            ctx.stroke()
        cx = min(max((max(xa, view.ox) + min(xb, view.right)) / 2, view.ox + W.label_margin_px), view.right - W.label_margin_px)
        text(ctx, W.label, cx, top + Z.size + 2, Z.size, Z.font, skin.INK2, 1.0, 0, "c")

    def compress_on_screen(self, view: "View") -> list[Compress]:
        """화면에 걸친 압축 구간 — 정직성 검사가 '압축 메타 ↔ 표시'를 대조할 때 쓴다(render_base 가 그리는 조건과 같다)."""
        out = []
        for z in self.cfg.compress:
            xa, _ = view.to_screen(self.x_of(z.from_), 0.0)
            xb, _ = view.to_screen(self.x_of(z.to), 0.0)
            if not (xb < view.ox or xa > view.right):
                out.append(z)
        return out

    # --- 라벨
    def tick_items(self, view: "View") -> list[tuple[str, float, str]]:
        """그리는 날짜 눈금 (글자, 화면 x, 종류) — 양 끝 여백·최소 간격(rules stage_timeline.grid) 적용 뒤. 그리기와 검사가 같이 쓴다."""
        G = TIMELINE.grid  # noqa: N806
        unit = self.tick_unit(view.w)
        last = view.ox - view.vw
        out: list[tuple[str, float, str]] = []
        for d, kind in self.ticks(view):
            x, _ = view.to_screen(self.x_of(d), 0.0)
            if x < view.ox + G.label_margin_px or x > view.right - G.label_margin_px or x - last < G.min_label_gap_px:
                continue
            out.append((self.tick_label(d, unit), x, kind))
            last = x
        return out

    def tick_label_boxes(self, ctx: cairo.Context, view: "View") -> list[tuple[str, tuple[float, float, float, float]]]:
        """날짜 눈금 글자 상자(설계 px, 가운데 정렬) — draw_labels 와 같은 자리·글꼴."""
        G = TIMELINE.grid  # noqa: N806
        K = SKIN.chart if skin.active() else None  # noqa: N806
        size, font, dy = (G.label_size, G.label_font, G.label_dy) if K is None else (K.tick.size, K.tick.font, K.tick.dy)
        _, bot = self.lane_screen(view, self.n - 1)
        out = []
        for s, x, _ in self.tick_items(view):
            w = tw(ctx, s, size, font)
            out.append((s, (x - w / 2, bot + dy - size, x + w / 2, bot + dy)))
        return out

    def _draw_labels_skin(self, ctx: cairo.Context, view: "View", alpha: float) -> None:
        """v7.4.0 2a — skin 레인 제목(이름 sansb 잉크 + 단위 sansm 잉크 tertiary, 한 기준선, 레인 머리 줄) + 날짜 눈금(mono, 연도 = 잉크 primary)."""
        K = SKIN.chart  # noqa: N806
        T = K.title  # noqa: N806
        for i, ln in enumerate(self.lanes):
            top, _ = self.lane_screen(view, i)
            x, base = view.ox + T.x, top + T.dy
            text(ctx, ln.label, x, base, T.size, T.font, skin.INK, alpha, 0, "l")
            if ln.unit:   # 상자 = engine.layers.series.lane_title_box(같은 폭 계산)
                text(ctx, ln.unit, x + tw(ctx, ln.label, T.size, T.font) + T.unit_gap, base, T.unit_size, T.unit_font, skin.INK3, alpha, 0, "l")
        _, bot = self.lane_screen(view, self.n - 1)
        for s, x, kind in self.tick_items(view):
            text(ctx, s, x, bot + K.tick.dy, K.tick.size, K.tick.font, skin.INK if kind == "year" else skin.INK3, alpha, 0, "c")

    def draw_labels(self, ctx: cairo.Context, view: "View", reserved: list, alpha: float = 1.0, t: "float | None" = None) -> None:
        T = TIMELINE  # noqa: N806
        if skin.active():
            self._draw_labels_skin(ctx, view, alpha)
            return
        for i, ln in enumerate(self.lanes):
            top, _ = self.lane_screen(view, i)
            name = ln.label if not ln.unit else f"{ln.label} ({ln.unit})"   # engine.layers.series.lane_name 과 같은 문자열
            from engine.style import ISLAND, stage_surface  # noqa: PLC0415

            if self.island and stage_surface():   # v7.4.0 D-0328 §3 — 무대 표면: 레인 이름 = 짧은 이름 + 단위(라벨 위계, sans muted)
                SS = ISLAND.stage_surface  # noqa: N806
                text(ctx, name, view.ox + T.lane_label.x, top + SS.lane_label_size + 2, SS.lane_label_size, SS.lane_label_font, C["muted"],
                     alpha, 0, "l")
                continue
            text(ctx, name, view.ox + T.lane_label.x, top + T.lane_label.dy, T.lane_label.size, T.lane_label.font, C["white"], alpha,
                 T.lane_label.halo, "l")
        _, bot = self.lane_screen(view, self.n - 1)
        unit = self.tick_unit(view.w)
        G = T.grid  # noqa: N806
        last = view.ox - view.vw
        for d, kind in self.ticks(view):
            x, _ = view.to_screen(self.x_of(d), 0.0)
            if x < view.ox + G.label_margin_px or x > view.right - G.label_margin_px or x - last < G.min_label_gap_px:
                continue
            text(ctx, self.tick_label(d, unit), x, bot + G.label_dy, G.label_size, G.label_font,
                 C["white"] if kind == "year" else C["muted"], alpha, G.label_halo, "c")
            last = x


__all__ = ["Compress", "TimelineConfig", "TimelineError", "TimelineStage", "add_months", "as_date"]
