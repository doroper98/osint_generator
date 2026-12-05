"""장르 프로필 `genres/<genre>.yaml` — Pydantic 계약 (v4.2.0, docs/handoff/20 §1.2·§3, back_and_forth D-0081 작업 1).

장르 층(20 §1.2)을 선언하는 파일이다. 불변 층(20 §1.1)은 여기서 바꿀 수 없다 — 이 모델에는 그 자리가 없다.

이름 규칙(15 P10 — 미등록 이름 = 로드 오류):
- `stage.primary`·`secondary` ∈ `rules registries.stages`(구현됨). `status: proposed` 만 `registries.stages_planned` 도 허용.
- `primitives.reuse` ∈ registries 의 등록 요소(event_types ∪ panel_kinds ∪ badge_kinds ∪ primitives).
- `primitives.new` ∈ `registries.primitives`. `status: proposed` 만 `registries.primitives_planned` 도 허용(D-0082 쟁점 1 A).
- `qa_extra` ∈ 결정적 검사 id(`engine.checks.HARD ∪ WARN`). `status: proposed` 만 `rules qa_checks.planned` 도 허용.
- `color_semantics` 값 = `#rrggbb`, `rgba(r,g,b,a)`(r·g·b 0~255, a 0~1), 또는 색 토큰 이름(`registries.accents`).
- `status: approved` 는 사용자 승인 뒤에만(20 §3). approved 가 planned 를 참조하면 오류.
"""

from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

GenreStatus = Literal["proposed", "approved"]
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
RGBA_RE = re.compile(r"^rgba\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*([0-9]*\.?[0-9]+)\s*\)$")
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TimelineLane(_Strict):
    """시간축 무대의 레인(20 §3 stage.timeline.lanes). 무대 구현은 G3 — 여기서는 모양만 고정한다."""

    id: str
    label: str
    kind: Literal["step", "line", "bars"]   # v7.4.0 D-0274 §1① — 사건 레인(pins) 삭제: 핀은 값 레인 위 점(UF-142). bars = v7.4.0 D-0278 §4.3(분기 실적 막대 레인 — 축 하한 0, 렌더러는 T3)
    unit: Optional[str] = None


class TimelineSettings(_Strict):
    lanes: list[TimelineLane] = Field(min_length=1)


class GenreStage(_Strict):
    """주 무대 1 + 보조 무대(20 §2.2-1) + 무대별 설정(그 무대 이름을 키로)."""

    primary: str
    secondary: list[str] = Field(default_factory=list)
    # v7.4.0 D-0304 ①(R-0291) — 차트 아일랜드 숏 전용 무대(주 무대 backdrop 에서 stage: timeline 숏 = 아일랜드 뷰포트 카메라, D-0126 Q1).
    # 보조 무대 수(rules stage.max_secondary)에 세지 않는다 — engine.shots.stage_continuity 가 아일랜드 숏을 무대 전환에서 빼는 것과 같은 뜻.
    # Direction 은 아일랜드 숏에만 이 무대를 허용한다(최상위 stage·일반 숏은 주·보조만)
    island_stages: list[str] = Field(default_factory=list)
    mercator: Optional[dict[str, Any]] = None
    timeline: Optional[TimelineSettings] = None
    chart_wall: Optional[dict[str, Any]] = None
    flow: Optional[dict[str, Any]] = None
    structure: Optional[dict[str, Any]] = None
    document: Optional[dict[str, Any]] = None

    def names(self) -> list[str]:
        return [self.primary, *self.secondary]

    def all_names(self) -> list[str]:
        """주·보조 + 아일랜드 전용 무대(v7.4.0 D-0304) — 무대 설정 키·레지스트리 점검 대상."""
        return [*self.names(), *self.island_stages]

    def settings(self) -> dict[str, object]:
        return {k: v for k in ("mercator", "timeline", "chart_wall", "flow", "structure", "document") if (v := getattr(self, k)) is not None}

    @model_validator(mode="after")
    def _shape(self) -> "GenreStage":
        if len(set(self.names())) != len(self.names()):
            raise ValueError(f"stage: 무대 이름 중복 {self.names()}")
        if set(self.island_stages) & set(self.names()) or len(set(self.island_stages)) != len(self.island_stages):
            raise ValueError(f"stage.island_stages {self.island_stages} 는 주·보조 무대와 겹치지 않고 중복 없음")
        if self.island_stages:
            from engine.stage import screen_stage  # noqa: PLC0415

            if not screen_stage(self.primary):
                raise ValueError("stage.island_stages 는 주 무대가 화면 공간 무대(backdrop·studio)일 때만(차트 아일랜드 = 화면 위 뷰포트, D-0126 Q1)")
        # v7.4.0 UF-403 — 장르는 톤 프리셋: 무대별 기본 설정(예: 지도 테마)은 주·보조 무대가 아니어도 둔다(연출이 그 무대를 고르면 기본값이 된다)
        return self


class GenrePrimitives(_Strict):
    reuse: list[str] = Field(min_length=1)
    new: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _shape(self) -> "GenrePrimitives":
        for k in ("reuse", "new"):
            v = getattr(self, k)
            if len(set(v)) != len(v):
                raise ValueError(f"primitives.{k} 중복")
        both = sorted(set(self.reuse) & set(self.new))
        if both:
            raise ValueError(f"primitives: reuse 와 new 에 같은 이름 {both}")
        return self


class GenreDataSources(_Strict):
    required_fields: list[str] = Field(min_length=1)


class GenreNarration(_Strict):
    """원고 규칙 스위치(20 §7). 문장은 `rules genre_prompt.narration` 의 같은 키(v4.4.0 D-0090 작업 1)."""

    define_terms_once: bool = False
    attribute_causality: bool = False            # v4.4.0 — 인과 귀속(20 §7)
    numbers_per_sentence_max: Optional[int] = Field(default=None, ge=1)   # v4.4.0 — 문장당 숫자 상한(20 §7)
    forecast_attribution: bool = False           # v4.4.0 — 전망 귀속·점도표는 약속 아님(20 §5.2)
    # v7.4.0 전쟁사 W2(back_and_forth D-0600 §2·§4, D-0307 §4) — 문장은 rules genre_prompt.narration 같은 키
    etymology_once: bool = False                 # 지명 유래는 첫 등장 때 한 문장(출처·확신도 있는 것만)
    past_tense: bool = False                     # 과거 시제 서술
    fact_sentences_per_min_max: Optional[int] = Field(default=None, ge=1)   # 분당 사실 문장 상한
    art_history_line: bool = False               # 작품마다 미술사 한 문장(레코드 art_history)을 내레이션 또는 캡션 둘째 줄로
    source_quote: bool = False                   # 사료 인용은 quote(저자·권·절)
    evidence_first: bool = False                 # 미술·기록·사진·영상이 주된 화면 재료(UF-206) — 문장마다 지도와 번갈아
    company_metric_attribution: bool = False     # v7.4.0 D-0278 §4.3 — 회사 산정 지표(비GAAP·가이던스) 귀속
    consensus_attribution: bool = False          # v7.4.0 D-0278 §4.3 — 예상치 = 집계 기관 + 매체 귀속
    price_window_attribution: bool = False       # v7.4.0 D-0278 §4.3 — 주가 반응 창(시간외·종가) 명시
    recurring_model: bool = False                # v7.4.0 UF-400 — 설명 모형을 한 번 세우고 사례마다 되부른다(영상 분석 §5.3)
    avoid: list[str] = Field(default_factory=list)


class GenreMedia(_Strict):
    preferred: list[str] = Field(min_length=1)


class GenreProfile(_Strict):
    """장르 프로필 최상위 모델(20 §3)."""

    schema_version: Literal[1] = 1
    genre: str
    status: GenreStatus
    stage: GenreStage
    color_semantics: dict[str, str] = Field(min_length=1)
    primitives: GenrePrimitives
    badges: dict[str, Literal["from_library", "rights_check"]] = Field(default_factory=dict)
    data_sources: Optional[GenreDataSources] = None
    narration: Optional[GenreNarration] = None
    media: Optional[GenreMedia] = None
    qa_extra: list[str] = Field(default_factory=list)
    photo_age_check: bool = True   # v7.4.0 D-0327 — [photo-age] warning(역사 장르는 false)
    # v7.4.0 UF-147(D-0302 ⑤) — 템플릿 표시 줄 문구("실적 발표 템플릿"). 있으면 타이틀 부제 앞·엔딩 카드 머리 줄에 코드가 조판([template-label-missing] hard)
    template_label: Optional[str] = Field(default=None, min_length=1)
    # v7.4.0 D-0278 §4.3 — 엔딩 카드 투자 고지(rules end_card.notice_invest). true 인데 그리지 않으면 [invest-notice-missing] hard
    invest_notice: bool = False
    # v7.4.0 D-0310 §1-1(UF-155) — 화면 팔레트(rules palettes 이름). 없으면 기존 색. 없는 이름 = 오류(engine.style.apply_palette)
    palette: Optional[str] = None

    @field_validator("genre")
    @classmethod
    def _name(cls, v: str) -> str:
        if not NAME_RE.match(v):
            raise ValueError(f"genre 이름은 영문 소문자 snake_case: {v!r}")
        return v

    def elements(self) -> set[str]:
        """이 장르의 추천 요소 이름(reuse ∪ new) — 프롬프트 안내용. v7.4.0 UF-403: 허용 집합이 아니다(연출은 등록 요소 전부를 쓴다, checks genre_elements)."""
        return set(self.primitives.reuse) | set(self.primitives.new)

    @model_validator(mode="after")
    def _registries(self) -> "GenreProfile":
        from rules import load_rules  # noqa: PLC0415

        rules = load_rules()
        reg = rules.registries
        proposed = self.status == "proposed"
        errs: list[str] = []
        stages_ok = set(reg.stages) | (set(reg.stages_planned) if proposed else set())
        for s in self.stage.all_names():
            if s not in stages_ok:
                why = "구현 전(stages_planned) — approved 는 등록 무대만" if s in reg.stages_planned else "레지스트리에 없음"
                errs.append(f"stage {s!r}: {why}")
        if len(self.stage.secondary) > rules.stage.max_secondary:
            errs.append(f"stage.secondary {len(self.stage.secondary)}개 > rules stage.max_secondary {rules.stage.max_secondary}")
        registered = registered_elements()
        errs += [f"primitives.reuse {x!r}: 등록 요소가 아님(registries event_types·panel_kinds·badge_kinds·primitives)"
                 for x in self.primitives.reuse if x not in registered]
        new_ok = set(reg.primitives) | (set(reg.primitives_planned) if proposed else set())
        for x in self.primitives.new:
            if x not in new_ok:
                why = ("구현 전(primitives_planned) — approved 는 등록 프리미티브만" if x in reg.primitives_planned
                       else "registries.primitives 에 없음")
                errs.append(f"primitives.new {x!r}: {why}")
        checks_ok = check_ids() | (set(rules.qa_checks.planned) if proposed else set())
        for q in self.qa_extra:
            if q not in checks_ok:
                why = "G3 예정(qa_checks.planned) — approved 는 구현된 검사만" if q in rules.qa_checks.planned else "결정적 검사 id 가 아님"
                errs.append(f"qa_extra {q!r}: {why}")
        for k, v in self.color_semantics.items():
            if not (HEX_RE.match(v) or _rgba_ok(v) or v in reg.accents):
                errs.append(f"color_semantics.{k} {v!r}: #rrggbb · rgba(r,g,b,a) · 색 토큰({reg.accents}) 중 하나가 아님")
        if errs:
            raise ValueError(f"장르 프로필 {self.genre!r}({self.status}) 점검 실패: " + "; ".join(errs))
        return self


def _rgba_ok(v: str) -> bool:
    m = RGBA_RE.match(v)
    return bool(m) and all(int(m.group(i)) <= 255 for i in (1, 2, 3)) and float(m.group(4)) <= 1


def registered_elements() -> set[str]:
    """등록 요소 이름 전부(연출이 쓸 수 있는 이벤트·패널·뱃지·프리미티브 종류)."""
    from rules import load_rules  # noqa: PLC0415

    reg = load_rules().registries
    return set(reg.event_types) | set(reg.panel_kinds) | set(reg.badge_kinds) | set(reg.primitives)


def check_ids() -> set[str]:
    """결정적 검사 id(engine.checks HARD ∪ WARN) — qa_extra 가 참조할 수 있는 이름."""
    from engine.checks import HARD, WARN  # noqa: PLC0415

    return set(HARD) | set(WARN)


__all__ = ["GenreProfile", "GenreStage", "GenreStatus", "TimelineLane", "check_ids", "registered_elements"]
