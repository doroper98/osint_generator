"""지구본 지역도 카메라 — 정지 구도 맞춤(§3-3)과 "물러났다 다가가기" 이동(§3-2, UF-926). 수식 모듈(그리기 없음).

궤도 카메라: 아래점(sub-point) (lon, lat), 거리 D(구 중심 → 카메라 ÷ 구 반지름 kR), 화면 위 = 북, 구 중심을 정면으로 본다.
렌더는 접점 = 아래점인 국소 좌표(sketch.common.geodesy.to_local)에서 pos = (0, 0, (D − 1)·kR), target = (0, 0, −kR), up = Y.
k = 곡률 인자(1 = 실제 지구본, k > 1 = 반지름 kR 구에 접점 기준 거리·방위를 보존해 감은 "펴진 지구본").
D 를 kR 단위로 재므로 구의 겉보기 반지름(px) = f ÷ √(D² − 1) 은 k 와 무관하다.

이동(A 끝 → B 시작, u ∈ [0, 1], S(u) = 6u⁵ − 15u⁴ + 10u³):
- 중심 = A·B 아래점 단위 벡터의 대권 보간(매개 S(u)), k = kA + (kB − kA)·S(u)
- z = ln(D − 1): 정점 zM = min(max(zA, zB) + P, ln(d_max − 1)), P = min(pull_max, pull_min + pull_per_deg·Δσ°), zM ≥ max(zA, zB) + pull_min/2.
  정점 시각 um = clamp(la/(la + lb)), la = |zM − zA|^γ, lb = |zB − zM|^γ. u ≤ um: zA → zM (S), 그 뒤 zM → zB (S).
정지 구도 안: z 를 travel.hold_push 만큼 S 로 줄이는 느린 다가감, 초점이 바뀌면 중심이 초점 나라 anchor 쪽으로 focus.lean 만큼 S 로 기운다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from rules import load_rules
from sketch.common.geodesy import EARTH_KM, to_local
from sketch.globe.spec import GlobeSpec, LonLat, Stop
from sketch.missile.globe import Y_AXIS, Cam, visible

G = load_rules().sketch.globe
TR, TS, FO = G.travel, G.two_shot, G.focus


def S(u: float) -> float:
    """smootherstep — 양 끝 속도·가속도 0."""
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def unit(lon: float, lat: float) -> np.ndarray:
    lo, la = math.radians(lon), math.radians(lat)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def ll(v: np.ndarray) -> LonLat:
    v = v / np.linalg.norm(v)
    return math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(max(-1.0, min(1.0, float(v[2])))))


def ang(a: np.ndarray, b: np.ndarray) -> float:
    """두 단위 벡터 사이 각(라디안)."""
    return math.atan2(float(np.linalg.norm(np.cross(a, b))), float(a @ b))


def slerp(a: np.ndarray, b: np.ndarray, s: float) -> np.ndarray:
    sig = ang(a, b)
    if sig < 1e-12:
        return a.copy()
    return (math.sin((1 - s) * sig) * a + math.sin(s * sig) * b) / math.sin(sig)


@dataclass(frozen=True)
class Pose:
    lon: float
    lat: float
    d: float
    k: float

    @property
    def z(self) -> float:
        return math.log(self.d - 1)

    @property
    def v(self) -> np.ndarray:
        return unit(self.lon, self.lat)


def peak(A: Pose, B: Pose) -> tuple[float, float]:
    """이동 정점 (zM, um)."""
    sig = math.degrees(ang(A.v, B.v))
    zA, zB = A.z, B.z
    P = min(TR.pull_max, TR.pull_min + TR.pull_per_deg * sig)
    zM = min(max(zA, zB) + P, math.log(TR.d_max - 1))
    zM = max(zM, max(zA, zB) + TR.pull_min / 2)
    la, lb = abs(zM - zA) ** TR.gamma, abs(zB - zM) ** TR.gamma
    lo, hi = TR.um_range
    um = min(hi, max(lo, la / (la + lb))) if la + lb > 0 else 0.5
    return zM, um


def travel(A: Pose, B: Pose, u: float) -> Pose:
    """A(끝 자세) → B(시작 자세) 사이 u 의 자세."""
    s = S(u)
    lon, lat = ll(slerp(A.v, B.v, s))
    zM, um = peak(A, B)
    z = A.z + (zM - A.z) * S(u / um) if u <= um else zM + (B.z - zM) * S((u - um) / (1 - um))
    return Pose(lon, lat, 1 + math.exp(z), A.k + (B.k - A.k) * s)


# ---------------------------------------------------------------- 화면(카메라·투영·맞춤)
class Frame:
    """출력 크기 w×h 의 궤도 카메라 계산."""

    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.f = (w / 2) / math.tan(math.radians(TR.fov_deg) / 2)
        x0, y0, x1, y1 = TS.safe_box
        self.safe = (x0 * w, y0 * h, x1 * w, y1 * h)

    def cam(self, p: Pose) -> Cam:
        rk = p.k * EARTH_KM
        return Cam(np.array([0.0, 0.0, (p.d - 1) * rk]), np.array([0.0, 0.0, -rk]), TR.fov_deg, Y_AXIS, self.w, self.h)

    def whole_d(self) -> float:
        """구 반지름 = 화면 높이 × whole_radius_frac 인 D."""
        r = TR.whole_radius_frac * self.h
        return math.sqrt(1 + (self.f / r) ** 2)

    def radius_px(self, d: float) -> float:
        return self.f / math.sqrt(d * d - 1)

    def px_per_deg(self, p: Pose) -> float:
        """화면 중심의 px/°(대권 1°)."""
        return self.f * math.pi / (180 * (p.d - 1) * p.k)

    def project(self, p: Pose, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """경위도 점(n×2) → 화면 좌표(n×2), 보임(카메라 앞·구에 가리지 않음)."""
        cam = self.cam(p)
        P = to_local((p.lon, p.lat), pts[:, 0], pts[:, 1], np.zeros(len(pts)), p.k)
        sc, front = cam.project(P)
        return sc, front & visible(cam, P, p.k)

    def fits(self, p: Pose, pts: np.ndarray) -> bool:
        sc, ok = self.project(p, pts)
        x0, y0, x1, y1 = self.safe
        return bool(ok.all() and (sc[:, 0] >= x0).all() and (sc[:, 0] <= x1).all() and (sc[:, 1] >= y0).all() and (sc[:, 1] <= y1).all())

    def fit_d(self, centers: list[LonLat], k: float, pts: np.ndarray) -> float:
        """모든 중심에서 pts 가 안전 영역 안인 가장 작은 D(이분법). d_max 에서도 안 되면 ValueError."""
        def ok(d: float) -> bool:
            return all(self.fits(Pose(c[0], c[1], d, k), pts) for c in centers)
        lo, hi = TR.d_min, TR.d_max
        if not ok(hi):
            raise ValueError(f"구도 맞춤 실패 — d_max {hi} 에서도 fit 점이 안전 영역 밖(중심 {centers[0]}, k {k:.2f})")
        if ok(lo):
            return lo
        for _ in range(TR.fit_iter):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if ok(mid) else (mid, hi)
        return hi


# ---------------------------------------------------------------- 정지 구도·시간표
@dataclass
class StopPlan:
    stop: Stop
    base: LonLat            # 초점 기울임 전 중심
    k: float
    d_end: float            # 구도 끝 D(느린 다가감 뒤)
    sigma_max_deg: float    # 중심에서 fit 점 최대 각거리
    fit_pts: np.ndarray     # 구도 맞춤 점(n×2)
    lean_to: dict[str, LonLat]   # 초점 나라 → 기운 중심

    @property
    def d_start(self) -> float:
        return 1 + (self.d_end - 1) * math.exp(TR.hold_push)


def stop_fit_points(spec: GlobeSpec, s: Stop) -> np.ndarray:
    pts = [p for pid in s.parties for p in spec.party(pid).fit] + list(s.fit)
    return np.array(pts, float) if pts else np.zeros((0, 2))


def auto_center(pts: np.ndarray) -> LonLat:
    v = sum(unit(lo, la) for lo, la in pts)
    return ll(np.asarray(v))


def lean_center(base: LonLat, anchor: LonLat) -> LonLat:
    return ll(slerp(unit(*base), unit(*anchor), FO.lean))


def plan_stop(spec: GlobeSpec, s: Stop, fr: Frame) -> StopPlan:
    pts = stop_fit_points(spec, s)
    if s.whole:
        cen = s.center if s.center is not None else (0.0, 0.0)
        return StopPlan(s, cen, s.k or 1.0, s.d or fr.whole_d(), 0.0, pts, {})
    cen = s.center if s.center is not None else auto_center(pts)
    c = unit(*cen)
    smax = max((math.degrees(ang(c, unit(lo, la))) for lo, la in pts), default=0.0)
    if s.k is not None:
        k = s.k
    else:
        k = 1.0 if smax <= TS.sigma_keep_deg else min(TS.k_max, smax / TS.sigma_keep_deg)
    lean = {f.party: lean_center(cen, spec.party(f.party).anchor) for f in s.focus}
    if s.d is not None:
        d = s.d
    elif len(pts):
        d = fr.fit_d([cen] + list(lean.values()), k, pts)
    else:
        raise ValueError(f"stop {s.id}: fit 점도 d 도 없다")
    return StopPlan(s, cen, k, d, smax, pts, lean)


class CameraPlan:
    """spec 정지 구도 → 프레임별 자세. pose(t) 는 결정적이다(검사와 렌더가 같은 함수)."""

    def __init__(self, spec: GlobeSpec, w: int, h: int) -> None:
        self.spec = spec
        self.fr = Frame(w, h)
        self.stops = [plan_stop(spec, s, self.fr) for s in spec.stops]

    def _center(self, sp: StopPlan, t: float) -> LonLat:
        v = unit(*sp.base)
        for f in sp.stop.focus:
            v = slerp(v, unit(*sp.lean_to[f.party]), S((t - f.t) / FO.sec))
        return ll(v)

    def stop_pose(self, sp: StopPlan, t: float) -> Pose:
        s = sp.stop
        u = S((t - s.t0) / (s.t1 - s.t0))
        z = math.log(sp.d_start - 1) - TR.hold_push * u
        lon, lat = self._center(sp, t)
        return Pose(lon, lat, 1 + math.exp(z), sp.k)

    def segment(self, t: float) -> tuple[str, int]:
        """("stop", i) 또는 ("move", i = 앞 구도 번호)."""
        for i, sp in enumerate(self.stops):
            if t < sp.stop.t0:
                return "move", i - 1
            if t <= sp.stop.t1:
                return "stop", i
        return "stop", len(self.stops) - 1

    def pose(self, t: float) -> Pose:
        kind, i = self.segment(t)
        if kind == "stop":
            sp = self.stops[i]
            return self.stop_pose(sp, min(max(t, sp.stop.t0), sp.stop.t1))
        a, b = self.stops[i], self.stops[i + 1]
        A, B = self.stop_pose(a, a.stop.t1), self.stop_pose(b, b.stop.t0)
        return travel(A, B, (t - a.stop.t1) / (b.stop.t0 - a.stop.t1))

    def moves(self) -> list[tuple[StopPlan, StopPlan]]:
        return list(zip(self.stops, self.stops[1:]))

    # ---------------------------------------------------------------- 강조 가중(§3-4)
    def tone_state(self, t: float) -> list[tuple[float, dict[str, float], float]]:
        """구도마다 (진폭, 당사국 가중, 그 밖 육지 가중). 진폭 = 구도 진입·이탈 전환(focus.sec, 이동 구간 안에서 0 ↔ 1)."""
        T = G.tone
        out = []
        for sp in self.stops:
            s = sp.stop
            if not s.parties:
                continue
            amp = S((t - (s.t0 - FO.sec)) / FO.sec) * (1 - S((t - s.t1) / FO.sec))
            if amp <= 0:
                continue
            w = {p: 0.0 for p in s.parties}
            for f in s.focus:
                u = S((t - f.t) / FO.sec)
                for p in s.parties:
                    tgt = T.focus if p == f.party else T.party
                    w[p] = w[p] + (tgt - w[p]) * u
            out.append((amp, w, T.other))
        return out
