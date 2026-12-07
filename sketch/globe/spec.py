"""지구본 지역도 스케치 spec(v7.4.0, UF-926·UF-927) — Pydantic v2, extra=forbid.

공통 머리 `SketchHead`(숏 없음) + 지구본 카메라 계약: 정지 구도(stops) 사이는 "물러났다 다가가기" 자동 이동(sketch.globe.travel).
강조할 나라(parties)·빛나는 점(points)·대권 호(arcs). 화면 수치는 rules sketch.globe(travel·two_shot·tone·focus·party_*·arc).
화면 글자는 사실만(나라·도시 이름, 계산 거리) — 호 라벨의 숫자는 `{arc.km}` 자리표시(계산값 포맷터)만 쓴다(SK-H1).
"""

from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import Field, model_validator

from rules import load_rules
from sketch.common.spec import SketchHead, _Strict

LonLat = tuple[float, float]
ARC_KM = "{arc.km}"
DIGIT = re.compile(r"\d")


def _ll(v: LonLat, what: str) -> None:
    if not (-180 <= v[0] <= 180 and -90 <= v[1] <= 90):
        raise ValueError(f"{what} {v} — 경도 −180~180, 위도 −90~90")


class World(_Strict):
    texture_project: str = Field(min_length=1)     # 전 지구 티어 geo.prep 프로젝트(프로젝트 폴더 기준 상대 경로)


class Party(_Strict):
    """강조할 나라 — 마스크·테두리 = Natural Earth admin0(ISO_A3 또는 ADM0_A3 가 iso), 이름 = name(anchor 자리)."""

    id: str = Field(min_length=1)
    iso: str = Field(pattern=r"^[A-Z]{3}$")
    name: str = Field(min_length=1)
    anchor: LonLat
    fit: list[LonLat] = Field(min_length=1)     # 구도에 꼭 들어와야 하는 점

    @model_validator(mode="after")
    def _coords(self) -> Party:
        _ll(self.anchor, f"{self.id}.anchor")
        for p in self.fit:
            _ll(p, f"{self.id}.fit")
        return self


class Focus(_Strict):
    t: float = Field(ge=0)
    party: str = Field(min_length=1)


class Stop(_Strict):
    """정지 구도 [t0, t1]. whole = 전 지구(구가 화면 안에 다 보임). center·k·d 를 주면 그 값, 없으면 자동(§3-3)."""

    id: str = Field(min_length=1)
    t0: float = Field(ge=0)
    t1: float = Field(gt=0)
    whole: bool = False
    center: Optional[LonLat] = None
    k: Optional[float] = Field(default=None, ge=1)
    d: Optional[float] = Field(default=None, gt=1)
    parties: list[str] = Field(default_factory=list)
    fit: list[LonLat] = Field(default_factory=list)   # parties 없이 보여 줄 범위(예: 한 나라 본토)
    focus: list[Focus] = Field(default_factory=list)

    @model_validator(mode="after")
    def _shape(self) -> Stop:
        if self.t1 <= self.t0:
            raise ValueError(f"stop {self.id}: t1({self.t1}) ≤ t0({self.t0})")
        if self.whole and (self.parties or self.fit or self.d is not None):
            raise ValueError(f"stop {self.id}: whole 구도에는 parties·fit·d 를 두지 않는다")
        if not self.whole and self.center is None and not (self.parties or self.fit):
            raise ValueError(f"stop {self.id}: center·parties·fit 중 하나는 있어야 구도를 정한다")
        if self.center is not None:
            _ll(self.center, f"{self.id}.center")
        ts = [f.t for f in self.focus]
        if ts != sorted(ts) or any(not self.t0 <= x < self.t1 for x in ts):
            raise ValueError(f"stop {self.id}: focus 시각 {ts} 는 [t0, t1) 안 오름차순")
        bad = [f.party for f in self.focus if f.party not in self.parties]
        if bad:
            raise ValueError(f"stop {self.id}: focus 나라 {bad} 가 이 구도의 parties 에 없다")
        return self


class Point(_Strict):
    id: str = Field(min_length=1)
    lon: float = Field(ge=-180, le=180)
    lat: float = Field(ge=-90, le=90)
    label: str = Field(min_length=1)
    side: Literal["r", "l"] = "r"     # 이름을 점의 오른쪽(r)·왼쪽(l)에(호가 지나가는 쪽을 피한다)
    t0: float = Field(ge=0)
    t1: Optional[float] = None


class Arc(_Strict):
    """대권 호 — from·to 점 사이를 t0 → t1 동안 자란다. label 의 숫자는 `{arc.km}`(gc_dist 계산값)만."""

    from_: str = Field(alias="from", min_length=1)
    to: str = Field(min_length=1)
    t0: float = Field(ge=0)
    t1: float = Field(gt=0)
    end: Optional[float] = None       # 사라지는 시각(없으면 그 구도 끝까지)
    label: str = ""

    @model_validator(mode="after")
    def _label(self) -> Arc:
        if self.t1 <= self.t0:
            raise ValueError(f"arc {self.from_}→{self.to}: t1 ≤ t0")
        if DIGIT.search(self.label.replace(ARC_KM, "")):
            raise ValueError(f"SK-H1 arc 라벨 {self.label!r} — 숫자는 {ARC_KM} 자리표시(계산값)로만")
        return self


class Notes(_Strict):
    end_title: str = Field(min_length=1)
    end_note: str = Field(min_length=1)
    end_sec: float = Field(gt=0)


class GlobeSpec(SketchHead):
    kind: Literal["globe"]
    sheet_times: list[float] = Field(min_length=1)
    world: World
    parties: list[Party] = Field(default_factory=list)
    stops: list[Stop] = Field(min_length=1)
    points: list[Point] = Field(default_factory=list)
    arcs: list[Arc] = Field(default_factory=list)
    notes: Notes

    @model_validator(mode="after")
    def _refs(self) -> GlobeSpec:
        tr = load_rules().sketch.globe.travel
        ids = [p.id for p in self.parties]
        if len(set(ids)) != len(ids):
            raise ValueError(f"parties id 중복: {ids}")
        if self.stops[0].t0 != 0:
            raise ValueError(f"첫 정지 구도는 t0 = 0(현재 {self.stops[0].t0})")
        for a, b in zip(self.stops, self.stops[1:]):
            if b.t0 < a.t1:
                raise ValueError(f"정지 구도 {a.id}[{a.t0}, {a.t1}] 와 {b.id}[{b.t0}, {b.t1}] 가 겹친다")
            if b.t0 - a.t1 < tr.move_min_sec:
                raise ValueError(f"이동 {a.id} → {b.id} {b.t0 - a.t1:g}s < travel.move_min_sec {tr.move_min_sec}s")
        end0 = self.duration_sec - self.notes.end_sec
        if self.stops[-1].t1 > end0:
            raise ValueError(f"마지막 구도 끝 {self.stops[-1].t1} > 엔딩 카드 시작 {end0}")
        for s in self.stops:
            bad = [p for p in s.parties if p not in ids]
            if bad:
                raise ValueError(f"stop {s.id}: 없는 party id {bad}")
        pts = {p.id for p in self.points}
        for a in self.arcs:
            bad = [x for x in (a.from_, a.to) if x not in pts]
            if bad:
                raise ValueError(f"arc: 없는 point id {bad}")
        bad_t = [t for t in self.sheet_times if not 0 <= t < self.duration_sec]
        if bad_t:
            raise ValueError(f"sheet_times {bad_t} 가 영상 길이 밖")
        return self

    def party(self, pid: str) -> Party:
        return next(p for p in self.parties if p.id == pid)

    def point(self, pid: str) -> Point:
        return next(p for p in self.points if p.id == pid)
