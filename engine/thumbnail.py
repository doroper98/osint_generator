"""썸네일 CLI (v7.4.0 CLAUDE.md C13 — 사용자 의견 UF-177·UF-178, D540·D542 · UF-923·UF-924, D938).

    python -m engine.thumbnail <proj>                    → out/thumbnail.png(1280×720) · out/thumbnail.jpg(≤ rules thumbnail.jpg_max_bytes) · out/thumbnail.json
    python -m engine.thumbnail <proj> --from-video <mp4> → 지난 영상(out/ 준비물 없음) — 전달본 프레임 위에 같은 타이틀 카드

사용자 원문(2026-11-06, C13 정본): "썸네일은 제목 페이지에서 제목을 좀 더 키우고(필요하다면 어색하지 않은 줄바꿈 가능) 주위에 금빛 얇은 선
테두리를 최외곽에서 조금 떨어진 곳에 고급지게 그려서 만들어. 이건 영상 줄때 매번 만들어서 주는 규칙으로 하자." · "썸네일 아주 만족해."
(2026-11-17) "썸네일 이미지도 같이 줘. 제목이 표시 되는 이미지있지? 그거면 될거 같아. 그리고 내가 옅은 테두리를 썸네일로 하기로 규약을 정한거 같은데."
· "저 이미지 외곽 테두리가 아니라 이미지 외곽에서 몇 px 들어와서 그려지는 고급진 테두리를 말하느거잖아"

- 장면 = 타이틀 카드 구간 rules thumbnail.title_at 시각의 렌더 프레임(engine.render.render_frame — 영상에 없는 화면을 따로 만들지 않는다).
  타이틀 카드는 영상과 같은 함수(engine.fullcards — skin 무대 draw_title_skin, 옛 무대 draw_title_card)로 완전히 보이는 상태로 그리고,
  제목만 rules thumbnail.title_scale 배·필요하면 2줄, 가장자리에서 rules thumbnail.border.inset 안쪽에 금빛 얇은 선 한 줄.
- 장르 테마(geo_econ·war_history)는 색 값만 다르다(UF-178). 기본 = 장르, --theme 로 덮으면 사유 필수.
- engine.mux 가 완성본을 만들 때 같이 부른다(UF-923 — 전달물에서 빠지지 않게). 제목 카드가 없는 프로젝트는 만들지 않고 사유를 돌려준다(P6).
- 썸네일 전용 문구·화살표·얼굴 확대·AI 그림 없음. 마지막 줄에 StageResult JSON.
(중간선거 트랙의 tools/thumbnail.py 를 이 모듈로 옮겼다 — 구현 하나, C11 P2. 2026-12-05 병합)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

from engine.style import FPS, output_profile
from rules import load_rules

T = load_rules().thumbnail
FILE = "thumbnail.png"
JPG = "thumbnail.jpg"
FULLSCREEN_EVENTS = ("quote", "article")   # 화면 전체를 덮는 글자 카드 — 썸네일 바탕이면 큰 제목 뒤로 글자가 비친다(D-0324)


class ThumbnailError(ValueError):
    """썸네일을 만들 수 없다(크기 불일치·용량 초과·카드가 그려지지 않음) — 조용히 다른 모양으로 내보내지 않는다(15 P6).
    ValueError 라 engine.mux 가 완성본 단계 실패로 받는다(썸네일 없이 전달하지 않는다, C13 ①)."""


def title_time(cards: list) -> float | None:
    """썸네일 바탕 시각 — 제목 카드 구간의 title_at 비율 지점. 제목 카드가 없으면 None."""
    for c in cards:
        if c.kind == "title":
            return c.t0 + (c.t1 - c.t0) * T.title_at
    return None


def title_card_time(plan: object) -> tuple[float, float]:
    """제목 카드 (t0, t1) — 없으면 ThumbnailError(--from-video 용)."""
    cs = [c for c in plan.cards if c.kind == "title"]  # type: ignore[attr-defined]
    if not cs:
        raise ThumbnailError("plan 에 타이틀 카드가 없다 — 썸네일은 타이틀 카드 장면으로만 만든다")
    return cs[0].t0, cs[0].t1


def resolve_theme(proj: Path, theme: str | None = None, reason: str | None = None) -> tuple[str, str, str | None]:
    """(테마 이름, 출처, 사유) — v7.4.0 D-0321(UF-178, CLAUDE.md C13). 기본 = order.yaml genre → rules thumbnail.theme_default_by_genre
    (order.yaml 이 없으면 direction.yaml genre, 둘 다 없으면 genres.load.DEFAULT_GENRE). 매핑에 없는 장르 = theme_fallback.
    --theme 로 덮어쓰면 사유 필수(provenance theme_reason)."""
    import yaml  # noqa: PLC0415

    from genres.load import DEFAULT_GENRE  # noqa: PLC0415

    if theme is not None:
        if theme not in T.themes:
            raise ThumbnailError(f"--theme {theme!r} 는 rules thumbnail.themes 에 없다: {sorted(T.themes)}")
        if not (reason or "").strip():
            raise ThumbnailError("--theme 로 장르 기본 테마를 덮어쓸 때는 --theme-reason 이 필요하다(C13)")
        return theme, "override", reason
    genre = None
    for f in ("order.yaml", "direction.yaml"):
        if (proj / f).exists():
            genre = (yaml.safe_load((proj / f).read_text(encoding="utf-8")) or {}).get("genre")
            if genre:
                break
    genre = genre or DEFAULT_GENRE
    return T.theme_default_by_genre.get(genre, T.theme_fallback), f"genre:{genre}", None


def _final_profile() -> object:
    out = output_profile("final")
    if (out.width, out.height) != (T.width, T.height):
        raise ThumbnailError(f"출력 프로파일 final {out.width}×{out.height} ≠ rules thumbnail {T.width}×{T.height}")
    return out


def _write(od: Path, name: str, buf: bytes, w: int, h: int) -> tuple[Path, Path]:
    """BGRX 버퍼 → png·jpg(jpg 용량 한도 초과 = 오류)."""
    from PIL import Image  # noqa: PLC0415

    img = Image.frombuffer("RGBX", (w, h), bytes(buf), "raw", "BGRX", 0, 1).convert("RGB")
    od.mkdir(exist_ok=True)
    png, jpg = od / f"{name}.png", od / f"{name}.jpg"
    img.save(png, optimize=True)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=T.jpg_quality, optimize=True)
    if b.tell() > T.jpg_max_bytes:
        raise ThumbnailError(f"{name}.jpg {b.tell()} B > rules thumbnail.jpg_max_bytes {T.jpg_max_bytes}")
    jpg.write_bytes(b.getvalue())
    return png, jpg


def _files(png: Path, jpg: Path) -> dict:
    return {"png": {"bytes": png.stat().st_size, "md5": hashlib.md5(png.read_bytes()).hexdigest()},
            "jpg": {"bytes": jpg.stat().st_size, "md5": hashlib.md5(jpg.read_bytes()).hexdigest(), "quality": T.jpg_quality}}


def make(proj: Path, theme: str | None = None, reason: str | None = None, name: str = "thumbnail") -> dict:
    """out/{name}.png·jpg·json 을 쓰고 기록을 돌려준다(provenance thumbnail). 제목 카드가 없으면 written False 와 사유(지난 실행 파일은 지운다)."""
    from engine.project import load_plan, load_project  # noqa: PLC0415 — 순환 import 회피
    from engine.render import render_frame  # noqa: PLC0415

    od = proj / "out"
    t = title_time(load_plan(proj).cards)
    if t is None:
        for ext in ("png", "jpg", "json"):
            (od / f"{name}.{ext}").unlink(missing_ok=True)   # 지난 실행의 썸네일이 이번 영상 것처럼 남지 않게
        return {"written": False, "reason": "제목 카드 없음 — 썸네일을 만들지 않았다(CLAUDE.md C13 = 타이틀 카드 장면)"}
    out = _final_profile()
    P = load_project(proj, out=out)  # noqa: N806
    th, th_src, th_reason = resolve_theme(proj, theme, reason)
    thumb: dict = {"scale": T.title_scale, "line_gap": T.title_line_gap, "max_lines": T.max_lines, "border": T.border, "theme": T.themes[th]}
    surf, buf = render_frame(P, min(P.n_frames - 1, int(t * FPS)), thumb)
    if "drawn" not in thumb:
        raise ThumbnailError(f"{t:.2f}초 프레임에 타이틀 카드가 그려지지 않았다")
    png, jpg = _write(od, name, buf, surf.get_width(), surf.get_height())
    d = thumb["drawn"]
    rec = {"schema_version": 1, "written": True, "file": png.name, "t": round(t, 3), "title": P.plan.title,
           "title_lines": d["lines"], "title_size_px": d["size"], "title_scale": T.title_scale, "group_shift_px": d["shift_px"],
           "border": T.border.model_dump(), "theme": th, "theme_source": th_src, **({"theme_reason": th_reason} if th_reason else {}),
           "size": [surf.get_width(), surf.get_height()], "profile": P.R.out.name, **_files(png, jpg)}
    (od / f"{name}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def fullscreen_card_at(proj: Path, plan: object, t: float) -> str | None:
    """시각 t 에 보이는 전면 카드 종류(quote·article 이벤트, plan 엔딩 카드) — 없으면 None. 연출 원본에서 그 두 종류의 시작·끝 앵커만
    plan 시각으로 푼다(지난 영상은 정렬 파일·자산이 없어 연출 전체를 빌드할 수 없다). 앵커를 못 풀면 오류(추정 금지, P6)."""
    from engine.direction import resolve_anchor  # noqa: PLC0415
    from engine.project import read_direction  # noqa: PLC0415
    from engine.timebase import Timebase  # noqa: PLC0415

    for c in plan.cards:  # type: ignore[attr-defined]
        if c.kind == "end" and c.t0 <= t <= c.t1:
            return "end"
    tb = Timebase(plan)
    for e in read_direction(proj).events:
        if e["type"] not in FULLSCREEN_EVENTS:
            continue
        try:
            a, b = resolve_anchor(e["start"], tb), resolve_anchor(e["end"], tb)
        except Exception as ex:  # noqa: BLE001 — 앵커 종류별 오류를 한 가지로
            raise ThumbnailError(f"전면 카드 {e['type']} 시각을 풀 수 없다({ex}) — --bg 를 명시한다") from ex
        if a <= t <= b:
            return e["type"]
    return None


def make_from_video(proj: Path, video: Path, theme: str | None = None, reason: str | None = None, name: str = "thumbnail",
                    bg: str | None = None) -> dict:
    """--from-video(v7.4.0 back_and_forth D-0322) — out/ 준비물(geo·자산)이 없는 지난 영상. 바탕 = 전달본의 타이틀 카드 t0 − 1/fps 프레임
    (카드 장막이 아직 없는 원 장면), 그 위에 옛(어두운) 타이틀 카드 draw_title_card(plan 의 제목·부제·날짜)를 alpha 1 로. 기하·색은 make 와 같다.
    bg = "after" 면 카드가 끝난 직후(t1 + 1/fps) 프레임 — 카드 앞 장면이 글자 카드(인용 등)라 제목 뒤에 글자가 겹칠 때(provenance source.bg).
    skin 무대(C0.0) 이전 영상용이다 — skin 타이틀 카드 영상은 렌더 경로(make)로 만든다."""
    import cairo  # noqa: PLC0415

    from engine.fullcards import draw_title_card  # noqa: PLC0415
    from engine.project import load_plan  # noqa: PLC0415

    out = _final_profile()
    if not video.exists():
        raise ThumbnailError(f"전달본 영상 없음: {video}")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                            str(video)], capture_output=True, text=True, check=True).stdout.strip()
    if probe != f"{out.width},{out.height}":
        raise ThumbnailError(f"전달본 해상도 {probe} ≠ {out.width},{out.height}")
    plan = load_plan(proj)
    t0, t1 = title_card_time(plan)
    bg_reason = "explicit" if bg is not None else "default"
    if bg is None:   # D-0324(D544) — 기본 before, 그 시각이 전면 카드(quote·article·엔딩) 구간이면 자동 after
        hit = fullscreen_card_at(proj, plan, max(0.0, t0 - 1.0 / FPS))
        bg, bg_reason = ("after", f"auto: before 시각이 전면 카드 {hit} 구간") if hit else ("before", "default")
    if bg not in ("before", "after"):
        raise ThumbnailError(f"--bg {bg!r} — before|after")
    ft = max(0.0, t0 - 1.0 / FPS) if bg == "before" else t1 + 1.0 / FPS
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ft:.4f}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "bgra", "-"], capture_output=True, check=True).stdout
    if len(raw) != out.width * out.height * 4:
        raise ThumbnailError(f"{ft:.3f}초 프레임을 읽지 못했다({len(raw)} B)")
    buf = bytearray(raw)
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, out.width, out.height, out.width * 4)
    ctx = cairo.Context(surf)
    ctx.translate(out.pad_x, 0)
    ctx.scale(out.k, out.k)
    th, th_src, th_reason = resolve_theme(proj, theme, reason)
    drawn = draw_title_card(ctx, plan, 1.0, 99.0, scale=T.title_scale, line_gap=T.title_line_gap, max_lines=T.max_lines,
                            border=T.border, theme=T.themes[th])
    surf.flush()
    png, jpg = _write(proj / "out", name, buf, out.width, out.height)
    rec = {"schema_version": 1, "written": True, "file": png.name, "t": round(ft, 3), "title_card": [round(t0, 3), round(t1, 3)],
           "title": plan.title, "title_lines": drawn["lines"], "title_size_px": drawn["size"], "title_scale": T.title_scale,
           "group_shift_px": drawn["shift_px"], "border": T.border.model_dump(), "theme": th, "theme_source": th_src,
           **({"theme_reason": th_reason} if th_reason else {}),
           "source": {"mode": "from_video", "file": video.name, "md5": hashlib.md5(video.read_bytes()).hexdigest(), "frame_t": round(ft, 3),
                      "bg": bg, "bg_reason": bg_reason},
           "size": [out.width, out.height], **_files(png, jpg)}
    (proj / "out" / f"{name}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def main(argv: list[str] | None = None) -> int:
    from engine.fullcards import TitleOverflowError  # noqa: PLC0415
    from engine.project import ProjectError  # noqa: PLC0415
    from schemas.engine_models import StageResult  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="engine.thumbnail — 타이틀 카드 장면 + 큰 제목 + 안쪽 금빛 선(CLAUDE.md C13)")
    ap.add_argument("proj", type=Path)
    ap.add_argument("--theme", default=None, help="rules thumbnail.themes 이름 — 장르 기본을 덮어쓸 때만(--theme-reason 필수)")
    ap.add_argument("--theme-reason", default=None)
    ap.add_argument("--name", default="thumbnail", help="출력 파일 이름(확인용 표본만 바꾼다 — provenance 에 넣지 않음)")
    ap.add_argument("--from-video", type=Path, default=None,
                    help="지난 영상(out/ 준비물 없음) — 전달본 mp4 의 타이틀 카드 직전 프레임을 바탕으로(D-0322)")
    ap.add_argument("--bg", default=None, choices=["before", "after"],
                    help="--from-video 바탕: 카드 직전·직후 프레임. 생략 = 직전, 단 직전이 전면 카드(quote·article·엔딩)면 직후(D-0324)")
    a = ap.parse_args(argv)
    proj = a.proj.resolve()
    try:
        rec = (make_from_video(proj, a.from_video.resolve(), a.theme, a.theme_reason, a.name, a.bg) if a.from_video
               else make(proj, a.theme, a.theme_reason, a.name))
        if not rec["written"]:
            raise ProjectError(rec["reason"])
        pv = proj / "out" / "provenance.json"
        if pv.exists() and a.name == "thumbnail":   # 확인용 표본(--name)은 provenance 에 넣지 않는다 — 전달본만(15 P5)
            prov = json.loads(pv.read_text(encoding="utf-8"))
            prov["thumbnail"] = rec
            pv.write_text(json.dumps(prov, ensure_ascii=False, indent=1), encoding="utf-8")
        res = StageResult(ok=True, stage="thumbnail", artifacts={"png": str(proj / "out" / f"{a.name}.png"),
                                                                 "jpg": str(proj / "out" / f"{a.name}.jpg")}, provenance={"thumbnail": rec})
        print(f"thumbnail ok t={rec['t']} {rec['size'][0]}x{rec['size'][1]} theme {rec['theme']} lines {len(rec['title_lines'])}", file=sys.stderr)
    except (ThumbnailError, TitleOverflowError, ProjectError, KeyError, OSError, ValueError, subprocess.CalledProcessError) as ex:
        res = StageResult(ok=False, stage="thumbnail", errors=[str(ex)])
    print(json.dumps(res.model_dump(), ensure_ascii=False))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
