"""연출 결과물 `direction.yaml` — 스키마·로더 (v3.1.0, docs/handoff/17 §2, back_and_forth D-0047 작업 2).

선언형 YAML 이다. **코드를 실행하지 않는다**(옛 direction.py 의 exec_module 대체, 17 §2).
시각은 전부 앵커로 쓴다(02 §1). 앵커는 plan 이 바뀌면(목소리 교체 등) 따라 움직인다(D31).

앵커 문법 (17 §2 + 저장소 확장):
    {sid: open_0, off: 0.2}                 문장 시작 + off
    {sid: open_2, off: 0.6, edge: end}      문장 끝 + off
    {scene_start: ask, off: -0.2}           장면 시작
    {scene_end: open, off: 0}               장면 끝(다음 장면 시작 − 0.35, 마지막은 total)
    {word: {sid: ask_1, text: 독일}, off: 0} 단어 발음 시작(at_word, 03 §6.3)
    {card: title, edge: start, off: 2.9}    타이틀·엔딩 카드
    {total: true, off: 0}                   영상 끝
    {span: [A, B]}                          B − A (초, 길이 — 예: route grow)
    숫자                                      절대 초(쓰지 않는 것이 기본)
`off` 는 숫자 또는 숫자 목록(목록이면 앞에서부터 차례로 더한다 — 옛 연출의 식 순서를 그대로 보존).

문서 구성:
    version: 1
    places: {hormuz: [56.35, 26.55], …}           이름표 좌표. 이벤트에서 `at_place: hormuz` → lon·lat
    paths:  {route: [[56.2, 26.45], …], …}        이름표 경로. 값 자리에 `{path: route}`
    genre:  geopolitics                             v4.2.0(D-0081 작업 3) — 장르 프로필(genres/<genre>.yaml). 없으면 geopolitics(provenance genre.declared false)
    stage_config: {timeline: {start, end, lanes?, compress?}}   v4.3.0(D-0084 작업 3) — 무대 설정. 레인 기본값 = 장르 프로필 stage.timeline.lanes
    stage:  mercator                                v4.1.0(D-0076 작업 4) — 주 무대. 없으면 장르 프로필의 stage.primary(provenance stage.declared false).
            있으면(숏 단위 stage 도) 장르 프로필 stage.primary·secondary 안이어야 한다(아니면 스키마 오류)
    shots:  [{at, mode: cut|move|dip, dur?, camera: {lon, lat, w}, under?, stage?}]   (dip = 1초 암전 + 한가운데 cut)
            shots[].stage = 이 숏의 무대(없으면 최상위 stage, D-0077). 등록 안 된 무대 이름 = 스키마 오류(P10)
            v7.4.0 R9 — 렌더 무대 전환(rules stage.switch.stages, 지도 ↔ 스튜디오): 다른 무대 숏 = dip 전환, 무대마다 카메라 트랙 하나(stage_track)
    events: [{type, start, end, …필드}]           필드 값 어디든 앵커를 둘 수 있다(패널 내부 시각 등)
            패널은 17 §2 예시대로 내용 필드를 `data: {…}` 아래에 둔다(타임라인 패널의 start·end 날짜가 시각 키와 겹치지 않게).
            로더가 data 를 이벤트 필드로 펼친다. data 안 start·end 는 내용(날짜)이다. 그 밖에 바깥 키와 겹치면 오류.
    sound:  {bgm, intensity: [[앵커, 값], …], cues: [{kind, t: 앵커, v}]}   (D-0047 §0-2 — 17 §2 공백 보완)
이벤트 필드 검증은 `engine.registry.validate_events`(레지스트리·모델)가 하고, 엔티티·예약 영역·권리 점검은
`engine.project.load_project` 가 그대로 한다.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Optional, Union

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from audio.registry import NoMusicDecision
from engine.camera import CamKey, cam
from engine.shots import ShotStage
from engine.timebase import Timebase
from rules import load_rules

if TYPE_CHECKING:
    from collections.abc import Callable

    from engine.stage import Stage
    from schemas.genre_models import GenreProfile

ANCHOR_BASES: tuple[str, ...] = ("sid", "scene_start", "scene_end", "word", "card", "total", "span", "hold")   # hold = v7.4.0 D-0274 §2③ 발언 자리(plan.holds, 문장 sid)
ANCHOR_KEYS: frozenset[str] = frozenset(ANCHOR_BASES) | {"off", "edge"}
DIP_HALF_SEC = 0.5   # Director.dip 과 같은 1초 암전(05 §2 dip_total_sec) — 한가운데 cut


class DirectionError(ValueError):
    """direction.yaml 문법·참조 오류(15 P6 — 조용히 넘기지 않는다)."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def is_anchor(v: object) -> bool:
    return isinstance(v, dict) and bool(v) and set(v) <= ANCHOR_KEYS and sum(k in v for k in ANCHOR_BASES) == 1


class Camera(_Strict):
    """지도: lon·lat 또는 place. 시간축(v4.3.0 D-0085): date(YYYY-MM-DD) + 선택 lane(레인 id), w = 화면이 덮는 일수.
    어느 키를 쓸 수 있는지는 숏의 무대가 정한다(Direction 검사 — 다른 무대의 키 = 오류, P10)."""

    lon: Optional[float] = None
    lat: Optional[float] = None
    place: Optional[str] = None
    date: Optional[str] = None
    lane: Optional[str] = None
    row: Optional[str] = None      # v7.4.0 D-1003 §3 — 구성 무대: 행 id(그 행 가운데)
    value: Optional[float] = None  # 구성 무대: 값 축 위치(그 값의 x)
    w: Optional[float] = Field(default=None, gt=0)   # v5.1.0 D-0123 — backdrop 무대 카메라 `{}`(이동 없음)는 w 도 없다

    @model_validator(mode="after")
    def _where(self) -> "Camera":
        kinds = [self.place is not None, self.lon is not None or self.lat is not None, self.date is not None,
                 self.row is not None or self.value is not None]
        if sum(kinds) == 0 and self.w is None and self.lane is None:
            return self   # backdrop 무대 `{}` — 무대 앵커 키 검사(Direction)가 다른 무대의 빈 카메라를 막는다(P10)
        if sum(kinds) != 1:
            raise ValueError("camera 는 lon·lat · place · date(시간축) · row·value(구성 무대) 중 하나(backdrop·studio 무대는 빈 카메라 {})")
        if self.w is None:
            raise ValueError("camera w 가 없다(backdrop·studio 무대의 빈 카메라 {} 만 w 없음)")
        if kinds[1] and (self.lon is None or self.lat is None):
            raise ValueError("camera lon·lat 은 둘 다")
        if self.lane is not None and self.date is None:
            raise ValueError("camera lane 은 date 와 함께(시간축)")
        return self

    def keys(self) -> set[str]:
        """이 카메라가 쓴 앵커 키(place 는 지도 lon·lat, 빈 카메라 = 없음)."""
        if self.w is None:
            return set()
        if self.date is not None:
            return {"date"} | ({"lane"} if self.lane is not None else set())
        if self.row is not None or self.value is not None:
            return ({"row"} if self.row is not None else set()) | ({"value"} if self.value is not None else set())
        return {"lon", "lat"}


def _registered_stage(v: Optional[str]) -> Optional[str]:
    if v is not None:
        from engine.stage import stage_class  # noqa: PLC0415

        stage_class(v)   # 미등록·미구현 = StageError(ValueError) → 스키마 오류(P10)
    return v


class Shot(_Strict):
    at: Union[float, dict[str, Any]]
    mode: Literal["cut", "move", "dip", "drift"]   # drift = v7.4.0 D-0241 §1(UF-120) — 등속 궤도 훑기(이징 없음, rules camera.drift_speed_max)
    dur: float = 3.0
    camera: Camera
    under: bool = False
    allow_sea: Optional[str] = None   # v7.4.0 D-0242 — 이 숏부터 다음 숏까지 바다만 보이는 프레임을 허용하는 사유(해협·항로 설명). 없으면 [sea-only-frame] 검사
    scene: Optional[str] = None   # 읽는 사람용 표시(검증 안 함)
    stage: Optional[str] = None   # v4.1.0 D-0077 — 이 숏의 무대(없으면 최상위 stage)
    reason: Optional[str] = None  # v4.3.0 D-0084 작업 3 — 시간축에서 왼쪽으로 되돌아가는 이유(있으면 timeline_backtrack 경고 없음, 20 §6)

    @field_validator("stage")
    @classmethod
    def _stage(cls, v: Optional[str]) -> Optional[str]:
        return _registered_stage(v)

    @field_validator("at")
    @classmethod
    def _anchor(cls, v: object) -> object:
        if not isinstance(v, (int, float)) and not is_anchor(v):
            raise ValueError(f"shot.at 은 앵커 또는 숫자: {v!r}")
        return v


class SoundCue(_Strict):
    kind: str
    t: Union[float, dict[str, Any]]
    v: float
    # v7.4.0 back_and_forth D-0627 §2 — battle(녹음 효과음 층): end 앵커(길이 = end − t), 소리 종류·거리감·이 소리를 내는 부대 이름(forces)
    end: Union[float, dict[str, Any], None] = None
    sound: Optional[str] = None
    dist: Optional[str] = None
    units: list[str] = Field(default_factory=list)


class BgmSegment(_Strict):
    """곡 교체(v3.4.0 D-0060 작업 5, 10 §7-3): `from` 앵커부터 이 곡. 경계에서 rules audio.crossfade_sec 교차 페이드."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str
    from_: Union[float, dict[str, Any]] = Field(default=0, alias="from")
    # v7.4.0 back_and_forth D-0630 §4(UF-263 "코리올란의 하이라이트 부분이 전쟁 신에서") — 이 구간이 곡의 몇 초부터 재생하는지(악구 경계 이어 붙이기).
    # 녹음 자체(음높이·속도)는 바꾸지 않는다. 경계 = rules audio.crossfade_sec 교차 페이드. 0 = 곡 처음(옛 곡 교체와 같음)
    src: float = Field(default=0.0, ge=0)

    @field_validator("id")
    @classmethod
    def _registered(cls, v: str) -> str:
        from audio.registry import track  # noqa: PLC0415

        track(v)   # 없는 id·파일명 = BgmError(ValueError) → 스키마 오류
        return v


class Sound(_Strict):
    # v3.4.0 — BGM 레지스트리 id(assets/audio/bgm/registry.yaml) 하나 또는 [{id, from: 앵커}] 목록(곡 교체).
    # 문자열 하나 = 목록 하나(from 0)와 같다. 없는 id = 오류(P10). null = 음악 없음(명시 상태, F1)
    bgm: Union[str, list[BgmSegment], None]
    intensity: list[tuple[Union[float, dict[str, Any]], float]]
    cues: list[SoundCue] = Field(default_factory=list)
    # v5.22.2 UF-16·30·93(D-0205 §3) — 음악 없음(bgm null)은 결정 번호가 있어야 한다(검사 bgm_decision hard). 배경음악 누락이 세 번 되풀이됐다
    no_music_decision: NoMusicDecision = None   # 정의는 audio.registry 한 곳(audio.mix.Sound 와 공유)
    noncommercial_ok: NoMusicDecision = None    # v7.4.0 UF-910(D923) — 비상업 전용 곡을 쓰는 영상: "수익화하지 않는다"는 사용자 결정 번호

    @model_validator(mode="after")
    def _noncommercial(self) -> "Sound":
        from audio.registry import require_noncommercial_ok  # noqa: PLC0415

        require_noncommercial_ok([g.id for g in self.segments()], self.noncommercial_ok)   # 없으면 BgmError(ValueError) → 스키마 오류
        return self

    @field_validator("bgm")
    @classmethod
    def _registered(cls, v: Union[str, list[BgmSegment], None]) -> Union[str, list[BgmSegment], None]:
        from audio.registry import track  # noqa: PLC0415

        if isinstance(v, str):
            track(v)   # 없는 id·파일명 = BgmError(ValueError) → 스키마 오류
        elif isinstance(v, list):
            if not v:
                raise ValueError("sound.bgm 목록이 비었다 — 음악이 없으면 null")
            if v[0].from_ != 0:
                raise ValueError("sound.bgm 목록의 첫 곡은 from 0(영상 시작)")
        return v

    def segments(self) -> list[BgmSegment]:
        if self.bgm is None:
            return []
        return [BgmSegment(id=self.bgm)] if isinstance(self.bgm, str) else list(self.bgm)

    def music_ids(self) -> set[str]:
        return {s.id for s in self.segments()}


class DirectionDrop(_Strict):
    """v7.4.0 D-0245(UF-126) — 연출이 일부러 빼는 데이터 시리즈(record)와 사유. 조용한 드롭 금지(P6)의 유일한 예외 통로."""

    record: str = Field(min_length=1)
    reason: str = Field(min_length=4)


class Direction(_Strict):
    """direction.yaml 최상위 모델(17 §2)."""

    version: Literal[1] = 1
    genre: Optional[str] = None   # v4.2.0 D-0081 작업 3 — 장르 프로필(없으면 genres.load.DEFAULT_GENRE, declared false)
    stage: Optional[str] = None   # v4.1.0 D-0076 작업 4 — 주 무대(없으면 장르 프로필 stage.primary, declared false)
    media_note: Optional[str] = None       # v5.6.0 PIPELINE-AP-019 — 인용·기사 조판·실사를 0건으로 둔 이유(게이트 ② 미디어 요약에 보인다)
    story_geo_exempt: Optional[dict[str, str]] = None   # v5.22.1 D-0205 — 골든 기준 연출만 {reason, decision}: route_missing·frame_missing 면제(테스트가 범위 강제)
    opening_exempt: Optional[str] = None   # v5.6.0 RENDER-AP-016 — 넓은 지도 오프닝을 하지 않는 이유(없으면 검사 opening_establish hard)
    template_label: Optional[str] = Field(default=None, min_length=1)   # v7.4.0 D-0312 ③(UF-147) — 영상 단위 템플릿 표시 줄(장르 template_label 보다 앞). 쇼케이스용
    project_id: Optional[str] = None   # v7.4.0 D-0311 — 프로젝트 id(회귀 기준 판정 qa_checks.regression_refs). 없으면 폴더 이름
    stage_reason: Optional[str] = None   # v5.1.0 D-0123 §2 — 장르 기본 무대(default_stage)와 다른 무대를 고른 이유(없으면 checks stage_choice warning)
    stage_config: dict[str, dict[str, Any]] = Field(default_factory=dict)   # v4.3.0 D-0084 작업 3 — 무대 이름 → 설정
    places: dict[str, tuple[float, float]] = Field(default_factory=dict)
    paths: dict[str, list[tuple[float, float]]] = Field(default_factory=dict)
    shots: list[Shot] = Field(min_length=1)
    events: list[dict[str, Any]]
    sound: Optional[Sound] = None
    # v7.4.0 D-0245(UF-126) — 지정 시리즈·이전 승인 데이터 패널을 일부러 뺄 때의 사유(record, reason). 이것만 [series-unused]·[panel-dropped] 예외
    drops: list["DirectionDrop"] = Field(default_factory=list)

    @field_validator("stage")
    @classmethod
    def _stage(cls, v: Optional[str]) -> Optional[str]:
        return _registered_stage(v)

    @field_validator("genre")
    @classmethod
    def _genre(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            from genres.load import load_genre  # noqa: PLC0415

            load_genre(v)   # 없는 장르·프로필 오류 = GenreError(ValueError) → 스키마 오류(P10)
        return v

    def genre_name(self) -> str:
        from genres.load import DEFAULT_GENRE  # noqa: PLC0415

        return self.genre or DEFAULT_GENRE

    def genre_profile(self) -> "GenreProfile":
        from genres.load import load_genre  # noqa: PLC0415

        return load_genre(self.genre_name())

    def main_stage(self) -> str:
        return self.stage or self.genre_profile().stage.primary

    def default_stage(self) -> str:
        """장르 기본 무대(v5.1.0 D-0123 §2 `default_stage`) = 장르 프로필 stage.primary — 같은 값을 두 곳에 두지 않는다(P3)."""
        return self.genre_profile().stage.primary

    def stage_choice(self) -> list[str]:
        """주 무대를 장르 기본과 다르게 골랐는데 stage_reason 이 없으면 한 줄(checks stage_choice warning). 코드는 무대를 바꾸지 않는다(P8)."""
        if self.main_stage() != self.default_stage() and not self.stage_reason:
            return [f"[stage-choice] 주 무대 {self.main_stage()!r} ≠ 장르 {self.genre_name()!r} 기본 무대 {self.default_stage()!r} — "
                    "direction stage_reason 에 이유를 적는다"]
        return []

    def shot_stage(self, s: "Shot") -> str:
        return s.stage or self.main_stage()

    def stage_settings(self, name: str) -> Optional[dict[str, Any]]:
        """무대 설정 = 장르 프로필 stage.<이름> 기본값 위에 direction stage_config.<이름>(v4.3.0). 지도는 None."""
        prof = self.genre_profile().stage.settings().get(name)
        if name == "mercator":   # v5.18.0 D-0161 §1 — 장르 기본 테마(stage.mercator) 위에 direction 설정. 둘 다 없으면 None
            merged = {**(prof or {}), **self.stage_config.get(name, {})}
            return merged or None
        base = prof.model_dump() if prof is not None and hasattr(prof, "model_dump") else dict(prof or {})
        return {**base, **self.stage_config.get(name, {})}

    def genre_map_theme(self) -> str:
        """장르 프로필의 지도 기본 테마(v5.18.0 D-0171 §3) — 값이 없으면 오류(조용히 dark 로 가지 않는다, P6)."""
        from engine.stage import StageError, mercator_theme  # noqa: PLC0415

        prof = self.genre_profile().stage.settings().get("mercator") or {}
        if "theme" not in prof:
            raise StageError(f"장르 {self.genre_name()!r} 프로필에 stage.mercator.theme(지도 기본 테마)이 없다 — genres/*.yaml 에 적는다(D154)")
        return mercator_theme(prof)

    def map_theme(self, project_id: str | None = None) -> dict[str, Any]:
        """지도 테마 선택 기록(v5.18.0 D-0161 §7·D-0171, provenance map_theme).
        effective = direction override → 장르 프로필. source = direction|genre. series = 레지스트리 소속 시리즈 id(없으면 None)."""
        from engine.stage import mercator_theme  # noqa: PLC0415
        from rules import load_series_registry  # noqa: PLC0415

        own = self.stage_config.get("mercator", {})
        genre = self.genre_map_theme()
        eff = mercator_theme(self.stage_settings("mercator")) if "theme" in own else genre
        hit = load_series_registry().series_of(project_id) if project_id else None
        return {"effective": eff, "source": "direction" if "theme" in own else "genre", "declared": "theme" in own,
                "reason": own.get("theme_reason"), "series": hit[0] if hit else None, "genre_default": genre}

    def stage_configs(self) -> dict[str, dict[str, Any]]:
        names = {self.main_stage()} | {self.shot_stage(s) for s in self.shots}
        return {n: c for n in names if (c := self.stage_settings(n)) is not None}

    @model_validator(mode="after")
    def _events(self) -> "Direction":
        errs: list[str] = []
        from genres.load import is_open  # noqa: PLC0415

        if is_open(self.genre) and self.stage is None:   # v8.0.0 UF-931 — 기본 무대가 없다. 주제를 보고 고른다
            errs.append(f"장르 {self.genre!r} 는 기본 무대가 없다 — 주제에 맞는 stage 를 적는다({list(load_rules().registries.stages)})")
        for i, e in enumerate(self.events):
            if "type" not in e or "start" not in e or "end" not in e:
                errs.append(f"events[{i}]: type·start·end 필수")
            if "t0" in e or "t1" in e:
                errs.append(f"events[{i}]: t0·t1 대신 start·end 앵커를 쓴다")
            if "data" in e and (not isinstance(e["data"], dict) or set(e["data"]) & (set(e) - {"data", "start", "end"})):
                errs.append(f"events[{i}]: data 는 dict 이고 바깥 키와 겹치면 안 된다")
            if "at_place" in e and e["at_place"] not in self.places:
                errs.append(f"events[{i}]: at_place {e['at_place']!r} 가 places 에 없다")
        for i, s in enumerate(self.shots):
            if s.camera.place is not None and s.camera.place not in self.places:
                errs.append(f"shots[{i}]: camera.place {s.camera.place!r} 가 places 에 없다")
        # v7.4.0 UF-403(사용자 "룩앤필을 만들어 두는거지 거기에 우겨넣는걸 원하는건 아니거든") — 장르는 톤 프리셋: 무대는 등록 무대 전부.
        # 장르 stage.primary 는 기본값(다르면 stage_reason — checks stage_choice), 무대 전환·아일랜드 문법은 장르와 무관하게 같다(engine.shots)
        allowed = list(load_rules().registries.stages)
        if self.stage is not None and self.stage not in allowed:
            errs.append(f"stage {self.stage!r} 가 등록 무대 {allowed} 밖이다")
        errs += [f"shots[{i}].stage {s.stage!r} 가 등록 무대 {allowed} 밖이다"
                 for i, s in enumerate(self.shots) if s.stage is not None and s.stage not in allowed]
        from engine.stage import stage_class  # noqa: PLC0415

        used = {self.main_stage()} | {self.shot_stage(s) for s in self.shots}
        errs += [f"stage_config {k!r} 는 이 연출이 쓰는 무대 {sorted(used)} 밖이다" for k in self.stage_config if k not in used]
        mc = self.stage_config.get("mercator", {})   # v5.18.0 D-0161 §7 — 테마를 직접 고르면 사유 필수(사유만 있고 테마 없음 = 오류)
        if "theme" in mc and not str(mc.get("theme_reason") or "").strip():
            errs.append("stage_config.mercator.theme 을 고르면 theme_reason(사유)을 쓴다 — 장르 기본값과 다르면 [map-theme-override]")
        if "theme_reason" in mc and "theme" not in mc:
            errs.append("stage_config.mercator.theme_reason 은 theme 을 고를 때만")
        for i, s in enumerate(self.shots):   # v4.3.0 D-0085 — 카메라 앵커 키는 숏 무대가 선언한 것만(P10)
            keys = set(getattr(stage_class(self.shot_stage(s)), "anchor_keys", ()))
            if not s.camera.keys() <= keys:
                errs.append(f"shots[{i}].camera 앵커 {sorted(s.camera.keys())} 가 무대 {self.shot_stage(s)!r} 앵커 {sorted(keys)} 밖이다")
        if errs:
            raise ValueError("; ".join(errs))
        return self


# ------------------------------------------------------------------ 앵커 해석
def _offs(a: dict) -> list[float]:
    off = a.get("off", 0.0)
    return [float(x) for x in off] if isinstance(off, list) else [float(off)]


def resolve_anchor(a: object, tb: Timebase) -> float:
    if isinstance(a, bool):
        raise DirectionError(f"앵커 자리에 bool: {a!r}")
    if isinstance(a, (int, float)):
        return float(a)
    if not is_anchor(a):
        raise DirectionError(f"앵커가 아니다: {a!r}")
    assert isinstance(a, dict)
    edge = a.get("edge", "start")
    if edge not in ("start", "end"):
        raise DirectionError(f"edge 는 start|end: {a!r}")
    if "span" in a:
        pair = a["span"]
        if not (isinstance(pair, list) and len(pair) == 2):
            raise DirectionError(f"span 은 [A, B]: {a!r}")
        return resolve_anchor(pair[1], tb) - resolve_anchor(pair[0], tb)
    try:
        if "sid" in a:
            t = tb.E(a["sid"]) if edge == "end" else tb.S(a["sid"])
        elif "scene_start" in a:
            t = tb.SC(a["scene_start"])
        elif "scene_end" in a:
            t = tb.SC_END(a["scene_end"])
        elif "word" in a:
            w = a["word"]
            t = tb.at_word(w["sid"], w["text"])
        elif "card" in a:
            c = tb.card(a["card"])
            t = c.t1 if edge == "end" else c.t0
        elif "hold" in a:
            h = tb.hold(a["hold"])
            t = h.t1 if edge == "end" else h.t0
        else:
            t = tb.total
    except (KeyError, StopIteration, ValueError) as ex:
        raise DirectionError(f"앵커 참조 오류 {a!r}: {ex}") from ex
    for o in _offs(a):
        t = t + o
    return t


def _cue(c: SoundCue, tb: Timebase) -> dict:
    """sound.cues 한 줄 → 믹서 Cue dict. battle 은 end 앵커로 길이를 정한다(v7.4.0 D-0627 §2)."""
    t = resolve_anchor(c.t, tb)
    d: dict = dict(kind=c.kind, t=t, v=c.v)
    if c.end is not None:
        d["dur"] = resolve_anchor(c.end, tb) - t
        if d["dur"] <= 0:
            raise DirectionError(f"sound.cues {c.kind} 의 end 가 t 보다 앞이다: {c.t!r} ~ {c.end!r}")
    if c.sound is not None or c.dist is not None or c.units:
        d.update(sound=c.sound, dist=c.dist, units=list(c.units))
    return d


def _resolve(v: object, tb: Timebase, doc: Direction) -> object:
    if is_anchor(v):
        return resolve_anchor(v, tb)
    if isinstance(v, dict):
        if set(v) == {"path"}:
            if v["path"] not in doc.paths:
                raise DirectionError(f"path {v['path']!r} 가 paths 에 없다")
            return [tuple(p) for p in doc.paths[v["path"]]]
        return {k: _resolve(x, tb, doc) for k, x in v.items()}
    if isinstance(v, list):
        return [_resolve(x, tb, doc) for x in v]
    return v


def _where(c: Camera, doc: Direction) -> dict[str, Any]:
    """카메라 앵커 → stage.to_world 인자(지도 lon·lat, 시간축 date·lane?)."""
    if c.place is not None:
        lon, lat = doc.places[c.place]
        return {"lon": lon, "lat": lat}
    if c.date is not None:
        return {"date": c.date, **({"lane": c.lane} if c.lane is not None else {})}
    if c.row is not None or c.value is not None:   # v7.4.0 D-1003 — 구성 무대
        return {**({"row": c.row} if c.row is not None else {}), **({"value": c.value} if c.value is not None else {})}
    if c.w is None:
        return {}   # backdrop 빈 카메라(v5.1.0 D-0123)
    assert c.lon is not None and c.lat is not None
    return {"lon": c.lon, "lat": c.lat}


def _cam_w(s: Shot, stage: "Stage") -> float:
    """숏의 카메라 폭 — 빈 카메라(backdrop, v5.1.0 D-0123)는 무대 고정 폭(fixed_w). 다른 무대의 빈 카메라는 앵커 검사가 먼저 막는다."""
    if s.camera.w is not None:
        return s.camera.w
    fw = getattr(stage, "fixed_w", None)
    if fw is None:
        raise DirectionError(f"숏 {s.at!r}: 무대 {stage.name!r} 는 카메라 w 가 필요하다")
    return float(fw)


ISLAND_STAGE = "timeline"   # v5.1.0 D-0126 Q1 A — backdrop 주 무대에서 이 무대의 숏 = 차트 아일랜드 뷰포트 카메라
STRUCTURE_STAGE = "structure"   # v7.4.0 D-1003 §3 — backdrop 주 무대에서 이 무대의 숏 = 구성 아일랜드 뷰포트 카메라
ISLAND_STAGES: tuple[str, ...] = (ISLAND_STAGE, STRUCTURE_STAGE)


def shot_roles(doc: Direction, main: Optional[str] = None) -> list[Optional[str]]:
    """숏마다 역할(v7.4.0 R9, UF-902) — None = 아일랜드 뷰포트 숏, 아니면 그 숏부터 그리는 렌더 무대 이름.
    숏 순서대로 지금 렌더 무대(처음 = 주 무대)를 따라간다: 아일랜드 무대(timeline·structure) 숏은 그때 렌더 무대가 화면 공간 무대
    (backdrop·studio)면 아일랜드 카메라(D-0126 Q1 A), 아니면 렌더 무대 전환. 한 무대 영상은 옛 판정(주 무대만 보던 것)과 같다."""
    from engine.stage import screen_stage  # noqa: PLC0415

    cur = main or doc.main_stage()
    out: list[Optional[str]] = []
    for s in doc.shots:
        st = doc.shot_stage(s)
        if st in ISLAND_STAGES and screen_stage(cur):
            out.append(None)
        elif st != cur and _segment_only(st):
            out.append(cur)   # v7.4.0 D-0615 — 구간 무대(terrain3d) 숏 = 지금 렌더 무대의 카메라 키(같은 월드, 화면은 구간 레이어가 바꾼다)
        else:
            cur = st
            out.append(st)
    return out


def is_island_shot(doc: Direction, s: Shot, main: str, name: Optional[str] = None) -> bool:
    """그 숏이 렌더 무대가 화면 공간 무대(backdrop·studio — engine.stage.screen_stage)인 동안의 아일랜드 무대 숏 = 아일랜드 뷰포트 카메라
    (D-0126 Q1 A — "숏 무대 ≠ 주 무대"를 아일랜드 뷰포트로 좁힌다. studio = v7.4.0 UF-902·UF-903. 지도 ↔ 스튜디오 전환 영상은
    스튜디오 구간의 아일랜드 숏 — v7.4.0 R9, shot_roles). name 을 주면 그 아일랜드 무대(timeline = 차트 아일랜드, structure = 구성 아일랜드)의 숏만."""
    if doc.shot_stage(s) not in ISLAND_STAGES or (name is not None and doc.shot_stage(s) != name):
        return False
    i = next(k for k, x in enumerate(doc.shots) if x is s)
    return shot_roles(doc, main)[i] is None


def rendered_stages(doc: Direction) -> list[str]:
    """이 영상이 화면 전체로 그리는 무대(주 무대 먼저, 아일랜드 숏 제외) — 둘 이상이면 무대 전환 영상(v7.4.0 R9).
    전환은 rules stage.switch.stages 안의 무대끼리만 — 그 밖 조합은 오류(아직 렌더가 없다, P6)."""
    names = list(dict.fromkeys([doc.main_stage(), *(r for r in shot_roles(doc) if r is not None)]))
    allowed = load_rules().stage.switch.stages
    if len(names) > 1 and not set(names) <= set(allowed):
        raise DirectionError(f"렌더 무대 {names} — 한 영상 안 무대 전환은 rules stage.switch.stages {allowed} 끼리만(그 밖 보조 무대 렌더는 아직 없다, "
                             "G3·G12 D-0126 Q7, docs/handoff/20 §12). 차트·구성은 화면 공간 무대(studio·backdrop)의 아일랜드 숏으로")
    return names


def stage_track(doc: Direction, tb: Timebase) -> list[tuple[float, str, str]]:
    """렌더 무대 전환점 [(시각, 이전 무대, 다음 무대)] — 아일랜드 숏을 뺀 숏의 무대가 바뀌는 시각(그 숏 = dip 한가운데 cut).
    프레임 시각 t 의 렌더 무대 = t 이전 마지막 전환의 다음 무대(없으면 주 무대). 한 무대 영상은 []."""
    if len(rendered_stages(doc)) < 2:
        return []
    out: list[tuple[float, str, str]] = []
    cur, last_t = doc.main_stage(), -math.inf
    for s, role in zip(doc.shots, shot_roles(doc)):
        if role is None:
            continue
        t = resolve_anchor(s.at, tb)
        if t < last_t:
            raise DirectionError(f"숏 {s.at!r} (t={t:.2f}) 가 앞 숏(t={last_t:.2f})보다 이르다 — 무대 전환 영상은 숏을 시각 순서로 적는다")
        last_t = t
        if role != cur:
            out.append((t, cur, role))
            cur = role
    return out


def stage_at(track: list[tuple[float, str, str]], main: str, t: float) -> str:
    """시각 t 의 렌더 무대(stage_track 결과) — 전환 시각 이후(그 시각 포함)는 다음 무대."""
    name = main
    for ts, _a, b in track:
        if ts <= t:
            name = b
    return name


def island_keys(doc: Direction, tb: Timebase, chart_stage: "Stage") -> list[CamKey]:
    """아일랜드 뷰포트 카메라 키(그 아일랜드 무대의 월드 좌표, w = 뷰포트 폭이 덮는 월드 폭). 주 무대가 화면 공간 무대(backdrop·studio)가 아니면 []."""
    keys: list[CamKey] = []
    for s in doc.shots:
        if not is_island_shot(doc, s, doc.main_stage(), chart_stage.name):
            continue
        t = resolve_anchor(s.at, tb)
        xy = chart_stage.to_world(**_where(s.camera, doc))
        keys.append(cam(t, *xy, _cam_w(s, chart_stage), 0 if s.mode == "dip" else s.dur, "cut" if s.mode == "dip" else s.mode))
    return keys


def hold_same_place(d: dict, tb: Timebase) -> None:
    """v7.4.0 D-0229 §2.7(UF-107) — inset.place 가 있고 hold_until 이 없으면, 착탄 시각의 문장부터 그 장소 이름을 말하는 연속 문장의
    마지막 끝까지 인셋을 유지한다(rules flight.inset.hold_same_place). 이벤트 t1 이 짧으면 그 끝까지 늘린다(규칙이 정한 유지 — 연출 구성 변경 아님)."""
    ins = d.get("inset")
    F = load_rules().flight  # noqa: N806
    if not ins or ins.get("hold_until") is not None or not ins.get("place") or not F.inset.hold_same_place:
        return
    th = d["t0"] + F.dur_sec
    order = [s for s in tb.order if tb.sent[s].t1 >= th]
    end = None
    for s in order:
        if ins["place"] not in tb.sent[s].text:
            break
        end = tb.sent[s].t1
    if end is not None:
        ins["hold_until"] = end
        d["t1"] = max(d["t1"], end + F.inset.fade[1])


def stage_keys(doc: Direction, tb: Timebase, stage: "Stage") -> list[CamKey]:
    """그 렌더 무대의 카메라 키 — 그 무대 숏(아일랜드 숏 제외)만. 무대마다 카메라 트랙 하나(v7.4.0 R9 — 지도 키는 지도 숏에서만,
    스튜디오 구간 동안 지도 카메라는 마지막 키에 머물다 다음 지도 키에서 이어진다). dip 숏 = 그 시각 cut."""
    keys: list[CamKey] = []
    for s, role in zip(doc.shots, shot_roles(doc)):
        if role != stage.name:
            continue   # 아일랜드 뷰포트 카메라(island_keys, D-0126 Q1 A)·다른 렌더 무대 숏
        t = resolve_anchor(s.at, tb)
        anchor = _where(s.camera, doc)
        if s.mode == "dip":
            keys.append(cam(t, *stage.to_world(**anchor), _cam_w(s, stage), 0, "cut"))
        else:
            keys.append(cam(t, *stage.to_world(**anchor), _cam_w(s, stage), s.dur, s.mode))
    return keys


def _segment_only(name: str) -> bool:
    """주 무대 위 구간 무대(v7.4.0 D-0615 — terrain3d). 그 숏 카메라는 주 무대 카메라 키로 들어가고(같은 월드), 화면은 구간 레이어가 바꾼다."""
    from engine.stage import stage_class  # noqa: PLC0415

    return bool(getattr(stage_class(name), "segment_only", False))


def build(doc: Direction, tb: Timebase, stage: "Stage") -> tuple[list[CamKey], list[dict], Optional[dict]]:
    """Direction → (카메라 키, 이벤트 dict, sound dict). 옛 Director 와 같은 모양.
    카메라 앵커(lon·lat)는 stage.to_world 로만 월드 좌표가 된다(v4.1.0 D-0076 작업 3). 이벤트의 앵커는 그대로 두고
    load_project 가 검증 뒤 engine.stage.attach_world 로 월드 좌표를 붙인다."""
    rendered_stages(doc)   # 무대 전환 조합 검사(rules stage.switch) — 밖이면 DirectionError
    keys = stage_keys(doc, tb, stage)
    dips = [dict(type="dip", t0=(t := resolve_anchor(s.at, tb)) - DIP_HALF_SEC, t1=t + DIP_HALF_SEC, **({"under": True} if s.under else {}))
            for s, role in zip(doc.shots, shot_roles(doc)) if role is not None and s.mode == "dip"]   # 전환 dip 은 어느 무대 숏이든(R9)
    events: list[dict] = []
    for e in doc.events:
        d: dict = {"type": e["type"], "t0": resolve_anchor(e["start"], tb), "t1": resolve_anchor(e["end"], tb)}
        for k, v in e.items():
            if k in ("type", "start", "end"):
                continue
            if k == "at_place":
                d["lon"], d["lat"] = doc.places[v]
                continue
            if k == "data":
                d.update({dk: _resolve(dv, tb, doc) for dk, dv in v.items()})
                continue
            d[k] = _resolve(v, tb, doc)
        if d["type"] == "flight":
            hold_same_place(d, tb)
        if d["type"] == "island" and d.get("kind") == "column_detail":   # v7.4.0 D-0318 — 열 확대 인셋 = 차트 아일랜드 안 레인 열에 매달린 층(같은 뷰·카메라)
            d = {**{k: v for k, v in d.items() if k not in ("kind", "box")}, "type": "series", "detail": True, "grow": False,
                 "col": "gold", "parts": d.get("parts") or []}
        events.append(d)
    sound = None
    if doc.sound is not None:
        sd = doc.sound
        bgm = sd.bgm if not isinstance(sd.bgm, list) else [dict(id=g.id, t=resolve_anchor(g.from_, tb), **({"src": g.src} if g.src else {})) for g in sd.bgm]
        sound = dict(bgm=bgm, intensity=[(resolve_anchor(t, tb), v) for t, v in sd.intensity],
                     cues=[_cue(c, tb) for c in sd.cues])
        sound.update(sound_decisions(sd))   # v5.22.2 UF-16 — 있을 때만(없으면 sound dict 무변경) · v7.4.0 D935 noncommercial_ok 도 같이
    return keys, events + dips, sound


def shot_stages(doc: Direction, tb: Timebase, stages: "Callable[[str], Stage]") -> list[ShotStage]:
    """숏마다 (시각, 전환, 무대, 월드 x·y·w) — 무대 연속성 검사 입력(v4.1.0 D-0077). stages(이름) → 그 무대(StageSet.get)."""
    out: list[ShotStage] = []
    for s in doc.shots:
        name = doc.shot_stage(s)
        x, y = stages(name).to_world(**_where(s.camera, doc))
        out.append(ShotStage(t=resolve_anchor(s.at, tb), mode=s.mode, stage=name, x=x, y=y, w=_cam_w(s, stages(name)), reason=s.reason,
                             island=is_island_shot(doc, s, doc.main_stage())))
    return out


def _route_names(e: dict[str, Any]) -> list[str]:
    """route 이벤트가 가진 이름 — label·{path: 이름}(data 아래도)."""
    f = {**e, **(e.get("data") or {})}
    pts = f.get("pts")
    return [str(v) for v in (f.get("label"), pts.get("path") if isinstance(pts, dict) else None) if v]


def boundary_routes(doc: Direction, names: list[str]) -> list[str]:
    """경계선 이름을 단 경로(v4.7.0 back_and_forth D-0107 D2(b), M8 재발 방지) — `[boundary-as-route]` 한 줄씩.
    names = rules geo.boundary_names(부분 일치, 대소문자 무시). 경계선은 지도 경계 레이어가 그린다."""
    low = [n.lower() for n in names]

    def hit(s: str) -> Optional[str]:
        return next((n for n, k in zip(names, low) if k in s.lower()), None)

    out = [f"[boundary-as-route] paths {k!r} — 경계선 이름({n})을 단 경로. 경계선은 지도 경계 레이어가 그린다(route 금지)"
           for k in doc.paths if (n := hit(k))]
    for i, e in enumerate(doc.events):
        if e.get("type") != "route":
            continue
        found = next(((s, n) for s in _route_names(e) if (n := hit(s))), None)   # 이벤트당 한 줄(첫 일치)
        if found:
            out.append(f"[boundary-as-route] events[{i}] route {found[0]!r} — 경계선 이름({found[1]})을 단 route. 지도 경계선이 이미 있다")
    return out


def geo_unsourced(doc: Direction) -> list[dict[str, Any]]:
    """지도 좌표 중 출처(지명 사전·claim 위치)와 대조하지 않은 것(v4.7.0 D-0107 D2(b) — 지금은 warning, 사전·hard 는 G8).
    places(이름·lon·lat), paths(이름·점 수·양 끝), 인라인 좌표 marker·route(events[i]). 지도 무대가 아니면 호출하지 않는다."""
    out: list[dict[str, Any]] = [{"kind": "place", "name": k, "lonlat": [float(v[0]), float(v[1])]} for k, v in doc.places.items()]
    out += [{"kind": "path", "name": k, "points": len(v), "ends": [list(map(float, v[0])), list(map(float, v[-1]))]}
            for k, v in doc.paths.items() if v]
    for i, e in enumerate(doc.events):
        f = {**e, **(e.get("data") or {})}
        if e.get("type") == "marker" and "at_place" not in e and "lon" in f and "lat" in f:
            out.append({"kind": "marker", "name": f"events[{i}] {f.get('label') or ''}".strip(),
                        "lonlat": [float(f["lon"]), float(f["lat"])]})
        elif e.get("type") == "route" and isinstance(f.get("pts"), list) and f["pts"]:
            out.append({"kind": "route", "name": f"events[{i}] {f.get('label') or ''}".strip(), "points": len(f["pts"]),
                        "ends": [list(map(float, f["pts"][0])), list(map(float, f["pts"][-1]))]})
    return out


class _Loader(yaml.SafeLoader):
    """YAML 1.1 의 on/off/yes/no → bool 변환을 끈 안전 로더. 앵커 키 `off`(17 §2)가 False 로 바뀌지 않게 한다.
    true/false 만 bool 이다."""


_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:bool"] for k, v in yaml.SafeLoader.yaml_implicit_resolvers.copy().items()
}
yaml.add_implicit_resolver("tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
                           list("tTfF"), Loader=_Loader)


def yaml_load(text: str) -> object:
    """direction.yaml 전용 안전 로드(코드 실행 없음, off 키 보존)."""
    return yaml.load(text, Loader=_Loader)  # noqa: S506 — SafeLoader 하위 클래스


SOUND_DECISION_KEYS: tuple[str, ...] = ("no_music_decision", "noncommercial_ok")   # 연출 sound 의 결정 번호 — 믹서(audio.mix.Sound)까지 그대로 넘긴다


def sound_decisions(sd: Sound) -> dict[str, str]:
    """연출 sound 의 결정 번호 가운데 값이 있는 것 — 앵커 해석 뒤 sound dict 에 그대로 싣는다.
    v7.4.0 D935(PIPELINE-AP-029): noncommercial_ok 가 여기서 빠져, 비상업 전용 곡을 쓴 연출이 스키마는 통과하고 audio.mix 에서 "결정 번호 없음" 으로 멈췄다."""
    return {k: getattr(sd, k) for k in SOUND_DECISION_KEYS if getattr(sd, k)}


def load_direction_doc(path: Path) -> Direction:
    """direction.yaml → Direction. YAML 안전 로드만(코드 실행 없음)."""
    try:
        raw = yaml_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as ex:
        raise DirectionError(f"{path}: {ex}") from ex
    try:
        return Direction.model_validate(raw)
    except ValueError as ex:
        raise DirectionError(f"{path}: {ex}") from ex


__all__ = ["Direction", "DirectionError", "Shot", "Sound", "boundary_routes", "build", "geo_unsourced", "is_anchor", "load_direction_doc",
           "rendered_stages", "resolve_anchor", "shot_roles", "shot_stages", "stage_at", "stage_keys", "stage_track", "yaml_load"]


def map_theme_override_warning(mt: dict[str, Any]) -> list[str]:
    """[map-theme-override] warning(v5.18.0 D-0161 §7) — direction 이 장르 기본값과 다른 테마를 골랐을 때.
    시리즈 소속이면 시리즈 테마가 사유라 내지 않는다(D-0171, 시리즈와 다르면 series_theme_error 가 hard)."""
    if mt["declared"] and mt["effective"] != mt["genre_default"] and not mt["series"]:
        return [f"[map-theme-override] 지도 테마 {mt['effective']} — 장르 기본값 {mt['genre_default']} 과 다름: {mt['reason']}"]
    return []


def series_theme_error(mt: dict[str, Any], registry: Any) -> str | None:
    """[series-theme-mismatch] hard(v5.18.0 D-0171) — 시리즈 소속 영상의 유효 테마 ≠ 시리즈 map_theme 이면 오류 문구."""
    if not mt["series"]:
        return None
    ser = registry.series[mt["series"]]
    if mt["effective"] == ser.map_theme:
        return None
    return (f"[series-theme-mismatch] 시리즈 {mt['series']!r}({ser.title}) 테마 {ser.map_theme}({ser.decided_by}) ≠ "
            f"이 영상 {mt['effective']}({mt['source']}) — 시리즈 테마를 바꾸려면 사용자 결정 후 rules/series_registry.yaml")
