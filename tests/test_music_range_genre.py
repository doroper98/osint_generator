"""음악 레벨 판정 범위는 장르와 무관하게 하나(사용자 결정 UF-922·D937 — CLAUDE.md C0.2 '음악 대비').

전쟁사 트랙(v7.4.0 back_and_forth D-0629 §1, D737 — 잠정)은 장르별 범위 `audio.qa.music_under_narration_db_by_genre`(전쟁사 아래 끝 −21.5)를
두었다. 2026-12-05 전쟁사 트랙 병합에서 그 키를 받지 않았다(감독 결정 — 뒤 사용자 결정 UF-922 "아예 아주 낮게 죽여놔"가 모든 영상의
표준이고, `audio.qa.music_under_narration_db` 는 모든 영상에 같은 값으로 hard). 장르가 표준을 덮어쓰는 길이 다시 생기면 이 시험이 실패한다.
"""

from __future__ import annotations

import inspect
import tempfile
import unittest
from pathlib import Path

from audio.qa import audio_qa, music_range
from rules import load_rules
from schemas.rules_models import AudioQARules
from tests.test_audio_qa import _fixture

AU = load_rules().audio


class MusicRangeOneStandardTest(unittest.TestCase):
    def test_no_genre_range_key(self) -> None:
        self.assertNotIn("music_under_narration_db_by_genre", AudioQARules.model_fields)
        self.assertNotIn("genre", inspect.signature(audio_qa).parameters)
        self.assertNotIn("genre", inspect.signature(music_range).parameters)

    def test_same_mix_same_verdict(self) -> None:
        """옛 전쟁사 잠정 범위(−21.5)라면 통과했을 −22 dB 믹스도 표준 범위로 판정한다 — 장르를 물을 길이 없다."""
        lo, hi = AU.qa.music_under_narration_db
        with tempfile.TemporaryDirectory() as d:
            q = audio_qa(Path(d), _fixture(Path(d), -22.0))
        self.assertEqual(q.music_level_ok, lo <= q.music_under_narration_db <= hi)
        self.assertEqual(music_range(), (lo, hi))


if __name__ == "__main__":
    unittest.main()
