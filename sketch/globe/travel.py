"""지구본 지역도 카메라 — 정지 구도 맞춤(§3-3)과 "물러났다 다가가기" 이동(§3-2, UF-926). 수식 모듈(그리기 없음).

궤도 카메라: 아래점(sub-point) (lon, lat), 거리 D(구 중심 → 카메라 ÷ 구 반지름 kR), 화면 위 = 북, 구 중심을 정면으로 본다.
렌더는 접점 = 아래점인 국소 좌표(x 동 · y 북 · z 위)에서 pos = (0, 0, (D − 1)·kR), target = (0, 0, −kR), up = Y.
k = 곡률 인자(1 = 실제 지구본, k > 1 = 반지름 kR 구에 "동서로 펴기(원통식)"로 감은 펴진 지구본 — sketch.common.geodesy.cyl_to_local).
  경도는 Λ = Δλ·a ÷ k, 위도는 Φ = Φc + (φ − lat0) ÷ k 로 줄여 감는다. 같은 경도 = 같은 Λ 라 북이 어디서나 위 — 먼 나라가 돌아가지 않는다.
  (접점 기준 거리·방위를 보존하는 방위식은 버렸다: 중심에서 먼 나라의 자오선이 기울어 나라가 돌아간다 — 중국·미국 투샷 불합격.)
  k > 1 이면 화면에 보이는 큰 구가 |Λ| ≤ 180·a ÷ k(한 바퀴), |φ_raw| ≤ 90(극) 안이어야 한다(검사 SK-T4).
D 를 kR 단위로 재므로 구의 겉보기 반지름(px) = f ÷ √(D² − 1) 은 k 와 무관하다.

이동(A 끝 → B 시작, u ∈ [0, 1], S(u) = 6u⁵ − 15u⁴ + 10u³):
- 중심 = A·B 아래점 단위 벡터의 대권 보간(매개 S(u))
- k: 물러나는 동안 1 로 돌아가고(정점 = 실제 지구본) 다가가는 동안 B 의 k 로 펴진다. 정점 양쪽 lag 몫은 k = 1 로 머문다(SK-T4 를 지키는 가장 작은 값).
- z = ln(D − 1): 정점 zM = min(max(zA, zB) + P, ln(d_max − 1)), P = min(pull_max, pull_min + pull_per_deg·Δσ°), zM ≥ max(zA, zB) + pull_min/2.
  정점 시각 um = clamp(la/(la + lb)), la = |zM − zA|^γ, lb = |zB − zM|^γ. u ≤ um: zA → zM (S), 그 뒤 zM → zB (S).
정지 구도 안: z 를 travel.hold_push 만큼 S 로 줄이는 느린 다가감, 초점이 바뀌면 중심이 초점 나라 anchor 쪽으로 focus.lean 만큼 S 로 기운다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from rules import load_rules
from sketch.common.geodesy import (
    EARTH_KM,
    QUARTER_TURN_DEG,
    cyl_from_normal,
    cyl_lam_limit,
    cyl_to_local,
)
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


def travel(A: Pose, B: Pose, u: float, lag: float = 0.0) -> Pose:
    """A(끝 자세) → B(시작 자세) 사이 u 의 자세.

    k 는 물러나는 동안 1(실제 지구본)로 돌아가고 다가가는 동안 B 의 k 로 펴진다 — 물러난 정점에서는 언제나 k = 1.
    lag ∈ [0, 1) = 정점 양쪽에서 k = 1 로 머무는 몫(물러나기·다가가기 각 구간의 비율). 펴진 구를 멀리서 보면 한 바퀴 넘겨 감은
    복제·극 너머가 보이므로(SK-T4), CameraPlan 이 이동마다 검사를 통과하는 가장 작은 lag 를 고른다.
    """
    s = S(u)
    lon, lat = ll(slerp(A.v, B.v, s))
    zM, um = peak(A, B)
    if u <= um:
        w = u / um
        z = A.z + (zM - A.z) * S(w)
        k = 1 + (A.k - 1) * (1 - S(w / (1 - lag)))
    else:
        w = (u - um) / (1 - um)
        z = zM + (B.z - zM) * S(w)
        k = 1 + (B.k - 1) * S((w - lag) / (1 - lag))
    return Pose(lon, lat, 1 + math.exp(z), k)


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
        """화면 중심의 px/°(자오선 방향 1°, 렌더와 같은 매핑으로 투영해 잰다 — 접점 등각이라 동서도 같다)."""
        half = TS.res_probe_deg / 2
        sc, _ = self.project(p, np.array([[p.lon, p.lat - half], [p.lon, p.lat + half]]))
        return float(np.linalg.norm(sc[1] - sc[0])) / TS.res_probe_deg

    def local(self, p: Pose, lon: np.ndarray, lat: np.ndarray, alt: np.ndarray | None = None) -> np.ndarray:
        """경위도(고도 km) → 국소 3D(동서로 펴기 — 렌더·맞춤·검사가 모두 이 한 함수)."""
        alt = np.zeros(len(np.atleast_1d(lon))) if alt is None else alt
        return cyl_to_local((p.lon, p.lat), lon, lat, alt, p.k)

    def project(self, p: Pose, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """경위도 점(n×2) → 화면 좌표(n×2), 보임(카메라 앞·구에 가리지 않음)."""
        cam = self.cam(p)
        P = self.local(p, pts[:, 0], pts[:, 1])
        sc, front = cam.project(P)
        return sc, front & visible(cam, P, p.k)

    def unroll_extent(self, p: Pose) -> tuple[float, float, float]:
        """화면 안에 보이는 큰 구의 (|Λ| 최댓값°, 유효 범위 180·a ÷ k, |φ_raw| 최댓값°).

        |Λ| 는 극 안쪽(|φ_raw| ≤ 90) 점만 잰다 — 극 너머 점은 극 끝 행 색이라 대륙 복제가 아니고, 그 자체는 |φ_raw| 로 따로 잰다.
        k = 1 이면 실제 지구본(복제 없음)이라 |Λ| 를 0 으로 둔다.
        표본 = 성긴 격자 광선(two_shot.wrap_grid, 화면 테두리 포함) + 구 윤곽(가장자리) two_shot.limb_n 점 중 화면 안의 것."""
        cam, rk = self.cam(p), p.k * EARTH_KM
        c = np.array([0.0, 0.0, -rk])
        nx, ny = TS.wrap_grid
        gx, gy = np.meshgrid(np.linspace(0, self.w, nx), np.linspace(0, self.h, ny))
        d = (cam.fwd[None, :] + ((gx.ravel() - self.w / 2) / cam.f)[:, None] * cam.right[None, :]
             - ((gy.ravel() - self.h / 2) / cam.f)[:, None] * cam.up[None, :])
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        oc = cam.pos - c
        b = d @ oc
        disc = b * b - (oc @ oc - rk * rk)
        hit = disc > 0
        P = cam.pos + d[hit] * (-b[hit] - np.sqrt(disc[hit]))[:, None]
        dist = np.linalg.norm(oc)                                   # 윤곽 = 카메라에서 본 접선 원
        ca = rk / dist
        q = np.linspace(0, 2 * math.pi, TS.limb_n, endpoint=False)
        ax = oc / dist
        u1 = np.cross(ax, cam.up)
        u1 /= np.linalg.norm(u1)
        u2 = np.cross(ax, u1)
        rim = c + rk * (ca * ax[None, :] + math.sqrt(1 - ca * ca) * (np.cos(q)[:, None] * u1 + np.sin(q)[:, None] * u2))
        sc, front = cam.project(rim)
        on = front & (sc[:, 0] >= 0) & (sc[:, 0] <= self.w) & (sc[:, 1] >= 0) & (sc[:, 1] <= self.h)
        P = np.vstack([P, rim[on]])
        if not len(P):
            return 0.0, cyl_lam_limit(p.lat, p.k), 0.0
        _, _, lam, lat_raw = cyl_from_normal((p.lon, p.lat), (P - c) / rk, p.k)
        real = np.abs(lat_raw) <= QUARTER_TURN_DEG
        lam_max = float(np.abs(lam[real]).max(initial=0)) if p.k > 1 else 0.0
        return lam_max, cyl_lam_limit(p.lat, p.k), float(np.abs(lat_raw).max())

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
        self.lags = [self._lag(a, b) for a, b in self.moves()]

    def _lag(self, a: StopPlan, b: StopPlan) -> float:
        """이동의 k 머묾 몫 — 0 부터 travel.k_lag_step 씩 올려 모든 프레임의 화면 안 |Λ| ≤ 유효 범위 − wrap_margin 인 첫 값.
        k 가 양 끝 모두 1 이면 0. 끝까지 안 되면 가장 큰 값(검사 SK-T4 가 실패를 낸다)."""
        A, B = self.stop_pose(a, a.stop.t1), self.stop_pose(b, b.stop.t0)
        if A.k == 1 and B.k == 1:
            return 0.0
        n = max(2, int(round((b.stop.t0 - a.stop.t1) * TR.k_lag_fps)))
        steps = int(round(TR.k_lag_max / TR.k_lag_step))
        lag = 0.0
        for j in range(steps + 1):
            lag = j * TR.k_lag_step
            ok = True
            for i in range(1, n):
                p = travel(A, B, i / n, lag)
                lam, lim, _ = self.fr.unroll_extent(p)
                if lam > lim - TS.wrap_margin_deg:
                    ok = False
                    break
            if ok:
                return lag
        return lag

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
        return travel(A, B, (t - a.stop.t1) / (b.stop.t0 - a.stop.t1), self.lags[i])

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
