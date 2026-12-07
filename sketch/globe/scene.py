"""지구본 지역도 장면(v7.4.0, UF-926·UF-927) — 석고 부조 지구본(sketch.missile.globe.render_globe) 위에 강조(육지 가라앉힘)·당사국 테두리·
나라 이름·빛나는 점·대권 호와 계산 거리·날짜·엔딩 자료 카드.

카메라 = sketch.globe.travel.CameraPlan(정지 구도 + "물러났다 다가가기" 이동). 강조 = render_globe tone 훅(초점 나라 0 · 다른 당사국 tone.party ·
그 밖 육지 tone.other, 구도 진입·이탈·초점 이동 때 focus.sec 로 부드럽게). 글자는 바탕 없는 글씨(상자·카드를 지구본 위에 올리지 않는다, C0.0 §3):
육지 위 = 짙은 청록 잉크, 바다 위 = 따뜻한 흰색, 후광은 옅게. 강조색(주황)은 쓰지 않는다.
장치 px 로 그린다: 글자·오프셋 = 설계 px × k(출력 프로파일), 선 굵기·점 반지름 = 값 × 출력 높이 / px_ref_height.
날짜·엔딩 카드는 2D 장면과 같은 설계 좌표계(ctx.scale)에서 그린다. 거리 숫자는 gc_dist 계산값(numbers_computed)만.
"""

from __future__ import annotations

import math
from pathlib import Path

import cairo
import numpy as np

from engine.layers.routes import grown
from engine.style import DATE_BADGE, W_OUT, C, Output, output_profile
from engine.timebase import smooth, window
from engine.typography import text, tw
from rules import load_rules
from sketch.common.draw import WHITE
from sketch.common.geodesy import gc_dist, gc_path
from sketch.common.render import BGRA
from sketch.common.spec import ComputedNumber
from sketch.globe.mask import CountryMask, border_rings
from sketch.globe.spec import ARC_KM, GlobeSpec
from sketch.globe.travel import CameraPlan, Pose, S
from sketch.missile.globe import BYTE_MAX as BYTE
from sketch.missile.globe import (
    UNROLL_CYLINDRICAL,
    Cam,
    load_tiers,
    polyline,
    render_globe,
    visible,
)

SK = load_rules().sketch
G, F, T = SK.globe, SK.fade, SK.text
LOOK, TONE, PB, PL, AR, PT = G.look, G.tone, G.party_border, G.party_label, G.arc, G.point_label
ASSETS = "assets"
ARC_FORMULA = "gc_dist(점 A, 점 B) — 하버사인, R = 6371 km"
HALO_DATE = dict(halo_rgb=tuple(LOOK.label_halo.rgb), halo_a=LOOK.label_halo.alpha)
Box = tuple[float, float, float, float]


def km_text(km: float) -> str:
    """계산 거리 → 화면 문자열(arc.round_km 단위 반올림, 천 단위 쉼표)."""
    return f"{int(round(km / AR.round_km) * AR.round_km):,}"


class GlobeRegionScene:
    def __init__(self, spec: GlobeSpec, project: Path, res: str) -> None:
        self.spec = spec
        self.out: Output = output_profile(res)
        self.kpx = self.out.k
        self.lw = self.out.height / G.px_ref_height
        default = output_profile(None).name
        world = (project / spec.world.texture_project).resolve()
        detail = project / ASSETS if self.out.name == default else project / ASSETS / f"res_{self.out.name}"
        self.layers = load_tiers(world, world / ASSETS) + load_tiers(project, detail, TONE.feather_deg)
        self.plan = CameraPlan(spec, self.out.width, self.out.height)
        self.rays = self.plan.fr.cam(self.plan.pose(0)).rays()   # 궤도 카메라 방향은 자세와 무관(정면·위 = 북) — 한 번만
        self.masks = self._masks()
        self.borders = {p.id: border_rings(p.iso) for p in spec.parties}
        self.arc_km: dict[int, float] = {}
        self.computed: dict[str, ComputedNumber] = {}
        for i, a in enumerate(spec.arcs):
            A, B = spec.point(a.from_), spec.point(a.to)
            km = gc_dist((A.lon, A.lat), (B.lon, B.lat))
            self.arc_km[i] = km
            key = f"arc.km:{a.from_}-{a.to}"
            self.computed[key] = ComputedNumber(key=key, value=km, shown=km_text(km), formula=ARC_FORMULA,
                                                inputs={"a_lon": A.lon, "a_lat": A.lat, "b_lon": B.lon, "b_lat": B.lat})
        self.drawn: dict[str, int] = {}
        self.label_boxes: list[tuple[float, list]] = []    # SK-C2 입력(설계 px)

    # ---------------------------------------------------------------- 준비
    def mask_ppd(self, pid: str) -> float:
        """그 나라를 쓰는 정지 구도의 화면 중심 px/° 최대 × mask_ppd_factor(상한 mask_ppd_max)."""
        px = [self.plan.fr.px_per_deg(self.plan.stop_pose(sp, sp.stop.t1)) for sp in self.plan.stops if pid in sp.stop.parties]
        return min(TONE.mask_ppd_max, max(px, default=1) * TONE.mask_ppd_factor)

    def _masks(self) -> dict[str, CountryMask]:
        return {p.id: CountryMask(p.iso, p.anchor[0], self.mask_ppd(p.id)) for p in self.spec.parties}

    def _note(self, key: str) -> None:
        self.drawn[key] = self.drawn.get(key, 0) + 1

    # ---------------------------------------------------------------- 강조
    def _tone(self, t: float):
        states = self.plan.tone_state(t)
        if not states:
            return None

        def tone(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
            cache: dict[str, np.ndarray] = {}
            out = np.zeros(len(lon), np.float32)
            for amp, w, other in states:
                pm = np.zeros(len(lon), np.float32)
                acc = np.zeros(len(lon), np.float32)
                for pid, wp in w.items():
                    if pid not in cache:
                        cache[pid] = self.masks[pid].sample(lon, lat)
                    m = cache[pid]
                    pm = np.maximum(pm, m)
                    acc += m * wp
                out += amp * (acc + other * (1 - pm))
            return out
        self._note("tone_sink")
        return tone

    def party_alpha(self, t: float) -> dict[str, tuple[float, float]]:
        """나라 → (테두리·이름 진폭, 이름 진하기 1 / other_alpha)."""
        out: dict[str, tuple[float, float]] = {}
        for sp in self.plan.stops:
            s = sp.stop
            amp = S((t - (s.t0 - G.focus.sec)) / G.focus.sec) * (1 - S((t - s.t1) / G.focus.sec))
            if amp <= 0:
                continue
            lv = {p: 1.0 for p in s.parties}
            for f in s.focus:
                u = S((t - f.t) / G.focus.sec)
                for p in s.parties:
                    tgt = 1.0 if p == f.party else PL.other_alpha
                    lv[p] = lv[p] + (tgt - lv[p]) * u
            for p in s.parties:
                a0, l0 = out.get(p, (0.0, 0.0))
                out[p] = (max(a0, amp), max(l0, lv[p]))
        return out

    # ---------------------------------------------------------------- 프레임
    def local(self, pose: Pose, lon: np.ndarray, lat: np.ndarray, alt: np.ndarray | None = None) -> np.ndarray:
        return self.plan.fr.local(pose, lon, lat, alt)

    def frame(self, t: float) -> bytes:
        pose = self.plan.pose(t)
        cam = self.plan.fr.cam(pose)
        base = render_globe(cam, pose.k, self.layers, self.rays, (pose.lon, pose.lat), self._tone(t),
                            unroll=UNROLL_CYLINDRICAL)
        self._base = base
        W, H = self.out.width, self.out.height
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        arr = np.ndarray((H, W, BGRA), np.uint8, surf.get_data())
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = base[:, :, 2], base[:, :, 1], base[:, :, 0]
        surf.mark_dirty()
        ctx = cairo.Context(surf)
        boxes: list[Box] = []
        pa = self.party_alpha(t)
        self._borders(ctx, cam, pose, pa)
        self._arcs(ctx, cam, pose, t, boxes)
        self._points(ctx, cam, pose, t, boxes)
        self._party_labels(ctx, cam, pose, pa, boxes)
        self._overlay(ctx, t, boxes)
        self.label_boxes.append((t, boxes))
        surf.flush()
        return bytes(np.ndarray((H, W, BGRA), np.uint8, surf.get_data()).copy())

    def _borders(self, ctx: cairo.Context, cam: Cam, pose: Pose, pa: dict[str, tuple[float, float]]) -> None:
        for pid, (amp, _) in pa.items():
            if amp <= F.min_alpha:
                continue
            for ring in self.borders[pid]:
                polyline(ctx, cam, self.local(pose, ring[:, 0], ring[:, 1]), pose.k, PB.rgb, PB.alpha * amp, PB.w * self.lw, glow=False)
            self._note("party_border")

    def _at(self, cam: Cam, pose: Pose, lon: float, lat: float) -> tuple[float, float, bool]:
        P = self.local(pose, np.array([lon]), np.array([lat]))
        sc, front = cam.project(P)
        return float(sc[0, 0]), float(sc[0, 1]), bool(front[0] and visible(cam, P, pose.k)[0])

    def bright_under(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        """글자 상자 아래 지구본 밝기(평균 휘도 0~1) ≥ party_label.ink_split — 밝은 석고·가라앉힌 육지 = 짙은 잉크, 바다 = 따뜻한 흰색."""
        h, w = self._base.shape[:2]
        a, b = int(max(0, min(w - 1, x0))), int(max(0, min(w, x1)))
        c, d = int(max(0, min(h - 1, y0))), int(max(0, min(h, y1)))
        patch = self._base[c:max(d, c + 1), a:max(b, a + 1)].astype(np.float32) / BYTE
        return float((patch @ np.array(PL.lum_weights, np.float32)).mean()) >= PL.ink_split

    def _label(self, ctx: cairo.Context, s: str, x: float, y: float, st, a: float, anchor: str,
               boxes: list[Box]) -> None:
        kp = self.kpx
        w = tw(ctx, s, st.size * kp, st.font)
        x0 = x - w / 2 if anchor == "c" else (x - w if anchor == "r" else x)
        land = self.bright_under(x0, y - st.size * kp, x0 + w, y)
        col = PL.ink_land if land else PL.ink_sea
        hal = PL.halo_land if land else PL.halo_sea
        text(ctx, s, x, y, st.size * kp, st.font, tuple(col), a, st.halo * kp, anchor, halo_a=hal.alpha, halo_rgb=tuple(hal.rgb))
        self._note("label_ink_land" if land else "label_ink_sea")
        if a > SK.tag.reserve_min_alpha:
            px, py = PL.reserve_pad
            boxes.append(((x0 - px * kp) / kp, (y - (st.size + py) * kp) / kp, (x0 + w + px * kp) / kp, (y + py * kp) / kp))

    def _party_labels(self, ctx: cairo.Context, cam: Cam, pose: Pose, pa: dict[str, tuple[float, float]], boxes: list[Box]) -> None:
        st = PL.text
        for pid, (amp, lv) in pa.items():
            p = self.spec.party(pid)
            a = amp * lv
            x, y, ok = self._at(cam, pose, *p.anchor)
            if not ok or a <= F.min_alpha:
                continue
            self._label(ctx, p.name, x, y + st.size * self.kpx / 2, st, a, "c", boxes)
            self._note("party_label")

    def _marker(self, ctx: cairo.Context, x: float, y: float, a: float) -> None:
        M = LOOK.marker
        rc, rg = M.r_core * self.lw, M.r_glow * self.lw
        grad = cairo.RadialGradient(x, y, 0, x, y, rg)
        grad.add_color_stop_rgba(0, *M.rgb, a)
        grad.add_color_stop_rgba(rc / rg, *M.rgb, M.glow_alpha * a)
        grad.add_color_stop_rgba(1, *M.rgb, 0)
        ctx.set_source(grad)
        ctx.arc(x, y, rg, 0, 2 * math.pi)
        ctx.fill()

    def _points(self, ctx: cairo.Context, cam: Cam, pose: Pose, t: float, boxes: list[Box]) -> None:
        kp = self.kpx
        for p in self.spec.points:
            a = window(t, p.t0, p.t1 if p.t1 is not None else self.spec.duration_sec, F.win_in, F.win_out)
            if a <= F.min_alpha:
                continue
            x, y, ok = self._at(cam, pose, p.lon, p.lat)
            if not ok:
                continue
            self._marker(ctx, x, y, a)
            self._note("globe_marker")
            sgn, anc = (1, "l") if p.side == "r" else (-1, "r")
            self._label(ctx, p.label, x + sgn * PT.dx * kp, y + PT.dy * kp, PT, a, anc, boxes)
            self._note("point_label")

    def _arcs(self, ctx: cairo.Context, cam: Cam, pose: Pose, t: float, boxes: list[Box]) -> None:
        kp = self.kpx
        for i, a_ in enumerate(self.spec.arcs):
            end = a_.end if a_.end is not None else self.spec.duration_sec
            a = window(t, a_.t0, end, F.win_in, F.win_out)
            if a <= F.min_alpha:
                continue
            A, B = self.spec.point(a_.from_), self.spec.point(a_.to)
            ll = gc_path((A.lon, A.lat), (B.lon, B.lat), AR.n)
            prog = S((t - a_.t0) / (a_.t1 - a_.t0))
            P = self.local(pose, ll[:, 0], ll[:, 1], np.full(len(ll), AR.lift_km))
            polyline(ctx, cam, grown(P, prog), pose.k, AR.rgb, a, AR.w * self.lw)
            self._note("arc")
            la = a * smooth((t - a_.t1) / AR.label_in)
            if la <= F.min_alpha or not a_.label:
                continue
            mid = ll[len(ll) // 2]
            x, y, ok = self._at(cam, pose, float(mid[0]), float(mid[1]))
            if not ok:
                continue
            key = f"arc.km:{a_.from_}-{a_.to}"
            s = a_.label.replace(ARC_KM, self.computed[key].shown)
            self._label(ctx, s, x, y + AR.label.dy * kp, AR.label, la, "c", boxes)
            self._note("arc_km_label")

    # ---------------------------------------------------------------- 날짜·엔딩·열림/닫힘(설계 좌표계)
    def end_t0(self) -> float:
        return self.spec.duration_sec - self.spec.notes.end_sec

    def date_box(self, ctx: cairo.Context) -> Box:
        B = DATE_BADGE
        w = tw(ctx, self.spec.date, B.size, B.font)
        return (W_OUT - B.x_right - w, B.y - B.size, W_OUT - B.x_right, B.y)

    def _overlay(self, ctx: cairo.Context, t: float, boxes: list[Box]) -> None:
        kp, sp = self.kpx, self.spec
        ctx.save()
        ctx.translate(self.out.pad_x, 0)
        ctx.scale(kp, kp)
        B = DATE_BADGE
        da = F.date_alpha * smooth((t - F.date_in_t) / B.slide_sec) * (1 - smooth((t - (self.end_t0() - F.date_hide_lead_sec)) / F.date_hide_sec))
        if da > F.min_alpha:
            text(ctx, sp.date, W_OUT - B.x_right, B.y, B.size, B.font, WHITE, da, F.date_halo, "r", **HALO_DATE)
            boxes.append(self.date_box(ctx))
            self._note("date")
        ea = smooth((t - self.end_t0()) / F.end_in_sec)
        if ea > F.min_alpha:
            ctx.set_source_rgba(*F.end_bg, F.end_dim_alpha * ea)
            ctx.paint()
            Tt, Ln, Nt = T.end_title, T.end_line, T.end_note
            text(ctx, sp.notes.end_title, Tt.x, Tt.y, Tt.size, Tt.font, WHITE, ea, Tt.halo)
            for i, s in enumerate(sp.sources):
                text(ctx, s.text, Ln.x, Ln.y0 + i * Ln.dy, Ln.size, Ln.font, C["muted"], ea, Ln.halo, role="credit")
            text(ctx, sp.notes.end_note, Nt.x, Nt.y, Nt.size, Nt.font, C["muted"], Nt.alpha * ea, Nt.halo, role="credit")
            self._note("end_card")
        ctx.restore()
        fa = 1 - min(smooth(t / G.fade_open), smooth((sp.duration_sec - t) / G.fade_close))
        if fa > F.black_min:
            ctx.set_source_rgba(0, 0, 0, fa)
            ctx.paint()
