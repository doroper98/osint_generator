"""원형 뱃지 — 인물·국기·휘장 (v2.1.0, render3 `flag_wave, badge_at, draw_badge`).

이미지 키: 인물 `portrait:<pid>`, 국기 `flag43:<cc>`·`flag11:<cc>`, 휘장 `emblem:<id>` (engine/assets.py).

v4.8.0 back_and_forth D-0101 §1(사용자 결정 D89) — 인물 뱃지 적응 크기. 연출이 R 를 주지 않은 인물 뱃지는 코드가
같은 무대에서 보이는 인물 뱃지 수 n(t) 로 R 를 정한다(`assign_person_sizes`, 15 P8). 크기·이름표 글자는 `rules layout_480p.badge`.
"""

from __future__ import annotations

import math

import cairo

from engine import skin
from engine.assets import set_raster
from engine.context import RenderCtx
from engine.projection import View
from engine.style import BADGE, BADGE_BG, C, H_OUT, MOTION, SKIN, W_OUT, hexc
from engine.timebase import ease_back, ease_out, smooth, window
from engine.typography import ink_rgb, rrect, text, tw
from rules import load_rules


FW = BADGE.flag_wave
PT = BADGE.portrait
RING = BADGE.ring
CUE = BADGE.cue   # v7.4.0 UF-400·UF-401 — 재언급 맥동·숙청 X·물음표


def wave_strips(dev_w: int) -> int:
    """국기 물결 세로 띠 수 — 장치 폭 기반(v5.15.0 D-0153 §5): clamp(ceil(장치 폭 ÷ strip_px), strips_min, strips_max)."""
    return max(FW.strips_min, min(FW.strips_max, math.ceil(dev_w / FW.strip_px)))


def strip_columns(dev_w: int, n: int) -> list[tuple[int, int]]:
    """띠 i 의 장치 픽셀 열 [c0, c1) — 정수 경계라 겹침·빈 줄이 없다(합 = [0, dev_w))."""
    cs = [round(i * dev_w / n) for i in range(n + 1)]
    return [(a, b) for a, b in zip(cs, cs[1:]) if b > a]


def flag_wave(ctx: cairo.Context, R: RenderCtx, key: str, cx: float, cy: float, wdt: float, a: float,  # noqa: N803
              t: float) -> None:
    """인물 뒤 국기 물결. 띠마다 국기를 세로로 밀어(위상 t·speed + (i/n)·phase_span, 진폭 amp·폭) 장치 해상도 작업 표면에 그린 뒤
    한 번에 a 로 칠한다. 작업 표면은 국기·크기당 한 번 만들어 다시 쓴다(R.cache — 매 프레임 할당 없음). 수치 = rules badge.flag_wave."""
    k_ = R.out.k
    fs, fw, fh = R.assets.raster(key, wdt, k_)
    dw, dh = fs.get_width(), fs.get_height()
    amp = FW.amp * dw                                   # 장치 px
    pad = math.ceil(amp) + 1
    memo = R.cache.setdefault("flag_wave", {})
    off = memo.get((key, dw, dh))
    if off is None:
        off = memo[(key, dw, dh)] = cairo.ImageSurface(cairo.FORMAT_ARGB32, dw, dh + 2 * pad)
    oc = cairo.Context(off)
    oc.set_operator(cairo.OPERATOR_CLEAR)
    oc.paint()
    n = wave_strips(dw)
    for i, (c0, c1) in enumerate(strip_columns(dw, n)):
        ph = t * FW.speed + i / n * FW.phase_span
        dy = math.sin(ph) * amp
        oc.set_operator(cairo.OPERATOR_SOURCE)
        oc.set_source_surface(fs, 0, pad + dy)
        oc.rectangle(c0, 0, c1 - c0, dh + 2 * pad)
        oc.fill()
        oc.set_operator(cairo.OPERATOR_ATOP)            # 그림자는 국기 픽셀에만
        oc.set_source_rgba(0, 0, 0, FW.shade_alpha * (0.5 + 0.5 * math.sin(ph + FW.shade_phase)))
        oc.rectangle(c0, 0, c1 - c0, dh + 2 * pad)
        oc.fill()
    off.flush()
    set_raster(ctx, off, k_, cx - fw / 2, cy - fh / 2 - pad / k_)
    ctx.paint_with_alpha(a)


def resolve_kind(R: RenderCtx, e: dict) -> tuple[str, str | None]:  # noqa: N803
    """휘장 뱃지의 권리 결정 적용(D5): flag_fallback 이면 ("flag", 대체 국기). 그 밖에는 (kind, 국기)."""
    if e["kind"] == "emblem" and e.get("emblem"):   # v7.4.0 D-0608 §1-3 — 재작도 휘장(코드 벡터)은 국기 대체가 없다
        return "emblem", None
    if e["kind"] == "emblem":
        fb = R.assets.emblem_flag(e["img"])
        if fb is not None:
            return "flag", fb
    return e["kind"], e.get("flag")


def image_keys(e: dict, R: RenderCtx | None = None) -> list[str]:  # noqa: N803
    """뱃지 하나가 쓰는 이미지 키(렌더 전 자산 점검용)."""
    if e["kind"] == "emblem" and e.get("emblem"):   # 재작도 휘장 = 이미지 없음(벡터)
        return []
    if e["kind"] == "emblem" and R is not None:
        kind, fb = resolve_kind(R, e)
        if kind == "flag":
            return [f"flag11:{fb}"]
    if e["kind"] == "person":
        return [f"portrait:{e['pid']}", f"flag43:{e['flag']}"]
    if e["kind"] == "flag":
        return [f"flag11:{e['flag']}"]
    return [f"emblem:{e['img']}"]


def _target_R(n: int) -> float:  # noqa: N802
    """보이는 인물 뱃지 수 → 목표 R. n ≤ 1 = solo, 2 = group 큰 값, ≥ 3 = group 작은 값."""
    lo, hi = BADGE.R_person_group
    return BADGE.R_person_solo if n <= 1 else hi if n == 2 else lo


def _pool(e: dict) -> str:
    return "panel" if e.get("over_panel") else "stage"


PORTRAIT_W = 1.72      # v3 머리 내밀기(head_popout: true) 배치의 초상 폭 = R × 이 값. V2(원 안)는 rules badge.portrait.width
PORTRAIT_FOOT = 1.02   # 초상 아래 끝 = 중심 + R × 이 값
PORTRAIT_CLIP = 2.4    # 초상 자르기 직사각형 위 끝 = 중심 − R × 이 값


def portrait_head_top(img: "object") -> float:
    """초상(PIL RGBA)이 뱃지에서 보이는 맨 위 — 중심에서 R 단위로 위쪽 거리(v4.8.0 D-0112 A). 알파 > 20 인 첫 줄 기준,
    자르기 직사각형(2.4R)과 원(1R) 사이, 상한 rules badge.reserve_top_factor."""
    import numpy as np  # noqa: PLC0415

    w, h = img.size  # type: ignore[attr-defined]
    rows = np.where(np.asarray(img)[..., 3].max(axis=1) > 20)[0]  # type: ignore[call-overload]
    ph = PORTRAIT_W * h / w
    top = ph * (1 - (rows[0] / h if len(rows) else 0)) - PORTRAIT_FOOT
    return round(float(min(BADGE.reserve_top_factor, PORTRAIT_CLIP, max(1.0, top))), 4)


def portrait_alpha_top(R: RenderCtx, key: str) -> float:  # noqa: N803
    """초상 원본에서 알파 > portrait.alpha_thr 인 맨 윗줄 ÷ 높이(0~1). 초상마다 한 번(R.cache) — 매 프레임 다시 재지 않는다."""
    import numpy as np  # noqa: PLC0415

    memo = R.cache.setdefault("portrait_alpha_top", {})
    if key not in memo:
        R.assets.load_image(key)
        img = R.assets.img[key]
        rows = np.where(np.asarray(img.convert("RGBA"))[..., 3].max(axis=1) > PT.alpha_thr)[0]
        memo[key] = float(rows[0]) / img.height if len(rows) else 0.0
    return memo[key]


class PortraitFitError(ValueError):
    """초상 머리가 min_width 로 줄여도 원 안에 들지 않는다 — 조용히 자르지 않는다(15 P6). 초상 정규화를 다시 한다."""


def head_box(mask: "object") -> tuple[int, int, int, int]:
    """초상 마스크(알파 > alpha_thr) → 머리 상자(정수리 줄, 턱 줄, 왼쪽 열, 오른쪽 열 + 1), 원본 px. 수치 = rules badge.portrait."""
    import numpy as np  # noqa: PLC0415

    h, wd = mask.shape  # type: ignore[attr-defined]
    rows = np.nonzero(mask.any(axis=1))[0]  # type: ignore[attr-defined]
    if not len(rows):
        raise PortraitFitError("초상 알파가 비었다")
    top = int(rows[0])
    scan = mask[top:top + max(1, int(PT.head_scan * wd))]  # type: ignore[index]
    has = scan.any(axis=1)
    left = np.where(has, np.argmax(scan, axis=1), wd)
    right = np.where(has, wd - np.argmax(scan[:, ::-1], axis=1), 0)
    r = int(np.argmax(right - left))                       # 머리가 가장 넓은 줄
    c0, c1 = int(left[r]), int(right[r])
    return top, min(h, top + int(round(PT.head_h_ratio * (c1 - c0)))), c0, c1


def _head_fits(mask: "object", top: float, w: float, Rr: float) -> bool:  # noqa: N803
    """폭 w·R 로 그릴 때 머리 상자 안 초상 픽셀(정수리 ~ 턱 줄 × 머리 열)이 모두 원(R − head_margin_px) 안인가."""
    import numpy as np  # noqa: PLC0415

    h, wd = mask.shape  # type: ignore[attr-defined]
    r0, r1, c0, c1 = head_box(mask)
    sub = mask[r0:r1, c0:c1]  # type: ignore[index]
    has = sub.any(axis=1)
    if not has.any():
        return True
    s = w * Rr / wd                                       # 설계 px / 원본 px
    y0 = -PT.alpha_top * Rr - top * h * s
    rows = np.nonzero(has)[0]
    left = c0 + np.argmax(sub[rows], axis=1)
    right = c0 + (c1 - c0) - np.argmax(sub[rows][:, ::-1], axis=1)
    ys = y0 + (r0 + rows + 0.5) * s
    yy = np.maximum(np.abs(ys - 0.5 * s), np.abs(ys + 0.5 * s))
    xs = np.maximum(np.abs(-w * Rr / 2 + left * s), np.abs(-w * Rr / 2 + right * s))
    return bool((np.hypot(xs, yy) <= Rr - PT.head_margin_px).all())


def portrait_fit(R: RenderCtx, key: str, Rr: float) -> float:  # noqa: N803
    """초상 폭(R 단위) — 머리 우선(D-0159, D152): portrait.width 로 머리 상자가 원 안이면 그대로, 아니면 min_width 까지 이분 탐색으로
    줄인다(사진을 내리지 않음). min_width 로도 안 들면 PortraitFitError. 초상·R 마다 한 번(R.cache)."""
    import numpy as np  # noqa: PLC0415

    memo = R.cache.setdefault("portrait_fit", {})
    k = (key, round(Rr, 3))
    if k not in memo:
        R.assets.load_image(key)
        mask = np.asarray(R.assets.img[key].convert("RGBA"))[..., 3] > PT.alpha_thr
        top = portrait_alpha_top(R, key)
        if _head_fits(mask, top, PT.width, Rr):
            memo[k] = PT.width
        elif not _head_fits(mask, top, PT.min_width, Rr):
            raise PortraitFitError(f"{key} R{Rr:g}: 폭 {PT.min_width}R 로도 머리가 원 밖 — 초상 정규화(tools/portrait_fallback)를 다시 한다")
        else:
            lo, hi = PT.min_width, PT.width
            for _ in range(20):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if _head_fits(mask, top, mid, Rr) else (lo, mid)
            memo[k] = math.floor(lo * 1e4) / 1e4   # 내림 — 반올림이 맞는 폭을 넘지 않게
    return memo[k]


def head_factor(e: dict) -> float:
    """badge_box·예약 영역의 머리 높이(R 단위). measured 면 이벤트 head_top(없으면 상한), factor 면 상한(v3)."""
    if not BADGE.head_popout:   # v5.5.0 — 머리가 원 안이면 위 예약은 원(+그림자, badge_box 의 Rr + 7)까지
        return 1.0
    if BADGE.head_reserve == "measured" and e.get("head_top") is not None:
        return float(e["head_top"])
    return BADGE.reserve_top_factor


def edge_nudge(b: tuple[float, float, float, float], x: float, y: float) -> tuple[float, float]:
    """상자가 화면 밖으로 나간 만큼 안쪽으로(D-0112) — (dx, dy). 끄면 (0, 0).
    앵커 (x, y) 가 화면 밖이면 보정하지 않는다 — 카메라가 떠난 뱃지를 화면 안으로 끌어오지 않는다(위치 = 사실)."""
    if not BADGE.edge_nudge or not (0 <= x <= W_OUT and 0 <= y <= H_OUT):
        return 0.0, 0.0
    dx = max(0.0, -b[0]) - max(0.0, b[2] - W_OUT)
    dy = max(0.0, -b[1]) - max(0.0, b[3] - H_OUT)
    return dx, dy


def drop_person_R(events: list[dict]) -> list[dict]:  # noqa: N802
    """인물 뱃지(kind person)의 연출 R 을 버린다(v4.8.0 back_and_forth D-0111 결정 A — 크기는 코드가 정한다, P8).
    버린 목록(provenance `badge.R_ignored[]`)을 돌려준다. 국기·휘장 R 은 그대로. 패널 안 뱃지는 패널 코드가 R 을 준다(이벤트 아님)."""
    out: list[dict] = []
    for i, e in enumerate(events):
        if e["type"] == "badge" and e["kind"] == "person" and e.get("R") is not None:
            out.append({"i": i, "pid": e["pid"], "label": e.get("label") or "", "t0": round(e["t0"], 2), "R": e["R"]})
            e["R"] = None
    return out


def assign_person_sizes(events: list[dict]) -> None:
    """R 없는 인물 뱃지마다 크기 일정(load_project 는 먼저 drop_person_R 로 연출 R 을 버린다 — D-0111) `R_sched` = {base, steps: [[c, dR], …]} 를 단다(제자리). 결정적 — 이벤트 시각만 쓴다.
    센다 = 같은 풀(지도·시간축 무대 / 패널 위)의 인물 뱃지가 팝인을 끝낸 뒤 ~ 페이드 아웃 시작 전. 뱃지 자신은 뜨는 순간부터 센다."""
    people = [e for e in events if e["type"] == "badge" and e["kind"] == "person"]
    for e in people:
        if e.get("R") is not None:
            continue
        pool = [b for b in people if _pool(b) == _pool(e)]
        spans = [(e["t0"], e["t1"]) if b is e else (b["t0"] + BADGE.popin_sec, b["t1"] - BADGE.fade_out_sec) for b in pool]   # 자기 자신은 뜨는 순간부터 끝까지

        def n_at(s: float, spans: list[tuple[float, float]] = spans) -> int:
            return sum(1 for a, z in spans if a <= s < z)

        cuts = sorted({c for sp in spans for c in sp if e["t0"] < c < e["t1"]})
        prev = _target_R(n_at(e["t0"]))
        steps: list[list[float]] = []
        for c in cuts:
            cur = _target_R(n_at(c))
            if cur != prev:
                steps.append([c, cur - prev])
            prev = cur
        e["R_sched"] = {"base": _target_R(n_at(e["t0"])), "steps": steps}


def badge_R(e: dict, t: float | None = None) -> float:  # noqa: N802
    """뱃지 반지름. 연출 R 이 있으면 그 값. 적응 인물 뱃지는 시각 t 의 값(t 없음 = 구간 최대, 상자 계산의 보수값).
    국기·휘장에 R 이 없으면 `badge.R_other`."""
    if e.get("R") is not None:
        return float(e["R"])
    sch = e.get("R_sched")
    if sch is None:
        return BADGE.R_other if e["kind"] != "person" else _target_R(1)
    if t is None:
        vals, acc = [sch["base"]], sch["base"]
        for _, d in sch["steps"]:
            acc += d
            vals.append(acc)
        return max(vals)
    return sch["base"] + sum(d * smooth((t - c) / BADGE.resize_sec) for c, d in sch["steps"])


def label_sizes(e: dict, Rr: float) -> tuple[float, float]:  # noqa: N803
    """이름표 (이름, 역할) 글자 크기. 적응 인물 뱃지는 R 에 따라 group ↔ solo 보간, 그 밖은 group(아래)·side(오른쪽)."""
    base = BADGE.label_side if e.get("side") == "right" else BADGE.label_group
    if e["kind"] != "person" or e.get("R") is not None:
        return base
    hi = BADGE.R_person_group[1]
    f = min(1.0, max(0.0, (Rr - hi) / (BADGE.R_person_solo - hi)))
    return tuple(g + (s_ - g) * f for g, s_ in zip(base, BADGE.label_solo))  # type: ignore[return-value]


def badge_at(ctx: cairo.Context, R: RenderCtx, x: float, y: float, e: dict, t: float, a: float) -> None:  # noqa: N803
    ph = R.cache.get("badge_placeholder")   # v5.6.0 PIPELINE-AP-018 — 콘티 판: 패널 안 뱃지는 자리표시(초상 파일을 읽지 않는다)
    if ph is not None:
        ph(ctx, R, x, y, e, t, a)
        return
    Rr = badge_R(e, t)  # noqa: N806
    lt = t - e["t0"]
    k = ease_back(lt / BADGE.popin_sec)
    if k <= 0.01:
        return
    acc = C.get(e.get("accent") or "gold", C["gold"])
    kind, flag = resolve_kind(R, e)
    sk = skin.active()   # v7.4.0 C0.0 3b(UF-906) — 부드러운 원 그림자·밝은 원판·흰 고리 + 가는 선 + 강조 호·흰 알약 이름표(skin.badge)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(k, k)
    if sk:
        skin.soft_shadow(ctx, (-Rr, -Rr, 2 * Rr, 2 * Rr), Rr, getattr(SKIN.shadow, SKIN.badge.shadow), a)
    else:
        for r_, al in ((Rr + 7, 0.1), (Rr + 4, 0.18)):
            ctx.arc(1.5, 3, r_, 0, 2 * math.pi)
            ctx.set_source_rgba(0, 0, 0, al * a)
            ctx.fill()
    ctx.save()
    ctx.arc(0, 0, Rr, 0, 2 * math.pi)
    ctx.clip()
    ctx.set_source_rgba(*(hexc(SKIN.badge.bg) if sk else BADGE_BG), a)
    ctx.paint()
    if e["kind"] == "person":
        flag_wave(ctx, R, f"flag43:{e['flag']}", Rr * FW.cx, Rr * FW.cy, Rr * FW.width, FW.alpha * a, t)
    elif kind == "flag":
        fs, fw, fh = R.assets.raster(f"flag11:{flag}", Rr * 2.1, R.out.k)
        set_raster(ctx, fs, R.out.k, -fw / 2, -fh / 2)
        ctx.paint_with_alpha(a)
    elif kind == "emblem" and e.get("emblem"):   # v7.4.0 D-0608 §1-3 — 유물 근거 재작도(engine.glyphs.emblems), 밝은 원 안 짙은 잉크
        from engine.glyphs.emblems import draw_emblem  # noqa: PLC0415

        ES = load_rules().war_history.faction_badge.emblem  # noqa: N806
        plate = skin.FILL if sk else (0.96, 0.96, 0.97)   # skin 원판 = 흰 바탕 토큰(2026-12-05 병합 — 옛 테마는 그대로)
        ctx.set_source_rgba(*plate, a)
        ctx.paint()
        draw_emblem(ctx, R.assets.emblems.reconstructions[e["emblem"]].glyph, 0, 0, Rr * ES.badge_frac, ES.badge_ink, ES.alpha * a,
                    plate, 0.0)
    elif kind == "emblem":
        ctx.set_source_rgba(0.96, 0.96, 0.97, a)
        ctx.paint()
        fs, fw, fh = R.assets.raster(f"emblem:{e['img']}", Rr * 1.96, R.out.k)
        set_raster(ctx, fs, R.out.k, -fw / 2, -fh / 2)
        ctx.paint_with_alpha(a)
    ctx.restore()
    if e["kind"] == "person":
        key = f"portrait:{e['pid']}"
        ctx.save()
        ctx.arc(0, 0, Rr, 0, 2 * math.pi)
        if BADGE.head_popout:   # v3 — 머리가 원 위로 나온다(옛 배치 그대로)
            ps, pw, ph = R.assets.raster(key, Rr * PORTRAIT_W, R.out.k)
            ctx.rectangle(-Rr * 0.66, -Rr * 2.4, Rr * 1.32, Rr * 2.4)
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            ctx.clip()
            set_raster(ctx, ps, R.out.k, -pw / 2, Rr - ph + Rr * 0.02)
        else:                   # v5.15.0 V2(가이드 23 §10) — 원 안, 정수리(알파 > alpha_thr 맨 윗줄) = 중심 위 alpha_top·R
            ps, pw, ph = R.assets.raster(key, Rr * portrait_fit(R, key, Rr), R.out.k)
            ctx.clip()
            y0 = -PT.alpha_top * Rr - portrait_alpha_top(R, key) * ph
            shadow = cairo.SurfacePattern(ps)              # 얼굴 분리 그림자 = 초상 알파 모양, shadow_dy 아래
            shadow.set_matrix(cairo.Matrix(xx=R.out.k, yy=R.out.k, x0=pw / 2 * R.out.k, y0=-(y0 + PT.shadow_dy) * R.out.k))
            ctx.set_source_rgba(0, 0, 0, PT.shadow_alpha * a)
            ctx.mask(shadow)
            set_raster(ctx, ps, R.out.k, -pw / 2, y0)
        ctx.paint_with_alpha(a)
        ctx.restore()
    if sk:
        skin_ring(ctx, Rr, a, e["kind"] == "person")
    else:
        ctx.new_path()              # 링(모든 뱃지) = 어두운 outer_w 위에 accent inner_w, 같은 원 — rules badge.ring(v5.14.0 값 그대로, D152)
        ctx.arc(0, 0, Rr, 0, 2 * math.pi)
        ctx.set_source_rgba(*RING.outer_rgb, a)
        ctx.set_line_width(RING.outer_w)
        ctx.stroke_preserve()
        ctx.set_source_rgba(*acc, RING.inner_alpha * a)
        ctx.set_line_width(RING.inner_w)
        ctx.stroke()
    draw_cues(ctx, e, t, Rr, acc, a)
    ctx.restore()
    la = a * smooth((lt - 0.3) / MOTION["badge_label_in_sec"])   # v7.4.0 UF-159 ×1.5
    if sk and e.get("label") and la > 0.01:
        skin_label(ctx, e, x, y, Rr, k, la)
    elif e.get("label") and la > 0.01:
        LB = BADGE.label_box  # noqa: N806
        ls, rs = label_sizes(e, Rr)
        if e.get("side") == "right":
            text(ctx, e["label"], x + Rr * k + LB.side_dx, y + LB.side_dy, ls, "sansb", ink_rgb(), la, 3, "l")
            if e.get("role"):
                text(ctx, e["role"], x + Rr * k + LB.side_dx, y + LB.side_role_dy * ls / BADGE.label_side[0], rs, "sansm", acc, la, 2.6, "l")
        else:
            w = tw(ctx, e["label"], ls, "sansb")
            box_h = ls + LB.pad_y
            top = y + Rr * k + LB.gap
            rrect(ctx, x - w / 2 - LB.pad_x, top, w + LB.pad_x * 2, box_h, 3)
            ctx.set_source_rgba(0.03, 0.04, 0.06, 0.84 * la)
            ctx.fill()
            base = top + box_h - LB.inset
            text(ctx, e["label"], x, base, ls, "sansb", (1, 1, 1), la, 0, "c")
            if e.get("role"):
                text(ctx, e["role"], x, base + rs + LB.role_gap, rs, "sansm", acc, la, 2.6, "c")
    R.reserved.append((x - Rr - 10, y - Rr * (head_factor(e) if e["kind"] == "person" else BADGE.reserve_top_factor), x + Rr + 10,
                       y + Rr + BADGE.reserve_bottom_px))


def skin_ring(ctx: cairo.Context, Rr: float, a: float, arc: bool) -> None:  # noqa: N803
    """skin 고리 — 흰 고리(ring.w) + 바깥 가는 선(hairline) + 강조 호(accent.shape, 12시부터 arc_deg — arc 일 때만, 인물 뱃지). 뱃지 중심 원점 좌표."""
    G = SKIN.badge.ring  # noqa: N806
    ctx.new_path()
    ctx.arc(0, 0, Rr, 0, 2 * math.pi)
    ctx.set_source_rgba(*skin.FILL, a)
    ctx.set_line_width(G.w)
    ctx.stroke()
    ctx.arc(0, 0, Rr + G.w / 2, 0, 2 * math.pi)
    ctx.set_source_rgba(*skin.HAIR, SKIN.hairline.alpha * a)
    ctx.set_line_width(SKIN.hairline.w)
    ctx.stroke()
    if not arc:
        return
    a0 = G.arc_start_deg * math.pi / 180   # 도 → 라디안(반 바퀴 = 180도)
    ctx.arc(0, 0, Rr, a0, a0 + G.arc_deg * math.pi / 180)
    ctx.set_source_rgba(*skin.ACCENT_SHAPE, a)
    ctx.set_line_width(G.arc_w)
    ctx.stroke()


def plate_rect(ctx: cairo.Context, e: dict, x: float, y: float, Rr: float, k: float) -> tuple[float, float, float, float]:  # noqa: N803
    """skin 이름표 알약 상자(x0, y0, x1, y1) — 원 아래 gap, 이름(sansb) + 역할(sansm) 두 줄, 좌우 pad_x·위아래 pad_y."""
    P = SKIN.badge.plate  # noqa: N806
    ls, rs = label_sizes(e, Rr)
    role = e.get("role") or ""
    w = max(tw(ctx, e["label"], ls, "sansb"), tw(ctx, role, rs, "sansm") if role else 0.0) + 2 * P.pad_x
    lh = (P.cap_k + P.desc_k)
    h = 2 * P.pad_y + ls * lh + ((P.line_gap + rs * lh) if role else 0.0)
    top = y + Rr * k + P.gap
    return x - w / 2, top, x + w / 2, top + h


def skin_label(ctx: cairo.Context, e: dict, x: float, y: float, Rr: float, k: float, la: float) -> None:  # noqa: N803
    """skin 이름표 — side right 는 바탕 없는 잉크 글씨(이름 primary · 역할 secondary), 아니면 흰 알약(plate.level 그림자) 안 두 줄."""
    P = SKIN.badge.plate  # noqa: N806
    LB = BADGE.label_box  # noqa: N806
    ls, rs = label_sizes(e, Rr)
    if e.get("side") == "right":
        text(ctx, e["label"], x + Rr * k + LB.side_dx, y + LB.side_dy, ls, "sansb", skin.INK, la, 0, "l")
        if e.get("role"):
            text(ctx, e["role"], x + Rr * k + LB.side_dx, y + LB.side_role_dy * ls / BADGE.label_side[0], rs, "sansm", skin.INK2, la, 0, "l")
        return
    x0, y0, x1, y1 = plate_rect(ctx, e, x, y, Rr, k)
    skin.pill(ctx, (x0, y0, x1 - x0, y1 - y0), skin.FILL, la, P.level)
    base = y0 + P.pad_y + ls * P.cap_k
    text(ctx, e["label"], x, base, ls, "sansb", skin.INK, la, 0, "c")
    if e.get("role"):
        text(ctx, e["role"], x, base + ls * P.desc_k + P.line_gap + rs * P.cap_k, rs, "sansm", skin.INK2, la, 0, "c")


def draw_cues(ctx: cairo.Context, e: dict, t: float, Rr: float, acc: tuple, a: float) -> None:  # noqa: N803
    """뱃지 신호(v7.4.0 UF-400·UF-401, 영상 분석 D1·D9·D10) — 뱃지 중심 원점 좌표에서 그린다(badge_at 의 변환 안).
    pulse: 재언급 시각마다 accent 고리 pulse_rings 개가 pulse_grow 만큼 퍼지며 사라진다. strike: 붉은 X 두 획이 차례로 그어진다.
    question: 오른쪽 위 말풍선 '?' 가 튀어나온다. 뱃지 자체는 다시 띄우지 않는다(머문다)."""
    for p in e.get("pulse") or []:
        for i in range(CUE.pulse_rings):
            f = (t - p - i * CUE.pulse_stagger_sec) / CUE.pulse_sec
            if 0 < f < 1:
                ctx.new_path()
                ctx.arc(0, 0, Rr + CUE.pulse_grow * ease_out(f), 0, 2 * math.pi)
                ctx.set_source_rgba(*acc, CUE.pulse_alpha * (1 - f) * a)
                ctx.set_line_width(CUE.pulse_w)
                ctx.stroke()
    mark = e.get("mark")
    if mark is None:
        return
    mt = e.get("mark_t")
    lt = t - (e["t0"] if mt is None else mt)
    if lt <= 0:
        return
    if mark == "strike":
        col = C[CUE.strike_color]
        h = Rr * CUE.strike_extent
        for i, (sx, sy) in enumerate(((-1, -1), (1, -1))):
            g = ease_out((lt - i * CUE.mark_draw_sec / 2) / (CUE.mark_draw_sec / 2))
            if g <= 0:
                continue
            ctx.new_path()
            ctx.move_to(sx * h, sy * h)
            ctx.line_to(sx * h - sx * 2 * h * g, sy * h - sy * 2 * h * g)
            ctx.set_source_rgba(*col, CUE.strike_alpha * a)
            ctx.set_line_width(CUE.strike_w)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        return
    k = ease_back(lt / CUE.q_pop_sec)
    if k <= 0.01:
        return
    qx, qy = Rr * CUE.q_dx, Rr * CUE.q_dy
    ctx.save()
    ctx.translate(qx, qy)
    ctx.scale(k, k)
    ctx.new_path()
    ctx.arc(0, 0, CUE.q_r, 0, 2 * math.pi)
    (ax, ay), (bx, by), (cx, cy) = CUE.q_tail                # 말풍선 꼬리(뱃지 쪽)
    ctx.move_to(CUE.q_r * ax, CUE.q_r * ay)
    ctx.line_to(CUE.q_r * bx, CUE.q_r * by)
    ctx.line_to(CUE.q_r * cx, CUE.q_r * cy)
    ctx.set_source_rgba(*CUE.q_bg, a)
    ctx.fill()
    ctx.restore()
    text(ctx, "?", qx, qy + CUE.q_size * CUE.q_baseline * k, CUE.q_size * k, "sansb", CUE.q_ink, a, 0, "c")


def badge_box(ctx: cairo.Context, e: dict, x: float, y: float, t: float | None = None) -> tuple[float, float, float, float]:
    """지도 뱃지가 차지하는 상자(원·그림자·인물 머리·이름표·역할) — 카드 RESERVED 회피용(D-0033).
    t = 시각(적응 인물 뱃지의 그 순간 R). None 이면 구간 최대 R(보수값 — 카메라 구도·framing)."""
    Rr = badge_R(e, t)  # noqa: N806
    LB = BADGE.label_box  # noqa: N806
    top = y - max(Rr * head_factor(e), Rr + 7) if e["kind"] == "person" else y - Rr - 7
    x0, x1, y1 = x - Rr - 7, x + Rr + 7, y + Rr + 7
    if e.get("label") and skin.active() and e.get("side") != "right":   # v7.4.0 3b — 흰 알약 이름표(skin_label 과 같은 기하)
        px0, py0, px1, py1 = plate_rect(ctx, e, x, y, Rr, 1.0)
        x0, x1, y1 = min(x0, px0), max(x1, px1), max(y1, py1)
    elif e.get("label"):
        ls, rs = label_sizes(e, Rr)
        if e.get("side") == "right":
            w = max(tw(ctx, e["label"], ls, "sansb"), tw(ctx, e.get("role") or "", rs, "sansm"))
            x1 = max(x1, x + Rr + LB.side_dx + w)
        else:
            w = max(tw(ctx, e["label"], ls, "sansb") + LB.pad_x * 2, tw(ctx, e.get("role") or "", rs, "sansm"))
            x0, x1 = min(x0, x - w / 2), max(x1, x + w / 2)
            box_bottom = LB.gap + ls + LB.pad_y
            role_bottom = box_bottom - LB.inset + rs + LB.role_gap + LB.role_pad
            y1 = y + Rr + (role_bottom if e.get("role") else box_bottom)
    return x0, top, x1, y1


def draw_badge(ctx: cairo.Context, R: RenderCtx, view: View, t: float, e: dict) -> None:  # noqa: N803
    if e.get("over_panel"):          # 패널 위 뱃지는 패널 층 뒤에 그린다(draw_over_panel, D2(c))
        return
    a = window(t, e["t0"], e["t1"], BADGE.fade_in_sec, BADGE.fade_out_sec)
    if a <= 0.01:
        return
    x, y = view.to_screen(*e["world"])
    dx, dy, ka = place_badge(ctx, e, x, y, t, R.zones)
    badge_at(ctx, R, x + dx, y + dy, e, t, a * ka)


def place_badge(ctx: cairo.Context, e: dict, x: float, y: float, t: float, zones: list) -> tuple[float, float, float]:
    """화면 가장자리 보정(D-0112) → 카드 회피(D-0033). (dx, dy, 알파 배율)."""
    from engine.reserved import avoid_badge  # noqa: PLC0415 — reserved 가 cards·media 를 import(순환 회피)

    b = badge_box(ctx, e, x, y, t)
    ex, ey = edge_nudge(b, x, y)
    if "push_hold" in e:   # v5.6.0 rules reserved.badge_hold — 수명 내내 같은 자리(카드 아래 고정, RENDER-AP-008)
        return ex + e["push_hold"][0], ey + e["push_hold"][1], 1.0
    dx, dy, ka, _ = avoid_badge((b[0] + ex, b[1] + ey, b[2] + ex, b[3] + ey), zones)   # 카드가 떠 있는 동안만(D-0033)
    return ex + dx, ey + dy, ka


def screen_xy(e: dict, view: View) -> tuple[float, float]:
    """뱃지 화면 점 — 패널 위 뱃지(D2(c))는 슬롯의 화면 고정 점, 그 밖은 앵커를 카메라로 투영."""
    return tuple(e["screen"]) if e.get("over_panel") else view.to_screen(*e["world"])  # type: ignore[return-value]


def draw_over_panel(ctx: cairo.Context, R: RenderCtx, t: float, e: dict) -> None:  # noqa: N803
    """v4.8.0 back_and_forth D-0104 D2(c) — 패널 위 인물 뱃지(`placement.slots.panel_badge`, 화면 고정). 패널 층 다음에 그린다."""
    a = window(t, e["t0"], e["t1"], BADGE.fade_in_sec, BADGE.fade_out_sec)
    if a <= 0.01:
        return
    x, y = e["screen"]
    dx, dy, ka = place_badge(ctx, e, x, y, t, R.zones)
    badge_at(ctx, R, x + dx, y + dy, e, t, a * ka)
