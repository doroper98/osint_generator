"""석고 부조 지구본(UF-925·D939) — sketch.missile.globe.render_globe 모양 + 원시 층 계약 + 규칙·장면 소스.

빠른 시험: 합성 원시 층(경도 0° 서쪽 = 육지, 동쪽 = 바다), 작은 화면, 타일·네트워크 없음.
1. 육지가 바다보다 밝다 · 배경이 검정이 아닌 청록 · 해안 그림자(육지 오른쪽 아래 바다가 그림자 없을 때보다 어둡다)
   · 비네팅 없음(배경 같은 행 왼쪽·오른쪽 끝이 같다 — 세로 그라데이션만) · 별이 씨앗 고정으로 재현된다.
2. npz 가 없으면 load_textures 가 FileNotFoundError(메시지에 굽는 명령) — 옛 티어 PNG 로 넘어가지 않는다(P6).
3. 규칙 sketch.globe.look 이 로드되고 지운 옛 키가 스키마에 없다(P2).
4. globe_scene 소스에 CARD_BG 가 없고 panel_radius = 0(직각, C0.0 §3).
5. 3D 날짜는 2D 장면과 같은 설계 좌표계에서 그린다(교차 전환에서 날짜가 겹쳐 보이지 않게).
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from rules import load_rules
from schemas.rules_models import SketchGlobe
from sketch.common.geodesy import EARTH_KM
from sketch.missile import globe as gl
from sketch.missile.globe_tex import look_path
from tests.anti_inertia._ast_util import REPO

W, H = 480, 360
CEN = (0.0, 0.0)
PPD = 2
OLD_KEYS = ("light", "shade", "rim_pow", "rim_rgb", "rim_alpha", "space_rgb", "atmos_rgb", "atmos_alpha", "atmos_height",
            "atmos_pow", "panel_alpha")


def synthetic_npz(path: Path) -> Path:
    """전 지구 합성 층: 경도 < 0 = 육지(고도 500 m), 그 밖 = 바다(수심 3000 m). hillshade = 해 고도의 sin(평지)."""
    lon0, lon1, lat0, lat1 = -180.0, 180.0, -80.0, 80.0
    w = int((lon1 - lon0) * PPD)
    h = int(round((gl.ym(lat1) - gl.ym(lat0)) * PPD))
    lon = lon0 + (np.arange(w) + 0.5) / PPD
    land = np.repeat(np.where(lon < 0, 255, 0).astype(np.uint8)[None, :], h, axis=0)
    flat = np.full((h, w), round(math.sin(math.radians(gl.LOOK.sun[1])) * 255), np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, land=land, elev=np.where(land > 0, 500, 0).astype(np.int16),
                        depth=np.where(land > 0, 0, 3000).astype(np.int16), hs_land=flat, hs_sea=flat,
                        lon0=lon0, lon1=lon1, lat0=lat0, lat1=lat1, ppd=float(PPD), z=0)
    return path


def camera() -> gl.Cam:
    """구 반지름 ≈ 화면 높이 35% 정면 시점."""
    fov = 30.0
    f = (W / 2) / math.tan(math.radians(fov) / 2)
    dist = EARTH_KM / math.sin(math.atan(0.35 * H / f))
    return gl.Cam(np.array([0.0, 0.0, dist - EARTH_KM]), np.array([0.0, 0.0, -EARTH_KM]), fov, gl.Y_AXIS, W, H)


def lum(a: np.ndarray) -> float:
    return float(np.asarray(a, float).mean())


class GlobeLookRenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.layers = [gl.GlobeLayer(synthetic_npz(Path(cls._tmp.name) / "W.npz"))]
        cls.cam = camera()
        cls.img = cls.render()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    @classmethod
    def render(cls, look=None) -> np.ndarray:   # noqa: ANN001
        with mock.patch.object(gl, "LOOK", look or gl.LOOK):
            return gl.render_globe(cls.cam, 1.0, cls.layers, cls.cam.rays(), CEN).astype(int)

    def test_land_brighter_than_sea(self) -> None:
        cy, cx, r = H // 2, W // 2, int(0.35 * H)
        land = self.img[cy - 5:cy + 5, cx - r // 2 - 5:cx - r // 2 + 5]
        sea = self.img[cy - 5:cy + 5, cx + r // 2 - 5:cx + r // 2 + 5]
        self.assertGreater(lum(land), lum(sea) + 20, (land.mean((0, 1)), sea.mean((0, 1))))
        self.assertGreater(land[..., 0].mean(), land[..., 2].mean())   # 따뜻한 회분홍(R > B)

    def test_background_deep_teal_not_black(self) -> None:
        bg = self.img[:4, :4].reshape(-1, 3).mean(0)
        self.assertGreater(bg[1], bg[0])
        self.assertGreater(bg[2], bg[0])
        self.assertGreater(bg.sum(), 60, bg)

    def test_coast_shadow(self) -> None:
        """해안(경도 0° = 화면 가운데 세로선) 오른쪽 아래 바다가 그림자를 끈 그림보다 어둡다."""
        off = self.render(gl.LOOK.model_copy(update={"coast_shadow": gl.LOOK.coast_shadow.model_copy(update={"alpha": 0.0})}))
        sc = H / load_rules().sketch.globe.px_ref_height
        x = W // 2 + int(round(gl.LOOK.coast_shadow.dx * sc)) + 1
        y = H // 2
        self.assertLess(lum(self.img[y - 2:y + 3, x - 1:x + 2]), lum(off[y - 2:y + 3, x - 1:x + 2]) - 8)
        far = W // 2 + int(0.35 * H * 0.6)
        self.assertAlmostEqual(lum(self.img[y, far]), lum(off[y, far]), delta=2)   # 해안에서 먼 바다는 그대로

    def test_no_vignette(self) -> None:
        dark = self.render(gl.LOOK.model_copy(update={"stars": gl.LOOK.stars.model_copy(update={"count": 0})}))
        for y in (0, H // 4, H - 1):
            np.testing.assert_array_equal(dark[y, 0], dark[y, -1])
        self.assertGreater(lum(dark[0]), lum(dark[-1]))   # 위 → 아래 세로 그라데이션(top_rgb 가 더 밝다)

    def test_stars_reproducible(self) -> None:
        np.testing.assert_array_equal(self.img, self.render())
        dark = self.render(gl.LOOK.model_copy(update={"stars": gl.LOOK.stars.model_copy(update={"count": 0})}))
        self.assertGreater(int((self.img != dark).any(axis=2).sum()), 0, "별이 하나도 그려지지 않았다")


class GlobeLayerContractTest(unittest.TestCase):
    def test_missing_npz_raises(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base_W_8.png").write_bytes(b"")   # 옛 PNG 가 있어도 쓰지 않는다
            with self.assertRaises(FileNotFoundError) as cm:
                gl.load_textures(Path(d), Path(d))
        self.assertIn("sketch.missile.globe_tex", str(cm.exception))

    def test_look_path(self) -> None:
        self.assertEqual(look_path(Path("a"), "K"), Path("a") / "globe_look" / "K.npz")


class GlobeLookRulesTest(unittest.TestCase):
    def test_look_loaded_old_keys_gone(self) -> None:
        g = load_rules().sketch.globe
        self.assertGreater(g.look.stars.count, 0)
        self.assertEqual(len(g.look.panel_rgba), 4)
        for k in OLD_KEYS:
            self.assertNotIn(k, SketchGlobe.model_fields, k)

    def test_scene_panel_square_no_card_bg(self) -> None:
        src = (REPO / "sketch" / "missile" / "globe_scene.py").read_text(encoding="utf-8")
        self.assertNotIn("CARD_BG", src)
        self.assertEqual(load_rules().sketch.globe.panel_radius, 0)

    def test_date_drawn_in_design_space_like_2d(self) -> None:
        """3D 날짜는 2D 장면과 같은 설계 좌표계(W_OUT − x_right, 설계 글자 크기)에서 그린다 — 장치 px 로 직접 그리면 글자 폭이
        달라져 교차 전환 동안 두 날짜가 어긋나 겹쳐 보인다(감독 판정 2026-12-05, 옛 화면부터 있던 흠)."""
        src3 = (REPO / "sketch" / "missile" / "globe_scene.py").read_text(encoding="utf-8")
        src2 = (REPO / "sketch" / "missile" / "scene.py").read_text(encoding="utf-8")
        at = "W_OUT - B.x_right"
        self.assertIn("text(ctx, self.spec.date, " + at, src2)
        self.assertIn("text(ctx, sp.date, " + at + ", B.y, B.size,", src3)
        self.assertNotIn("self.out.width - B.x_right", src3)


if __name__ == "__main__":
    unittest.main()
