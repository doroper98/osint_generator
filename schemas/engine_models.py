"""새 엔진 데이터 계약 모음 (v2.1.0, D-0010 §1-8, 02 §2).

정의 위치는 각 패키지다 — 원고·타임라인은 `script/schema.py`, 카메라 키는 `engine/camera.py`,
이벤트는 `engine/events.py`. 여기서는 그것들을 한곳에서 import 할 수 있게 다시 내보내고,
자산 계약(Tier·RightsRegistry — 미디어는 schemas/media_models, v2.5.5)과 CLI 출력(StageResult, 16 §4)을 정의한다.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, RootModel, model_validator

from engine.camera import CamKey
from engine.events import (ArticleEvent, BadgeEvent, BarrierEvent, BoomEvent, ClipEvent, CountryEvent,
                           CutoutEvent, DipEvent, MarkerEvent, PanelPrecedent, PanelRelation, PanelStatement,
                           PanelTimeline, PanelVersus, PhotoEvent, RouteEvent, ShipsEvent, TankerLoopEvent)
from script.schema import Card, Plan, PlanSentence, Scene, Script, Sentence

__all__ = [
    "ArticleEvent", "BadgeEvent", "BarrierEvent", "BoomEvent", "CamKey", "Card", "ClipEvent",
    "CountryEvent", "CutoutEvent", "DipEvent", "MarkerEvent", "PanelPrecedent",
    "PanelRelation", "PanelStatement", "PanelTimeline", "PanelVersus", "PhotoEvent", "Plan", "PlanSentence",
    "RightsRegistry", "RightsStatus", "AssetRights", "RouteEvent", "Scene", "Script", "Sentence", "ShipsEvent", "StageResult", "TankerLoopEvent",
    "Tier", "CatalogFrame", "CatalogFrames",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tier(_Strict):
    """지형 티어 (02 §2.5 tiers.pkl 한 항목)."""

    lon0: float
    lon1: float
    lat0: float
    lat1: float
    ppd: int
    tiles: str
    z: int
    levels: list[int] = Field(min_length=1)
    blend: Optional[Literal["relative"]] = None   # v7.4.0 D-0630 §2(UF-261) — 겹친 상세 티어 이음(없음 = v3 블렌딩)


RightsStatus = Literal["rights_clear", "restricted", "unverified"]


class PersonRights(_Strict):
    src: str
    license: str = Field(min_length=1)
    artist: str                                   # = author (07 §7.1 v3 이름 유지)
    url: str                                      # = source_url
    title: Optional[str] = None
    rights_status: Optional[RightsStatus] = None  # v2.4.0 — commons_fetch·portrait_fallback 이 기록
    retrieved_at: Optional[str] = None
    processing: Optional[dict[str, object]] = None  # 가공 도구·파라미터·원본(C9, G4-10)
    # v5.15.0 D-0160 — 사용자 예외(schemas.emblem_models.USER_EXCEPTIONS). restricted 자산은 예외가 있어야 렌더된다(engine.credits)
    user_exception: Optional[str] = Field(default=None, pattern=r"^(D\d+|U\d{8})$")
    exception: Optional[str] = None                 # 예외 사유·조건 문구(예외가 있으면 필수)

    @model_validator(mode="after")
    def _exception_text(self) -> "PersonRights":
        if self.user_exception is not None and not self.exception:
            raise ValueError(f"user_exception={self.user_exception} 에 exception(사유·조건) 없음")
        return self


class EmblemRights(_Strict):
    license: str = Field(min_length=1)
    url: str
    title: str
    restrictions: str = ""
    rights_status: Optional[RightsStatus] = None
    retrieved_at: Optional[str] = None
    processing: Optional[dict[str, object]] = None  # v5.5.0 — 원형 뱃지용 자르기 등 가공 기록(C9). 색·도형 가공은 금지
    # v7.4.0 D519(UF-165) — restricted 휘장의 사용자 예외(schemas.emblem_models.USER_EXCEPTIONS). 예외가 있으면 사유 문구 필수
    user_exception: Optional[str] = Field(default=None, pattern=r"^(D\d+|U\d{8})$")
    exception: Optional[str] = None
    scope: Optional[Literal["private_only"]] = None   # D264 비공개 시청 한정

    @model_validator(mode="after")
    def _exception_text(self) -> "EmblemRights":
        if self.user_exception is not None and not self.exception:
            raise ValueError(f"user_exception={self.user_exception} 에 exception(사유·조건) 없음")
        return self


class AssetRights(_Strict):
    """국기·음악·폰트·지도 데이터·내레이션 등 묶음 자산 권리(v2.4.0, 07 §7.2)."""

    name: str = Field(min_length=1)
    license: str = Field(min_length=1)
    author: str = ""
    url: str = ""
    rights_status: RightsStatus = "rights_clear"
    layers: list[str] = Field(default_factory=list)   # v7.4.0 D-0229 §2.1-2 — 지도 데이터가 쓰는 레이어 이름(기록용, 크레딧 문구에는 넣지 않는다)


class RightsRegistry(_Strict):
    """권리 레지스트리 (02 §2.5, C9). 뱃지가 쓰는 인물·휘장은 전부 여기에 있어야 한다.

    v2.4.0: 엔딩 크레딧 자동 나열(07 §7.2)을 위해 flags·music·fonts·map·narration 절 추가(선택 — C3 호환).
    미디어(사진·영상)는 `media/media_registry.json` 이 권리 기록이다(14 §6).
    """

    people: dict[str, PersonRights] = Field(default_factory=dict)
    emblems: dict[str, EmblemRights] = Field(default_factory=dict)
    flags: dict[str, AssetRights] = Field(default_factory=dict)
    music: dict[str, AssetRights] = Field(default_factory=dict)
    fonts: dict[str, AssetRights] = Field(default_factory=dict)
    map: dict[str, AssetRights] = Field(default_factory=dict)
    narration: dict[str, AssetRights] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _person_exceptions(self) -> "RightsRegistry":
        from schemas.emblem_models import person_exception_ok  # noqa: PLC0415

        bad = [f"{k}:{e.user_exception}" for k, e in self.people.items()
               if e.user_exception is not None and not person_exception_ok(k, e.user_exception)]
        if bad:
            raise ValueError(f"사용자 예외 목록(USER_EXCEPTIONS)에 없는 인물 예외: {bad}")
        return self


class StageResult(_Strict):
    """엔진 CLI 표준 출력 (16 §4). drops 가 있으면 ok=False(15 P6)."""

    ok: bool
    stage: str
    artifacts: dict[str, str] = Field(default_factory=dict)
    provenance: Optional[dict] = None
    drops: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)  # v2.3.0 optional — ok 를 막지 않는 알림(원고 린트 경고 등)

    @model_validator(mode="after")
    def _drops_fail(self) -> "StageResult":
        if self.ok and (self.drops or self.errors):
            raise ValueError("drops 또는 errors 가 있으면 ok 일 수 없다")
        return self


class CatalogFrame(_Strict):
    """카탈로그 판 표본 한 개(v7.4.0 D-0251) — 라벨에 그린 것과 같은 값(engine.layers.catalog.draw_label)."""

    t: float
    lines: list[str]
    elements: list[str]      # 레지스트리 이름(panel:<kind>·primitive:<id>·badge:<kind>)
    fonts: list[str]         # 실제로 그린 rules fonts 키
    truncated: list[str] = Field(default_factory=list)   # max_lines 를 넘어 라벨에서 빠진 요소(D-0252)


class CatalogFrames(_Strict):
    """out/catalog_frames.json — tools/catalog_table.py 입력."""

    schema_version: int = 1
    sample_every_sec: float = Field(gt=0)
    frames: list[CatalogFrame] = Field(min_length=1)
