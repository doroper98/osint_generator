"""휘장 레지스트리 데이터 계약 (v2.4.0, back_and_forth D-0029 작업 3, 07 §5, 13).

`assets/emblems/registry.json`: 기관별 `{file, license, restrictions[], decision, reason, source_url, fetched_at}`.
결정은 코드가 내린다(D5 Fable 전결, README §7.2): 위키미디어 `Restrictions`(insignia·trademarked·personality 등)가
하나라도 있으면 `flag_fallback` — 렌더러는 휘장 대신 `fallback_flag` 국기 뱃지를 그린다. `user_decision` 상태는 없다.
파일에 적힌 decision 이 규칙 결과와 다르면 로드 오류다(손으로 `use` 로 바꿔 우회할 수 없다).

v4.8.0 back_and_forth D-0109(사용자 결정 D98): 사용자 예외 `user_exception: "D98"` 가 있는 항목만 제한(restrictions)을
넘어 `use` 가 된다. 라이선스·파일 조건은 그대로다. 예외는 `exception_scope`(용도 한정 문구)와 함께 적어야 하고,
허용 예외 목록 `USER_EXCEPTIONS` 밖의 번호는 로드 오류다(다른 제한 휘장은 그대로 D5).
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


EmblemDecision = Literal["use", "flag_fallback"]
ALLOWED_LICENSE_PREFIXES: tuple[str, ...] = ("public domain", "pd", "cc0", "cc by ", "cc-by-", "kogl type 1")


def is_sa(lic: str) -> bool:
    """CC BY-SA 계열인가(SA 조각)."""
    return "sa" in lic.strip().lower().replace("-", " ").split()


def media_license_allowed(lic: str) -> bool:
    """사진·영상 라이선스 관문(v7.4.0 사용자 결정 D612) — license_allowed(07 §3.2) + rules media.sa_allowed 이면 media.sa_licenses 의 CC BY-SA.
    NC·ND 는 여기서도 불허. 휘장·초상은 license_allowed 를 그대로 쓴다(SA 불허)."""
    if license_allowed(lic):
        return True
    from rules import load_rules  # noqa: PLC0415

    m = load_rules().media
    words = lic.strip().lower().replace("-", " ").split()
    return m.sa_allowed and is_sa(lic) and "nc" not in words and "nd" not in words \
        and lic.strip().lower() in {x.lower() for x in m.sa_licenses}


def restriction_hits(text: str) -> list[str]:
    """사진 쪽 설명란·태그·이용 조건 글에서 rules media.restriction_phrases 조각(대소문자 무시)을 찾는다(v7.4.0 D613, RIGHTS-AP-003).
    하나라도 있으면 라이선스 번호와 상관없이 거부한다 — CC 표시 위에 붙은 별도 조건(보도·공익 한정, 부분 복제·합성 금지)."""
    from rules import load_rules  # noqa: PLC0415

    low = (text or "").lower()
    return [p for p in load_rules().media.restriction_phrases if p.lower() in low]


def license_allowed(lic: str) -> bool:
    """07 §3.2 허용 라이선스: PD·CC0·CC BY(1.0~4.0)·KOGL 제1유형. CC BY-SA 는 불허(파생물 검토 필요)."""
    s = lic.strip().lower()
    if "sa" in s.replace("-", " ").split():
        return False
    return s.startswith(ALLOWED_LICENSE_PREFIXES) or s == "cc by"


# 사용자 예외(DECISIONS 번호 → 휘장 id). v4.8.0 D98 = 청와대(대통령 표장) — 청와대·대통령실 언급 문장의 식별 표시, 무가공, 크레딧
USER_EXCEPTIONS: dict[str, frozenset[str]] = {
    "D98": frozenset({"cheongwadae"}),
    "U20261004": frozenset({"nato"}),   # v5.5.0 사용자 직접 지시 2026-10-04 "nato 휘장도 제작해서" — Fable DECISIONS 기록 대기(D119 방식)
    # v5.15.0 back_and_forth D-0160(사용자 결정 D153, 2026-10-10) — 인물 초상 예외(같은 사전, 키 = 인물 id): 이재명 대통령 공식 초상
    # (대통령실, 공공누리 제4유형 — 출처표시·비상업·변경 금지). 개인 프로젝트로 조건 인지 후 사용. **배포(공개 게시) 전 재확인**.
    "U20261010": frozenset({"lee_jae_myung"}),
    # v5.21.0 back_and_forth D-0177(사용자 결정 D172, 2026-10-11) — **범주 예외**(키 = 범주, 자산 id 가 아니다): 보도 인용(press_quote).
    # 인용한 기사에 실린 통신사 사진 1장을 그 기사 카드의 프레스 칸에서만(저작권법 §28 취지, 개인 프로젝트). **공개 배포 전 재확인**.
    "U20261011": frozenset({"press_quote"}),
    # v7.4.0 back_and_forth D-0296(사용자 결정 D519, UF-165 "공식 로고를 띄워. 내가 지시한다", 2026-11-05) — 미국 민주당·공화당 공식 로고(상표,
    # Commons Restrictions trademarked). us_midterms_2026 정당 범례 뱃지 전용, 비공개 시청 한정(D264 scope private_only), 무가공(정사각 여백만).
    # 권리 기록·provenance(features_used.rights_exceptions)에 남긴다. **공개 배포 전 재확인**.
    "D519": frozenset({"dem_party", "rep_party"}),
}
PRESS_QUOTE = "press_quote"   # v5.21.0 — 미디어(사진) 범주 예외 이름


def person_exception_ok(pid: str, user_exception: Optional[str]) -> bool:
    """인물 권리 항목의 사용자 예외가 USER_EXCEPTIONS 에 등록돼 있는가(D-0160). 예외 없는 restricted 는 False."""
    return user_exception is not None and pid in USER_EXCEPTIONS.get(user_exception, frozenset())


def emblem_exception_ok(eid: str, user_exception: Optional[str]) -> bool:
    """휘장 권리 항목의 사용자 예외가 USER_EXCEPTIONS 에 그 휘장 id 로 등록돼 있는가(v7.4.0 D519). 예외 없는 restricted 는 False."""
    return user_exception is not None and eid in USER_EXCEPTIONS.get(user_exception, frozenset())


def press_exception_ok(user_exception: Optional[str]) -> bool:
    """미디어 사진의 사용자 예외가 보도 인용 범주(press_quote)인가(v5.21.0 D-0177). 예외 없는 restricted 사진은 False."""
    return user_exception is not None and PRESS_QUOTE in USER_EXCEPTIONS.get(user_exception, frozenset())


def decide_emblem(restrictions: list[str], license: str, has_file: bool,
                  user_exception: Optional[str] = None) -> tuple[EmblemDecision, str]:
    """휘장 사용 결정(D5 Fable 전결). 제한 하나라도 → 국기(사용자 예외면 제한만 넘는다, D98). 라이선스 불허·파일 없음 → 국기."""
    if restrictions and user_exception is None:
        return "flag_fallback", "restrictions: " + ", ".join(restrictions)
    if not has_file:
        return "flag_fallback", "no_emblem_file"
    if not license_allowed(license):
        return "flag_fallback", f"license_not_allowed: {license}"
    if restrictions:
        return "use", f"user_exception {user_exception}: restrictions {', '.join(restrictions)} — 용도 한정"
    return "use", "no_restrictions"


class EmblemEntry(_Strict):
    file: Optional[str] = None          # 프로젝트 assets/emblems/ 아래 파일명. flag_fallback 이면 받지 않는다
    title: Optional[str] = None         # Commons File: 제목
    license: str = ""
    author: str = ""
    restrictions: list[str] = Field(default_factory=list)
    decision: EmblemDecision
    reason: str = Field(min_length=1)
    fallback_flag: str = Field(pattern=r"^[a-z]{2}$")
    source_url: str = ""
    fetched_at: str = ""
    user_exception: Optional[str] = Field(default=None, pattern=r"^(D\d+|U\d{8})$")   # v4.8.0 D-0109 — 사용자 결정 번호(D98). U+날짜 = 사용자 직접 지시(v5.5.0)
    exception_scope: Optional[str] = None                                     # 예외의 용도 한정 문구(필수 — 예외가 있으면)

    @model_validator(mode="after")
    def _decision_matches_rule(self) -> "EmblemEntry":
        if self.user_exception is not None and not self.exception_scope:
            raise ValueError(f"user_exception={self.user_exception} 에 exception_scope(용도 한정) 없음")
        want, _ = decide_emblem(self.restrictions, self.license, self.file is not None, self.user_exception)
        if want != self.decision:
            raise ValueError(f"decision={self.decision} 이 규칙 결과 {want} 와 다르다(restrictions={self.restrictions}, "
                             f"license={self.license!r}, file={self.file}) — 휘장 결정은 코드가 한다(D5)")
        return self


class EmblemReconstruction(_Strict):
    """v7.4.0 전쟁사 D-0605 ②·D-0606 A — 유물 근거 진영 휘장 재작도(코드 벡터). 지어내지 않는다: 근거 유물·근거 사진 권리·재현 표기 필수."""

    glyph: str = Field(min_length=1)            # engine.glyphs.emblems.EMBLEMS 이름(시험이 레지스트리 대조)
    faction: str = Field(min_length=1)          # 진영(예: 카르타고)
    basis: str = Field(min_length=1)            # 어느 유물·사료에서 왔는지 한 줄
    basis_title: str = Field(min_length=1)      # 근거 사진 Commons File: 제목
    basis_url: str = Field(min_length=1)
    basis_license: str = Field(min_length=1)    # 근거 사진의 사진 라이선스(유물 아님)
    basis_author: str = Field(min_length=1)
    basis_created: str = Field(min_length=1)    # 유물 연대(EraDate 꼴)
    reconstruction: Literal[True]
    caption_label: str = Field(min_length=1)    # 화면 라벨(코드 조판) — 예: "비석 기호 재현(루브르 AO 5244)"

    @model_validator(mode="after")
    def _allowed(self) -> "EmblemReconstruction":
        if not license_allowed(self.basis_license):
            raise ValueError(f"재작도 근거 사진 라이선스 {self.basis_license!r} 불허(PD·CC0·CC BY 만)")
        if "재현" not in self.caption_label:
            raise ValueError(f"caption_label 에 '재현' 표기 필수: {self.caption_label!r}")
        return self


class EmblemRegistry(_Strict):
    schema_version: int = 1
    emblems: dict[str, EmblemEntry]
    reconstructions: dict[str, EmblemReconstruction] = Field(default_factory=dict)   # v7.4.0 D-0606 — 고대 진영 휘장 재작도

    @model_validator(mode="after")
    def _exceptions_known(self) -> "EmblemRegistry":
        bad = [f"{k}:{e.user_exception}" for k, e in self.emblems.items()
               if e.user_exception is not None and k not in USER_EXCEPTIONS.get(e.user_exception, frozenset())]
        if bad:
            raise ValueError(f"사용자 예외 목록(USER_EXCEPTIONS)에 없는 휘장 예외: {bad} — 다른 제한 휘장은 D5(국기 대체)")
        return self
