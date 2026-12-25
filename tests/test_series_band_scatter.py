"""series band(범위 띠)·month_last 변환 (v4.4.0, back_and_forth D-0090 작업 2·8, docs/handoff/20 §5.1·§5.2).

값은 시험 전용 합성 시리즈(tests/fixtures/series, UF-930). 실제 통화정책 레코드 대조는 tests/test_monetary_records.py(그림 없음)."""

from __future__ import annotations

import unittest
from datetime import date

from pydantic import ValidationError

from data.series import apply_transform, load_series
from engine.layers.series import band_pairs, lane_range, record_ids, source_line, value_text
from engine.project import ProjectError
from engine.registry import RegistryError, validate_events
from tests.test_series_layer import FED, draw, near, setup

BAND = {"type": "series", "t0": 0.0, "t1": 20.0, "lane": "lane_a", "series_id": "SYNTH_LO", "upper_id": "SYNTH_HI",
        "style": "band", "grow": False, "col": "amber"}


class MonthLastTest(unittest.TestCase):
    def test_last_observation_of_month(self) -> None:
        raw = [(date(2024, 1, 2), 5.5), (date(2024, 1, 31), 5.25), (date(2024, 2, 1), None), (date(2024, 2, 15), 5.0),
               (date(2024, 3, 3), None)]
        vals, miss = apply_transform("month_last", raw, date(2024, 1, 1))
        self.assertEqual(vals, [(date(2024, 1, 1), 5.25), (date(2024, 2, 1), 5.0)])
        self.assertEqual(miss, [date(2024, 3, 1)])   # 관측 없는 달 = 빈 날짜(채우지 않는다)

class BandEventTest(unittest.TestCase):
    def test_upper_id_rules(self) -> None:
        validate_events([BAND])
        for bad in ({**BAND, "upper_id": None}, {**FED, "upper_id": "SYNTH_HI"}, {**BAND, "upper_id": "SYNTH_LO"}):
            with self.subTest(bad=bad), self.assertRaises((RegistryError, ValidationError, ValueError)):
                validate_events([bad])

    def test_record_ids_and_range(self) -> None:
        ev = validate_events([BAND])
        self.assertEqual(record_ids(ev[0]), ["SYNTH_LO", "SYNTH_HI"])
        lo, hi = lane_range(ev, "lane_a")
        self.assertEqual(lo, 0.0)
        self.assertGreaterEqual(hi, max(v for _, v in load_series("SYNTH_HI").values))   # v7.4.0 D-0263 — fit: 위 끝은 눈금으로 올림(데이터 최소 ≥ 0 이라 아래 끝 0)

    def test_value_text_and_source(self) -> None:
        ev = validate_events([BAND])[0]
        self.assertEqual(value_text(ev, 3.75, "%", 4.0), "3.75–4%")
        self.assertEqual(source_line(ev).count("기준"), 1)   # 같은 출처·기준 시점은 한 번만

    def test_band_renders_fill(self) -> None:
        st, ev, R, cams = setup([BAND])
        _, img, drawn = draw(st, ev, R, cams[0], 10.0)
        self.assertGreater(near(img, "amber", 120).sum(), 500)
        self.assertTrue(any("–" in s and s.endswith("%") for s in drawn))

    def test_mismatched_dates_fail(self) -> None:
        ev = validate_events([{**BAND, "series_id": "SYNTH_STEP"}])[0]   # SYNTH_STEP 는 2026-08 까지, 상한은 2026-09
        with self.assertRaises(ValueError):
            band_pairs(ev)
        with self.assertRaises(ProjectError):
            setup([{**BAND, "series_id": "SYNTH_STEP"}])


if __name__ == "__main__":
    unittest.main()


class ColorByChangeTest(unittest.TestCase):
    """v4.4.0 D-0091 ② — color_by change: 레코드 값 변화 → hike·cut·hold(코드 계산), 기본 fixed 는 기존 그대로."""

    def test_regimes(self) -> None:
        from engine.layers.series import regimes  # noqa: PLC0415

        v = [(date(2024, m, 1), x) for m, x in zip(range(1, 13), [5, 5, 5.25, 5.25, 5.25, 5.25, 5.25, 5.25, 5.25, 5, 5, 5])]
        self.assertEqual(regimes(v, 6), ["hold", "hold"] + ["hike"] * 6 + ["hold", "cut", "cut", "cut"])
        gap = [(date(2024, 1, 1), 5.0), (date(2024, 3, 1), 4.0)]   # 끊긴 뒤는 비교하지 않는다(보간 금지)
        self.assertEqual(regimes(gap, 6), ["hold", "hold"])

    def test_default_fixed_and_colors_drawn(self) -> None:
        from engine.style import C  # noqa: PLC0415

        self.assertEqual(validate_events([BAND])[0]["color_by"], "fixed")
        st, ev, R, cams = setup([{**BAND, "color_by": "change"}])
        R.cache["genre"] = {"name": "macro_monetary"}
        _, img, _ = draw(st, ev, R, cams[0], 10.0)
        import numpy as np  # noqa: PLC0415

        from engine.primitives import semantic_rgba  # noqa: PLC0415
        from genres.load import load_genre  # noqa: PLC0415

        sem = load_genre("macro_monetary").color_semantics
        for k in ("hike", "cut"):
            rgb = np.array(semantic_rgba(sem[k])[:3]) * 255
            self.assertGreater((np.abs(img - rgb).sum(axis=2) < 60).sum(), 20, k)
        self.assertLess(near(img, "amber", 40).sum(), 20)   # 한 색(col)으로 칠하지 않는다
        self.assertIn("amber", C)

    def test_missing_semantics_is_error(self) -> None:
        st, ev, R, cams = setup([{**BAND, "color_by": "change"}])
        R.cache["genre"] = {"name": "geopolitics"}
        with self.assertRaises(ValueError):
            draw(st, ev, R, cams[0], 10.0)
