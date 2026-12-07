"""지구본 지역도(sketch/globe, v7.4.0 UF-926·UF-927) — 이동 식·구도 맞춤·지형 층 수정·색조 훅·spec·검사.

빠른 시험: 합성 원시 층(작은 화면), 타일·네트워크 없음. 나라 좌표는 시연 주제(일본·중국·미국)의 fit 점을 spec 으로 직접 만든다.
1. 이동: 언제나 먼저 물러난다(정점 D > 양 끝, 단조 증가 → 감소), 끝 자세 = B, 중심이 대권 위, 멀수록 더 물러남, d_max 상한.
2. 구도: 가까운 두 나라(일본·중국) → k = 1, 먼 두 나라(중국·미국) → k > 1 이고 fit 점이 안전 영역 안.
3. 지형 층: 전 지구 티어는 경도 ±180° 를 끊김 없이 잇고(세로선 없음), 극지는 끝 행 쪽 값(북 = 바다, 남 = 육지), 전 지구 아닌 티어는 옛 동작.
4. 색조 훅: tone 없음 = 가중 0 과 화소 동일, 가중 1 이면 육지가 look.sink 색 쪽으로.
5. spec 오류(겹치는 구도, 짧은 이동, 없는 party, 호 라벨 숫자), 검사 장치가 실제로 실패를 낸다(SK-T1).
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from pydantic import ValidationError

from rules import load_rules
from sketch.common import geodesy as geo
from sketch.common.checks import CHECK_IDS, CheckReport
from sketch.common.geodesy import EARTH_KM
from sketch.globe import checks as gchk
from sketch.globe.spec import GlobeSpec
from sketch.globe.travel import CameraPlan, Frame, Pose, ang, peak, plan_stop, travel
from sketch.missile import globe as gl

G = load_rules().sketch.globe
TR = G.travel
W, H = 320, 180
PPD = 2
LAT_TOP = 84.9

CHN = {"id": "CHN", "iso": "CHN", "name": "중국", "anchor": [103.5, 33.5],
       "fit": [[75.0, 39.5], [87.5, 49.0], [122.5, 53.3], [134.5, 48.2], [121.5, 28.0], [108.8, 18.3], [97.5, 24.5]]}
JPN = {"id": "JPN", "iso": "JPN", "name": "일본", "anchor": [140.6, 39.2],
       "fit": [[145.6, 44.2], [141.8, 45.4], [140.0, 35.0], [129.8, 31.2], [130.0, 33.6]]}
USA = {"id": "USA", "iso": "USA", "name": "미국", "anchor": [-99.0, 39.0],
       "fit": [[-124.6, 48.3], [-124.2, 40.4], [-117.1, 32.5], [-97.2, 25.9], [-80.4, 25.2], [-67.0, 44.9], [-95.2, 49.0]]}


def spec_dict(**upd) -> dict:
    d = {"schema_version": 1, "kind": "globe", "title": "t", "date": "2026년", "duration_sec": 30.0, "sheet_times": [1.0],
         "sources": [{"text": "국경: Natural Earth"}], "world": {"texture_project": "world"}, "parties": [CHN, JPN, USA],
         "stops": [{"id": "world", "t0": 0, "t1": 2, "whole": True, "center": [70, 22]},
                   {"id": "jp_cn", "t0": 6, "t1": 13, "parties": ["CHN", "JPN"], "focus": [{"t": 7, "party": "CHN"}, {"t": 10, "party": "JPN"}]},
                   {"id": "cn_us", "t0": 18, "t1": 25, "parties": ["CHN", "USA"], "center": [-175, 24]}],
         "points": [{"id": "a", "lon": 116.4, "lat": 39.9, "label": "베이징", "t0": 7}, {"id": "b", "lon": 139.7, "lat": 35.7, "label": "도쿄", "t0": 7}],
         "arcs": [{"from": "a", "to": "b", "t0": 8, "t1": 9, "label": "약 {arc.km} km"}],
         "notes": {"end_title": "t", "end_note": "n", "end_sec": 4.0}}
    d.update(upd)
    return d


class TravelTest(unittest.TestCase):
    A = Pose(70.0, 22.0, 8.35, 1.0)
    B = Pose(119.5, 39.5, 4.1, 1.0)

    def series(self, A: Pose, B: Pose, n: int = 200) -> list[Pose]:
        return [travel(A, B, i / n) for i in range(n + 1)]

    def test_pull_back_then_approach(self) -> None:
        for A, B in ((self.A, self.B), (self.B, self.A), (self.B, Pose(-175, 57, 4.2, 2.0))):
            d = np.array([p.d for p in self.series(A, B)])
            j = int(np.argmax(d))
            self.assertGreater(d[j], max(A.d, B.d))
            self.assertTrue((np.diff(d[: j + 1]) >= -1e-9).all() and (np.diff(d[j:]) <= 1e-9).all())
            self.assertTrue(0 < j < len(d) - 1)

    def test_ends_and_great_circle(self) -> None:
        s = self.series(self.A, self.B)
        self.assertAlmostEqual(s[0].d, self.A.d, 6)
        e = s[-1]
        self.assertAlmostEqual(e.d, self.B.d, 6)
        self.assertLess(math.degrees(ang(e.v, self.B.v)), 1e-6)
        n = np.cross(self.A.v, self.B.v)
        n /= np.linalg.norm(n)
        for p in s:
            self.assertLess(abs(float(p.v @ n)), 1e-9)   # 대권 평면 위

    def test_farther_pulls_more_and_cap(self) -> None:
        A = Pose(120, 35, 2.5, 1.0)
        z_near, _ = peak(A, Pose(125, 35, 2.5, 1.0))
        z_far, _ = peak(A, Pose(160, 35, 2.5, 1.0))
        self.assertGreater(z_far, z_near)
        z_cap, _ = peak(A, Pose(-60, 35, 2.5, 1.0))
        self.assertLessEqual(1 + math.exp(z_cap), TR.d_max + 1e-9)

    def test_whole_radius(self) -> None:
        fr = Frame(1280, 720)
        self.assertAlmostEqual(fr.radius_px(fr.whole_d()), TR.whole_radius_frac * 720, 6)


class FramingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = GlobeSpec.model_validate(spec_dict())
        self.fr = Frame(1280, 720)

    def test_near_pair_k1_far_pair_flattened(self) -> None:
        near = plan_stop(self.spec, self.spec.stops[1], self.fr)
        far = plan_stop(self.spec, self.spec.stops[2], self.fr)
        self.assertEqual(near.k, 1.0)
        self.assertGreater(far.k, 1.0)
        for sp in (near, far):
            self.assertTrue(self.fr.fits(Pose(sp.base[0], sp.base[1], sp.d_end, sp.k), sp.fit_pts))

    def test_plan_checks_pass_on_demo_shape(self) -> None:
        rep = CheckReport()
        plan = CameraPlan(self.spec, 1280, 720)
        gchk.check_camera(rep, plan, self.spec)
        gchk.check_pullback(rep, plan)
        gchk.check_framing(rep, plan, self.spec)
        gchk.check_unroll(rep, plan, self.spec)
        self.assertEqual(rep.hard, [], rep.hard)

    def test_pullback_check_fails_on_linear_move(self) -> None:
        """SK-T1 장치가 살아 있다 — 물러나지 않는 이동(선형)은 hard."""
        def linear(A: Pose, B: Pose, u: float) -> Pose:
            return Pose(A.lon, A.lat, A.d + (B.d - A.d) * u, A.k)
        rep = CheckReport()
        with mock.patch.object(gchk, "travel", linear):
            gchk.check_pullback(rep, CameraPlan(self.spec, 1280, 720))
        self.assertTrue(rep.hard and all(f.id == "SK-T1" for f in rep.hard))

    def test_framing_check_fails_when_too_close(self) -> None:
        stops = list(self.spec.stops)
        stops[1] = stops[1].model_copy(update={"d": 1.6})
        spec = self.spec.model_copy(update={"stops": stops})
        rep = CheckReport()
        gchk.check_framing(rep, CameraPlan(spec, 1280, 720), spec)
        self.assertTrue(any(f.id == "SK-T2" for f in rep.hard))

    def test_check_ids_registered(self) -> None:
        for cid in ("SK-C3", "SK-T1", "SK-T2", "SK-T3", "SK-T4"):
            self.assertEqual(CHECK_IDS[cid], "hard")

    def tilt_deg(self, local) -> dict[str, float]:
        """먼 쌍(중국·미국) 정지 구도에서 당사국 anchor → 북 1° 화면 벡터가 화면 수직에서 벗어난 각."""
        far = plan_stop(self.spec, self.spec.stops[2], self.fr)
        p = Pose(far.base[0], far.base[1], far.d_end, far.k)
        cam = self.fr.cam(p)
        out = {}
        for pid in ("CHN", "USA"):
            lo, la = self.spec.party(pid).anchor
            P = local(p, np.array([lo, lo]), np.array([la, la + 1.0]))
            sc, _ = cam.project(P)
            dx, dy = sc[1] - sc[0]
            out[pid] = abs(math.degrees(math.atan2(dx, -dy)))
        return out

    def test_far_pair_countries_stay_upright(self) -> None:
        """UF-927 — 동서로 펴기: 먼 쌍 두 나라의 북쪽이 화면 위(기울기 ≤ two_shot.tilt_max_deg). 방위식으로 같은 값을 재면 넘는다."""
        lim = G.two_shot.tilt_max_deg
        cyl = self.tilt_deg(self.fr.local)
        self.assertTrue(all(v <= lim for v in cyl.values()), cyl)

        def azimuthal(p: Pose, lon, lat, alt=None):
            return geo.to_local((p.lon, p.lat), lon, lat, np.zeros(len(lon)), p.k)
        az = self.tilt_deg(azimuthal)
        self.assertTrue(any(v > lim for v in az.values()), az)

    def test_peak_is_true_globe(self) -> None:
        """k 가 바뀌는 이동은 물러난 정점에서 k = 1(펴진 구를 멀리서 보지 않는다)."""
        plan = CameraPlan(self.spec, 1280, 720)
        a, b = plan.stops[1], plan.stops[2]
        A, B = plan.stop_pose(a, a.stop.t1), plan.stop_pose(b, b.stop.t0)
        _, um = peak(A, B)
        self.assertAlmostEqual(travel(A, B, um, plan.lags[1]).k, 1.0)
        self.assertAlmostEqual(travel(A, B, 1.0, plan.lags[1]).k, B.k)

    def test_unroll_check_fails_when_overwrapped(self) -> None:
        """SK-T4 장치가 살아 있다 — k 를 억지로 키우면(감김) hard, 문구에 조치."""
        stops = list(self.spec.stops)
        stops[2] = stops[2].model_copy(update={"k": 3.0})
        spec = self.spec.model_copy(update={"stops": stops})
        rep = CheckReport()
        gchk.check_unroll(rep, CameraPlan(spec, 1280, 720), spec)
        self.assertTrue(rep.hard and all(f.id == "SK-T4" for f in rep.hard), rep.hard)
        self.assertIn("k 를 낮추거나", rep.hard[0].message)


class ApprovedLookTest(unittest.TestCase):
    """사용자 합격 판정 UF-929("응 마음에 들었어", 2026-12-07 — 시연 projects/globe_regions_sketch, D947).
    이동·두 나라 구도·강조 값은 사용자 판정 뒤 규칙 개정으로만 바꾼다(다른 값이 필요하면 사용자에게 시안을 보이고 이 시험을 같이 고친다)."""

    def test_user_approved_values_unchanged(self) -> None:
        tr, ts, tn = G.travel, G.two_shot, G.tone
        self.assertEqual((tr.whole_radius_frac, tr.pull_min, tr.pull_per_deg, tr.pull_max, tr.d_max, tr.gamma, tr.hold_push),
                         (0.40, 0.13, 0.011, 1.4, 9.6, 0.5, 0.05))
        self.assertEqual((ts.sigma_keep_deg, ts.k_max), (35.0, 2.0))
        self.assertEqual((tn.focus, tn.party, tn.other), (0.0, 0.12, 0.5))
        self.assertEqual(G.focus.lean, 0.06)
        self.assertEqual(tuple(G.look.sink.rgb), (0.329, 0.518, 0.525))


class SpecErrorTest(unittest.TestCase):
    def bad(self, **upd) -> None:
        with self.assertRaises(ValidationError):
            GlobeSpec.model_validate(spec_dict(**upd))

    def test_errors(self) -> None:
        d = spec_dict()
        st = d["stops"]
        self.bad(stops=[st[0], {**st[1], "t0": 1.5}, st[2]])                       # 겹침
        self.bad(stops=[st[0], {**st[1], "t0": 2 + TR.move_min_sec / 2}, st[2]])     # 짧은 이동
        self.bad(stops=[st[0], {**st[1], "parties": ["CHN", "KOR"]}, st[2]])         # 없는 party
        self.bad(arcs=[{"from": "a", "to": "b", "t0": 8, "t1": 9, "label": "약 2100 km"}])   # 손으로 적은 숫자(SK-H1)
        self.bad(stops=[st[0], {**st[1], "focus": [{"t": 7, "party": "USA"}]}, st[2]])  # 이 구도에 없는 초점
        GlobeSpec.model_validate(d)


def synthetic_npz(path: Path, lon0: float = -180.0, lon1: float = 180.0, lat0: float = -LAT_TOP, lat1: float = LAT_TOP) -> Path:
    """합성 층: land = 경도 따라 매끄러운 0.5~1(경도 ±180 에서 같은 값 — 주기), 위쪽 끝 행 = 바다·아래쪽 끝 행 = 육지, depth = 1000."""
    w = int(round((lon1 - lon0) * PPD))
    h = int(round((gl.ym(lat1) - gl.ym(lat0)) * PPD))
    lon = lon0 + np.arange(w) / PPD
    land = np.repeat(((np.cos(np.radians(lon)) + 3) / 4 * 255)[None, :], h, axis=0)   # 0.5~1, 경도 ±180 = 0.5
    land[0] = 0
    land[-1] = 255
    flat = np.full((h, w), round(math.sin(math.radians(gl.LOOK.sun[1])) * 255), np.uint8)
    np.savez_compressed(path, land=land.astype(np.uint8), elev=np.full((h, w), 500, np.int16), depth=np.full((h, w), 1000, np.int16),
                        hs_land=flat, hs_sea=flat, lon0=lon0, lon1=lon1, lat0=lat0, lat1=lat1, ppd=float(PPD), z=0)
    return path


class LayerFixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        d = Path(cls._tmp.name)
        cls.full = gl.GlobeLayer(synthetic_npz(d / "W.npz"))
        cls.part = gl.GlobeLayer(synthetic_npz(d / "K.npz", 100, 140, 20, 50))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_antimeridian_continuous(self) -> None:
        lon = np.linspace(179.0, 181.0, 81)
        lon = (lon + 180) % 360 - 180
        s, ok = self.full.sample(lon, np.zeros(len(lon)))
        self.assertTrue(ok.all())
        land = s[:, gl.I_LAND]
        self.assertGreater(land.min(), 0.0)                      # 표본 누락(0) 없음 = 세로선 없음
        self.assertLess(np.abs(np.diff(land)).max(), 0.01)
        self.assertTrue((s[:, gl.I_DEPTH] > 0).all())

    def test_poles_filled_from_end_rows(self) -> None:
        lat = np.linspace(85.0, 90.0, 11)
        s, ok = self.full.sample(np.zeros(len(lat)), lat)
        self.assertTrue(ok.all())
        self.assertTrue((s[:, gl.I_DEPTH] > 0).all())             # 원판(값 0) 없음
        self.assertLess(s[:, gl.I_LAND].max(), 0.05)             # 북 = 바다(끝 행)
        s, _ = self.full.sample(np.zeros(len(lat)), -lat)
        self.assertGreater(s[:, gl.I_LAND].min(), 0.95)          # 남 = 육지(끝 행)

    def test_partial_tier_unchanged(self) -> None:
        self.assertFalse(self.part.full)
        s, ok = self.part.sample(np.array([99.0, 120.0, 100.0 + G.tex_edge_deg / 2]), np.array([30.0, 30.0, 30.0]))
        self.assertEqual(ok.tolist(), [False, True, False])
        self.assertTrue((s[~ok] == 0).all())


class ToneHookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.layers = [gl.GlobeLayer(synthetic_npz(Path(cls._tmp.name) / "W.npz"))]
        fov = 30.0
        f = (W / 2) / math.tan(math.radians(fov) / 2)
        dist = EARTH_KM / math.sin(math.atan(0.35 * H / f))
        cls.cam = gl.Cam(np.array([0.0, 0.0, dist - EARTH_KM]), np.array([0.0, 0.0, -EARTH_KM]), fov, gl.Y_AXIS, W, H)
        cls.rays = cls.cam.rays()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def render(self, tone=None) -> np.ndarray:
        return gl.render_globe(self.cam, 1.0, self.layers, self.rays, (0.0, 0.0), tone).astype(int)

    def test_no_tone_equals_zero_weight(self) -> None:
        np.testing.assert_array_equal(self.render(), self.render(lambda lon, lat: np.zeros(len(lon))))

    def test_full_weight_moves_land_to_sink(self) -> None:
        base, sunk = self.render(), self.render(lambda lon, lat: np.ones(len(lon)))
        y, x = H // 2, W // 2                                   # 경도 0 = 육지(합성 층 land ≈ 1)
        sink = np.array(G.look.sink.rgb) * 255
        self.assertLess(np.linalg.norm(sunk[y, x] - sink), np.linalg.norm(base[y, x] - sink) - 20)


class CylMapTest(unittest.TestCase):
    """동서로 펴기(원통식) 매핑 — k = 1 항등, 정·역 왕복, render_globe unroll 등록부·기본값 화소 동일."""
    rng = np.random.default_rng(7)
    lon = rng.uniform(-180, 180, 400)
    lat = rng.uniform(-80, 80, 400)

    def test_k1_equals_true_globe(self) -> None:
        z = np.zeros(len(self.lon))
        for cen in [(119.5, 39.5), (-175.0, 24.0), (0.0, -60.0)]:
            a, b = geo.to_local(cen, self.lon, self.lat, z, 1.0), geo.cyl_to_local(cen, self.lon, self.lat, z, 1.0)
            self.assertLess(np.abs(a - b).max(), 1e-6)

    def test_round_trip(self) -> None:
        z = np.zeros(len(self.lon))
        for k in (1.0, 1.5, 2.0):
            cen = (-175.0, 24.0)
            P = geo.cyl_to_local(cen, self.lon, self.lat, z, k)
            P[:, 2] += k * EARTH_KM
            lo, la, lam, _ = geo.cyl_from_normal(cen, P / (k * EARTH_KM), k)
            ok = np.abs(lam) < geo.cyl_lam_limit(cen[1], k)
            self.assertGreater(ok.sum(), 100)
            self.assertLess(np.abs(geo.wrap_lon(lo - self.lon))[ok].max(), 1e-9)
            self.assertLess(np.abs(la - self.lat)[ok].max(), 1e-9)

    def test_unroll_registry_and_default(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        layers = [gl.GlobeLayer(synthetic_npz(Path(tmp.name) / "W.npz"))]
        k, d = 1.6, 3.0
        cam = gl.Cam(np.array([0.0, 0.0, (d - 1) * k * EARTH_KM]), np.array([0.0, 0.0, -EARTH_KM * k]), TR.fov_deg, gl.Y_AXIS, W, H)
        rays = cam.rays()
        base = gl.render_globe(cam, k, layers, rays, (20.0, 30.0))
        np.testing.assert_array_equal(base, gl.render_globe(cam, k, layers, rays, (20.0, 30.0), unroll=gl.UNROLL_AZIMUTHAL))
        self.assertFalse(np.array_equal(base, gl.render_globe(cam, k, layers, rays, (20.0, 30.0), unroll=gl.UNROLL_CYLINDRICAL)))
        with self.assertRaises(ValueError):
            gl.render_globe(cam, k, layers, rays, (20.0, 30.0), unroll="mercator")


if __name__ == "__main__":
    unittest.main()
