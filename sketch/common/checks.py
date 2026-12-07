"""스케치 결정적 검사 틀(D-0140 §4) — hard 위반은 SketchCheckError 로 멈추고(15 P6), warning 은 provenance 에 남긴다.

검사 하나 = `CheckReport` 에 발견을 더하는 함수. 종류별 CLI 는 검사를 다 돌린 뒤 `report.raise_if_hard()` 를 부른다
(`--check` 는 렌더 없이 여기까지, 종료 코드 ≠ 0 = hard 위반). 검사 ID 는 `CHECK_IDS` 밖이면 오류(오타로 새 검사가 생기지 않게).
공통 검사: SK-C1(D-0141)·SK-C2·SK-R1·spec 스키마. 종류별 검사(SK-H1~H6·G1~G3·지구본 지역도 C3·T1~T3)는 sketch/<kind>/checks.py.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from engine.camera import bounds_excess, continuity, max_view_w, screen_track, speed
from engine.style import W_OUT
from schemas.rules_models import SketchChecks
from sketch.common.spec import CheckFinding, CheckRecord, MediaItem

RIGHTS_FILE = "RIGHTS.json"
SK_ID = re.compile(r"\b(SK-[A-Z]\d)\b")

CHECK_IDS: dict[str, str] = {   # ID → 등급(D-0140 §4 표)
    "SK-H1": "hard", "SK-H2": "hard", "SK-H3": "hard", "SK-H4": "hard", "SK-H5": "hard", "SK-H6": "hard",
    "SK-C1": "hard", "SK-C2": "warning", "SK-R1": "hard",
    "SK-G1": "hard", "SK-G2": "hard", "SK-G3": "hard",
    "SK-W1": "hard", "SK-W2": "hard", "SK-W3": "warning", "SK-W4": "hard", "SK-W5": "hard", "SK-W6": "hard",   # v7.4.0 전쟁사 W4(sketch/war — 부호 세트·당대/후대 라벨·증거 층·지명 자료)
    "SK-E1": "hard",     # 엔딩 자료 상자(D-0150)
    "SK-C3": "hard",     # v7.4.0 지구본 지역도 카메라 연속(ln(D − 1)·중심 각이동·k 의 1·2차 차분, 이동 양 끝 속도 0)
    "SK-T1": "hard",     # 이동 = 물러났다 다가가기(정점 D > 양 끝, 단조 증가 → 단조 감소, 정점 겉보기 반지름 축소)
    "SK-T2": "hard",     # 정지 구도 내내 fit 점이 안전 영역 안·구에 가리지 않음
    "SK-T3": "hard",     # 정지 구도 화면 중심 지형 해상도(흐린 지형 금지)
    "SK-T4": "hard",     # 지구본 지역도 동서로 펴기 — 화면 안 한 바퀴 넘겨 감김·극 너머 금지
    "SK-SPEC": "hard",   # spec 스키마 위반 중 SK 번호가 없는 것(형식·참조 오류)
}


class SketchCheckError(RuntimeError):
    """hard 검사 위반 — 렌더하지 않는다."""

    def __init__(self, findings: list[CheckFinding]) -> None:
        self.findings = findings
        super().__init__("스케치 hard 검사 위반 " + str(len(findings)) + "건:\n"
                         + "\n".join(f"  {f.id} {f.message}" for f in findings))


@dataclass
class CheckReport:
    hard: list[CheckFinding] = field(default_factory=list)
    warnings: list[CheckFinding] = field(default_factory=list)
    ran: list[str] = field(default_factory=list)       # 실제로 돈 검사 ID(P5 — 돌지 않은 검사는 기록하지 않는다)
    c2_excluded_frames: int = 0                         # v7.4.0 D-0610 ③ — SK-C2 에서 뺀 '이름 없는 블록끼리' 프레임 수

    def ran_check(self, cid: str) -> None:
        if cid not in CHECK_IDS:
            raise KeyError(f"모르는 검사 ID {cid!r} — CHECK_IDS 에 없다")
        if cid not in self.ran:
            self.ran.append(cid)

    def add(self, cid: str, message: str) -> None:
        self.ran_check(cid)
        f = CheckFinding(id=cid, message=message)
        (self.hard if CHECK_IDS[cid] == "hard" else self.warnings).append(f)

    def warn(self, cid: str, message: str) -> None:
        """hard 등급 검사가 허용치 안의 사소한 발견을 남길 때(예: SK-G2 미세 조각, D-0146) — warning 으로 기록."""
        self.ran_check(cid)
        self.warnings.append(CheckFinding(id=cid, message=message))

    def record(self) -> CheckRecord:
        return CheckRecord(ran=list(self.ran), hard=list(self.hard), warnings=list(self.warnings))

    def raise_if_hard(self) -> None:
        if self.hard:
            raise SketchCheckError(self.hard)


def check_camera(report: CheckReport, track: np.ndarray, fps: int, th: SketchChecks, stage: object) -> dict[str, float]:
    """SK-C1 카메라 연속성(D-0141) — 프레임 (x, y, w) 배열(n×3)에서
    |Δ ln w| ≤ max_dlogw_per_frame, |Δ² ln w|·|Δ² x|/w·|Δ² y|/w ≤ max_d2logw_per_frame,
    |Δ³ …| ≤ max_d3_per_frame(v5.21.9 D-0191 §1-1 — 이징 가속도 뒤집힘 = 이동 중간 꺾임). 숏 경계 예외 없음.
    1차 = 하드 컷·대점프, 2차 = 속도 급변(멈칫 — 앞 숏 원래 w 에서 이동을 다시 시작한 결함), 3차 = 꺾임.
    측정은 본 엔진 검사와 같은 함수(engine.camera.continuity). 실측 최대값을 돌려준다.
    v7.1.0 UF-99 D-0220: 요청 궤적이 아니라 **화면 궤적**(engine.camera.screen_track — 렌더와 같은 View 클램프 뒤)을 재고,
    무대(stage — sketch.common.camera.bounds_stage) 경계에 잘리는 프레임이 있으면 실패(본 엔진 camera_bounds 와 같은 식·같은 키)."""
    report.ran_check("SK-C1")
    from rules import load_rules  # noqa: PLC0415

    tol = load_rules().qa_checks.camera_bounds_rel_tol
    d = bounds_excess(stage, track)
    bad_b = np.flatnonzero(d.max(axis=1) > tol)
    if bad_b.size:
        report.add("SK-C1", f"카메라가 무대 경계 밖 — 첫 t={bad_b[0] / fps:.2f}s 외 {bad_b.size - 1}프레임(요청 w 최대 "
                            f"{track[bad_b, 2].max():.2f}, 허용 최대 w {max_view_w(stage):.2f}) — 렌더가 잘라 이동 중간에 꺾인다(qa_checks.camera_bounds_rel_tol)")
    track = screen_track(stage, track)
    m = continuity(track)
    worst = {"dlogw": float(m["d1 ln w"].max(initial=0))} | {k: float(v.max(initial=0)) for k, v in m.items() if k[1] != "1"}
    lim = {1: th.max_dlogw_per_frame, 2: th.max_d2logw_per_frame, 3: th.max_d3_per_frame}
    what = {1: "", 2: "(속도 급변·멈칫)", 3: "(이동 중간 꺾임)"}
    for k, v in m.items():
        o = int(k[1])
        bad = np.flatnonzero(v > lim[o])
        if not bad.size:
            continue
        i = int(bad[np.argmax(v[bad])])
        label = "Δ ln w" if o == 1 else f"Δ{'²' if o == 2 else '³'} {k[3:]}"
        report.add("SK-C1", f"|{label}| {v[i]:.4f} > {lim[o]} — 프레임 {i}→{i + o}(t={i / fps:.2f}s) "
                            f"외 {bad.size - 1}곳{what[o]}")
    from rules import load_rules  # noqa: PLC0415 — v6.0.2 UF-97 D-0216 — 속도 상한(본 엔진 camera_speed 와 같은 함수·같은 키)

    cs = load_rules().shot_grammar.camera_speed
    sp = speed(track, (), fps)
    for kind, cap in (("pan", cs.max_pan_w_per_sec), ("zoom", cs.max_zoom_per_sec)):
        worst[f"speed {kind}"] = float(sp[kind].max(initial=0))
        bad = np.flatnonzero(sp[kind] > cap)
        if bad.size:
            i = int(bad[np.argmax(sp[kind][bad])])
            report.add("SK-C1", f"카메라 {kind} {sp[kind][i]:.3f}/s > {cap} — t={(i + 1) / fps:.2f}s 외 {bad.size - 1}곳(속도 상한, "
                                "rules shot_grammar.camera_speed)")
    return worst


def spec_errors(report: CheckReport, err: ValidationError) -> None:
    """spec 스키마 위반 → 발견. 메시지에 SK 번호가 있으면 그 검사(스키마 단계 SK-H2·H3·H4 등), 없으면 SK-SPEC."""
    for e in err.errors():
        msg = f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}"
        m = SK_ID.search(e["msg"])
        report.add(m.group(1) if m and m.group(1) in CHECK_IDS else "SK-SPEC", msg)


# ---------------------------------------------------------------- SK-R1 권리
class RightsEntry(BaseModel):
    """projects/<pid>/media/RIGHTS.json 항목(D-0142 §3 계약). 필수 다섯 + 설명용 선택 필드."""

    model_config = ConfigDict(extra="forbid")
    source_url: str = Field(min_length=1)
    author: str = Field(min_length=1)
    license: str = Field(min_length=1)
    rights_status: str = Field(min_length=1)
    fetched: str = Field(min_length=1)
    download: Optional[str] = None
    note: Optional[str] = None
    based_on: Optional[str] = None
    use: Optional[str] = None


class RightsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: int = Field(ge=1, le=1)
    files: dict[str, RightsEntry]
    references_not_stored: dict[str, dict] = Field(default_factory=dict)


def check_rights(report: CheckReport, media_dir: Path, items: list[MediaItem], allowed: list[str]) -> dict[str, RightsEntry]:
    """SK-R1 — spec media 마다 RIGHTS.json 항목(source_url·author·license ∈ 허용 목록·rights_status·fetched)과 파일이 있다.
    spec 의 license 가 RIGHTS.json 과 다르면 위반. 항목 표를 돌려준다(provenance data_files)."""
    report.ran_check("SK-R1")
    if not items:
        return {}
    path = media_dir / RIGHTS_FILE
    if not path.is_file():
        report.add("SK-R1", f"{path} 없음 — media {len(items)}개의 권리 기록이 없다")
        return {}
    try:
        rf = RightsFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValidationError, json.JSONDecodeError) as e:
        report.add("SK-R1", f"{path} 형식 오류: {e}")
        return {}
    for m in items:
        ent = rf.files.get(m.file)
        if ent is None:
            report.add("SK-R1", f"{m.file}: RIGHTS.json 항목 없음")
            continue
        if ent.license not in allowed:
            report.add("SK-R1", f"{m.file}: 라이선스 {ent.license!r} 가 허용 목록(rules sketch.rights.allowed_licenses) 밖")
        if m.license != ent.license:
            report.add("SK-R1", f"{m.file}: spec 라이선스 {m.license!r} ≠ RIGHTS.json {ent.license!r}")
        if not (media_dir / m.file).is_file():
            report.add("SK-R1", f"{m.file}: 파일 없음({media_dir})")
    return rf.files


# ---------------------------------------------------------------- SK-E1 엔딩 자료 상자(D-0150)
def check_end_card(report: CheckReport, lines: list[str], x: float, y0: float, dy: float, size: float, font: str,
                   note_y: float) -> None:
    """SK-E1 — 출처 줄 i 의 기준선 = y0 + i·dy. 마지막 줄 다음 칸(y0 + 줄 수·dy)이 end_note 기준선을 넘으면 겹침,
    줄 폭이 화면 폭 − 2·x 를 넘으면 넘침. 둘 다 hard(검사 없이 6번째 줄이 end_note 와 포개진 사고, Fable 콜드 테스트)."""
    from engine.typography import adv  # noqa: PLC0415 — 글꼴 측정은 검사 때만

    report.ran_check("SK-E1")
    if y0 + len(lines) * dy > note_y:
        report.add("SK-E1", f"엔딩 자료 {len(lines)}줄 — 마지막 줄이 맺음 줄(end_note)과 겹친다"
                            f"(들어가는 줄 수 {int((note_y - y0) // dy)})")
    for i, s in enumerate(lines):
        w = adv(s, size, font)
        if w > W_OUT - 2 * x:
            report.add("SK-E1", f"sources[{i}] 폭 {w:.0f} > {W_OUT - 2 * x:.0f}(화면 폭 − 좌우 여백) — 줄을 나눈다")


# ---------------------------------------------------------------- SK-C2 라벨 겹침(warning)
UNNAMED_UNIT = "unnamed_unit"   # 상자 꼬리표(다섯째 칸) — 이름 없는 부대 블록(v7.4.0 D-0610 ③)


def check_label_overlap(report: CheckReport, frames: list[tuple[float, list]], th: SketchChecks, excluded: "list | None" = None) -> int:
    """SK-C2 — 같은 프레임 새 라벨 예약 상자끼리 겹침(AABB, 겹친 폭·높이 둘 다 > label_overlap_px). 겹친 프레임 수를 돌려준다.
    rules sketch.checks.c2_exclude_unnamed_units 면 꼬리표 unnamed_unit 끼리의 겹침은 세지 않고, 그런 프레임 시각을 excluded 에 담는다."""
    report.ran_check("SK-C2")
    hit: list[float] = []
    for t, boxes in frames:
        found = skipped = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if th.c2_exclude_unnamed_units and len(a) > 4 and len(b) > 4 and a[4] == b[4] == UNNAMED_UNIT:
                    ow = min(a[2], b[2]) - max(a[0], b[0])
                    oh = min(a[3], b[3]) - max(a[1], b[1])
                    skipped = skipped or (ow > th.label_overlap_px and oh > th.label_overlap_px)
                    continue
                ow = min(a[2], b[2]) - max(a[0], b[0])
                oh = min(a[3], b[3]) - max(a[1], b[1])
                if ow > th.label_overlap_px and oh > th.label_overlap_px:
                    found = True
        if found:
            hit.append(t)
        elif skipped and excluded is not None:
            excluded.append(t)
    if hit:
        report.add("SK-C2", f"라벨 예약 상자 겹침 {len(hit)}프레임(첫 t={hit[0]:.2f}s, 끝 t={hit[-1]:.2f}s)")
    return len(hit)


def check_rights_files(report: CheckReport, rights_path: Path, files: list[tuple[str, Path]], allowed: list[str]) -> dict[str, RightsEntry]:
    """SK-R1(일반, D139) — 데이터·참고 파일(이름, 실제 경로)마다 RIGHTS.json 항목·허용 라이선스·파일 존재."""
    report.ran_check("SK-R1")
    if not files:
        return {}
    if not rights_path.is_file():
        report.add("SK-R1", f"{rights_path} 없음 — 파일 {len(files)}개의 권리 기록이 없다")
        return {}
    try:
        rf = RightsFile.model_validate(json.loads(rights_path.read_text(encoding="utf-8")))
    except (ValidationError, json.JSONDecodeError) as e:
        report.add("SK-R1", f"{rights_path} 형식 오류: {e}")
        return {}
    for name, path in files:
        ent = rf.files.get(name)
        if ent is None:
            report.add("SK-R1", f"{name}: RIGHTS.json 항목 없음")
            continue
        if ent.license not in allowed:
            report.add("SK-R1", f"{name}: 라이선스 {ent.license!r} 가 허용 목록(rules sketch.rights.allowed_licenses) 밖")
        if not path.is_file():
            report.add("SK-R1", f"{name}: 파일 없음({path})")
    return rf.files
