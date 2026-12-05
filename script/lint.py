"""원고 린트 (v2.3.0, plan3 `BANNED, lint()`, 03 §2, back_and_forth D-0021 작업 2).

패턴·수치는 `rules/video_rules.yaml`에서 읽는다(15 P3). 금지 문구의 정본은 규칙 파일
`banned_phrases.patterns` 하나다 — `docs/ANTIPATTERNS/LLM_ANTIPATTERNS.md` LLM-AP-006 은 참조만 한다.

오류(하나라도 있으면 plan 실패):
- slop: AI 상투 문구(banned_phrases.patterns)
- tts-symbol: 발음 텍스트 안의 숫자·기호(tts_rules.forbidden_chars_regex, TTS-AP-021~025·058)
- emphasis-missing: 강조어가 자막에 없음(tts_rules.emphasis_must_be_substring)

경고(plan 은 진행, StageResult.warnings 로 보고):
- tts-risk: 발음 텍스트의 TTS-위험 표기(URL·파일명·버전·시각 콜론·날짜 점·화살표·범위·천단위 콤마·붙은 단위·
  슬래시·기호·로마자). 패턴은 `rules tts_risk`(v3.0.0, 옛 orchestrator/tts_lint 병합 — 16 §3, D-0040 작업 8)
- source-missing: `sources` 가 빈 문장(03 §3 "모든 수치에 출처"). **숫자·날짜가 있는 문장이면 오류**(v3.2.0 D-0051 작업 8 격상)
- attribution: unverified claim 을 인용하는데 자막에 귀속 표현(`script_schema.attribution_markers`)이 없음(18 §3-3)

오류(v3.2.0 추가):
- source-unknown: 문장 sources 가 `intake/claims.json` 밖 id(claims.json 이 없는 프로젝트면 sources 가 있는 문장 전부).
  v4.3.0 D-0088: `series:<id>` 는 데이터 레코드 참조 — 레코드 파일이 없을 때만 오류
- series-value-mismatch: series 참조 문장의 자막 N%·N%p 가 레코드 값과 다름·빈 달 값 언급·대조 불가(script/series_refs.py)
- subtitle-lines: 자막이 script_schema.subtitle_max_lines 줄을 넘음(렌더러와 같은 글꼴·폭으로 실측 wrap)

CLI (v3.0.0, 16 §4 `direction_validate` 의 6.9 전 대체 — D-0040 작업 4):
    python -m script.lint <proj>   → script.yaml 을 Script 로 로드 + 린트 + 검증 라벨 재계산·대조(D-0043),
                                     마지막 줄 StageResult JSON
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import sys
from pathlib import Path
from typing import Literal

import cairo
from pydantic import BaseModel, ConfigDict

from rules import load_rules
from schemas.era_date import EraDate, is_era_date, parse_era_date
from schemas.war_history import FORCE_PREFIX
from script.schema import Scene, Script

Severity = Literal["error", "warning"]
NUMERIC = re.compile(r"\d")   # 숫자·날짜가 있는 자막 문장


class LintIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    severity: Severity
    sid: str
    detail: str
    text: str

    def line(self) -> str:
        return f"[{self.kind}] {self.sid}: {self.detail} — {self.text}"


class LintReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issues: list[LintIssue]

    @property
    def errors(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "warning"]


def subtitle_lines(text: str) -> int:
    """렌더러(engine/subtitles.draw_subtitle)와 같은 글꼴·크기·폭으로 wrap 한 줄 수."""
    from engine.style import SUBTITLE, SUBTITLE_WRAP_PX  # noqa: PLC0415 — 글꼴 로딩은 필요할 때만
    from engine.typography import wrap  # noqa: PLC0415

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)
    return len(wrap(cairo.Context(surf), text, SUBTITLE_WRAP_PX, SUBTITLE.size, "sansm"))


# ------------------------------------------------------------------ TTS-위험 표기 (옛 orchestrator/tts_lint)
def _risk_patterns() -> list[tuple[str, "re.Pattern[str]", str]]:
    return [(p.kind, re.compile(p.regex, re.IGNORECASE if p.ignore_case else 0), p.hint)
            for p in load_rules().tts_risk.patterns]


def tts_risks(text: str) -> list[tuple[str, str, str]]:
    """발음 텍스트에서 TTS-위험 표기 [(종류, 조각, 힌트)]. 같은 (종류, 조각)은 한 번,
    로마자는 더 구체적인 종류(covered_before_roman)가 덮은 구간이면 생략한다."""
    if not text:
        return []
    covered_kinds = set(load_rules().tts_risk.covered_before_roman)
    out: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    covered: list[tuple[int, int]] = []
    for kind, pattern, hint in _risk_patterns():
        for m in pattern.finditer(text):
            if kind == "roman_letters" and any(cs <= m.start() and m.end() <= ce for cs, ce in covered):
                continue
            key = (kind, m.group(0))
            if key in seen:
                continue
            seen.add(key)
            out.append((kind, m.group(0)[:60], hint))
            if kind in covered_kinds:
                covered.append(m.span())
    return out


def spoken_risks(spoken: str) -> list[tuple[str, str, str]]:
    """v5.3.0 TTS-AP-071~073 — 사전 적용 뒤 합성 문자열의 위험 표기 [(종류, 조각, 힌트)]. 패턴 = rules tts_risk.spoken_patterns."""
    out: list[tuple[str, str, str]] = []
    for p in load_rules().tts_risk.spoken_patterns:
        for m in re.finditer(p.regex, spoken, re.IGNORECASE if p.ignore_case else 0):
            if (p.kind, m.group(0)) not in {(k, s) for k, s, _ in out}:
                out.append((p.kind, m.group(0), p.hint))
    return out


# ------------------------------------------------------------------ 발음 변환 (옛 orchestrator/tts_pronounce, v0.34.10)
# 한자어 숫자 자동 변환 + JSON 음차 사전(경로 = rules pronounce.dict_path). 번들 어댑터(bundle/text)가 쓴다.
# 한 숫자의 음절은 붙여 쓴다(TTS-AP-058). 자막은 원본 유지 — 변환은 발음 텍스트만.
_ONES = ["", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구"]


def _num_to_sino_under_1000(n: int) -> str:
    """1 ≤ n ≤ 999 를 한자어로. 단위는 '백십사' 처럼 단위어 우선 (자릿수 1 일 때
    `일백`/`일십` 생략).

    **한 숫자 안에서는 음절을 절대 띄우지 않는다** (TTS-AP-058) — 예전에는 prosody
    힌트라며 "백 육 십 팔" 로 띄웠으나, ElevenLabs 는 공백을 만나면 국어의 연음(자음
    동화)을 끊어 "백육십"[뱅뉵씹] 을 [배·규·씹] 으로 또박또박 읽고, 소수점 앞에서도
    반박자 쉰다. 붙여 써야 모델이 연음/운율을 자연히 적용한다."""
    if n == 0:
        return ""
    hundred, rest = divmod(n, 100)
    ten, one = divmod(rest, 10)
    parts: list[str] = []
    if hundred:
        parts.append("백" if hundred == 1 else f"{_ONES[hundred]}백")
    if ten:
        parts.append("십" if ten == 1 else f"{_ONES[ten]}십")
    if one:
        parts.append(_ONES[one])
    return "".join(parts)


def num_to_sino_kr(n: int) -> str:
    """0 ≤ n ≤ 99,999,999 를 한자어로. 99,999,999 이상은 그대로 반환(드물고
    OSINT 영상에선 만 단위 이상 거의 안 씀, 안전 폴백).

    한 숫자의 음절은 붙여서 반환 (TTS-AP-058) — 연음/운율 보존."""
    if n == 0:
        return "영"
    if n < 1000:
        return _num_to_sino_under_1000(n)
    if n < 10000:
        thousand, rest = divmod(n, 1000)
        head = "천" if thousand == 1 else f"{_ONES[thousand]}천"
        return f"{head}{_num_to_sino_under_1000(rest)}" if rest else head
    if n < 100_000_000:
        man, rest = divmod(n, 10000)
        head = f"{num_to_sino_kr(man)}만"
        return f"{head}{num_to_sino_kr(rest)}" if rest else head
    return str(n)


# 숫자 + 한글 (단위어가 바로 붙는 경우 = "80달러", "19일") 패턴. num_to_sino_kr 의 결과
# 뒤에 단위 한글이 붙으면 자연스럽게 공백 1 칸 삽입해 prosody 보정.
_NUM_THEN_HANGUL_RE = re.compile(r"(?<!\d)(\d{1,8})(?=[가-힣])")
_NUM_RE = re.compile(r"(?<!\d)(\d{1,8})(?!\d)")


def apply_dict(text: str, mapping: dict[str, str] | None = None) -> str:
    """사전 치환만(`_` 메타 제외) — apply_pronunciation 1) 단계와 합성 직전 명시 tts(`pronounce_tts`)가 같은 함수.
    v5.2.0(TTS-AP-069): 한 번 훑기 — 각 위치에서 가장 긴 key 하나만 치환하고, 치환된 글자는 다시 치환하지 않는다.
    그래서 긴 예외 항목(예: "브렌트유가" → "브렌트유가", 명사 + 조사 '가')이 짧은 항목("유가" → "유까", 油價)을 막는다."""
    keys = sorted((k for k in (mapping or {}) if not k.startswith("_") and k), key=len, reverse=True)
    if not keys:
        return text
    sk = load_rules().tts_rules.short_key_boundary   # v7.4.0 D-0246 보충 — 한글 짧은 키는 어절 경계(또는 수사 음절) 뒤에서만
    allow = sk.allow_after if sk else ""

    def _alt(k: str) -> str:
        if sk and len(k) <= sk.max_len and all("가" <= c <= "힣" for c in k):
            return f"(?:(?<![가-힣])|(?<=[{re.escape(allow)}])){re.escape(k)}" if allow else f"(?<![가-힣]){re.escape(k)}"
        return re.escape(k)

    pat = re.compile("|".join(_alt(k) for k in keys))
    return pat.sub(lambda m: (mapping or {})[m.group(0)], text)


def pronounce_tts(tts: str, mapping: dict[str, str] | None = None) -> str:
    """합성 직전 발음 사전(v5.1.0 back_and_forth D-0121 §D, TTS-AP-067·068 구조 조치) — 원고가 tts 를 명시해도 사전을 거친다.
    숫자 변환은 하지 않는다(명시 tts 는 이미 한글). 치환이 있었을 때만 공백을 정리한다(치환 없는 문장의 캐시 키 불변). 멱등."""
    mp = load_pronounce_dict() if mapping is None else mapping
    out = apply_dict(tts, mp)
    for glued, spaced in letter_spacing(mp).items():   # v5.6.0 TTS-AP-075 — 붙은 글자 이름 연속 띄우기(등재 약어·사전 값만)
        out = out.replace(glued, spaced)
    return tts if out == tts else re.sub(r"\s+", " ", out).strip()


@functools.lru_cache(maxsize=1)
def _letter_names() -> tuple[str, ...]:
    return tuple(sorted(load_rules().tts_rules.letter_names, key=len, reverse=True))


@functools.lru_cache(maxsize=1)
def _acronym_letters() -> frozenset[str]:
    return frozenset(a.letters for a in load_rules().tts_rules.acronyms)


def letter_split(s: str) -> list[str] | None:
    """s 가 알파벳 글자 이름(rules tts_rules.letter_names)만으로 이뤄졌으면 글자 목록, 아니면 None(긴 이름 먼저)."""
    names = _letter_names()
    out: list[str] = []
    i = 0
    while i < len(s):
        n = next((x for x in names if s.startswith(x, i)), None)
        if n is None:
            return None
        out.append(n)
        i += len(n)
    return out


def letter_spacing(mapping: dict[str, str]) -> dict[str, str]:
    """{붙은 글자 연속: 띄운 형태} — 등재 약어 letters + 발음 사전 값의 각 어절 중 글자 이름 2개 이상으로만 된 것."""
    return _letter_spacing(frozenset(w for v in mapping.values() for w in v.split()))


@functools.lru_cache(maxsize=8)
def _letter_spacing(words: frozenset[str]) -> dict[str, str]:
    cands = set(_acronym_letters()) | set(words)
    out: dict[str, str] = {}
    for c in cands:
        parts = letter_split(c) if c else None
        if parts and len(parts) >= 2:
            out[c] = " ".join(parts)
    return dict(sorted(out.items(), key=lambda kv: -len(kv[0])))


def apply_pronunciation(text: str, mapping: dict[str, str] | None = None) -> str:
    """텍스트를 narration 용 음차로 변환.

    1) `mapping` (사용자 사전) 의 key 가 text 에 있으면 value 로 치환 — 가장 우선.
    2) 남은 숫자(연속 1~8자리) 는 한자어로 자동 변환.
       2-1) 숫자 바로 뒤에 한글 단위어가 붙어있으면 (예: "80달러", "19일") 사이에
            공백 한 칸 삽입 — TTS 가 단위어 발음을 분리 적용하도록.

    단어 경계: mapping key 가 한국어이므로 `\b` 가 작동 안 함. 단순 substring 치환을
    긴 key 부터 적용해 부분 매칭 충돌 회피.
    """
    out = apply_dict(text, mapping)
    # 숫자 + 단위어 사이 공백 보정 → "팔십 달러", "십 구 일".
    out = _NUM_THEN_HANGUL_RE.sub(
        lambda m: num_to_sino_kr(int(m.group(1))) + " ", out
    )
    out = _NUM_RE.sub(lambda m: num_to_sino_kr(int(m.group(1))), out)
    return out


@functools.lru_cache(maxsize=1)
def pronounce_dict_path() -> Path:
    return Path(__file__).resolve().parent.parent / load_rules().pronounce.dict_path


def load_pronounce_dict(path: Path | None = None) -> dict[str, str]:
    """JSON 음차 사전. 없거나 깨지면 오류(v3.0.0 — 옛 빈 dict 조용한 폴백 제거, 15 P6). `_` 로 시작하는 키는 메타."""
    p = path or pronounce_dict_path()
    raw = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{p}: 발음 사전은 JSON 객체여야 한다")
    file_map = {str(k): str(v) for k, v in raw.items() if isinstance(k, str) and not k.startswith("_")}
    out = tensification_entries(file_map)   # v7.4.0 D-0246(UF-127) — 규칙에서 생성한 예외 항목(파일 항목이 같은 key 면 파일이 이긴다)
    out.update(file_map)
    return out


def load_pronounce_dict_file() -> dict[str, str]:
    """사전 파일 항목만(규칙 생성 항목 제외) — tensification_entries 가 명사 자체 읽기를 찾을 때."""
    raw = json.loads(pronounce_dict_path().read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in raw.items() if isinstance(k, str) and not k.startswith("_")}


def tensification_entries(file_map: dict[str, str] | None = None) -> dict[str, str]:
    """rules tts_rules.tensification_traps → 발음 사전 항목 {명사+조사: spoken}. 사전의 "유가"(油價 → 유까) 치환이 '…유 + 조사 가' 를
    바꾸지 못하게 더 긴 key 로 막는다(apply_dict 최장 일치, TTS-AP-069·083). 손으로 명사별 항목을 넣지 않는다(P3)."""
    tt = load_rules().tts_rules.tensification_traps
    if tt is None:
        return {}
    fm = file_map or {}   # 명사 자체에 사전 항목이 있으면(원유 → 워뉴) 그 읽기를 쓴다 — 예외가 명사 읽기를 지우지 않게
    return {f"{n}{p}": tt.spoken.replace("{noun}", fm.get(n, n)).replace("{particle}", p) for n in tt.suffix_nouns for p in tt.particles}


def attribution_mode(proj: "Path | None", script: Script) -> str:
    """v7.4.0 D-0233(UF-117) — 보도 귀속 방식: order.yaml attribution_mode → 없으면 rules script_schema.attribution_mode
    (원고 날짜 ≥ attribution_credits_since 일 때만, 아니면 narration — 옛 원고·골든 불변)."""
    ss = load_rules().script_schema
    if proj is not None:
        from genres.load import load_order  # noqa: PLC0415

        order = load_order(proj)
        if order is not None and order.attribution_mode is not None:
            return order.attribution_mode
    since = ss.attribution_credits_since
    if since and badge_day(script.date) < badge_day(since):
        return "narration"
    return ss.attribution_mode


def load_claim_kinds(proj: Path) -> "dict[str, str]":
    """claims.json → {claim_id: claim_kind}(fact | statement). 없으면 {}."""
    from schemas.source_models import ClaimsFile  # noqa: PLC0415

    p = proj / "intake" / "claims.json"
    return {c.claim_id: c.claim_kind for c in ClaimsFile.model_validate_json(p.read_text(encoding="utf-8")).claims} if p.exists() else {}


def load_claims_for(proj: Path) -> "dict | None":
    """프로젝트의 claims.json → {claim_id: status}. 없으면 None(그때 sources 가 있는 문장은 source-unknown 오류)."""
    from script.labels import CLAIMS_RELPATH, claim_statuses  # noqa: PLC0415

    p = proj / CLAIMS_RELPATH
    return claim_statuses(p) if p.exists() else None


def _series_exists(sid: str) -> bool:
    from data.series import series_dir  # noqa: PLC0415

    return (series_dir() / f"{sid}.yaml").exists()


def starts_with_connective(text: str, connectives: list[str]) -> bool:
    """문장이 연결어로 시작하는가(v5.5.0 script_grammar) — 연결어 뒤가 띄어쓰기·쉼표·끝이어야 한다("즉시"는 "즉"이 아니다)."""
    return any(text.startswith(c) and (len(text) == len(c) or text[len(c)] in " ,") for c in connectives)


def first_connective(text: str, connectives: list[str]) -> str | None:
    """문장 첫머리 접속어(목록에서 가장 긴 일치) — 없으면 None."""
    hits = [c for c in connectives if text.startswith(c) and (len(text) == len(c) or text[len(c)] in " ,")]
    return max(hits, key=len) if hits else None


def connective_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 back_and_forth D-1007 §2(사용자 의견 UF-303) — 문장 첫머리 접속어 남발.
    [connective-initial] = 첫 어절이 접속어인 문장 비율 > script_grammar.connective_initial_max_ratio(원고 전체, 오류),
    [connective-repeat] = 같은 첫머리 접속어의 재등장 간격 < connective_repeat_gap(최소 간격, D610 — 오류, 다시 나온 문장에)."""
    sg = load_rules().script_grammar
    sents = [s for sc in script.scenes for s in sc.sentences]
    ids = [f"{sc.id}_{i}" for sc in script.scenes for i, _ in enumerate(sc.sentences)]
    heads = [first_connective(s.text, sg.connectives) for s in sents]
    out: list[LintIssue] = []
    n = len(sents)
    k = sum(h is not None for h in heads)
    if n and k / n > sg.connective_initial_max_ratio:
        out.append(LintIssue(kind="connective-initial", severity="error", sid="-", text="",
                             detail=f"첫머리 접속어 문장 {k}/{n} = {k / n:.0%} > {sg.connective_initial_max_ratio:.0%} — 흐름은 내용 순서·지시어·핵심어 반복으로, "
                                    "접속어는 관계가 바뀌는 자리에만(UF-303)"))
    last: dict[str, int] = {}
    for i, h in enumerate(heads):
        if h is None:
            continue
        if h in last and i - last[h] < sg.connective_repeat_gap:
            out.append(LintIssue(kind="connective-repeat", severity="error", sid=ids[i], text=sents[i].text,
                                 detail=f"첫머리 '{h}' 가 {i - last[h]}문장 만에 다시 — 최소 간격 {sg.connective_repeat_gap} 미만(UF-303)"))
        last[h] = i
    return out


def _press_relayed(text: str, markers: list[str], verbs: list[str]) -> bool:
    """v7.4.0 D-0234 — 귀속을 남기는 문장에 매체 전달이 겹쳤는가.

    발언 동사가 따로 있거나("X에 따르면 Y는 … 말했다", "X는 Y가 … 말했다고 전했다"),
    서로 다른 매체 표지가 둘 이상이면("X가 인용한 Y 자료에 따르면") 매체 접두로 본다.
    """
    found = [m for m in markers if m in text]
    found = [m for m in found if not any(m != o and m in o for o in found)]
    return any(v in text for v in verbs) or len(found) >= 2


def _attributed(text: str, markers: list[str]) -> bool:
    return any(m.lower() in text.lower() for m in markers)


def noted_claims(proj: Path) -> set[str]:
    """화면 출처 표기(rules source_note — 위키백과 등 참조 출처)로 귀속되는 claim id(v5.6.0). 근거 소스 중 참조 출처가 있는 claim."""
    cp, sp = proj / "intake" / "claims.json", proj / "intake" / "sources.json"
    if not (cp.exists() and sp.exists()):
        return set()
    pubs = load_rules().source_note.publishers
    srcs = json.loads(sp.read_text(encoding="utf-8"))
    srcs = srcs["sources"] if isinstance(srcs, dict) else srcs
    ref = {s["id"] for s in srcs if any(str(s.get("publisher", "")).startswith(p) for p in pubs)}
    return {c["claim_id"] for c in json.loads(cp.read_text(encoding="utf-8"))["claims"] if set(c.get("source_ids", [])) & ref}


def ends_present(text: str) -> bool:
    """문장 끝 서술어가 현재형인가(v5.6.0 tense-present) — '…습니다' 앞 글자에 받침 ㅆ(있·없·겠 제외)이면 과거형, 그 밖의 '…니다' 는 현재형."""
    t = text.rstrip(" .!?\"'’”")
    if not t.endswith("니다"):
        return False
    if t.endswith(("바 있습니다", "적이 있습니다", "적 있습니다")):   # 경험·완료('…한 바 있습니다') = 과거
        return False
    if t.endswith("습니다") and len(t) >= 4:
        c = t[-4]
        past = "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 == 20 and c not in "있없겠"
        return not past
    return True


def badge_day(d: str) -> "EraDate":
    """날짜 배지 문자열(rules script_schema.date_formats) → EraDate(정렬·간격은 연속 일수, 빠진 월·일 = 1, 기간은 시작점).
    v7.4.0 전쟁사 W1 — 기원전 날짜는 datetime.date 로 못 담으므로 파서는 schemas.era_date 하나."""
    return parse_era_date(d)


def scene_day(sc: "Scene") -> "EraDate":
    """장면 대표 날짜 — 문장 날짜 중앙값(짝수면 앞쪽 가운데)."""
    ds = sorted(badge_day(s.date) for s in sc.sentences)
    return ds[(len(ds) - 1) // 2]


def transition_points(script: Script) -> list[tuple[int, list[str], str]]:
    """시점 전환 지점(v7.4.0 D-0230 B — 장면 경계) — (뒤 장면 첫 문장의 원고 전체 순번, 종류, 설명).
    stage = 이웃 장면의 stage(이야기 무대)가 둘 다 있고 다름, date_jump = 장면 대표 날짜 차 ≥ rules transition.jump_days."""
    jd = load_rules().transition.jump_days
    out, i = [], 0
    for pa, pb in zip(script.scenes, script.scenes[1:]):
        i += len(pa.sentences)
        kind, why = [], []
        if pa.stage and pb.stage and pa.stage != pb.stage:
            kind.append("stage")
            why.append(f"무대 {pa.stage}→{pb.stage}")
        days = abs(scene_day(pa).days_to(scene_day(pb)))
        if days >= jd:
            kind.append("date_jump")
            why.append(f"장면 날짜 {scene_day(pa).iso()}→{scene_day(pb).iso()}({days}일)")
        if kind:
            out.append((i, kind, ", ".join(why)))
    return out


def repeat_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 D-0608(D-0609 §1-2) — 흐름 반복 경고.
    [attribution-repeat] 귀속 표지(script_schema.attribution_markers) 문장이 1분 창(글자 수 추정, script.media_table.CHARS_PER_MIN)에
    attribution_repeat_max_per_min 을 넘는다(가장 붐비는 창 하나만).
    (전쟁사 브랜치의 [connective-repeat] 경고 — 연달아 connective_repeat_max — 는 2026-12-05 병합 때 뺐다. main 의 D-1007(UF-303)
    connective_issues 가 같은 이름의 오류[재등장 간격 connective_repeat_gap]로 정본이다.)"""
    from script.media_table import CHARS_PER_MIN  # noqa: PLC0415 — media_table 이 lint 를 쓰지 않아 순환 없음

    r = load_rules()
    sg, markers = r.script_grammar, r.script_schema.attribution_markers
    flat = [(f"{sc.id}_{k}", s) for sc in script.scenes for k, s in enumerate(sc.sentences)]
    out: list[LintIssue] = []
    t, starts = 0.0, []
    for sid, s in flat:
        starts.append((t, sid, any(m.lower() in s.text.lower() for m in markers)))
        t += len(s.tts or s.text) / CHARS_PER_MIN * 60
    worst = max(((sum(1 for u, _, a in starts if a and t0 <= u < t0 + 60), sid) for t0, sid, _ in starts), default=(0, "-"))
    if worst[0] > sg.attribution_repeat_max_per_min:
        out.append(LintIssue(kind="attribution-repeat", severity="warning", sid=worst[1], text="",
                             detail=f"귀속 문장이 1분 안에 {worst[0]}개 > {sg.attribution_repeat_max_per_min} — 귀속을 묶거나 평서로(script_grammar)"))
    return out


def transition_issues(script: Script) -> list[LintIssue]:
    """[transition-bridge] 오류 — 전환 경계의 앞 장면 마지막·뒤 장면 첫 문장에 role: bridge 가 없다(UF-105, D-0230).
    [transition-in-scene] 경고 — 장면 안 문장 날짜가 장면 중앙값과 in_scene_jump_days 이상(role: background 제외)."""
    T = load_rules().transition  # noqa: N806
    flat = [(f"{sc.id}_{k}", s) for sc in script.scenes for k, s in enumerate(sc.sentences)]
    out = []
    for i, _kind, why in transition_points(script):
        if not any(s.role == "bridge" for _, s in flat[i - 1:i + 1]):
            sid, s = flat[i]
            out.append(LintIssue(kind="transition-bridge", severity="error", sid=sid, text=s.text,
                                 detail=f"시점 전환({why}) — 앞 장면 마지막·이 장면 첫 문장 중 하나를 role: bridge(시점이 바뀐다고 알리는 문장)로(rules transition, UF-105)"))
    for sc in script.scenes:
        mid = scene_day(sc)
        for k, s in enumerate(sc.sentences):
            gap = abs(mid.days_to(badge_day(s.date)))
            if gap >= T.in_scene_jump_days and s.role != "background":
                out.append(LintIssue(kind="transition-in-scene", severity="warning", sid=f"{sc.id}_{k}", text=s.text,
                                     detail=f"장면 {sc.id} 날짜 {mid.iso()} 와 {gap}일 떨어진 문장 — 회고·배경이면 role: background, 아니면 장면을 나누고 bridge 로(D-0230 §2)"))
    return out


def tensification_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 D-0246(UF-127) — [tts-tensification] 오류: 발음 텍스트(명시 tts 또는 text)에 rules tts_rules.tensification_traps 의 명사 + 조사가 있는데
    합성 직전 사전(pronounce_tts) 결과에 그 예외 읽기가 없거나 '명사 + 까' 가 생기면 실패(사전이 실제로 막는지 검증)."""
    tt = load_rules().tts_rules.tensification_traps
    if tt is None:
        return []
    ent = tensification_entries(load_pronounce_dict_file())
    out = []
    for sc in script.scenes:
        for i, s in enumerate(sc.sentences):
            src = s.tts or s.text
            res = pronounce_tts(src)
            bad = [k for k, v in ent.items() if k in src and v not in res] + [f"{n}까" for n in tt.suffix_nouns if f"{n}까" in res and f"{n}까" not in src]
            if bad:
                out.append(LintIssue(kind="tts-tensification", severity="error", sid=f"{sc.id}_{i}", text=src,
                                     detail=f"'…유 + 조사' 가 사전 '유가'(油價) 치환에 걸렸다 {sorted(set(bad))} — rules tts_rules.tensification_traps·short_key_boundary(UF-127)"))
    return out


def homograph_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 UF-176(UF-127 재발, TTS-AP-084) — [tts-homograph] 오류: 합성 직전 발음 텍스트(pronounce_tts)에 rules tts_rules.homograph_traps 의
    token 이 낱말 머리(앞 글자가 한글 음절이 아님)에 있고 바로 뒤도 한글 음절이 아니면 실패. 그 자리는 '명사 + 조사 가' 와 낱말을 글자로 가릴 수 없고
    합성기는 낱말로 읽는다(주(州)+가 → [주까]). token 뒤에 조사가 붙은 꼴("주가는")은 낱말 뜻뿐이라 세지 않는다."""
    ht = load_rules().tts_rules.homograph_traps
    if ht is None:
        return []
    out = []
    for sc in script.scenes:
        for i, s in enumerate(sc.sentences):
            src = s.tts or s.text
            res = pronounce_tts(src)
            for h in ht.traps:
                if re.search(f"(?<![가-힣]){re.escape(h.token)}(?![가-힣])", res):
                    out.append(LintIssue(kind="tts-homograph", severity="error", sid=f"{sc.id}_{i}", text=src,
                                         detail=f"'{h.token}' 를 합성기는 낱말 {h.word} 로 읽는다([{h.reading}]) — 발음 텍스트(tts)에 뜻대로 적는다: "
                                                f"낱말 뜻이면 '{h.reading}', {h.split} 뜻이면 다른 표현({h.rewrite}). "
                                                f"rules tts_rules.homograph_traps(UF-176)"))
    return out


def act_frame_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 D-0229 §2.9(UF-104·115) — [act-frame] 오류: 막(kind act)의 도입(intro·bridge)·정리(outro) 문장 수가 rules tempo 하한 미만."""
    T = load_rules().tempo  # noqa: N806
    out = []
    for sc in script.scenes:
        if sc.kind != "act":
            continue
        n_in = sum(s.role in ("intro", "bridge") for s in sc.sentences)
        n_out = sum(s.role == "outro" for s in sc.sentences)
        if n_in < T.act_intro_min or n_out < T.act_outro_min:
            out.append(LintIssue(kind="act-frame", severity="error", sid=f"{sc.id}_0", text=sc.sentences[0].text,
                                 detail=f"막 {sc.id}: 도입(intro·bridge) {n_in} < {T.act_intro_min} 또는 정리(outro) {n_out} < {T.act_outro_min} — "
                                        "막전(왜 지금 이 이야기인가)·막후(무엇이 바뀌었나) 문장을 둔다(rules tempo, UF-104·115)"))
    return out


def tempo_density(rows: list) -> list[str]:
    """v7.4.0 D-0229 §2.9(UF-115) — 1분 창(문장 시작 기준)마다 사실 문장(script_schema.attribution_markers 귀속) 수 > tempo 상한이면 경고 한 줄씩.
    rows = 타임라인 행(t0·text·sid — plan row dict 또는 PlanSentence)."""
    R = load_rules()  # noqa: N806
    lim, marks = R.tempo.fact_sentences_per_min_max, R.script_schema.attribution_markers
    g = (lambda r, k: r[k]) if rows and isinstance(rows[0], dict) else getattr  # noqa: E731
    facts = [(g(r, "t0"), g(r, "sid")) for r in rows if _attributed(g(r, "text"), marks)]
    out, last_end = [], -1.0
    for i, (t0, sid) in enumerate(facts):
        n = sum(1 for t, _ in facts[i:] if t < t0 + 60.0)
        if n > lim and t0 >= last_end:
            out.append(f"[tempo-density] {sid}(t={t0:.0f}s) 부터 1분에 사실 문장 {n} > {lim} — 사이에 '왜'·정리 문장이나 호흡을(UF-115)")
            last_end = t0 + 60.0
    return out


def vocab_issues(script: Script) -> list[LintIssue]:
    """v7.4.0 D-0229 §2.8 — [verb-target-mismatch] 오류(UF-114), [contrast-conjunction] 경고(UF-108). 값 = rules script_vocab."""
    V = load_rules().script_vocab  # noqa: N806
    flat = [(f"{sc.id}_{k}", s) for sc in script.scenes for k, s in enumerate(sc.sentences)]
    out = []
    for j, (sid, s) in enumerate(flat):
        hv = next((v for v in V.hit_verbs if v in s.text), None)
        ft = next((n for n in V.fixed_targets if n in s.text), None)
        if hv and ft and not any(n in s.text for n in V.moving_targets):
            out.append(LintIssue(kind="verb-target-mismatch", severity="error", sid=sid, text=s.text,
                                 detail=f"고정 시설 '{ft}' 에 '{hv}…' — 고정 표적은 '타격했다·때렸다', '맞히다'는 이동 표적에만(UF-114)"))
        head = next((h for h in V.contrast_heads if starts_with_connective(s.text, [h])), None)
        if head and j > 0 and any(v in flat[j - 1][1].text for v in V.statement_verbs):
            out.append(LintIssue(kind="contrast-conjunction", severity="warning", sid=sid, text=s.text,
                                 detail=f"앞 문장이 발표·주장인데 '{head}' 로 시작 — {V.contrast_hint}(UF-108)"))
        for k, v in V.outlet_display.items():   # v7.4.0 D-0309(UF-180) — 화면 글자(text)엔 라틴 매체명, 음차는 tts 에만
            if k in s.text:
                out.append(LintIssue(kind="outlet-display", severity="error", sid=sid, text=s.text,
                                     detail=f"자막에 매체 음차 '{k}' — 화면은 '{v}'(발음은 tts 에 '{k}', UF-180)"))
    out += election_issues(script, flat)
    return out


def is_election(script: Script) -> bool:
    """rules script_vocab.election_markers 가 제목·원고에 있으면 선거 영상(v7.4.0 D-0309)."""
    V = load_rules().script_vocab  # noqa: N806
    hay = " ".join([script.title or "", script.subtitle or ""] + [s.text for sc in script.scenes for s in sc.sentences])
    return any(m in hay for m in V.election_markers)


def election_issues(script: Script, flat: list) -> list[LintIssue]:
    """v7.4.0 D-0309(C12-2) — 선거 영상: [election-basics-missing](UF-163 제도 설명) · [counting-wording](UF-181·182 '개표 중'·'미확정' 금지)."""
    V = load_rules().script_vocab  # noqa: N806
    if not flat or not is_election(script):
        return []
    out = []
    for sid, s in flat:
        for w in V.counting_banned:
            if w in s.text or w in (s.tts or ""):
                out.append(LintIssue(kind="counting-wording", severity="error", sid=sid, text=s.text,
                                     detail=f"'{w}' — 선거 영상은 개표 진행 표현을 쓰지 않는다. 승자 발표 전 선두는 '{V.counting_label}'(UF-181·182)"))
    B = V.election_basics  # noqa: N806
    if B is not None:
        head = flat[:max(1, int(len(flat) * B.within_ratio))]
        if not any(all(any(t in s.text for t in grp) for grp in B.terms_all) for _, s in head):
            out.append(LintIssue(kind="election-basics-missing", severity="error", sid="-", text="",
                                 detail=f"앞 {int(B.within_ratio * 100)} % 안에 제도 설명(임기·무엇을 뽑는지) 문장이 없다 — {B.terms_all}(UF-163)"))
    return out


def lint(script: Script, claims: "dict[str, str] | None" = None, *, check_sources: bool = True,
         noted: "set[str] | None" = None, mode: str = "narration", kinds: "dict[str, str] | None" = None) -> LintReport:
    """claims = {claim_id: status}(claims.json). check_sources=False 는 출처 검사를 끈다 — 프롬프트 예시처럼
    claims.json 이 없는 원고 조각에만(파리티 테스트)."""
    r = load_rules()
    attrib = r.script_schema.attribution_markers
    banned = [re.compile(p) for p in r.banned_phrases.patterns]
    forbidden = re.compile(r.tts_rules.forbidden_chars_regex)
    max_lines = r.script_schema.subtitle_max_lines
    out: list[LintIssue] = []
    sg = r.script_grammar   # v5.5.0
    who_said = [m for m in attrib if not any(m in u or u in m for u in sg.uncertain_patterns)]   # "확인되지 않" 은 귀속이 아니다
    for sc in script.scenes:
        for k, s in enumerate(sc.sentences):
            sid = f"{sc.id}_{k}"

            def add(kind: str, sev: Severity, detail: str, text: str = s.text, sid: str = sid) -> None:
                out.append(LintIssue(kind=kind, severity=sev, sid=sid, detail=detail, text=text))

            for p in banned:
                if p.search(s.text):
                    add("slop", "error", p.pattern)
            say = s.tts or s.text
            hit = forbidden.search(say)
            if hit:
                add("tts-symbol", "error", repr(hit.group(0)), say)
            if r.tts_rules.emphasis_must_be_substring:
                for e in s.emphasis:
                    if e not in s.text:
                        add("emphasis-missing", "error", e)
            for kind, snippet, hint in tts_risks(say):
                add(f"tts-risk:{kind}", "warning", f"{snippet!r} → {hint}", say)
            spoken = pronounce_tts(say)   # v5.3.0 TTS-AP-071~073 — 사전 적용 뒤 실제 합성 문자열
            for kind, snippet, hint in spoken_risks(spoken):
                add(f"tts-spoken:{kind}", "warning", f"{snippet!r} → {hint}", spoken)
            if check_sources:
                if not s.sources:   # v3.2.0 — 숫자·날짜 문장은 오류(D-0029 §3 예고대로 격상), 그 밖은 경고
                    num = bool(NUMERIC.search(s.text))
                    add("source-missing", "error" if num else "warning", "sources 비어 있음" + (" (수치·날짜 문장)" if num else ""))
                from script.series_refs import check_series_sentence, is_series_ref, series_id  # noqa: PLC0415

                refs = [c for c in s.sources if is_series_ref(c)]   # v4.3.0 D-0088 — 데이터 레코드 참조(claim 아님)
                bad_refs = [c for c in refs if not _series_exists(series_id(c))]
                if bad_refs:
                    add("source-unknown", "error", f"데이터 레코드 없음 {bad_refs}(data/series)")
                elif refs:
                    for msg in check_series_sentence(s.text, s.date, refs):
                        add("series-value-mismatch", "error", msg)
                unknown = [c for c in s.sources if not is_series_ref(c) and not c.startswith(FORCE_PREFIX)   # force:<id> = 병력·사상자 레코드(v7.4.0 전쟁사 W2, 검사는 war_history_issues)
                           and (claims is None or c not in claims)]
                if unknown:
                    add("source-unknown", "error", f"claims.json 밖 id {unknown}" if claims is not None else
                        f"claims.json 이 없다 — sources {unknown} 를 확인할 수 없다(18 §3-6)")
                keep = claims is not None and any(claims.get(c) == "disputed" or (kinds or {}).get(c) == "statement" for c in s.sources)
                if mode == "credits":   # v7.4.0 D-0233(UF-117) — 귀속은 당사자 발언·논쟁 수치만 요구, 보도 귀속은 크레딧으로
                    if keep and not any(m in s.text for m in attrib):
                        add("attribution", "warning", "당사자 발언·논쟁 수치 claim 인용 — 말한 쪽·자료 이름(귀속 표현) 없음(credits 모드)")
                    pm = next((m for m in r.script_schema.press_markers if m in s.text), None)
                    if pm and not keep:
                        add("press-attribution", "warning", f"보도 귀속 {pm!r} — credits 모드: 평서로 쓰고 출처는 엔딩 크레딧 '보도 출처'(UF-117). 분석·추정·전망이면 '~는 분석했습니다' 형태로")
                    elif pm and _press_relayed(s.text, r.script_schema.press_markers, r.script_schema.press_relay_verbs):
                        add("press-attribution", "warning", f"당사자 발언·논쟁 문장의 매체 접두 {pm!r} — 발언자·자료 이름만 남기고 매체는 엔딩 크레딧으로(D-0234)")
                elif claims is not None and any(claims.get(c) == "unverified" and c not in (noted or set()) for c in s.sources) \
                        and not any(m in s.text for m in attrib):
                    add("attribution", "warning", "unverified claim 인용 — 귀속 표현(~라고 주장했습니다/보도했습니다, rules script_schema.attribution_markers) 없음")
            n = subtitle_lines(s.text)
            if n > max_lines:
                add("subtitle-lines", "warning", f"{n}줄 > {max_lines}")
            # v5.5.0 script_grammar(사용자 결정 2026-10-02, 개정 2026-10-03) — 논쟁 주장은 양측 귀속으로, 내레이터의 미확인 결론 금지
            said = _attributed(s.text, who_said)
            if check_sources and claims is not None and not said:
                bad = [c for c in s.sources if claims.get(c) == "disputed"]
                if bad:
                    add("disputed-claim", "error", f"논쟁 중인 주장 {bad} 을 말한 사람 없이 사실처럼 씀 — 양측이 한 말을 귀속해 나란히 쓴다(script_grammar)")
            hit = next((u for u in sg.uncertain_patterns if u in s.text), None)
            if hit and not said:
                add("uncertain-phrase", "error", f"미확인 결론 {hit!r} — 누가 무엇을 말했는지를 쓴다(script_grammar)")
            est = next((m for m in sg.estimate_markers if m in s.text), None)
            if est and not said:   # v7.4.0 D-1007(UF-302) — 영향은 "~할 가능성이 있습니다"로, '추정' 표지 금지(귀속해 전하는 것은 된다)
                add("estimate-marker", "error", f"'{est}' 표지 — 영향은 '~할 가능성이 있습니다'·'~로 이어질 수 있습니다'로 쓴다(UF-302)")
            for a in r.tts_rules.acronyms:   # v5.6.0 사용자 결정 2026-10-04 — 약어 읽기 등재(TTS-AP-075)
                if re.search(rf"(?<![A-Za-z]){re.escape(a.abbr)}(?![A-Za-z])", s.text):
                    said_ns = (s.tts or "").replace(" ", "")
                    if a.letters not in said_ns or (a.read == "letters_and_name" and a.name.replace(" ", "") not in said_ns):
                        want = a.letters + (f", {a.name}" if a.read == "letters_and_name" else "")
                        add("tts-acronym", "error", f"{a.abbr} → 발음 '{want}'(rules tts_rules.acronyms)", s.tts or s.text)
            spoken_ref = next((n for n in r.source_note.spoken_names if n in s.text), None)
            if spoken_ref:   # v5.6.0 — 참조 출처는 화면 아래 링크로(rules source_note), 내레이션에서 말하지 않는다
                add("reference-in-narration", "error", f"'{spoken_ref}' — 참조 출처는 내레이션에서 말하지 않는다(화면 출처 표기 source_note)")
            if is_era_date(script.date) and badge_day(s.date).astronomical_year < badge_day(script.date).astronomical_year \
                    and ends_present(s.text):
                add("tense-present", "warning", f"{s.date} 의 일인데 현재형으로 끝남 — 과거의 사건·상태는 과거형으로(script_grammar)")
    out += transition_issues(script)   # v7.4.0 D-0229 §2.2(UF-105)·D-0230
    out += repeat_issues(script)       # v7.4.0 D-0608(D-0609 §1-2) — [attribution-repeat] 경고
    out += vocab_issues(script)        # v7.4.0 D-0229 §2.8(UF-108·114)
    out += act_frame_issues(script)    # v7.4.0 D-0229 §2.9(UF-104·115)
    out += tensification_issues(script)   # v7.4.0 D-0246(UF-127)
    out += homograph_issues(script)       # v7.4.0 UF-176(UF-127 재발) — 명사 + 조사 '가' 가 다른 낱말과 글자가 같은 자리
    out += connective_issues(script)   # v7.4.0 D-1007 §2(UF-303) — 첫머리 접속어 상한·반복 간격
    return LintReport(issues=out)


def war_history_issues(proj: Path, script: Script) -> list[LintIssue]:
    """v7.4.0 전쟁사 W2(D-0600 §2-6) — 장르 war_history 원고의 [casualty-unsourced] 오류(병력·사상자 수치 = force 레코드 인용).
    엔진 검사 casualty_unsourced 와 같은 함수(schemas.war_history.casualty_unsourced)."""
    from types import SimpleNamespace  # noqa: PLC0415

    import yaml  # noqa: PLC0415

    from genres.load import project_genre  # noqa: PLC0415
    from schemas.data_models import ForceFiguresFile  # noqa: PLC0415
    from schemas.war_history import casualty_unsourced  # noqa: PLC0415

    if project_genre(proj)[0].genre != "war_history":
        return []
    fp = proj / "forces.yaml"
    forces = ForceFiguresFile.model_validate(yaml.safe_load(fp.read_text(encoding="utf-8"))) if fp.exists() else None
    rows = [SimpleNamespace(sid=f"{sc.id}_{k}", text=s.text, sources=s.sources) for sc in script.scenes for k, s in enumerate(sc.sentences)]
    return [LintIssue(kind="casualty-unsourced", severity="error", sid=m.split()[1], text="", detail=m) for m in casualty_unsourced(rows, forces)]


def main(argv: list[str] | None = None) -> int:
    import yaml  # noqa: PLC0415
    from pydantic import ValidationError  # noqa: PLC0415

    from schemas.engine_models import StageResult  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="script.lint")
    ap.add_argument("proj", type=Path)
    args = ap.parse_args(argv)
    path = args.proj.resolve() / "script.yaml"
    from script.labels import check_project_labels  # noqa: PLC0415

    try:
        script = Script.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        rep = lint(script, load_claims_for(path.parent), noted=noted_claims(path.parent),
                   mode=attribution_mode(path.parent, script), kinds=load_claim_kinds(path.parent))
        from script import lint_waivers  # noqa: PLC0415 — v5.17.0 D-0168(plan 과 같은 면제 적용)

        rep, waived = lint_waivers.apply(rep, lint_waivers.load(path.parent), script)
        from script.slop import project_slop  # noqa: PLC0415 — v7.4.0 D-0281(UF-145) 원고 밖 화면 문자열·검토 문서도 같은 패턴, 면제 없음

        rep.issues += [LintIssue(kind="slop", severity="error", sid=where, detail=pat, text=txt) for where, txt, pat in project_slop(path.parent)]
        rep.issues += war_history_issues(path.parent, script)   # v7.4.0 전쟁사 W2 — [casualty-unsourced](면제 없음)
        labels = check_project_labels(path.parent, script)   # 도시어가 있으면 라벨 재계산·대조(D-0043 §3)
        arts = {"script": str(path)}
        if labels is not None:
            arts["label_counts"] = json.dumps(labels.counts(), ensure_ascii=False)
        res = StageResult(ok=not rep.errors, stage="lint", artifacts=arts,
                          errors=[i.line() for i in rep.errors],
                          warnings=lint_waivers.waived_lines(waived) + [i.line() for i in rep.warnings])
    except (OSError, ValueError, ValidationError, yaml.YAMLError) as ex:
        res = StageResult(ok=False, stage="lint", errors=[f"{path}: {ex}"])
    print(json.dumps(res.model_dump(), ensure_ascii=False))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
