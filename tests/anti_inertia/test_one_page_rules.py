"""제작 규정 한 쪽(v8.0.0, 사용자 결정 2026-12-25 "양식을 만들지 말자", UF-931·D949).

규정이 다시 늘어나거나, 보관한 틀이 새 영상에 스며들면 실패한다.
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import yaml

from engine import checks
from genres.load import NEW_GENRE, archived_genre_names, is_open, load_genre, load_order, new_genre_names
from rules import RULES_PATH, RulesMergeError, load_rules, raw_rules, rules_files
from workers.prompt_loader import load_prompt, one_page_rules

REPO = Path(__file__).resolve().parents[2]
TIERS = load_rules().qa_checks.tiers

MAX_CHARS = 2600        # RULES.md 본문 — 휴대폰으로 한 번에 읽는 한 쪽. 늘리려면 사용자에게 묻는다
MAX_CORE_LINES = 700    # rules/video_rules.yaml
FORMAT_BLOCKS = {"opening", "transition", "direction_grammar", "shot_grammar", "pacing", "stage", "media_beats", "genre_prompt", "animatic",
                 "chart_world"}


def _core() -> dict:
    return yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))


class OnePageTest(unittest.TestCase):
    def test_rules_fit_one_page(self) -> None:
        body = one_page_rules()
        self.assertLessEqual(len(body), MAX_CHARS)
        self.assertEqual(re.findall(r"^### (\d)", body, re.M), list("1234567"))

    def test_core_file_holds_no_format(self) -> None:
        self.assertLessEqual(len(RULES_PATH.read_text(encoding="utf-8").splitlines()), MAX_CORE_LINES)
        self.assertEqual(sorted(FORMAT_BLOCKS & set(_core())), [])
        self.assertTrue(FORMAT_BLOCKS <= set(yaml.safe_load((REPO / "rules" / "archive.yaml").read_text(encoding="utf-8"))))

    def test_value_has_one_place(self) -> None:
        self.assertEqual([p.name for p in rules_files()], ["video_rules.yaml", "tools.yaml", "archive.yaml"])
        with tempfile.TemporaryDirectory() as d:
            for p in rules_files():
                (Path(d) / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
            a = Path(d) / "archive.yaml"
            a.write_text(a.read_text(encoding="utf-8") + "\nfonts: {sans: x}\n", encoding="utf-8")
            with self.assertRaises(RulesMergeError):
                raw_rules(Path(d) / RULES_PATH.name)

    def test_claude_md_points_here_first(self) -> None:
        s = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertLess(s.index("[RULES.md](RULES.md)"), s.index("### C0.0"))


class OpenGenreTest(unittest.TestCase):
    def test_new_project_is_open(self) -> None:
        """새 영상의 장르는 하나. 보관한 장르로 새 영상을 시작하지 않는다."""
        from orchestrator.project_manager import _write_new_order

        self.assertEqual(new_genre_names(), [NEW_GENRE])
        self.assertTrue(is_open(NEW_GENRE))
        with tempfile.TemporaryDirectory() as d:
            _write_new_order(Path(d), "해저 케이블", "")
            order = load_order(Path(d))
            self.assertEqual(order.genre, NEW_GENRE)
            _write_new_order(Path(d), "다른 제목", "")
            self.assertEqual(load_order(Path(d)).topic, "해저 케이블")   # 있는 주문은 덮어쓰지 않는다

    def test_archived_genre_projects_are_the_known_ones(self) -> None:
        """이 결정(2026-12-25) 뒤에 만든 프로젝트가 보관한 장르를 쓰면 실패."""
        known = {"budget_2027", "budget_2027_frame", "cannae_216bc", "china_tech_export_controls_2026", "diesel_road_2026", "dmz_mine_2026",
                 "gulf_china_arms_2026", "gulf_pact_2026", "hormuz-talks-2026", "intel_q3_2026", "iran_ceasefire_2026",
                 "kaliningrad-suwalki", "nvidia-chips-china-2026", "samsung_q3_2026", "showcase_geo", "us_midterms_2026", "valdai-2026",
                 *load_rules().qa_checks.retired_projects}
        used = {p.parent.name for p in (REPO / "projects").glob("*/order.yaml")
                if yaml.safe_load(p.read_text(encoding="utf-8")).get("genre") in archived_genre_names()}
        self.assertEqual(sorted(used - known), [])

    def test_stage_is_chosen_not_defaulted(self) -> None:
        from engine.direction import Direction

        doc = {"version": 1, "genre": "open", "shots": [{"at": 0, "mode": "cut", "dur": 0, "camera": {}}], "events": []}
        with self.assertRaisesRegex(ValueError, "기본 무대가 없다"):
            Direction.model_validate(doc)
        self.assertEqual(Direction.model_validate(doc | {"stage": "studio"}).main_stage(), "studio")

    def test_open_prompts_carry_no_archived_form(self) -> None:
        r, g = load_rules(), load_genre(NEW_GENRE)
        form = [*r.direction_grammar, *r.script_grammar.form_lines, *r.chart_world.grammar, *(x for v in r.genre_prompt.acts.values() for x in v)]
        for name in ("director", "revise_direction", "visual_qa", "script", "research"):
            text = load_prompt(name, r, g)
            self.assertEqual([x[:40] for x in form if x in text], [], name)
        for name in ("director", "revise_direction", "visual_qa"):
            self.assertIn(one_page_rules(), load_prompt(name, r, g))

    def test_open_order_refuses_archived_direction(self) -> None:
        """주문은 open 인데 연출이 옛 장르(또는 장르 안 적음)면 멈춘다 — 새 영상이 보관한 틀로 그려지지 않게."""
        from engine.project import ProjectError, load_project
        from orchestrator.project_manager import _write_new_order
        from tests.test_g8_animatic import synthetic_project

        with tempfile.TemporaryDirectory() as d:
            proj = synthetic_project("synthetic_timeline", Path(d) / "demo")
            _write_new_order(proj, "합성", "")
            with self.assertRaisesRegex(ProjectError, "genre: open"):
                load_project(proj, animatic=True)

    def test_archived_prompts_keep_theirs(self) -> None:
        r = load_rules()
        self.assertIn(r.direction_grammar[0], load_prompt("director", r, load_genre("geopolitics")))
        self.assertIn(r.script_grammar.form_lines[0], load_prompt("script", r, load_genre("geopolitics")))


class TierTest(unittest.TestCase):
    def test_every_hard_check_has_one_tier(self) -> None:
        ids = [*TIERS.always, *(c for t in TIERS.tool.values() for c in t.checks), *TIERS.reference]
        self.assertEqual(sorted(ids), sorted(checks.HARD))
        self.assertTrue(set(TIERS.reference_warnings) <= set(checks.WARN))

    def test_reference_checks_are_in_the_viewing_list(self) -> None:
        s = (REPO / "docs" / "VIEWING_CHECKLIST.md").read_text(encoding="utf-8")
        self.assertEqual([c for c in TIERS.reference if f"`{c}`" not in s], [])

    @staticmethod
    def _p(genre: str, events: list[dict] | None = None, stage: str = "studio", cues: list[dict] | None = None) -> NS:
        return NS(R=NS(cache={"genre": {"name": genre}, "sound_cues": cues or []}, stage=NS(name=stage)), shots=[NS(stage=stage)], events=events or [])

    def test_unused_tool_is_not_checked(self) -> None:
        sk = checks.profile_skips(self._p("open"))
        self.assertEqual(sk & set(TIERS.always), set())
        self.assertTrue(set(TIERS.reference) <= sk)
        for t in TIERS.tool.values():
            self.assertTrue(set(t.checks) <= sk)

    def test_used_tool_is_checked(self) -> None:
        cases = {"map": dict(stage="mercator"), "chart": dict(events=[{"type": "series"}]), "card": dict(events=[{"type": "photo"}]),
                 "war": dict(cues=[{"kind": "battle"}])}
        self.assertEqual(set(cases), set(TIERS.tool))
        for name, kw in cases.items():
            p = self._p("open", **kw)
            self.assertIn(name, checks.used_tools(p))
            self.assertEqual(set(TIERS.tool[name].checks) & checks.profile_skips(p), set(), name)
        self.assertIn("chart", checks.used_tools(self._p("open", [{"type": "panel", "kind": "dual_line"}])))
        self.assertIn("chart", checks.used_tools(self._p("open", [{"type": "primitive", "id": "dot_plot"}])))

    def test_archived_genre_keeps_every_check(self) -> None:
        for g in archived_genre_names():
            self.assertEqual(checks.profile_skips(self._p(g)), set(), g)

    def test_tool_names_are_real(self) -> None:
        reg = load_rules().registries
        for t in TIERS.tool.values():
            u = t.used_when
            self.assertTrue(set(u.stages) <= set(reg.stages) and set(u.events) <= set(reg.event_types) and set(u.panels) <= set(reg.panel_kinds)
                            and set(u.primitives) <= set(reg.primitives) and set(u.cues) <= set(reg.sound_cue_kinds))


class PhotoReasonTest(unittest.TestCase):
    """찾아 둔 사진을 빼면 이유를 적는다(RULES.md 5-3). 분당 할당은 없다."""

    def _errors(self, passed: int, reason: str | None) -> list[str]:
        from script import media_table as M  # noqa: N812

        row = M.MediaRow(sid="a_0", text="x", claims=[], article_sources=[], article_mids=[], article_unregistered=[], article_trigger=None,
                         photo_candidate=True, photo_trigger="x", found=passed, passed=passed, searches=1, selected="", reason=reason,
                         article_note=None, press_quote=None)
        with mock.patch.object(M, "_script"), mock.patch.object(M, "build_rows", return_value=([row], NS(project_photo=None))), \
                mock.patch("genres.load.project_genre", return_value=(NS(genre="open"), True)):
            return M.media_table(Path("x"), total_sec=600.0).errors

    def test_found_photo_left_out_needs_reason(self) -> None:
        self.assertEqual(len(self._errors(2, None)), 1)
        self.assertEqual(self._errors(2, "같은 장면 사진이 겹친다"), [])

    def test_no_quota(self) -> None:
        self.assertEqual(self._errors(0, None), [])


if __name__ == "__main__":
    unittest.main()
