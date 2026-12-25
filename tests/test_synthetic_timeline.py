"""시간축 시험용 합성 입력(tests/fixtures/synthetic_timeline) 점검 — v7.4.0 UF-930(사용자 "기준금리 영상으로 뭘 테스트 하는데 그거 하지 말라고").

옛 금리 데모(projects/fed_timeline_demo)가 맡던 엔진 시험 입력 자리다. 영상이 아니다: 주제가 없고, 값은 합성이고, 배포하지 않는다.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from data.series import load_series
from engine.direction import load_direction_doc
from engine.retired import RetiredProjectError, refuse_retired
from rules import load_rules
from script.lint import lint
from script.schema import Script

REPO = Path(__file__).resolve().parent.parent
FX = REPO / "tests" / "fixtures" / "synthetic_timeline"
SYN = load_rules().data.synthetic


class SyntheticInputTest(unittest.TestCase):
    def test_direction_covers_timeline(self) -> None:
        d = load_direction_doc(FX / "direction.yaml")
        self.assertEqual((d.project_id, d.main_stage()), ("synthetic_timeline", "timeline"))
        self.assertEqual({e["series_id"] for e in d.events if e["type"] == "series"}, {"SYNTH_STEP", "SYNTH_LINE"})
        self.assertEqual(sum(e["type"] == "marker" for e in d.events), 6)
        self.assertTrue(all("value" not in e and "values" not in e for e in d.events))   # 값은 레코드에서만

    def test_script_loads_and_refs_exist(self) -> None:
        sc = Script.model_validate(yaml.safe_load((FX / "script.yaml").read_text(encoding="utf-8")))
        refs = {s for c in sc.scenes for x in c.sentences for s in x.sources}
        self.assertEqual(refs, {"series:SYNTH_STEP", "series:SYNTH_LINE"})
        self.assertFalse([i for i in lint(sc).errors if i.kind == "series-value-mismatch"])

    def test_every_synthetic_record_says_so(self) -> None:
        """화면 출처 줄에 실제 자료가 아님이 그대로 찍힌다."""
        ids = sorted(p.stem for p in (REPO / SYN.dir).glob("*.yaml"))
        self.assertTrue(ids)
        for sid in ids:
            r = load_series(sid)
            self.assertTrue(sid.startswith(SYN.prefix))
            self.assertEqual((r.source_kind, r.license), ("synthetic", "synthetic"))
            self.assertIn("실제 자료 아님", r.source)


class RefuseTest(unittest.TestCase):
    def test_retired_projects_refused(self) -> None:
        for pid in load_rules().qa_checks.retired_projects:
            with self.subTest(pid=pid), self.assertRaisesRegex(RetiredProjectError, "retired-project"):
                refuse_retired(REPO / "projects" / pid)

    def test_renamed_copy_still_refused(self) -> None:
        """폴더 이름을 바꿔 베껴도 연출의 project_id 로 잡는다."""
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "copy"
            d.mkdir()
            (d / "direction.yaml").write_text("version: 1\nproject_id: fed_timeline_demo   # 사본\n", encoding="utf-8")
            with self.assertRaises(RetiredProjectError):
                refuse_retired(d)

    def test_other_projects_pass(self) -> None:
        for pid in ("hormuz_korea", "showcase_geo", "studio_showcase"):
            refuse_retired(REPO / "projects" / pid)
        refuse_retired(FX)

    def test_every_render_and_voice_path_asks(self) -> None:
        """프리뷰·콘티 판·전편은 engine.project, 음성은 script.plan — 둘 다 이 함수를 지난다."""
        self.assertIn("refuse_retired(proj)", (REPO / "engine" / "project.py").read_text(encoding="utf-8"))
        self.assertIn("refuse_retired(proj)", (REPO / "script" / "plan.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
