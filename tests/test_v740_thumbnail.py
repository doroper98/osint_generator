"""썸네일 = 제목 카드 프레임 + 안쪽 액자선, 완성본과 함께 나온다 (v7.4.0 사용자 의견 UF-923·UF-924, D938 · 규약 정본 CLAUDE.md C13).

사용자 원문(2026-11-17): "썸네일 이미지도 같이 줘. 제목이 표시 되는 이미지있지? 그거면 될거 같아. 그리고 내가 옅은 테두리를 썸네일로 하기로 규약을 정한거 같은데."
· "저 이미지 외곽 테두리가 아니라 이미지 외곽에서 몇 px 들어와서 그려지는 고급진 테두리를 말하느거잖아"
1차 전달본은 선을 이미지 맨 가장자리에 붙여 그렸다(UF-924) — 가장자리 화소가 바뀌면 이 시험이 실패한다.
"""

from __future__ import annotations

import inspect
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import cairo
import numpy as np
from pydantic import ValidationError

from engine import fullcards, thumbnail
from rules import load_rules
from schemas.rules_models import ThumbnailBorder

T = load_rules().thumbnail
W, H = 1280, 720
K = H / 480   # 설계 px → 720p


def _white() -> cairo.ImageSurface:
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(1, 1, 1)
    c.paint()
    return s


def _px(s: cairo.ImageSurface) -> np.ndarray:
    """밝기(0~1) H×W."""
    a = np.ndarray((H, W, 4), np.uint8, s.get_data())
    return a[:, :, :3].mean(axis=2) / 255


class FrameLineTest(unittest.TestCase):
    """2026-12-05 중간선거 트랙 병합 — 선은 CLAUDE.md C13 규약(금빛 얇은 선, engine.fullcards.draw_gold_border)으로 하나가 됐다.
    밝은 타이틀 카드(새 영상) 위에서 쓰는 skin_gold 로 흰 바탕에 그려 본다."""

    def setUp(self) -> None:
        self.s = _white()
        ctx = cairo.Context(self.s)
        ctx.translate(-0.5, 0)   # output_profile final 과 같은 장치 변환(pad_x −0.5, k 1.5)
        ctx.scale(K, K)
        fullcards.draw_gold_border(ctx, T.border, 1.0, tuple(T.themes[T.theme_fallback].skin_gold))
        self.s.flush()
        self.inset, self.lw = T.border.inset * K, T.border.width * K
        self.px = _px(self.s)

    def test_line_is_inset_from_the_image_edge(self) -> None:
        """UF-924 — 이미지 맨 가장자리에는 아무것도 그리지 않는다. 선(옅은 번짐 포함)은 가장자리에서 inset 만큼 안쪽에 있다."""
        m = int(self.inset - T.border.glow_width * K / 2) - 1
        self.assertGreaterEqual(m, 8, "선이 가장자리에 너무 붙었다")
        for band in (self.px[:m, :], self.px[-m:, :], self.px[:, :m], self.px[:, -m:]):
            self.assertEqual(float(band.min()), 1.0, "가장자리 띠에 선이 그려졌다(가장자리 테두리 — UF-924)")

    def test_line_runs_on_all_four_sides(self) -> None:
        c = int(round(self.inset))
        for name, v in {"위": self.px[c, W // 2], "아래": self.px[H - 1 - c, W // 2], "왼": self.px[H // 2, c], "오른": self.px[H // 2, W - 1 - c]}.items():
            self.assertLess(float(v), 0.9, f"{name}쪽 선이 없다")

    def test_line_is_fine_and_faint(self) -> None:
        """가는 선 한 줄(짙은 화소 4줄 이하) + 옅은 번짐, 안쪽 화면은 건드리지 않는다."""
        col = self.px[:, W // 2]
        core = np.flatnonzero(col[:H // 2] < 0.9)
        self.assertLessEqual(len(core), 4, "선이 굵다(가는 선 한 줄)")
        self.assertGreater(float(col.min()), 0.5, "선이 진하다(옅은 금빛 선)")
        self.assertEqual(float(self.px[H // 2, W // 2]), 1.0, "선 안쪽 화면을 건드렸다")

    def test_schema_refuses_an_edge_border(self) -> None:
        ok = T.border.model_dump()
        for bad in ({"inset": 0}, {"inset": 4}, {"width": 4.0}, {"alpha": 1.5}):
            with self.assertRaises(ValidationError, msg=str(bad)):
                ThumbnailBorder.model_validate({**ok, **bad})


class TitleFrameTest(unittest.TestCase):
    def test_time_is_inside_the_title_card(self) -> None:
        cards = [NS(kind="title", t0=31.27, t1=36.87), NS(kind="end", t0=486.9, t1=497.9)]
        t = thumbnail.title_time(cards)
        self.assertTrue(31.27 + 1.0 < t < 36.87 - 1.0, "등장·퇴장 구간을 피한 가운데 시각이어야 한다")
        self.assertIsNone(thumbnail.title_time(cards[1:]))

    def test_make_writes_the_title_frame_with_the_line(self) -> None:
        import engine.project as ep  # noqa: PLC0415
        import engine.render as er  # noqa: PLC0415

        seen: dict = {}

        def fake_frame(P, i, thumb):  # noqa: ANN001, ANN202, N803
            seen["i"], seen["thumb"] = i, dict(thumb)
            s = _white()
            ctx = cairo.Context(s)
            ctx.translate(-0.5, 0)
            ctx.scale(K, K)
            fullcards.draw_gold_border(ctx, thumb["border"], 1.0, tuple(thumb["theme"].skin_gold))   # 렌더러가 카드와 함께 그리는 선
            s.flush()
            thumb["drawn"] = {"lines": ["제목"], "size": 73.6, "shift_px": 0.0}
            return s, bytearray(s.get_data())

        with tempfile.TemporaryDirectory() as d:
            proj = Path(d)
            plan = NS(cards=[NS(kind="title", t0=10.0, t1=15.0)])
            P = NS(n_frames=24 * 60, plan=NS(title="제목"), R=NS(out=NS(name="720p")))  # noqa: N806
            with mock.patch.object(ep, "load_plan", return_value=plan), mock.patch.object(ep, "load_project", return_value=P) as lp, \
                    mock.patch.object(er, "render_frame", side_effect=fake_frame):
                rec = thumbnail.make(proj)
            self.assertTrue(rec["written"] and (proj / "out" / thumbnail.FILE).exists())
            self.assertEqual(seen["i"], int((10.0 + 5.0 * T.title_at) * 24))
            self.assertEqual(lp.call_args.kwargs["out"].name, "720p", "완성본 해상도로 그린다")
            self.assertEqual(rec["size"], [W, H])
            self.assertGreaterEqual(rec["border"]["inset"], 8)
            self.assertEqual(seen["thumb"]["scale"], T.title_scale)   # C13 — 제목 title_scale 배
            self.assertTrue((proj / "out" / "thumbnail.jpg").exists(), "jpg(≤ 2 MB) — 전달 패키지가 싣는다")
            got = cairo.ImageSurface.create_from_png(str(proj / "out" / thumbnail.FILE))
            self.assertLess(float(_px(got).min()), 0.97, "저장한 파일에 액자선이 없다")

    def test_no_title_card_is_reported_not_skipped_silently(self) -> None:
        import engine.project as ep  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as d:
            proj = Path(d)
            (proj / "out").mkdir()
            (proj / "out" / thumbnail.FILE).write_bytes(b"old")
            with mock.patch.object(ep, "load_plan", return_value=NS(cards=[])):
                rec = thumbnail.make(proj)
            self.assertFalse(rec["written"])
            self.assertIn("제목 카드 없음", rec["reason"])
            self.assertFalse((proj / "out" / thumbnail.FILE).exists(), "지난 실행의 썸네일이 남았다")


class DeliveryWiringTest(unittest.TestCase):
    def test_mux_makes_the_thumbnail_with_the_final_video(self) -> None:
        """UF-923 — 썸네일은 완성본을 만드는 단계(engine.mux)가 같이 만든다. 따로 부르는 것을 잊어 전달물에서 빠지지 않게."""
        from engine import mux  # noqa: PLC0415

        src = inspect.getsource(mux.main)
        self.assertIn("make_thumbnail(proj)", src)
        self.assertIn('prov["thumbnail"]', src)
        self.assertIn("[thumbnail-skipped]", src)
        self.assertIn('"thumbnail": str(outd / THUMB_FILE)', src)

    def test_workflow_lists_the_thumbnail_as_a_deliverable(self) -> None:
        wf = (Path(__file__).resolve().parents[1] / "WORKFLOWS.md").read_text(encoding="utf-8")
        self.assertIn("out/thumbnail.png", wf)


if __name__ == "__main__":
    unittest.main()


class RenderFrameThumbWiringTest(unittest.TestCase):
    """2026-12-05 main 병합 — render_frame(P, i, thumb) 가 무대 전환 분기(_render_frame)까지 thumb 를 넘긴다.
    자동 병합이 thumb 를 떨어뜨려 NameError 가 났던 자리(시험의 fake_frame 은 render_frame 을 대신해 못 잡았다)."""

    def test_every_render_path_passes_thumb(self) -> None:
        import ast
        import inspect

        from engine import render

        self.assertIn("thumb", inspect.signature(render._render_frame).parameters)
        tree = ast.parse(inspect.getsource(render.render_frame))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "_render_frame"]
        self.assertGreaterEqual(len(calls), 3)
        for c in calls:
            self.assertTrue(any(isinstance(a, ast.Name) and a.id == "thumb" for a in c.args)
                            or any(k.arg == "thumb" for k in c.keywords), ast.unparse(c))
