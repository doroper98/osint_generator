"""test_provenance_e2e — "이번 영상에 쓰였다"를 산출물로 증명 (docs/handoff/15 P5, 19 부록 B).

`projects/hormuz_korea` 를 `engine.render --preview golden`(골든 25 앵커, 전편 렌더 없음)으로 돌려
`prev/provenance.json` 의 `features_used` 가 v3 기대값과 일치하고, 돌지 않은 단계가 false 로 적혔고
(`stages.render/mix/mux == False`), `drops == []` 인지 본다.

v3.0.0(back_and_forth D-0041, DECISIONS D40): preview 경로·기대값 실물 정정 — 뱃지 8(골든 연출 badge 이벤트 8개,
Phase 1~6.5 provenance 전부 8), 패널 relation(옛 refusal). 19 부록 B·15 §P5 의 "9"·"refusal" 은 문서 오기.
자산이 없는 컨테이너에서는 **오류로 실패**한다(A1 — 관성 방지 테스트는 준비 안 된 곳에서 조용히 넘어가지 않는다).
"""

from __future__ import annotations

import pytest
import hashlib
import json
import subprocess
import sys
import unittest

from tests.anti_inertia._ast_util import REPO

EXPECTED_FEATURES: dict[str, object] = {
    "camera_moves": 5,
    "dips": 4,
    "badges": 8,
    "panels": ["relation", "statement", "timeline", "precedent", "versus"],
    "media": {"clip": 2, "photo": 2, "cutout": 1, "article": 2},
    "label_lod": True,
}
PREP = (
    "hormuz 자산이 없다 — docs/handoff/reports/phase6_5/run_log.md §0·§4 준비 절차:\n"
    "  python tools/fetch_data.py all && python tools/fetch_data.py people media\n"
    "  (assets·media 를 projects/hormuz_korea 로 복사) && python -m geo.prep projects/hormuz_korea\n"
    "  python -m script.plan projects/hormuz_korea   # 표준 음성 Supertonic(C0.2) — edge 는 v5.23.0 V4 삭제"
)


MAP_REASON = "v3 골든 기준 — 사용자 합격본(2026-09-28)은 어두운 지도, 지도 테마 두 개 정식화(D154) 이전 영상"


def _masked_md5(p: Path, box: list[float], pad: int) -> str:
    """도장 상자(+pad)를 0 으로 가린 RGB 픽셀 md5 — 버전 도장 문자열(VERSION)과 무관한 대조(v5.1.0 D-0124)."""
    import math  # noqa: PLC0415

    import numpy as np  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415

    a = np.array(Image.open(p).convert("RGB"))
    x0, y0 = math.floor(box[0]) - pad, math.floor(box[1]) - pad
    x1, y1 = math.ceil(box[2]) + pad, math.ceil(box[3]) + pad
    a[y0:y1 + 1, x0:x1 + 1] = 0
    return hashlib.md5(a.tobytes()).hexdigest()


@pytest.mark.slow   # C8.3(D187) — 느린 묶음(빠른 묶음 -m "not slow" 밖)
class ProvenanceE2ETest(unittest.TestCase):
    def test_hormuz_preview_provenance(self) -> None:
        proj = REPO / "projects" / "hormuz_korea"
        missing = [p for p in ("plan.json", "tts", "assets", "media") if not (proj / p).exists()]
        if missing:
            raise RuntimeError(f"{PREP}\n  없는 것: {', '.join(missing)}")
        run = subprocess.run([sys.executable, "-m", "engine.render", str(proj), "--preview", "golden"],
                             cwd=REPO, capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        prov = json.loads((proj / "prev" / "provenance.json").read_text(encoding="utf-8"))
        features = prov["features_used"]
        for key, value in EXPECTED_FEATURES.items():
            self.assertEqual(features.get(key), value, key)
        self.assertEqual(prov["drops"], [])
        self.assertEqual(prov["preview"]["frames"], 25)
        self.assertTrue(prov["stages"]["preview"])
        for not_run in ("render", "mix", "mux"):
            self.assertIs(prov["stages"][not_run], False, not_run)
        self.assertTrue((proj / "prev" / "sheet.jpg").exists())
        chk = json.loads((proj / "prev" / "checks.json").read_text(encoding="utf-8"))   # v3.1.0 17 §3(D-0047 작업 6)
        self.assertEqual(len(chk["items"]), 168)   # v7.4.0 전쟁사 트랙 병합(2026-12-05) 실측 168 — +14: license_mismatch·evidence_layer·period_art_label·casualty_unsourced·symbol_set·war_units_approx·terrain3d_seam·formation_centered·date_jump·battle_sfx·battle_sfx_missing·public_internal_id·bgm_edit_credit(hard), bgm_highlight(warning). 그 전 기록: v7.4.0 중간선거 트랙 병합(2026-12-05) 실측 154 — +9: area·bars·screen_wording·symbol_media·label_flicker(hard), area_dense·bars_no_camera·admin1_label_missing·label_churn(warning). 그 전 기록: v7.4.0 D940 실측 145(2026-12-05, 골든 자산을 갖춘 환경) — 141 뒤에 등록된 map_theme_legacy(UF-903)·versus_layout_repeat(UF-913)·panel_part_hold·map_still(UF-920) +4. 그 전 기록: v7.4.0 main 병합(통합 브랜치 + 중국 트랙 UF-160~162 element_gap·label_banned_terms·badge_hold, +3 — 병합 환경에 골든 자산이 없어 실측 확인 대상). v7.4.0 D-0634 전파 묶음(D755) basemap_upscale(hard, 골든 = regression_ref 기록)·sea_tile_step(hard, 골든 티어 z5~7 0)(+2). v7.4.0 예산안 공통 장치 병합(sweet-galileo 8f318285 + 예산안 8: spoken_number_visible·sa_obligation·structure_text_offscreen·data_stage_bare_on_backdrop·island_inner_pad·lane_empty·backdrop_subject·island_text_contrast, 실측 136).  # v7.4.0 D800(UF-400) sentence_still(warning) — 분석 트랙 95455c4d.     # v7.4.0 D-0626·D-0628(전쟁사 29384676 cherry-pick) narration_clarity(hard, 전쟁사)·narration_clarity_note(warning) — 골든 프리뷰는 mix.f32 없음 0(+2). v7.4.0 D-1000 S3 map_event_covered(hard, 골든 regression_ref_checks 면제 기록). v7.4.0 D-0470 media_sentence_span·map_opening·map_cover_share(hard, UF-173 — 골든은 regression_ref_checks 면제 기록)·credit_garbled(hard, RIGHTS-AP-002). v7.4.0 D-0462 element_hold·media_overlap(hard, UF-171·172 — 골든은 regression_ref_checks 면제 기록). v7.4.0 D-0339 chart_overload·chart_layers_min·secondary_axis_single·bars_from_zero·estimate_actual_pair·grid_text_cross·bar_border(hard, 골든 = 지도 무대 0). 병합(D-0339) = 쇼케이스 109 + 경제 template_label·invest_notice 2. v7.4.0 D-0333 caption_overflow(hard, 골든 넘침 0). v7.4.0 R-0294 판정 label_under_media(hard). v7.4.0 D-0327 photo_subject_background·photo_subject_unmatched(hard — 골든은 regression_refs 기록)·photo_age(warning). v7.4.0 D-0326 band_line_outside(hard)·series_date_convention(warning) — 골든 series 없음 0. v7.4.0 D-0329 badge_covered(hard, 골든 배지 덮임 25% — 통과). v7.4.0 D-0316 flight_unsourced(hard, 골든 비행 없음 0). v7.4.0 D-0312 scene_visual_void(hard). v7.4.0 D-0306 text_restates_narration(hard). v7.4.0 D-0300 inset_jump(hard)·inset_side_change(warning) — 골든 인셋 없음 0. D-0283 clip_date_mismatch(hard, 골든 strikes·niovi 는 문장 날짜와 같은 시기 — 0). D-0277 axis_empty_band(hard, 골든 series 없음 0). D-0274 clip_frame(hard, 골든 클립 2 = role main 액자 — 골든은 회귀 기준, 아래 참조)·plot_height(hard, 골든 series 없음 0). 87 → 92: D-0251~D-0257 catalog_label_overlap·chart_only_run(골든 exempt_projects D-0271)·chart_world_split·series_label_overlap·chart_edge_bleed 가 빠져 있었다(자산 없어 이 시험이 못 돌던 동안). D-0267 island_pin_collision(hard, 골든 아일랜드 없음 0). D-0263 flat_lane(hard, 골든 series 없음 0). D-0261 media_density(hard, 골든은 density_exempt_projects). D-0250 article_outlet(hard, 골든 0). D-0245·D-0248 — series_unused·panel_dropped·card_over_panel(hard, 골든 0). D-0244 — badge_clipped(hard, 골든 0). D-0241·D-0242 — static_camera·route_speed(골든 story_geo_exempt 면제)·sea_only_frame·unit_ton_glyph(hard, 골든 0). D-0240 — inset_clipped·press_credit(hard)·badge_orphan(warning). D-0238 — media_unused(hard, 골든 0). D-0229 — cutaway_churn·unit_glyph_font·transition_camera(hard)·ratio_graphic·inset_overlap·tempo_density·article_press_missing(warning). v7.1.0 camera_bounds(hard) — 골든 0. v6.0.2 camera_speed·title_backdrop(hard). v5.22.7 label_jump(hard). v5.22.4 camera_per_sentence(hard). v5.22.3 endcard_black(hard). v5.22.2 bgm_decision(hard). v5.22.0 battle_geo·portrait_unused(warning). v5.21.14 route_missing·frame_missing(warning)·_other·_target(hard). v5.21.13 quote_in_script(hard). v5.21.12 article_backdrop(hard). v5.21.11 route_label_cross·overlap(hard). v5.21.10 card_exposure(hard) — 골든 기사 2장 3.32·4.27초. v5.21.9 camera_continuity(hard) — 골든 0.  v5.18.0 D-0161 §4 map_contrast(hard)·map_contrast_shape(warning) — 골든 글자 0. v5.6.0 flag_territory·badge_over_panel·opening_establish(hard)·weapon_photo(warning), panel_overflow(hard)·route_frame(hard)·timeline_span(hard)·label_collision(hard) — 골든 0, v5.3.1 subtitle_overlap(hard), v5.3.0 D-0139 cascade(hard)·cascade_label_hidden(warning) — 지도 무대 골든 0, v5.2.0 D-0133 island_label_clip(hard)·island_label_overlap(warning), D-0129 backdrop_main_missing(hard)·card_island(warning) — 지도 무대 0, v5.1.0 D-0123·D-0126 backdrop_rights·backdrop_repeat·island_overlap(hard)·stage_choice(warning), D-0121 §A timeline_rescale(hard), v4.11.0 D-0118 static_window(warning), v4.10.0 D-0116 geo_mismatch(hard), v4.7.0 D-0107 boundary_as_route(hard)·geo_unsourced(warning), D-0106 endcard_roll(warning), v3.6.0 media_upscaled(warning)·glyph_size(hard), v4.1.0 stage_continuity(hard), v4.2.0 genre_elements(hard), v4.3.0 정직성 4(hard)
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "stage_continuity")["count"], 0)
        for cid in ("backdrop_main_missing", "card_island", "island_label_clip", "island_label_overlap",
                    "cascade", "cascade_label_hidden", "subtitle_overlap"):   # v5.3.0 D-0139 — 골든에는 겹침 카드 없음   # v5.2.0 D-0129·D-0133 — 지도 무대(hormuz)는 새 검사 영향 0
            self.assertEqual(next(i for i in chk["items"] if i["id"] == cid)["count"], 0, cid)
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "genre_elements")["count"], 0)
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "boundary_as_route")["count"], 0)   # v4.7.0 D-0107 D2(b)
        self.assertEqual(len(prov["geo"]["unsourced"]), 3)   # v4.10.0 D-0116 — places 8 은 지명 사전과 맞음, paths 2·인라인 route 1 만 남음
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "geo_unsourced")["count"], 3)
        self.assertEqual(sorted(it["gazetteer"] for it in prov["geo"]["matched"]),   # 골든 좌표 무변경 — 전부 허용 오차 안
                         ["busan_kor", "gulf_of_aden", "irbil_irq", "kharg_island", "seoul_kor", "strait_of_hormuz", "ulsan_kor",
                          "us_embassy_seoul"])
        self.assertEqual(prov["geo"]["mismatch"], [])
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "geo_mismatch")["count"], 0)
        self.assertEqual(prov["genre"], {"name": "geopolitics", "declared": False, "status": "approved"})   # v4.2.0 D-0081 작업 3, v4.3.0 status
        self.assertEqual(prov["stage"], {"name": "mercator", "declared": False, "shots_declared": 0, "instances": {"mercator": 1},
                                         "configs": {"mercator": {"theme": "dark", "theme_reason": MAP_REASON,   # D-0076 작업 7, v4.3.0 configs
                                                                  "map_layers": [], "map_layers_reason": "v3 골든 사용자 합격본 — D-0231"}}})   # v7.4.0 D-0231 골든 도로·강 끔
        # v5.18.0 D-0161 §7·D-0170 §3-4 — 장르(지정학) 기본 light, 골든은 dark 고정 + 사유 → [map-theme-override] warning 1건이 정상
        self.assertEqual(next(i for i in chk["items"] if i["id"] == "map_contrast")["count"], 0)   # v5.18.0 — 골든 지도 글자 대비 통과
        self.assertGreaterEqual(prov["map_contrast"]["required"]["lowest"][0]["ratio"], 4.5)
        self.assertEqual(prov["map_theme"], {"effective": "dark", "source": "direction", "declared": True, "reason": MAP_REASON,
                                             "series": None})   # D-0171 — 시리즈 레지스트리 소속 없음
        self.assertNotIn("series", prov)
        self.assertNotIn("cascade", prov)   # v5.3.0 D-0139 §3 — 겹침 카드를 쓰지 않은 영상(P5)   # v4.3.0 — 데이터 레코드를 그리지 않은 영상
        self.assertEqual(prov["render"]["resolution"]["profile"], "480p")   # v3.6.0 D-0066 작업 1
        self.assertEqual(prov["checks"]["hard"], chk["hard"])
        frames = json.loads((proj / "prev" / "frames.json").read_text(encoding="utf-8"))
        self.assertEqual(len(frames["frames"]), 25)
        # v4.1.0 D-0076 작업 6·8 — 무대 추상화 뒤에도 25컷 픽셀 동일(기준선 = KZ 수정 뒤 hormuz_baseline.json, D-0078)
        # v4.8.0 G7 — 기사 카드 조판·켄 번스 연속 변환(D-0101 §2·D-0104 D6)으로 바뀐 컷을 반영한 phaseG7 기준선(바뀐 컷 = changed_vs_g1)
        # v4.11.0 G10 — 글자 크기 2차 표(D-0118 §3, 자막 22·카드 line 16)로 바뀐 컷을 반영한 phaseG10 기준선(바뀐 컷 = changed_vs_g7)
        # v5.1.0 G12 — 엔딩 카드 버전 도장(D-0124)으로 바뀐 25_END 를 반영한 phaseG12 기준선. 도장은 VERSION 을 따르므로 그 컷은 도장 상자를 가린 md5
        # v5.4.0 G15 — 국경선 글로우 정규 승격(사용자 결정 2026-10-02)으로 25컷 전부 바뀐 phaseG15 기준선. 글로우 끄면 = phaseG12(기록)
        # v5.5.0 G16 — 인물 뱃지 정수리 원 안·이동 경로 고정점(사용자 지적 2026-10-02)으로 9컷 바뀐 phaseG16 기준선
        # v5.6.0 G17 — 뱃지 고정(badge_hold)·가운데 라벨 클램프로 2컷 바뀐 phaseG17 기준선(expected_deltas g17_badge_hold_label_clamp)
        # v5.15.0 Q2 — 인물 뱃지 V2·국기 물결(사용자 결정 D148, 가이드 23 §10)로 8컷 바뀐 phaseQ2 기준선(expected_deltas q2_portrait_flag_d148)
        # v5.17.0 V3 — 목소리 Supertonic M3 + MMS 정렬(D-0167)로 25컷 시각이 바뀐 phaseV3 기준선(expected_deltas v3_voice_supertonic_m3)
        # v7.4.0 D-0306 — 구석 카드(card 이벤트) 폐지(UF-148)로 골든 연출 card 7개 삭제, 7컷 바뀐 phaseD0306 기준선(changed_vs_prev). 옛 기준선 = phaseV3
        # v7.4.0 D-0329 ② — 기사 카드 아래 비치던 배지가 카드 끝으로(p_0145.33). 그 전 D-0325 — 요소 등장·퇴장 ×1.5(UF-159)로 전환 중인 2컷(p_0072.76 관계도 선 상태 전환·p_0211.08 versus 항목 등장)이 바뀐 phaseD0325 기준선. 옛 = phaseD0306
        # v7.4.0 중간선거 트랙 병합(2026-12-05, UF-175 숏 단위 지명 라벨 일정 D-0311) — dark·light 각 8컷의 지명 라벨 상자만 바뀐 phaseUF175 기준선. 옛 = phaseUF921
        # v7.4.0 UF-921(D940) — 자라는 선의 머리·항로 위 배를 표본점 사이까지 보간(RENDER-AP-045)해 6컷이 바뀐 phaseUF921 기준선(changed_vs_prev). 옛 = phaseD0329
        base = json.loads((REPO / "docs" / "handoff" / "reports" / "phaseUF175" / "hormuz_baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(prov.get("border_glow"), {"status": "adopted", "on": True})
        want = {c["png"]: c.get("md5_masked") or c["md5"] for c in base["cuts"]}
        masked = {c["png"] for c in base["cuts"] if c.get("mask")}
        got = {p.name: (_masked_md5(p, base["stamp_box"], base["mask_pad_px"]) if p.name in masked else hashlib.md5(p.read_bytes()).hexdigest())
               for p in (proj / "prev").glob("p_*.png")}
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
