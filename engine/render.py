"""프레임 렌더 CLI (v2.1.0, render3 `render_frame, __main__`, 16 §4).

    python -m engine.render <proj> --preview auto|golden|t1,t2,…   → prev/p_TTTT.TT.png, sheet.jpg, provenance.json
    python -m engine.render <proj> --jobs N                → out/video_noaudio.mp4 (고정 격자 조각을 작업자 N 이 나눠 그림 → concat)
    --no-cache                    → 조각 캐시(out/chunks/) 없이 전부 다시 그림(v7.4.0 D-1000 S2)
    python -m engine.render <proj> --chunk-queue PLAN W   → (내부용) 조각 큐 작업자
    --res 480p|1080p|trial|final  → 출력 프로파일(v3.6.0, config engine.output). 기본 프로파일이 아니면 프리뷰는 prev_<이름>/

레이어 순서는 v3 와 같다(02 §1): 무대 배경(베이스 → 국경, engine.stage) → 지도 레이어(MAP_LAYER_ORDER) → 라벨 → 하부 암전 → 패널
→ 사진·영상 → 카드·기사 → 날짜 → 전면 카드 → 자막 → 상부 암전 → 전체 페이드. 비네트 없음(라운드 6).
마지막 줄에 StageResult JSON 을 표준 출력으로 낸다. 진행 로그는 표준 오류.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import cairo

from engine import skin
from engine.fullcards import draw_fullcards
from engine.hud import draw_date
from engine.project import Project, ProjectError, load_project
from engine.source_note import draw_source_note
from engine.projection import View
from engine.reserved import card_zones
from engine.registry import MAP_LAYER_ORDER, RegistryError
from engine.style import BACKDROP, FADE, FONT, FPS, PANEL, SKIN, output_profile
from engine.subtitles import draw_subtitle
from rules import load_rules
from engine.timebase import smooth, window
from engine.timing import stage_timer
from schemas.engine_models import StageResult

FADE_BLACK = (0.0, 0.0, 0.0)   # 영상 시작·끝 페이드 색(종전) — 디자인 시스템 무대는 rules skin.fade_rgb

REPO = Path(__file__).resolve().parent.parent


def run_kind(P: Project) -> str:  # noqa: N803
    """단계 시간 기록의 이름 칸(D-1000 S0) — animatic · catalog · final(전편, 프로파일은 args.res)."""
    return "animatic" if getattr(P, "animatic", False) else "catalog" if getattr(P, "catalog", False) else "final"


def record_check_measures(P, prov: dict) -> None:  # noqa: ANN001, N803
    """검사가 재는 값을 provenance 에 옮긴다 — provenance 는 검사 전에 만들어져 그때는 비어 있다(narration_clarity·terrain3d seam)."""
    if P.R.cache.get("narration_clarity") is not None:
        prov["narration_clarity"] = P.R.cache["narration_clarity"]
    if isinstance(prov.get("terrain3d"), dict) and P.R.cache.get("terrain3d_seam") is not None:
        prov["terrain3d"]["seam"] = P.R.cache["terrain3d_seam"]


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


QA_CONTRAST = load_rules().qa_checks


def render_frame(P: Project, i: int, thumb: "dict | None" = None) -> tuple[cairo.ImageSurface, bytearray]:  # noqa: N803
    """한 프레임. 모든 레이어는 설계 좌표(854×480)로 그리고, 장치 해상도는 여기서 한 번 건 변환(translate pad_x · scale k)이
    맡는다 — `px()` 의 전역 적용(v3.6.0 D-0067 A). k=1 이면 변환을 걸지 않는다(480p 항등)."""
    R = P.R  # noqa: N806
    if "route_label_slots" not in R.cache:   # v5.22.7 D209 — 경로 이름표 자리는 나타나는 순간 고정(검사와 같은 함수, 프로세스마다 같은 값).
        from engine.checks import route_label_slots  # noqa: PLC0415 — 그 순간 프레임의 지도 층을 먼저 그려 보므로 이 프레임 상태를 만들기 전에

        route_label_slots(P)
    sw = R.cache.get("stage_switch")
    if sw is None:
        return _render_frame(P, i, P.cams[i], None, thumb)
    from engine.direction import stage_at  # noqa: PLC0415

    name = stage_at(sw["track"], sw["main"], i / FPS)   # v7.4.0 R9(UF-902) — 이 프레임의 렌더 무대(지도 ↔ 스튜디오)
    if name == sw["main"]:
        return _render_frame(P, i, P.cams[i], name, thumb)
    st, cams = sw["alt"][name]
    main = R.stage
    R.stage = st   # 그 무대의 배경·라벨·테마를 그리는 동안만(레이어는 view.stage·R.stage 를 읽는다). 검사·provenance 는 주 무대 그대로
    try:
        return _render_frame(P, i, cams[i], name, thumb)
    finally:
        R.stage = main


def _render_frame(P: Project, i: int, cam_i: object, active: str | None,
                  thumb: "dict | None" = None) -> tuple[cairo.ImageSurface, bytearray]:  # noqa: N803
    """render_frame 본체 — cam_i = 렌더 무대(R.stage)의 이 프레임 카메라, active = 무대 전환 영상의 렌더 무대 이름(한 무대 영상 None)."""
    R = P.R  # noqa: N806
    OP = R.out  # noqa: N806
    t = i / FPS
    view = View(R.stage, cam_i, t=t)   # t = 스튜디오 무대 배경 흐름(v7.4.0) — 다른 무대는 읽지 않는다
    L = P.layers   # noqa: N806 — 전편 FULL_LAYERS · 콘티 판 ANIMATIC_LAYERS(v4.9.0 D-0108) · 카탈로그 판 CATALOG_LAYERS(D-0251), 진입 = load_project
    if L.frame_start is not None:   # 카탈로그 판 — 이 프레임에 그린 글꼴 기록 시작(D-0251)
        L.frame_start(R, t)
    R.reserved.clear()
    from engine import typography as _tyf  # noqa: PLC0415 — v5.21.2 D-0186 국소 대비 보정(지도 테마의 label_contrast_fix)
    fix = getattr(getattr(R.stage, "theme", None), "label_contrast_fix", None)
    _tyf.CONTRAST_FIX = None if fix is None else (fix, QA_CONTRAST.map_contrast_text, QA_CONTRAST.map_contrast_min_alpha)
    _tyf.CONTRAST_PENDING.clear()
    buf = bytearray(OP.width * OP.height * 4)   # 배경은 무대가 채운다(render_base — 지형 래스터를 이 버퍼에 그대로 복사)
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, OP.width, OP.height, OP.width * 4)
    ctx = cairo.Context(surf)
    if OP.k != 1:
        ctx.translate(OP.pad_x, 0)
        ctx.scale(OP.k, OP.k)
    act = [e for e in P.events if e["t0"] - 0.05 <= t <= e["t1"] + 0.05]
    panel_a = max([window(t, e["t0"], e["t1"], PANEL.fade_sec, PANEL.fade_sec) for e in act if e["type"] == "panel"] + [0])
    R.zones = card_zones(ctx, P.events, t)   # 카드 RESERVED — 지도 레이어가 먼저 그려지므로 미리(D-0033). 앞뒤 lead 포함(글자 측정만, 그리지 않음)
    capture = R.cache.get("route_label_capture") is not None   # v5.22.7 D210 — 이름표 자리 고르기의 예약 상자 붙잡기: 배경(예약 없음)은 그리지 않는다
    seg3d = None
    if R.cache.get("terrain3d_segments") and getattr(R.stage, "name", None) == "mercator":   # v7.4.0 D-0614·D-0615 — 주 무대(지도) 위 terrain3d 구간: 바탕 = 미리 렌더 3D, 지도 층 대신 구간 레이어
        from engine.layers import terrain3d as T3L  # noqa: PLC0415, N812

        seg3d = T3L.segment_at(P, i)
    seam = None   # v7.4.0 D-0619 ① — 구간 이음 창: mercator 지도를 그대로 그린 뒤 그 위로 3D 를 녹여 들이고 걷는다(컷 금지)
    if seg3d is not None and (a3 := T3L.seam_alpha(seg3d, t)) < 0.999:
        seam, seg3d = (seg3d, a3), None
    if seg3d is not None:
        if not capture:
            T3L.draw_base(ctx, seg3d, i)
        T3L.draw_labels(ctx, P, seg3d, i, t)
    elif not capture:
        R.stage.render_base(ctx, view)           # 무대 배경: 지형 래스터 + 국경(v4.1.0 D-0076 — MercatorStage = v3 순서 그대로)
    frame = getattr(R.stage, "frame", None)
    if frame is not None:   # v7.4.0 D-0257(UF-137) — 시간축 세계는 틀 안에서만(틀 밖 클립). 패널·카드·자막 등 화면 층은 틀 밖 그대로
        ctx.save()
        ctx.rectangle(*frame)
        ctx.clip()
    if getattr(R.stage, "border_glow", False) and not capture and seg3d is None:   # v5.4.0 국경선 글로우(정규 — 지도 기본, stage_config.mercator.border_glow: false 로 끔)
        from engine.layers.borders import draw_border_glow  # noqa: PLC0415

        draw_border_glow(ctx, R.stage, view, t)
    for e in P.events:   # v5.1.0 D-0123 — backdrop 배경 사진: crossfade 로 끝 뒤 crossfade_sec 까지 남는다(act 창 밖)
        if e["type"] == "backdrop" and e["t0"] <= t <= e["t1"] + BACKDROP.crossfade_sec and not capture:
            L.resolve(e).render(ctx, R, view, t, e)
    R.cache["route_labels_pending"] = []   # v5.21.11 D-0191 §1-3 — 경로 라벨은 마커·뱃지가 자리를 잡은 뒤 그린다(flush_route_labels)
    for typ in (MAP_LAYER_ORDER if seg3d is None else ()):   # 구간 안 지도 층 이벤트는 load_project 가 이미 오류로 막는다(D-0614 ④)
        for e in act:
            if e["type"] == typ and not e.get("in_island") and e.get("on_stage", active) == active:   # v5.1.0 D-0126 — 차트 아일랜드 안 이벤트는 island 렌더러가 상자 안에 그린다. R9 — 다른 렌더 무대의 층은 숨김(전환 dip 안)
                L.resolve(e).render(ctx, R, view, t, e)
    for e in act:   # v5.2.0 겹침 카드(사용자 재구성 2026-10-01) — 지명 라벨 회피(마커·뱃지와 같은 예약 상자). 회피 장치가 없는 해역 이름은 checks cascade 가 잡는다
        if e["type"] == "cascade":
            from engine.cascade import cascade_boxes  # noqa: PLC0415

            R.reserved += cascade_boxes(t, e)
    from engine.layers.routes import flush_route_labels  # noqa: PLC0415

    flush_route_labels(ctx, R, view, act, t)   # 그린 라벨 상자는 R.reserved 로 — 배경 지명이 피한다
    if panel_a < 0.99 and seg3d is None:
        R.stage.draw_labels(ctx, view, R.reserved, 1 - panel_a, t)   # t — v7.4.0 D-0311 숏 단위 라벨 일정
    if seam is not None and seam[1] > 0.001:
        if not capture:
            T3L.draw_base(ctx, seam[0], i, seam[1])
        T3L.draw_labels(ctx, P, seam[0], i, t, seam[1])
    if frame is not None:
        ctx.restore()
    from engine import typography as _ty  # noqa: PLC0415

    _ty.flush_contrast_fix(ctx)   # v5.21.2 D-0186 §2-1 — 지도 층 완성 뒤·검사 스냅숏 전에 required 글자 국소 대비 보정
    if _ty.CONTRAST_LOG is not None:   # v5.18.0 D-0161 §4 — 지도 층 합성본(카드·패널·사진·전면 카드 전) — 대비는 이 위에서 잰다
        surf.flush()
        R.cache["map_snapshot"] = (bytes(buf), OP.width, OP.height)
    for e in act:
        if e["type"] == "dip" and e.get("under"):
            L.resolve(e).render(ctx, R, t, e)
    for e in act:   # v5.2.0 겹침 카드(시안) — 지도 위·패널 덮개 아래(패널이 뜨면 덮인다)
        if e["type"] == "cascade":
            L.resolve(e).render(ctx, R, t, e)
    for e in act:
        if e["type"] == "panel":
            L.resolve(e).render(ctx, R, t, e)
    for e in act:
        if e["type"] == "badge" and e.get("over_panel"):   # v4.8.0 D-0104 D2(c) — 패널 위 인물 뱃지(화면 고정)
            L.over_panel(ctx, R, t, e)
    for e in act:
        if e["type"] in ("photo", "clip"):
            L.resolve(e).render(ctx, R, t, e)
    for e in act:
        if e["type"] == "post":
            L.resolve(e).render(ctx, R, t, e)
        elif e["type"] == "primitive":            # v4.2.0 D-0081 — 무대 무관 오버레이(카드 층), 20 §4.2 draw(ctx, view, t, e, style)
            L.resolve(e).render(ctx, R, view, t, e)
    for e in act:   # v5.4.0 인물 발언 인용(정규) — 지도·카드 위 덮개 + 가운데 초상·인용문, 기사·날짜·자막 아래
        if e["type"] == "quote":
            L.resolve(e).render(ctx, R, t, e)
    for e in act:   # v5.1.0 D-0121 §C — 기사 프레스 v2: 화면 전체(프레스 사진·블러 무대 + 덮개) — 카드 층 위, 날짜·자막 아래
        if e["type"] == "article":
            L.resolve(e).render(ctx, R, t, e)
    dip_below = skin.active()   # v7.4.0 UF-911(D927) — 디자인 시스템 무대의 dip(무대 전환 등)은 날짜·자막 아래에 칠한다(자막이 전환마다 꺼졌다 켜지지 않게)
    if dip_below:
        for e in act:
            if e["type"] == "dip" and not e.get("under"):
                L.resolve(e).render(ctx, R, t, e)
    draw_date(ctx, R, t)
    draw_fullcards(ctx, R, t, thumb)   # thumb — v7.4.0 D-0320·C13 썸네일(engine.thumbnail)만
    draw_subtitle(ctx, R, t)
    draw_source_note(ctx, R, t, R.cache.get("source_notes") or {})   # v5.6.0 — 참조 출처(위키백과 등) 아주 작게 왼쪽 아래
    if not dip_below:
        for e in act:
            if e["type"] == "dip" and not e.get("under"):
                L.resolve(e).render(ctx, R, t, e)
    total = P.plan.total
    fa = 1 - min(smooth(t / FADE.in_sec), smooth((total - t) / FADE.out_sec))
    if fa > 0.001:   # v7.4.0 C0.0·UF-906(D919) — 디자인 시스템 무대는 검정이 아니라 밝은 판에서 열리고 밝은 판으로 닫힌다(rules skin.fade_rgb)
        ctx.set_source_rgba(*(SKIN.fade_rgb if skin.active() else FADE_BLACK), fa)
        ctx.paint()
    if L.overlay is not None:   # 콘티 판 표식 띠(D-0108)·카탈로그 판 라벨(D-0251) — 페이드 뒤 맨 위
        L.overlay(ctx, R, t)
    surf.flush()
    return surf, buf



def glyph_sweep(P) -> list[tuple[str, str, str, str]]:  # noqa: ANN001, N803
    """v7.4.0 D-0250(UF-131 "특수문자 에러") — 문자열에 프로젝트 글꼴 중 하나라도 없는 글자가 있는 이벤트를, 그 이벤트가 떠 있는 시각에 한 번씩
    그려(파일 저장 없음) 실제 그린 글꼴(대체 사슬 반영) 기준 없는 글자를 모은다. 프리뷰 표본 시각에 걸리지 않은 카드도 잡는다."""
    from engine import typography  # noqa: PLC0415
    from engine.checks import event_strings  # noqa: PLC0415 — v7.4.0 RENDER-AP-033: 레지스트리 문자열(기사 헤드라인·번역 줄·캡션)까지

    common = frozenset.intersection(*(typography.font_cmap(k) for k in FONT))
    ts: list[tuple[float, str]] = []
    for e in P.events:
        if "t0" not in e or "t1" not in e:
            continue
        if any(not ch.isspace() and ord(ch) not in common for s in event_strings(P, e) for ch in s):
            ts.append((min(e["t1"] - 0.05, e["t0"] + max(0.6, (e["t1"] - e["t0"]) * 0.5)), e.get("type", "")))
    out: list[tuple[str, str, str, str]] = []
    for t, typ in sorted(set(ts)):
        typography.GLYPH_MISS = []
        try:
            render_frame(P, min(P.n_frames - 1, max(0, int(t * FPS))))
        except Exception:  # noqa: BLE001 — 그리기 오류는 다른 검사(offscreen·endcard)가 잡는다. 여기서는 글리프만
            pass
        finally:
            got, typography.GLYPH_MISS = typography.GLYPH_MISS, None
        out += [(f"sweep {typ} t={t:.2f}", name, ch, txt) for name, ch, txt in got]
    return out

def final_glyph_gate(P: Project) -> list[str]:  # noqa: N803
    """전편 렌더 전 글리프 관문(v7.4.0 감독 D623, RENDER-AP-033) — 화면에 그릴 문자열(이벤트 + 레지스트리 헤드라인·번역 줄·캡션 + 원고·카드)의
    글자가 실제로 그리는 글꼴에 있는지. glyph_sweep(그 이벤트 시각을 그려 실제 글꼴 대조) + check_glyphs(모든 글꼴 합집합). 하나라도 = 렌더 안 함."""
    from engine.checks import check_glyphs  # noqa: PLC0415

    return [f"[glyphs] {where} — 글꼴 {name} 에 {ch!r} U+{ord(ch):04X} 없음: {txt!r}" for where, name, ch, txt in glyph_sweep(P)] + check_glyphs(P)


def auto_preview_times(P: Project) -> list[float]:  # noqa: N803
    """장면마다 30%·70% 지점 + 타이틀·엔딩 카드 가운데."""
    tb = P.R.tb
    ts = []
    for sc in tb.scenes:
        a, b = tb.SC(sc), tb.SC_END(sc)
        ts += [round(a + (b - a) * 0.3, 2), round(a + (b - a) * 0.7, 2)]
    for c in P.plan.cards:
        ts.append(round((c.t0 + c.t1) / 2, 2))
    # v3.3.0 F6 — 본편(문장을 읽는 중, 전면 카드 밖) 컷이 rules preview.min_body_cuts 보다 적으면 문장 가운데 시각을 고르게 보탠다
    need = load_rules().preview.min_body_cuts

    def body(t: float) -> bool:
        return not tb.in_fullcard(t) and any(s.t0 <= t <= s.t1 for s in tb.sent.values())

    have = sum(body(t) for t in ts)
    if have < need:
        mids = sorted({round(s.t0 + (s.t1 - s.t0) * f, 2) for s in tb.sent.values() for f in (0.25, 0.5, 0.75)})
        mids = [m for m in mids if m not in ts and body(m)]
        k = min(need - have, len(mids))
        ts += [mids[round(i * (len(mids) - 1) / max(1, k - 1))] for i in range(k)] if k > 1 else mids[:k]
    return sorted(set(ts))


PREVIEW_STAGES = {"plan": True, "geo": True, "preview": True, "render": False, "mix": False, "mux": False,
                  "ai_direction": False, "visual_qa": False}   # 돌지 않은 단계는 false 로 명시(D-0041 §1, 15 P5)


def preview_times(P: Project, spec: str) -> list[tuple[str, float]]:  # noqa: N803
    """`auto` · `golden`(골든 25 앵커, D-0041) · 쉼표로 구분한 초 → [(라벨, 시각)]."""
    if spec == "auto":
        return [(f"t={t:.2f}", t) for t in auto_preview_times(P)]
    if spec == "golden":
        from engine.golden import golden_times  # noqa: PLC0415

        return golden_times(P.plan.model_dump())
    return [(f"t={float(x):.2f}", float(x)) for x in spec.split(",")]


def preview(P: Project, times: list[float], labels: list[str] | None = None) -> list[str]:  # noqa: N803
    """prev/p_TTTT.TT.png + prev/sheet.jpg + prev/provenance.json (16 §4, D-0041)."""
    import json  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    from engine.checks import frames_info, run_checks  # noqa: PLC0415
    from engine.mux import project_provenance  # noqa: PLC0415
    from engine.sheet import COLS, grid  # noqa: PLC0415

    out = prev_dir(P)
    out.mkdir(exist_ok=True)
    for old in out.glob("p_*.png"):   # 이전 프리뷰 컷이 섞이지 않게
        old.unlink()
    from engine import typography  # noqa: PLC0415

    paths = []
    drawn: list[tuple[str, float, str | None, str]] = []   # glyph_size(D-0069) — 컷마다 그린 글자
    miss: list[tuple[str, str, str, str]] = []   # v4.4.0 — 그린 글꼴에 없는 글자(checks glyphs)
    from engine.fullcards import EndCardOverflowError  # noqa: PLC0415

    kept: list[tuple[float, str]] = []
    from engine.timing import now_utc, summarize  # noqa: PLC0415

    since = now_utc()
    with stage_timer(P.root, "render.preview.frames", res=P.R.out.name, n=len(times)):
        for tt, lab in zip(times, labels or [f"t={t:.2f}" for t in times]):
            typography.GLYPH_LOG, typography.GLYPH_MISS, typography.DISP_LATIN = [], [], []
            typography.CONTRAST_LOG = [] if P.R.cache.get("map_theme") is not None else None   # v5.18.0 D-0161 §4 — 지도 무대만
            try:
                s, _ = render_frame(P, min(P.n_frames - 1, int(tt * FPS)))
            except EndCardOverflowError as e:
                # 엔딩 카드 크레딧 넘침(D-0098) — 이 컷은 그리지 않고 checks offscreen [endcard-overflow] hard 로 연출 루프에 돌려준다.
                # 전편 렌더(render_chunk)는 같은 오류로 멈춘다(조용한 넘침 금지, 15 P6)
                log(f"preview {lab}: {e}")
                continue
            finally:
                glog, typography.GLYPH_LOG = typography.GLYPH_LOG, None
                gmiss, typography.GLYPH_MISS = typography.GLYPH_MISS, None
                dlat, typography.DISP_LATIN = typography.DISP_LATIN, None
                clog, typography.CONTRAST_LOG = typography.CONTRAST_LOG, None
            drawn += [(lab, size, role, txt) for size, role, txt in glog]
            if clog:   # v5.18.0 D-0161 §4 — 이 컷의 실제 프레임에서 지도 위 글자·선 대비
                from engine.checks import measure_contrast  # noqa: PLC0415

                P.R.cache.setdefault("map_contrast", []).extend((lab, m) for m in measure_contrast(P.R.cache.pop("map_snapshot"), clog))
            miss += [(lab, name, ch, txt) for name, ch, txt in gmiss]
            P.R.cache.setdefault("disp_latin", []).extend((lab, x) for x in dlat or [])   # v7.4.0 D-0229 §2.4 — checks unit_glyph_font
            p = out / f"p_{tt:07.2f}.png"
            s.write_to_png(str(p))
            paths.append(str(p))
            kept.append((tt, lab))
    times, names = [t for t, _ in kept], [n for _, n in kept]
    with stage_timer(P.root, "render.preview.sheet", n=len(paths)):
        grid([(Image.open(p), f"{i + 1:02d} {n}" + ("" if n.startswith("t=") else f"  t={t:.2f}"))
              for i, (p, n, t) in enumerate(zip(paths, names, times))],
             COLS, out / "sheet.jpg")
    prov = project_provenance(P, PREVIEW_STAGES)
    from engine.provenance import direction_sha1  # noqa: PLC0415

    prov["preview"] = {"frames": len(paths), "times": [round(t, 3) for t in times], "dir": out.name,
                       "direction_sha1": direction_sha1(P.root)}   # v5.22.5 D208 — mux 가 전편 연출과 대조
    with stage_timer(P.root, "render.preview.checks", res=P.R.out.name):
        miss += glyph_sweep(P)   # v7.4.0 D-0250(UF-131) — 프리뷰 표본 밖 문자열도 실제 그리는 글꼴 기준
        P.R.cache["glyph_miss"] = miss
        checks = run_checks(P, times, prov, drawn, names)   # 17 §3 결정적 사전 검사(D-0047 작업 6)
    from engine.checks import contrast_summary  # noqa: PLC0415

    cs = contrast_summary(P)
    if cs is not None:   # v5.18.0 D-0161 §4 — 지도 대비 측정표(종류별 최저 5개), 측정이 있을 때만(P5)
        prov["map_contrast"] = cs
    prov["checks"] = {"hard": checks["hard"], "warnings": checks["warnings"], "passed": checks["passed"]}
    record_check_measures(P, prov)   # v7.4.0 — 검사가 잰 값(명료도·이음 MAD)은 검사 뒤에 생긴다(P5, R-0335)
    from engine.provenance import feedback_guards  # noqa: PLC0415

    prov["user_feedback_guards"] = feedback_guards(checks)   # v5.22.0 D-0200 — 돈 사용자 의견 장치와 결과(P5)
    tsum = summarize(P.root, since)
    if tsum is not None:   # D-1000 S0 — 이번 실행의 단계별 시간(돈 단계만, P5)
        prov["timings"] = tsum
    (out / "provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "frames.json").write_text(json.dumps(frames_info(P, times, names), ensure_ascii=False, indent=1), encoding="utf-8")
    return paths


def prev_dir(P: Project) -> Path:  # noqa: N803
    """프리뷰 폴더 — 기본 프로파일은 prev/(검수 루프·게이트가 읽는 자리), 그 밖은 prev_<프로파일>/(480p 결과를 덮지 않는다).
    콘티 판은 prev_animatic/(v4.9.0 D-0108 — 게이트가 읽는 prev/ 를 덮지 않는다), 카탈로그 판은 prev_catalog/(D-0251)."""
    if getattr(P, "animatic", False):
        return P.root / "prev_animatic"
    if getattr(P, "catalog", False):
        return P.root / "prev_catalog"
    return P.root / ("prev" if P.R.out == output_profile() else f"prev_{P.R.out.name}")


def sample_drawn(P: Project, times: list[float], labels: list[str]) -> list[tuple[str, float, str | None, str]]:  # noqa: N803
    """표본 시각 프레임을 그려(저장 없이) 컷마다 그린 글자를 모은다 — 프리뷰가 run_checks 에 넘기는 drawn 과 같은 모양.
    v7.4.0 — 카탈로그 판은 전편 검사를 돌면서 drawn 을 빈 목록으로 넘겨, series 영상은 [source-missing] 이 늘 실패하고
    [glyph_size] 는 빈 채로 통과했다(showcase_econ 에서 드러남)."""
    from engine import typography  # noqa: PLC0415

    drawn: list[tuple[str, float, str | None, str]] = []
    for tt, lab in zip(times, labels):
        typography.GLYPH_LOG = []
        try:
            render_frame(P, min(P.n_frames - 1, int(tt * FPS)))
        finally:
            glog, typography.GLYPH_LOG = typography.GLYPH_LOG, None
        drawn += [(lab, size, role, txt) for size, role, txt in glog]
    return drawn


def encoder_args(P: Project) -> list[str]:  # noqa: N803
    """조각 인코더 인자(x264) — 조각 캐시 전역 키에 들어간다(D-1000 S2)."""
    OP = P.R.out  # noqa: N806
    preset = load_rules().animatic.preset if P.animatic else load_rules().catalog.preset if P.catalog else OP.preset   # 콘티·카탈로그 판 인코딩만
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(OP.crf), "-pix_fmt", "yuv420p", "-g", "48"]


def render_chunk(P: Project, st: int, en: int, out: Path, probe: list[int] | None = None) -> str | None:  # noqa: N803
    """프레임 [st, en) → out(mp4) + 대비 보정 기록(+ 카탈로그 표본). probe = 조각 캐시 탐침 프레임(D-1000 S2) — 그리는 김에 그 프레임 바이트로
    서명(sha1)을 떠서 돌려준다(추가 렌더 없음)."""
    OP = P.R.out  # noqa: N806
    from engine import typography as _tyc  # noqa: PLC0415

    _tyc.CONTRAST_FIXED.clear()   # 조각마다 자기 기록만(작업자 하나가 여러 조각을 그린다 — 캐시된 기록에 다른 조각 값이 섞이지 않게)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{OP.width}x{OP.height}",
                           "-r", str(FPS), "-i", "-", *encoder_args(P), str(out)], stdin=subprocess.PIPE)
    assert ff.stdin is not None
    t0 = time.time()
    every = round(load_rules().catalog.sample_every_sec * FPS)
    rows: list[dict] = []
    want = set(probe or ())
    sig = hashlib.sha1()
    for i in range(st, en):
        _, b = render_frame(P, i)
        if i in want:
            sig.update(hashlib.sha1(b).digest())
        if P.catalog and i % every == 0:   # v7.4.0 D-0251 — 요소 표 표본(라벨과 같은 값)
            rows.append(P.R.cache["catalog"]["last"])
        ff.stdin.write(b)
        if (i - st) % 480 == 0:
            log(f"frame {i}/{en} {time.time() - t0:.0f}s")
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg 실패: {out}")
    contrast_fix_path(out).write_text(json.dumps(_tyc.CONTRAST_FIXED, ensure_ascii=False), encoding="utf-8")
    if P.catalog:
        out.with_suffix(".catalog.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return sig.hexdigest() if probe is not None else None


def contrast_fix_path(part: Path) -> Path:
    return part.with_suffix(".contrast_fix.json")


def merge_contrast_fix(parts: list[Path]) -> dict[str, float]:
    """청크별 보정 기록 → 이름마다 최저 대비. 청크 기록이 없으면 오류(조용히 빈 기록으로 넘기지 않는다, P6)."""
    out: dict[str, float] = {}
    for p in parts:
        f = contrast_fix_path(p)
        if not f.exists():
            raise RuntimeError(f"청크 국소 대비 보정 기록 없음: {f}")
        for k, v in json.loads(f.read_text(encoding="utf-8")).items():
            out[k] = min(v, out.get(k, v))
    return dict(sorted(out.items()))


def mem_available_mb() -> int | None:
    try:
        for ln in Path("/proc/meminfo").read_text().splitlines():
            if ln.startswith("MemAvailable:"):
                return int(ln.split()[1]) // 1024
    except OSError:
        return None
    return None


def clip_mem_mb(P: Project) -> int:  # noqa: N803
    """이 영상이 여는 클립 npy 크기 합(MB, v7.4.0 R-0281) — 로드된 클립(load_project 가 이벤트의 클립을 연다)의 바이트 합."""
    return sum(int(a.nbytes) for a in P.R.assets.clips.values()) // (1 << 20)


def plan_jobs(requested: int | None, out: "object", cpu: int | None = None, mem_mb: int | None = None,
              clip_mb: int = 0) -> tuple[int, str]:
    """청크 병렬 수(v3.6.0 D-0066 작업 6) — 요청(CLI --jobs) → config engine.render.jobs → os.cpu_count() 순,
    그 뒤 사용 가능 메모리 ÷ (프로파일 mem_per_job_mb + 그 영상 클립 npy 합)으로 줄인다(최소 1). (수, 사유).
    클립 합(v7.4.0 R-0281): 청크 프로세스마다 클립 npy 를 mmap 으로 연다 — 페이지가 공유되더라도 청크가 클립 구간을
    읽는 동안 상주하므로 보수적으로 작업 하나에 더한다(720p 액자 클립 15초 하나 300 MB대)."""
    from orchestrator.config import load_config  # noqa: PLC0415

    cfg = load_config().engine.render.jobs
    j, why = (requested, "--jobs") if requested is not None else (cfg, "config") if cfg is not None else (cpu or os.cpu_count() or 1, "cpu")
    mem = mem_available_mb() if mem_mb is None else mem_mb
    per = out.mem_per_job_mb + clip_mb  # type: ignore[attr-defined]
    if mem is not None and j * per > mem:
        j, why = max(1, mem // per), f"{why}→mem({mem}MB/{per}MB" + (f", 클립 {clip_mb}MB" if clip_mb else "") + ")"
    return j, why


def render_full(P: Project, jobs: int, no_cache: bool = False) -> Path:  # noqa: N803
    """전편 → out/video_noaudio.mp4 + render.json. 콘티 판(P.animatic) → out/animatic_noaudio.mp4 + animatic_render.json
    (목록 이름도 animatic_ 접두 — 전편 산출물을 덮지 않는다, D-0108). 콘티 판 mp4 에는 표식 메타데이터(rules animatic.mp4_comment).
    v7.4.0 D-1000 S2 — 조각 = 고정 격자(config engine.render.chunk_sec), jobs = 작업자 수. 키가 같은 조각은 out/chunks/<판>/ 에서
    재사용(no_cache = 전부 다시 그림). render.json chunks[] 에 조각마다 reused|rendered·시간."""
    import shutil  # noqa: PLC0415

    from engine import chunk_cache as cc  # noqa: PLC0415

    outdir = P.root / "out"
    outdir.mkdir(exist_ok=True)
    pre = "animatic_" if P.animatic else "catalog_" if P.catalog else ""
    flag = ["--animatic"] if P.animatic else ["--catalog"] if P.catalog else ["--res", P.R.out.name]
    kind = run_kind(P)
    t0 = time.time()
    cdir = outdir / "chunks" / (kind if kind != "final" else f"final_{P.R.out.name}")
    qdir = outdir / f"{pre}queue"
    shutil.rmtree(qdir, ignore_errors=True)
    qdir.mkdir(parents=True)
    cdir.mkdir(parents=True, exist_ok=True)
    grid = cc.grid_ranges(P.n_frames, cc.chunk_frames(FPS))
    workers = max(1, min(jobs, len(grid)))
    with stage_timer(P.root, f"render.{kind}.frames", res=P.R.out.name, jobs=workers, frames=P.n_frames, chunks=len(grid),
                     no_cache=no_cache) as tm:
        plan = {"qdir": str(qdir), "cdir": str(cdir), "workers": workers, "no_cache": no_cache,
                "gkey": cc.global_key(P, kind, encoder_args(P)),
                "sidecars": [".contrast_fix.json", *([".catalog.json"] if P.catalog else [])],
                "chunks": [{"idx": k, "s": s, "e": e} for k, (s, e) in enumerate(grid)]}
        plan_path = qdir / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        procs = []
        for w in range(workers):
            logf = open(outdir / f"{pre}worker{w:02d}.log", "w", encoding="utf-8")
            procs.append((subprocess.Popen([sys.executable, "-m", "engine.render", str(P.root), *flag,
                                            "--chunk-queue", str(plan_path), str(w)],
                                           cwd=REPO, stdout=logf, stderr=subprocess.STDOUT), logf))
        fails = []
        for w, (p, logf) in enumerate(procs):
            if p.wait() != 0:
                fails.append(w)
            logf.close()
        if fails:
            raise RuntimeError(f"렌더 작업자 실패: {fails} (out/{pre}workerNN.log)")
        done = []
        for k in range(len(grid)):
            f = qdir / f"{k:04d}.json"
            if not f.exists():   # 조용히 빠진 조각 없이(P6)
                raise RuntimeError(f"렌더 조각 {k} 결과 없음 ({qdir})")
            done.append(json.loads(f.read_text(encoding="utf-8")))
        tm["reused"] = sum(d["status"] == "reused" for d in done)
        tm["probe_sec"] = round(sum(d["probe_sec"] for d in done), 3)
    parts = [Path(d["path"]) for d in done]
    lst = outdir / f"{pre}parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    final = outdir / f"{pre or 'video_'}noaudio.mp4"
    tag = load_rules().animatic.mp4_comment if P.animatic else load_rules().catalog.mp4_comment if P.catalog else None
    meta = ["-metadata", f"comment={tag}"] if tag else []
    with stage_timer(P.root, f"render.{kind}.encode", step="concat", parts=len(parts)):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", *meta, str(final)],
                       check=True)
    n_reused = sum(d["status"] == "reused" for d in done)
    log(f"render: {P.n_frames} frames, {len(parts)} chunks (reused {n_reused}), {workers} workers, {time.time() - t0:.0f}s")
    # mux 가 provenance render.resolution 에 옮겨 적는다(영상을 만든 프로파일 = 이 파일, 15 P5)
    import resource  # noqa: PLC0415

    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024   # 가장 큰 작업자 프로세스(또는 그 ffmpeg) 피크, MB
    (outdir / f"{pre}render.json").write_text(json.dumps({"schema_version": 1, "resolution": P.R.out.record(), "jobs": workers,
                                                    "frames": P.n_frames, "sec": round(time.time() - t0, 1),
                                                    "peak_child_rss_mb": peak,
                                                    "chunk_sec": cc.render_cfg().chunk_sec, "no_cache": no_cache,
                                                    "chunks": [{k: d[k] for k in ("idx", "s", "e", "status", "key", "sec", "probe_sec",
                                                                                  "probe_frames", "worker", "path")} for d in done],
                                                    "reused": n_reused, "rendered": len(done) - n_reused,
                                                    "map_contrast_fix": {k: round(v, 2) for k, v in merge_contrast_fix(parts).items()}},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    return final


ANIMATIC_STAGES = {"plan": True, "geo": False, "preview": False, "render": False, "mix": True, "mux": False,
                   "ai_direction": False, "visual_qa": False}   # 콘티 판 — 전편 render·deliver 는 돌지 않았다(render.json 을 읽지 않게, P5)


def render_animatic(P: Project, jobs: int, no_cache: bool = False) -> tuple[Path, dict]:  # noqa: N803
    """콘티 판(v4.9.0 back_and_forth D-0108) → out/animatic.mp4 + animatic_checks.json + animatic_provenance.json.
    ① 음성·음악 = 기존 out/mix.f32 그대로(없으면 오류 — audio.mix 먼저) ② checks 콘티 프로파일(hard 면 렌더 전 실패, 프리뷰와 같은 게이트)
    ③ 조각 렌더(자리표시·막지도, 480p·fps 24) ④ 2패스 loudnorm + AAC → animatic.mp4(표식 메타데이터) ⑤ provenance animatic: true."""
    from engine.checks import run_checks  # noqa: PLC0415
    from engine.mux import project_provenance  # noqa: PLC0415

    AN = load_rules().animatic  # noqa: N806
    outd = P.root / "out"
    mix = outd / "mix.f32"
    if not mix.exists():
        raise ProjectError(f"out/mix.f32 없음 — 콘티 판도 음성·음악은 그대로 입힌다: `python -m audio.mix {P.root}` 먼저")
    outd.mkdir(exist_ok=True)
    t0 = time.time()
    from engine.timing import now_utc, summarize  # noqa: PLC0415

    since = now_utc()
    prov = project_provenance(P, ANIMATIC_STAGES)
    times = auto_preview_times(P)
    with stage_timer(P.root, "render.animatic.checks", res=P.R.out.name):
        P.R.cache["glyph_miss"] = glyph_sweep(P)   # v7.4.0 D-0250(UF-131) — 콘티 판도 같은 글리프 대조(C12 §3)
        checks = run_checks(P, times, prov, [], [f"t={t:.2f}" for t in times])
    (outd / "animatic_checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=1), encoding="utf-8")
    if not checks["passed"]:
        errs = [f"checks hard {i['id']}: {d}" for i in checks["items"] if i["severity"] == "hard" for d in i["details"]]
        raise ProjectError("콘티 판 checks hard 실패(렌더 전):\n" + "\n".join(errs[:50]))
    video = render_full(P, jobs, no_cache)
    t1 = time.time()
    final = outd / AN.output
    with stage_timer(P.root, "render.animatic.encode", step="loudnorm_mux") as tm:
        from engine.mux import audio_track, mux_av  # noqa: PLC0415

        track, loud = audio_track(mix, P.plan.total)   # v7.4.0 D-1000 S2-9 — 같은 mix·필터면 인코딩된 오디오 트랙 재사용
        tm["audio"] = loud["audio"]
        mux_av(video, track, P.plan.total, final, AN.mp4_comment)
    rj = json.loads((outd / "animatic_render.json").read_text(encoding="utf-8"))
    kinds: dict[str, int] = {}
    from engine.layers.animatic import PLACEHOLDERS  # noqa: PLC0415

    for e in P.events:
        if e["type"] in PLACEHOLDERS:
            kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    prov["animatic"] = True
    prov["animatic_run"] = {"output": f"out/{AN.output}", "profile": P.R.out.name, "fps": FPS, "preset": AN.preset,
                            "band": AN.band.text, "placeholders": dict(sorted(kinds.items())),
                            "map": "mercator(본 지도, D-0241)" if "mercator" in P.R.cache["stage"]["instances"] else None,
                            "voice": P.plan.voice, "checks_skipped": checks["skipped"],
                            # v5.2.0 — 어느 연출 판으로 만든 콘티 판인지(기록만 — v7.4.0 UF-914 콘티 판 단계 폐지, 게이트 ② 는 프리뷰 기록을 본다)
                            "direction_sha1": hashlib.sha1((P.root / "direction.yaml").read_bytes()).hexdigest()
                            if (P.root / "direction.yaml").exists() else None,
                            # v5.6.0 사용자 결정 2026-10-04 — 어느 원고로 만든 콘티 판인지(게이트 ① 승인 원고와 같아야 게이트 ② 통과)
                            "script_sha1": hashlib.sha1((P.root / "script.yaml").read_bytes()).hexdigest()
                            if (P.root / "script.yaml").exists() else None,
                            "sec": {"render": rj["sec"], "total": round(time.time() - t0, 1), "mux": round(time.time() - t1, 1)},
                            "jobs": rj["jobs"], "frames": rj["frames"], "loudnorm": {"passes": 2, **loud},
                            "bytes": final.stat().st_size}
    prov["checks"] = {"hard": checks["hard"], "warnings": checks["warnings"], "passed": checks["passed"], "profile": checks["profile"]}
    record_check_measures(P, prov)   # v7.4.0 — 검사가 잰 값(명료도·이음 MAD)은 검사 뒤에 생긴다(P5, R-0335)
    from engine.provenance import feedback_guards  # noqa: PLC0415

    prov["user_feedback_guards"] = feedback_guards(checks)   # v5.22.0 D-0200
    tsum = summarize(P.root, since)
    if tsum is not None:   # D-1000 S0 — 이번 실행의 단계별 시간(P5)
        prov["timings"] = tsum
    (outd / "animatic_provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=1), encoding="utf-8")
    return final, prov


CATALOG_STAGES = {"plan": True, "geo": True, "preview": False, "render": False, "mix": True, "mux": False,
                  "ai_direction": False, "visual_qa": False}   # 카탈로그 판 — 전편 render·deliver 는 돌지 않았다(P5)


def render_catalog(P: Project, jobs: int, no_cache: bool = False) -> tuple[Path, dict]:  # noqa: N803
    """카탈로그 판(v7.4.0 back_and_forth D-0251 §1.1) → out/catalog.mp4 + catalog_checks.json + catalog_provenance.json + catalog_frames.json.
    전편과 같은 checks(+ [catalog-label-overlap]) → 조각 렌더(라벨 층) → 기존 out/mix.f32 2패스 loudnorm → 표식 메타데이터.
    catalog_frames.json = 표본 시각마다 라벨과 같은 값(요소·글꼴) — tools/catalog_table.py 가 요소 표(md)를 만든다(손으로 쓰지 않는다, P12)."""
    from engine.checks import run_checks  # noqa: PLC0415
    from engine.mux import project_provenance  # noqa: PLC0415

    CT = load_rules().catalog  # noqa: N806
    outd = P.root / "out"
    mix = outd / "mix.f32"
    if not mix.exists():
        raise ProjectError(f"out/mix.f32 없음 — 카탈로그 판도 음성·음악을 입힌다: `python -m audio.mix {P.root}` 먼저")
    t0 = time.time()
    from engine.timing import now_utc, summarize  # noqa: PLC0415

    since = now_utc()
    prov = project_provenance(P, CATALOG_STAGES)
    times = auto_preview_times(P)
    labels = [f"t={t:.2f}" for t in times]
    with stage_timer(P.root, "render.catalog.checks", res=P.R.out.name):
        P.R.cache["glyph_miss"] = glyph_sweep(P)
        checks = run_checks(P, times, prov, sample_drawn(P, times, labels), labels)   # 전편 검사 = 컷에 그린 글자로(출처 줄·글자 크기)
    (outd / "catalog_checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=1), encoding="utf-8")
    if not checks["passed"]:
        errs = [f"checks hard {i['id']}: {d}" for i in checks["items"] if i["severity"] == "hard" for d in i["details"]]
        raise ProjectError("카탈로그 판 checks hard 실패(렌더 전):\n" + "\n".join(errs[:50]))
    video = render_full(P, jobs, no_cache)
    chunks = json.loads((outd / "catalog_render.json").read_text(encoding="utf-8"))["chunks"]   # 조각 순서(D-1000 S2 고정 격자·캐시)
    rows = [r for c in chunks for r in json.loads(Path(c["path"]).with_suffix(".catalog.json").read_text(encoding="utf-8"))]
    (outd / "catalog_frames.json").write_text(json.dumps({"schema_version": 1, "sample_every_sec": CT.sample_every_sec,
                                                          "frames": [{**r, "t": round(r["t"], 3)} for r in rows]},
                                                         ensure_ascii=False, indent=1), encoding="utf-8")
    t1 = time.time()
    final = outd / CT.output
    with stage_timer(P.root, "render.catalog.encode", step="loudnorm_mux") as tm:
        from engine.mux import audio_track, mux_av  # noqa: PLC0415

        track, loud = audio_track(mix, P.plan.total)   # v7.4.0 D-1000 S2-9 — 같은 mix·필터면 인코딩된 오디오 트랙 재사용
        tm["audio"] = loud["audio"]
        mux_av(video, track, P.plan.total, final, CT.mp4_comment)
    rj = json.loads((outd / "catalog_render.json").read_text(encoding="utf-8"))
    used_el = sorted({x for r in rows for x in r["elements"]})
    used_fn = sorted({x for r in rows for x in r["fonts"]}, key=list(CT.label.font_keys).index)
    prov["catalog"] = True
    prov["catalog_run"] = {"output": f"out/{CT.output}", "profile": P.R.out.name, "fps": FPS, "preset": CT.preset,
                           "frames_table": "out/catalog_frames.json", "samples": len(rows), "elements": used_el, "fonts": used_fn,
                           "voice": P.R.cache["catalog"]["voice"],
                           "truncated": [{"t": round(r["t"], 3), "names": r["truncated"]} for r in rows if r.get("truncated")],   # D-0252
                           "direction_sha1": hashlib.sha1((P.root / "direction.yaml").read_bytes()).hexdigest(),
                           "sec": {"render": rj["sec"], "total": round(time.time() - t0, 1), "mux": round(time.time() - t1, 1)},
                           "jobs": rj["jobs"], "frames": rj["frames"], "loudnorm": {"passes": 2, **loud}, "bytes": final.stat().st_size}
    prov["checks"] = {"hard": checks["hard"], "warnings": checks["warnings"], "passed": checks["passed"], "profile": checks["profile"]}
    record_check_measures(P, prov)   # v7.4.0 — 검사가 잰 값(명료도·이음 MAD)은 검사 뒤에 생긴다(P5, R-0335)
    from engine.provenance import feedback_guards  # noqa: PLC0415

    prov["user_feedback_guards"] = feedback_guards(checks)
    tsum = summarize(P.root, since)
    if tsum is not None:   # D-1000 S0
        prov["timings"] = tsum
    (outd / "catalog_provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=1), encoding="utf-8")
    return final, prov


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="engine.render")
    ap.add_argument("proj", type=Path)
    ap.add_argument("--preview", help="auto · golden(골든 25 앵커) · 쉼표로 구분한 초")
    ap.add_argument("--jobs", type=int, default=None)
    ap.add_argument("--chunk-queue", nargs=2, metavar=("PLAN", "WORKER"), help="(내부용) 조각 큐 작업자(D-1000 S2)")
    ap.add_argument("--no-cache", action="store_true", help="조각 캐시를 쓰지 않고 전부 다시 그린다(D-1000 S2)")
    ap.add_argument("--res", default=None, help="출력 프로파일(config engine.output.profiles 이름 또는 trial·final)")
    ap.add_argument("--animatic", action="store_true",
                    help="콘티 판(v4.9.0 D-0108) → out/animatic.mp4 — 막지도·자리표시·표식 띠, 480p 고정. --preview 와 함께면 prev_animatic/")
    ap.add_argument("--catalog", action="store_true",
                    help="카탈로그 판(v7.4.0 D-0251) → out/catalog.mp4 — 전편 레이어 + 왼쪽 위 요소·글꼴·음성 라벨, rules catalog.profile 고정, 배포 금지")
    args = ap.parse_args(argv)
    stage = "preview" if args.preview else "render"
    try:
        if (args.animatic or args.catalog) and args.res is not None:
            raise ProjectError("--animatic·--catalog 은 rules 프로파일 고정 — --res 와 함께 쓰지 않는다")
        res = args.res
        if res is None and args.preview == "golden":
            res = "trial"   # v5.5.1 — 골든 기준선(md5)은 트라이얼 프로파일로 찍혔다. 기본 해상도(720p)가 바뀌어도 골든 비교는 그대로
        P = load_project(args.proj, out=None if args.animatic or args.catalog else output_profile(res), animatic=args.animatic,  # noqa: N806
                         catalog=args.catalog)
        if (getattr(P.R, "cache", None) or {}).get("terrain3d_segments"):   # v7.4.0 D-0615 §1 — 미리 렌더 프레임·지문 대조를 렌더 전에(없거나 다르면 오류, P6)
            from engine.layers.terrain3d import load_segments  # noqa: PLC0415

            P.R.cache["terrain3d_frames"] = load_segments(P)
        if args.chunk_queue:
            from engine.chunk_cache import run_worker  # noqa: PLC0415

            run_worker(P, Path(args.chunk_queue[0]), int(args.chunk_queue[1]))
            return 0
        if args.preview:
            lt = preview_times(P, args.preview)
            arts = {f"{prev_dir(P).name}/{Path(p).name}": p for p in preview(P, [t for _, t in lt], [n for n, _ in lt])}
            pd = prev_dir(P)
            arts["sheet"] = str(pd / "sheet.jpg")
            arts["provenance"] = str(pd / "provenance.json")
            arts["checks"] = str(pd / "checks.json")
            arts["frames"] = str(pd / "frames.json")
            chk = json.loads((pd / "checks.json").read_text(encoding="utf-8"))
            if not chk["passed"]:   # hard 실패 = 이 단계 실패 — 시각 검수로 가지 않고 연출에 오류를 돌려준다(17 §3, D-0048)
                errs = [f"checks hard {i['id']}: {d}" for i in chk["items"] if i["severity"] == "hard" for d in i["details"]]
                res = StageResult(ok=False, stage=stage, artifacts=arts, warnings=P.warnings, errors=errs[:50])
                print(json.dumps(res.model_dump(), ensure_ascii=False))
                return 1
        elif args.catalog:
            jobs, why = plan_jobs(args.jobs, P.R.out, clip_mb=clip_mem_mb(P))
            log(f"jobs {jobs} ({why}) catalog")
            final, _ = render_catalog(P, jobs, args.no_cache)
            outd = P.root / "out"
            arts = {"catalog": str(final), "provenance": str(outd / "catalog_provenance.json"), "checks": str(outd / "catalog_checks.json"),
                    "frames": str(outd / "catalog_frames.json")}
        elif args.animatic:
            jobs, why = plan_jobs(args.jobs, P.R.out, clip_mb=clip_mem_mb(P))
            log(f"jobs {jobs} ({why}) animatic")
            final, _ = render_animatic(P, jobs, args.no_cache)
            outd = P.root / "out"
            arts = {"animatic": str(final), "provenance": str(outd / "animatic_provenance.json"), "checks": str(outd / "animatic_checks.json")}
        else:
            miss = final_glyph_gate(P)   # v7.4.0 감독 D623(RENDER-AP-033) — 두부 글자가 있는 전편은 그리지 않는다(우회 없음)
            if miss:
                raise ProjectError("전편 렌더 전 글리프 관문 실패:\n" + "\n".join(miss[:30]))
            jobs, why = plan_jobs(args.jobs, P.R.out, clip_mb=clip_mem_mb(P))
            log(f"jobs {jobs} ({why})")
            arts = {"video_noaudio": str(render_full(P, jobs, args.no_cache))}
        res = StageResult(ok=True, stage=stage, artifacts=arts, warnings=P.warnings)
    except (ProjectError, RegistryError, RuntimeError, OSError, ValueError) as ex:
        res = StageResult(ok=False, stage=stage, errors=[str(ex)])
    print(json.dumps(res.model_dump(), ensure_ascii=False))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
