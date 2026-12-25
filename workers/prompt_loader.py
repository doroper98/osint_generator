"""워커 프롬프트 템플릿 로더 (v2.0.0, docs/handoff/15 §3 P3).

프롬프트는 코드 상수가 아니라 `prompts/*.md`(텍스트)·`prompts/*.yaml`(구조 데이터) 파일에서
읽는다. 규칙 자리표시 `{{RULES.<키>}}` 는 `rules/video_rules.yaml` 값으로 `.replace()` 치환한다
(CLAUDE.md C2 — `.format()` 금지). 치환되지 않은 `{{` 가 남으면 `PromptTemplateError` —
조용히 빈 값으로 보내지 않는다(15 P6).

파일 머리의 `<!-- ... -->` 거버넌스 헤더(DOCS_GOVERNANCE §2)는 프롬프트 본문이 아니므로 떼어 낸다.
워커별 단일 중괄호 자리표시(`{project_id}` 등)는 각 워커의 `build_user_prompt` 가 치환한다.

v4.4.0 장르 프롬프트 층(back_and_forth D-0090 작업 1, docs/handoff/20 §6·§7·§9): 템플릿 끝의 `{{GENRE_BLOCK}}` 은
`prompts/genre_<이름>.md` 를 장르 프로필(`genres/<genre>.yaml`)·`rules genre_prompt` 로 채운 문단으로 바뀐다.
기본 프롬프트가 이미 전제한 장르(`rules genre_prompt.base_genre`, 지정학)와 장르 미지정은 빈 문자열 — 출력 바이트 동일.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import yaml

from schemas.genre_models import GenreProfile
from schemas.rules_models import VideoRules

PROMPTS_DIR: Path = Path(__file__).resolve().parent.parent / "prompts"

_HEADER_OPEN = "<!--"
_HEADER_CLOSE = "-->\n"


class PromptTemplateError(ValueError):
    """프롬프트 파일 누락, 또는 치환되지 않은 `{{...}}` 자리표시가 남음."""


def _strip_header(text: str) -> str:
    if text.startswith(_HEADER_OPEN):
        end = text.find(_HEADER_CLOSE)
        if end < 0:
            raise PromptTemplateError("거버넌스 헤더 `<!--` 가 닫히지 않았습니다")
        return text[end + len(_HEADER_CLOSE):]
    return text


def _clip_ranges(ln: str, rules: object) -> str:
    """{main}·{broll} → rules media_beats.clip_show_sec 범위 문자열(검사 [clip-frame] 과 같은 값)."""
    r = rules.media_beats.clip_show_sec  # type: ignore[attr-defined]
    return ln.replace("{main}", f"{r['main'][0]:g}~{r['main'][1]:g}").replace("{broll}", f"{r['broll'][0]:g}~{r['broll'][1]:g}")


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {s}" for s in items)


def one_page_rules() -> str:
    """고정 규정 본문(v8.0.0 UF-931) — 저장소 루트 RULES.md 에서 머리말 주석과 제목을 뗀 것. 프롬프트가 사람이 읽는 규정과 같은 글을 본다."""
    text = _strip_header((PROMPTS_DIR.parent / "RULES.md").read_text(encoding="utf-8"))
    body = text[text.index("\n## ") + 1:text.index("\n---")]
    return body.replace("\n## ", "\n### ").replace("## ", "### ", 1).strip()


def _script_grammar(rules: VideoRules, genre: GenreProfile | None) -> str:
    """원고 서술 규약. 막 틀(form_lines, rules/archive.yaml)은 보관한 장르에만 붙는다(v8.0.0 UF-931)."""
    g = rules.script_grammar
    form = [] if _is_open(genre, rules) else g.form_lines
    return _bullets([*g.lines, *form, "연결어 목록: " + "·".join(g.connectives)])


def _is_open(genre: GenreProfile | None, rules: VideoRules) -> bool:
    return genre is not None and genre.genre in rules.qa_checks.tiers.genres


def _rules_placeholders(rules: VideoRules, genre: GenreProfile | None = None) -> dict[str, str]:
    """`{{RULES.<키>}}` → 치환 문자열. 새 자리표시는 여기에만 추가한다."""
    return {
        "{{RULES.banned_phrases}}": _bullets(rules.banned_phrases.patterns),
        "{{RULES.defect_classes}}": _bullets(rules.banned_phrases.defect_classes),
        "{{RULES.balance_principles}}": _bullets(rules.balance_principles),
        "{{RULES.script_grammar}}": _script_grammar(rules, genre),   # v5.5.0 — 원고 서술 규약(린트와 같은 값)
        "{{RULES.direction_grammar}}": _bullets(rules.direction_grammar),   # v4.7.0 D-0104 D2(a)
        "{{RULES.tts_rules}}": yaml.safe_dump(
            rules.tts_rules.model_dump(mode="json"), allow_unicode=True, sort_keys=False
        ).rstrip("\n"),
        # v3.1.0 — 연출·검수 프롬프트(D-0047 작업 7)
        "{{RULES.shot_grammar}}": yaml.safe_dump(
            rules.shot_grammar.model_dump(mode="json"), allow_unicode=True, sort_keys=False
        ).rstrip("\n"),
        "{{RULES.qa_checks}}": yaml.safe_dump(
            rules.qa_checks.model_dump(mode="json", exclude={"tiers"}), allow_unicode=True, sort_keys=False
        ).rstrip("\n"),
        "{{RULES.event_types}}": _bullets(list(rules.registries.event_types)),
        "{{RULES.panel_kinds}}": _bullets(list(rules.registries.panel_kinds)),
        "{{RULES.placement_slots}}": _bullets([
            f"{name} — {', '.join(s.kinds)} ({_slot_form(s)}){_slot_stages(s)}" for name, s in rules.placement.slots.items()]),
        "{{RULES.corner_elements}}": ", ".join(rules.hud.allowed_corner_elements),
        "{{RULES.geo.director_coords}}": _bullets(rules.geo.director_coords),   # v7.4.0 D-1000 S5 — 좌표는 사전 이름·좌표만(저장 전 점검과 같은 규칙)
        "{{RULES.verification.quote_max_chars}}": str(rules.verification.quote_max_chars),
        "{{RULES.script_labels}}": ", ".join(v for v in rules.script_schema.labels.values() if v),   # v4.4.0 D-0093
        "{{RULES.media.density}}": _media_density(rules),   # v5.19.0 D-0163 §2 — 미디어 비트·기사 카드 밀도(검사 [media-density-*]·[article-unused] 와 같은 값)
        "{{RULES.pacing.static_window}}": _ladder(rules),   # v4.11.0 D-0118 §1 — 변화 사다리(검사 [static-window] 와 같은 값)
        "{{RULES.stage_timeline.axis_scale}}": _axis_scale(rules),   # v5.1.0 D-0121 §A — 검사 [timeline-rescale] 와 같은 값
        "{{RULES.chart_world}}": _bullets([ln.replace("{max_sec}", f"{rules.qa_checks.chart_only_run.max_sec:g}")
                                            for ln in rules.chart_world.grammar]),   # v7.4.0 D-0251 §6.2-4 — 검사 [chart-world-split]·[chart-only-run] 과 같은 값
        "{{RULES.feedback_guards}}": _feedback_guards(rules),   # v7.4.0 UF-160~162 — 검사 [element-gap]·[label-banned-terms]·[badge-hold] 와 같은 값
        "{{RULES.reference_clip.director}}": _bullets([_clip_ranges(ln, rules) for ln in rules.reference_clip.director]),   # v7.4.0 D-0274 §2⑤
        "{{RULES.reference_clip.script}}": _bullets([_clip_ranges(ln, rules) for ln in rules.reference_clip.script]),
        "{{RULES.backdrop_island}}": _backdrop_island(rules),   # v5.1.0 D-0123·D-0126·D-0121 §C — backdrop 무대·아일랜드·기사 프레스 v2
        "{{RULES.date_formats}}": ", ".join(rules.script_schema.date_formats),   # v7.4.0 전쟁사 W1 — 파서 schemas/era_date 와 같은 목록(-YYYY = 기원전 역사 표기)
        "{{RULES.attribution_markers}}": ", ".join(f'"{m}"' for m in rules.script_schema.attribution_markers),   # v4.10.0 D-0116 — 린트·검증 판정과 같은 목록
    }


def _ladder(rules: VideoRules) -> str:
    """변화 사다리(v4.11.0 D-0118 §1) — rules pacing.static_window.ladder 의 {자리}를 같은 블록 값으로(.replace, C2)."""
    sw = rules.pacing.static_window
    return (sw.ladder.replace("{window_sec}", f"{sw.window_sec:g}").replace("{min_changes}", str(sw.min_changes))
            .replace("{change_kinds}", ", ".join(sw.change_kinds)).replace("{w_ratio}", f"{sw.creep.w_ratio:g}"))


def _feedback_guards(rules: VideoRules) -> str:
    """사용자 의견 장치 연출 문법(v7.4.0 UF-160~162) — rules qa_checks.{element_gap,label_banned_terms,badge_hold}.director_line 의 {자리}를 같은 블록 값으로(.replace, C2)."""
    q = rules.qa_checks
    out = []
    if q.element_gap:
        out.append(q.element_gap.director_line.replace("{max_sec}", f"{q.element_gap.max_sec:g}"))
    if q.label_banned_terms:
        out.append(q.label_banned_terms.director_line.replace("{terms}", "·".join(q.label_banned_terms.terms)))
    if q.badge_hold:
        out.append(q.badge_hold.director_line.replace("{min_hold_sec}", f"{q.badge_hold.min_hold_sec:g}"))
    return _bullets(out)


def _media_density(rules: VideoRules) -> str:
    """미디어 밀도 문법(v5.19.0 D-0163 §2) — rules media.density.grammar 의 {자리}를 같은 블록 값으로(.replace, C2)."""
    d = rules.media.density
    vals = {"{gap_lo}": f"{d.per_item_sec[0]:g}", "{gap_hi}": f"{d.per_item_sec[1]:g}", "{per_scene_max}": str(d.per_scene_max),
            "{article_per_min_max}": str(d.article_per_min_max), "{photo_target_per_min}": f"{d.photo_target_per_min:g}",
            "{inset_per_scene_max}": str(d.inset_per_scene_max), "{inset_min_gap_sec}": f"{d.inset_min_gap_sec:g}"}
    out = []
    for line in d.grammar:
        for k, v in vals.items():
            line = line.replace(k, v)
        out.append(line)
    return _bullets(out)


def _axis_scale(rules: VideoRules) -> str:
    """시간축 축 스케일 문법(v5.1.0 D-0121 §A) — rules stage_timeline.axis_scale.grammar 의 {자리}를 같은 블록 값으로(.replace, C2)."""
    ax = rules.stage_timeline.axis_scale
    return ax.grammar.replace("{max}", str(ax.w_changes_per_video_max)).replace("{ratio}", f"{ax.w_change_ratio_min:g}")


def _backdrop_island(rules: VideoRules) -> str:
    """backdrop 무대·아일랜드·기사 프레스 v2 연출 문법(v5.1.0) — rules stage_backdrop.grammar 의 {자리}를 같은 규칙 값으로(.replace, C2)."""
    bd, isl, ar = rules.stage_backdrop, rules.island, rules.layout_480p.article_card
    vals = {"{min_photos}": str(bd.min_photos), "{max_photos}": str(bd.max_photos), "{crossfade}": f"{bd.crossfade_sec:g}",
            "{boxes}": ", ".join(isl.boxes), "{max_concurrent}": str(isl.max_concurrent), "{theme_default}": ar.theme_default,
            "{press_lead}": f"{ar.press_lead_sec:g}",
            "{main_kinds}": "·".join(isl.main_kinds), "{card_only_max}": f"{isl.card_only_max_sec:g}"}   # v5.2.0 D-0129 §B
    out = []
    for line in bd.grammar:
        for k, v in vals.items():
            line = line.replace(k, v)
        out.append(line)
    return _bullets(out)


def _slot_stages(s) -> str:  # noqa: ANN001 — schemas.rules_models.PlacementSlot
    """무대 전용 슬롯(v5.2.0 D-0132) 표기 — 다른 무대에서 쓰면 배치 오류."""
    return "" if s.stages is None else f" — {'·'.join(s.stages)} 무대 전용(다른 무대에서 쓰면 오류)"


def _slot_form(s) -> str:  # noqa: ANN001 — schemas.rules_models.PlacementSlot
    if s.box is not None:
        return "화면 상자"
    if s.point is not None:
        return "화면 점 → 경위도"
    if s.beside_panel is not None:
        return "패널 위 미디어 — 엔진이 그 순간 패널 글자·자막·날짜를 피하는 빈 귀퉁이를 고른다(자리가 없으면 오류)"
    if s.screen:
        return "패널 위 화면 고정 자리 — 패널이 떠 있는 동안 시작하는 지도 슬롯(map_*) 뱃지는 엔진이 이 자리로 옮긴다"
    return "카드 위치"


_EXAMPLE = re.compile(r"\{\{EXAMPLE:([A-Za-z0-9_.\-]+)\}\}")


def _examples(text: str) -> str:
    """`{{EXAMPLE:파일}}` → prompts/examples/파일 내용(펜스 블록). 예시 정본은 한 파일(중복 금지)."""
    def rep(m: re.Match[str]) -> str:
        p = PROMPTS_DIR / "examples" / m.group(1)
        if not p.exists():
            raise PromptTemplateError(f"예시 파일 없음: {p}")
        lang = "yaml" if p.suffix in (".yaml", ".yml") else "json"
        return f"```{lang}\n{p.read_text(encoding='utf-8').rstrip()}\n```"
    return _EXAMPLE.sub(rep, text)


GENRE_BLOCK = "{{GENRE_BLOCK}}"


def _numbered(items: list[str]) -> str:
    return "\n".join(f"{i}. {s}" for i, s in enumerate(items, 1))


def _genre_placeholders(rules: VideoRules, g: GenreProfile) -> dict[str, str]:
    """`{{GENRE.<키>}}` → 치환 문자열. 문장은 규칙 파일(rules genre_prompt), 켜고 끄는 것은 장르 프로필(15 P3 — 코드 문장 0)."""
    gp = rules.genre_prompt
    primary = g.stage.primary
    if primary not in gp.stage_grammar and primary != "mercator":   # v7.4.0 UF-400 — 지도 주 무대의 문법은 기본 프롬프트 본문(지도 문법)이 맡는다
        raise PromptTemplateError(f"장르 {g.genre}: 주 무대 {primary!r} 의 문법이 rules genre_prompt.stage_grammar 에 없다")
    tl = g.stage.timeline
    lanes = (_bullets([f"{ln.id} — {ln.label} ({ln.kind}{', 단위 ' + ln.unit if ln.unit else ''})" for ln in tl.lanes])
             if tl is not None else "(없음)")
    nar = g.narration
    rows: list[str] = []
    if nar is not None:
        for key, text in gp.narration.items():
            v = getattr(nar, key, None)
            if v:
                rows.append(text.replace("{n}", str(v)))
        extra = sorted(set(type(nar).model_fields) - set(gp.narration) - {"avoid"})
        if extra:
            raise PromptTemplateError(f"장르 프로필 narration 키 {extra} 의 문장이 rules genre_prompt.narration 에 없다")
    return {
        "{{GENRE.name}}": g.genre,
        "{{GENRE.status}}": g.status,
        "{{GENRE.stages}}": primary + (f" (보조: {', '.join(sec)})" if (sec := [x for x in g.stage.secondary if x in rules.registries.stages]) else ""),   # 구현 전 무대(planned)는 보이지 않는다
        "{{GENRE.stage_grammar}}": _bullets(gp.stage_grammar[primary]) if primary in gp.stage_grammar else "(위 지도 문법)",
        "{{GENRE.lanes}}": lanes,
        "{{GENRE.colors}}": _bullets([f"{k}: {v}" for k, v in g.color_semantics.items()]),
        "{{GENRE.elements}}": ", ".join(sorted(g.elements() & set(_registered(rules)))),
        "{{GENRE.narration}}": _bullets(rows) if rows else "(없음)",
        "{{GENRE.acts}}": (gp.acts_head + "\n" + _bullets(gp.acts[g.genre]) + "\n\n") if g.genre in gp.acts else "",   # v7.4.0 D-0278 §3
        "{{GENRE.avoid}}": ", ".join(nar.avoid) if nar is not None and nar.avoid else "(없음)",
        "{{GENRE.data_sources}}": _bullets([*gp.data_sources, *gp.data_sources_by_genre.get(g.genre, [])]),   # v7.4.0 D-0304 ② 장르 보충 줄
        "{{GENRE.director_example}}": director_example(g),   # v7.4.0 D-0304 ① — 차트 무대별 연출 예시
        "{{GENRE.rubric}}": _numbered(gp.rubric_extra),
        "{{GENRE.rubric_n}}": str(len(gp.rubric_extra)),
        "{{GENRE.accents}}": ", ".join(rules.registries.accents),
    }


def director_example(g: GenreProfile) -> str:
    """v7.4.0 D-0304 ① — 장르 연출 예시 파일 이름 `{{EXAMPLE:genre_director_<무대>.json}}`. 무대 = timeline 이 주·보조 무대면 timeline
    (차트가 무대 자체 — macro_monetary 그대로), 아니면 주 무대(earnings = backdrop + 차트 아일랜드). 파일이 없으면 _examples 가 오류."""
    st = "timeline" if "timeline" in g.stage.names() else g.stage.primary
    return "{{EXAMPLE:genre_director_" + st + ".json}}"


def _registered(rules: VideoRules) -> list[str]:
    reg = rules.registries
    return [*reg.event_types, *reg.panel_kinds, *reg.badge_kinds, *reg.primitives]


def genre_block(name: str, rules: VideoRules, genre: GenreProfile | None) -> str:
    """`{{GENRE_BLOCK}}` 의 내용. 기본 장르·미지정 = ""(바이트 동일). 그 밖은 `prompts/genre_<name>.md`(없으면 오류)."""
    if genre is None or genre.genre == rules.genre_prompt.base_genre or _is_open(genre, rules):
        return ""
    # v7.4.0 UF-400 — 지도가 주 무대인 장르(정치사 등)는 지도 문법을 그대로 쓰고 장르 요소·서술만 더하는 지도형 문단(prompts/genre_map_<name>.md)
    path = prompt_path(f"genre_map_{name}" if genre.stage.primary == "mercator" else f"genre_{name}")
    if not path.exists():
        raise PromptTemplateError(f"{name}: 장르 {genre.genre} 문단 템플릿이 없다 — {path}")
    ph = _genre_placeholders(rules, genre)
    text = _strip_header(path.read_text(encoding="utf-8"))
    for key, value in ph.items():
        text = text.replace(key, value)
    text = _examples(text)   # 예시 자리({{EXAMPLE:…}})는 장르 자리표시 뒤에 펼친다(director_example, D-0304) — 예시 안 자리표시도 채운다
    for key, value in ph.items():
        text = text.replace(key, value)
    return "\n" + text


def prompt_path(name: str, suffix: str = ".md") -> Path:
    return PROMPTS_DIR / f"{name}{suffix}"


def load_prompt(name: str, rules: VideoRules, genre: GenreProfile | None = None) -> str:
    """`prompts/{name}.md` 를 읽어 규칙 자리표시를 치환한 문자열을 반환한다. genre = 장르 프롬프트 층(v4.4.0)."""
    path = prompt_path(name)
    if _is_open(genre, rules) and prompt_path(f"open_{name}").exists():   # v8.0.0 UF-931 — 틀 없는 판(연출·수정·검수)
        path = prompt_path(f"open_{name}")
    if not path.exists():
        raise PromptTemplateError(f"프롬프트 파일이 없습니다: {path}")
    text = _examples(_strip_header(path.read_text(encoding="utf-8")))
    if GENRE_BLOCK in text:
        text = text.replace(GENRE_BLOCK, genre_block(name, rules, genre))
    if "{{RULES.one_page}}" in text:
        text = text.replace("{{RULES.one_page}}", one_page_rules())
    for key, value in _rules_placeholders(rules, genre).items():
        text = text.replace(key, value)
    if "{{" in text:
        start = text.index("{{")
        raise PromptTemplateError(
            f"{path.name}: 치환되지 않은 자리표시 {text[start:start + 40]!r}"
        )
    return text


def load_prompt_data(name: str) -> Any:
    """`prompts/{name}.yaml` 구조 데이터(예: 카테고리 가이드)를 읽는다."""
    path = prompt_path(name, ".yaml")
    if not path.exists():
        raise PromptTemplateError(f"프롬프트 데이터 파일이 없습니다: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def prompt_sha1(text: str) -> str:
    """렌더된 프롬프트의 sha1 (provenance, 15 P5)."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()
