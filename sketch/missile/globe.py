"""3D 지구본 기하·카메라·래스터·레이더 볼륨(D-0143 §1) — 원본: 4d9dc65 `projects/d1_missile_sketch/globe3d.py`.

원리
- 곡률 전환: 접점 c 에서 접하는 반지름 kR 구를 그린다(geodesy.to_local — 거리·방위 보존). k 를 k_max → 1 로 줄이면 지도가 휘어 지구본이 된다.
- 배경 지형(석고 부조, UF-925·D939): sketch.missile.globe_tex 가 구운 원시 층(육지 마스크·고도·수심·hillshade) — 전 지구 층
  (spec globe.texture_project) 위에 프로젝트 상세 층(출력 해상도)을 얹고, 색(look 색 표)·해안 그림자·모서리 빛은 프레임마다
  화면 공간에서 만든다(그림자 굵기가 카메라 거리와 무관하게 화면에서 같다). 배경 = 깊은 청록 세로 그라데이션 + 월드 방향 별 + 대기 빛.
- 레이더 볼륨: 방위 폭·고각 범위·거리로 만든 부채 볼륨(개념값). 가시 판정은 기하만 본다(굴절·RCS·운용 모드 무시).
수치 = rules sketch.globe·sketch.globe.look(설계 px 는 출력 프로파일 k 배 — 이 모듈은 장치 px 로 그린다).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cairo
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.ndimage import shift as nd_shift

from engine.stage import ym
from engine.timebase import clamp01, ease_io, smooth
from geo.prep import load_conf
from geo.prep_tiers import hexc, lerp_col, shade
from rules import load_rules
from schemas.rules_models import GlobeStars
from sketch.common.geodesy import EARTH_KM, bearing, cyl_from_normal, dest_arr, merc_y_deg, to_local
from sketch.missile.globe_tex import LAYERS, look_path
from sketch.missile.spec import Sensor

G = load_rules().sketch.globe
LOOK = G.look
BYTE_MAX = float(np.iinfo(np.uint8).max)
FULL_LON = 360.0     # 경도 한 바퀴
X_AXIS, Y_AXIS, Z_AXIS = np.eye(3)


# ---------------------------------------------------------------- 원시 지형 층(UF-925)
LAYER_N = len(LAYERS)
I_LAND, I_ELEV, I_DEPTH, I_HSL, I_HSS = range(LAYER_N)


class GlobeLayer:
    """sketch.missile.globe_tex 가 구운 티어 한 장의 원시 층(land·elev·depth·hs_land·hs_sea) — 경위도 → 다섯 값 표본.

    전 지구 티어(경도 360° 를 다 덮는 티어, v7.4.0 지구본 지역도): 경도는 주기로 표본한다(좌우 끝을 한 열씩 이어 붙여 보간 —
    가장자리 제외 tex_edge_deg 를 경도에 걸지 않는다, 180° 세로선 없음). 위도 범위 밖(극지)은 끝 행 값으로 채운다(북 = 바다, 남 = 육지 —
    '표본 없음' 원판이 생기지 않는다). 전 지구가 아닌 티어는 옛 동작 그대로(가장자리 제외, 밖 = 표본 없음).
    feather_deg > 0 이면 `weight` 가 티어 가장자리 안쪽 폭에서 0 → 1 로 오르는 섞기 가중을 준다(티어 경계 이음 줄이기 — 지구본 지역도만 쓴다)."""

    def __init__(self, path: Path, feather_deg: float = 0.0) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"지구본 원시 층 없음: {path} — `python -m sketch.missile.globe_tex projects/<pid> --res <프로파일>` "
                                    "로 굽는다(옛 티어 PNG 로 대신 그리지 않는다, P6)")
        with np.load(path) as z:
            self.lon0, self.lon1, self.lat0, self.lat1 = (float(z[n]) for n in ("lon0", "lon1", "lat0", "lat1"))
            self.ppd = float(z["ppd"])
            scale = {"land": BYTE_MAX, "hs_land": BYTE_MAX, "hs_sea": BYTE_MAX}
            self.layers = [z[n].astype(np.float32) / scale.get(n, 1) for n in LAYERS]
        self.y_top = ym(self.lat1)
        self.full = (self.lon1 - self.lon0) * self.ppd >= FULL_LON * self.ppd - 1   # 경도 한 바퀴(한 화소 미만 모자람 허용)
        if self.full:   # 좌우 끝 한 열씩 이어 붙인다(경도 주기 보간)
            self.layers = [np.concatenate([m[:, -1:], m, m[:, :1]], axis=1) for m in self.layers]
            self.pole = (np.array([float(m[0].mean()) for m in self.layers], np.float32),     # 북쪽 끝 행 평균(극 = 바다)
                         np.array([float(m[-1].mean()) for m in self.layers], np.float32))    # 남쪽 끝 행 평균(극 = 육지)
        self.feather = feather_deg

    def sample(self, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(n × 5 값, 티어 안인가). 전 지구 티어는 모든 점이 안(경도 주기·극지 끝 행), 그 밖 티어의 밖 점은 표본을 뽑지 않는다(값 0)."""
        out = np.zeros((len(lon), LAYER_N), np.float32)
        if self.full:
            ok = np.ones(len(lon), bool)
            lat_c = np.clip(lat, -G.tex_lat_clip, G.tex_lat_clip)
            yy = (self.y_top - merc_y_deg(lat_c)) * self.ppd
            xx = ((lon - self.lon0) % FULL_LON) * self.ppd + 1   # 옛 티어와 같은 좌표(열 i ↔ lon0 + i/ppd), 앞에 이어 붙인 열 1 칸
            out[:] = np.stack([map_coordinates(m, [yy, xx], order=1, mode="nearest") for m in self.layers], axis=1)
            b = G.tex_pole_blend_deg   # 티어 밖 극지: 끝 행 값(열마다 다름 — 극으로 모이는 부채살)을 끝 행 평균으로 부드럽게 섞는다
            for edge, sign, mean in ((self.lat1, 1, self.pole[0]), (self.lat0, -1, self.pole[1])):
                far = sign * (lat - edge) > 0
                if far.any():
                    u = np.clip(sign * (lat[far] - edge) / b, 0, 1)[:, None]
                    u = u * u * (3 - 2 * u)
                    out[far] = out[far] * (1 - u) + mean[None, :] * u
            return out, ok
        e = G.tex_edge_deg
        ok = (lon >= self.lon0 + e) & (lon <= self.lon1 - e) & (lat >= self.lat0 + e) & (lat <= self.lat1 - e)
        if ok.any():
            lat_c = np.clip(lat[ok], -G.tex_lat_clip, G.tex_lat_clip)
            yy = (self.y_top - merc_y_deg(lat_c)) * self.ppd
            xx = (lon[ok] - self.lon0) * self.ppd
            out[ok] = np.stack([map_coordinates(m, [yy, xx], order=1, mode="nearest") for m in self.layers], axis=1)
        return out, ok

    def weight(self, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
        """섞기 가중 0~1 — 티어 가장자리에서 feather_deg 안쪽으로 smooth 하게 1. 전 지구 티어·feather 0 = 안이면 1."""
        if self.full:
            return np.ones(len(lon), np.float32)
        e = G.tex_edge_deg
        d = np.minimum.reduce([lon - (self.lon0 + e), (self.lon1 - e) - lon, lat - (self.lat0 + e), (self.lat1 - e) - lat])
        if self.feather <= 0:
            return (d >= 0).astype(np.float32)
        u = np.clip(d / self.feather, 0, 1)
        return (u * u * (3 - 2 * u)).astype(np.float32)


def load_textures(globe_assets: Path, detail_assets: Path) -> list[GlobeLayer]:
    """거친 것 → 세밀한 것 순(전 지구 W → 상세 W → 상세 K, rules texture_tiers). npz 가 없으면 FileNotFoundError."""
    names = G.texture_tiers
    return [GlobeLayer(look_path(globe_assets, names[0]))] + [GlobeLayer(look_path(detail_assets, n)) for n in names[1:]]


def load_tiers(folder: Path, assets: Path, feather_deg: float = 0.0) -> list[GlobeLayer]:
    """geo.yaml 에 적힌 티어 전부(이름·개수·순서 = geo.yaml, 거친 것 → 세밀한 것으로 적는다)의 원시 층 — 지구본 지역도용.
    전 지구 티어는 feather 를 쓰지 않는다(GlobeLayer.weight). npz 가 없으면 FileNotFoundError."""
    return [GlobeLayer(look_path(assets, t.name), feather_deg) for t in load_conf(folder).tiers]


# ---------------------------------------------------------------- 카메라
class Cam:
    """핀홀 카메라(장치 px). up 은 화면 위 방향 힌트(전방과 거의 평행하면 z 축으로 바꾼다)."""

    def __init__(self, pos: np.ndarray, target: np.ndarray, fov_deg: float, up: np.ndarray, w: int, h: int) -> None:
        self.pos = np.asarray(pos, float)
        self.w, self.h = w, h
        f = np.asarray(target, float) - self.pos
        self.fwd = f / np.linalg.norm(f)
        up0 = np.asarray(up, float)
        if abs(np.dot(up0 / np.linalg.norm(up0), self.fwd)) > G.up_parallel:
            up0 = Z_AXIS
        r = np.cross(self.fwd, up0)
        self.right = r / np.linalg.norm(r)
        self.up = np.cross(self.right, self.fwd)
        self.f = (w / 2) / math.tan(math.radians(fov_deg) / 2)

    def rays(self) -> np.ndarray:
        xs = (np.arange(self.w) + 0.5 - self.w / 2) / self.f
        ys = -(np.arange(self.h) + 0.5 - self.h / 2) / self.f
        gx, gy = np.meshgrid(xs, ys)
        d = self.fwd[None, None, :] + gx[..., None] * self.right[None, None, :] + gy[..., None] * self.up[None, None, :]
        return (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3)

    def project(self, P: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        v = P - self.pos
        z = v @ self.fwd
        zz = np.maximum(z, G.z_eps)
        return np.column_stack([self.w / 2 + self.f * (v @ self.right) / zz,
                                self.h / 2 - self.f * (v @ self.up) / zz]), z > G.z_near_km


def visible(cam: Cam, P: np.ndarray, k: float) -> np.ndarray:
    """카메라 → 점 선분이 구(지구)에 먼저 막히지 않는가."""
    c = -k * EARTH_KM * Z_AXIS
    d = P - cam.pos
    L = np.linalg.norm(d, axis=1)
    d = d / L[:, None]
    oc = cam.pos - c
    b = d @ oc
    cc = oc @ oc - (k * EARTH_KM) ** 2
    disc = b * b - cc
    t_hit = -b - np.sqrt(np.maximum(disc, 0))
    near, far = G.occlusion_margin_km
    return ~((disc > 0) & (t_hit > near) & (t_hit < L - far))


@dataclass(frozen=True)
class Keys:
    """연출 키프레임 시각(spec globe)."""

    t_2d: float
    t_x: float
    t_k0: float
    t_k1: float
    t_side0: float
    t_side1: float
    t_fly0: float
    t_fly1: float
    duration: float


class CameraPath3D:
    """A(2D 숏과 같은 수직 하향) → B(높이 올라가며 기울임) → C(남쪽 옆 시점) → 느린 옆 이동."""

    def __init__(self, keys: Keys, center_lat: float, width_deg: float, w: int, h: int) -> None:
        self.k = keys
        self.w, self.h = w, h
        width_km = width_deg * G.km_per_deg * math.cos(math.radians(center_lat))
        hA = width_km / 2 / math.tan(math.radians(G.fov_deg) / 2)
        self.A = (hA * Z_AXIS, np.zeros(3), G.fov_deg)
        self.B = (np.array(G.key_b.pos_km), np.array(G.key_b.target_km), G.fov_side_deg)
        self.C = (np.array(G.key_c.pos_km), np.array(G.key_c.target_km), G.fov_side_deg)

    def k_at(self, t: float) -> float:
        u = ease_io(clamp01((t - self.k.t_k0) / (self.k.t_k1 - self.k.t_k0)))
        return math.exp(math.log(G.k_max) * (1 - u))

    def pose(self, t: float) -> tuple[np.ndarray, np.ndarray, float, np.ndarray]:
        K, A, B, Cc = self.k, self.A, self.B, self.C
        if t <= K.t_k0:
            p, tg, f = A
        elif t <= K.t_k1:
            u = ease_io((t - K.t_k0) / (K.t_k1 - K.t_k0))
            p, tg, f = A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u, A[2] + (B[2] - A[2]) * u
        elif t <= K.t_side1:
            u = ease_io((t - K.t_side0) / (K.t_side1 - K.t_side0))
            p, tg, f = B[0] + (Cc[0] - B[0]) * u, B[1] + (Cc[1] - B[1]) * u, B[2] + (Cc[2] - B[2]) * u
        else:
            u = (t - K.t_side1) / (K.duration - K.t_side1)
            p, tg, f = Cc[0] + G.side_drift_km * X_AXIS * smooth(u), Cc[1], Cc[2]   # 느린 옆 이동(패럴랙스)
        up = Y_AXIS if t <= K.t_k0 + G.up_switch_sec else Z_AXIS
        if K.t_k0 < t <= K.t_k1:   # 하향(위 = 북) → 기울임(위 = 천정) 사이 업 벡터 보간
            u = ease_io((t - K.t_k0) / (K.t_k1 - K.t_k0))
            up = Y_AXIS * (1 - u) + Z_AXIS * u
        return p, tg, f, up

    def cam(self, t: float) -> Cam:
        p, tg, f, up = self.pose(t)
        return Cam(p, tg, f, up, self.w, self.h)


# ---------------------------------------------------------------- 지구 래스터(석고 부조, UF-925)
@lru_cache(maxsize=None)
def _lut(stops: tuple) -> np.ndarray:
    """색 표(look.sea_stops·land_stops)를 m 단위 표로 한 번만 푼다 — 인덱스 = round(값), 끝은 마지막 색."""
    st = [(v, hexc(c)) for v, c in stops]
    return lerp_col(st, np.arange(int(stops[-1][0]) + 1, dtype=np.float32))


def _col(which: str, v: np.ndarray) -> np.ndarray:
    lut = _lut(tuple(tuple(x) for x in getattr(LOOK, which)))
    return lut[np.clip(np.rint(v), 0, len(lut) - 1).astype(np.intp)]


def _sun_screen() -> tuple[float, float]:
    """해 방위 → 화면 방향(x 오른쪽, y 아래). 방위 315° = 왼쪽 위."""
    az = math.radians(LOOK.sun[0])
    return math.sin(az), -math.cos(az)


@lru_cache(maxsize=None)
def _stars(S: GlobeStars) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """씨앗 고정 월드 방향 단위 벡터(카메라로 투영 — 화면에 붙은 점이 아니다) + 알파·반지름(px_ref_height 기준 px)."""
    rng = np.random.default_rng(S.seed)
    d = rng.normal(size=(S.count, len(X_AXIS)))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return d, rng.uniform(*S.alpha, S.count), rng.uniform(*S.radius_px, S.count)


def _draw_stars(img: np.ndarray, cam: Cam, hit: np.ndarray, sc: float) -> None:
    """img(h, w, 3) 위에 보이는 별을 작은 부드러운 점으로 더한다. 구에 가린 화소·화면 밖은 그리지 않는다."""
    d, al, rad = _stars(LOOK.stars)
    z = d @ cam.fwd
    m = z > 0
    if not m.any():
        return
    d, al, rad, z = d[m], al[m], rad[m] * sc, z[m]
    x = cam.w / 2 + cam.f * (d @ cam.right) / z
    y = cam.h / 2 - cam.f * (d @ cam.up) / z
    col = np.array(LOOK.stars.rgb, np.float32) * BYTE_MAX
    for xi, yi, ai, ri in zip(x, y, al, rad):
        ix, iy = int(round(xi)), int(round(yi))
        if not (0 <= ix < cam.w and 0 <= iy < cam.h) or hit[iy, ix]:
            continue
        n = int(math.ceil(ri)) + 1
        x0, x1, y0, y1 = max(0, ix - n), min(cam.w, ix + n + 1), max(0, iy - n), min(cam.h, iy + n + 1)
        gy, gx = np.mgrid[y0:y1, x0:x1]
        a = ai * np.exp(-((gx + 0.5 - xi) ** 2 + (gy + 0.5 - yi) ** 2) / (ri * ri))
        a = (a * ~hit[y0:y1, x0:x1])[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + col * a


def _background(cam: Cam, closest: np.ndarray, b: np.ndarray, rk: float) -> np.ndarray:
    """구 밖: 위 → 아래 세로 그라데이션 + 대기 빛. 반지름 방향 감쇠(비네팅)는 넣지 않는다(C0)."""
    sp, at = LOOK.space, LOOK.atmos
    v = ((np.arange(cam.h, dtype=np.float32) + 0.5) / cam.h)[:, None]
    rows = np.array(sp.top_rgb, np.float32) * (1 - v) + np.array(sp.bottom_rgb, np.float32) * v
    bg = np.repeat(rows[:, None, :], cam.w, axis=1).reshape(-1, 3) * BYTE_MAX
    glow = np.clip(1 - (closest - rk) / (EARTH_KM * at.height), 0, 1) * (b < 0)
    g = (glow ** at.pow * at.alpha)[:, None]
    return bg * (1 - g) + np.array(at.rgb, np.float32) * BYTE_MAX * g


def _shift(a: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """배열 내용을 화면에서 (dx, dy) px 옮긴다(오른쪽·아래 +). 밖은 0."""
    return nd_shift(a, (dy, dx), order=1, mode="constant", cval=0)


def _relief(land: np.ndarray, sea: np.ndarray, ground: np.ndarray, sc: float) -> np.ndarray:
    """화면 공간 양각(h×w): 해안 그림자를 바다 색에, 모서리 빛·그늘을 육지 색에 넣고 합성. px = 규칙 값 × sc(장치 배율)."""
    cs, bv = LOOK.coast_shadow, LOOK.bevel
    land = gaussian_filter(land, LOOK.land_soften_px * sc)   # 해안선 계단 줄이기(티어 표본은 거의 0/1 마스크)
    s = gaussian_filter(_shift(land, cs.dx * sc, cs.dy * sc), cs.blur * sc)
    a = (s * cs.alpha * (1 - land))[..., None]
    sea = sea * (1 - a) + np.array(cs.rgb, np.float32) * BYTE_MAX * a
    lx, ly = _sun_screen()
    lb = gaussian_filter(land, bv.blur * sc)
    o = bv.offset * sc
    hl = np.clip(land - _shift(lb, -lx * o, -ly * o), 0, 1)     # 빛 쪽 가장자리(바깥이 해 쪽)
    dk = np.clip(land - _shift(lb, lx * o, ly * o), 0, 1)       # 그늘 쪽 가장자리
    ground = ground * (1 + bv.light * hl - bv.dark * dk)[..., None]
    lm = land[..., None]
    return sea * (1 - lm) + ground * lm


UNROLL_AZIMUTHAL = "azimuthal"        # 큰 구 펴기 방식 등록부(render_globe unroll)
UNROLL_CYLINDRICAL = "cylindrical"
UNROLLS = (UNROLL_AZIMUTHAL, UNROLL_CYLINDRICAL)
Tone = Callable[[np.ndarray, np.ndarray], np.ndarray]


def render_globe(cam: Cam, k: float, layers: list[GlobeLayer], rays: np.ndarray, cen: tuple[float, float],
                 tone: Tone | None = None, unroll: str = UNROLL_AZIMUTHAL) -> np.ndarray:
    """석고 부조 지구본 한 장. RGB uint8(h, w, 3).

    광선 × 구 → 원시 층 표본(거친 티어 → 세밀한 티어 덮기) → 색 표·hillshade → 화면 공간 양각(해안 그림자·모서리 빛) →
    구면 확산 조명·가장자리 가라앉음·테두리 빛 → 가장자리 1px 섞기. 구 밖 = 세로 그라데이션 + 별 + 대기 빛.
    tone(선택, 지구본 지역도) = 맞은 화소의 (lon, lat) → 가라앉힘 가중 0~1. 육지 바탕색을 음영·양각 앞에서 look.sink 색으로 섞는다
    (가중 격자를 화면에서 look.sink.soften_px 로 흐려 나라 가장자리를 부드럽게). 없으면 옛 화면과 화소가 같다.
    unroll = 큰 구(k > 1) 위 점 → 경위도 역변환. "azimuthal"(기본, 미사일 장면) = 접점 기준 거리·방위 보존,
    "cylindrical"(지구본 지역도) = 동서로 펴기(sketch.common.geodesy.cyl_from_normal). 등록부(UNROLLS)에 없는 값은 오류."""
    if unroll not in UNROLLS:
        raise ValueError(f"render_globe unroll {unroll!r} — 등록부 {UNROLLS} 에 없다")
    h, w = cam.h, cam.w
    sc = h / G.px_ref_height
    rk = k * EARTH_KM
    c = -rk * Z_AXIS
    oc = cam.pos - c
    b = rays @ oc
    cc = oc @ oc - rk * rk
    disc = b * b - cc
    hit = disc > 0
    closest = np.sqrt(np.maximum(oc @ oc - b * b, 0))   # 광선이 구 중심에 가장 가까이 가는 거리
    bg = _background(cam, closest, b, rk).reshape(h, w, 3)
    _draw_stars(bg, cam, hit.reshape(h, w), sc)
    img = bg.reshape(-1, 3).copy()
    if hit.any():
        t = -b[hit] - np.sqrt(disc[hit])
        Pt = cam.pos + rays[hit] * t[:, None]
        v = Pt - c
        if unroll == UNROLL_CYLINDRICAL:
            lon, lat, _, _ = cyl_from_normal(cen, v / rk, k)
        else:
            th = np.arctan2(np.hypot(v[:, 0], v[:, 1]), v[:, 2])
            az = np.degrees(np.arctan2(v[:, 0], v[:, 1]))
            lon, lat = dest_arr(cen[0], cen[1], az, rk * th)
        val = np.zeros((len(lon), LAYER_N), np.float32)
        for ly in layers:                    # 거친 것 → 세밀한 것 순으로 덮는다
            s, ok = ly.sample(lon, lat)
            if ly.feather > 0:               # 가장자리 섞기(지구본 지역도 상세 티어)
                wt = ly.weight(lon, lat)[:, None]
                val = val * (1 - wt) + s * wt
            else:
                val[ok] = s[ok]
        alt = math.radians(LOOK.sun[1])
        sea = _col("sea_stops", val[:, I_DEPTH]) * shade(val[:, I_HSS], alt, LOOK.sea_shade)
        albedo = _col("land_stops", val[:, I_ELEV])
        if tone is not None:                 # 육지 가라앉힘(지구본 지역도 강조) — 음영·양각 앞에서 색만 섞는다
            wg = np.zeros(h * w, np.float32)
            wg[hit] = np.clip(tone(lon, lat), 0, 1)
            wv = gaussian_filter(wg.reshape(h, w), LOOK.sink.soften_px * sc).reshape(-1)[hit][:, None]
            albedo = albedo * (1 - wv) + np.array(LOOK.sink.rgb, np.float32) * BYTE_MAX * wv
        ground = albedo * shade(val[:, I_HSL], alt, LOOK.land_shade)
        land = np.zeros(h * w, np.float32)
        land[hit] = val[:, I_LAND]
        grid_sea = np.zeros((h * w, 3), np.float32)
        grid_land = np.zeros((h * w, 3), np.float32)
        grid_sea[hit], grid_land[hit] = sea, ground
        col = _relief(land.reshape(h, w), grid_sea.reshape(h, w, 3), grid_land.reshape(h, w, 3), sc).reshape(-1, 3)[hit]
        n = v / rk
        sph, lm, rm = LOOK.sphere, LOOK.limb, LOOK.rim
        light = np.array(sph.light, np.float32)
        light /= np.linalg.norm(light)
        col = col * (sph.ambient + sph.diffuse * np.clip(n @ light, 0, 1))[:, None]
        edge = 1 - np.clip(-(rays[hit] * n).sum(1), 0, 1)        # 1 − 시야 cos(가장자리 = 1)
        f = (lm.alpha * edge ** lm.pow)[:, None]
        col = col * (1 - f) + np.array(lm.rgb, np.float32) * BYTE_MAX * f
        f = (rm.alpha * edge ** rm.pow)[:, None]
        col = col * (1 - f) + np.array(rm.rgb, np.float32) * BYTE_MAX * f
        px_km = np.maximum(-b[hit], G.z_eps) / cam.f                  # 구 가장자리 근처 한 화소의 km
        cov = np.clip((rk - closest[hit]) / px_km, 0, 1)[:, None]     # 가장자리 1px 안쪽 = 배경과 섞기(계단 줄이기)
        img[hit] = col * cov + img[hit] * (1 - cov)
    return np.clip(img, 0, BYTE_MAX).astype(np.uint8).reshape(h, w, 3)


# ---------------------------------------------------------------- 선 그리기(가림 처리)
def polyline(ctx: cairo.Context, cam: Cam, P: np.ndarray, k: float, col: tuple, a: float, wd: float,
             dash: list | None = None, glow: bool = True) -> None:
    """3D 점열 → 보이는 구간만 이어 그린다(구 뒤·카메라 뒤 점은 끊는다). glow = 세 겹 글로."""
    S, front = cam.project(P)
    vis = front & visible(cam, P, k)
    runs, cur = [], []
    for i in range(len(S)):
        if vis[i]:
            cur.append(S[i])
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    layers = [(wd * m, al) for m, al in G.glow_layers] if glow else [(wd, G.plain_alpha)]
    for run in runs:
        if len(run) < 2:
            continue
        for w_, al in layers:
            ctx.new_path()
            ctx.move_to(*run[0])
            for p in run[1:]:
                ctx.line_to(*p)
            if dash:
                ctx.set_dash(dash)
            ctx.set_source_rgba(*col, al * a)
            ctx.set_line_width(w_)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
            ctx.set_dash([])


def border_rings(coarse: dict) -> list[np.ndarray]:
    """엔진 거친 국경 고리 중 권역 안 것, 점 수를 줄여서(geo.prep 권역 상자로 잘린 가장자리 구간은 끊는다)."""
    (lo0, lo1), (la0, la1) = G.border_lon, G.border_lat
    bx0, bx1, by0, by1 = G.border_cut_box
    e = G.border_cut_eps
    out = []
    for rings in coarse.values():
        for ring in rings:
            a = np.asarray(ring, float)
            if len(a) < 3:
                continue
            if a[:, 0].max() < lo0 or a[:, 0].min() > lo1 or a[:, 1].max() < la0 or a[:, 1].min() > la1:
                continue
            a = a[:: max(1, len(a) // G.border_max_pts)]
            edge = (np.abs(a[:, 0] - bx0) < e) | (np.abs(a[:, 0] - bx1) < e) | (np.abs(a[:, 1] - by0) < e) | (np.abs(a[:, 1] - by1) < e)
            cut = np.where(edge[:-1] & edge[1:])[0]
            out += [seg for seg in np.split(a, cut + 1) if len(seg) >= 2]
    return out


# ---------------------------------------------------------------- 레이더 볼륨
def radar_volume(s: Sensor, launch: tuple[float, float], cen: tuple[float, float], k: float) -> dict:
    """부채 볼륨 테두리(아래 부채 · 바깥 껍질 · 위 부채). 레이더 국소 ENU 에서 직선 광선 → 국소 3D."""
    lon0, lat0 = s.lon, s.lat
    brg = s.bearing_deg if s.bearing_deg is not None else bearing((lon0, lat0), launch)
    w = s.az_width_deg
    el0, el1 = s.el_deg   # type: ignore[misc]
    az = np.radians(brg - w / 2 + w * np.linspace(0, 1, G.volume_az_n))   # type: ignore[operator]
    el_lo, el_hi = np.radians(el0), np.radians(el1)
    base = to_local(cen, np.array([lon0]), np.array([lat0]), np.array([0.0]), k)[0]
    cvec = base + k * EARTH_KM * Z_AXIS
    up = cvec / np.linalg.norm(cvec)
    north_ref = to_local(cen, np.array([lon0]), np.array([lat0 + G.north_ref_deg]), np.array([0.0]), k)[0] - base
    north = north_ref - up * (north_ref @ up)
    north /= np.linalg.norm(north)
    east = np.cross(north, up)
    rng = s.range_km

    def ray(a_: np.ndarray, e_: float) -> np.ndarray:
        d = (np.cos(e_) * (np.sin(a_)[:, None] * east + np.cos(a_)[:, None] * north) + np.sin(e_) * up)
        return base + d * rng

    els = np.linspace(el_lo, el_hi, G.volume_el_n)
    side = [np.array([ray(np.array([a]), e)[0] for e in els]) for a in (az[0], az[-1], az[len(az) // 2])]
    return dict(base=base, lower=ray(az, el_lo), upper=ray(az, el_hi), side_l=side[0], side_r=side[1], mid=side[2],
                up=up, north=north, east=east, brg=brg)


def in_volume(s: Sensor, vol: dict, P: np.ndarray) -> np.ndarray:
    """점들이 볼륨 안(거리·고각·방위 폭)인가."""
    v = P - vol["base"]
    rng = np.linalg.norm(v, axis=1)
    e = np.degrees(np.arcsin(np.clip((v @ vol["up"]) / np.maximum(rng, G.z_eps), -1, 1)))
    a = np.degrees(np.arctan2(v @ vol["east"], v @ vol["north"]))
    da = (a - vol["brg"] + 180) % 360 - 180
    el0, el1 = s.el_deg   # type: ignore[misc]
    return (rng <= s.range_km) & (e >= el0) & (e <= el1) & (np.abs(da) <= s.az_width_deg / 2)   # type: ignore[operator]


def draw_volume(ctx: cairo.Context, cam: Cam, vol: dict, k: float, col: tuple, a: float, lit: float, lw: float) -> None:
    """lw = 선 굵기·대시 배율(출력 높이 / px_ref_height)."""
    def fill_poly(P: np.ndarray, al: float) -> None:
        S, front = cam.project(P)
        if not front.all():
            return
        ctx.new_path()
        ctx.move_to(*S[0])
        for p in S[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgba(*col, al)
        ctx.fill()
    b = vol["base"][None, :]
    lo_a, lo_lit = G.volume_lower_alpha
    hi_a, hi_lit = G.volume_upper_alpha
    fill_poly(np.vstack([b, vol["lower"]]), (lo_a + lo_lit * lit) * a)
    fill_poly(np.vstack([b, vol["upper"]]), (hi_a + hi_lit * lit) * a)
    e_a, e_lit = G.volume_edge_alpha
    for edge in (np.vstack([b, vol["lower"][:1]]), np.vstack([b, vol["lower"][-1:]]), vol["lower"], vol["upper"],
                 vol["side_l"], vol["side_r"], np.vstack([b, vol["upper"][:1]]), np.vstack([b, vol["upper"][-1:]])):
        polyline(ctx, cam, edge, k, col, (e_a + e_lit * lit) * a, G.volume_edge_w * lw, glow=False)
    polyline(ctx, cam, vol["mid"], k, col, G.volume_mid_alpha * a, G.volume_mid_w * lw, dash=[d * lw for d in G.volume_mid_dash],
             glow=False)
