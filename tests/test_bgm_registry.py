"""BGM 레지스트리 SSOT (v3.4.0, back_and_forth D-0060 작업 1·2)."""

from __future__ import annotations

import hashlib
import re
import unittest
from pathlib import Path

from pydantic import ValidationError

from audio.registry import BGM_DIR, BgmError, bgm_path, card_line, description_line, load_registry, rights_music, track, with_required_credits
from rules import load_rules

REPO = Path(__file__).resolve().parents[1]
USED = "music.zabriskie_patriarch"
CR = load_rules().credits


class RegistryParityTest(unittest.TestCase):
    def test_rights_md_attribution_verbatim(self) -> None:
        """사용 곡 표기 문구 = RIGHTS.md '작가 표준 표기' 그대로(줄바꿈만 합침)."""
        md = (BGM_DIR / "RIGHTS.md").read_text(encoding="utf-8")
        m = re.search(r"작가 표준 표기[^:]*: `(.+?)`", md, re.S)   # v7.2.0 — 표기 안에 따옴표가 있어 백틱으로 감싼다
        assert m is not None
        self.assertEqual(" ".join(m.group(1).split()), track(USED).attribution)

    def test_rights_md_sha1_and_files_listed(self) -> None:
        md = (BGM_DIR / "RIGHTS.md").read_text(encoding="utf-8")
        self.assertIn(f"sha1 `{track(USED).sha1}`", md)
        for t in load_registry().tracks.values():
            self.assertIn(t.file, md)

    @unittest.skipUnless((BGM_DIR / track(USED).file).exists(), "BGM mp3 없음 — `python tools/fetch_data.py bgm`")
    def test_file_sha1_matches(self) -> None:
        p = bgm_path(USED)
        self.assertEqual(hashlib.sha1(p.read_bytes()).hexdigest(), track(USED).sha1)

    def test_ids_match_credit_rights_keys(self) -> None:
        """레지스트리 id = 권리 키(music.<이름>) — 엔진 권리 music 절이 레지스트리에서 나온다."""
        self.assertEqual({f"music.{k}" for k in rights_music()}, set(load_registry().tracks))

    def test_unavailable_track_cannot_be_used(self) -> None:
        off = [k for k, t in load_registry().tracks.items() if not t.available]
        self.assertTrue(off)
        with self.assertRaises(BgmError):
            bgm_path(off[0])

    def test_unknown_id_error(self) -> None:
        with self.assertRaises(BgmError):
            track("music.nope")
        with self.assertRaises(BgmError):
            track("The Life and Death of a Certain K. Zabriskie, Patriarch - Chris Zabriskie.mp3")   # 파일명은 id 가 아니다

    def test_available_requires_measurement(self) -> None:
        from audio.registry import BgmTrack  # noqa: PLC0415

        raw = track(USED).model_dump() | {"sha1": None}
        with self.assertRaises(ValidationError):
            BgmTrack.model_validate(raw)

    def test_card_and_description_text_equal_v3_handwritten(self) -> None:
        """레지스트리에서 만든 문구 = v3 수기 문구(credits.yaml·description.yaml 이관 전)."""
        self.assertEqual(card_line(USED, CR.music_card_license),
                         ("The Life and Death of a Certain K. Zabriskie, Patriarch", "Chris Zabriskie · CC BY 4.0"))
        self.assertEqual(description_line(USED, CR.music_description),
                         'Music: "The Life and Death of a Certain K. Zabriskie, Patriarch" — Chris Zabriskie (CC BY 4.0)')


class SoundIdTest(unittest.TestCase):
    def _sound(self, bgm: str) -> object:
        from engine.direction import Sound  # noqa: PLC0415

        return Sound.model_validate({"bgm": bgm, "intensity": [[0, 0.5], [1, 0.0]]})

    def test_sound_bgm_must_be_registered_id(self) -> None:
        self.assertEqual(self._sound(USED).music_ids(), {USED})
        for bad in ("bed.mp3", "music.nope", track(USED).file):
            with self.assertRaises(ValidationError):
                self._sound(bad)

    def test_credit_music_not_used_is_rights_error(self) -> None:
        from engine.credits import Credits, RightsError, check_credits  # noqa: PLC0415

        cr = Credits.model_validate({"sections": [{"title": "음악", "column": 1, "items": [{"music": USED}]}]})
        rights = {"music": rights_music()}
        check_credits(cr, rights, {}, {USED})               # 쓰고 표기함 → 통과
        with self.assertRaises(RightsError):
            check_credits(cr, rights, {}, set())            # 표기했는데 연출이 안 씀 → 불일치
        empty = Credits.model_validate({"sections": [{"title": "음악", "column": 1, "items": [{"main": "x", "license": "y"}]}]})
        with self.assertRaises(RightsError):
            check_credits(empty, rights, {}, {USED})         # 쓰는데 표기 없음 → 누락

    def test_music_credit_row_forbids_handwritten_text(self) -> None:
        from engine.credits import CreditItem  # noqa: PLC0415

        with self.assertRaises(ValidationError):
            CreditItem.model_validate({"music": USED, "license": "CC BY 4.0"})
        with self.assertRaises(ValidationError):
            CreditItem.model_validate({"music": USED, "main": "x"})

    def test_all_project_directions_use_ids(self) -> None:
        from engine.direction import yaml_load  # noqa: PLC0415

        for p in [*REPO.glob("projects/*/direction*.yaml"), REPO / "prompts" / "examples" / "hormuz_direction.yaml"]:
            if "legacy" in str(p):
                continue
            snd = (yaml_load(p.read_text(encoding="utf-8")) or {}).get("sound")
            if snd and snd.get("bgm") is not None:          # null = 음악 없음(F1 명시 상태)
                with self.subTest(p=f"{p.parent.name}/{p.name}"):
                    for b in [snd["bgm"]] if isinstance(snd["bgm"], str) else [g["id"] for g in snd["bgm"]]:
                        track(b)

    def test_description_placeholder_without_music_is_error(self) -> None:
        from engine.mux import Description, build_description  # noqa: PLC0415

        d = Description.model_validate({"headline": "h", "summary": "s", "chapters": [{"at": "a", "label": "l"}],
                                        "footer": ["{music} · 내레이션"]})
        plan = type("P", (), {"cards": [], "scene_start": {"a": 0.0}})()
        self.assertIn("Music:", build_description(plan, d, [USED]))
        with self.assertRaises(ValueError):
            build_description(plan, d, [])


class BuckleyTest(unittest.TestCase):
    """UF-933 — 사용자가 고른 Scott Buckley 세 곡: 등록돼 있고, 작가가 요구한 문구가 두 설명문에 빠짐없이 들어간다."""

    IDS = {"music.buckley_nightfall": "Nightfall", "music.buckley_the_encounter": "The Encounter", "music.buckley_intervention": "Intervention"}

    def test_registered_with_composer_credit(self) -> None:
        for k, name in self.IDS.items():
            t = track(k)
            self.assertEqual((t.name, t.author, t.license), (name, "Scott Buckley", "CC BY 4.0"))
            self.assertEqual(t.attribution, f"'{name}' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au")
            self.assertTrue(t.credit_verbatim)
            self.assertTrue(t.available)                              # 음원 등록 끝(D952) — sha1·길이·실측은 모델이 강제
            self.assertIn("UF-933", t.floor_waiver or "")             # 하한 미달은 사용자 선택으로만 면제한다
            self.assertEqual(description_line(k, CR.music_description), t.attribution)

    def test_user_picks_lead_default(self) -> None:
        """새 영상 권장 순서의 앞 네 곡 = 사용자가 고른 네 곡(첫 곡 Mario Bava)."""
        from rules import load_rules  # noqa: PLC0415

        self.assertEqual(load_rules().audio.bgm_default[:4], ["music.zabriskie_mario_bava", *self.IDS])

    def test_files_match_record(self) -> None:
        """파일이 있으면 sha1 이 기록과 같다(파일은 커밋하지 않는다 — 없으면 건너뜀)."""
        import hashlib  # noqa: PLC0415

        from audio.registry import BGM_DIR  # noqa: PLC0415

        have = [k for k in self.IDS if (BGM_DIR / track(k).file).exists()]
        if not have:
            self.skipTest("Scott Buckley 음원 없음 — python tools/fetch_data.py bgm")
        for k in have:
            self.assertEqual(hashlib.sha1((BGM_DIR / track(k).file).read_bytes()).hexdigest(), track(k).sha1, k)

    def test_mux_description_always_has_credit(self) -> None:
        """footer 에 {music} 자리가 있든 없든 문구가 한 번 들어간다."""
        from engine.mux import Description, build_description  # noqa: PLC0415

        plan = type("P", (), {"cards": [], "scene_start": {"a": 0.0}})()
        for footer in (["{music} · 내레이션"], ["내레이션"], []):
            d = Description.model_validate({"headline": "h", "summary": "s", "chapters": [{"at": "a", "label": "l"}], "footer": footer})
            text = build_description(plan, d, list(self.IDS))
            for k in self.IDS:
                self.assertEqual(text.count(track(k).attribution), 1, (footer, k))

    def test_helper_leaves_other_tracks_alone(self) -> None:
        self.assertEqual(with_required_credits("본문\n", [USED]), "본문\n")
        a = track("music.buckley_nightfall").attribution
        self.assertEqual(with_required_credits("본문", ["music.buckley_nightfall"]), f"본문\n\n{a}")

    def test_delivery_package_uses_helper(self) -> None:
        """전달 패키지 설명문(tools/deliver_package)도 같은 함수를 거친다 — 해시태그 앞에 문구."""
        from types import SimpleNamespace as N  # noqa: N814, PLC0415
        from unittest import mock  # noqa: PLC0415

        import engine.credits as ec  # noqa: PLC0415
        from tools import deliver_package as dp  # noqa: PLC0415

        P = N(plan=N(cards=[], scene_start={}), R=N(credits=None, cache={"credit_refs": {"music.buckley_nightfall"}},  # noqa: N806
                                                   assets=N(rights={}, media={}, media_assets={})))
        d = N(chapters=[], summary_paras=lambda: ["요약"], key_links=[], hashtags=["#가", "#나", "#다"])
        with mock.patch.object(ec, "credit_lines", return_value=["음악"]), mock.patch.object(dp, "key_links", return_value=[]):
            text = dp.build_package_description(P, d)
        self.assertIn(track("music.buckley_nightfall").attribution + "\n\n#가 #나 #다", text)


if __name__ == "__main__":
    unittest.main()
