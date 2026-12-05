"""시간축 실증 프로젝트 fed_timeline_demo (v4.3.0, back_and_forth D-0084 작업 6·9, D-0086·D-0088).

연출·원고는 입력 파일 검사(자산 없이), 프리뷰는 plan.json·tts 가 있을 때 — 표준 음성으로 `python -m script.plan projects/fed_timeline_demo`
(v5.23.0 D-0213: 원고 flow-sparse 는 lint_waivers.yaml 면제 1건, 옛 edge 음성 plan 은 쓰지 않는다). assets 는 artifacts/phaseG3-v4.3.0 에서 복원.
"""

from __future__ import annotations

import pytest
import json
import unittest
from pathlib import Path

import yaml

from engine.direction import load_direction_doc
from script.lint import lint
from script.schema import Script

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "projects" / "fed_timeline_demo"


@pytest.mark.slow   # C8.3(D187) — 느린 묶음(빠른 묶음 -m "not slow" 밖)
class DemoInputsTest(unittest.TestCase):
    def test_direction_is_timeline_macro_monetary(self) -> None:
        d = load_direction_doc(PROJ / "direction.yaml")
        self.assertEqual((d.genre_name(), d.main_stage(), d.genre_profile().status), ("macro_monetary", "timeline", "proposed"))
        cfg = d.stage_settings("timeline")
        self.assertEqual([ln["id"] for ln in cfg["lanes"]], ["policy_rate", "inflation"])   # v7.4.0 D-0274 §1① — 사건 레인(kind pins) 삭제, 사건 핀은 값 레인 위
        self.assertEqual(cfg["lanes"][0]["label"], "연방기금 실효금리")   # 레코드 = 실효금리(기준금리 목표 범위 아님)
        self.assertEqual({e["series_id"] for e in d.events if e["type"] == "series"}, {"FEDFUNDS", "CPIAUCSL"})
        self.assertTrue(all("value" not in e and "values" not in e for e in d.events))   # 값은 레코드에서만

    def test_script_numbers_match_records(self) -> None:
        sc = Script.model_validate(yaml.safe_load((PROJ / "script.yaml").read_text(encoding="utf-8")))
        # v5.5.0 script_grammar — 숫자·출처 규칙은 그대로 통과. 연결어 부족(flow-sparse)은 v7.4.0 D-1007 삭제 — 이제 오류 없음
        # v7.4.0 D-0230 §3 — transition-bridge·act-frame 은 옛 원고 면제(lint_waivers.yaml rule_since v7.4.0)
        self.assertEqual([i.kind for i in lint(sc).errors if i.kind not in ("transition-bridge", "act-frame")], [])
        self.assertTrue(8 <= sum(len(s.sentences) for s in sc.scenes) <= 10)
        self.assertTrue(all(src.startswith("series:") for s in sc.scenes for x in s.sentences for src in x.sources))

    def test_credits_have_series_and_notice(self) -> None:
        cr = yaml.safe_load((PROJ / "credits.yaml").read_text(encoding="utf-8"))
        self.assertIn("series", [s.get("auto") for s in cr["sections"]])
        self.assertIn("투자 권유가 아닌 정보 제공 목적", json.dumps(cr, ensure_ascii=False))   # 20 §5.2


@pytest.mark.slow   # C8.3(D187) — 느린 묶음(빠른 묶음 -m "not slow" 밖)
class DemoPreviewTest(unittest.TestCase):
    def test_preview_checks_and_provenance(self) -> None:
        missing = [p for p in ("plan.json", "tts", "assets/rights_registry.json") if not (PROJ / p).exists()]
        if missing:
            raise RuntimeError(f"fed_timeline_demo 자산 없음 {missing} — assets 는 artifacts/phaseG3-v4.3.0 복원(run_log §0), plan·tts 는 `python -m script.plan projects/fed_timeline_demo`(표준 음성)")
        from engine.render import main  # noqa: PLC0415

        self.assertEqual(main([str(PROJ), "--preview", "auto"]), 0)
        chk = json.loads((PROJ / "prev" / "checks.json").read_text(encoding="utf-8"))
        self.assertEqual((chk["hard"], len(chk["items"])), (0, 168))   # v7.4.0 전쟁사 트랙 병합(2026-12-05) 실측 168 — +14: license_mismatch·evidence_layer·period_art_label·casualty_unsourced·symbol_set·war_units_approx·terrain3d_seam·formation_centered·date_jump·battle_sfx·battle_sfx_missing·public_internal_id·bgm_edit_credit(hard), bgm_highlight(warning). 그 전 기록: v7.4.0 중간선거 트랙 병합(2026-12-05) 실측 154 — +9: area·bars·screen_wording·symbol_media·label_flicker(hard), area_dense·bars_no_camera·admin1_label_missing·label_churn(warning). 그 전 기록: v7.4.0 D940 — 등록 수는 골든 프리뷰 실측 145 와 같은 표(test_provenance_e2e, 2026-12-05). 이 시험 자체는 그 컨테이너에 fed 자산이 없어 돌리지 못했다(실측 확인 대상). 그 전 기록: v7.4.0 main 병합(통합 브랜치 + 중국 트랙 UF-160~162 element_gap·label_banned_terms·badge_hold, +3 — 병합 환경에 골든 자산이 없어 실측 확인 대상). v7.4.0 D-0357(전쟁사 전파 묶음 f700a5d0) basemap_upscale·sea_tile_step(+2, 데모는 지도 없음·regression_ref 기록 — 구현 실측 확인 대상). v7.4.0 예산안 공통 장치 병합(+8, 실측 136, 데모 hard 0).  # v7.4.0 D800(UF-400) sentence_still(warning) — 분석 트랙 95455c4d.     # v7.4.0 D-0626·D-0628(전쟁사 29384676) narration_clarity·narration_clarity_note(실측 127, 데모 hard 0). v7.4.0 D-0352(속도 트랙 병합 73713f0d) map_event_covered 등록(실측 125, 데모 hard 0). v7.4.0 D-0349(이란 UF-173 cherry-pick) media_sentence_span·map_opening·map_cover_share·credit_garbled 등록(실측 124, 데모 hard 0). v7.4.0 D-0462(이란 25bc3915 cherry-pick) element_hold·media_overlap 등록(실측 120, 데모 hard 0). v7.4.0 D-0344 — econ 병합 새 검사 9(D-0339 chart_overload·grid_text_cross 등, 실측 118). chart_overload = regression_ref_checks 기록. v7.4.0 D-0333 caption_overflow(미디어 없음 0). v7.4.0 R-0294 판정 label_under_media(지도 마커 없음 0). v7.4.0 D-0327 photo_subject 둘·photo_age. v7.4.0 D-0326 band_line_outside·series_date_convention. v7.4.0 D-0329 badge_covered. v7.4.0 D-0316 flight_unsourced. v7.4.0 D-0312 scene_visual_void. v7.4.0 D-0306 text_restates_narration. v7.4.0 D-0300 inset_jump·inset_side_change. D-0283 clip_date_mismatch(hard). D-0277 axis_empty_band(hard). D-0274 clip_frame·plot_height(hard). 87 → 92(D-0251~D-0257 다섯 검사 누락 정정). D-0267 island_pin_collision(hard). D-0263 flat_lane(hard). D-0261 media_density(hard, 데모는 density_exempt_projects). v7.4.0 새 검사 20(D-0229~D-0248 — 영상 기준 개정, 데모 hard 0 유지). v7.1.0 camera_bounds. v6.0.2 camera_speed·title_backdrop. v5.22.7 label_jump. v5.22.4 camera_per_sentence. v5.22.3 endcard_black. v5.22.2 bgm_decision. v5.22.0 +2 warning. v5.21.14 story geo 4. v5.21.13 quote_in_script(hard). v5.21.12 article_backdrop(hard). v5.21.11 route_label 2(hard). v5.21.10 card_exposure(hard). v5.21.9 camera_continuity(hard).   # v5.18.0 map_contrast·map_contrast_shape(지도 무대 아님 = 0건)   # v5.6.0 flag_territory·badge_over_panel·opening_establish(hard)·weapon_photo(warning), panel_overflow(hard)·route_frame(hard)·timeline_span(hard)·label_collision(hard), v5.3.1 subtitle_overlap, v5.3.0 D-0139 cascade(hard)·cascade_label_hidden(warning), v5.2.0 D-0133 island_label_clip(hard)·island_label_overlap(warning), D-0129 backdrop_main_missing(hard)·card_island(warning), v5.1.0 D-0123·D-0126 backdrop 2·island_overlap·stage_choice, D-0121 §A timeline_rescale, v4.11.0 D-0118 static_window, v4.10.0 D-0116 geo_mismatch, v4.7.0 D-0106 endcard_roll(warning), D-0107 boundary_as_route·geo_unsourced 추가
        prov = json.loads((PROJ / "prev" / "provenance.json").read_text(encoding="utf-8"))
        self.assertTrue(prov["voice"].startswith("supertonic"), prov["voice"])   # v5.23.0 D-0213 — 표준 음성(C0.2), edge 음성 plan 금지
        self.assertEqual(prov["stage"]["name"], "timeline")
        self.assertEqual(prov["genre"], {"name": "macro_monetary", "declared": True, "status": "proposed"})
        self.assertEqual({s["series_id"] for s in prov["series"]}, {"FEDFUNDS", "CPIAUCSL"})
        self.assertEqual(next(s for s in prov["series"] if s["series_id"] == "CPIAUCSL")["missing"], ["2025-10-01"])


if __name__ == "__main__":
    unittest.main()
