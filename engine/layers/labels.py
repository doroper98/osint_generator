"""라벨 LOD — 해역·국가·도(道)·도시 + 충돌 회피 (v2.1.0, render3 `draw_labels`, 04 §6·§7).

확대하면 정보가 늘어난다(00 §4-4). 마커·뱃지·컷아웃이 이번 프레임에 차지한 영역(reserved)은 피한다.
v4.1.0: MercatorStage.draw_labels 가 부른다. 라벨 기준점은 무대가 미리 월드 좌표로 바꿔 둔 값, LOD 문턱은 `MERCATOR_LOD`(D-0076 작업 2).
"""

from __future__ import annotations

import math

import cairo
import numpy as np

from typing import TYPE_CHECKING, Callable

from engine import skin
from engine.projection import View
from engine.stage import MERCATOR_LOD as LOD
from engine.stage import by_w, skin_map
from engine.style import H_OUT, SKIN, W_OUT, hexc, map_c
from engine.typography import text, tw
from rules import load_rules

LR = load_rules().labels   # 모듈 로드 때 한 번(load_rules 는 매번 YAML 을 다시 읽는다 — 프레임·숏 일정 표본마다 부르면 느리다, 중간선거 트랙)

if TYPE_CHECKING:
    from engine.stage import MercatorStage


class LabelBox(tuple):
    """그린 지명 상자 (x0, y0, x1, y1) + 이름·종류(v5.3.0 D-0139 §3 — checks cascade 가 깔림·회피 지명을 이름으로 기록). 튜플 그대로 쓴다."""

    name: str
    kind: str


def _lb(box: tuple, name: str, kind: str) -> LabelBox:
    b = LabelBox(box)
    b.name, b.kind = name, kind
    return b


def sea_labels(ctx: cairo.Context, stage: "MercatorStage", view: View, lod_w: "float | None" = None) -> list[tuple[str, float, float, float, tuple]]:
    """지금 보이는 해역 이름(이름, x, y, 크기, 상자). 해역 이름은 다른 글자를 피하지 않는다 — 경로 라벨이 이 상자를 피한다(v5.21.11 D-0192).
    lod_w = 보임 판정 폭(기본 view.w — 숏 단위 일정의 이력 LOD, v7.4.0 D-0311)."""
    out = []
    lw = view.w if lod_w is None else lod_w
    on = skin_map(stage)   # v7.4.0 4b — skin 지도: 기울임 없는 sans, 작게(rules skin.map.sea_label)
    T = SKIN.map.sea_label  # noqa: N806
    for s, sw in stage.seas:
        if not (s.wmin <= lw <= s.wmax):
            continue
        x, y = view.to_screen(*sw)
        if -40 < x < W_OUT + 40 and 0 < y < H_OUT:
            if on:
                size = T.size if view.w > 30 else (T.size_near or T.size)
                sw_ = tw(ctx, s.name, size, T.font) + T.track * len(s.name)
                out.append((s.name, x, y, size, (x - sw_ / 2, y - size, x + sw_ / 2, y + size / 3)))
                continue
            size = 11 if view.w > 30 else 12
            sw_ = tw(ctx, s.name, size, "serif") + 2.2 * len(s.name)
            out.append((s.name, x, y, size, (x - sw_ / 2, y - 11, x + sw_ / 2, y + 3)))
    return out


def _ink(name: str | None, default: tuple) -> tuple:
    return default if name is None else hexc(getattr(SKIN.ink, name))


class Cand:
    """지명 후보 하나 — id(종류:이름), test 상자(x, y, w, h — free 판정), placed 상자(예약에 올리는 것), 그리기 함수.
    v7.4.0 D-0311(UF-175) — 프레임별 선택(옛)과 숏 단위 일정(새)이 같은 후보 목록을 쓴다."""

    __slots__ = ("id", "kind", "test", "placed", "draw", "blocks", "name")

    def __init__(self, cid: str, kind: str, test: "tuple | None", placed: tuple, draw: object, blocks: bool = True, name: str = "") -> None:
        self.id, self.kind, self.test, self.placed, self.draw, self.blocks, self.name = cid, kind, test, placed, draw, blocks, name


def label_candidates(ctx: cairo.Context, stage: "MercatorStage", view: View, lod_w: "float | None" = None,
                     reserved: "list | None" = None) -> list[Cand]:
    """이 뷰에서 그릴 수 있는 지명 후보(그리기 차례대로). lod_w = LOD 판정에 쓸 폭(기본 view.w — 숏 일정의 이력 LOD 는 더 좁은 폭을 준다).
    옛 테마: 자리·크기·글꼴·색은 v7.3·D-0303 값 그대로(골든 동작 = 이 목록을 차례로 free 판정). skin 지도(v7.4.0 4b·4b-2, UF-918): 잉크 3단·
    밝은 halo·국기 채운 나라는 흰 알약·도시는 지금의 수도만(city_candidates). reserved = 국기 안 도시 이름 페이드에서 마커 자리 예외(그리기 때만)."""
    A = stage.assets  # noqa: N806
    lab = A.labels
    th = stage.theme   # v5.13.0 D-0153 Q0-2 — 지명 색·글자 테두리(rules geo.themes.<테마>.map)
    hr = tuple(th.halo)
    lw = view.w if lod_w is None else lod_w
    on = skin_map(stage)   # v7.4.0 4b — skin 지도 지명(rules skin.map)
    SM = SKIN.map  # noqa: N806
    out: list[Cand] = []
    # seas — 다른 글자를 피하지 않고 막지도 않는다(경로 라벨이 이 상자를 피한다)
    for name, x, y, size, box in sea_labels(ctx, stage, view, lw):
        if on:
            def d(la: float, nm: str = name, x: float = x, y: float = y, size: float = size) -> None:
                T = SM.sea_label  # noqa: N806
                text(ctx, nm, x, y, size, T.font, _ink(T.ink, hexc(th.sea_label)), T.alpha * la, T.halo, "c", spacing=T.track,
                     halo_a=T.halo_a, halo_rgb=hr, contrast="aux")
        else:
            def d(la: float, nm: str = name, x: float = x, y: float = y, size: float = size) -> None:
                text(ctx, nm, x, y, size, "serif", hexc(th.sea_label), 0.62 * la, 0, "c", spacing=2.2, contrast="aux")
        out.append(Cand("sea:" + name, "sea", None, box, d, blocks=False, name=name))
    # countries
    thr = by_w(lw, LOD["country_rank_max"])
    for k, m, mw in stage.countries:
        if mw is None or (m.get("rank") or 9) > thr:
            continue
        if k in lab.hide_country_label_below_w and lw < lab.hide_country_label_below_w[k]:
            continue
        x, y = view.to_screen(*mw)
        if not (30 < x < W_OUT - 30 and 60 < y < H_OUT - 70):
            continue
        nm = lab.ko.get(k, m["ko"])
        if on:
            fa = stage.flag_codes.get(k, 0.0)
            anc = _flag_anchor(ctx, view, k, nm) if fa > 0 else None
            if fa > 0 and anc is None:   # v7.4.0 4b-2 — 나라 위·아래 어디에도 자리가 없으면 이름을 국기 위에 얹지 않는다
                continue
            test, placed, d = _skin_country(ctx, nm, x, y, view.w, fa, hr, anc)
            out.append(Cand("country:" + k, "country", test, placed, d, name=nm))
            continue
        size = 12 if view.w > 30 else 13
        w = tw(ctx, nm, size, "sansm") + 1.8 * len(nm)

        def d(la: float, nm: str = nm, x: float = x, y: float = y, size: float = size) -> None:
            text(ctx, nm, x, y, size, "sansm", th.country_label, 0.55 * la, 2.2, "c", spacing=1.8, halo_rgb=hr, contrast="aux")
        out.append(Cand("country:" + k, "country", (x - w / 2, y - 12, w, 16), (x - w / 2, y - 12, x + w / 2, y + 4), d, name=nm))
    # admin-1 names — v7.4.0 D-0303 §1(UF-167·168): 모드(rules labels.admin1_modes, direction stage_config.mercator.admin1_labels).
    # v7.4.0 UF-918: 디자인 시스템 지도(skin)는 행정구역 이름을 쓰지 않는다(선으로만, rules labels.admin_names) — 후보 고르기는 UF-918 이 이긴다.
    md = getattr(stage, "admin1_mode", None)
    if md is None:   # 모드 규칙이 없는 옛 규칙 파일 — v7.3 리터럴과 같은 값
        md_below, md_size, md_font, md_alpha, md_halo, md_halo_a, mc = LOD["admin_names_below_w"], 9.5, "sans", 0.42, 1.8, 0.8, None
    else:
        md_below, md_size, md_font, md_alpha, md_halo, md_halo_a, mc = md.below_w, md.size, md.font, md.alpha, md.halo, md.halo_a, md.cities
    md_col = map_c(stage, "white") if md is not None and md.color == "ink" else th.admin_label   # v7.4.0 D-0305 — prominent 주 이름 잉크
    lr = LR   # rules labels(모듈 로드 때 한 번)
    if lw < md_below and (lr.admin_names or not on):
        for k in lab.province_countries:
            for ad in stage.adm.get(k, []):
                if ad["xy"] is None:
                    continue
                x, y = view.to_screen(*ad["xy"])
                if 20 < x < W_OUT - 20 and 60 < y < H_OUT - 70:
                    w = tw(ctx, ad["name"], md_size, md_font)
                    top, hh = round(md_size * 0.95), round(md_size * 1.26)   # subtle 9.5px → 9·12(v7.3 상자 그대로)
                    if on:
                        def d(la: float, nm: str = ad["name"], x: float = x, y: float = y) -> None:
                            T = SM.admin_label  # noqa: N806
                            text(ctx, nm, x, y, T.size, T.font, _ink(T.ink, th.admin_label), T.alpha * la, T.halo, "c",
                                 spacing=T.track, halo_a=T.halo_a, halo_rgb=hr, contrast="aux")
                    else:
                        def d(la: float, nm: str = ad["name"], x: float = x, y: float = y) -> None:
                            text(ctx, nm, x, y, md_size, md_font, md_col, md_alpha * la, md_halo, "c", 0.0, md_halo_a, halo_rgb=hr, contrast="aux")
                    out.append(Cand(f"admin:{k}:{ad['name']}", "admin", (x - w / 2, y - top, w, hh), (x - w / 2, y - top, x + w / 2, y - top + hh), d, name=ad["name"]))
    # cities — 후보 = city_candidates(UF-918: skin 지도는 지금의 수도만, 옛 테마는 등급 문턱 + 수도 상시)
    rk = by_w(lw, LOD["city_rank_max"])
    xs = (stage.plc_x - view.x0) * view.s
    ys = (view.y1 - stage.plc_y) * view.s
    flags = _flag_paths(ctx, view, stage) if on else []   # v7.4.0 4b-2 — 국기로 채운 나라(알파, 화면 경로)
    cand = city_candidates(A, lw, rk, on)
    if mc is not None:   # v7.4.0 D-0303 §1 — prominent: 초점 나라 밖 도시 제외, 넓은 화면에선 수도(주도·나라 수도)만
        if not mc.foreign:
            miss = [k for k in lab.province_countries if k not in lab.iso3]
            if miss or not lab.province_countries:   # 초점 나라를 모르고 도시를 조용히 다 지우지 않는다(P6)
                raise ValueError(f"labels.yaml province_countries {lab.province_countries} 의 iso3 가 없다 {miss} — admin1 prominent cities.foreign false")
            iso3 = {lab.iso3[k] for k in lab.province_countries}
            cand = cand & np.isin(A.plc_iso, list(iso3))
        if lw > mc.capitals_only_above_w:
            cand = cand & A.plc_cap
    m = (xs > 12) & (xs < W_OUT - 12) & (ys > 58) & (ys < H_OUT - 72) & cand
    idx = np.where(m)[0]
    idx = idx[np.lexsort((-A.plc_pop[idx], A.plc_rank[idx]))][:40]
    for i in idx:
        x, y = float(xs[i]), float(ys[i])
        nm = A.plc[i]["ko"]
        cap = bool(A.plc_cap[i])
        if on:
            fk = _flag_fade(ctx, flags, x, y, reserved or [])
            if fk <= 0.01:
                continue
            test, placed, d = _skin_city(ctx, nm, x, y, cap, fk, hr)
            out.append(Cand(f"city:{i}", "city", test, placed, d, name=nm))
            continue
        size = (11.5 if cap else 10.5) if mc is None else mc.size
        halo = 2.6 if mc is None else mc.halo
        w = tw(ctx, nm, size, "sansb" if cap else "sansm")

        def d(la: float, nm: str = nm, x: float = x, y: float = y, cap: bool = cap, size: float = size, halo: float = halo) -> None:
            ctx.arc(x, y, 2.4 if cap else 1.9, 0, 2 * math.pi)
            ctx.set_source_rgba(*th.city_dot.fill, 0.9 * la)
            ctx.fill_preserve()
            ctx.set_source_rgba(*th.city_dot.edge, th.city_dot.edge_alpha * la)
            ctx.set_line_width(0.8)
            ctx.stroke()
            text(ctx, nm, x + 5, y + 4, size, "sansb" if cap else "sansm", th.city_label, (0.82 if mc is None else mc.alpha) * la, halo, "l", halo_rgb=hr, contrast="required")
        out.append(Cand(f"city:{i}", "city", (x - 3, y - 8, w + 10, 13), (x - 3, y - 8, x + w + 7, y + 5), d, name=nm))
    return out


def city_cap(stage: "MercatorStage") -> int:
    md = getattr(stage, "admin1_mode", None)
    return LOD["city_labels_max"] if md is None or md.cities is None else md.cities.max_per_frame


def _hit(r: tuple, boxes: list) -> bool:
    x, y, w, h = r
    return any(x < c and x + w > a and y < dd and y + h > b for (a, b, c, dd) in boxes)


def select_greedy(cands: list[Cand], reserved: list, cmax: int) -> list[Cand]:
    """프레임 하나의 선택(옛 동작 그대로) — 차례대로 free 판정, 도시는 화면당 cmax."""
    placed = list(reserved)
    out: list[Cand] = []
    n = 0
    for c in cands:
        if c.kind == "city" and n >= cmax:
            continue
        if c.test is not None and _hit(c.test, placed):
            continue
        out.append(c)
        if c.blocks:
            placed.append(c.placed)
        if c.kind == "city":
            n += 1
    return out


def draw_labels(ctx: cairo.Context, stage: "MercatorStage", view: View, reserved: list, la: float, t: "float | None" = None) -> list:
    """지명 그리기. t 와 숏 단위 일정(stage.label_plan, v7.4.0 D-0311 UF-175)이 있으면 일정대로(있고 없음·페이드),
    없으면 프레임 하나의 선택(검사·아일랜드 등 시각이 없는 호출)."""
    plan = getattr(stage, "label_plan", None)
    drawn: list = []
    if plan is None or t is None:
        for c in select_greedy(label_candidates(ctx, stage, view, reserved=reserved), reserved, city_cap(stage)):
            c.draw(la)
            drawn.append(_lb(c.placed, c.name, c.kind))
        return drawn
    S = LR.stability  # noqa: N806
    act = plan.active(t)
    if not act:
        return drawn
    for c in label_candidates(ctx, stage, view, lod_w=view.w / S.lod_hysteresis, reserved=reserved):
        a = act.get(c.id)
        if a is None:
            continue
        c.draw(la * a)
        drawn.append(_lb(c.placed, c.name, c.kind))
    return drawn


def city_candidates(A, w: float, rk: float, on: bool) -> "np.ndarray":  # noqa: ANN001, N803 — engine.assets.Assets
    """배경 도시 이름 후보(불리언 배열). 디자인 시스템 지도(on) + rules labels.capitals_only = 지금의 나라 수도만(옛 수도·제2 수도 제외) — 폭 w 와 등급 rk 를 보지 않는다.
    v7.4.0 사용자 의견 UF-918: 확대·축소 때 폭에 따라 도시 등급 문턱이 바뀌어 도시 이름이 나타났다 사라졌다. 수도만 두면 카메라가 움직여도 후보가 같다.
    옛 테마(on False)는 종전 그대로: 등급 문턱 + 1급 행정 중심 +2 + 수도 상시(capital_always)."""
    cr = LR
    if on and cr.capitals_only:
        if getattr(A, "plc_cap_main", None) is None:
            raise ValueError("geo.pkl places 에 cap_main 이 없다 — `python -m geo.prep <프로젝트> --theme <테마>` 로 다시 만든다(v7.4.0 UF-918, 수도만 표기)")
        return A.plc_cap_main.copy()
    cand = (A.plc_rank <= rk) | (A.plc_cap & (A.plc_rank <= rk + 2))
    if cr.capital_always and (cr.capital_always_max_w is None or w <= cr.capital_always_max_w):   # v7.4.0 D-0229 §2.1(UF-106)
        cand = cand | A.plc_cap0   # 나라 수도만(1급 행정 중심 제외)
    return cand


def _flag_anchor(ctx: cairo.Context, view: View, code: str, nm: str) -> tuple[float, float] | None:
    """v7.4.0 4b-2 — 국기로 채운 나라 이름 알약 가운데(x, y − flag_label.dy): 나라 외곽 상자 아래 끝 + gap, 가로 = 상자 가운데(화면 좌우
    margin_x 안으로 민다). 국기 문장(紋章) 위를 덮지 않게 나라 밖에 둔다 — 아래 끝이 H − bottom(자막 위)을 넘으면 상자 위 끝 − gap,
    그것도 top 위로 나가면 None(이름 없음, 국기 위로 끌어올리지 않는다). rules skin.map_overlays.flag_label_below."""
    from engine.layers.flag_fill import world_box  # noqa: PLC0415 — flag_fill → labels 순환 회피

    F, B = SKIN.map.flag_label, SKIN.map_overlays.flag_label_below  # noqa: N806
    wx0, wy0, wx1, wy1 = world_box(view, [code])
    sx0, sy0 = view.to_screen(wx0, wy1)
    sx1, sy1 = view.to_screen(wx1, wy0)
    pw = tw(ctx, nm, F.size, F.font) + F.track * len(nm) + 2 * F.pad_x
    cx = min(max((sx0 + sx1) / 2, B.margin_x + pw / 2), W_OUT - B.margin_x - pw / 2)
    cy = sy1 + B.gap + F.h / 2
    if cy + F.h / 2 > H_OUT - B.bottom:
        cy = sy0 - B.gap - F.h / 2
        if cy - F.h / 2 < B.top:
            return None
    return cx, cy - F.dy


def _flag_paths(ctx: cairo.Context, view: View, stage: "MercatorStage") -> list[tuple[float, cairo.Path]]:
    """v7.4.0 4b-2 — 이 프레임 국기로 채운 나라의 (국기 알파, 화면 경로) — 그 안 도시 이름은 국기와 함께 사라진다."""
    from engine.layers.flag_fill import _path  # noqa: PLC0415

    lod = "fine" if view.w < LOD["borders_fine_below_w"] else "coarse"
    out = []
    for code, fa in stage.flag_codes.items():
        if fa <= 0:
            continue
        ctx.save()
        if _path(ctx, view, lod, [code]):
            out.append((fa, ctx.copy_path()))
        ctx.new_path()
        ctx.restore()
    return out


def _flag_fade(ctx: cairo.Context, flags: list[tuple[float, cairo.Path]], x: float, y: float, reserved: list) -> float:
    """도시 이름 알파 배율 — 국기로 채운 나라 안이면 1 − 국기 알파(국기가 보이는 동안 숨김). 보이는 마커가 가리키는 자리(예약 상자 안)는 그대로."""
    k = 1.0
    for fa, path in flags:
        ctx.save()
        ctx.new_path()
        ctx.append_path(path)
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        inside = ctx.in_fill(x, y)
        ctx.new_path()
        ctx.restore()
        if inside:
            k = min(k, 1.0 - fa)
    if k < 1.0 and any(a <= x <= c and b <= y <= d for (a, b, c, d) in reserved):
        return 1.0
    return k


def _skin_country(ctx: cairo.Context, nm: str, x: float, y: float, vw: float, fa: float, hr: tuple,
                  anchor: tuple[float, float] | None = None) -> tuple[tuple, tuple, Callable[[float], None]]:
    """v7.4.0 4b — skin 지도 나라 이름: 보조 잉크·넓은 자간·밝은 halo. 국기로 채운 나라(fa > 0) = 흰 알약 위 잉크(skin.pill + 그림자 겹).
    v7.4.0 4b-2 — 알약 자리 = anchor(나라 외곽 상자 아래, `_flag_anchor`). 사라지는 옛 글자는 지명점 그대로.
    돌려주는 것 = (free 판정 상자 x·y·w·h, 예약 상자 x0·y0·x1·y1, 그리기 함수(la)) — Cand(v7.4.0 D-0311 숏 단위 일정)."""
    T = SKIN.map.country_label  # noqa: N806
    if fa > 0:
        F = SKIN.map.flag_label  # noqa: N806
        ax, ay = anchor if anchor is not None else (x, y)
        w = tw(ctx, nm, F.size, F.font) + F.track * len(nm)
        pw = w + 2 * F.pad_x
        bx = (ax - pw / 2, ay + F.dy - F.h / 2, pw, F.h)

        def d(la: float) -> None:
            skin.pill(ctx, bx, skin.FILL, la * fa, F.shadow)
            text(ctx, nm, ax, ay + F.dy + F.text_dy, F.size, F.font, _ink(F.ink, skin.INK), la * fa, 0, "c", spacing=F.track, contrast="aux")
            if fa < 1:   # 국기가 나타나는 동안 — 알약 밖 글자가 사라진다
                text(ctx, nm, x, y, T.size if vw > 30 else (T.size_near or T.size), T.font, _ink(T.ink, skin.INK2), T.alpha * la * (1 - fa),
                     T.halo, "c", spacing=T.track, halo_a=T.halo_a, halo_rgb=hr, contrast="aux")
        return bx, (bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]), d
    size = T.size if vw > 30 else (T.size_near or T.size)
    w = tw(ctx, nm, size, T.font) + T.track * len(nm)

    def d(la: float) -> None:
        text(ctx, nm, x, y, size, T.font, _ink(T.ink, skin.INK2), T.alpha * la, T.halo, "c", spacing=T.track, halo_a=T.halo_a,
             halo_rgb=hr, contrast="aux")
    return (x - w / 2, y - size, w, size * 4 / 3), (x - w / 2, y - size, x + w / 2, y + size / 3), d


def _skin_city(ctx: cairo.Context, nm: str, x: float, y: float, cap: bool, fk: float, hr: tuple) -> tuple[tuple, tuple, Callable[[float], None]]:
    """v7.4.0 4b — skin 지도 도시: 잉크 점 + 흰 고리, 굵지 않은 잉크 글자(sansm) + 밝은 halo. 수도는 한 단 크게. fk = 국기 안 페이드 배율.
    돌려주는 것 = (free 판정 상자, 예약 상자, 그리기 함수(la)) — Cand(v7.4.0 D-0311)."""
    T, D = SKIN.map.city_label, SKIN.map.city_dot  # noqa: N806
    size = T.size_cap if cap else T.size
    w = tw(ctx, nm, size, T.font)
    ink = _ink(T.ink, skin.INK)

    def d(la: float) -> None:
        a = la * fk
        ctx.new_path()
        ctx.arc(x, y, D.r_cap if cap else D.r, 0, 2 * math.pi)
        ctx.set_source_rgba(*ink, a)
        ctx.fill_preserve()
        ctx.set_source_rgba(*hr, D.ring_alpha * a)
        ctx.set_line_width(D.ring_w)
        ctx.stroke()
        text(ctx, nm, x + T.dx, y + T.dy, size, T.font, ink, T.alpha * a, T.halo, "l", halo_a=T.halo_a, halo_rgb=hr, contrast="required")
    return ((x - D.r_cap, y - size * 3 / 4, w + T.dx + D.r_cap * 2, size * 5 / 4),
            (x - D.r_cap, y - size * 3 / 4, x + T.dx + w + D.r_cap, y + size / 2), d)
