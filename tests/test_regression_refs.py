"""v7.4.0 back_and_forth D-0311 — 회귀 기준 면제(qa_checks.regression_refs)는 폴더 이름이 아니라 프로젝트 id 로 판정한다.

g8 합성 사본(폴더 demo)이 시간축 시험 입력의 면제를 못 받아 콘티 판 셋업이 hard 로 막히던 것(R-0289 §6)을 고친다.
면제는 hard 만 — 검사는 돌고 줄은 provenance regression_waived 에 남는다(D-0251·D-0271 원칙).
"""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace as NS

from engine import checks
from engine.direction import load_direction_doc

REPO = Path(__file__).resolve().parents[1]
QA = checks.QA


def _P(folder: str, pid: str | None) -> NS:  # noqa: N802
    return NS(root=Path("/x") / folder, R=NS(cache={} if pid is None else {"project_id": pid}))


class RegressionRefsTest(unittest.TestCase):
    def test_scope_fixed(self) -> None:
        """범위 고정 — 회귀 기준 둘(골든·엔진 데모)만. 새 영상·쇼케이스는 넣지 않는다."""
        self.assertEqual(sorted(QA.regression_refs), ["hormuz_korea", "synthetic_timeline"])
        self.assertEqual(sorted(QA.regression_ref_checks), ["axis_empty_band", "badge_hold", "basemap_upscale", "chart_only_run", "chart_overload", "element_gap", "element_hold", "map_cover_share", "map_event_covered", "map_opening", "map_still", "media_density", "media_overlap", "media_sentence_span", "panel_part_hold", "photo_subject_background", "photo_subject_unmatched", "plot_height", "screen_wording", "spoken_number_visible", "text_restates_narration"])   # screen_wording = 2026-12-05 중간선거 트랙 병합(옛 script_vocab.wording_exempt_projects 면제를 회귀 기준 기록으로 옮김 — 골든 문장의 화면 금칙어 기록만). chart_overload = v7.4.0 D-0344(fed 데모 기록만). map_event_covered = v7.4.0 D-1000 S3(골든 2건 기록만). basemap_upscale = v7.4.0 D-0357(전쟁사 전파 묶음 f700a5d0, 골든 기록만). panel_part_hold·map_still = v7.4.0 UF-917·UF-920(D936, 골든·데모 기록만 — 규칙 파일 같은 줄 주석)
        self.assertTrue(set(QA.regression_ref_checks) <= set(checks.HARD))

    def test_project_id_beats_folder_name(self) -> None:
        self.assertEqual(checks.regression_ref(_P("demo", "synthetic_timeline")), "synthetic_timeline")   # 합성 사본
        self.assertIsNone(checks.regression_ref(_P("hormuz_korea", "showcase_geo")))                    # id 가 이긴다
        self.assertEqual(checks.regression_ref(_P("hormuz_korea", None)), "hormuz_korea")               # 폴더 이름 폴백

    def test_waive_moves_lines_to_cache(self) -> None:
        P = _P("demo", "synthetic_timeline")  # noqa: N806
        self.assertEqual(checks.waive_regression(P, "plot_height", ["[plot-height] x"]), [])
        self.assertEqual(P.R.cache["regression_waived"], {"plot_height": ["[plot-height] x"]})
        self.assertEqual(checks.waive_regression(P, "glyphs", ["[glyph] y"]), ["[glyph] y"])          # 목록 밖 검사는 그대로
        self.assertEqual(checks.waive_regression(_P("x", "showcase_geo"), "plot_height", ["z"]), ["z"])   # 새 영상은 면제 없음

    def test_regression_directions_carry_id(self) -> None:
        for pid in QA.regression_refs:
            src = REPO / "tests" / "fixtures" / pid if pid == "synthetic_timeline" else REPO / "projects" / pid
            self.assertEqual(load_direction_doc(src / "direction.yaml").project_id, pid)


if __name__ == "__main__":
    unittest.main()
