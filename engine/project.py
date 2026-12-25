"""프로젝트 로드 — plan·라벨·크레딧·자산·연출을 읽고 렌더 전 검사를 끝낸다 (v2.1.0).

프로젝트 폴더 구성(16 §4):
- 입력(추적): `script.yaml`, `direction.yaml`(v3.1.0 — 선언형, 코드 실행 없음), `labels.yaml`, `credits.yaml`
- 생성물(gitignore): `plan.json`, `tts/`, `assets/`, `media/`, `prev/`, `out/`
검사 실패(레지스트리·스키마·권리·자산)는 렌더 시작 전 오류다(15 P6·P10, C9).
"""

from __future__ import annotations

import re

import json
from dataclasses import dataclass, field
import math
from datetime import date
from pathlib import Path
from typing import Optional

import cairo
import numpy as np

from engine.assets import Assets, load_labels
from engine.camera import CamKey, ambient, ambient_spec, build_camera, cam
from engine.context import RenderCtx
from engine.hud import configure_badge_texts
from engine.media_registry import configure_sentence_dates
from engine.credits import check_credits, load_credits, required_refs
from engine.direction import Direction, DirectionError, boundary_routes, geo_unsourced, load_direction_doc, shot_stages
from engine.direction import DIP_HALF_SEC, ISLAND_STAGE, STRUCTURE_STAGE, is_island_shot, island_keys, rendered_stages, stage_keys, stage_track
from engine.events import DETAIL_STYLES
from engine.direction import build as build_direction
from geo.gazetteer import check_doc as gazetteer_check
from engine.entities import check_event_refs, load_entities
from engine.panels import network, relation, timeline
from engine.credits import RightsError
from engine.layers.article import ArticleOverflowError, article_layout, validate_press
from engine.layers.media import validate_media
from engine.layers.backdrop import backdrop_report, validate_backdrop
from engine.media_plan import article_candidate_usage, density_report, media_box, placement_warnings
from engine.pacing import change_times, creep_ranges, map_segments, static_windows
from engine.layers.badges import assign_person_sizes, drop_person_R, portrait_head_top
from engine.placement import PlacementError, resolve_places
from engine.projection import View
from engine.shots import ShotStage
from engine.stage import StageSet, attach_world, make_stage, photo_stage, screen_stage
from engine.retired import RetiredProjectError, refuse_retired
from engine.refs import emblem_ids, recon_emblem_ids
from engine import skin
from engine.registry import FULL_LAYERS, MAP_LAYER_ORDER, LayerSet, RegistryError, validate_events
from engine.style import FPS, ISLAND, SKIN, TIMELINE, Output, apply_palette, output_profile
from engine.timebase import Timebase
from genres.elements import used_elements
from genres.load import is_open, load_order
from rules import load_rules
from script.schema import Plan


class ProjectError(RuntimeError):
    pass


def read_direction(proj: Path, doc: Optional[Direction] = None) -> Direction:
    """direction.yaml → Direction(doc 을 주면 그대로). 없거나 틀리면 ProjectError."""
    if doc is not None:
        return doc
    p = proj / "direction.yaml"
    if not p.exists():
        raise ProjectError(f"연출 파일 없음: {p}")
    try:
        return load_direction_doc(p)
    except DirectionError as ex:
        raise ProjectError(str(ex)) from ex


def load_direction(proj: Path, tb: Timebase, stage: object = None, doc: Optional[Direction] = None) -> tuple[list[CamKey], list[dict], Optional[dict]]:
    """`direction.yaml`(17 §2) → (카메라 키, 이벤트, sound). 코드를 실행하지 않는다(v3.1.0, D-0047 §0-1 — 옛 direction.py 삭제).
    doc 을 주면 파일 대신 그 연출(아직 저장 전인 LLM 출력)을 같은 경로로 읽는다.
    stage 없이 부르는 곳(오디오 믹스·도구 — 시각·sound 만 읽는다)은 연출의 주 무대를 자산 없이(좌표 변환만) 만든다."""
    d = read_direction(proj, doc)
    try:
        return build_direction(d, tb, stage if stage is not None
                               else make_stage(d.main_stage(), config=d.stage_settings(d.main_stage())))  # type: ignore[arg-type]
    except DirectionError as ex:
        raise ProjectError(str(ex)) from ex


def load_plan(proj: Path) -> Plan:
    p = proj / "plan.json"
    if not p.exists():
        raise ProjectError(f"plan.json 없음 — 먼저 `python -m script.plan {proj}`")
    return Plan.model_validate(json.loads(p.read_text(encoding="utf-8")))


def _walk(o: object):  # noqa: ANN202
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _walk(v)


def portrait_fit_errors(R: RenderCtx, pid: str) -> list[str]:  # noqa: N803
    """v5.15.1 D-0164 — 초상 머리 맞춤을 렌더 전에: 인물 뱃지 R 규칙 값(solo·group 양끝·panel)마다 portrait_fit 을 미리 부른다.
    초상마다 한 번(R.cache). 맞지 않으면 PortraitFitError 문구(pid·R)를 오류 목록에. 파일이 없으면 자산 점검이 따로 잡는다."""
    from engine.assets import AssetError  # noqa: PLC0415
    from engine.layers.badges import PortraitFitError, portrait_fit  # noqa: PLC0415
    from engine.style import BADGE  # noqa: PLC0415

    if BADGE.head_popout:
        return []
    done = R.cache.setdefault("portrait_fit_checked", set())
    if pid in done:
        return []
    done.add(pid)
    out = []
    for Rr in sorted({BADGE.R_person_solo, *BADGE.R_person_group, BADGE.R_person_panel}):  # noqa: N806
        try:
            portrait_fit(R, f"portrait:{pid}", Rr)
        except PortraitFitError as ex:
            out.append(str(ex))
        except AssetError:   # v5.19.1 — 파일 없음·알 수 없는 키만(자산 점검 keys 가 따로 보고한다). 그 밖의 예외는 그대로 올린다(P6)
            return out
    return out


def preflight(R: RenderCtx, events: list[dict], files: bool = True) -> list[str]:  # noqa: N803
    """권리·자산 점검. 문제 목록을 돌려준다(빈 목록 = 통과).
    files=False = 콘티 판(v4.9.0 D-0108): 이미지·영상 파일과 프로젝트 권리 레지스트리(생성 자산)를 보지 않는다 —
    휘장 결정·미디어 레지스트리 참조·기사 카드 줄 수(저장소 파일)만 본다. 건너뛴 검사는 provenance animatic.checks_skipped."""
    A = R.assets  # noqa: N806
    errs: list[str] = []
    keys: set[str] = set()
    for e in events:
        if not files:
            for img in emblem_ids(e):
                try:
                    A.emblem_flag(img)
                except Exception as ex:  # noqa: BLE001 — 모아서 한 번에 보고
                    errs.append(str(ex))
            errs += [f"휘장 재작도 없음: {rk} (assets/emblems/registry.json reconstructions)" for rk in recon_emblem_ids(e)
                     if rk not in A.emblems.reconstructions]   # v7.4.0 D-0608 §1-3 — 콘티 판도 레지스트리는 본다
            if e["type"] == "backdrop":   # v5.1.0 D-0123 — 배경 사진 권리(콘티 판도 레지스트리는 본다)
                try:
                    validate_backdrop(e, A.media_assets)
                except RightsError as ex:
                    errs.append(str(ex))
            if e["type"] == "flight" and e.get("inset"):   # v7.3.0 D-0206 — 위성 인셋 권리(콘티 판도 레지스트리는 본다)
                try:
                    ia = validate_media({"type": "inset", "mid": e["inset"]["mid"], "t0": e["t0"]}, A.media_assets)
                    pref = load_rules().media_beats.inset_preferred_license
                    if pref and not ia.license.startswith(pref) and not e["inset"].get("fallback_reason"):   # v7.4.0 D-0240 후속
                        errs.append(f"[inset-fallback-reason] 인셋 {e['inset']['mid']} 라이선스 {ia.license!r} — 기본 타일({pref})이 아니면 "
                                    "flight.inset.fallback_reason 에 사유(rules media_beats.inset_preferred_license)")
                except RightsError as ex:
                    errs.append(str(ex))
            if e["type"] in ("photo", "clip", "cutout", "article"):
                try:
                    validate_media(e, A.media_assets)
                    if e["type"] == "article":
                        validate_press(e, A.media_assets)
                        article_layout(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)), e)
                except (RightsError, ArticleOverflowError) as ex:
                    errs.append(str(ex))
            continue
        if e["type"] == "panel" and e.get("kind") == "dual_line":   # v7.3.0 D232 U4 — 레코드 대조(보도 인용값 포함)
            from engine.panels.dual_line import gap_subtitle, interpolated_idx, record_errors  # noqa: PLC0415

            errs += record_errors(e)
            e["interpolated_idx"] = interpolated_idx(e)   # v7.4.0 D-0247 — provenance·정직성 검사
            if (gs := gap_subtitle(e)) != e.get("subtitle"):
                e["subtitle_render"] = gs
        if e["type"] == "quote":   # v5.3.1 인용(시안) — 글자 넘침은 렌더 전 오류(P6)
            from engine.quote import QuoteError, quote_lines, source_orig_lines  # noqa: PLC0415

            try:
                cx_ = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
                quote_lines(cx_, e)
                if e.get("source"):   # v7.4.0 D-0617 ① — 고대 사료 원문 줄도 렌더 전 넘침 검사
                    source_orig_lines(cx_, e)
            except QuoteError as ex:
                errs.append(str(ex))
        if e["type"] == "country" and e.get("fill") == "flag":   # v7.4.0 UF-900 R2 — 국기 채움은 4:3 국기(뱃지의 1:1 이 아니다)
            keys.add(f"flag43:{e['flag']}")
        for d in _walk(e) if not (e["type"] == "country" and e.get("fill") == "flag") else ():
            if "pid" in d and d["pid"] is not None:
                keys |= {f"portrait:{d['pid']}", f"flag43:{d['flag']}"}
                if d["pid"] not in A.rights.get("people", {}):
                    errs.append(f"권리 레지스트리에 인물 없음: {d['pid']} ({e['type']} t0={e['t0']:.2f})")
                errs += portrait_fit_errors(R, d["pid"])
            elif "flag" in d and d["flag"] is not None:
                keys.add(f"flag11:{d['flag']}")
        for rk in recon_emblem_ids(e):   # v7.4.0 D-0608 §1-3 — 재작도 휘장: 레지스트리 reconstructions + 프로젝트 권리 기록(근거 사진) 둘 다 필수
            if rk not in A.emblems.reconstructions:
                errs.append(f"휘장 재작도 없음: {rk} (assets/emblems/registry.json reconstructions {sorted(A.emblems.reconstructions)})")
            elif rk not in A.rights.get("emblems", {}):
                errs.append(f"권리 레지스트리에 휘장 없음: {rk}(재작도 — 근거 사진 저자·라이선스)")
        for img in emblem_ids(e):   # 뱃지·패널 노드 모두(engine/refs.py)
            try:
                fb = A.emblem_flag(img)   # D5 — 제한 휘장은 국기로(코드 결정)
            except Exception as ex:  # noqa: BLE001 — 모아서 한 번에 보고
                errs.append(str(ex))
                continue
            if fb is not None:
                keys.add(f"flag11:{fb}")
            else:
                keys.add(f"emblem:{img}")
                if img not in A.rights.get("emblems", {}):
                    errs.append(f"권리 레지스트리에 휘장 없음: {img}")
        if e["type"] == "backdrop":   # v5.1.0 D-0123 — 배경 사진 권리 게이트(레지스트리 photo·rights_clear) + 파일
            try:
                keys.add(f"media:{validate_backdrop(e, A.media_assets).file}")
            except RightsError as ex:
                errs.append(str(ex))
        if e["type"] == "flight" and e.get("inset"):   # v7.3.0 D-0206 — 위성 인셋 권리 게이트 + 파일
            try:
                keys.add(f"media:{validate_media({'type': 'inset', 'mid': e['inset']['mid'], 't0': e['t0']}, A.media_assets).file}")
            except RightsError as ex:
                errs.append(str(ex))
        if e["type"] in ("photo", "clip", "cutout", "article"):
            try:
                m = validate_media(e, A.media_assets)   # 권리 게이트(D-0036) — 참조·종류·권리 상태
            except RightsError as ex:
                errs.append(str(ex))
                continue
            if e["type"] in ("photo", "cutout"):
                keys.add(f"media:{m.file}")
            if e["type"] == "article":         # v5.1.0 D-0121 §C — 줄 수·인용 상한(조용한 잘림 금지) + 프레스 사진 권리
                try:
                    article_layout(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)), e)
                    press = validate_press(e, A.media_assets)
                    if press is not None:
                        keys.add(f"media:{press.file}")
                except (ArticleOverflowError, RightsError) as ex:
                    errs.append(str(ex))
    for k in sorted(keys):
        try:
            A.load_image(k)
        except Exception as ex:  # noqa: BLE001 — 모아서 한 번에 보고
            errs.append(str(ex))
    for e in events if files else ():
        if e["type"] == "clip" and e["mid"] in A.media_assets:
            try:
                A.load_clip(A.media_assets[e["mid"]].file)
            except Exception as ex:  # noqa: BLE001
                errs.append(str(ex))
    return errs


@dataclass
class Project:
    root: Path
    plan: Plan
    R: RenderCtx
    keys: list[CamKey]
    events: list[dict]
    cams: np.ndarray
    n_frames: int
    warnings: list[str] = field(default_factory=list)   # 연출 lint 경고(오류 아님) — StageResult.warnings 로 나간다
    shots: list[ShotStage] = field(default_factory=list)   # v4.1.0 D-0077 — 숏별 무대·전환·월드 카메라(checks stage_continuity)
    layers: LayerSet = FULL_LAYERS   # v4.9.0 D-0108 — 전편 / 콘티 판(ANIMATIC_LAYERS). render_frame 은 이것만 본다

    @property
    def animatic(self) -> bool:
        return self.layers.name == "animatic"

    @property
    def catalog(self) -> bool:
        return self.layers.name == "catalog"


def _media_extent(e: dict, w: float, media_assets: dict) -> tuple[float, float]:
    """폭 w 일 때 미디어 상자 (높이, 폭) — 패널 옆 슬롯(engine.placement beside_panel)용. v7.4.0 D-0333 — 캡션 글자는 바 폭 안(줄임표·접기)이라 폭 = w."""
    return media_box(dict(e, x=0, y=0, w=w), media_assets)[3], w


def sentence_labels(proj: Path) -> dict[str, str]:
    """문장 id → 화면 검증 라벨 문구(claims.json status → 규칙 표). 라벨 없는 문장은 빠진다. claims 가 없으면 {}."""
    import yaml  # noqa: PLC0415

    from script.labels import LabelError, check_project_labels  # noqa: PLC0415
    from script.schema import Script  # noqa: PLC0415

    sp = proj / "script.yaml"
    if not sp.exists():
        return {}
    try:
        labels = check_project_labels(proj, Script.model_validate(yaml.safe_load(sp.read_text(encoding="utf-8"))))
    except LabelError as ex:
        raise ProjectError(f"검증 라벨 계산 실패: {ex}") from ex
    return {} if labels is None else {sid: sl.label for sid, sl in labels.labels.items() if sl.label}


def cited_sources(proj: Path, events: list[dict]) -> list:
    """이번 영상이 인용한 소스 레코드(원고 문장 claim 의 소스 + post 카드), sources.json 순서. 소스 파일이 없으면 [](v3 전 프로젝트)."""
    import yaml  # noqa: PLC0415

    from schemas.source_models import ClaimsFile, SourcesFile  # noqa: PLC0415

    sp, cp, scp = proj / "intake" / "sources.json", proj / "intake" / "claims.json", proj / "script.yaml"
    if not sp.exists():
        return []
    sources = SourcesFile.model_validate_json(sp.read_text(encoding="utf-8"))
    ids: set[str] = {e["src"] for e in events if e["type"] == "post"}
    claims = ClaimsFile.model_validate_json(cp.read_text(encoding="utf-8")).by_id() if cp.exists() else {}
    ev_claims = [c for e in events for c in e.get("claims") or []]   # v5.21.15 D-0196 — 화면 전용 사실의 근거
    if (bad := sorted({c for c in ev_claims if c not in claims})):
        raise ValueError(f"이벤트 claims 에 없는 claim id {bad} — intake/claims.json 에 등록한다(출처 없는 화면 사실 금지, C0)")
    for cid in ev_claims:
        ids |= set(claims[cid].source_ids)
    if cp.exists() and scp.exists():
        script = yaml.safe_load(scp.read_text(encoding="utf-8"))
        for sc in script.get("scenes", []):
            for sent in sc.get("sentences", []):
                for cid in sent.get("sources") or []:
                    if cid in claims:
                        ids |= set(claims[cid].source_ids)
    return [s for s in sources.sources if s.id in ids]


def press_by_scene(proj: Path) -> list[tuple[str, list[str]]]:
    """v7.4.0 D-0233(UF-117) — 엔딩 크레딧 '보도 출처'(credits auto: press): 원고 장면 순서로 (장면 이름, [매체·기관]).
    장면 문장 claim 의 소스 → 기사 매체·자료 기관·게시물 계정, 장면 안 중복 제거(첫 등장 순). 장면 이름 = 콜드 오픈·N막·마무리(kind)."""
    import yaml  # noqa: PLC0415

    from schemas.source_models import ClaimsFile, SourcesFile  # noqa: PLC0415

    sp, cp, scp = proj / "intake" / "sources.json", proj / "intake" / "claims.json", proj / "script.yaml"
    if not (sp.exists() and cp.exists() and scp.exists()):
        return []
    src = SourcesFile.model_validate_json(sp.read_text(encoding="utf-8")).by_id()
    claims = ClaimsFile.model_validate_json(cp.read_text(encoding="utf-8")).by_id()

    def name(s) -> str:  # noqa: ANN001 — 괄호 꼬리('(NY1 전재)')는 뗀다
        n = s.publisher if s.type == "article" else s.issuer if s.type == "document" else s.account_name
        return re.sub(r"\s*\([^)]*\)\s*$", "", n).strip()

    out, n_act = [], 0
    for sc in yaml.safe_load(scp.read_text(encoding="utf-8")).get("scenes", []):
        kind = sc.get("kind", "act")
        n_act += kind == "act"
        label = {"cold": "콜드 오픈", "ending": "마무리"}.get(kind, f"{n_act}막")
        names: list[str] = []
        for sent in sc.get("sentences", []):
            for cid in sent.get("sources") or []:
                for sid in (claims[cid].source_ids if cid in claims else []):
                    nm = name(src[sid]) if sid in src else None
                    if not nm or any(nm.startswith(x) for x in names):   # 'Carnegie Endowment for …' ⊃ 'Carnegie Endowment'
                        continue
                    names = [x for x in names if not x.startswith(nm)] + [nm]
        out.append((label, names))
    return out


def _attach_posts(proj: Path, R: RenderCtx, events: list[dict]) -> None:  # noqa: N803
    posts = [e for e in events if e["type"] == "post"]
    if not posts:
        return
    from engine.layers.post import PostSourceError, post_geom  # noqa: PLC0415
    from schemas.source_models import SourcesFile  # noqa: PLC0415

    sp = proj / "intake" / "sources.json"
    if not sp.exists():
        raise ProjectError("post 이벤트가 있는데 intake/sources.json 이 없다(18 §5)")
    R.cache["sources"] = SourcesFile.model_validate_json(sp.read_text(encoding="utf-8")).by_id()
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    errs: list[str] = []
    for e in posts:
        try:
            e["post_box"] = post_geom(ctx, e, R.cache["sources"])[:4]
        except PostSourceError as ex:
            errs.append(str(ex))
    if errs:
        raise ProjectError("post 카드 점검 실패:\n" + "\n".join(errs))


def _check_quotes(proj: Path, events: list[dict]) -> None:
    """statement_diff 문구 원문 대조(v4.4.0 D-0090 작업 4). 주문(order.yaml)이 있는 프로젝트는 before·after 가 각각 intake 본문
    (intake/bodies/<소스 id>.txt) 어딘가의 연속 부분 문자열이어야 한다(공백 정규화) — 연출이 성명 문구를 지어내지 못하게(C0 정확성).
    주문 없는 프로젝트(갤러리·스케치 예시 문구)는 대상 아님."""
    diffs = [e for e in events if e["type"] == "primitive" and e.get("id") == "statement_diff"]
    if not diffs or not (proj / "order.yaml").exists():
        return
    norm = lambda t: " ".join(t.replace("\u2011", "-").split())  # noqa: E731 — 비분리 하이픈(연준 성명)도 보통 하이픈으로
    bodies = [norm(p.read_text(encoding="utf-8")) for p in sorted((proj / "intake" / "bodies").glob("*.txt"))]
    errs = [f"statement_diff {k} 문구가 intake 본문에 없다: {norm(e[k])[:60]!r}" for e in diffs for k in ("before", "after")
            if not any(norm(e[k]) in b for b in bodies)]
    if errs:
        raise ProjectError("원문 대조 실패(20 §5, C0):\n" + "\n".join(errs))


def music_ids(sound: Optional[dict]) -> set[str]:
    """연출 sound.bgm 이 쓰는 BGM 레지스트리 id(v3.4.0 D-0060 작업 2·5 — 문자열 또는 곡 교체 목록). sound 가 없으면 빈 집합."""
    b = (sound or {}).get("bgm")
    if not b:
        return set()
    return {b} if isinstance(b, str) else {g["id"] for g in b}


def check_versus_layout(events: list[dict], where: str) -> None:
    """v7.4.0 UF-913 — skin 이 꺼진 영상의 versus 패널에 layout 이 있으면 ProjectError(옛 두 기둥 상자로 그리므로 배치를 무시하게 된다 — 15 P6)."""
    bad = [f"{e['t0']}s {e['layout']}" for e in events
           if e.get("type") == "panel" and e.get("kind") == "versus" and e.get("layout") is not None]
    if bad:
        raise ProjectError(f"versus 패널 layout {bad}: skin 무대(rules skin.stages·skin.map_themes)에서만 쓴다 — "
                           f"이 영상({where})은 옛 두 기둥 상자로 그리므로 layout 을 지운다")


def _attach_toponymy(proj: Path, events: list[dict]) -> None:
    """marker `toponymy: <id>` → `sub` = 레코드 한 줄(schemas.war_history.ToponymyEntry.line). 레코드가 없거나 sub 와 겹치면 오류(P6)."""
    want = [e for e in events if e["type"] == "marker" and e.get("toponymy")]
    if not want:
        return
    from schemas.war_history import load_toponymy  # noqa: PLC0415

    tf = load_toponymy(proj)
    ids = tf.by_id() if tf is not None else {}
    for e in want:
        if e["toponymy"] not in ids:
            raise ProjectError(f"marker {e['label']!r} toponymy {e['toponymy']!r} — {proj / 'toponymy.yaml'} 에 없다(출처 없는 유래는 쓰지 않는다)")
        if e.get("sub"):
            raise ProjectError(f"marker {e['label']!r}: toponymy 와 sub 를 함께 쓰지 않는다(아래 줄은 지명 유래 레코드가 정한다)")
        e["sub"] = ids[e["toponymy"]].line()


def load_project(proj: Path, direction: Optional[Direction] = None, out: Optional[Output] = None,
                 animatic: bool = False, catalog: bool = False) -> Project:
    """렌더 입력 한 벌. direction 을 주면 direction.yaml 대신 그것으로(연출 워커의 저장 전 점검 — 렌더와 같은 경로, 15 P8).
    out = 출력 프로파일(v3.6.0, None = config engine.output.default). 설계 좌표·연출·검사는 프로파일과 무관하다.
    animatic = 콘티 판(v4.9.0 back_and_forth D-0108) — **플래그 분기는 여기 한 곳**: 프로파일 rules animatic.profile, 지도 = 전편과 같은
    본 MercatorStage(v7.4.0 D-0241 §2·UF-121 — 막지도 삭제), 레이어 = ANIMATIC_LAYERS(자리표시), 이미지·영상 파일·초상 실측·권리 점검(check_credits) 건너뜀.
    catalog = 카탈로그 판(v7.4.0 back_and_forth D-0251 §1.1) — 전편과 같은 점검·자산·렌더러 + 라벨 층(CATALOG_LAYERS), 프로파일 rules catalog.profile."""
    proj = proj.resolve()
    try:
        refuse_retired(proj)   # v7.4.0 UF-930 — 프리뷰·콘티 판·전편·카탈로그가 모두 지나는 자리
    except RetiredProjectError as ex:
        raise ProjectError(str(ex)) from ex
    plan = load_plan(proj)
    tb = Timebase(plan)
    configure_badge_texts([s.date for s in plan.sentences])   # v7.4.0 전쟁사 W1 — 기원전 뱃지 예약 상자 폭
    configure_sentence_dates(lambda t: tb.sent[sid].date if (sid := tb.cur_sentence(t)) is not None else None)   # v7.4.0 전쟁사 W2 — 작품 당대/후대 라벨
    AN = load_rules().animatic  # noqa: N806
    if catalog:
        if animatic:
            raise ProjectError("콘티 판과 카탈로그 판은 함께 만들지 않는다(--animatic · --catalog 중 하나)")
        CT = load_rules().catalog  # noqa: N806
        if out is not None and out.name != output_profile(CT.profile).name:
            raise ProjectError(f"카탈로그 판은 {CT.profile} 고정(rules catalog.profile) — --res {out.name} 와 함께 쓰지 않는다")
        out = output_profile(CT.profile)
    if animatic:
        if out is not None and out.name != AN.profile:
            raise ProjectError(f"콘티 판은 {AN.profile} 고정(rules animatic.profile) — --res {out.name} 와 함께 쓰지 않는다")
        out = output_profile(AN.profile)
    out = out or output_profile()
    doc = read_direction(proj, direction)
    uses_map = "mercator" in {doc.main_stage(), *(doc.shot_stage(s) for s in doc.shots)}   # v4.3.0 — 지도 자산은 지도 무대에만
    from engine.stage import StageError, mercator_theme  # noqa: PLC0415

    try:   # v5.13.0 D-0153 Q0-2 — 지도 테마 = 지형 티어 자산 분기(assets/theme_<이름>/). 자산을 읽기 전에 정한다
        mt = doc.map_theme(proj.name) if uses_map else None   # v5.18.0 D-0171 — direction → 장르 프로필(없으면 오류), 시리즈 소속
        theme = mt["effective"] if mt else mercator_theme(None)
    except StageError as ex:
        raise ProjectError(f"무대 설정 오류: {ex}") from ex
    if mt and mt["series"]:   # v5.18.0 D-0171 — [series-theme-mismatch] hard: 시리즈 테마는 사용자 결정 없이 못 바꾼다
        from engine.direction import series_theme_error  # noqa: PLC0415
        from rules import load_series_registry  # noqa: PLC0415

        err = series_theme_error(mt, load_series_registry())
        if err:
            raise ProjectError(err)
    assets = Assets(proj, load_labels(proj / "labels.yaml"), None if out.k == 1 else out.name, geo=uses_map,
                    theme=theme)
    R = RenderCtx(assets=assets, tb=tb, credits=load_credits(proj / "credits.yaml"), out=out)  # noqa: N806
    from engine.source_note import source_notes  # noqa: PLC0415

    R.cache["story_geo_exempt"] = doc.story_geo_exempt   # v5.22.1 D-0205 — 골든만
    if (order := load_order(proj)) is not None and is_open(order.genre) and not is_open(doc.genre_name()):   # v8.0.0 UF-931 — 새 영상이 보관한 틀로 그려지지 않게
        raise ProjectError(f"주문은 장르 {order.genre!r} 인데 연출 genre 가 {doc.genre!r} 다 — direction.yaml 에 genre: {order.genre} 를 적는다")
    R.cache["template_label"] = doc.template_label or doc.genre_profile().template_label   # v7.4.0 UF-147 — 타이틀 부제 앞·엔딩 카드 머리 줄(fullcards). 연출 값 우선(D-0312 ③)
    R.cache["project_id"] = doc.project_id or proj.name   # v7.4.0 D-0311 — 회귀 기준 판정 키(폴더 이름 폴백)
    R.cache["opening_exempt"] = doc.opening_exempt   # v5.6.0 RENDER-AP-016 — 검사 opening_establish 면제 사유
    R.cache["source_notes"] = source_notes(proj)   # v5.6.0 — 참조 출처 화면 표기(sid → 링크 줄, rules source_note)
    modes = {}
    if animatic:
        from engine.layers.animatic import _badge_at  # noqa: PLC0415

        R.cache["badge_placeholder"] = _badge_at   # v5.6.0 PIPELINE-AP-018 — 패널은 실제로 그리고 그 안 뱃지만 자리표시

        R.cache["missing_license"] = AN.missing_license   # 권리 레지스트리 없는 환경의 엔딩 카드(fullcards.project_credit_sections)
    try:
        stages = StageSet(assets, out, doc.stage_configs(), modes)   # v4.1.0 D-0076·D-0077 — 무대는 이름마다 한 번만. 설정 v4.3.0
        R.stage = stages.get(doc.main_stage())
    except ValueError as ex:
        raise ProjectError(f"무대 설정 오류: {ex}") from ex
    if R.stage.name == "timeline":   # v7.4.0 D-0257(UF-137) — 시간축 주 무대는 화면 안쪽 틀 안에(차트 아일랜드와 같은 패딩, rules island.chart)
        R.stage.fit_frame(tuple(TIMELINE.frame.box), ISLAND.chart.pad_top, ISLAND.chart.pad_bottom)
    keys, raw_events, sound = load_direction(proj, tb, R.stage, doc)
    try:
        shots = shot_stages(doc, tb, stages.get)
        rstages = rendered_stages(doc)   # v7.4.0 R9(UF-902) — 화면 전체로 그리는 무대(주 무대 먼저). 둘이면 지도 ↔ 스튜디오 전환 영상
        track = stage_track(doc, tb)     # [(시각, 이전, 다음)] — 한 무대 영상은 []
    except (DirectionError, ValueError) as ex:
        raise ProjectError(str(ex)) from ex
    screen_name = next((s_ for s_ in rstages if screen_stage(s_)), None)   # 아일랜드가 놓이는 화면 공간 무대(한 무대 영상 = 주 무대가 화면 무대일 때만)
    R.cache["stage"] = {"name": R.stage.name, "declared": doc.stage is not None,          # provenance stage(15 P5)
                        "shots_declared": sum(1 for s in doc.shots if s.stage is not None), "instances": dict(stages.created),
                        "configs": {k: json.loads(json.dumps(v, default=str)) for k, v in doc.stage_configs().items()}}   # v4.3.0
    if track:   # v7.4.0 R9 — 렌더 무대 전환 기록(provenance stage.switches, 전환 영상만 — P5)
        R.cache["stage"]["switches"] = [{"t": round(t_, 3), "from": a_, "to": b_} for t_, a_, b_ in track]
    if any(doc.shot_stage(s_) == "terrain3d" for s_ in doc.shots):   # v7.4.0 D-0614·D-0615 — 주 무대 위 terrain3d 구간·부대 기록(forces)
        from engine.stage_terrain3d import Terrain3DError  # noqa: PLC0415
        from engine.entities import load_emblem_registry  # noqa: PLC0415
        from engine.terrain3d_prep import load_forces, segments  # noqa: PLC0415

        try:
            R.cache["terrain3d_segments"] = segments(doc, tb, plan.total)
            R.cache["terrain3d_forces"] = load_forces(proj, str(doc.stage_settings("terrain3d")["forces"]))
        except (Terrain3DError, ValueError, KeyError, TypeError) as ex:
            raise ProjectError(f"terrain3d 구간 오류: {ex}") from ex
        reg = load_emblem_registry().reconstructions
        fac = R.cache["terrain3d_forces"].factions
        miss = sorted(f.emblem for f in fac.values() if f.emblem and f.emblem not in reg)
        if miss:
            raise ProjectError(f"terrain3d 진영 휘장 재작도 없음 {miss} (assets/emblems/registry.json reconstructions)")
        R.cache["terrain3d_emblems"] = {k: reg[f.emblem].glyph for k, f in fac.items() if f.emblem}
    R.cache["direction_drops"] = [d.model_dump() for d in doc.drops]   # v7.4.0 D-0245 — [series-unused]·[panel-dropped] 예외
    R.cache["invest_notice"] = doc.genre_profile().invest_notice     # v7.4.0 D-0278 §4.3 — 엔딩 카드 맨 마지막 줄 투자 고지
    skin_on = skin.apply(R.stage.name, mt["effective"] if mt else None)   # v7.4.0 C0.0·UF-906(D917) — 디자인 시스템 무대(rules skin.stages)면 켠다, 아니면 끈다(한 프로세스 여러 영상). 4b — mercator + skin.map_themes 도
    pal = SKIN.palette if skin_on else doc.genre_profile().palette   # 그 무대는 skin.palette 가 장르 팔레트를 이긴다(스튜디오 모습 하나, UF-903)
    apply_palette(pal)   # v7.4.0 D-0310(UF-155) — 장르 팔레트(없으면 기존 색으로 되돌린다 — 한 프로세스 여러 영상)
    R.cache["palette"] = pal
    if skin_on:   # provenance skin(15 P5) — 켜진 영상만
        R.cache["skin"] = {"name": SKIN.palette, "stage": R.stage.name}
    else:   # v7.4.0 UF-913 — versus layout 은 skin 무대 배치다. 옛 테마 영상에 적으면 조용히 무시하지 않는다(15 P6)
        check_versus_layout(raw_events, f"무대 {R.stage.name!r}, 지도 테마 {mt['effective'] if mt else None!r}")
    skin_map = skin_on and mt is not None and mt["effective"] in SKIN.map_themes   # v7.4.0 4b — skin 지도: 지형 = 지도 테마 래스터(팔레트 map_* 아님)
    if len(rstages) > 1 and set(rstages) & set(SKIN.stages) and not skin_map:   # v7.4.0 R9 — 스튜디오를 오가는 영상은 skin 영상(지도도 skin 테마)이어야 한다
        raise ProjectError(f"무대 전환 {rstages}: 스튜디오(rules skin.stages)를 쓰는 영상의 지도는 skin 지도 테마 {SKIN.map_themes} 여야 한다 — "
                           f"지도 테마 {mt['effective'] if mt else None!r}(옛 테마)는 스튜디오와 한 영상에 섞지 않는다(C0.0·UF-903)")
    if skin_map:
        R.cache["skin"]["map_theme"] = mt["effective"]
    if R.cache["palette"] and "mercator" in doc.stage_configs() and not skin_map:   # 팔레트 지도 테마(map_*) 지형 래스터 미준비 — 조용히 옛 지도로 그리지 않는다(P6)
        raise ProjectError(f"팔레트 {R.cache['palette']!r} 는 아직 지도 무대(mercator)와 함께 못 쓴다 — 지도 테마 자산(geo.prep)이 없다(D-0310)")
    R.cache["genre"] = {"name": doc.genre_name(), "declared": doc.genre is not None,    # v4.2.0 D-0081 작업 3 — provenance genre(15 P5)
                        "status": doc.genre_profile().status,                          # v4.3.0 D-0084 작업 6 — proposed 프로필 사용 기록(P6)
                        "elements_used": used_elements(doc.events)}                   # checks genre_elements 입력(연출이 쓴 요소)
    if mt is not None:   # v5.18.0 D-0161 §7 — 지도 테마 선택 기록(provenance map_theme, 지도 무대만 — P5)
        R.cache["map_theme"] = {k: v for k, v in mt.items() if k != "genre_default"}
        R.cache["map_theme_warn"] = mt
    gz = gazetteer_check(doc, geo_unsourced(doc)) if uses_map else None   # v4.10.0 D-0116 — 지명 사전 대조(지도 무대만)
    R.cache["geo_check"] = {"boundary": boundary_routes(doc, load_rules().geo.boundary_names),   # v4.7.0 D-0107 D2(b) — checks [boundary-as-route]
                            "unsourced": gz["unsourced"] if gz else None,                        # [geo-unsourced] warning·provenance geo(지도 무대만)
                            "matched": gz["matched"] if gz else None,                            # v4.10.0 사전과 맞은 좌표(provenance geo.matched)
                            "mismatch": gz["mismatch"] if gz else None}                          # v4.10.0 checks [geo-mismatch] hard
    n = int(plan.total * FPS)
    if any(s.stage == "timeline" for s in shots):   # v5.1.0 D-0121 §A — 시간축 축 스케일 변화(checks timeline_rescale·provenance). 시간축 숏 없으면 기록 없음(P5)
        from engine.shots import timeline_w_changes  # noqa: PLC0415

        R.cache["timeline"] = {"w_changes": timeline_w_changes(shots, plan.sentences)}
    R.cache["pacing"] = pacing_check(plan.total, tb, shots, raw_events, keys, R.stage.name)   # v4.11.0 D-0118 §1 — 검사·provenance·creep 한 결과
    chart_stage = None
    if screen_stage(R.stage.name) and not keys:   # v5.1.0 D-0123·D-0126 Q1 A — 주 무대 카메라 {}(고정), 차트 아일랜드 카메라 = stage: timeline 숏. studio 도 같다(v7.4.0 UF-902)
        keys = [cam(0.0, *R.stage.to_world(), R.stage.fixed_w, 0.0, "cut")]
    if screen_name is not None:   # v7.4.0 R9 — 화면 공간 무대가 보조 무대(지도 ↔ 스튜디오)여도 그 구간의 아일랜드
        if any(is_island_shot(doc, s_, R.stage.name, ISLAND_STAGE) for s_ in doc.shots):
            chart_stage = stages.get(ISLAND_STAGE)
            hs = {ISLAND.boxes[e.get("box") or "center"][3] for e in raw_events if e.get("type") == "island" and e.get("kind") == "chart"}
            if len(hs) > 1:   # v7.4.0 D-0268 — 차트 시간축 무대는 영상당 하나 → 차트 아일랜드 상자 높이도 하나(left_tall 등 높이가 다른 상자)
                raise ProjectError(f"차트 아일랜드 상자 높이가 섞였다 {sorted(hs)} — 한 영상의 차트 아일랜드는 같은 높이 상자만(레인 영역 한 벌)")
            box_h = hs.pop() if hs else next(iter(ISLAND.boxes.values()))[3]
            pads = (SKIN.chart.pad_top, SKIN.chart.pad_bottom) if skin_on else (ISLAND.chart.pad_top, ISLAND.chart.pad_bottom)   # v7.4.0 2a — skin 차트 안 세로 리듬
            chart_stage.fit_island(box_h - 2 * ISLAND.inner_pad["y"], *pads)   # Q2 A — 레인 자동 맞춤(D-1010 §1 — 내용 영역 높이)
            R.cache["island"] = {"lane_h_effective": round(chart_stage.y_px_per_unit, 3), "lane_h": TIMELINE.lane_h,
                                 "lanes": chart_stage.n}
    cams = build_camera(keys, n, FPS, creep=[tuple(r) for r in R.cache["pacing"]["creep"]]) if keys else None
    if cams is not None and ambient_spec(R.stage) is not None:   # v7.4.0 UF-920 — 지도는 이동 사이에도 계속 천천히 움직인다
        cams = ambient(cams, FPS, ambient_spec(R.stage))
    alt: dict[str, tuple[object, np.ndarray]] = {}   # v7.4.0 R9 — 보조 렌더 무대마다 (무대, 카메라 트랙). 지도 키는 지도 숏에서만, 스튜디오 = 빈 카메라
    for name in rstages[1:]:
        st_ = stages.get(name)
        k2 = stage_keys(doc, tb, st_) or ([cam(0.0, *st_.to_world(), st_.fixed_w, 0.0, "cut")] if screen_stage(name) else [])
        if not k2:
            raise ProjectError(f"보조 렌더 무대 {name!r} 의 카메라 키가 없다 — 그 무대로 바꾸는 dip 숏에 카메라를 적는다")
        alt[name] = (st_, build_camera(k2, n, FPS))
        if ambient_spec(st_) is not None:   # v7.4.0 UF-920 — 보조 무대가 지도여도 같다
            alt[name] = (st_, ambient(alt[name][1], FPS, ambient_spec(st_)))
    map_name = next((s_ for s_ in rstages if not screen_stage(s_)), None)
    map_st, map_cams = (R.stage, cams) if map_name in (None, R.stage.name) else alt[map_name]   # 지도 앵커 이벤트의 월드 좌표·인셋 궤적 = 지도 무대
    A0 = assets  # noqa: N806

    def view_at(t: float) -> View:
        assert cams is not None
        return View(R.stage, cams[min(n - 1, max(0, int(t * FPS)))])

    try:   # 17 §2 배치 슬롯 + 14 §10.3-5 기본 배치(D-0047 작업 5) — 좌표는 코드가 계산
        placement = resolve_places(raw_events, view_at, lambda e, w: _media_extent(e, w, A0.media_assets),
                                   stage_name=R.stage.name)   # v4.4.0 D-0093 — 무대 종류별 자리
    except PlacementError as ex:
        raise ProjectError(str(ex)) from ex
    if not photo_stage(R.stage.name) and any(e.get("type") == "backdrop" for e in raw_events):   # v5.1.0 D-0123 — 배경 사진은 backdrop 무대에만(P10)
        if R.stage.name == "studio":   # v7.4.0 UF-902·UF-903 — 스튜디오는 모양이 하나(밝은 회색 공간). 사진을 깔지 않는다
            raise ProjectError("backdrop 이벤트(배경 사진)는 studio 무대에 쓰지 않는다 — 스튜디오 무대는 사진 없이 공간 자체가 배경이다(UF-903). "
                               "사진 배경이 필요하면 주 무대를 backdrop 으로, 아니면 backdrop 이벤트를 뺀다")
        raise ProjectError(f"backdrop 이벤트는 backdrop 무대에서만 — 주 무대 {R.stage.name!r}")
    bad = [k for e in raw_events if e.get("type") == "series" for k in ("key", "axis", "slot") if k in e]
    if bad:
        raise ProjectError(f"series 이벤트의 {sorted(set(bad))} 는 코드가 채운다 — 연출에 쓰지 않는다(P8)")
    events = validate_events(raw_events)
    _attach_toponymy(proj, events)   # v7.4.0 전쟁사 W2 — marker toponymy → 핀 아래 한 줄(지명 유래, 증거 층)
    R.cache["badge"] = {"R_ignored": drop_person_R(events),   # v4.8.0 D-0111 A — 인물 뱃지 연출 R 은 버리고 기록(provenance badge.R_ignored)
                        "head_top": [] if animatic else head_tops(R, events)}   # v4.8.0 D-0112 A — 초상 실측 머리 높이(콘티 판은 초상을 열지 않는다 → 상한)
    assign_person_sizes(events)   # v4.8.0 D-0101 §1 — 인물 뱃지 적응 크기(보이는 인물 수 n(t), 코드가 센다 P8)
    try:
        attach_world(events, map_st, chart_stage)   # type: ignore[arg-type]
    except ValueError as ex:   # 앵커 키가 무대와 다름(지도 핀을 시간축에, 등) = 오류(P10, D-0085)
        raise ProjectError(f"앵커 오류: {ex}") from ex   # 앵커(lon·lat) → 월드 좌표. 레이어·검사기는 이 값과 View 만 쓴다(D-0076 작업 3)
    from engine.layers.bars import resolve_sides  # noqa: PLC0415

    resolve_sides(events, R.stage, cams, FPS)   # v7.4.0 D-0303 §3 — bars 자리(마커 이름표·화면 밖 회피, 코드가 고른다)
    if (cams is not None and R.stage.name == "mercator" and getattr(R.stage, "assets", None) is not None
            and load_rules().labels.stability is not None):   # v7.4.0 D-0311(UF-175) — 숏 단위 지명 라벨 일정(렌더 전 1회, 결정적)
        from engine.labels_plan import build_plan  # noqa: PLC0415

        R.stage.label_plan = build_plan(R.stage, cams, keys, events, n, FPS)
        (proj / "out").mkdir(parents=True, exist_ok=True)   # 기록(결정적 — 병렬 구간 워커가 같은 내용을 쓴다, 임시 파일 → 교체)
        tmp = proj / "out" / f".labels_plan.{id(R)}.json"
        tmp.write_text(json.dumps(R.stage.label_plan.to_json(), ensure_ascii=False), encoding="utf-8")
        tmp.replace(proj / "out" / "labels_plan.json")
    if R.cache.get("terrain3d_segments"):   # v7.4.0 D-0614 ④ — 구간 위 지도 층 이벤트(route·포위망·마커 등) = 렌더 전 오류(P10)
        from engine.layers.terrain3d import map_events_in_segments  # noqa: PLC0415

        t3_errs = map_events_in_segments(events, R.cache["terrain3d_segments"], MAP_LAYER_ORDER)
        if t3_errs:
            raise ProjectError("\n".join(t3_errs))
    R.cache["backdrop"] = backdrop_report(events, R.assets.media_assets)   # v5.1.0 D-0123 §3 — checks backdrop_rights·backdrop_repeat·provenance
    R.cache["stage_choice"] = doc.stage_choice()                          # v5.1.0 D-0123 §2 — checks stage_choice(warning)
    _check_quotes(proj, events)      # v4.4.0 — statement_diff 문구 = intake 원문(D-0090 작업 4)
    _attach_posts(proj, R, events)   # v3.2.0 18 §5 — post 카드 문구·상자는 intake/sources.json 에서(없으면 오류)
    if screen_name is not None:   # v5.2.0 D-0129 §B·§C — 주 아일랜드 상시(checks backdrop_main_missing — 사진 배경 무대만, main_missing 이 가른다)·카드 ↔ 아일랜드 교차(card_island — studio 도)
        from engine.island import card_overlap, island_boxes, main_missing  # noqa: PLC0415

        R.cache["island_check"] = {
            "main_missing": main_missing(events, plan.total, [(c.t0 - 0.3, c.t1 + 0.3) for c in plan.cards], screen_name),
            "card_overlap": card_overlap(events, island_boxes(events, R.assets.media_assets, screen_name))}
    from engine.reserved import delay_covered_badges  # noqa: PLC0415

    R.cache["badge_delays"] = delay_covered_badges(events)   # v7.4.0 D-0329 ② — 전면 덮개 아래 배지는 덮개 끝으로(provenance reserve.badge_delays)
    ent_errs = check_event_refs(events, load_entities())  # 07 §6 — 미등재 인물·국기·휘장은 렌더 전 오류(P10)
    if ent_errs:
        raise RegistryError("엔티티 레지스트리 점검 실패:\n" + "\n".join(ent_errs))
    errs = preflight(R, events, files=not animatic)
    if errs:
        raise ProjectError("렌더 전 점검 실패:\n" + "\n".join(errs))
    A = R.assets  # noqa: N806
    req = required_refs(events, A.rights, A.emblem_flag, set(A.img), music_ids=music_ids(sound), uses_map=uses_map)
    from data.series import load_series  # noqa: PLC0415

    from engine.layers.series import record_ids  # noqa: PLC0415

    series_ids = list(dict.fromkeys(sid for e in events if e["type"] == "series" for sid in record_ids(e)))   # band = 두 레코드(v4.4.0)
    R.cache["series_records"] = [load_series(s) for s in series_ids]   # v4.3.0 — 엔딩 카드 auto: series(레코드 출처·라이선스·기준 시점)
    R.cache["sentence_labels"] = sentence_labels(proj)       # v4.5.0 D85 — 엔딩 카드 마지막 줄 건수만(자막 접두 폐지, C9)
    R.cache["cited_sources"] = cited_sources(proj, events)   # v3.2.0 18 §6 — 엔딩 카드 '보도 · 자료'·설명란 원문 링크
    R.cache["press_by_scene"] = press_by_scene(proj)         # v7.4.0 D-0233 — 엔딩 카드 '보도 출처'(credits auto: press)
    if not animatic:   # 콘티 판은 권리 점검을 건너뛴다(D-0108 — provenance animatic.checks_skipped 'rights'). deliver 는 콘티 판을 거부한다
        check_credits(R.credits, A.rights, A.media, req,          # D-0029 작업 7 — 누락·미확인·미표기 자산은 RightsError
                      cited_ids={s.id for s in R.cache["cited_sources"]}, series_ids=set(series_ids))
    R.cache["credit_refs"] = req
    b = (sound or {}).get("bgm")
    R.cache["bgm_segments"] = 0 if not b else (1 if isinstance(b, str) else len(b))   # provenance audio.crossfades
    R.cache["music"] = {"bgm": sorted(music_ids(sound)), "no_music_decision": (sound or {}).get("no_music_decision")}   # v5.22.2 UF-16·30·93
    R.cache["bgm_list"] = [dict(g) for g in b] if isinstance(b, list) else ([{"id": b, "t": 0.0, "src": 0.0}] if b else [])   # v7.4.0 D-0630 §4
    R.cache["sound_cues"] = list((sound or {}).get("cues") or [])   # v7.4.0 D-0627 §2-5 — [battle-sfx] 가 읽는다(믹서와 같은 dict)
    from audio.registry import genre_errors  # noqa: PLC0415

    if gerr := genre_errors(music_ids(sound), doc.genre_name()):   # v7.4.0 D-0626(UF-256) — 장르 몫 곡은 그 장르에서만(P10)
        raise ProjectError("\n".join(gerr))
    R.cache["media_placement"] = placement
    if not keys or cams is None:
        raise ProjectError("카메라 키가 없다")
    chart_cams = cams
    if chart_stage is not None:   # v5.1.0 D-0126 Q1 A — 차트 아일랜드 뷰포트 카메라·시간축 앵커 이벤트
        chart_cams = build_camera(island_keys(doc, tb, chart_stage), n, FPS)
        R.cache["island_chart"] = {"stage": chart_stage, "cams": chart_cams, "order": MAP_LAYER_ORDER,
                                   "events": island_chart_events(events), "resolve": _layers(animatic).resolve}
    struct_stage = None
    if screen_name is not None and any(is_island_shot(doc, s_, R.stage.name, STRUCTURE_STAGE) for s_ in doc.shots):   # v7.4.0 D-1003 §3 — 구성 아일랜드(backdrop·studio)
        struct_stage = stages.get(STRUCTURE_STAGE)
        from engine.style import STRUCTURE  # noqa: PLC0415
        R.cache["island_structure"] = {"stage": struct_stage, "cams": build_camera(island_keys(doc, tb, struct_stage), n, FPS,
                                                                                     drift=STRUCTURE.camera_drift),
                                       "events": structure_events(events), "box": struct_stage.cfg.box}
        R.cache["structure"] = structure_report(struct_stage)
    island_errs = check_islands(events, screen_name or R.stage.name, chart_stage) + check_structure(events, screen_name or R.stage.name, struct_stage)
    if track:   # v7.4.0 R9 — 이벤트마다 렌더 무대(지도 앵커·아일랜드). 다른 무대 구간에 걸치면 오류(P6 — 조용히 숨기지 않는다)
        island_errs += bind_event_stages(events, track, R.stage.name, map_name, screen_name)
        R.cache["stage_switch"] = {"track": track, "main": R.stage.name, "alt": alt}
    if island_errs:
        raise ProjectError("아일랜드 점검 실패(P6·P10):\n" + "\n".join(island_errs))
    prepare_series(R, events, chart_cams, n, chart_stage or R.stage)   # v4.3.0 D-0084 작업 4 — 레코드 로드·레인 범위·grow 앞끝(카메라 경로)
    if map_st.name == "mercator" and map_cams is not None:   # v7.4.0 D-0300(UF-146) — 위성 인셋 자리 궤적(등장 때 고정, 옮기면 보간)을 카메라 경로로 한 번 계산
        from engine.layers.flight import build_inset_track, inset_alpha  # noqa: PLC0415
        from engine.layers.markers import marker_box  # noqa: PLC0415

        mctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        for e in events:
            if e["type"] == "flight" and e.get("inset"):
                # D-0305 ① — 표적 자신의 표지(같은 자리 marker) 라벨 상자는 인셋 자리 장애물
                tgt = [m for m in events if m["type"] == "marker" and m.get("label") and m.get("world") is not None
                       and math.hypot(m["world"][0] - e["world"][0], m["world"][1] - e["world"][1]) < 1e-6]
                fr = []
                for i in range(max(0, int(e["t0"] * FPS)), min(n, int(e["t1"] * FPS) + 1)):
                    if inset_alpha(i / FPS, e) > 0:
                        v = View(map_st, map_cams[i])   # type: ignore[arg-type]
                        obs = [marker_box(mctx, m, *v.to_screen(*m["world"]), with_sub=True) for m in tgt if m["t0"] <= i / FPS <= m["t1"]]
                        fr.append((i, *v.to_screen(*e["world"]), obs))
                build_inset_track(e, fr)
    from engine.pin_labels import PinScene, assign_pin_rows, pin_label_check  # noqa: PLC0415

    scene = None   # v7.4.0 D-0274 §1② — 값 레인 위 핀 라벨 단 배정(주 무대 틀·차트 아일랜드 같은 규칙, C12-3)
    if chart_stage is not None:
        from engine.island import island_view_at  # noqa: PLC0415

        scene = PinScene(chart_stage, R.cache["island_chart"]["events"], R.cache["series_range"], R.cache["series_front"],
                         island_view_at(events, R.cache["island_chart"]))
    elif R.stage.name == "timeline":
        scene = PinScene(R.stage, events, R.cache["series_range"], R.cache["series_front"],
                         lambda t: View(R.stage, cams[min(n - 1, max(0, int(t * FPS)))]))
    if scene is not None and scene.pins:
        scene.ranges2 = R.cache.get("series_range2") or {}   # v7.4.0 D-0315 ① — 보조 축 선도 장애물
        dropped = assign_pin_rows(scene)
        R.cache["value_pins"] = [(p["lane"], *p["world"], p["t0"], p["t1"], p.get("pin_row")) for p in scene.pins]   # v7.4.0 D-0283 §2 — 끝값 라벨 판 장애물(고리 + 라벨 쪽)
        R.cache["pin_labels"] = {"rows": {p["label"]: p["pin_row"] for p in scene.pins}, "dropped": dropped,
                                 "collisions": pin_label_check(scene)}
    if chart_stage is not None and R.cache.get("island_check") is not None:   # v5.2.0 D-0133 §2·§3 — 마커 라벨 ↔ 상자·출처 줄(시리즈 slot 뒤)
        from engine.island import label_check  # noqa: PLC0415

        R.cache["island_check"].update(label_check(events, R.cache["island_chart"]))
    ign = R.cache["badge"]["R_ignored"]
    warns = [f"[badge-R-ignored] 인물 뱃지 연출 R {len(ign)}건 무시 — 크기는 보이는 인물 수로 코드가 정한다(D-0111): "
             + ", ".join(f"{g['label'] or g['pid']} R {g['R']:g}" for g in ign)] if ign else []
    if R.cache.get("map_theme_warn"):   # v5.18.0 D-0161 §7·D-0171
        from engine.direction import map_theme_override_warning  # noqa: PLC0415

        warns += map_theme_override_warning(R.cache["map_theme_warn"])
    warns += lint_events(events) + placement_warnings(events, A.media_assets) \
        + density_report(events, tb, plan.total)["warnings"] + article_candidate_usage(proj, plan, events)["warnings"]   # v5.19.0 D-0163 §2
    from engine.reserved import hold_pushes  # noqa: PLC0415

    if animatic:
        from engine.layers.animatic import ANIMATIC_LAYERS  # noqa: PLC0415

        P = Project(proj, plan, R, keys, events, cams, n, warns, shots, ANIMATIC_LAYERS)  # noqa: N806
    elif catalog:   # v7.4.0 D-0251 — 라벨 층 입력(이벤트·숏·음성 줄)은 렌더 전에 한 번
        from engine.layers.catalog import CATALOG_LAYERS, elements, voice_line  # noqa: PLC0415

        R.cache["catalog"] = {"events": events, "shots": shots, "voice": voice_line()}
        for e in events:   # 레지스트리 밖 이름은 렌더 전 오류(P10)
            elements([e], e["t0"])
        P = Project(proj, plan, R, keys, events, cams, n, warns, shots, CATALOG_LAYERS)  # noqa: N806
    else:
        P = Project(proj, plan, R, keys, events, cams, n, warns, shots)  # noqa: N806
    from engine.source_note import add_footnote_notes  # noqa: PLC0415

    add_footnote_notes(R.cache["source_notes"], proj, P.events, R.tb)   # v5.6.0 — 화면 주석 근거 링크
    hold_pushes(P)   # v5.6.0 — 지도 뱃지 고정 이동(카드 회피가 위아래로 미끄러지지 않게)
    return P


def _layers(animatic: bool) -> LayerSet:
    if animatic:
        from engine.layers.animatic import ANIMATIC_LAYERS  # noqa: PLC0415

        return ANIMATIC_LAYERS
    return FULL_LAYERS


def bind_event_stages(events: list[dict], track: list[tuple[float, str, str]], main: str, map_name: Optional[str],
                      screen_name: Optional[str]) -> list[str]:
    """무대 전환 영상(v7.4.0 R9, UF-902)의 이벤트 → 렌더 무대(e["on_stage"], render_frame 이 그 무대가 렌더될 때만 그린다).
    지도 층(MAP_LAYER_ORDER — 나라·마커·경로·비행·선박·봉쇄선·컷아웃·지도 뱃지 등, 아일랜드 안 층·화면 슬롯 뱃지 제외) = 지도 무대,
    island = 화면 공간 무대. 나머지(카드·패널·사진·인용·기사·프리미티브·자막·날짜)는 무대와 무관하다.
    결정: 무대에 묶인 이벤트의 start~end 가 다른 무대 구간에 걸치면 오류(전환 dip 한가운데 ± DIP_HALF_SEC 는 암전 속이라 허용 — 그동안은 숨김).
    전환을 가로질러 숨겼다 다시 보이는 이벤트는 만들지 않는다 — 연출이 이벤트를 둘로 나눈다(P6, 조용한 드롭 금지)."""
    segs: list[tuple[float, float, str]] = []
    a, cur = -math.inf, main
    for t, _f, to in track:
        segs.append((a, t, cur))
        a, cur = t, to
    segs.append((a, math.inf, cur))
    errs: list[str] = []
    for e in events:
        if e.get("in_island"):
            continue
        if e["type"] == "island":
            own = screen_name
        elif e["type"] in MAP_LAYER_ORDER and not (e["type"] == "badge" and e.get("world") is None):
            own = map_name
        else:
            continue
        e["on_stage"] = own
        for lo, hi, name in segs:
            if name == own:
                continue
            lo2, hi2 = lo + DIP_HALF_SEC, hi - DIP_HALF_SEC   # 무한대 끝은 그대로
            if min(hi2, e["t1"]) > max(lo2, e["t0"]):
                errs.append(f"{e['type']} t={e['t0']:.2f}~{e['t1']:.2f} 가 {name} 무대 구간({max(lo, 0.0):.2f}~{hi:.2f})에 걸친다 — "
                            f"{own} 무대 이벤트는 {own} 구간 안에서만(전환 dip ±{DIP_HALF_SEC}s 허용, rules stage.switch). 전환을 넘으면 이벤트를 둘로 나눈다")
    return errs


def island_chart_events(events: list[dict]) -> list[dict]:
    """차트 아일랜드 안에서 그리는 이벤트 — 시간축 앵커(series·date 핀). `in_island` 표시(주 무대 레이어 루프가 건너뛴다)."""
    out = [e for e in events if e["type"] == "series" or (e["type"] == "marker" and e.get("date") is not None)]
    for e in out:
        e["in_island"] = True
    return out


def structure_events(events: list[dict]) -> list[dict]:
    """구성 아일랜드 안에서 그리는 이벤트 — rank 층. `in_island` 표시(주 무대 레이어 루프가 건너뛴다)."""
    out = [e for e in events if e["type"] == "rank"]
    for e in out:
        e["in_island"] = True
    return out


def structure_report(st: object) -> dict:
    """provenance structure(P5) — 이 영상이 쓴 구성 레코드·원본 지문 대조·행 순서."""
    from data.categorical import raw_checked  # noqa: PLC0415

    recs = [st.record] + ([st.prior_record] if st.prior_record is not None else [])  # type: ignore[attr-defined]
    return {"box": st.cfg.box, "rows": [r.id for r in st.rows],  # type: ignore[attr-defined]
            "records": [{"id": r.record_id, "budget_stage": r.budget_stage, "fiscal_year": r.fiscal_year, "as_of": r.as_of,
                         "source_sha1": r.source_file.sha1, "raw_checked": raw_checked(r.record_id)} for r in recs]}


def check_structure(events: list[dict], stage_name: str, struct_stage: object) -> list[str]:
    """구성 아일랜드 배선 점검(v7.4.0 D-1003 §3, P6·P10): island kind structure 는 카메라(stage: structure 숏)가 있어야,
    상자는 stage_config.structure.box 와 같아야, rank 층은 구성 아일랜드가 떠 있는 동안에만, focus row 는 무대 행 안에."""
    isl = [e for e in events if e["type"] == "island" and e.get("kind") == "structure"]
    ranks = [e for e in events if e["type"] == "rank"]
    errs: list[str] = []
    if (isl or ranks) and struct_stage is None:
        errs.append("구성 아일랜드·rank 층이 있는데 구성 무대 카메라가 없다 — direction 에 stage: structure 숏(주 무대 backdrop·studio)")
        return errs
    if struct_stage is None:
        return errs
    box = struct_stage.cfg.box  # type: ignore[attr-defined]
    errs += [f"island structure t={e['t0']:.2f} 상자 {e.get('box')!r} ≠ stage_config.structure.box {box!r}" for e in isl if e.get("box") != box]
    for e in ranks:
        if not any(i["t0"] - 0.05 <= e["t0"] and e["t1"] <= i["t1"] + 0.05 for i in isl):
            errs.append(f"rank {e['layer']} t={e['t0']:.2f}~{e['t1']:.2f} 가 구성 아일랜드 구간 밖이다 — island kind structure 안에서만 보인다")
        if e["layer"] == "focus" and e.get("row") != "total" and e.get("row") not in struct_stage.by_id:  # type: ignore[attr-defined]
            errs.append(f"rank focus row {e.get('row')!r} 가 구성 무대 행 {sorted(struct_stage.by_id)} 에 없다")  # type: ignore[attr-defined]
    if isl and not any(e["layer"] == "bars" for e in ranks):
        errs.append("구성 아일랜드에 rank bars 층이 없다 — 빈 무대(P6)")
    return errs


def check_islands(events: list[dict], stage_name: str, chart_stage: object) -> list[str]:
    """아일랜드 배선 점검(v5.1.0 D-0126): island 이벤트는 backdrop 무대에만, 차트 아일랜드는 카메라(stage: timeline 숏)가 있어야,
    같은 순간 차트 아일랜드는 하나, 시간축 앵커 이벤트는 차트 아일랜드가 떠 있는 동안에만(밖이면 조용히 안 보인다 → 오류, P6)."""
    isl = sorted((e for e in events if e["type"] == "island"), key=lambda e: e["t0"])
    errs: list[str] = []
    if isl and not screen_stage(stage_name):
        errs.append(f"island 이벤트는 화면 공간 무대(backdrop·studio)에서만 — 주 무대 {stage_name!r}")
    if any(e.get("kind") != "structure" for e in isl) and chart_stage is None and screen_stage(stage_name):
        errs.append("차트 아일랜드 카메라가 없다 — direction 에 stage: timeline 숏(아일랜드 뷰포트 카메라, D-0126 Q1)")
    errs += [f"차트 아일랜드 둘이 겹친다: t={b['t0']:.2f} < 앞 끝 {a['t1']:.2f}(같은 순간 차트 아일랜드는 하나 — 카메라 하나)"
             for a, b in zip(isl, isl[1:]) if b["t0"] < a["t1"]]
    if screen_stage(stage_name):
        errs += [f"{e['type']} t={e['t0']:.2f} 시간축 앵커(date·lane) — {stage_name} 무대에서 차트 아일랜드 안에는 series·marker 만(뱃지는 화면 슬롯)"
                 for e in events if e.get("date") is not None and e.get("lane") is not None and e["type"] not in ("series", "marker")]
        for e in events:   # v7.4.0 D-0274 §2 — 아일랜드가 발언 자리(액자 클립)에서 나뉘어도 같은 세계: 아일랜드 구간들의 범위 안이고 한 구간과는 겹쳐야
            inside = any(i["t0"] - 0.05 <= e["t0"] and e["t1"] <= i["t1"] + 0.05 for i in isl) or (
                isl and isl[0]["t0"] - 0.05 <= e["t0"] and e["t1"] <= max(i["t1"] for i in isl) + 0.05
                and any(i["t0"] < e["t1"] and e["t0"] < i["t1"] for i in isl))
            if e.get("in_island") and not inside:
                errs.append(f"{e['type']} t={e['t0']:.2f}~{e['t1']:.2f} 가 차트 아일랜드 구간 밖이다 — island 이벤트 안에서만 보인다")
    return errs


def pacing_check(total: float, tb: Timebase, shots: list[ShotStage], events: list[dict], keys: list[CamKey],
                 main_stage: str) -> dict:
    """정적 구간(v4.11.0 back_and_forth D-0118 §1, engine.pacing) — 지도가 보이는 구간(숏 무대 mercator, 전면 카드·패널 덮개 밖)의
    window_sec 창마다 change_kinds 변화 수. 결과 = {segments, static_windows, creep} — checks [static-window]·provenance pacing·카메라 creep."""
    sw = load_rules().pacing.static_window
    ss = sorted(shots, key=lambda s: s.t)
    panels = [(float(e["t0"]), float(e["t1"])) for e in events if e.get("type") == "panel"]

    def stage_at(t: float) -> str:
        return next((s.stage for s in reversed(ss) if s.t <= t), ss[0].stage if ss else main_stage)

    def covered(t: float) -> bool:
        return tb.in_fullcard(t) or any(a <= t <= b for a, b in panels)

    segs = map_segments(total, stage_at, covered)
    wins = static_windows(segs, change_times(events, [k.t for k in keys], sw.change_kinds))
    return {"window_sec": sw.window_sec, "min_changes": sw.min_changes, "segments": [list(x) for x in segs],
            "static_windows": wins, "creep": [list(r) for r in creep_ranges(wins)],
            "creep_w_ratio": sw.creep.w_ratio if sw.creep.enabled else None}


def prepare_series(R: RenderCtx, events: list[dict], cams: np.ndarray, n: int, st: object = None) -> None:  # noqa: N803
    """series 이벤트 준비(v4.3.0 D-0084 작업 4). 시간축 무대만 · 레코드 로드 실패 = 오류(P6) · 레인 kind step|line 만.
    key(이벤트 순번)·axis(레인의 첫 series 만 축 라벨)·slot(레인 안 순번 — 출처 줄 위치), 레인 값 범위, grow 앞끝(프레임별 누적 최대)."""
    from data.series import SeriesError, load_series  # noqa: PLC0415
    from engine.layers.series import band_pairs, lane_range, record_ids  # noqa: PLC0415
    from engine.style import TIMELINE  # noqa: PLC0415
    from engine.timebase import ease_out  # noqa: PLC0415

    ser = [e for e in events if e["type"] == "series"]
    R.cache["series_range"], R.cache["series_front"], R.cache["series_range2"] = {}, {}, {}
    if not ser:
        return
    st = st or R.stage   # v5.1.0 D-0126 — backdrop 주 무대면 차트 아일랜드의 시간축 무대
    if st.name != "timeline":
        raise ProjectError(f"series 이벤트는 시간축 무대(또는 차트 아일랜드) 전용 — 주 무대 {st.name!r}")
    slots: dict[str, int] = {}
    for i, e in enumerate(ser):
        try:
            for sid in record_ids(e):
                load_series(sid)
            if e["style"] in ("band", "range"):
                band_pairs(e)   # 두 레코드 날짜 일치·위 ≥ 아래(v4.4.0) — 어긋나면 렌더 전 오류(P6)
            if e["style"] == "stack":
                from engine.layers.series import stack_columns  # noqa: PLC0415

                stack_columns(e)   # v7.4.0 D-0309 — 부문 합 = 합계(공시 원값 ±sum_tol_pct), 빈 부문 날짜 = 렌더 전 오류(P6)
            if e["style"] in DETAIL_STYLES:
                from engine.layers.series import pair_extent  # noqa: PLC0415

                pair_extent(e)   # v7.4.0 D-0315 §1-3 — 두 시점 부문 값이 다 있어야(빈 값 = 렌더 전 오류, P6). diverging 기준 ≤ 0 도 오류
            if e["style"] in ("bars", "stack", "dumbbell", "diverging", "slope", "range") and load_series(e["series_id"]).frequency != "quarterly":
                raise ValueError(f"style {e['style']} 은 분기(quarterly) 레코드만")
            if (e["style"] == "projection") != (load_series(e["series_id"]).kind == "scatter"):   # v7.4.0 D-0260 §2
                raise ValueError("style projection 은 scatter 레코드(전망 점)에만, scatter 레코드는 style projection 으로만")
            kind = st.lanes[st.lane_index(e["lane"])].kind  # type: ignore[attr-defined]
        except (SeriesError, ValueError) as ex:
            raise ProjectError(f"series {e['series_id']} @ {e['lane']}: {ex}") from ex
        e["key"], e["slot"] = i, slots.get(e["lane"], 0)
        e["axis"] = e["slot"] == 0
        slots[e["lane"]] = e["slot"] + 1
    for lane in slots:
        R.cache["series_range"][lane] = lane_range(events, lane, st)   # v7.4.0 D-0263 — 무대 기간 안 데이터 맞춤
        secs = [e for e in ser if e["lane"] == lane and e.get("secondary")]
        if len(secs) > 1:   # v7.4.0 D-0309 §1-4 — 보조 축은 하나만([secondary-axis-single])
            raise ProjectError(f"레인 {lane}: 보조 축 계열 {len(secs)}개 — 하나만(D-0309)")
        if secs:
            R.cache["series_range2"][lane] = lane_range(events, lane, st, secondary=True)
    from engine.layers.series import axis_range_note, lane_source_join  # noqa: PLC0415

    for lane in slots:   # v7.4.0 D-0256 — 레인당 출처 한 줄(레코드 출처를 " · " 로, 같은 출처는 한 번)
        from engine.layers.series import lane_source_short  # noqa: PLC0415
        from engine.style import stage_surface  # noqa: PLC0415

        lane_evs = [e for e in ser if e["lane"] == lane]
        # v7.4.0 D-0266 B — 같은 매체 한 번, 전망 출처는 띠 태그(C). D-0328 — 무대 표면은 한 줄(출처 머리 + 마지막 기준 시점), 전부는 엔딩 카드
        joined = lane_source_short(lane_evs) if stage_surface() else lane_source_join(lane_evs)
        note = axis_range_note(R.cache["series_range"][lane], load_series(next(e for e in ser if e["lane"] == lane)["series_id"]).unit)
        if note:   # v7.4.0 D-0263 §2② — 0 이 아닌 곳에서 시작하는 축은 출처 줄 끝에 범위 표기
            joined = f"{joined} · {note}"
        st.lane_sources[lane] = joined   # v7.4.0 2a — skin 출처 줄은 레인 순서대로 아래 한 덩이(series.source_line_boxes)
        for e in ser:
            if e["lane"] == lane:
                e["lane_source"] = joined
                e["lane_n"] = slots[lane]   # 레인 안 series 수 — 둘 이상이면 띠 끝값 라벨을 찍지 않는다(D-0256)
        lane_ser = [x for x in ser if x["lane"] == lane]
        drawer = next((x for x in reversed(lane_ser) if x["style"] != "projection" and not x.get("secondary") and not x.get("detail")),
                      lane_ser[-1])
        for e in lane_ser:   # v7.4.0 — 축은 레인의 마지막(전망 점 제외 — 늦게 나와 그 전엔 축이 없다) series 가 그린다: 끝값 라벨이 다 놓인 뒤 → 겹치는 눈금 라벨 생략
            e["axis"] = not e.get("detail") and (e is drawer or (e["style"] in ("bars", "stack", "range") and not e.get("secondary")))   # D-0309 — 층이 차례로 켜져도 주 축은 늘(같은 범위)
    from engine.layers.series import detail_column, detail_side_ok, quarter_span  # noqa: PLC0415
    from rules import load_rules  # noqa: PLC0415

    sides = load_rules().island.column_detail.side_order
    for e in ser:   # v7.4.0 D-0318 — 열 확대 인셋 자리(예측): 생애 모든 프레임에서 열을 가리지 않는 첫 자리, 없으면 가린 프레임이 가장 적은 자리
        if not e.get("detail"):
            continue
        if not any(x["lane"] == e["lane"] and not x.get("detail") for x in ser):
            raise ProjectError(f"island column_detail @ {e['lane']}: 같은 레인에 가리킬 층(막대·쌓임·선)이 없다 — 열 확대는 레인 안 열을 가리킨다")
        qa, qb = quarter_span(st, detail_column(e)[0])
        spans = []
        for i in range(int(e["t0"] * FPS), min(n, int(e["t1"] * FPS) + 1)):
            v = View(st, cams[i])
            spans.append(((qa - v.x0) / v.w, (qb - v.x0) / v.w))
        bad = {sd: sum(not detail_side_ok(sd, fa, fb) for fa, fb in spans) for sd in sides}
        e["detail_side"] = min(sides, key=lambda sd: (bad[sd], sides.index(sd)))
        e["detail_cover_frames"] = bad[e["detail_side"]]
        if bad[e["detail_side"]] and load_rules().island.column_detail.never_cover_focus_column:
            raise ProjectError(f"island column_detail @ {e['lane']} t={e['t0']:.2f}~{e['t1']:.2f}: 어느 자리(side_order {sides})도 가리키는 열을 "
                               f"가리지 않는 자리가 없다(최소 {bad[e['detail_side']]}프레임) — 카메라가 그 열을 화면 한쪽 1/3 에 두게 한다(never_cover_focus_column)")
    for e in ser:   # v7.4.0 D-0321 §2 — 같은 열 가이던스 인셋이 떠 있는 동안 열 안 라벨은 접는다(같은 수 되풀이 금지)
        if e["style"] == "range" and not e.get("detail"):
            e["labels_hidden"] = [(x["t0"], x["t1"]) for x in ser if x.get("detail") and x["style"] == "range"
                                  and x["lane"] == e["lane"] and x["series_id"] == e["series_id"]]
    dets = sorted((e for e in ser if e.get("detail")), key=lambda e: e["t0"])
    same = ("lane", "style", "series_id", "upper_id", "estimate_id", "parts", "title")
    for a_, b_ in zip(dets, dets[1:]):   # 문장마다 accent 만 옮기는 이어 붙임 — 사이 페이드·재등장 없이 한 인셋(자리도 앞 것을 잇는다)
        if abs(b_["t0"] - a_["t1"]) <= 0.05 and all(a_.get(k) == b_.get(k) for k in same):
            a_["detail_cont_out"] = b_["detail_cont_in"] = True
            b_["detail_side"] = a_["detail_side"]
    S = TIMELINE.series  # noqa: N806
    for e in ser:
        if not e["grow"]:
            continue
        i0, i1 = int(e["t0"] * FPS), min(n, int(e["t1"] * FPS) + 1)
        front = np.full(n, -np.inf)
        best = -np.inf
        for i in range(i0, i1):
            v = View(st, cams[i])
            sweep = ease_out((i / FPS - e["t0"]) / S.grow_in_sec)
            rest = st.bounds[2] - (v.x0 + v.w)   # 화면 오른쪽 끝 너머 남은 무대 — 끝에 닿으면 앞끝도 화면 끝(= 전부 드러남)
            ph = S.playhead + (1 - S.playhead) * min(1.0, max(0.0, 1 - rest / (v.w * (1 - S.playhead))))
            best = max(best, v.x0 + v.w * ph * sweep)
            front[i] = best
        front[i1:] = best
        R.cache["series_front"][e["key"]] = front
    pins_on_series(events, st, R.cache["series_range"], R.cache["series_range2"])
    from engine.layers.series import axis_unit  # noqa: PLC0415

    st.axes = {e["lane"]: (R.cache["series_range"][e["lane"]], axis_unit(e)) for e in reversed(ser)   # v7.4.0 D-0339(UF-155) — 레인의 첫 주 축 계열
               if not e.get("detail") and not e.get("secondary") and e["lane"] in R.cache["series_range"]}


def series_value_at(evs: list[dict], d: date) -> float:
    """그 날짜의 레인 값(v7.4.0 D-0274 §1① — 핀을 선 위 점으로). 계단·선(전망 점 제외)이 있으면 그 계열의 그 달 값(그 날짜 이전 마지막 값),
    띠만 있으면 띠 가운데. 날짜가 자료 밖이면 오류(점을 지어내지 않는다, P6)."""
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import band_pairs  # noqa: PLC0415

    line = next((e for e in evs if e["style"] not in ("band", "projection")), None)
    if line is not None:
        vals = [(dd, v) for dd, v in load_series(line["series_id"]).values if dd <= d]
        if vals:
            return vals[-1][1]
    band = next((e for e in evs if e["style"] == "band"), None)
    if band is not None:
        pr = [(dd, lo, hi) for dd, lo, hi in band_pairs(band) if dd <= d]
        if pr:
            return (pr[-1][1] + pr[-1][2]) / 2
    raise ProjectError(f"핀 날짜 {d} 에 레인 값이 없다 — 계열 자료 시작 전(핀은 선 위 점, D-0274)")


def pins_on_series(events: list[dict], st: object, ranges: dict[str, tuple[float, float]],
                   ranges2: dict[str, tuple[float, float]] | None = None) -> None:
    """사건 핀(date 앵커 marker)을 값 레인 위의 점으로(v7.4.0 back_and_forth D-0274 §1①, UF-142 "두 개를 그냥 합쳐서 세로축을 늘리란 말이야").
    월드 y = 그 날짜 계열 값(series.value_y). 계열 없는 레인의 핀은 오류 — 사건 레인(pins)은 없다."""
    from data.series import load_series  # noqa: PLC0415
    from engine.layers.series import value_y  # noqa: PLC0415

    ranges2 = ranges2 or {}
    by_lane: dict[str, list[dict]] = {}
    for e in events:
        if e["type"] == "series":
            by_lane.setdefault(e["lane"], []).append(e)
    for e in events:
        if e["type"] != "marker" or e.get("date") is None or e.get("lane") is None:
            continue
        if e["lane"] not in by_lane:
            raise ProjectError(f"marker {e.get('label')!r} @ {e['date']}: 레인 {e['lane']!r} 에 계열이 없다 — 핀은 값 레인 위 점(D-0274)")
        d = date.fromisoformat(str(e["date"]))
        sec = [x for x in by_lane[e["lane"]] if x.get("secondary")]   # v7.4.0 D-0309 — 보조 축 선이 있으면 핀은 그 선 위(발표일 주가)
        evs = sec or [x for x in by_lane[e["lane"]] if x["style"] not in ("bars", "stack", "dumbbell", "diverging", "range")] or by_lane[e["lane"]]
        rng = ranges2[e["lane"]] if sec else ranges[e["lane"]]
        e["pin_value"] = series_value_at(evs, d)
        e["pin_unit"] = load_series(by_lane[e["lane"]][0]["series_id"]).unit   # 렌더 시 플롯 경계(축 값 라벨 열) 계산용
        e["world"] = (st.x_of(e["date"]), value_y(st, e["lane"], rng, e["pin_value"]))  # type: ignore[attr-defined]


def head_tops(R: RenderCtx, events: list[dict]) -> list[dict]:  # noqa: N803
    """인물 뱃지 이벤트에 초상 실측 `head_top` 을 붙이고(제자리) 초상별 기록을 돌려준다(D-0112 A). 초상이 없으면 붙이지 않는다
    (preflight 가 자산 오류로 알린다 — badge_box 는 상한 reserve_top_factor)."""
    import hashlib  # noqa: PLC0415

    from engine.assets import AssetError  # noqa: PLC0415

    out: dict[str, dict] = {}
    for e in events:
        if e["type"] != "badge" or e["kind"] != "person":
            continue
        key = f"portrait:{e['pid']}"
        try:
            R.assets.load_image(key)
        except AssetError:
            continue
        e["head_top"] = portrait_head_top(R.assets.img[key])
        if e["pid"] not in out:
            p = R.assets.root / "assets" / "portraits" / f"{e['pid']}.png"
            out[e["pid"]] = {"pid": e["pid"], "head_top": e["head_top"], "md5": hashlib.md5(p.read_bytes()).hexdigest()}
    return list(out.values())


def lint_events(events: list[dict]) -> list[str]:
    """연출 경고 — 관계선 과다(08 §3 규칙 6) 등. 분할 제안은 `engine.panels.relation.split_suggestion`(실행 안 함, P8).
    미디어 배치(예약 영역)·밀도(14 §10.1) 경고는 load_project 가 engine.media_plan 으로 덧붙인다."""
    out: list[str] = []
    for e in events:
        if e["type"] == "panel" and e["kind"] == "relation":
            out += relation.lint(e)
        if e["type"] == "panel" and e["kind"] == "timeline":
            out += timeline.lint(e)
        if e["type"] == "panel" and e["kind"] == "network":
            out += network.lint(e)
    return out
