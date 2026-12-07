"""지구본 지역도 스케치 CLI(v7.4.0, UF-926·UF-927).

    python -m sketch.missile.globe_tex projects/<pid> --res final   # 먼저 지형 원시 층 굽기(전 지구 world + 상세 티어)
    python -m sketch.globe projects/<pid> --res final               # → out/sketch_globe_regions.mp4 · _sheet.jpg · sketch_provenance.json
    python -m sketch.globe projects/<pid> --frames 9,24 --res final # 정지 화면
    python -m sketch.globe projects/<pid> --check                   # 렌더 없이 검사만(종료 코드 1 = hard 위반)

검사 hard 위반이면 렌더하지 않는다(SketchCheckError, P6). 렌더 뒤 대조 검사도 hard 면 실패한다.
"""

from __future__ import annotations

import sys
from pathlib import Path

from pydantic import ValidationError

from engine.style import output_profile
from sketch.common.checks import CheckReport, SketchCheckError, spec_errors
from sketch.common.cli import base_parser, parse_frames
from sketch.common.render import (
    base_provenance,
    render_video,
    sha1_file,
    write_frames,
    write_provenance,
)
from sketch.common.spec import SPEC_FILE, DataFile, RenderRecord, load_spec
from sketch.globe.checks import RIGHTS_FILE, check_render, check_spec
from sketch.globe.mask import NE_FILE, NE_NAME
from sketch.globe.spec import GlobeSpec

FAIL = 1
OUT_DIR = "out"
STEM = "sketch_globe_regions"


def main(argv: list[str] | None = None) -> int:
    ap = base_parser("python -m sketch.globe", "지구본 지역도 화면 스케치 — 물러났다 다가가는 지구본 이동, 두 나라 한 구도, 강조 이동")
    args = ap.parse_args(argv)
    project: Path = args.project
    report = CheckReport()
    out_prof = output_profile(args.res)
    try:
        spec = load_spec(project, GlobeSpec)
    except ValidationError as e:
        spec_errors(report, e)
        spec = None
    worst: dict = {}
    if spec is not None:
        _, worst = check_spec(report, spec, project, out_prof)
    for f in report.hard + report.warnings:
        print(f"{f.id} {f.message}", file=sys.stderr)
    if args.check:
        print(f"검사 {', '.join(report.ran)} — hard {len(report.hard)} · warning {len(report.warnings)}")
        for k, v in worst.items():
            print(f"  {k}: {v}")
        return FAIL if report.hard else 0
    try:
        report.raise_if_hard()
    except SketchCheckError as e:
        print(e, file=sys.stderr)
        return FAIL
    assert spec is not None
    from sketch.globe.scene import GlobeRegionScene

    scene = GlobeRegionScene(spec, project, args.res)
    out = project / OUT_DIR
    prov = base_provenance(spec.kind, project / SPEC_FILE)
    times = parse_frames(args.frames)
    if times:
        paths = write_frames(scene, times, out, STEM)
        rec = RenderRecord(profile=scene.out.name, frames=len(paths), duration_sec=0, elapsed_sec=0)
        for p in paths:
            print(p)
    else:
        mp4, sheet, rec = render_video(scene, spec.duration_sec, spec.sheet_times, out, STEM)
        print(mp4, sheet)
    check_render(report, spec, scene.computed, scene.label_boxes)
    prov.render = rec
    prov.data_files = [DataFile(path=f"data/geo/ne/{NE_NAME}", sha1=sha1_file(NE_FILE), source="Natural Earth admin0 — " + RIGHTS_FILE,
                                license="Public domain")]
    prov.features_drawn = dict(scene.drawn)
    prov.approximations = ["나라 마스크·테두리 = Natural Earth admin0 그대로(대만 별도 항목) — 테두리는 단순화·작은 섬 생략",
                           "펴진 지구본(k > 1) = 동서로 펴기(원통식) — 경도·위도를 1/k 로 줄여 큰 구에 감는다. 접점에서만 등각이고 중심에서 멀수록 동서로 늘어난다(북은 어디서나 위)"]
    prov.numbers_computed = sorted(scene.computed.values(), key=lambda c: c.key)
    prov.checks = report.record()
    print(write_provenance(prov, out))
    for f in report.warnings:
        print(f"{f.id} {f.message}", file=sys.stderr)
    if report.hard:
        print(SketchCheckError(report.hard), file=sys.stderr)
        return FAIL
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
