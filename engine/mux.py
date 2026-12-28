"""먹싱·자막·설명문·provenance CLI (v2.1.0, 10 §5, 16 §4).

    python -m engine.mux <proj>   → out/final.mp4, out/final.srt, out/description.txt, out/thumbnail.png, out/provenance.json

- 영상: out/video_noaudio.mp4 + out/mix.f32 → loudnorm(rules audio.loudnorm) + AAC 192k.
- 자막: 문장마다 시작 t0, 끝 t1 + 0.15(골든 SRT 실측), 자막 텍스트(발음 텍스트 아님).
- 설명문: 프로젝트 description.yaml 문안 + plan 으로 계산한 챕터 시각.
- provenance: 이번 렌더에 쓰인 기능(15 P5).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from rules import load_rules
from script.schema import Plan

SR = 44100
SRT_TAIL_SEC = 0.15
AAC_BITRATE = "192k"
DESCRIPTION_CREDITS_HEADING = "크레딧 (영상 밖 표기 — 폰트 등)"
DESCRIPTION_SOURCES_HEADING = "출처 원문 (보도 · 자료 · X 게시물)"
DESCRIPTION_PRESS_HEADING = "사진 출처 (보도 인용)"   # v5.21.0 D-0177 §3
DESCRIPTION_SA_HEADING = "사진·영상 출처 (CC BY-SA — 작가 · 제목 · 라이선스 · 링크 · 변경 사항)"   # v7.4.0 사용자 결정 D612


class Chapter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    at: str      # 장면 id 또는 TITLE
    label: str


class Description(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = 1
    headline: str
    summary: str | list[str]                     # v7.4.0 D-0320 — 문단 목록 허용(전달 패키지 설명 요약 2문단)
    chapters: list[Chapter] = Field(min_length=1)
    footer: list[str] = Field(default_factory=list)
    # v7.4.0 back_and_forth D-0320 §5(UF-177) — 전달 패키지(tools/deliver_package.py) 네 항목 중 제목·태그의 원천. 새 publish.yaml 대신 이 파일을 확장
    title: str | None = None                     # 유튜브 제목(≤ rules delivery_package.title_max_chars)
    alt_titles: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    key_links: list[str] = Field(default_factory=list)   # 설명 '주요 링크'(비면 매체별 첫 원문 링크 key_links_max 개)
    description_text: str | None = None          # v7.4.0 D-0322 — 사람이 쓴 유튜브 설명 전문(지난 영상 소급 — 렌더 준비물 없이). 있으면 도구 생성 대신, 한도 검사는 같다

    def summary_paras(self) -> list[str]:
        return [self.summary] if isinstance(self.summary, str) else list(self.summary)


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(plan: Plan) -> str:
    out = []
    for i, x in enumerate(plan.sentences, 1):
        out.append(f"{i}\n{srt_time(x.t0)} --> {srt_time(x.t1 + SRT_TAIL_SEC)}\n{x.text}\n")
    return "\n".join(out)


def mmss(t: float) -> str:
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"


def chapter_time(plan: Plan, at: str, first: bool) -> float:
    if first:
        return 0.0
    if at == "TITLE":
        return next(c.t0 for c in plan.cards if c.kind == "title")
    if at not in plan.scene_start:
        raise KeyError(f"설명문 챕터의 장면 없음: {at}")
    return plan.scene_start[at]


def build_description(plan: Plan, d: Description, music: list[str] | None = None) -> str:
    """footer 의 `{music}` 자리는 이번 영상이 쓰는 BGM 의 레지스트리 문구(v3.4.0, 규칙 credits.music_description).
    음악을 쓰지 않는데 {music} 가 있으면 오류 — 빈칸으로 조용히 지우지 않는다(P6)."""
    from audio.registry import description_line, with_required_credits  # noqa: PLC0415

    ch = [f"{mmss(chapter_time(plan, c.at, i == 0))} {c.label}" for i, c in enumerate(d.chapters)]
    parts = [d.headline, "", "\n\n".join(d.summary_paras()), "", "챕터", *ch]
    if d.footer:
        fmt = load_rules().credits.music_description
        mus = " · ".join(description_line(m, fmt) for m in music or [])
        for line in d.footer:
            if "{music}" in line and not mus:
                raise ValueError("description.yaml footer 에 {music} 가 있는데 이번 영상은 BGM 을 쓰지 않는다")
        parts += ["", *(line.replace("{music}", mus) for line in d.footer)]
    return with_required_credits("\n".join(parts), music or [])


def description_needed(proj: Path) -> dict:
    """설명문을 쓸 프로젝트인가 — description.yaml 이 있거나 오케스트레이터 프로젝트(project_manifest.json)면 쓴다(없으면 load 가 오류).
    둘 다 없는 스케치·렌더 전용 프로젝트(econ_t2_* 등, 배포 경로 없음)는 건너뛰고 그 사실을 provenance description 에 남긴다(P6 — 조용한 드롭 아님)."""
    if (proj / "description.yaml").exists() or (proj / "project_manifest.json").exists():
        return {"written": True}
    return {"written": False, "reason": "description.yaml·project_manifest.json 없음(스케치·렌더 전용 프로젝트) — 설명문을 만들지 않았다"}


def load_description(proj: Path) -> Description:
    return Description.model_validate(yaml.safe_load((proj / "description.yaml").read_text(encoding="utf-8")))


def rights_exception_warning(prov: dict) -> str | None:
    """`[rights-exceptions]` 경고 한 줄(v5.21.0 D-0177 §6) — provenance rights.exceptions 와 같은 목록. 없으면 None."""
    exc = (prov.get("rights") or {}).get("exceptions") or []
    if not exc:
        return None
    return f"[rights-exceptions] 공개 배포 전 재확인 {len(exc)}건: " + ", ".join(f"{x['ref']}({x['user_exception']})" for x in exc)


def audio_track(mix_f32: Path, total: float) -> tuple[Path, dict]:
    """loudnorm 2패스 필터를 건 AAC 오디오 트랙(v7.4.0 D-1000 S2-9·D-1002 §4) — out/audio_cache/<키>.m4a.
    키 = sha1(mix.f32 바이트 + 필터 문자열 + 샘플링·비트레이트·길이). 같으면 다시 인코딩하지 않는다(문장 수정 뒤 재렌더의 오디오 인코딩 약 59초).
    다르면 인코딩하고 옛 캐시 파일을 지운다(한 벌). 기록 loudnorm.audio = encoded | reused(P5). (경로, loudnorm 기록)."""
    import hashlib  # noqa: PLC0415

    from audio.qa import loudnorm_two_pass, mix_inputs  # noqa: PLC0415

    af, rec = loudnorm_two_pass(mix_f32, total)
    key = hashlib.sha1(mix_f32.read_bytes() + json.dumps([af, SR, AAC_BITRATE, f"{total:.3f}"]).encode()).hexdigest()[:20]
    cdir = mix_f32.parent / "audio_cache"
    cdir.mkdir(exist_ok=True)
    dest = cdir / f"{key}.m4a"
    if dest.exists():
        return dest, {**rec, "audio": "reused"}
    tmp = cdir / f"{key}.tmp.m4a"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *mix_inputs(mix_f32, total), "-af", af, "-ar", str(SR), "-c:a", "aac",
                    "-b:a", AAC_BITRATE, "-t", f"{total:.3f}", str(tmp)], check=True)
    for old in cdir.glob("*.m4a"):
        if old != tmp:
            old.unlink()
    tmp.replace(dest)
    return dest, {**rec, "audio": "encoded"}


def mux_av(video: Path, audio: Path, total: float, dest: Path, comment: str | None = None) -> None:
    """영상 + 인코딩된 오디오 트랙을 다시 인코딩 없이 묶는다(-c copy). comment = mp4 표식(콘티 판·카탈로그 판)."""
    meta = ["-metadata", f"comment={comment}"] if comment else []
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c", "copy",
                    "-t", f"{total:.3f}", "-movflags", "+faststart", *meta, str(dest)], check=True)


def mux(proj: Path, total: float) -> tuple[Path, dict]:
    """영상 + mix → final.mp4. 음량은 2패스 loudnorm(v3.4.0 D-0061 — 측정은 audio/qa.py 한 경로), 오디오 트랙은 audio_track 캐시. (경로, loudnorm 기록)."""
    out = proj / "out" / "final.mp4"
    track, rec = audio_track(proj / "out" / "mix.f32", total)
    mux_av(proj / "out" / "video_noaudio.mp4", track, total, out)
    return out, rec


def asset_usage(P) -> dict:  # noqa: ANN001, N803 — engine.project.Project (순환 import 회피)
    """provenance `assets`: 렌더 전 점검이 불러온 이미지 키(= 렌더가 쓰는 이미지 전부)와 휘장 처리(D-0029 §2)."""
    from engine.provenance import emblem_usage  # noqa: PLC0415
    from script.badges import badge_usage  # noqa: PLC0415

    return {"images_used": sorted(P.R.assets.img), "emblems": emblem_usage(P.events, P.R.assets.emblem_flag),
            "badges": badge_usage(P.plan, P.events)}


def project_provenance(P, stages: dict[str, bool]) -> dict:  # noqa: ANN001, N803 — engine.project.Project
    """이 프로젝트의 provenance 한 벌(15 P5). mux(out/)와 preview(prev/)가 같은 함수를 쓴다(D-0041 §2).
    `stages` 는 이번 산출물에 실제로 돈 단계 — 돌지 않은 단계는 false 로 명시한다."""
    from engine.credits import credit_summary, rights_exceptions  # noqa: PLC0415
    from engine.media_plan import article_candidate_usage, density_report  # noqa: PLC0415
    from engine.provenance import ai_direction_summary  # noqa: PLC0415
    from engine.provenance import build as build_prov  # noqa: PLC0415
    from engine.provenance import bundle_summary  # noqa: PLC0415
    from engine.provenance import camera_summary  # noqa: PLC0415
    from engine.provenance import user_approval  # noqa: PLC0415
    from engine.reserved import avoidance_report  # noqa: PLC0415
    from orchestrator import __version__  # noqa: PLC0415
    from script.labels import check_project_labels  # noqa: PLC0415
    from script.media_suggest import media_usage  # noqa: PLC0415
    from script.plan import load_script  # noqa: PLC0415

    ai = ai_direction_summary(P.root)   # D-0047 작업 9 — AI 연출·시각 검수가 실제로 돌았을 때만 true
    bun = bundle_summary(P.root)        # v3.5.0 D-0063 작업 5 — import-bundle 기록이 있을 때만
    stages = {**stages, "ai_direction": ai is not None, "visual_qa": bool(ai and ai["visual_qa"]), "bundle": bun is not None}
    req = P.R.cache.get("credit_refs") or set()
    prov = build_prov(P.plan, P.keys, P.events, __version__, stages, P.R.tb.word_anchors, asset_usage(P))
    prov["qa"] = {**prov["qa"], **user_approval(P.root)}   # v7.4.0 D-0345 — 게이트 ② 승인 실값(manifest gate_decisions)
    prov["credits"] = credit_summary(req)   # D-0030 §3 — 표기 위치별 종류 개수
    exc = rights_exceptions(req, P.R.assets.rights, P.R.assets.media)   # v5.21.0 — 보도 인용(B) 사진 포함
    if exc:   # v5.15.0 D-0160 — restricted·사용자 예외 자산을 쓴 영상에만(P5·P6)
        prov["rights"] = {"exceptions": exc}
    from engine.credits import sa_obligations  # noqa: PLC0415

    sao = sa_obligations(req, P.R.assets.media)   # v7.4.0 사용자 결정 D612 — CC BY-SA 사진·영상 고지 의무(쓴 영상에만)
    if sao:
        prov.setdefault("rights", {})["sa_obligations"] = sao
    prov["drops"] = [{"record": d["record"], "reason": d["reason"]} for d in P.R.cache.get("direction_drops") or []]   # v7.4.0 D-0331 — 연출이 일부러 뺀 것(시리즈·요소)과 사유(P5·P6)
    prov["reserved"] = {"avoidance": avoidance_report(P), "badge_delays": P.R.cache.get("badge_delays") or []}   # D-0033 §2 — 카드 영역 때문에 비킨·흐린 뱃지. badge_delays = v7.4.0 D-0329 ② 전면 덮개 뒤로 미룬 배지
    mus = sorted(r for r in (P.R.cache.get("credit_refs") or set()) if r.startswith("music."))
    segs = P.R.cache.get("bgm_segments", 1 if mus else 0)
    prov["narration_clarity"] = P.R.cache.get("narration_clarity")   # v7.4.0 D-0626·D-0628 — 검사가 잰 경우만(mix 없으면 None)
    prov["audio"] = {"bgm": mus or None, "bed_gain": load_rules().audio.bed_gain,    # v3.4.0 — bgm null = 음악 없음(명시 상태, F1)
                     "crossfades": max(0, segs - 1),
                     **({"no_music_decision": nd} if (nd := (P.R.cache.get("music") or {}).get("no_music_decision")) else {})}   # v5.22.2 UF-16
    if stages.get("mix") and mus:   # v4.6.0 D-0097 작업 5 — 베드 저음 보강 적용 값·측정치(믹서 기록 out/bed_stats.json). 음악 없으면 기록 없음(P5)
        from audio.qa import load_bed_stats  # noqa: PLC0415

        bs = load_bed_stats(P.root / "out")
        if bs is not None:
            prov["audio"]["bed_bass"] = {"applied": bs.applied.model_dump(), "ratio_db": {"before": bs.before.ratio_db, "after": bs.after.ratio_db},
                                         "rise_db": bs.rise_db, "swell_at": bs.swell_at, "bands_hz": {"bass": list(bs.bass_band_hz), "mid": list(bs.mid_band_hz)}}
    ca = P.root / "out" / "clip_audio.json"   # v7.4.0 D-0274 §2③ — 믹서가 클립 원음을 섞었을 때만(전편·콘티 판·카탈로그 판 모두 mix.f32 를 쓴다)
    if (stages.get("mix") or getattr(P, "animatic", False) or getattr(P, "catalog", False)) and ca.exists() \
            and any(e["type"] == "clip" for e in P.events):
        prov["audio"]["clip_audio"] = json.loads(ca.read_text(encoding="utf-8"))["clips"]
    sl = P.root / "out" / "sfx_log.json"   # v7.4.0 D-0629 §2 — 녹음 효과음 층을 깐 경우만: 원천·겹친 수·시간차·음높이 범위(P5)
    if any(c.get("kind") == "battle" for c in P.R.cache.get("sound_cues") or []) and sl.exists():
        prov["audio"]["sfx"] = json.loads(sl.read_text(encoding="utf-8"))["cues"]
    if P.R.credits is not None and any(c.kind == "end" for c in P.plan.cards):   # v4.7.0 D-0106 1-C — 엔딩 카드 롤(없으면 기록 없음)
        from engine.fullcards import credit_place, endcard_roll, notice_reserve, project_credit_sections, version_stamp  # noqa: PLC0415

        dist, v = endcard_roll(project_credit_sections(P.R), credit_place(P.R), notice_reserve(P.R))
        prov["end_card"] = {"version_stamp": version_stamp()}   # v5.1.0 D-0124 — 화면 도장 = "v" + repo_version(테스트)
        if dist > 0:
            prov["end_card"].update({"roll_px": round(dist, 1), "roll_px_per_sec": round(v, 2)})
    # v3.6.0 D-0066 작업 1 — 이 산출물의 출력 프로파일. 전편은 render 가 남긴 out/render.json(영상을 만든 프로파일), 프리뷰는 P.R.out
    rj = P.root / "out" / "render.json"
    prov["render"] = {"resolution": (json.loads(rj.read_text(encoding="utf-8"))["resolution"]
                                     if stages.get("render") and rj.exists() else P.R.out.record())}
    if P.R.cache.get("source_notes"):   # v5.6.0 — 참조 출처 화면 표기를 쓴 영상만(P5)
        prov["source_note"] = {"sentences": len(P.R.cache["source_notes"]),
                               "links": sorted({u for v in P.R.cache["source_notes"].values() for u in v.split(" · ")[1:]})}
    if P.R.cache.get("badge") is not None:   # v4.8.0 D-0111 A — 버린 인물 뱃지 연출 R(적응 크기)
        prov["badge"] = P.R.cache["badge"]
    gc = P.R.cache.get("geo_check") or {}
    if gc.get("unsourced") is not None:   # v4.7.0 D-0107 D2(b) — 지도 무대 좌표 중 근거 대조 안 된 것(checks [geo-unsourced] 와 같은 값). 지도 없으면 기록 없음(P5)
        prov["geo"] = {"unsourced": gc["unsourced"], "matched": gc.get("matched") or [],   # v4.10.0 D-0116 — 지명 사전과 맞은 좌표·불일치
                       "mismatch": gc.get("mismatch") or []}
    if P.R.cache.get("island") is not None or any(e["type"] == "island" for e in P.events):   # v5.1.0 D-0126 — 아일랜드(없으면 기록 없음, P5)
        from engine.island import island_boxes  # noqa: PLC0415

        prov["islands"] = [{"name": n, "t0": round(a, 2), "t1": round(b, 2), "box": [round(v, 1) for v in bx]}
                           for n, a, b, bx in island_boxes(P.events, P.R.assets.media_assets, P.R.stage.name)]
        prov["island"] = P.R.cache.get("island")   # lane_h_effective(Q2 A)
    if getattr(P.R.stage, "name", None) == "studio":   # v7.4.0 UF-902·UF-903(D910) — 스튜디오 무대: 모양 하나 + 배경 공간 흐름(전역 시각 t). 다른 무대면 기록 없음(P5)
        from engine.style import STUDIO  # noqa: PLC0415

        prov["studio"] = {"look": "light_gray_cyclorama", "background": "per_frame_t", "drift": STUDIO.drift.model_dump()}
    if P.R.cache.get("structure") is not None:   # v7.4.0 D-1003 §3 — 구성 무대 레코드·원본 지문 대조(없으면 기록 없음, P5)
        prov["structure"] = P.R.cache["structure"]
    ic = P.R.cache.get("island_check")
    if ic is not None and (ic["card_overlap"] or prov.get("islands")):   # v5.2.0 D-0129 §C — checks [card-island] 와 같은 값
        prov["island"] = {**(prov.get("island") or {}), "card_overlap": ic["card_overlap"]}
        if "label_clip" in ic:   # v5.2.0 D-0133 §2·§3 — checks [island-label-clip]·[island-label-overlap] 와 같은 값, label_flip = 반전·클램프가 실제로 돈 라벨
            prov["island"].update({k: ic[k] for k in ("label_clip", "label_overlap", "label_flip") if k in ic})
    cas = [e for e in P.events if e["type"] == "cascade"]
    if cas:   # v5.3.0 D-0139 §3·§6 — 겹침 카드(없으면 기록 없음, P5). status = rules cascade.status, hidden_labels = checks [cascade-label-hidden] 와 같은 값
        from engine.checks import cascade_label_report  # noqa: PLC0415
        from engine.style import CASCADE  # noqa: PLC0415

        prov["cascade"] = {"status": CASCADE.status, "events": len(cas), "items": sum(len(e["items"]) for e in cas),
                           "hidden_labels": cascade_label_report(P)["hidden_labels"]}
    qs = [e for e in P.events if e["type"] == "quote"]
    if qs:   # v5.3.1 인물 발언 중앙 인용(시안) — 쓰인 영상에만(P5)
        from engine.style import QUOTE  # noqa: PLC0415

        prov["quote"] = {"status": QUOTE.status, "count": len(qs), "speakers": sorted({e["speaker"] for e in qs})}
    if getattr(P.R.stage, "border_glow", False):   # v5.3.1 국경선 글로우(시안) — 켠 영상에만(P5)
        from engine.style import BORDER_GLOW  # noqa: PLC0415

        prov["border_glow"] = {"status": BORDER_GLOW.status, "on": True}
    if any(e["type"] == "article" for e in P.events):   # v5.1.0 D-0121 §C — 기사 프레스 v2(프레스 사진 none = 블러 무대 폴백, 헤드라인 원문|번역)
        from engine.layers.article import article_usage  # noqa: PLC0415

        prov["article"] = article_usage(P.events)
    if P.R.cache.get("backdrop"):   # v5.1.0 D-0123 §3 — 배경 사진(등장 순)·서로 다른 수. 배경 없으면 기록 없음(P5)
        prov["backdrop"] = {"photos": P.R.cache["backdrop"]["photos"], "unique": P.R.cache["backdrop"]["unique"]}
        if ic is not None:   # v5.2.0 D-0129 §B — checks [backdrop-main-missing] 와 같은 값
            prov["backdrop"]["main_missing"] = ic["main_missing"]
    if P.R.cache.get("timeline") is not None:   # v5.1.0 D-0121 §A — 시간축 축 스케일 변화(checks [timeline-rescale] 와 같은 값)
        prov["timeline"] = {"w_changes": P.R.cache["timeline"]["w_changes"]}
    pc = P.R.cache.get("pacing")
    if pc is not None:   # v4.11.0 D-0118 §1 — 정적 구간(checks [static-window] 와 같은 값)·느린 푸시인 적용 범위
        prov["pacing"] = {"window_sec": pc["window_sec"], "min_changes": pc["min_changes"], "static_windows": pc["static_windows"],
                          "creep": {"ranges": pc["creep"], "w_ratio": pc["creep_w_ratio"]} if pc["creep"] else None}
    prov["animatic"] = bool(getattr(P, "animatic", False))   # v4.9.0 D-0108 — 콘티 판 여부(전편 false, 콘티 판 true + animatic_run)
    prov["catalog"] = bool(getattr(P, "catalog", False))     # v7.4.0 D-0251 — 카탈로그 판 여부(전편 false, 카탈로그 판 true + catalog_run)
    from engine.checks import chart_only_runs  # noqa: PLC0415

    prov["chart_only_runs"] = [list(r) for r in chart_only_runs(P)]   # v7.4.0 D-0252 — 차트·카드만 보인 구간(검사 [chart-only-run] 과 같은 값)
    from engine.checks import regression_ref  # noqa: PLC0415

    prov["regression_ref"] = regression_ref(P)   # v7.4.0 D-0311 — 회귀 기준 id(qa_checks.regression_refs, direction project_id·폴더 이름 폴백) 또는 null
    from engine.checks import flat_lanes, media_density  # noqa: PLC0415
    from rules import load_rules as _load_rules  # noqa: PLC0415
    _R = _load_rules()

    from engine.checks import density_kinds, media_density_breakdown  # noqa: PLC0415

    md_kinds = density_kinds(P)
    md_n, md_v = media_density(P.events, P.plan.total, md_kinds)   # v7.4.0 D-0262 ② — 면제 프로젝트도 검사는 돌고 기록(hard 만 면제)
    prov["media_density"] = {"count": md_n, "value": round(md_v, 3), "min": _R.media_beats.min_density_per_min,
                             "exempt": prov["regression_ref"] is not None,
                             "kinds": list(md_kinds), "by_kind": media_density_breakdown(P.events, md_kinds)}   # v7.4.0 D-0618 — 종류별 셈

    if P.R.cache.get("series_range"):   # v7.4.0 D-0263 — 레인 값 범위·화면에 보인 세로 폭 비율(검사 [flat-lane] 과 같은 값). series 없으면 기록 없음(P5)
        fl = {lane: round(r, 3) for lane, r, _ in flat_lanes(P)}
        prov["lane_range"] = {lane: {"range": list(rng), "visible_ratio": fl.get(lane)} for lane, rng in P.R.cache["series_range"].items()}
        from engine.checks import plot_height  # noqa: PLC0415

        ph = plot_height(P)   # v7.4.0 D-0274 §1① — 검사 [plot-height] 와 같은 값
        if ph is not None:
            prov["plot_height"] = {"plot_px": round(ph[0], 1), "inner_px": round(ph[1], 1), "ratio": round(ph[0] / ph[1], 3),
                                   "min": _R.island.chart.plot_min_ratio}
    pl = P.R.cache.get("pin_labels")
    if pl is not None:   # v7.4.0 D-0274 §1② — 값 레인 위 핀 라벨 단(+1·+2 선 위, −1·−2 아래, None = 점만)·교차(검사 [island-pin-collision] 과 같은 값)
        prov["pin_labels"] = {"rows": pl["rows"], "dropped": pl["dropped"], "collisions": len(pl["collisions"])}
    from engine.style import FPS  # noqa: PLC0415

    tracks = {e["inset"].get("mid") or f"flight@{e['t0']:.2f}": {"side": e["inset_track"]["side"], "basis": e["inset_track"]["basis"],
              "moves": [[round(f / FPS, 2), a, b, round(mf / FPS, 2)] for f, a, b, mf in e["inset_track"]["moves"]]}
              for e in P.events if e["type"] == "flight" and e.get("inset_track")}
    if tracks:   # v7.4.0 D-0305 ② — 인셋 자리 근거(예측 고정 / sticky 보간), 돌지 않은 영상은 기록 없음(P5)
        prov["inset_tracks"] = tracks
    prov["stage"] = P.R.cache.get("stage")   # v4.1.0 D-0076 작업 7 — 무대(name·declared·shots_declared·instances)
    t3 = P.R.cache.get("terrain3d_segments")
    if t3:   # v7.4.0 D-0615 §1 — terrain3d 구간 수·총 길이·숏·궤도·'개략' 출처 줄(돈 영상만, P5)
        from engine.layers.terrain3d import approx_line  # noqa: PLC0415

        forces = P.R.cache["terrain3d_forces"]
        prov["terrain3d"] = {"segments": [{"id": s.sid, "t_in": round(s.t_in, 2), "t_out": round(s.t_out, 2), "shots": s.shot_index,
                                           "orbits": [[round(a, 2), round(b, 2)] for a, b in s.orbits]} for s in t3],
                             "count": len(t3), "total_sec": round(sum(s.t_out - s.t_in for s in t3), 2),
                             "forces": {"units": len(forces.units), "factions": sorted(forces.factions), "sources": forces.sources,
                                        "approximate": forces.approximate, "emblems": P.R.cache.get("terrain3d_emblems") or {}},
                             "approx_line": approx_line(forces),
                             "seam": P.R.cache.get("terrain3d_seam")}   # D-0619 ① — 이음 창 이웃 프레임 MAD(검사가 돈 경우만)
    from engine.typography import CONTRAST_FIXED as lcf  # noqa: PLC0415 — 프리뷰(같은 프로세스)
    rjf = P.root / "out" / "render.json"
    if stages.get("render") and rjf.exists():   # v5.21.4 D-0190 §3-1 — 전편은 렌더 청크 기록(render.json)이 정본
        lcf = json.loads(rjf.read_text(encoding="utf-8")).get("map_contrast_fix") or {}
    if lcf:   # v5.21.2 D-0186 §2-1 — 국소 대비 보정을 받은 지명(이름 → 보정 전 최저 대비). 보정이 없으면 기록 없음(P5)
        prov["map_contrast_fix"] = {"labels": {k: round(v, 2) for k, v in sorted(lcf.items())}}
    if P.R.cache.get("map_theme") is not None:   # v5.18.0 D-0161 §7 — 지도 테마(name·declared·genre_default·reason), 지도 무대만
        prov["map_theme"] = P.R.cache["map_theme"]
    if P.R.cache.get("skin") is not None:   # v7.4.0 C0.0·UF-906(D917) — 디자인 시스템(팔레트·무대), 켜진 영상만(P5)
        prov["skin"] = P.R.cache["skin"]
    ml = getattr(P.R.stage, "map_layers", None)
    if ml is not None and isinstance(prov.get("features_used", {}).get("map_layers"), dict):   # v7.4.0 D-0231 — 실제 켠 지도 레이어와 사유
        f = prov["features_used"]["map_layers"]
        f.update({k: (f.get(k, 0) if k in ml else 0) for k in ("roads", "rivers")},   # 끈 레이어는 돌지 않았다(P5)
                 enabled=list(ml), reason=getattr(P.R.stage, "map_layers_reason", None))
    lp = getattr(P.R.stage, "label_plan", None)
    if lp is not None and isinstance(prov.get("features_used"), dict):   # v7.4.0 D-0311(UF-175) — 숏 단위 라벨 일정 사용(없으면 기록 없음, P5)
        prov["features_used"]["label_plan"] = lp.stats()
    g = P.R.cache.get("genre") or {}
    prov["genre"] = {"name": g.get("name"), "declared": g.get("declared"), "status": g.get("status")}   # v4.2.0 D-0081 작업 3, v4.3.0 status(proposed 사용 기록)
    from genres.load import load_genre, load_order  # noqa: PLC0415

    order = load_order(P.root)   # v4.4.0 D-0090 작업 4 — 주문(20 §11)과 사용자 결정 상태(by default = 사용자 미확정)
    if order is not None:
        prov["order"] = {"topic": order.topic, "genre": order.genre,
                         "decisions": {k: {"value": d.value, "by": d.by, "ref": d.ref} for k, d in order.decisions.items()}}
        if "bgm" in prov["order"]["decisions"] and "audio" in prov:   # v7.4.0 D-0619 ④ — 결정 기록 옆에 실제로 깐 곡(정본 audio.bgm)을 같이 둔다(P5)
            prov["order"]["decisions"]["bgm"]["played"] = prov["audio"]["bgm"]
    new = sorted({e["id"] for e in P.events if e["type"] == "primitive"} & set(load_genre(g["name"]).primitives.new)) if g.get("name") else []
    if new:   # v4.4.0 — 새 요소(20 §4.1)의 사용자 승인 상태. 주문에 없으면 pending
        appr = order.decisions.get("elements_approval") if order is not None else None
        prov["elements"] = {"new": new, "approval": appr.value if appr else "pending", "by": appr.by if appr else "default"}
    if P.R.cache.get("series_records"):   # v4.3.0 D-0084 작업 6 — 이번 영상이 그린 데이터 레코드(15 P5)
        prov["series"] = [{"series_id": r.series_id, "as_of": r.as_of, "license": r.license, "source_url": r.source_url,
                           "transform": r.transform.op, "missing": [d.isoformat() for d in r.missing_dates()]}
                          for r in P.R.cache["series_records"]]
    prov["camera"] = camera_summary(P.root, P.keys, P.R.stage)        # v3.3.0 — 카메라 제안 suggested/used(D-0056, 제안은 옵션)
    prov["lint_warnings"] = P.warnings                       # 연출 경고(관계선 과다·연표 겹침·미디어 배치/밀도) — 오류 아님
    from script.media_table import article_sids  # noqa: PLC0415

    arts = article_sids(P.root) if (P.root / "script.yaml").exists() else None
    prov["media"] = {**media_usage(P.plan, P.events, arts),  # v2.5.5 — 14 §10 제안·사용·밀도·배치(D-0036)
                     "density": density_report(P.events, P.R.tb, P.plan.total),
                     "articles": article_candidate_usage(P.root, P.plan, P.events),   # v5.19.0 D-0163 §2 — 기사 카드 후보·사용·안 쓴 사유
                     "placement": P.R.cache.get("media_placement", {})}
    labels = check_project_labels(P.root, load_script(P.root))   # v3.0.0 — 검증 라벨 집계(D-0043 §4), 도시어 없으면 None
    prov["script"] = {"labels": labels.counts() if labels is not None else None}
    if bun is not None:
        prov["bundle"] = bun
    if ai is not None:
        prov["ai_direction"] = ai
        prov["prompts"] = {"director": ai["prompt_sha1"]}
        prov["qa"] = {**prov["qa"], "auto_iterations": len(ai["revisions"]),
                      "visual_qa": [q["verdict"] for q in ai["visual_qa"]]}
    return prov


class AnimaticDeliverError(RuntimeError):
    """deliver 가 콘티 판(또는 카탈로그 판, v7.4.0 D-0251)을 받았다(v4.9.0 D-0108 — 배포 사고 방지, 15 P6)."""


def refuse_animatic(video: Path) -> None:
    """영상 mp4 메타데이터 comment 가 콘티 판·카탈로그 판 표식(rules animatic.mp4_comment·catalog.mp4_comment)이면 오류.
    검토용 판을 video_noaudio.mp4 로 복사해도 잡는다."""
    rules = load_rules()
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "default=nw=1:nk=1", str(video)],
                       capture_output=True, text=True, check=True)
    for name, block in (("콘티 판(animatic)", rules.animatic), ("카탈로그 판(catalog)", rules.catalog)):   # 표식 목록(D-0252 — 비교 한 곳)
        if r.stdout.strip() == block.mp4_comment:
            raise AnimaticDeliverError(f"{video.name} 은 {name}이다 — 배포(deliver) 금지. 전편은 `python -m engine.render <proj> --jobs N`")


def main(argv: list[str] | None = None) -> int:
    from engine.credits import RightsError, credit_lines, description_credits, description_press_photos, description_sources  # noqa: PLC0415
    from engine.project import ProjectError, load_project  # noqa: PLC0415
    from schemas.engine_models import StageResult  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="engine.mux")
    ap.add_argument("proj", type=Path)
    args = ap.parse_args(argv)
    proj = args.proj.resolve()
    try:
        outd = proj / "out"
        if (outd / "video_noaudio.mp4").exists():
            refuse_animatic(outd / "video_noaudio.mp4")   # v4.9.0 D-0108 — 콘티 판은 deliver 거부(프로젝트 로드 전에)
        P = load_project(proj)  # noqa: N806 — 연출·권리 점검을 다시 통과해야 provenance 를 쓴다
        for need in ("video_noaudio.mp4", "mix.f32"):
            if not (outd / need).exists():
                raise ProjectError(f"out/{need} 없음 — engine.render / audio.mix 먼저")
        from engine.timing import last_run_start, stage_timer, summarize  # noqa: PLC0415 — D-1000 S0

        with stage_timer(proj, "mux.final.encode", step="loudnorm_mux"):
            final, loud = mux(proj, P.plan.total)
        (outd / "final.srt").write_text(build_srt(P.plan), encoding="utf-8")
        (outd / "credits.txt").write_text("\n".join(credit_lines(P.R.credits, P.R.assets.rights, P.R.assets.media,
                                                                  P.R.cache.get("credit_refs"), P.R.cache.get("cited_sources"),
                                                                  P.R.cache.get("series_records"), P.R.cache.get("press_by_scene"))) + "\n",
                                          encoding="utf-8")
        req = P.R.cache.get("credit_refs") or set()
        desc_rec = description_needed(proj)   # 스케치·렌더 전용 프로젝트(설명문·매니페스트 없음)는 설명문을 건너뛰고 기록한다
        if desc_rec["written"]:
            desc = build_description(P.plan, load_description(proj), sorted(r for r in req if r.startswith("music.")))
            dcred = description_credits(P.R.assets.rights, req)   # D-0030 — 카드에 안 넣는 종류(폰트)는 설명문에
            if dcred:
                desc += "\n\n" + DESCRIPTION_CREDITS_HEADING + "\n" + "\n".join(dcred)
            dsrc = description_sources(P.R.cache.get("cited_sources"))   # v3.2.0 18 §6 — 원문 링크 전부(없으면 사유)
            if dsrc:
                desc += "\n\n" + DESCRIPTION_SOURCES_HEADING + "\n" + "\n".join(dsrc)
            dpress = description_press_photos(req, P.R.assets.media)   # v5.21.0 D-0177 §3 — 보도 인용(B) 사진 출처 줄
            if dpress:
                desc += "\n\n" + DESCRIPTION_PRESS_HEADING + "\n" + "\n".join(dpress)
            from engine.credits import description_sa_credits  # noqa: PLC0415

            dsa = description_sa_credits(req, P.R.assets.media)   # v7.4.0 D612 — CC BY-SA 사진·영상 고지(작가·제목·라이선스·링크·변경)
            if dsa:
                desc += "\n\n" + DESCRIPTION_SA_HEADING + "\n" + "\n".join(dsa)
            (outd / "description.txt").write_text(desc, encoding="utf-8")
        elif (outd / "description.txt").exists():
            (outd / "description.txt").unlink()   # 지난 실행의 설명문이 이번 영상 것처럼 남지 않게
        # v7.4.0 사용자 의견 UF-923(D938) — 썸네일(제목 카드 프레임 + 옅은 테두리)을 완성본과 함께 쓴다(전달물에서 빠지지 않게).
        # 배포 경로 없는 프로젝트(설명문을 쓰지 않는 스케치·렌더 전용)와 제목 카드 없는 영상은 만들지 않고 사유를 남긴다
        # CLAUDE.md C13(중간선거 트랙 UF-177·178) — 같은 모듈이 png·jpg(≤ 2 MB)·json 을 쓴다(tools/deliver_package 가 jpg 를 싣는다)
        from engine.thumbnail import FILE as THUMB_FILE  # noqa: PLC0415, N811
        from engine.thumbnail import make as make_thumbnail  # noqa: PLC0415

        if desc_rec["written"]:
            thumb_rec = make_thumbnail(proj)
        else:
            for stale in (THUMB_FILE, "thumbnail.jpg", "thumbnail.json"):
                (outd / stale).unlink(missing_ok=True)
            thumb_rec = {"written": False, "reason": "description.yaml·project_manifest.json 없음(스케치·렌더 전용 프로젝트) — 썸네일을 만들지 않았다"}
        prov = project_provenance(P, {"plan": True, "geo": True, "preview": (proj / "prev" / "provenance.json").exists(),
                                      "render": True, "mix": True, "mux": True, "ai_direction": False, "visual_qa": False})
        from engine.checks import check_audio  # noqa: PLC0415 — v3.4.0 오디오 QA(검사기 하나)

        issues, warns, qa = check_audio(P)
        (outd / "audio_qa.json").write_text(json.dumps({**qa, "hard": issues, "warnings": warns}, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
        prov["audio"] = {**prov["audio"], "loudnorm": {"passes": 2, **loud}, "qa": {"hard": issues, "warnings": warns,
                                                 **{k: qa[k] for k in ("final_loudness", "music_under_narration_db", "mix_peak", "bed_bass_ratio_db", "bed_bass_rise_db")}}}
        from engine.provenance import preview_carry  # noqa: PLC0415

        pc = preview_carry(proj)   # v5.22.5 D208 — 프리뷰 검사·사용자 의견 장치 결과(출처·연출 지문 대조와 함께, P5)
        if pc is not None:
            prov["checks"] = {"source": pc["source"], "direction_sha1": pc["direction_sha1"],
                              "from_current_direction": pc["from_current_direction"], **pc["checks"]}
            prov["user_feedback_guards"] = pc["user_feedback_guards"]
            if pc["from_current_direction"] is not True:
                warns = [*warns, f"[preview-stale] 프리뷰 검사 연출 지문이 현재 연출과 다르거나 없음 ({pc['direction_sha1']}) — "
                                 "전편 provenance checks 는 그 프리뷰 기준"]
        prov["description"] = desc_rec
        if not desc_rec["written"]:
            warns = [*warns, f"[description-skipped] {desc_rec['reason']}"]
        prov["thumbnail"] = thumb_rec
        if not thumb_rec["written"]:
            warns = [*warns, f"[thumbnail-skipped] {thumb_rec['reason']}"]
        tsum = summarize(proj, last_run_start(proj, "render.final.frames"))
        if tsum is not None:   # D-1000 S0 — 마지막 전편 렌더부터 이 mux 까지(돈 단계만, P5)
            prov["timings"] = tsum
        (outd / "provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=1), encoding="utf-8")
        if issues:
            raise ProjectError("오디오 QA hard 실패:\n" + "\n".join(issues))
        rx = rights_exception_warning(prov)
        if rx is not None:   # v5.21.0 D-0177 §6 — 사용자 예외 자산(보도 인용·인물 예외)은 조용히 지나가지 않는다
            warns = [*warns, rx]
            print(rx, file=sys.stderr)
        res = StageResult(ok=True, stage="mux", provenance=prov, warnings=warns,
                          artifacts={"final": str(final), "srt": str(outd / "final.srt"),
                                     **({"description": str(outd / "description.txt")} if desc_rec["written"] else {}),
                                     **({"thumbnail": str(outd / THUMB_FILE)} if thumb_rec["written"] else {}),
                                     "credits": str(outd / "credits.txt"), "provenance": str(outd / "provenance.json")})
    except (ProjectError, RightsError, AnimaticDeliverError, KeyError, ValueError, OSError, subprocess.CalledProcessError) as ex:
        res = StageResult(ok=False, stage="mux", errors=[str(ex)])
    print(json.dumps(res.model_dump(), ensure_ascii=False))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
