"""원고 린트 (v2.3.0, back_and_forth D-0021 작업 7, 03 §2).

- 사용자 지정 금지 문구 12개(03 §2 원문 목록을 문장으로 채운 샘플) 전부 slop 오류
- v3 원고 45문장(projects/hormuz_korea/script.yaml) 오류 0
- 발음 텍스트 기호 6종 전부 tts-symbol 오류
- 출처 누락·자막 줄 수 초과는 경고(오류 아님)
"""

from __future__ import annotations

import pytest
import unittest
from pathlib import Path

import yaml

from script.lint import lint as _lint_full
from script.lint import subtitle_lines
from script.schema import Script

REPO = Path(__file__).resolve().parent.parent

# 03 §2 사용자 원문 12개 — ㅁㅁ 자리를 채운 문장
BANNED_SAMPLES: tuple[str, ...] = (
    "세 가지 화살이 한곳으로 모인다.",
    "미국의 발표가 시장을 한번에 흔들었다.",
    "세겹의 문제가 눌려있는 지점입니다.",
    "앞으로 이 결정이 한국 해운의 방향을 정한다.",
    "결국 이야기는 같은자리로 돌아온다.",
    "숫자로 읽으면 이렇다.",
    "그래서 이 카테고리 승부는 이제 화면이 아니라 공정에서 난다.",
    "한국 부품 장비 회사에 이 발표가 진짜 뉴스인 이유도 거기 있다.",
    "저 수준의 공정을 누가 대량으로 받아 주느냐가 다음 계약서에 그대로 적힌다.",
    "한국이 서 있는 자리는 좁습니다.",
    "지도만 보면 봉쇄로 읽힌다.",
    "정부가 말하는것, 그리고 말하지 않는것.",
)

TTS_SYMBOL_SAMPLES: tuple[str, ...] = (
    "원유의 61퍼센트가 지났습니다.",   # 숫자
    "원유의 육십일%가 지났습니다.",     # %
    "하루 이천만~이천이백만 배럴입니다.",  # ~
    "한국/일본이 수입합니다.",          # /
    "시각 열한:삼십에 발표했습니다.",    # :
    "호르무즈 → 인도양으로 나갑니다.",   # →
)


def _script(texts: list[str], tts: list[str | None] | None = None, sources: bool = True) -> Script:
    sents = []
    for i, t in enumerate(texts):
        d: dict = {"date": "2026.09.18", "text": t}
        if tts and tts[i] is not None:
            d["tts"] = tts[i]
        if sources:
            d["sources"] = ["테스트 출처"]
        sents.append(d)
    return Script.model_validate({"title": "t", "subtitle": "s", "date": "2026.09.18",
                                  "scenes": [{"id": "x", "kind": "cold", "sentences": sents}]})   # v7.4.0 — 한 문장 조각: 막 구조([act-frame], 시험 test_v740_*)는 보지 않는다


def lint(script: Script):  # noqa: ANN201 — 출처 규칙 밖 검사용: 테스트 출처를 claims 안으로 둔다
    return _lint_full(script, {"테스트 출처": "verified"})


@pytest.mark.slow   # C8.3(D187) — 느린 묶음(빠른 묶음 -m "not slow" 밖)
class ScriptLintTest(unittest.TestCase):
    def test_banned_samples_all_detected(self) -> None:
        self.assertEqual(len(BANNED_SAMPLES), 12)
        for t in BANNED_SAMPLES:
            rep = lint(_script([t]))
            kinds = [i.kind for i in rep.errors]
            self.assertIn("slop", kinds, f"검출 안 됨: {t}")

    def test_v3_script_passes(self) -> None:
        raw = yaml.safe_load((REPO / "projects/hormuz_korea/script.yaml").read_text(encoding="utf-8"))
        script = Script.model_validate(raw)
        self.assertEqual(sum(len(sc.sentences) for sc in script.scenes), 45)
        from script.lint import load_claims_for  # noqa: PLC0415

        rep = _lint_full(script, load_claims_for(REPO / "projects/hormuz_korea"))   # v3.2.0 — claims 이관본(D51)
        # v5.5.0 script_grammar(사용자 결정 2026-10-02) 이전 원고 — 기준 원고는 고치지 않는다. 미확인 서술 1 만 걸린다(흐름 부족 flow-sparse 는 v7.4.0 D-1007 삭제,
        # 새 첫머리 접속어 장치 connective-initial·repeat 에는 걸리지 않는다)
        # v7.4.0 D-0230 §3 — transition-bridge·act-frame 도 걸리고 lint_waivers.yaml(rule_since v7.4.0)이 면제한다
        self.assertEqual(sorted({i.kind for i in rep.errors}), ["act-frame", "transition-bridge", "uncertain-phrase"])
        self.assertEqual([i.sid for i in rep.errors if i.kind == "uncertain-phrase"], ["now_3"])
        self.assertEqual([i.line() for i in rep.warnings if i.kind in ("source-missing", "attribution")], [])

    def test_tts_symbols_detected(self) -> None:
        for say in TTS_SYMBOL_SAMPLES:
            rep = lint(_script(["자막 문장입니다."], [say]))
            self.assertEqual([i.kind for i in rep.errors], ["tts-symbol"], say)

    def test_subtitle_digits_allowed_when_tts_clean(self) -> None:
        rep = lint(_script(["9월 18일, 기자회견을 열었습니다."], ["구월 십팔일, 기자회견을 열었습니다."]))
        self.assertEqual(rep.errors, [])

    def test_source_missing_is_warning(self) -> None:
        rep = lint(_script(["대통령실이 밝혔습니다."], sources=False))
        self.assertEqual(rep.errors, [])
        self.assertEqual([i.kind for i in rep.warnings], ["source-missing"])
        self.assertEqual(rep.warnings[0].sid, "x_0")

    def test_subtitle_over_two_lines_is_warning(self) -> None:
        long = " ".join(["호르무즈 해협을 지나는 유조선의 항로와 보험료가"] * 6)
        self.assertGreater(subtitle_lines(long), 2)
        rep = lint(_script([long]))
        self.assertEqual(rep.errors, [])
        self.assertIn("subtitle-lines", [i.kind for i in rep.warnings])
        self.assertEqual(subtitle_lines("짧은 자막입니다."), 1)



class SourceRulesTest(unittest.TestCase):
    """v3.2.0 D-0051 작업 8 — claim id 강제·수치 문장 공란 오류·귀속 표현 경고."""

    def _s(self, text: str, sources: list[str]) -> Script:
        return Script.model_validate({"title": "t", "subtitle": "s", "date": "2026.09.18", "scenes": [
            {"id": "x", "sentences": [{"date": "2026.09.18", "text": text, "sources": sources}]}]})

    def _kinds(self, rep, sev: str) -> list[str]:  # noqa: ANN001
        return [i.kind for i in rep.issues if i.severity == sev]

    def test_unknown_claim_id_is_error(self) -> None:
        rep = _lint_full(self._s("정부가 발표했습니다.", ["clm_0099"]), {"clm_0001": "verified"})
        self.assertIn("source-unknown", self._kinds(rep, "error"))

    def test_no_claims_file_means_sources_unknown(self) -> None:
        rep = _lint_full(self._s("정부가 발표했습니다.", ["clm_0001"]), None)
        self.assertIn("source-unknown", self._kinds(rep, "error"))

    def test_numeric_sentence_without_sources_is_error(self) -> None:
        self.assertIn("source-missing", self._kinds(_lint_full(self._s("선박 46척이 묶였습니다.", []), {}), "error"))
        self.assertIn("source-missing", self._kinds(_lint_full(self._s("이 사건이 왜 중요한지 봅니다.", []), {}), "warning"))
        self.assertNotIn("source-missing", self._kinds(_lint_full(self._s("이 사건이 왜 중요한지 봅니다.", []), {}), "error"))

    def test_attribution_warning(self) -> None:
        c = {"clm_0001": "unverified", "clm_0002": "verified"}
        self.assertIn("attribution", self._kinds(_lint_full(self._s("배후가 따로 있습니다.", ["clm_0001"]), c), "warning"))
        for ok in ("한 매체는 배후가 따로 있다고 주장했습니다.", "이란 측은 배후가 있다고 올렸습니다.", "현지 매체에 따르면 배후가 있습니다."):
            self.assertNotIn("attribution", self._kinds(_lint_full(self._s(ok, ["clm_0001"]), c), "warning"), ok)
        self.assertNotIn("attribution", self._kinds(_lint_full(self._s("배후가 따로 있습니다.", ["clm_0002"]), c), "warning"))


if __name__ == "__main__":
    unittest.main()


class BannedExamplesTest(unittest.TestCase):
    """v7.4.0 back_and_forth D-0281(사용자 의견 UF-145 "ai slop 느껴지는 문구들") — 사용자 예문은 모두 금지 패턴에 걸리고,
    기존 원고(hormuz·diesel·showcase 둘)는 오탐 0. 원고 밖 화면 문자열·검토 문서도 같은 패턴(script.slop), 보고문은 tools/slop_check."""

    def test_examples_all_caught(self) -> None:
        import re  # noqa: PLC0415

        from rules import load_rules  # noqa: PLC0415

        b = load_rules().banned_phrases
        pats = [re.compile(p) for p in b.patterns]
        self.assertGreater(len(b.examples), 0)
        self.assertEqual([e for e in b.examples if not any(p.search(e) for p in pats)], [])

    def test_existing_scripts_clean(self) -> None:
        import yaml  # noqa: PLC0415

        from rules import load_rules  # noqa: PLC0415
        from script.slop import slop_hits  # noqa: PLC0415
        from tests.anti_inertia._ast_util import REPO  # noqa: PLC0415

        # diesel_road_2026 = 연출 기준 작품(전달본 2026-10-27, final.mp4 md5 554f4f85). 그 원고의 첫머리 "한편" 여섯 문장은 UF-174(2026-11-05,
        # 첫머리 '한편' 금지 — 중간선거 트랙, 2026-12-05 main 병합)보다 앞선 전달본의 기록이다. 고치면 전달한 음성과 원고가 어긋나므로 그대로 둔다(D941).
        # showcase_econ 원고 v2(2026-10-30 커밋 4ce2896c, 음성·연출이 그 위에 서 있다)의 한 문장도 같은 사정이다 — 다음 재제작 때 고친다.
        # 면제는 이 두 대본의 이 패턴 하나, 문장 수까지 고정한다 — 늘어도 줄어도 실패. 새 원고는 린트(banned_phrases)가 그대로 막는다.
        hanpyeon = [p for p in load_rules().banned_phrases.patterns if "한편" in p]
        self.assertEqual(len(hanpyeon), 1, hanpyeon)
        pre_rule = {"diesel_road_2026": {hanpyeon[0]: 6}, "showcase_econ": {hanpyeon[0]: 1}}
        for pid in ("hormuz_korea", "diesel_road_2026", "showcase_econ", "showcase_geo"):
            sc = yaml.safe_load((REPO / "projects" / pid / "script.yaml").read_text(encoding="utf-8"))
            hits = [(s["text"], slop_hits(s["text"])) for c in sc["scenes"] for s in c["sentences"] if slop_hits(s["text"])]
            allowed = pre_rule.get(pid, {})
            self.assertEqual([(t, ps) for t, ps in hits if any(q not in allowed for q in ps)], [], pid)
            seen = {q: sum(ps.count(q) for _, ps in hits) for q in allowed}
            self.assertEqual(seen, allowed, pid)

    def test_screen_strings_and_docs(self) -> None:
        from script.slop import direction_strings, project_slop  # noqa: PLC0415
        from tests.anti_inertia._ast_util import REPO  # noqa: PLC0415

        for pid in ("showcase_econ", "showcase_geo"):
            self.assertEqual(project_slop(REPO / "projects" / pid), [], pid)
        doc = {"events": [{"type": "card", "tag": "제재", "lines": ["이 제재가 겨누는 것은 석유"]},
                          {"type": "quote", "text": "이 제재가 겨누는 것은 석유", "label": "인물"}]}   # quote 원문은 남의 말 — 제외
        found = [(w, s) for w, s in direction_strings(doc)]
        self.assertIn(("direction.events[0].card.lines", "이 제재가 겨누는 것은 석유"), found)
        self.assertFalse(any(".quote.text" in w for w, _ in found))

    def test_slop_check_tool(self) -> None:
        from tools.slop_check import check_text  # noqa: PLC0415

        self.assertTrue(check_text("r", "---\nid: R-1\n---\n\n이 제재가 겨누는 것은 석유다.\n"))
        self.assertEqual(check_text("r", "---\nid: R-1\n---\n\n연준은 금리를 올렸다.\n```\n이 제재가 겨누는 것은\n```\n"), [])
