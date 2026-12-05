"""engine/checks — 결정적 사전 검사 17 §3 (v3.1.0, back_and_forth D-0047 작업 6·9). 가짜 프로젝트 객체로 항목별 검사."""

from __future__ import annotations

import unittest
from types import SimpleNamespace as NS

import numpy as np

from engine import checks
from engine.camera import CamKey
from engine.stage import MercatorStage, attach_world, ym
from rules import load_rules

SG = load_rules().shot_grammar
_MISSING_FONTS = checks.missing_fonts()
TIERS = {"W": {"lon0": 20.0, "lon1": 150.0, "lat0": -10.0, "lat1": 60.0, "levels": []}}


def _sent(sid: str, scene: str, t0: float, text: str = "문장입니다", date: str = "2026.09.18") -> NS:
    return NS(sid=sid, scene=scene, t0=t0, t1=t0 + 3, text=text, date=date)


def _P(events: list[dict] | None = None, keys: list[CamKey] | None = None, sentences: list[NS] | None = None) -> NS:  # noqa: N802
    sents = sentences or [_sent("a_0", "a", 1.0)]
    n = 24 * 60
    cams = np.tile(np.array([56.0, ym(26.0), 14.0]), (n, 1))
    tb = NS(total=60.0, in_fullcard=lambda t: False)
    stage = MercatorStage(tiers=TIERS)
    attach_world(events or [], stage)
    return NS(events=events or [], keys=keys or [], n_frames=n, cams=cams, shots=[],   # v4.3.0 shots(timeline_backtrack)
              plan=NS(sentences=sents, title="제목", subtitle="부제", date="2026.09", total=60.0),
              R=NS(tb=tb, assets=NS(tiers=TIERS, base={}), stage=stage))


class ChecksTest(unittest.TestCase):
    def test_date_format(self) -> None:
        P = _P(sentences=[_sent("a_0", "a", 1.0, date="2026/09")])  # noqa: N806
        self.assertEqual(len([s for s in P.plan.sentences if not checks.is_era_date(s.date)]), 1)

    def test_subtitle_lines(self) -> None:
        P = _P(sentences=[_sent("a_0", "a", 1.0, text="아주 긴 자막 " * 30)])  # noqa: N806
        self.assertEqual(len(checks.check_subtitles(P)), 1)
        self.assertEqual(checks.check_subtitles(_P()), [])

    @unittest.skipIf(bool(_MISSING_FONTS), f"프로젝트 글꼴 없음 {_MISSING_FONTS} — `python tools/fetch_data.py fonts` 필요(D-0050 NB10)")
    def test_glyphs(self) -> None:
        self.assertEqual(checks.check_glyphs(_P(events=[{"type": "card", "tag": "정상 문자열 123"}])), [])
        miss = checks.check_glyphs(_P(events=[{"type": "card", "tag": "쐐기 𓀀"}]))   # 이집트 상형문자 — 프로젝트 글꼴에 없음
        self.assertEqual(len(miss), 1)
        self.assertIn("U+13000", miss[0])

    def test_frames_sid_only_while_speaking(self) -> None:
        """문장이 끝난 뒤(엔딩 카드)에는 sid 를 비우고 after_sid·card 로 적는다(v3.2.0 taiwan_ai 거짓 hard)."""
        sent = NS(t0=1.0, t1=4.0, text="문장입니다")
        tb = NS(cur_sentence=lambda t: "a_0" if t >= 0.7 else None, sent={"a_0": sent})
        P = NS(R=NS(tb=tb), events=[], plan=NS(cards=[NS(kind="end", t0=10.0, t1=20.0)]))  # noqa: N806
        rows = checks.frames_info(P, [2.0, 7.0, 12.0], ["a", "b", "c"])["frames"]
        self.assertEqual([r["sid"] for r in rows], ["a_0", None, None])
        self.assertEqual([r["after_sid"] for r in rows], [None, "a_0", "a_0"])
        self.assertEqual([r["card"] for r in rows], [None, None, "end"])

    def test_missing_font_is_loud(self) -> None:
        """대체 글꼴로 조용히 검사하지 않는다 — 없는 패밀리는 FontMissingError(P6, NB10)."""
        with self.assertRaises(checks.FontMissingError):
            checks._cmap("NoSuchFamily Zz9")  # noqa: SLF001

    def test_shots(self) -> None:
        keys = [CamKey(t=0, x=0, y=0, w=10, dur=0, mode="cut"), CamKey(t=5, x=1, y=1, w=10, dur=3, mode="move"),
                CamKey(t=9, x=2, y=2, w=10, dur=3, mode="move")]   # 두 번째 이동 전 머무름 1초 + 한 장면 이동 2회
        P = _P(keys=keys, sentences=[_sent("a_0", "a", 0.0)])  # noqa: N806
        out = checks.check_shots(P)
        self.assertTrue(any("머무름" in o for o in out))
        self.assertTrue(any("카메라 이동 2" in o for o in out))

    def test_dip_frequency(self) -> None:
        dips = [{"type": "dip", "t0": t, "t1": t + 1} for t in (5, 15, 25)]
        out = checks.check_shots(_P(events=dips))
        self.assertTrue(any("암전 3회" in o for o in out))

    def test_offscreen_badge(self) -> None:
        low = {"type": "badge", "t0": 0.0, "t1": 5.0, "lon": 56.0, "lat": 21.5, "kind": "flag", "flag": "cn", "R": 17, "label": "중국"}
        ok = dict(low, lat=26.0, label="가운데")
        out = checks.check_offscreen(_P(events=[low, ok]))
        self.assertEqual(len(out), 1)
        self.assertIn("중국", out[0])

    def test_offscreen_marker_label(self) -> None:
        """D-0049 쟁점 4 — 지점 마커 라벨도 잘림 0(hard). 왼쪽 끝 마커의 left 라벨은 잘린다."""
        cam_x = 56.0
        edge = {"type": "marker", "t0": 0.0, "t1": 5.0, "lon": cam_x - 6.6, "lat": 26.0, "label": "호르무즈 해협", "side": "left"}
        right = dict(edge, side="right", label="오른쪽 라벨")
        out = checks.check_offscreen(_P(events=[edge, right]))
        self.assertEqual(len(out), 1)
        self.assertIn("마커 호르무즈 해협", out[0])

    def test_marker_reserved_box_label_only(self) -> None:
        """예약 영역 상자는 v3 그대로 라벨 폭만 — 부제 폭은 화면 밖 검사에만(골든 route 컷 불변, v3.1.0 실측 회귀)."""
        import cairo  # noqa: PLC0415

        from engine.layers.markers import marker_box  # noqa: PLC0415

        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        e = {"label": "해협", "sub": "페르시아만에서 먼바다로 나가는 유일한 바닷길", "side": "right"}
        self.assertEqual(marker_box(ctx, e, 100, 100), marker_box(ctx, {**e, "sub": None}, 100, 100))
        self.assertGreater(marker_box(ctx, e, 100, 100, with_sub=True)[2], marker_box(ctx, e, 100, 100)[2])

    def test_offscreen_ignored_when_covered(self) -> None:
        low = {"type": "badge", "t0": 0.0, "t1": 5.0, "lon": 56.0, "lat": 21.5, "kind": "flag", "flag": "cn", "R": 17, "label": "중국"}
        panel = {"type": "panel", "t0": 0.0, "t1": 5.0}
        self.assertEqual(checks.check_offscreen(_P(events=[low, panel])), [])

    def test_forbidden(self) -> None:
        self.assertEqual(checks.check_forbidden(_P(), {"features_used": {"vignette": False}}), [])
        self.assertEqual(len(checks.check_forbidden(_P(), {"features_used": {"vignette": True}})), 1)
        self.assertEqual(len(checks.check_forbidden(_P(events=[{"type": "stamp"}]), {})), 1)

    def test_severity_table(self) -> None:
        self.assertEqual(set(checks.HARD) | set(checks.WARN),
                         {"overlap", "offscreen", "glyphs", "shots", "media_beats", "labels", "date", "subtitles", "rights", "forbidden",
                          "media_upscaled", "glyph_size", "stage_continuity", "genre_elements",
                          "chart_honesty", "series_limit_3", "units_visible", "as_of_visible", "endcard_roll",
                          "boundary_as_route", "geo_unsourced", "geo_mismatch", "static_window",
                          "timeline_rescale", "backdrop_rights", "backdrop_repeat", "island_overlap", "stage_choice",
                          "backdrop_main_missing", "card_island", "island_label_clip", "island_label_overlap", "cascade",
                          "cascade_label_hidden", "subtitle_overlap", "label_collision", "timeline_span", "route_frame", "panel_overflow", "flag_territory", "badge_over_panel", "opening_establish",
                          "map_contrast", "map_contrast_shape", "camera_continuity", "card_exposure", "panel_part_hold", "map_still", "route_label_cross", "route_label_overlap", "article_backdrop", "quote_in_script", "route_missing_other", "frame_missing_target", "route_missing", "frame_missing", "battle_geo", "portrait_unused", "ratio_graphic", "inset_overlap", "tempo_density", "article_press_missing", "bgm_decision", "endcard_black", "camera_per_sentence", "label_jump", "camera_speed", "title_backdrop", "camera_bounds", "cutaway_churn", "unit_glyph_font", "transition_camera", "media_unused", "inset_clipped", "press_credit", "static_camera", "route_speed", "sea_only_frame", "unit_ton_glyph", "badge_clipped", "badge_orphan", "series_unused", "panel_dropped", "card_over_panel", "article_outlet", "catalog_label_overlap", "chart_only_run", "chart_world_split", "series_label_overlap", "chart_edge_bleed", "media_density", "flat_lane", "island_pin_collision", "plot_height", "clip_frame", "axis_empty_band", "element_gap", "label_banned_terms", "badge_hold", "clip_date_mismatch", "inset_jump", "inset_side_change", "text_restates_narration", "scene_visual_void", "flight_unsourced", "template_label", "invest_notice", "badge_covered", "band_line_outside", "series_date_convention", "photo_subject_background", "photo_subject_unmatched", "photo_age", "label_under_media", "caption_overflow", "chart_overload", "chart_layers_min", "secondary_axis_single", "bars_from_zero", "estimate_actual_pair", "grid_text_cross", "bar_border", "element_hold", "media_overlap", "media_sentence_span", "map_opening", "map_cover_share", "credit_garbled", "map_event_covered", "spoken_number_visible", "sa_obligation", "structure_text_offscreen", "data_stage_bare_on_backdrop", "island_inner_pad", "lane_empty", "basemap_upscale", "sea_tile_step", "narration_clarity", "narration_clarity_note", "sentence_still", "backdrop_subject", "island_text_contrast", "map_theme_legacy", "versus_layout_repeat", "area", "area_dense", "bars", "bars_no_camera", "screen_wording", "symbol_media", "admin1_label_missing", "label_flicker", "label_churn", "period_art_label", "battle_sfx", "casualty_unsourced", "war_units_approx", "bgm_highlight", "symbol_set", "evidence_layer", "terrain3d_seam", "date_jump", "bgm_edit_credit", "license_mismatch", "formation_centered", "battle_sfx_missing", "public_internal_id"})   # v7.4.0 UF-903 ③ map_theme_legacy = hard.   # v7.4.0 D612 sa_obligation = hard.   # v7.4.0 D-1008 UF-304 = hard.   # v7.4.0 D-0470 UF-173·RIGHTS-AP-002 = hard. v7.4.0 D-0462 UF-171·172 = hard. v7.4.0 D-0327 photo_subject_*(hard)·photo_age(warning). v7.4.0 D-0326 band_line_outside(hard)·series_date_convention(warning). v7.4.0 D-0329 badge_covered(hard). v7.4.0 D-0316 flight_unsourced(hard). v7.4.0 D-0312 scene_visual_void(hard). v7.4.0 D-0306 text_restates_narration(hard). v7.4.0 D-0300 inset_jump(hard)·inset_side_change(warning). v7.4.0 D-0283 clip_date_mismatch(hard). v7.4.0 D-0289 element_gap·label_banned_terms·badge_hold(hard, UF-160~162). v7.4.0 D-0277 axis_empty_band(hard). v7.4.0 D-0274 plot_height(hard). v7.4.0 D-0267 island_pin_collision(hard). v7.4.0 D-0263 flat_lane(hard). v7.4.0 D-0261 media_density(hard). v7.4.0 D-0251 catalog_label_overlap(hard, 카탈로그 판만)   # v7.4.0 D-0229 §2.3 cutaway_churn(hard)   # v5.21.9 D-0191 §1-1 카메라 연속성(hard)   # v5.18.0 D-0161 §4 지도 대비(글자 hard·선 warning)   # v5.3.0 D-0139 §3 배경 지명 가림(warning), v5.2.0 D-0135 겹침 카드, v5.2.0 D-0129 §B·§C, v4.11.0 D-0118 정적 구간(warning), v4.10.0 D-0116 지명 사전 좌표(hard), v4.7.0 D-0107 경계선 route(hard)·좌표 근거(warning), D-0106 엔딩 카드 롤(warning), v4.1.0 D-0076 작업 5 — 무대 연속성(hard), v4.2.0 D-0081 작업 3 — 장르 요소(hard), v4.3.0 D-0084 작업 5 — 정직성 4(hard)
        self.assertEqual(set(checks.WARN), {"shots", "media_beats", "media_upscaled", "endcard_roll", "geo_unsourced", "static_window", "stage_choice", "card_island", "island_label_overlap", "cascade_label_hidden",
                                           "map_contrast_shape", "battle_geo", "portrait_unused", "ratio_graphic", "inset_overlap", "tempo_density", "article_press_missing", "badge_orphan", "inset_side_change", "series_date_convention", "photo_age", "narration_clarity_note", "sentence_still", "area_dense", "bars_no_camera", "admin1_label_missing", "label_churn", "bgm_highlight"})   # v7.4.0 UF-400 sentence_still = warning.   # v7.4.0 D-0327 photo_age = warning. v7.4.0 D-0326 series_date_convention = warning. v7.4.0 D-0300 inset_side_change = warning. v7.4.0 D-0240 badge_orphan = warning. v5.22.1 route/frame_missing → HARD. v5.22.0 D-0200. v5.21.14. v5.3.0 D-0139 §3 cascade_label_hidden = warning, v5.2.0 D-0129 §C card_island = warning, v4.11.0 D-0118 정적 구간 = warning, D-0047 §0-4 숏 규칙 = warning, v3.6.0 업스케일 = warning


if __name__ == "__main__":
    unittest.main()


class PreviewHardFailTest(unittest.TestCase):
    """17 §3·D-0048 — checks hard 가 있으면 preview 단계 StageResult ok=False(시각 검수로 가지 않는다)."""

    def test_hard_fails_stage(self) -> None:
        import io  # noqa: PLC0415
        import json  # noqa: PLC0415
        import tempfile  # noqa: PLC0415
        from contextlib import redirect_stdout  # noqa: PLC0415
        from pathlib import Path  # noqa: PLC0415
        from unittest import mock  # noqa: PLC0415

        from engine import render  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "prev").mkdir()
            from engine.style import output_profile  # noqa: PLC0415

            fake = NS(root=root, warnings=[], R=NS(out=output_profile()))   # v3.6.0 — prev_dir 가 출력 프로파일을 본다

            def fake_preview(P, times, labels=None):  # noqa: ANN001, ANN202, N803
                (root / "prev" / "checks.json").write_text(json.dumps({"passed": False, "items": [
                    {"id": "offscreen", "severity": "hard", "details": ["뱃지 x 화면 밖"]}]}), encoding="utf-8")
                return []

            buf = io.StringIO()
            with mock.patch.object(render, "load_project", return_value=fake), \
                 mock.patch.object(render, "preview_times", return_value=[("t=1.00", 1.0)]), \
                 mock.patch.object(render, "preview", side_effect=fake_preview), redirect_stdout(buf):
                rc = render.main([str(root), "--preview", "auto"])
            res = json.loads(buf.getvalue().strip().splitlines()[-1])
        self.assertEqual(rc, 1)
        self.assertFalse(res["ok"])
        self.assertIn("offscreen", res["errors"][0])
