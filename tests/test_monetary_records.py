"""통화정책 실제 레코드(data/series 의 FEDFUNDS·DFEDTARL·DFEDTARU·SEP)의 값·날짜·원자료 대조.

금리를 주제로 한 영상을 사용자가 주문할 때 쓰는 자료가 맞는지 숫자로만 본다 — 그리거나 렌더하지 않는다.
시험 그림·예제·시연에 이 레코드를 쓰는 것은 금지다(UF-906·UF-930, tests/anti_inertia/test_demo_no_rate_chart.py). 이 파일은 그 허용 목록에 있다.
"""

from __future__ import annotations

import copy
import tempfile
import unittest
from datetime import date
from pathlib import Path

import yaml
from pydantic import ValidationError

from data.series import SeriesError, load_series, load_series_file, sep_dots
from schemas.data_models import SeriesRecord


class TargetRangeRecordTest(unittest.TestCase):
    def test_committed_target_range(self) -> None:
        lo, hi = load_series("DFEDTARL"), load_series("DFEDTARU")
        self.assertEqual(lo.transform.op, "raw")   # v7.4.0 D-0326(UF-200) — 일별 원자료(발효일 계단). 옛 month_last 는 달 첫날로 당겨 그렸다
        self.assertEqual([d for d, _ in lo.values], [d for d, _ in hi.values])
        self.assertTrue(all(b - a == 0.25 for (_, a), (_, b) in zip(lo.values, hi.values)))   # 목표 범위 폭 0.25%p

    def test_band_daily_effective_dates(self) -> None:
        lo, hi = load_series("DFEDTARL"), load_series("DFEDTARU")
        self.assertEqual((lo.frequency, lo.transform.op), ("daily", "raw"))
        v = dict(lo.values)
        self.assertEqual((v[date(2025, 10, 29)], v[date(2025, 10, 30)]), (4.0, 3.75))   # 발효일 10/30
        self.assertEqual((v[date(2025, 12, 10)], v[date(2025, 12, 11)]), (3.75, 3.5))   # 발효일 12/11
        self.assertEqual(load_series("FEDFUNDS").within, ["DFEDTARL", "DFEDTARU"])
        self.assertTrue(all(r.grain for r in (lo, hi, load_series("FEDFUNDS"))))


class ScatterRecordTest(unittest.TestCase):
    def test_committed_sep(self) -> None:
        r = load_series("SEP_20260916")
        self.assertEqual(r.kind, "scatter")
        self.assertEqual([c.label for c in r.columns], ["2026", "2027", "2028", "2029", "Longer run"])
        self.assertEqual(r.column("2026").median(), 4.125)
        self.assertEqual(len(r.column("2026").values), 18)
        self.assertEqual(r.as_of_label(), "2026년 9월 기준")

    def test_sep_dots_parser(self) -> None:
        html = ("<p>Figure 2. x</p><table><tr><th>Midpoint</th><th>2026</th><th>Longer run</th></tr>"
                "<tr><td>4.125</td><td>2</td><td></td></tr><tr><td>3.000</td><td>1</td><td>3</td></tr></table>")
        self.assertEqual(sep_dots(html), [{"label": "2026", "values": [3.0, 4.125, 4.125]}, {"label": "Longer run", "values": [3.0, 3.0, 3.0]}])
        with self.assertRaises(SeriesError):
            sep_dots("<table></table>")

    def test_scatter_shape_rules(self) -> None:
        base = load_series("SEP_20260916").model_dump(mode="json")
        for over in ({"values": [["2026-09-01", 1.0], ["2026-10-01", 2.0]]}, {"frequency": "monthly"}, {"released": None},
                     {"as_of": "2026-08"}, {"columns": []}):
            with self.subTest(over=over), self.assertRaises(ValidationError):
                SeriesRecord.model_validate({**base, **over})
        bad = copy.deepcopy(base)
        bad["columns"][0]["values"] = list(reversed(bad["columns"][0]["values"]))
        with self.assertRaises(ValidationError):
            SeriesRecord.model_validate(bad)

    def test_raw_reapply_detects_edit(self) -> None:
        src = Path(load_series_file.__code__.co_filename).parent / "series"
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "raw").mkdir()
            for rel in ("SEP_20260916.yaml", "SEP_20260916.csv", "raw/SEP_20260916.htm"):
                (d / rel).write_bytes((src / rel).read_bytes())
            load_series_file(d / "SEP_20260916.yaml")
            lines = (d / "SEP_20260916.csv").read_text(encoding="utf-8").splitlines()
            lines[1] = lines[1].replace("4.125", "4.25", 1) if "4.125" in lines[1] else lines[1].rsplit(",", 1)[0] + ",9.0"
            (d / "SEP_20260916.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(SeriesError):
                load_series_file(d / "SEP_20260916.yaml")

    def test_yaml_must_not_hold_values(self) -> None:
        src = Path(load_series_file.__code__.co_filename).parent / "series"
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            raw = yaml.safe_load((src / "SEP_20260916.yaml").read_text(encoding="utf-8"))
            raw["columns"] = [{"label": "2026", "values": [1.0]}]
            (d / "SEP_20260916.yaml").write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
            (d / "SEP_20260916.csv").write_bytes((src / "SEP_20260916.csv").read_bytes())
            with self.assertRaises(SeriesError):
                load_series_file(d / "SEP_20260916.yaml")


class OfficialPhotoRecordTest(unittest.TestCase):
    def test_registry_photos_are_pdm(self) -> None:
        from engine.media_registry import load_media_registry  # noqa: PLC0415

        reg = load_media_registry()
        for mid in ("fed_presser_0916", "fed_presser_0916_b", "fed_presser_0729"):
            self.assertEqual(reg[mid].license, "Public Domain Mark")
            self.assertTrue(reg[mid].url.startswith("https://www.flickr.com/photos/federalreserve/"))


if __name__ == "__main__":
    unittest.main()
