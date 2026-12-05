"""연출 이벤트 계약 — 타입별 Pydantic 모델 (v2.1.0, 02 §2.4, 15 P10).

`direction.yaml`(engine/direction)이 만든 이벤트(dict)는 렌더 전에 전부 여기서 검증된다. 모르는 필드·빠진 필드·
레지스트리에 없는 색 이름은 렌더 시작 전 오류다(`extra="forbid"`, 15 P6).
패널 문구는 이벤트 필드(D25), 패널 좌표·크기·타이밍·색은 `engine/panels/*.py`.
"""

from __future__ import annotations

from typing import Annotated, ClassVar, Literal, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer, model_validator

import re

from engine.style import C
from rules import load_rules

DATE_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_ACCENTS = frozenset(load_rules().registries.accents)


def _accent(v: str) -> str:
    if v not in _ACCENTS:
        raise ValueError(f"레지스트리에 없는 accent: {v!r} (rules registries.accents)")
    return v


def _color(v: str) -> str:
    if v not in C:
        raise ValueError(f"스타일 색 이름 아님: {v!r} (engine/style.py C)")
    return v


Accent = Annotated[str, AfterValidator(_accent)]
ColorName = Annotated[str, AfterValidator(_color)]
LonLat = tuple[float, float]


class _Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    t0: float
    t1: float
    # v5.21.15 D-0196 — 화면에만 나오는 사실(원고에 없는 지명·날짜·주장)의 근거 claim id. 그 소스가 엔딩·설명란 출처에 들어간다(engine.project.cited_sources)
    claims: Optional[list[str]] = None

    @model_validator(mode="after")
    def _order(self) -> "_Event":
        if self.t1 < self.t0:
            raise ValueError(f"{self.type}: t1({self.t1}) < t0({self.t0})")
        return self


# ------------------------------------------------------------------ 지도 레이어
class RouteCrossExempt(BaseModel):
    """v5.21.11 D-0203 — 골든 기준 연출 한 이벤트만 route_label_cross 면제(사용자 합격본). 연출가 필드 표에 없다(SKIP_FIELDS)."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1)
    decision: str = Field(pattern=r"^D-\d{4}$")


class MarkerEvent(_Event):
    """지점 마커. 지도 앵커 lon·lat, 또는 시간축 핀 앵커 date(YYYY-MM-DD)·lane(레인 id) — 둘 중 하나(v4.3.0 D-0084 작업 4·D-0085).
    어느 무대 앵커인지는 attach_world 가 무대에 물어 검사한다(다른 무대의 키 = 오류)."""

    DROP_NONE: ClassVar[tuple[str, ...]] = ("lon", "lat", "date", "lane", "route_cross_exempt", "num", "toponymy", "glyph")   # 쓰지 않은 무대의 앵커 쌍은 dict 에 남기지 않는다(지도 이벤트 dict = v4.2.0 과 같음)

    type: Literal["marker"]
    lon: Optional[float] = None
    lat: Optional[float] = None
    date: Optional[str] = None
    lane: Optional[str] = None
    label: str = Field(description="이동·공격 문장(보냈·배치·공격·발사 등)의 목적지·표적이면 이 마커에 닿는 route 도 같은 문장에 건다(검사 route_missing)")
    sub: str = ""
    side: Literal["right", "left", "top", "bottom"] = "right"
    hl: bool = False
    icon: Literal["dot", "boom"] = "dot"
    vline: bool = False   # v7.4.0 D-0309 §1-5 — 시간축 핀: 레인 세로 전체 점선(발표일). 지도 마커는 쓰지 않는다
    route_cross_exempt: Optional[RouteCrossExempt] = None   # v5.21.11 D-0203 — 골든 기준 프로젝트만(테스트가 강제)
    # v7.4.0 UF-900·UF-906(D925) — 번호 마커(지도, 디자인 시스템 무대): 강조색 원 안 흰 숫자 + 아래 알약 이름. 숫자는 원고·출처에 있는 수(대수·건수)만.
    # 쓰지 않으면 dict 에 남기지 않는다(옛 지도 이벤트 dict 그대로)
    num: Optional[int] = Field(default=None, ge=1, le=99)
    toponymy: Optional[str] = Field(default=None, min_length=1, description="지명 유래 레코드 id(projects/<pid>/toponymy.yaml) — 핀 라벨 아래 한 줄을 코드가 조판(v7.4.0 전쟁사 W2, 증거 층 toponymy). sub 와 함께 쓰지 않는다")
    glyph: Optional[str] = Field(default=None, min_length=1, description="병종 픽토그램 이름(rules war_history.symbol_sets.*.glyphs 값 — 예: heavy_inf·light_cav·elephant). 점 대신 픽토그램을 그린다(v7.4.0 D-0608 §1-3, 전쟁사). icon boom 과 함께 쓰지 않는다")

    @model_validator(mode="after")
    def _anchor(self) -> "MarkerEvent":
        geo = (self.lon is not None, self.lat is not None)
        tl = (self.date is not None, self.lane is not None)
        if not ((all(geo) and not any(tl)) or (all(tl) and not any(geo))):
            raise ValueError("marker 앵커는 lon·lat(지도) 또는 date·lane(시간축) 중 한 쌍")
        if self.glyph is not None:   # v7.4.0 D-0608 §1-3 — 픽토그램 이름은 규칙 부호 세트에 있는 것만(P10)
            from rules import load_rules  # noqa: PLC0415

            known = load_rules().war_history.symbol_sets.glyph_names()
            if self.glyph not in known:
                raise ValueError(f"marker glyph {self.glyph!r} 는 rules war_history.symbol_sets 픽토그램 {sorted(known)} 밖이다")
            if self.icon != "dot":
                raise ValueError("marker glyph 는 icon dot(기본) 자리에 그린다 — icon boom 과 함께 쓰지 않는다")
        if self.date is not None and not DATE_ISO_RE.match(self.date):
            raise ValueError(f"marker date 는 YYYY-MM-DD: {self.date!r}")
        if self.num is not None and self.date is not None:
            raise ValueError("marker num(번호 마커)은 지도 마커(lon·lat)에만 쓴다 — 시간축 핀에는 없다")
        return self



class StackPart(BaseModel):
    """v7.4.0 D-0309 — 쌓임 부문 하나. ids 레코드 값의 합(코드 계산)을 label 이름으로 그린다(직접 라벨, 범례 없음)."""

    model_config = ConfigDict(extra="forbid")

    ids: list[str] = Field(min_length=1)
    label: str = Field(min_length=1)


# v7.4.0 D-0309·D-0315 §1-3 — 부문(parts)을 읽는 스타일. stack = 쌓임(series_id = 합계), dumbbell = 그 분기 열 안 부문별 전분기 → 이번 분기,
# diverging = 그 분기 열 안 부문별 전년 동기 대비 ±%(코드 계산, 0 기준). dumbbell·diverging 의 series_id = 열 날짜 기준 레코드(무대 안 마지막 분기)
# 열 확대 인셋 전용 스타일 = rules registries.series_styles_detail_only(v7.4.0 D-0336 T3 — 레지스트리 한 곳, P10)
DETAIL_STYLES: tuple[str, ...] = tuple(load_rules().registries.series_styles_detail_only)
PART_STYLES = ("stack", *DETAIL_STYLES)   # dumbbell·diverging·slope = 열 확대 인셋 전용(island column_detail, D-0318 §1-3)


class SeriesEvent(_Event):
    """시리즈 레이어(v4.3.0 D-0084 작업 4) — 값은 데이터 레코드 data/series/<series_id> 에서만(연출은 숫자를 주지 않는다, 20 §5.1).
    시간축 무대 전용. key·axis·slot 은 load_project 가 채운다(레인 안 순번 — 연출이 쓰면 오류)."""

    type: Literal["series"]
    lane: str
    series_id: str
    style: Literal["step", "line", "band", "projection", "bars", "stack", "range", "dumbbell", "diverging", "slope"]   # projection = v7.4.0 D-0260 §2 — scatter 레코드(전망 점, rules stage_timeline.projection). bars = v7.4.0 D-0278 §4.1(분기 막대, 스케치)
    color_by: Literal["fixed", "change"] = "fixed"   # v4.4.0 D-0091 ② — change: 레코드 값 변화로 달마다 장르 색 의미 hike·cut·hold(코드 계산)
    parts: list[StackPart] = Field(default_factory=list)   # v7.4.0 D-0309 — stack: 부문(아래 → 위), series_id = 합계 레코드
    secondary: bool = False          # v7.4.0 D-0309 §1-4 — 같은 레인 보조 축(레인당 하나, line·step 만)
    upper_id: Optional[str] = None   # v4.4.0 D-0090 작업 2 — band: series_id = 아래 끝 레코드, upper_id = 위 끝 레코드(목표 범위 띠)
    grow: bool = True
    # v7.4.0 D-0310 감독 지시 ① — accent 대상 하나(그 순간 내레이션이 말하는 층·부문): latest(최신 열·최신 합계, 기본) · total(합계 선·점) ·
    # none · stack 부문 label. 문장마다 accent 를 옮기려면 같은 레이어를 문장 경계에서 이어 붙이고 뒤 이벤트는 grow false
    accent: Optional[str] = Field(default=None, min_length=1)
    estimate_id: Optional[str] = None   # v7.4.0 D-0308 §1-1·D-0315 ② — bars: 예상치 레코드(속빈 막대, 같은 열). 차이 % 는 코드 계산
    # v7.4.0 D-0318 — 열 확대 인셋 층(island kind column_detail 을 engine.direction.build 가 바꾼 것 — 연출이 직접 쓰지 않는다).
    # dumbbell·diverging·slope 는 이 층에서만(열 안 직접 그리기 폐기, D-0318 §1-3). title = 인셋 머리 줄 이름
    detail: bool = False
    title: Optional[str] = Field(default=None, min_length=1)
    total: bool = True               # v7.4.0 D-0309 §1-3 — stack 합계 점·선 층(문장마다 켜려면 앞 이벤트는 false)
    col: ColorName = "gold"
    key: Optional[int] = None      # 코드가 채움(load_project.prepare_series)
    axis: Optional[bool] = None
    slot: Optional[int] = None

    @model_validator(mode="after")
    def _band(self) -> "SeriesEvent":
        if (self.style in ("band", "range")) != (self.upper_id is not None):   # range = v7.4.0 D-0315 §1-3 가이던스 속빈 범위(분기 열)
            raise ValueError("series: style band·range 는 upper_id(위 끝 레코드)가 필요하고, 다른 스타일은 upper_id 를 쓰지 않는다")
        if self.upper_id == self.series_id:
            raise ValueError("series band: upper_id 가 series_id 와 같다")
        if (self.style in PART_STYLES) != bool(self.parts):
            raise ValueError(f"series: style {'·'.join(PART_STYLES)} 은 parts(부문)가 필요하고, 다른 스타일은 parts 를 쓰지 않는다")
        if self.style in DETAIL_STYLES and not self.detail:
            raise ValueError(f"series style {self.style} 은 열 확대 인셋 전용 — island kind column_detail 로 쓴다(D-0318 §1-3)")
        if self.detail and (self.style not in (*DETAIL_STYLES, "range") or self.title is None):
            raise ValueError("series detail(열 확대 인셋)은 style dumbbell·diverging·slope·range + title")
        if self.secondary and self.style not in ("line", "step"):
            raise ValueError("series secondary(보조 축)는 line·step 만 — 막대·쌓임은 주 축")
        if self.estimate_id is not None and self.style not in ("bars", "range"):
            raise ValueError("series estimate_id 는 bars(예상 = 속빈 막대)·range(컨센서스 = 속빈 점)만")
        if not self.total and self.style != "stack":
            raise ValueError("series total false 는 stack 만(합계 층)")
        if self.accent is not None:
            ok = {"latest", "total", "none"} | {p.label for p in self.parts}
            if self.style not in ("bars", "range", *PART_STYLES) or self.accent not in ok or (self.accent == "total" and self.style != "stack"):
                raise ValueError(f"series accent {self.accent!r}: bars 는 latest·none, stack 은 latest·total·none·부문 label, "
                                 f"dumbbell·diverging 은 none·부문 label({sorted(ok)}) 만")
        return self

    def record_ids(self) -> list[str]:
        return ([self.series_id] + ([self.upper_id] if self.upper_id else []) + [i for p in self.parts for i in p.ids]
                + ([self.estimate_id] if self.estimate_id else []))


class DeclaredLeg(BaseModel):
    """v7.4.0 D-0229 §2.5(UF-112) — 신고 목적지와 실제 목적지가 다른 항해(굴절 항로). pts 의 bend_index 번째 점이 꺾임점(신고지 앞바다).
    꺾임점까지 = muted 점선 + label, 뒤 = 이벤트 col 실선. 꺾임점은 연출이 pts(path)에 직접 준다 — 항적을 지어내지 않는다."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1)          # 예 "신고: 니가타"
    bend_index: int = Field(ge=1)
    place: Optional[str | LonLat] = None      # 신고지(지명 사전 이름 또는 lon/lat) — 기록용


class RouteEvent(_Event):
    DROP_NONE: ClassVar[tuple[str, ...]] = ("flow",)   # v7.4.0 UF-401 — 안 쓰면 dict 옛 모양

    type: Literal["route"]
    pts: list[LonLat] = Field(min_length=2)
    grow: float
    col: ColorName
    ship: bool = False
    dashed: bool = False
    glow_only: bool = False
    label: str = ""
    declared: Optional[DeclaredLeg] = None   # v7.4.0 D-0229 §2.5(UF-112)
    # v7.4.0 UF-400·UF-401(영상 분석 D3) — 관계·영향이 한쪽으로 흐르는 선(지원·지시·자금): 다 그려진 선 위를 점들이 출발 → 도착으로 흐른다
    flow: Optional[bool] = Field(default=None, description="true = 선이 다 그려진 뒤 점들이 출발→도착으로 흐름(관계·영향의 방향). 이동 경로·항로엔 쓰지 않는다")

    @model_validator(mode="after")
    def _bend(self) -> "RouteEvent":
        if self.declared is not None and not (1 <= self.declared.bend_index <= len(self.pts) - 2):
            raise ValueError(f"route declared.bend_index {self.declared.bend_index} 는 안쪽 점(1~{len(self.pts) - 2}) — 꺾임점은 출발·도착 사이")
        return self


class TankerLoopEvent(_Event):
    type: Literal["tanker_loop"]
    pts: list[LonLat] = Field(min_length=2)


class BarrierEvent(_Event):
    type: Literal["barrier"]
    p0: LonLat
    p1: LonLat
    label: str


class ShipsEvent(_Event):
    type: Literal["ships"]
    box: tuple[float, float, float, float]  # lon0, lon1, lat0, lat1
    n: int = Field(gt=0)
    seed: int


class BoomEvent(_Event):
    type: Literal["boom"]
    lon: float
    lat: float


class FlightOrigin(BaseModel):
    """출발 위치 — 공격국 영토 안 개략 중심(사용자 결정 D232 U3-a). 점·라벨로 그리지 않는다(발광만)."""

    model_config = ConfigDict(extra="forbid")

    lon: float
    lat: float


class FlightInset(BaseModel):
    """착탄 지점 위성 인셋 — 미디어 레지스트리 kind inset 만(load_project 가 검사)."""

    model_config = ConfigDict(extra="forbid")

    mid: str = Field(min_length=1)
    side: Literal["right", "left", "up", "down", "up_left", "up_right", "down_left", "down_right"] = "up"   # 대각 = v7.4.0(카드·마커 피하기)
    hold_until: Optional[float] = None   # v7.4.0 D-0229 §2.7(UF-107) — 인셋을 이 시각(앵커)까지 유지. 이벤트 t1 ≥ hold_until
    place: Optional[str] = None          # v7.4.0 — 같은 장소를 말하는 문장 동안 유지(rules flight.inset.hold_same_place). 자막에 나오는 이름 그대로
    fallback_reason: Optional[str] = None   # v7.4.0 D-0240 후속 — 기본(rules media_beats.inset_preferred_license)이 아닌 타일을 쓰는 사유


class FlightEvent(_Event):
    """v7.3.0 back_and_forth D-0206 — 출발 발광 → 비행(아이콘·점선 꼬리선) → 착탄 링(boom 과 같은 링) → 위성 인셋(선택).
    착탄 시각 = t0 + rules flight.dur_sec(코드 계산 — 연출은 쓰지 않는다, P8). 비행 시간은 거리와 무관(개략 표현)."""

    DROP_NONE: ClassVar[tuple[str, ...]] = ("inset", "formation")   # v7.4.0 UF-900 R7a — 편대 없으면 dict 옛 모양

    type: Literal["flight"]
    kind: Literal["drone", "missile", "jet", "bomber", "fighter"]   # bomber·fighter = v7.4.0 UF-900 R7a(rules flight.icon.shapes)
    origin: FlightOrigin
    lon: float = Field(description="표적 경도")
    lat: float = Field(description="표적 위도")
    col: Accent = "amber"
    impact: bool = True
    inset: Optional[FlightInset] = None
    # v7.4.0 back_and_forth D-0316 ① — 이 비행이 그리는 특정 타격의 원고 claim id(intake/claims.json, 원고 문장이 인용한 것).
    # 비행은 출처 있는 특정 타격에만 — 없으면 checks [flight-unsourced] hard. 총괄 문장 구간은 날짜 있는 마커로
    claim: Optional[str] = Field(default=None, min_length=1)
    # v7.4.0 UF-900 R7a — 레퍼런스 실측(benchmark_wartech_2026-11-17.md §2.7). 기본값(glyph·1대·편대 없음)은 dict 에 남기지 않는다(옛 모양·조각 캐시 키 그대로)
    look: Literal["glyph", "model"] = Field(default="glyph", description="model = 위에서 본 작은 회색 기체(그림자·비행운) — 폭격·공습 편대처럼 기체 자체를 보일 때. glyph = 색 부호(드론·미사일)")
    count: int = Field(default=1, ge=1, description="함께 나는 기체 수(출처 있는 숫자 — claim 이 말하는 대수). 1 보다 크면 formation 필수. 상한 rules flight.formation.max_count")
    formation: Optional[Literal["vee", "line", "echelon"]] = Field(default=None, description="count > 1 일 때만 — 편대 모양(개략, 측량 위치 아님)")

    @model_validator(mode="after")
    def _long_enough(self) -> "FlightEvent":
        F = load_rules().flight  # noqa: N806
        if self.count > F.formation.max_count:
            raise ValueError(f"[flight-count] count {self.count} > rules flight.formation.max_count {F.formation.max_count}")
        if (self.count > 1) != (self.formation is not None):
            raise ValueError(f"[flight-formation] count {self.count} — count > 1 이면 formation(vee·line·echelon)이 필요하고, 1 대면 formation 을 쓰지 않는다")
        if self.inset is not None and self.inset.hold_until is not None and self.inset.hold_until > self.t1:
            raise ValueError(f"[flight-inset-hold] inset.hold_until {self.inset.hold_until:.2f} > 이벤트 t1 {self.t1:.2f} — end 를 hold_until 뒤로")
        need = F.dur_sec + F.impact_sec + (F.inset.hold_sec if self.inset else 0.0)
        if self.t1 - self.t0 < need:
            raise ValueError(f"[flight-too-short] t1 - t0 = {self.t1 - self.t0:.2f}초 < 비행 {F.dur_sec} + 착탄 {F.impact_sec}"
                             f"{f' + 인셋 {F.inset.hold_sec}' if self.inset else ''} = {need:.2f}초 (잘라 그리지 않는다, P6)")
        return self

    @model_serializer(mode="wrap")
    def _dump(self, handler: SerializerFunctionWrapHandler) -> dict:
        d = handler(self)
        if d.get("look") == "glyph":   # v7.4.0 UF-900 R7a — 기본값 칸은 dict 에서 뺀다(옛 비행 dict·렌더·조각 캐시 키 무변경)
            d.pop("look")
        if d.get("count") == 1:
            d.pop("count")
        return d


class CountryEvent(_Event):
    """국가 강조. fill color = 단색 채움(col·a), fill flag = 국기 채움(v7.4.0 UF-900 R2 — 국기를 나라 외곽 상자에 늘려 나라 모양으로 자르고
    지형을 비치게, 흰 윤곽·들뜸 그림자. 수치 = rules flag_fill). 분쟁 지역도 국기 채움 가능(사용자 결정 UF-901 — 막는 검사 없음)."""

    DROP_NONE: ClassVar[tuple[str, ...]] = ("col", "a", "flag")   # 단색 채움 dict = 옛 모양(국기 칸 없음), 국기 채움 dict 엔 col·a 없음

    type: Literal["country"]
    codes: list[str] = Field(min_length=1)
    fill: Literal["color", "flag"] = Field(default="color", description="flag = 문장이 말하는 그 나라를 국기로 채워 강조(한 화면 두세 나라까지, col·a 안 씀)")
    col: Optional[ColorName] = Field(default=None, description="fill color 이면 필수")
    a: Optional[float] = Field(default=None, ge=0, le=1, description="fill color 이면 필수")
    flag: Optional[str] = Field(default=None, min_length=1, description="fill flag 이면 필수 — 국기 자산 이름(예 ir = assets/flags/ir_4x3.png). codes 가 여럿이면 그 합집합을 한 국기로")

    @model_validator(mode="after")
    def _fill(self) -> "CountryEvent":
        if self.fill == "flag":
            if self.flag is None:
                raise ValueError("country fill flag: flag(국기 자산 이름)가 필요하다")
            if self.col is not None or self.a is not None:
                raise ValueError("country fill flag: col·a 를 쓰지 않는다(국기 색·불투명 — rules flag_fill)")
        else:
            if self.col is None or self.a is None:
                raise ValueError("country fill color: col·a 가 필요하다")
            if self.flag is not None:
                raise ValueError("country fill color: flag 를 쓰지 않는다 — 국기 채움은 fill: flag")
        return self

    @model_serializer(mode="wrap")
    def _dump(self, handler: SerializerFunctionWrapHandler) -> dict:
        d = handler(self)
        if d.get("fill") == "color":   # 단색 채움 dict = v7.4.0 R2 이전과 같은 모양(렌더·조각 캐시 키 무변경)
            d.pop("fill")
        return d


class AreaItem(BaseModel):
    """area 항목 하나 — 주 code·색·강도·상태·등장 지연(v7.4.0 D-0290 §3-2). 픽셀·알파 수치는 없다(P8, rules area)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(pattern=r"^[A-Z]{2}-[A-Z0-9]{1,3}$")   # ISO 3166-2(예 US-TX)
    col: Accent
    band: Literal["lean", "solid", "landslide"]
    status: Literal["called", "counting"]
    delay: float = Field(default=0.0, ge=0)   # t0 기준 초(동→서 차례 등장)


class AreaEvent(_Event):
    """v7.4.0 D-0290 §3 — 1급 행정구역(주) 채움. src 출처 줄 필수, race 는 data/state_results.yaml 대조 키(checks [area-*])."""

    type: Literal["area"]
    country: str = Field(pattern=r"^[A-Z]{2}$")
    race: Literal["senate", "governor"]
    src: str = Field(min_length=1)
    items: list[AreaItem] = Field(min_length=1)

    @model_validator(mode="after")
    def _src(self) -> "AreaEvent":
        if not self.src.strip():
            raise ValueError("[area-src-missing] area src(출처 줄)가 비었다")
        bad = [i.code for i in self.items if not i.code.startswith(self.country + "-")]
        if bad:
            raise ValueError(f"[area-code-missing] {self.country} 밖 code: {bad}")
        return self


class BarsRow(BaseModel):
    """v7.4.0 D-0303 §3(UF-179) — 후보 한 줄. 이름·정당색·득표율은 data/state_results.yaml 과 같아야 한다([bars-data-mismatch])."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    col: Literal["dem", "rep", "muted"]
    pct: float = Field(ge=0, le=100)


class BarsEvent(_Event):
    """v7.4.0 back_and_forth D-0303 §3(사용자 의견 UF-179 "주별 선거 결과 … 막대그래프로 직관적으로") — 지도 위 후보별 득표율 막대 상자.
    막대 길이 = pct/100 × 막대 폭(모든 주 같은 축척 — 한 세계, UF-135·138). 자리 = side(rules bars.side_order 로 화면 안 첫 자리, 픽셀 금지).
    src 출처 줄 필수, race·code·status 는 데이터 파일 대조 키(checks [bars-*])."""

    type: Literal["bars"]
    lon: float
    lat: float
    side: Literal["right", "left", "below", "above"] = "right"
    race: Literal["senate", "governor"]
    code: str = Field(pattern=r"^[A-Z]{2}-[A-Z0-9]{1,3}$")
    status: Literal["called", "counting"]
    src: str = Field(min_length=1)
    rows: list[BarsRow] = Field(min_length=2, max_length=3)

    @model_validator(mode="after")
    def _src(self) -> "BarsEvent":
        if not self.src.strip():
            raise ValueError("[bars-src-missing] bars src(출처 줄)가 비었다")
        return self


class BadgeEvent(_Event):
    """뱃지. 지도 앵커 lon·lat, 또는 시간축 앵커 date·lane(v4.4.0 D-0090 작업 4 — 배치 슬롯이 시간축에서 date·lane 을 돌려준다). 한 쌍만."""

    DROP_NONE: ClassVar[tuple[str, ...]] = ("lon", "lat", "date", "lane", "over_panel", "screen", "pulse", "mark", "mark_t", "emblem")   # 쓰지 않은 앵커 쌍·패널 위 자리·신호는 dict 에 남기지 않는다(지도 뱃지 dict = v4.3.0 과 같음)

    type: Literal["badge"]
    lon: Optional[float] = None
    lat: Optional[float] = None
    date: Optional[str] = None
    lane: Optional[str] = None
    kind: Literal["person", "flag", "emblem"]
    pid: Optional[str] = Field(default=None, description="kind person 이면 필수")
    flag: Optional[str] = Field(default=None, description="kind person·flag 이면 필수 — person 은 초상 바탕 국기 ISO 2자")   # v5.21.1 LLM-AP-018
    img: Optional[str] = Field(default=None, description="kind emblem 이면 img 또는 emblem 중 하나")
    emblem: Optional[str] = Field(default=None, min_length=1, description="kind emblem — 유물 근거 진영 휘장 재작도 키(assets/emblems/registry.json reconstructions, 코드 벡터). img 와 함께 쓰지 않는다(v7.4.0 D-0608 §1-3)")
    R: Optional[float] = None        # v4.8.0 D-0101 §1 — 없으면 인물은 적응 크기, 국기·휘장은 rules badge.R_other(옛 기본 30 리터럴)
    label: str = ""
    role: Optional[str] = None
    accent: Accent = "gold"
    side: Optional[Literal["right"]] = None
    over_panel: Optional[bool] = None                     # v4.8.0 D-0104 D2(c) — 배치 슬롯(panel_badge)이 채운다: 패널 층 위, 화면 고정
    screen: Optional[tuple[float, float]] = None
    # v7.4.0 UF-400·UF-401(영상 분석 D1·D9·D10) — 뱃지 신호. 뱃지는 머물고 신호만 더한다(다시 띄우지 않는다)
    pulse: Optional[list[float]] = Field(default=None, description="재언급 시각 목록(word 앵커) — 그 순간 고리가 퍼진다. 뱃지 [t0, t1] 안")
    mark: Optional[Literal["strike", "question"]] = Field(default=None, description="strike = 숙청·사망 사실 문장의 붉은 X, question = 의문·미확인의 '?' 말풍선")
    mark_t: Optional[float] = Field(default=None, description="표시 시각(word 앵커). 없으면 t0")

    @model_validator(mode="after")
    def _cues(self) -> "BadgeEvent":
        out = [p for p in (self.pulse or []) if not self.t0 <= p <= self.t1]
        if out:
            raise ValueError(f"badge pulse {out} 가 뱃지 구간 [{self.t0}, {self.t1}] 밖")
        if self.mark_t is not None and (self.mark is None or not self.t0 <= self.mark_t <= self.t1):
            raise ValueError("badge mark_t 는 mark 가 있을 때만, 뱃지 구간 안")
        return self

    @model_validator(mode="after")
    def _anchor(self) -> "BadgeEvent":
        geo = (self.lon is not None, self.lat is not None)
        tl = (self.date is not None, self.lane is not None)
        if self.over_panel and self.screen is not None and not any(geo) and not any(tl):
            return self   # v5.1.0 D-0123 — backdrop 무대 화면 고정 뱃지(앵커 없음, 배치 슬롯이 채운다)
        if not ((all(geo) and not any(tl)) or (all(tl) and not any(geo))):
            raise ValueError("badge 앵커는 lon·lat(지도) 또는 date·lane(시간축) 중 한 쌍 — 시간축에서는 place 슬롯을 쓴다")
        if self.date is not None and not DATE_ISO_RE.match(self.date):
            raise ValueError(f"badge date 는 YYYY-MM-DD: {self.date!r}")
        return self

    @model_validator(mode="after")
    def _kind_fields(self) -> "BadgeEvent":
        if self.kind == "emblem":   # v7.4.0 D-0608 §1-3 — 래스터 휘장(img) 또는 재작도 휘장(emblem) 정확히 하나
            if (self.img is None) == (self.emblem is None):
                raise ValueError("badge kind=emblem 은 img(휘장 레지스트리) 또는 emblem(재작도 reconstructions) 중 정확히 하나")
            return self
        if self.emblem is not None:
            raise ValueError(f"badge emblem(재작도)은 kind emblem 에서만 — 받은 kind {self.kind}")
        need = {"person": ("pid", "flag"), "flag": ("flag",)}[self.kind]
        missing = [f for f in need if getattr(self, f) is None]
        if missing:
            raise ValueError(f"badge kind={self.kind} 에 필요한 필드 없음: {missing}")
        return self


class CutoutEvent(_Event):
    """지도 컷아웃 — 이미지·라벨·출처 줄은 미디어 레지스트리에서만(D-0036, 15 P3)."""

    type: Literal["cutout"]
    mid: str
    lon: float
    lat: float
    w: float


# ------------------------------------------------------------------ 화면 레이어
class DipEvent(_Event):
    type: Literal["dip"]
    under: bool = False


class CascadeItem(BaseModel):
    """겹침 카드 카드 하나 — at = 등장 시각(앵커는 direction 이 초로 푼다). flag = 국기 코드(좌상단 원). 문구는 원고 문장의 사실만."""

    model_config = ConfigDict(extra="forbid")

    at: float
    flag: str
    date: str = Field(min_length=1)
    title: str = Field(min_length=1)
    line: Optional[str] = None
    accent: Accent = "gold"


class CascadeEvent(_Event):
    """v5.2.0 겹침 카드(cascade — 사용자 제안·재구성 2026-10-01, v5.3.0 D-0139 채택 — 사용자 결정 D116·D117). 지도 배경은 고정한 채 사건 카드를 왼쪽부터 비스듬히 겹쳐 쌓는다.
    지금 말하는 사건 = 맨 앞·크게, 언급이 지나간 사건 = 뒤로 물러나 작아지고 앞 카드에 덮여 국기·날짜만 보인다(engine/cascade.py).
    items 는 at 오름차순. 뒤 카드가 rules cascade.max_back 을 넘으면 가장 오래된 카드가 왼쪽으로 밀려 나간다."""

    type: Literal["cascade"]
    items: list[CascadeItem] = Field(min_length=1)

    @model_validator(mode="after")
    def _items(self) -> "CascadeEvent":
        ats = [i.at for i in self.items]
        if ats != sorted(ats):
            raise ValueError("cascade items 는 at 오름차순이어야 한다(왼쪽부터 쌓인다)")
        if not (self.t0 - 0.05 <= ats[0] and ats[-1] <= self.t1):
            raise ValueError(f"cascade items at {ats[0]:.2f}~{ats[-1]:.2f} 가 이벤트 구간 {self.t0:.2f}~{self.t1:.2f} 밖")
        return self


class QuoteSource(BaseModel):
    """v7.4.0 back_and_forth D-0617 ① — 고대 사료 인용의 출처(초상·국기 대신). 화면 문구는 코드가 만든다:
    작은 줄 = original, 맨 아래 = "{author} 『{work}』 {locator} · {translator} 영역({translation}, {translation_license})에서 옮김"."""

    model_config = ConfigDict(extra="forbid")
    author: str = Field(min_length=1)               # 예: 폴리비오스
    work: str = Field(min_length=1)                 # 예: 역사
    locator: str = Field(min_length=1)              # 예: III.117.1
    original: str = Field(min_length=1)             # 원문(라틴·그리스) 또는 PD 영역본 문장 그대로
    translator: str = Field(min_length=1)           # 예: W. R. Paton
    translation: str = Field(min_length=1)          # 영역본 연도·판(예: 1922)
    translation_url: str = Field(min_length=1)
    translation_license: str = Field(min_length=1)  # 예: 퍼블릭 도메인


class QuoteEvent(_Event):
    """v5.4.0 인물 발언 인용(정규 — 사용자 결정 2026-10-02, engine/quote.py). 오른쪽 위 카드 대신
    지도 위 덮개 + 가운데 초상(pid, 없으면 국기) + 세리프 인용문(따옴표는 코드가 그린다 — text 에 넣지 않는다) + 작은 이름·매체·날짜."""

    type: Literal["quote"]
    pid: Optional[str] = None          # 인물 엔티티(초상). 없으면 flag 원
    flag: Optional[str] = None         # 인물 뱃지 바탕 국기 / pid 없을 때 국기 원. source 가 없으면 필수
    source: Optional[QuoteSource] = None   # v7.4.0 D-0617 ① — 고대 사료 인용(초상·국기 없이). flag·pid 와 함께 쓰지 않는다
    speaker: str = Field(min_length=1)
    role: Optional[str] = None
    text: str = Field(min_length=1, description="따옴표(“”\"「」)를 넣지 않는다 — 코드가 그린다. 이 인용이 걸린 문장의 화면 원고에 있는 문구를 그대로(원고에 없는 말·다른 번역 금지, 검사 quote_in_script)")   # v5.21.1 LLM-AP-018
    src: Optional[str] = None          # 매체(예: 로이터)
    date: Optional[str] = None         # 화면 날짜(예: 2026. 10. 01)
    accent: Accent = "gold"
    pos: Literal["center", "upper", "lower"] = "center"   # v5.3.1 — 맞선 인용: A = upper(왼쪽 위), B = lower(오른쪽 아래)

    @model_validator(mode="after")
    def _no_marks(self) -> "QuoteEvent":
        if any(c in self.text for c in "“”\"「」"):
            raise ValueError("quote text 에 따옴표를 넣지 않는다 — 코드가 그린다")
        if self.source is not None and (self.flag is not None or self.pid is not None):
            raise ValueError("quote source(고대 사료) 와 flag·pid(현대 발언 초상·국기)를 함께 쓰지 않는다 — 고대 저자에 국기는 지어낸 표지(D-0617 ①)")
        if self.source is None and self.flag is None:
            raise ValueError("quote 는 flag(국기·초상 바탕) 또는 source(고대 사료 출처) 중 하나가 필요하다")
        return self


class MediaSpot(BaseModel):
    """v7.4.0 UF-400·UF-401(영상 분석 D15) — 사진·영상 속 한 사람을 가리키는 점선 원. x·y = 그림 안 중심(폭·높이 비율 0~1), r = 반지름(그림 폭 비율).
    dim = 원 밖을 어둡게(화면 덮개 — 원본 화소 가공 아님). t = 나타나는 시각(word 앵커, 없으면 이벤트 t0)."""

    model_config = ConfigDict(extra="forbid")

    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    r: float = Field(gt=0, le=0.5)
    dim: bool = False
    t: Optional[float] = None


class PhotoEvent(_Event):
    """사진 카드 — 파일·캡션·출처 줄은 미디어 레지스트리에서만. 연출이 문자열을 주면 모델 오류(extra=forbid, D-0036)."""

    DROP_NONE: ClassVar[tuple[str, ...]] = ("spot",)   # v7.4.0 UF-401 — 안 쓰면 dict 옛 모양

    type: Literal["photo"]
    mid: str
    # v7.4.0 D-0327(UF-201) — 이 사진이 보여 주는 문장 대상(용어). 레지스트리 main_subject 에 있어야 한다. age_reason = 오래된 사진을 쓰는 이유([photo-age])
    for_: Optional[str] = Field(default=None, alias="for", min_length=1)
    age_reason: Optional[str] = Field(default=None, min_length=4)
    x: Optional[float] = None      # 없으면 배치 슬롯 기본값(engine.placement, rules placement.auto_media — 14 §10.3-5)
    y: Optional[float] = None
    w: Optional[float] = None
    spot: Optional[MediaSpot] = Field(default=None, description="사진 속 한 사람 점선 원 {x, y, r(그림 비율), dim, t}")

    @model_validator(mode="after")
    def _xyw_together(self) -> "PhotoEvent":
        if len({self.x is None, self.y is None, self.w is None}) != 1:
            raise ValueError("photo x·y·w 는 모두 주거나 모두 비운다")
        return self


class ClipEvent(_Event):
    DROP_NONE: ClassVar[tuple[str, ...]] = ("spot",)   # v7.4.0 UF-401 — 안 쓰면 dict 옛 모양

    type: Literal["clip"]
    mid: str
    role: Literal["main", "broll"] = "main"   # v7.4.0 D-0274 §2① — main = 주 요소(액자 clip_frame·원음), broll = 현장 보조(구석 슬롯)
    frame: Optional[Literal["clip_frame"]] = None   # v7.4.0 D-0274 §2① — 코드(engine.placement)가 main 클립에 붙이는 액자 슬롯 표시. 연출이 쓰지 않는다
    spot: Optional[MediaSpot] = Field(default=None, description="영상 속 한 사람 점선 원 {x, y, r(그림 비율), dim, t}")   # v7.4.0 UF-401
    audio: Optional[Literal["main", "broll"]] = None   # v7.4.0 D-0276 — 원음 이득을 배치 role 과 따로: None=role 과 같게, broll=현장음(발언이 아닌 전투·현장 영상을 액자(main)로 크게 보이되 소리는 낮게, geo strikes)
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None

    @model_validator(mode="after")
    def _xyw_together(self) -> "ClipEvent":
        if len({self.x is None, self.y is None, self.w is None}) != 1:
            raise ValueError("clip x·y·w 는 모두 주거나 모두 비운다")
        return self


class BackdropEvent(_Event):
    """backdrop 무대 배경 사진(v5.1.0 D-0121 §B·D-0123) — img = 미디어 레지스트리 id(kind photo·rights_clear). 연출이 장면마다 고른다(P8).
    블러·dim·crossfade 수치는 rules stage_backdrop. 캡션 바 없음(장식), 크레딧은 credits.yaml media 참조."""

    type: Literal["backdrop"]
    img: str = Field(min_length=1)
    # v7.4.0 감독 D621 ②(D616 ③④ — 지하철·아파트 사진이 개관·쟁점 막 배경) — 이 배경이 보여 주는 장면 주제(용어). 레지스트리 main_subject 에 있어야 한다
    for_: Optional[str] = Field(default=None, alias="for", min_length=1)


class IslandEvent(_Event):
    """아일랜드(v5.1.0 D-0123 §1·D-0126 Q1 A) — backdrop 무대 위 내용물 상자. kind chart = 시간축 뷰포트(카메라 = stage: timeline 숏).
    box = rules island.boxes 이름(연출은 픽셀을 다루지 않는다 — place 는 배치 슬롯 키라 쓰지 않는다). 사진·기사·패널·프리미티브 아일랜드는 각자의 이벤트 타입이다."""

    type: Literal["island"]
    kind: Literal["chart", "column_detail", "structure"]   # structure = v7.4.0 D-1003 §3(구성 무대 뷰포트 — 카메라 = stage: structure 숏)
    box: str = "center"
    # v7.4.0 D-0318·D-0319 ④ — kind column_detail(열 확대 인셋): 차트 아일랜드 안 lane 의 한 분기 열을 가리키는 인셋. 값은 레코드에서만.
    # style dumbbell(전분기→이번)·diverging(전년 동기 대비 %)·slope(1년 전→지금 값 — 구성비는 외부 매출 분모가 공시에 있을 때만, D-0320)·range(가이던스 범위 + 컨센서스 점).
    # 열 = series_id 레코드의 마지막 분기(range 는 아래 끝 레코드의 분기). title = 머리 줄 이름(분기·단위는 코드가 붙인다)
    lane: Optional[str] = None
    style: Optional[Literal["dumbbell", "diverging", "slope", "range"]] = None
    series_id: Optional[str] = None
    parts: list[StackPart] = Field(default_factory=list)
    upper_id: Optional[str] = None
    estimate_id: Optional[str] = None
    accent: Optional[str] = Field(default=None, min_length=1)
    title: Optional[str] = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _box(self) -> "IslandEvent":
        boxes = load_rules().island.boxes
        if self.box not in boxes:
            raise ValueError(f"island box {self.box!r} 가 rules island.boxes {sorted(boxes)} 에 없다")
        detail = (self.lane, self.style, self.series_id, self.title)
        if self.kind in ("chart", "structure"):
            if any(v is not None for v in detail) or self.parts or self.upper_id or self.estimate_id or self.accent:
                raise ValueError(f"island kind {self.kind} 는 lane·style·series_id·parts·upper_id·estimate_id·accent·title 을 쓰지 않는다(column_detail 전용)")
            return self
        if any(v is None for v in detail):
            raise ValueError("island column_detail 은 lane·style·series_id·title 이 필요하다")
        if (self.style in DETAIL_STYLES) != bool(self.parts):
            raise ValueError("column_detail dumbbell·diverging·slope 는 parts 가 필요하고, range 는 parts 를 쓰지 않는다")
        if (self.style == "range") != (self.upper_id is not None):
            raise ValueError("column_detail range 는 upper_id(위 끝)가 필요하고, 다른 스타일은 쓰지 않는다")
        if self.estimate_id is not None and self.style != "range":
            raise ValueError("column_detail estimate_id(컨센서스 점)는 range 만")
        if self.accent is not None and self.accent not in {"none", *(p.label for p in self.parts)}:
            raise ValueError(f"column_detail accent {self.accent!r}: none · 부문 label 만")
        return self


class RankEvent(_Event):
    """구성 무대 순위 막대 층(v7.4.0 back_and_forth D-1003 §3) — 구성 아일랜드(island kind structure) 안에서만 그린다.
    layer = bars(막대·이름·금액) · prior(전년 속빈 눈금) · delta(±증감률·감소 행 손실 면) · focus(row 하나 accent). 값은 무대 레코드에서만(P8)."""

    type: Literal["rank"]
    layer: Literal["bars", "prior", "delta", "focus", "total"]   # total = v7.4.0 D-1009 — 머리 줄 오른쪽 총지출 "820.9조 · +12.8% · 2018~26 연평균 +6.8%"
    row: Optional[str] = Field(default=None, min_length=1)
    metric: Optional[Literal["amount", "rate"]] = None   # v7.4.0 D-1008 — focus 초점 라벨의 큰 숫자: amount = +증감액, rate = +증감률(문장이 말하는 쪽)
    compare: Optional[Literal["other", "avg"]] = None    # v7.4.0 D-1009 — 초점 작은 줄: other(기본) = 다른 쪽 숫자, avg = 예년(레코드 avg_growth) 연평균
    # v7.4.0 감독 지시(02:06Z, R-0615 뒤) — 초점 작은 줄을 그 문장이 말한 분야 안 사업 숫자로(예 SOC "고속도로 1조 239억 → 8,189억").
    # 원고 문장·claims 의 숫자만 쓴다(연출이 새 숫자를 만들지 않는다). compare 와 함께 쓸 수 없다
    note: Optional[str] = Field(default=None, min_length=1, max_length=40)

    DROP_NONE: ClassVar[tuple[str, ...]] = ("row", "metric", "compare", "note")

    @model_validator(mode="after")
    def _row(self) -> "RankEvent":
        if (self.layer == "focus") != (self.row is not None) or (self.layer == "focus") != (self.metric is not None):
            raise ValueError("rank row·metric 은 focus 층에만, focus 층은 row·metric 이 필요하다")
        if self.compare is not None and self.layer != "focus":
            raise ValueError("rank compare 는 focus 층에만")
        if self.note is not None and (self.layer != "focus" or self.compare is not None):
            raise ValueError("rank note 는 focus 층에만, compare 와 함께 쓸 수 없다")
        return self


class ArticleEvent(_Event):
    """기사 프레스 v2(v5.1.0 D-0121 §C) — 매체·날짜·원문/번역 헤드라인·부제는 레지스트리(kind article)에서만."""

    type: Literal["article"]
    mid: str
    theme: Optional[Literal["dark", "light"]] = None   # v5.1.0 D-0121 §C — 없으면 rules article_card.theme_default. 연출이 고른다(P8)
    press: Optional[str] = None                         # 프레스 사진(미디어 레지스트리 photo·rights_clear). 없으면 블러 무대 폴백

    DROP_NONE: ClassVar[tuple[str, ...]] = ("theme", "press")


class PostEvent(_Event):
    """X 게시물 카드(v3.2.0, 18 §5) — 계정명·핸들·시각·번역·검증 라벨은 프로젝트 `intake/sources.json` 에서만(D25와 같은 원칙).
    연출은 소스 id·형광펜 구절·원문 한 줄 여부·자리만 정한다."""

    type: Literal["post"]
    src: str = Field(pattern=r"^src_x_[a-z0-9_]+$")
    hl: Optional[str] = None             # 번역문 안 핵심 구절(부분 문자열)
    quote: bool = False                  # 원문 한 줄(15단어 미만일 때만)
    at: Literal["card", "panel"] = "card"


# ------------------------------------------------------------------ 패널 (문구 = 데이터, D25)
class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TimedText(_Strict):
    text: str
    t0: float
    t1: float


class _Primitive(_Event):
    """프리미티브 봉투(v4.2.0, 20 §4.2) — 데이터 필드는 engine/primitives/<id>.py SCHEMA. 모델은 engine.primitives.event_model 이 합친다."""

    type: Literal["primitive"]
    id: str


class ChartAxisMeta(_Strict):
    """정직성 메타 덮어쓰기(v4.3.0 D-0087 보정 2) — 막대·이중 축·로그 척도처럼 지금 렌더러가 없는 축 성질을 선언한다.
    값이 있는 필드만 engine.honesty.ChartMeta 를 덮는다. 새 수치 패널은 이 메타로 정직성 검사를 받는다."""

    kind: Optional[str] = None
    baseline: Optional[float] = None
    axes: Optional[Literal[1, 2]] = None
    axis_labels: Optional[list[str]] = None
    axis_colors: Optional[list[ColorName]] = None
    log_scale: Optional[bool] = None
    log_label: Optional[bool] = None
    unit_label: Optional[str] = None


class _Panel(_Event):
    DROP_NONE: ClassVar[tuple[str, ...]] = ("chart",)   # 없으면 dict 에 남기지 않는다(기존 패널 dict = v4.2.0 과 같음)

    type: Literal["panel"]
    title: str
    chart: Optional[ChartAxisMeta] = None   # v4.3.0 D-0087 — 정직성 메타(선택)


class RelationNode(_Strict):
    """관계 패널 노드 = 뱃지 하나. group 이 배치 열을 정한다(요구자 한쪽, 대상 세로 열 — 08 §3 규칙 3)."""

    id: str
    group: Literal["source", "target"]
    kind: Literal["person", "flag", "emblem"]
    pid: Optional[str] = None
    flag: Optional[str] = None
    img: Optional[str] = None
    label: str
    role: Optional[str] = None
    accent: Accent = "muted"

    @model_validator(mode="after")
    def _kind_fields(self) -> "RelationNode":
        need = {"person": ("pid", "flag"), "flag": ("flag",), "emblem": ("img",)}[self.kind]
        missing = [f for f in need if getattr(self, f) is None]
        if missing:
            raise ValueError(f"relation node kind={self.kind} 에 필요한 필드 없음: {missing}")
        return self


def _edge_style(v: str) -> str:
    styles = load_rules().panels.relation.styles
    if v not in styles:
        raise ValueError(f"관계선 스타일 {v!r} 는 rules panels.relation.styles 에 없다: {sorted(styles)}")
    return v


EdgeStyle = Annotated[str, AfterValidator(_edge_style)]


class RelationEdge(_Strict):
    src: str
    dst: str
    style: EdgeStyle


class RelationStateChange(_Strict):
    """선 하나의 상태 변화 — at 은 단어 앵커 시각(at_word, 08 §3 규칙 5)."""

    src: str
    dst: str
    at: float
    style: EdgeStyle
    label: str = ""


class RelationQuote(_Strict):
    text: str
    t0: float
    t1: float
    at: Literal["bottom", "source"]


class PanelRelation(_Panel):
    """관계 패널(08 §3·§11-2). v3 P_refusal 은 이 모델의 한 인스턴스다."""

    kind: Literal["relation"]
    subtitle: Optional[str] = None
    nodes: list[RelationNode] = Field(min_length=2)
    edges: list[RelationEdge] = Field(min_length=1)
    state_changes: list[RelationStateChange] = Field(default_factory=list)
    edge_label: Optional[str] = None
    quotes: list[RelationQuote] = Field(default_factory=list)

    @model_validator(mode="after")
    def _refs(self) -> "PanelRelation":
        ids = [n.id for n in self.nodes]
        if len(set(ids)) != len(ids):
            raise ValueError(f"relation 노드 id 중복: {ids}")
        pairs = {(e.src, e.dst) for e in self.edges}
        for e in self.edges:
            for end in (e.src, e.dst):
                if end not in ids:
                    raise ValueError(f"relation 선 끝 {end!r} 가 노드에 없다")
        for c in self.state_changes:
            if (c.src, c.dst) not in pairs:
                raise ValueError(f"상태 변화 {c.src}→{c.dst} 에 해당하는 선이 없다")
        if any(q.at == "source" for q in self.quotes) and not any(n.group == "source" for n in self.nodes):
            raise ValueError("quote at=source 인데 source 노드가 없다")
        return self


class FlagLabel(_Strict):
    flag: str
    label: str


class StatementJoiner(_Strict):
    flag: str
    label: str
    role: str
    t_join: float


class PanelStatement(_Panel):
    kind: Literal["statement"]
    subtitle: Optional[str] = None
    signers: list[FlagLabel] = Field(min_length=1)
    joiner: StatementJoiner


class TimelineBand(_Strict):
    start: str
    end: str
    label: str
    col: ColorName
    t_show: float


class TimelineItem(_Strict):
    date: str
    label: str
    col: ColorName
    side: Optional[Literal[-3, -2, -1, 1, 2, 3]] = None   # 없으면 자동 층 배치(D-0032 작업 3)
    t: float
    dim: bool = False


class PanelTimeline(_Panel):
    kind: Literal["timeline"]
    subtitle: Optional[str] = None
    start: str
    end: str
    band: Optional[TimelineBand] = None
    events: list[TimelineItem] = Field(min_length=1)


class PrecedentPerson(_Strict):
    pid: str
    flag: str
    caption: str


class PrecedentCard(_Strict):
    year: str
    title: str
    lines: list[str]
    t0: float
    hl: bool = False
    person: Optional[PrecedentPerson] = None


class PrecedentFootnote(_Strict):
    """v5.6.0 사용자 요청(2026-10-05 "해결 조약에 대한 설명이나 풋노트가 자막을 가리지 않는 선에서") — 카드 아래 작은 글씨 주석.
    sources = 근거 claim(출처 없는 수치 금지, C0). 자막 겹침·폭은 검사 panel_overflow 가 본다."""

    lines: list[str] = Field(min_length=1, max_length=2)
    t0: float
    sources: list[str] = Field(min_length=1)


class PanelPrecedent(_Panel):
    kind: Literal["precedent"]
    subtitle: Optional[str] = None
    cards: list[PrecedentCard] = Field(min_length=1, max_length=4)
    footnote: Optional[PrecedentFootnote] = None
    DROP_NONE: ClassVar[tuple[str, ...]] = (*_Panel.DROP_NONE, "footnote")   # 주석 없는 연도 카드 dict = 이전과 같음(부모 chart 유지)


class VersusItem(_Strict):
    text: str
    t: float


class VersusSide(_Strict):
    title: str
    items: list[VersusItem] = Field(min_length=1)
    src: str


class PanelVersus(_Panel):
    DROP_NONE: ClassVar[tuple[str, ...]] = (*_Panel.DROP_NONE, "layout", "half_left_from")   # v7.4.0 UF-913 — 안 쓰면 dict 옛 모양(부모 chart 유지)

    kind: Literal["versus"]
    sides: list[VersusSide] = Field(min_length=2, max_length=2)  # 양측 같은 무게(G4)
    # v7.4.0 UF-912·UF-913 — skin 무대(스튜디오·porcelain 지도)의 배치. 없으면 rules skin.panel.versus.default(axis).
    # 옛 테마 영상에서 적으면 load_project 오류(조용히 무시하지 않는다, 15 P6)
    layout: Optional[Literal["axis", "sheets", "piles"]] = Field(
        default=None, description="axis(기본) = 두 쪽 말·주장 맞세움, sheets = 두 문서·성명의 입장, piles = 논거의 수·쌓임이 요점")
    # v7.4.0 back_and_forth D-0629 §3 — 이 시각부터 두 기둥을 왼쪽 짝 자리에 위아래로 모은다(오른쪽 짝 자리 사진 카드와 함께, C0 같은 무게)
    half_left_from: Optional[float] = None


# ------------------------------------------------------------------ v2 번들 차트 (v2.5.0, D-0032 작업 5, 08 §8·§9)
class ChartProvenance(_Strict):
    """08 §9 — verified + 출처가 있으면 태그 없음. 아니면 '추정'(출처 있음) / '추정 · 출처 미기재'."""

    verification: Literal["verified", "estimated"]
    sources: list[str] = Field(default_factory=list)
    # 사실 검증 상태(C9, docs/06 §6) — 기록용. v4.5.0(D85)부터 패널에 라벨을 그리지 않는다(엔딩 카드 마지막 줄 건수만)
    claim_status: Optional[Literal["verified", "corroborated", "unverified", "disputed"]] = None   # v3.2.0 — 18 §2 status(라벨은 규칙 표)


class _Chart(_Panel):
    subtitle: Optional[str] = None
    provenance: ChartProvenance


class PanelDots(_Chart):
    """도트 매트릭스 — 100 칸 중 highlight 칸을 강조(비율·규모)."""

    kind: Literal["dots"]
    highlight: int = Field(ge=1, le=100)
    # v7.4.0 D-0229 §2.6(UF-113 "몇 척 중 몇 척") — total = 그릴 점 수(None = 격자 100칸). panels.charts.dots.few.max_total 이하면 한 줄 큰 점.
    total: Optional[int] = Field(default=None, ge=1, le=100)
    accent: ColorName = "ru"       # 강조점·큰 숫자 색(v7.4.0 — 기본 ru = 옛 출력)
    big: str                       # 큰 숫자(예: "1", 분수 "3 / 7")
    unit: str = ""                 # 큰 숫자 옆 단위(예: "%")
    caption: str
    detail: str = ""
    note_label: str = ""
    note_value: str = ""
    note_caption: str = ""

    @model_validator(mode="after")
    def _hl(self) -> "PanelDots":
        if self.total is not None and self.highlight > self.total:
            raise ValueError(f"dots highlight {self.highlight} > total {self.total}")
        return self


class GanttTask(_Strict):
    label: str
    note: str = ""
    start: str
    end: str
    col: ColorName


class GanttToday(_Strict):
    date: str
    label: str


class PanelGantt(_Chart):
    kind: Literal["gantt"]
    axis_start: str                # YYYY-01-01
    axis_end: str
    tasks: list[GanttTask] = Field(min_length=1, max_length=4)
    today: Optional[GanttToday] = None


class DualSeries(_Strict):
    label: str
    col: ColorName
    values: list[Optional[float]] = Field(min_length=2)   # v7.3.0 D232 U4 — null = 그 달 값 없음. v7.4.0 D-0247 — 렌더는 실측 사이 점선 보간(rules dual_line.gap_policy, 값 라벨 없음)
    decimals: int = Field(default=2, ge=0, le=3)
    record: Optional[str] = None   # v7.3.0 — 데이터 레코드 series_id(data/series). 있으면 load_project 가 값·빈 달을 레코드와 대조(20 §5.1 데이터에서 직접)
    open_idx: list[int] = Field(default_factory=list)   # v7.3.0 — 상·하한 표기 값("4 미만") 자리 = 빈 점(레코드 cited.open 과 대조)

    @model_validator(mode="after")
    def _present(self) -> "DualSeries":
        if sum(v is not None for v in self.values) < 2:
            raise ValueError(f"dual_line 계열 {self.label!r}: 값이 있는 점이 2개 이상이어야 한다")
        if any(not 0 <= i < len(self.values) or self.values[i] is None for i in self.open_idx):
            raise ValueError(f"dual_line 계열 {self.label!r}: open_idx 가 값 있는 점이 아니다")
        return self


class PanelDualLine(_Chart):
    kind: Literal["dual_line"]
    y_min: float
    y_max: float
    y_step: float = Field(gt=0)
    y_prefix: str = ""
    unit: Optional[str] = None     # v4.3.0 D-0087 보정 1 — 값 단위(rules data.units). units_visible = unit 또는 y_prefix(data.unit_prefixes)
    x_labels: list[str] = Field(min_length=2)
    x_label_rotate: bool = False   # v5.3.1 사용자 제안(2026-10-02) — 촘촘한 날짜 라벨(주간 등)은 기울여 겹침 없이(각도 = rules panels.charts.dual_line.x_label_rot_rad)
    series: list[DualSeries] = Field(min_length=1, max_length=2)

    @model_validator(mode="after")
    def _lengths(self) -> "PanelDualLine":
        if self.unit is not None and self.unit not in load_rules().data.units:
            raise ValueError(f"dual_line unit {self.unit!r} 는 rules data.units 에 없다")
        for s in self.series:
            if len(s.values) != len(self.x_labels):
                raise ValueError(f"dual_line 계열 {s.label!r} 값 {len(s.values)}개 ≠ x 라벨 {len(self.x_labels)}개")
            if not all(self.y_min <= v <= self.y_max for v in s.values if v is not None):
                raise ValueError(f"dual_line 계열 {s.label!r} 값이 y 범위 [{self.y_min}, {self.y_max}] 밖")
        return self


class ForkBranch(_Strict):
    head: str
    body: str = ""
    col: ColorName


class PanelFork(_Panel):
    kind: Literal["fork"]
    subtitle: Optional[str] = None
    origin: str
    branches: list[ForkBranch] = Field(min_length=2, max_length=3)
    provenance: Optional[ChartProvenance] = None


class PanelChecklist(_Panel):
    DROP_NONE: ClassVar[tuple[str, ...]] = (*_Panel.DROP_NONE, "style", "at")   # v7.4.0 UF-401 — 안 쓰면 dict 옛 모양(부모 chart 유지)

    kind: Literal["checklist"]
    subtitle: Optional[str] = None
    items: list[str] = Field(min_length=1, max_length=4)
    footer: str = ""
    provenance: Optional[ChartProvenance] = None
    # v7.4.0 UF-400·UF-401(영상 분석 D11) — open = 가설·후보처럼 '확인되지 않은 목록': 번호 칸을 먼저 비워 보이고 at 시각에 채운다. 체크 표시 없음
    style: Optional[Literal["check", "open"]] = Field(default=None, description="check(기본) = 확인된 사실 체크, open = 가설·후보 — 빈 번호 칸을 먼저 보이고 at 에 채운다(체크 없음)")
    at: Optional[list[float]] = Field(default=None, description="open 칸마다 채우는 시각(word 앵커) — items 와 같은 개수, 시간 순")

    @model_validator(mode="after")
    def _open(self) -> "PanelChecklist":
        if self.at is not None:
            if self.style != "open":
                raise ValueError("checklist at 은 style open 에서만")
            if len(self.at) != len(self.items):
                raise ValueError(f"checklist at {len(self.at)}개 ≠ items {len(self.items)}개")
            if any(b < a for a, b in zip(self.at, self.at[1:])) or not all(self.t0 <= x <= self.t1 for x in self.at):
                raise ValueError("checklist at 은 시간 순, 패널 구간 안")
        return self


class NetworkNode(_Strict):
    """엔티티 레지스트리 뱃지만 — 문자 원(휘장 없는 기관을 글자로 그린 v2 방식)은 쓰지 않는다(08 §3.1, 지적 1)."""

    id: str
    col: Literal["left", "center", "right"]
    kind: Literal["person", "flag", "emblem"]
    pid: Optional[str] = None
    flag: Optional[str] = None
    img: Optional[str] = None
    label: str
    role: Optional[str] = None
    accent: Accent = "muted"
    big: bool = False              # 중심 인물(뱃지 크게)
    crowd: Optional[bool] = None   # v7.4.0 UF-401(영상 분석 D4) — 둘레 점 고리(지지 기반 표지, 수치 아님)

    @model_validator(mode="after")
    def _kind_fields(self) -> "NetworkNode":
        need = {"person": ("pid", "flag"), "flag": ("flag",), "emblem": ("img",)}[self.kind]
        missing = [f for f in need if getattr(self, f) is None]
        if missing:
            raise ValueError(f"network node kind={self.kind} 에 필요한 필드 없음: {missing}")
        return self


def _network_style(v: str) -> str:
    styles = load_rules().panels.charts.network.styles
    if v not in styles:
        raise ValueError(f"network 선 종류 {v!r} 는 rules panels.charts.network.styles 에 없다: {sorted(styles)}")
    return v


class NetworkEdge(_Strict):
    src: str
    dst: str
    type: Annotated[str, AfterValidator(_network_style)]
    label: str = ""
    # v7.4.0 UF-400·UF-401(영상 분석 D13) — drop = 위 노드 아래 끝에서 아래 노드 위 끝으로 곧게 내리는 선(가계·후견). 같은 열끼리도 허용
    shape: Optional[Literal["drop"]] = None


class NetworkMention(_Strict):
    """내레이션이 노드 이름을 부를 때(at_word) 금색 펄스 — 08 §3 규칙 5."""

    node: str
    at: float


class PanelNetwork(_Chart):
    kind: Literal["network"]
    nodes: list[NetworkNode] = Field(min_length=2)
    edges: list[NetworkEdge] = Field(min_length=1)
    mentions: list[NetworkMention] = Field(default_factory=list)

    @model_validator(mode="after")
    def _refs(self) -> "PanelNetwork":
        col = {n.id: n.col for n in self.nodes}
        if len(col) != len(self.nodes):
            raise ValueError("network 노드 id 중복")
        for e in self.edges:
            for end in (e.src, e.dst):
                if end not in col:
                    raise ValueError(f"network 선 끝 {end!r} 가 노드에 없다")
            if col[e.src] == col[e.dst] and e.shape != "drop":
                raise ValueError(f"network 선 {e.src}→{e.dst}: 같은 열끼리는 잇지 않는다(수평 접선 곡선, 08 §3 규칙 3)")
        for m in self.mentions:
            if m.node not in col:
                raise ValueError(f"network mention {m.node!r} 가 노드에 없다")
        return self
