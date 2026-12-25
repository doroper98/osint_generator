"""기준금리(연준) 영상·차트로 시험·시연·미리보기를 하지 않는다 — 사용자 지시 UF-906·UF-930(CLAUDE.md C0.0 §5).

사용자 원문: "저놈에 금리 차트좀 예시에서 빼"(2026-11-17) · "자꾸 무슨 뭐 만들면 기준금리 영상으로 뭘 테스트 하는데 그거 하지 말라고 했는데
계속 하고 있고 미치겠음."(2026-12-25). 앞의 지시 뒤에 만든 검사는 `projects/studio_showcase*` 만 봤고, 시험 입력·요소 예제·도구 예시 명령에는
금리 영상이 그대로 남아 같은 지적이 되풀이됐다(PIPELINE-AP-041). 지금은 시험·예제·도구를 모두 본다.

금리를 주제로 한 영상을 사용자가 주문하면 새 프로젝트로 만든다 — 장르 프로필·자료 레코드(data/series)는 그대로 있고 이 검사는 보지 않는다.
"""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

from rules import load_rules
from tests.anti_inertia._ast_util import REPO

BANNED_SERIES = ("FEDFUNDS", "DFEDTARU", "DFEDTARL", "CPIAUCSL")          # 연준 금리·물가 차트 레코드(data/series)
BANNED_WORDS = re.compile("연방기금|기준금리|연준|FOMC|fed_", re.I)
RETIRED = tuple(load_rules().qa_checks.retired_projects)
BANNED = re.compile("|".join([*BANNED_SERIES, r"SEP_\d{8}", "연방기금", "기준금리", "연준", "FOMC", r"\bfed_(?:presser|clip)", *RETIRED]))

# 허용 목록 — 파일마다 사유. 여기 있는 시험은 그리거나 렌더하지 않는다(아래 시험이 확인). 새 줄은 사용자 지시가 있을 때만 더한다.
ALLOWED = {
    "tests/test_monetary_records.py": "금리 영상을 주문받을 때 쓰는 실제 레코드·사진 권리 기록 대조",
    "tests/test_script_series_refs.py": "원고 숫자와 레코드 값 대조(글자 비교)",
    "tests/test_genre_prompts.py": "통화정책 장르의 프롬프트 글자 조립",
    "tests/test_gate_packet.py": "옛 승인 기록 파일의 지문 호환(JSON 읽기)",
    "tests/test_g10_scale.py": "옛 단계 보고서 숫자 파일(JSON)의 항목 이름",
    "tests/test_synthetic_timeline.py": "물린 프로젝트를 거부하는지 보는 시험",
    "tests/anti_inertia/test_demo_no_rate_chart.py": "이 검사",
    "tools/fetch_sep.py": "공개 자료를 받는 도구",
}
DRAWS = re.compile(r"\b(render_frame|render_animatic|load_project|cairo|preview_like|synthetic_project)\b")


def _py_strings(src: str) -> list[tuple[int, str]]:
    """문자열 상수(설명 문서 문자열 제외) — 주석·문서 문자열의 내력 서술은 보지 않는다."""
    tree = ast.parse(src)
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            b = n.body[0]
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                docs.add(id(b.value))
    return [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def _hits(p: Path) -> list[str]:
    src = p.read_text(encoding="utf-8")
    rel = p.relative_to(REPO).as_posix()
    if p.suffix == ".py":
        rows = _py_strings(src)
        rows += [(i, ln) for i, ln in enumerate(src.splitlines(), 1) if re.match(r"\s*(python\S*|\$) .*projects/", ln)]   # 문서 문자열 속 예시 명령
    else:
        rows = [(i, re.sub(r"(^|\s)#.*$", "", ln) if p.suffix in (".yaml", ".yml") else ln) for i, ln in enumerate(src.splitlines(), 1)]
    return [f"{rel}:{i} {m.group(0)}" for i, s in rows if (m := BANNED.search(s))]


def _files() -> list[Path]:
    out: list[Path] = []
    for top in ("tests", "prompts", "engine", "tools", "script", "workers"):
        out += [p for p in (REPO / top).rglob("*") if p.suffix in (".py", ".yaml", ".yml", ".json", ".md") and "__pycache__" not in p.parts]
    return sorted(out)


class DemoNoRateChartTest(unittest.TestCase):
    def test_showcase_projects_have_no_fed_rate_chart(self) -> None:
        projs = sorted(p for p in (REPO / "projects").glob("studio_showcase*") if p.is_dir())
        self.assertTrue(projs, "시연 프로젝트(projects/studio_showcase*)가 없다")
        for p in projs:
            for f in sorted(p.rglob("*.yaml")):
                s = f.read_text(encoding="utf-8")
                body = "\n".join(ln for ln in s.splitlines() if not ln.lstrip().startswith("#"))   # 주석(지시 인용)은 본다 대상 아님
                for sid in BANNED_SERIES:
                    self.assertNotIn(sid, body, f"{f.relative_to(REPO)} 에 금리 차트 레코드 {sid}")
                self.assertIsNone(BANNED_WORDS.search(body), f"{f.relative_to(REPO)} 에 연준 금리 문구")

    def test_tests_examples_tools_have_no_rate_video(self) -> None:
        """시험 입력·요소 예제·도구 예시 명령 어디에도 금리 영상·금리 레코드가 없다. 시험 그림은 합성 입력(tests/fixtures/synthetic_timeline)을 쓴다."""
        bad = [h for p in _files() if p.relative_to(REPO).as_posix() not in ALLOWED for h in _hits(p)]
        self.assertEqual(bad, [], "기준금리 자료로 시험·시연하지 않는다(UF-930)")

    def test_allow_list_is_live_and_never_draws(self) -> None:
        for rel, why in ALLOWED.items():
            with self.subTest(rel=rel):
                p = REPO / rel
                self.assertTrue(p.exists(), "없는 파일이 허용 목록에 있다")
                self.assertTrue(why)
                self.assertTrue(_hits(p), "더 쓰지 않는 허용 줄 — 지운다")
                if rel.startswith("tests/") and p != Path(__file__).resolve():
                    self.assertIsNone(DRAWS.search("\n".join(ln for ln in p.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#"))),
                                      "허용 목록의 시험은 그리지 않는다")

    def test_examples_never_fall_back_to_rate_lanes(self) -> None:
        """통화정책 장르의 기본 레인 이름은 기준금리다 — 시간축을 쓰는 예제·시험 입력은 레인을 직접 적어 그 이름이 그려지지 않게 한다."""
        import yaml  # noqa: PLC0415

        def timelines(x: object) -> list[dict]:
            if isinstance(x, dict):
                sc = x.get("stage_config")
                own = [sc["timeline"]] if isinstance(sc, dict) and isinstance(sc.get("timeline"), dict) and x.get("genre") == "macro_monetary" else []
                return own + [t for v in x.values() for t in timelines(v)]
            return [t for v in x for t in timelines(v)] if isinstance(x, list) else []

        seen = 0
        for top in ("tests/fixtures", "prompts/examples"):
            for p in sorted((REPO / top).rglob("*.yaml")):
                for t in timelines(yaml.safe_load(p.read_text(encoding="utf-8"))):
                    seen += 1
                    self.assertTrue(t.get("lanes"), f"{p.relative_to(REPO)}: lanes 가 없다")
        self.assertGreater(seen, 0)

    def test_old_rate_videos_are_retired(self) -> None:
        """옛 금리 영상 셋은 음성·프리뷰·콘티 판·전편을 만들지 못한다(engine.retired)."""
        self.assertEqual(set(RETIRED), {"showcase_econ", "fed_policy_2026", "fed_timeline_demo"})

    def test_guard_catches_a_relapse(self) -> None:
        """검사가 실제로 잡는지 — 시험 문자열과 예시 명령에 금리 자료를 넣으면 걸린다."""
        self.assertTrue(any(BANNED.search(s) for _, s in _py_strings('x = {"series_id": "FEDFUNDS"}')))
        self.assertTrue(BANNED.search("    python tools/x.py projects/showcase_econ"))
        self.assertFalse(any(BANNED.search(s) for _, s in _py_strings('"""기준금리 지적 내력."""\n# 연준\nx = 1')))


if __name__ == "__main__":
    unittest.main()
