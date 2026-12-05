"""v7.4.0 back_and_forth D-0246(사용자 의견 UF-127 "조사로서 -가 가 붙었는데 경유까, 제트유까 하고 발음 함. 재발 방지 해") —
발음 사전 "유가"(油價 → 유까)가 '…유 + 조사 가' 를 바꾸지 못하게: 규칙 tts_rules.tensification_traps 생성 예외 + short_key_boundary."""

from __future__ import annotations

import unittest
from unittest import mock

from rules import load_rules
from script import lint as L


class TensificationTrapTest(unittest.TestCase):
    def test_two_sentences_kept(self) -> None:
        self.assertEqual(L.pronounce_tts("한국 항구에서 실린 경유가 들어간 셈입니다."), "한국 항구에서 실린 경유가 들어간 셈입니다.")
        self.assertEqual(L.pronounce_tts("경유와 휘발유, 제트유가 수출된 기록은 없다고"), "경유와 휘발유, 제트유가 수출된 기록은 없다고")

    def test_other_yu_nouns_kept_and_oil_price_still_tense(self) -> None:
        for t in ("이유가 있다", "자유가 있다", "브렌트유가 올랐다", "비축유가 늘었다"):
            self.assertEqual(L.pronounce_tts(t), t)
        self.assertEqual(L.pronounce_tts("유가 급등"), "유까 급등")            # 油價 낱말은 그대로 경음
        self.assertEqual(L.pronounce_tts("국제 유가가 올랐다"), "국제 유까가 올랐다")
        self.assertEqual(L.pronounce_tts("중동산 원유가 줄었다"), "중동산 워뉴가 줄었다")   # 명사 자체 사전 읽기는 살린다

    def test_entries_come_from_rules(self) -> None:
        tt = load_rules().tts_rules.tensification_traps
        ent = L.tensification_entries()
        self.assertEqual(len(ent), len(tt.suffix_nouns) * len(tt.particles))
        R = load_rules()  # noqa: N806
        more = tt.model_copy(update={"suffix_nouns": [*tt.suffix_nouns, "식용유"]})
        fake = R.model_copy(update={"tts_rules": R.tts_rules.model_copy(update={"tensification_traps": more})})
        with mock.patch.object(L, "load_rules", return_value=fake):
            self.assertIn("식용유가", L.tensification_entries())   # 규칙에 명사를 더하면 항목이 는다(손 등재 없음)

    def test_short_key_boundary(self) -> None:
        mp = {"유가": "유까", "달러": "딸러"}
        self.assertEqual(L.apply_dict("경유가 들어간", mp), "경유가 들어간")   # 예외 목록 없이도 경계 규칙이 막는다
        self.assertEqual(L.apply_dict("유가 급등", mp), "유까 급등")
        self.assertEqual(L.apply_dict("육십달러", mp), "육십딸러")               # 수사 음절 뒤 허용
        self.assertEqual(L.apply_dict("60달러", mp), "60딸러")


class TensificationLintTest(unittest.TestCase):
    def _script(self, text: str):  # noqa: ANN202
        from script.schema import Script

        return Script.model_validate({"title": "t", "subtitle": "s", "date": "2026.10.18",
                                      "scenes": [{"id": "x", "kind": "cold", "sentences": [{"date": "2026.10.18", "text": text}]}]})

    def test_lint_passes_with_traps_and_fails_without(self) -> None:
        sc = self._script("한국 항구에서 실린 경유가 들어간 셈입니다.")
        self.assertEqual(L.tensification_issues(sc), [])
        R = load_rules()  # noqa: N806
        no_guard = R.model_copy(update={"tts_rules": R.tts_rules.model_copy(update={"short_key_boundary": None})})
        with mock.patch.object(L, "load_rules", return_value=no_guard), \
                mock.patch.object(L, "load_pronounce_dict", return_value={"유가": "유까"}):
            self.assertEqual([i.kind for i in L.tensification_issues(sc)], ["tts-tensification"])   # 장치가 없으면 hard(게이트 ① 린트)


class HomographTrapTest(unittest.TestCase):
    """사용자 의견 UF-176("'states가'를 의미하는 '주가'를 stock price의 주까 라고 말하면 어떻게 해", UF-127 재발, TTS-AP-084) — 린트 [tts-homograph].
    사전이 아니라 합성기가 낱말로 묶어 읽는 자리: token 이 낱말 머리에 있고 바로 뒤가 한글 음절이 아니면 발음 텍스트에 뜻을 적어야 한다."""

    UF176 = "십일월 삼일 밤, 동부의 투표가 끝나자 지도 위의 주가 하나씩 색을 입기 시작했습니다."   # us_midterms_2026 cold_0 tts(지적된 문장)

    def _script(self, text: str, tts: str | None = None):  # noqa: ANN202
        from script.schema import Script

        sent = {"date": "2026.11.03", "text": text, **({"tts": tts} if tts else {})}
        return Script.model_validate({"title": "t", "subtitle": "s", "date": "2026.11.03",
                                      "scenes": [{"id": "x", "kind": "cold", "sentences": [sent]}]})

    def _kinds(self, text: str, tts: str | None = None) -> list[str]:
        return [i.kind for i in L.homograph_issues(self._script(text, tts))]

    def test_state_plus_particle_is_hard(self) -> None:
        iss = L.homograph_issues(self._script("11월 3일 밤, 지도 위의 주가 하나씩 색을 입기 시작했습니다.", self.UF176))
        self.assertEqual([(i.kind, i.severity) for i in iss], [("tts-homograph", "error")])
        self.assertIn("주까", iss[0].detail)
        self.assertEqual(self._kinds("주가 상승이 이어졌습니다."), ["tts-homograph"])   # 낱말 뜻이어도 이 꼴은 글자로 못 가린다 — tts 에 적는다

    def test_word_forms_with_particle_pass(self) -> None:
        for t in ("엔비디아 주가는 내렸습니다.", "주가가 올랐습니다.", "주가를 끌어올렸습니다.", "경합주가 일곱 곳입니다."):
            self.assertEqual(self._kinds(t), [], t)

    def test_reading_or_rewrite_in_tts_passes(self) -> None:
        self.assertEqual(self._kinds("주가 상승이 이어졌습니다.", "주까 상승이 이어졌습니다."), [])      # 낱말 뜻 = reading 그대로
        self.assertEqual(self._kinds("지도 위의 주가 하나씩 색을 입었습니다.", "지도 위의 주들이 하나씩 색을 입었습니다."), [])   # 명사 + 조사 뜻 = 다른 표현

    def test_wired_into_lint_and_prompt(self) -> None:
        from workers.prompt_loader import _rules_placeholders

        rep = L.lint(self._script("지도 위의 주가 하나씩 색을 입기 시작했습니다."), check_sources=False)
        self.assertIn("tts-homograph", [i.kind for i in rep.issues if i.severity == "error"])
        ht = load_rules().tts_rules.homograph_traps
        self.assertIn("주가", [h.token for h in ht.traps])
        dump = _rules_placeholders(load_rules())["{{RULES.tts_rules}}"]   # 원고 작성 프롬프트에 실린다(yaml 줄바꿈은 무시하고 대조)
        self.assertIn("".join(ht.line.split()), "".join(dump.split()))

    def test_no_rule_no_check_is_visible(self) -> None:
        R = load_rules()  # noqa: N806
        off = R.model_copy(update={"tts_rules": R.tts_rules.model_copy(update={"homograph_traps": None})})
        with mock.patch.object(L, "load_rules", return_value=off):
            self.assertEqual(self._kinds("지도 위의 주가 하나씩"), [])   # 규칙을 지우면 장치가 사라진다 — 위 시험들이 그 삭제를 잡는다


if __name__ == "__main__":
    unittest.main()
