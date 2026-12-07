"""지구본 지역도 결정적 검사(v7.4.0, UF-926·UF-927) — spec 단계(`--check`, 렌더 전)와 렌더 뒤 대조.

| ID | spec 단계 | 렌더 뒤 |
|---|---|---|
| SK-C3 | 프레임별 z = ln(D − 1)·중심 각이동·k 의 1·2차 차분 ≤ checks.globe_*, 이동 첫·끝 프레임 변화 ≤ globe_rest_eps | — |
| SK-T1 | 이동마다 정점 D > max(DA, DB), 정점까지 단조 증가·그 뒤 단조 감소, 정점 구 겉보기 반지름 ≤ 출발 × (1 − globe_min_shrink) | — |
| SK-T2 | 정지 구도 내내(느린 다가감·초점 기울임 포함) fit 점이 안전 영역(two_shot.safe_box) 안·구에 가리지 않음, 초점 전환이 구도 안에서 끝남 | — |
| SK-T4 | 모든 프레임(이동 정점 포함) 화면 안 큰 구 |Λ| ≤ 180·a ÷ k − two_shot.wrap_margin_deg(한 바퀴 넘겨 감은 복제 금지), 정지 구도 |φ_raw| ≤ 90(극 너머 금지) | — |
| SK-T3 | 정지 구도 화면 중심 px/° × res_ratio ≤ 그 중심을 덮는 가장 세밀한 티어의 실효 ppd(ppd ÷ cos 위도 — 메르카토르 티어) | — |
| SK-H1 | 호 라벨 숫자 = {arc.km} 자리표시만(스키마), 나라·도시 이름에 숫자 없음 | 화면 거리 = gc_dist 재계산 |
| SK-E1 | 엔딩 자료 줄 수·폭 | — |
| SK-R1 | 나라 마스크 자료(Natural Earth admin0) 권리 기록 | — |
| SK-C2 | — | 나라·도시·거리 이름과 날짜의 예약 상자 겹침(warning) |
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from engine.style import FPS, Output
from geo.prep import load_conf, res_spec
from rules import load_rules
from sketch.common.checks import (
    CheckReport,
    check_end_card,
    check_label_overlap,
    check_rights_files,
)
from sketch.common.geodesy import QUARTER_TURN_DEG, gc_dist
from sketch.globe.mask import NE_FILE, NE_NAME
from sketch.globe.spec import DIGIT, GlobeSpec
from sketch.globe.travel import CameraPlan, ang, peak, travel

SK = load_rules().sketch
G, TH = SK.globe, SK.checks
RIGHTS_FILE = "RIGHTS.json"
MONO_EPS = 1e-9


def frame_times(spec: GlobeSpec) -> list[float]:
    return [i / FPS for i in range(int(spec.duration_sec * FPS))]


def check_camera(report: CheckReport, plan: CameraPlan, spec: GlobeSpec) -> dict[str, float]:
    """SK-C3 — 프레임별 자세 차분."""
    report.ran_check("SK-C3")
    ts = frame_times(spec)
    P = [plan.pose(t) for t in ts]
    z = np.array([p.z for p in P])
    k = np.array([p.k for p in P])
    v = [p.v for p in P]
    a = np.degrees(np.array([ang(v[i], v[i + 1]) for i in range(len(v) - 1)]))
    m = {"dz": np.abs(np.diff(z)), "d2z": np.abs(np.diff(z, 2)), "dang": a, "d2ang": np.abs(np.diff(a)),
         "dk": np.abs(np.diff(k)), "d2k": np.abs(np.diff(k, 2))}
    lim = {"dz": TH.globe_max_dz, "d2z": TH.globe_max_d2z, "dang": TH.globe_max_dang_deg, "d2ang": TH.globe_max_d2ang_deg,
           "dk": TH.globe_max_dk, "d2k": TH.globe_max_d2k}
    worst = {}
    for key, arr in m.items():
        worst[key] = float(arr.max(initial=0))
        bad = np.flatnonzero(arr > lim[key])
        if bad.size:
            i = int(bad[np.argmax(arr[bad])])
            report.add("SK-C3", f"|{key}| {arr[i]:.4f} > {lim[key]} — t={ts[i]:.2f}s 외 {bad.size - 1}곳")
    for a_, b_ in plan.moves():
        for t in (a_.stop.t1, b_.stop.t0 - 1 / FPS):
            p0, p1 = plan.pose(t), plan.pose(t + 1 / FPS)
            rest = max(abs(p1.z - p0.z), math.degrees(ang(p0.v, p1.v)), abs(p1.k - p0.k))
            worst["rest"] = max(worst.get("rest", 0.0), rest)
            if rest > TH.globe_rest_eps:
                report.add("SK-C3", f"이동 {a_.stop.id} → {b_.stop.id} 끝 t={t:.2f}s 변화 {rest:.4f} > globe_rest_eps {TH.globe_rest_eps}(양 끝 속도 0)")
    return worst


def check_pullback(report: CheckReport, plan: CameraPlan) -> dict[str, float]:
    """SK-T1 — 모든 이동이 먼저 물러난다."""
    report.ran_check("SK-T1")
    out = {}
    for a_, b_ in plan.moves():
        A, B = plan.stop_pose(a_, a_.stop.t1), plan.stop_pose(b_, b_.stop.t0)
        n = max(3, int(round((b_.stop.t0 - a_.stop.t1) * FPS)))
        d = np.array([travel(A, B, i / n).d for i in range(n + 1)])
        j = int(np.argmax(d))
        name = f"{a_.stop.id} → {b_.stop.id}"
        if d[j] <= max(A.d, B.d):
            report.add("SK-T1", f"{name}: 정점 D {d[j]:.3f} ≤ max(DA {A.d:.3f}, DB {B.d:.3f}) — 물러나지 않는다")
        if (np.diff(d[: j + 1]) < -MONO_EPS).any() or (np.diff(d[j:]) > MONO_EPS).any():
            report.add("SK-T1", f"{name}: D 가 정점까지 단조 증가·그 뒤 단조 감소가 아니다")
        shrink = 1 - plan.fr.radius_px(d[j]) / plan.fr.radius_px(A.d)
        out[name] = round(shrink, 4)
        if shrink < TH.globe_min_shrink:
            report.add("SK-T1", f"{name}: 정점 구 반지름 축소 {shrink:.3f} < globe_min_shrink {TH.globe_min_shrink}")
        _, um = peak(A, B)
        out[f"{name} um"] = round(um, 3)
    return out


def check_framing(report: CheckReport, plan: CameraPlan, spec: GlobeSpec) -> None:
    """SK-T2 — 정지 구도 프레임마다 fit 점이 안전 영역 안·보임. 초점 전환이 구도 끝 전에 끝난다."""
    report.ran_check("SK-T2")
    for sp in plan.stops:
        s = sp.stop
        late = [f.party for f in s.focus if f.t + G.focus.sec > s.t1]
        if late:
            report.add("SK-T2", f"stop {s.id}: 초점 {late} 전환(focus.sec {G.focus.sec}s)이 구도 끝 {s.t1} 뒤까지 간다 — 이동이 기울임 도중에 시작된다")
        if not len(sp.fit_pts):
            continue
        bad = [t for t in frame_times(spec) if s.t0 <= t <= s.t1 and not plan.fr.fits(plan.pose(t), sp.fit_pts)]
        if bad:
            report.add("SK-T2", f"stop {s.id}: fit 점이 안전 영역 밖이거나 가림 — {len(bad)}프레임(첫 t={bad[0]:.2f}s)")


def check_unroll(report: CheckReport, plan: CameraPlan, spec: GlobeSpec) -> dict[str, float]:
    """SK-T4 — 동서로 펴기 감김·극 너머. 반환 = 화면 안 |Λ| 최댓값·유효 범위·|φ_raw| 최댓값(k > 1 프레임)."""
    report.ran_check("SK-T4")
    TS = G.two_shot
    worst = {"lam": 0.0, "lam_limit": 0.0, "lat_raw": 0.0}
    wraps, poles = [], []
    for t in frame_times(spec):
        p = plan.pose(t)
        lam, lim, lat_raw = plan.fr.unroll_extent(p)
        if lam - (lim - TS.wrap_margin_deg) > worst["lam"] - (worst["lam_limit"] - TS.wrap_margin_deg) or not worst["lam_limit"]:
            worst.update(lam=round(lam, 2), lam_limit=round(lim, 2))
        if lam > lim - TS.wrap_margin_deg:
            wraps.append((t, lam, lim))
        kind, _ = plan.segment(t)
        if kind == "stop":
            worst["lat_raw"] = max(worst["lat_raw"], round(lat_raw, 2))
            if lat_raw > QUARTER_TURN_DEG:
                poles.append((t, lat_raw))
    if wraps:
        t, lam, lim = max(wraps, key=lambda r: r[1] - r[2])
        report.add("SK-T4", f"화면 안 큰 구 |Λ| {lam:.1f}° > 유효 범위 {lim:.1f}° − 여유 {TS.wrap_margin_deg}° — {len(wraps)}프레임(최악 t={t:.2f}s, "
                            f"한 바퀴 넘겨 감은 대륙 복제가 보인다). k 를 낮추거나 D 를 줄이라")
    if poles:
        t, lr = max(poles, key=lambda r: r[1])
        report.add("SK-T4", f"정지 구도 화면 안 |φ_raw| {lr:.1f}° > 90° — {len(poles)}프레임(최악 t={t:.2f}s, 극 너머 띠가 보인다). "
                            f"k 를 낮추거나 D 를 줄이거나 중심 위도를 옮기라")
    return worst


def tier_table(project: Path, spec: GlobeSpec, out: Output) -> list[tuple[str, float, tuple[float, float, float, float], bool]]:
    """(이름, 장치 ppd, bbox, 전 지구) — 전 지구 티어(k = 1) + 프로젝트 상세 티어(출력 배율)."""
    base_h = load_rules().layout_480p.base.h
    k = out.height / base_h
    rows = []
    for tc in load_conf((project / spec.world.texture_project).resolve()).tiers:
        rows.append((tc.name, float(tc.ppd), tc.bbox, tc.bbox[2] - tc.bbox[0] >= 360))
    for tc in load_conf(project).tiers:
        T = res_spec(tc, k)
        rows.append((tc.name, float(T.ppd), tc.bbox, tc.bbox[2] - tc.bbox[0] >= 360))
    return rows


def check_resolution(report: CheckReport, plan: CameraPlan, project: Path, spec: GlobeSpec, out: Output) -> dict[str, float]:
    """SK-T3 — 정지 구도 화면 중심 px/° × res_ratio ≤ 덮는 티어 실효 ppd."""
    report.ran_check("SK-T3")
    tiers = tier_table(project, spec, out)
    worst = {}
    for sp in plan.stops:
        for t in (sp.stop.t0, sp.stop.t1):
            p = plan.pose(t)
            cover = [(ppd, n) for n, ppd, (x0, y0, x1, y1), full in tiers if full or (x0 <= p.lon <= x1 and y0 <= p.lat <= y1)]
            if not cover:
                report.add("SK-T3", f"stop {sp.stop.id} t={t:g}: 화면 중심 ({p.lon:.1f}, {p.lat:.1f})을 덮는 지형 티어가 없다")
                continue
            ppd, name = max(cover)
            eff = ppd / max(math.cos(math.radians(p.lat)), MONO_EPS)
            need = plan.fr.px_per_deg(p) * G.res_ratio
            worst[f"{sp.stop.id}@{t:g}"] = round(eff / need, 2)
            if eff < need:
                report.add("SK-T3", f"stop {sp.stop.id} t={t:g}: 화면 중심 {plan.fr.px_per_deg(p):.1f} px/° — 티어 {name} 실효 ppd "
                                    f"{eff:.1f} < 필요 {need:.1f}(geo.yaml 에 중심을 덮는 ppd ≥ {need * math.cos(math.radians(p.lat)):.0f} 티어)")
    return worst


def check_spec(report: CheckReport, spec: GlobeSpec, project: Path, out: Output) -> tuple[CameraPlan | None, dict]:
    """렌더 전 검사 전부. 구도 맞춤 실패도 SK-T2 로 보고한다."""
    worst: dict = {}
    report.ran_check("SK-H1")
    for what, sx in [(f"parties.{p.id}.name", p.name) for p in spec.parties] + [(f"points.{p.id}.label", p.label) for p in spec.points]:
        if DIGIT.search(sx):
            report.add("SK-H1", f"{what} {sx!r} — 이름에 숫자(화면 숫자는 계산값 포맷터만)")
    T = SK.text
    check_end_card(report, [s.text for s in spec.sources], T.end_line.x, T.end_line.y0, T.end_line.dy, T.end_line.size,
                   T.end_line.font, T.end_note.y)
    check_rights_files(report, project / RIGHTS_FILE, [(NE_NAME, NE_FILE)], SK.rights.allowed_licenses)
    try:
        plan = CameraPlan(spec, out.width, out.height)
    except ValueError as e:
        report.add("SK-T2", str(e))
        return None, worst
    worst["camera"] = check_camera(report, plan, spec)
    worst["pullback"] = check_pullback(report, plan)
    check_framing(report, plan, spec)
    worst["unroll"] = check_unroll(report, plan, spec)
    worst["resolution"] = check_resolution(report, plan, project, spec, out)
    return plan, worst


def check_render(report: CheckReport, spec: GlobeSpec, computed: dict, label_boxes: list) -> None:
    """렌더 뒤 — 화면 거리 = gc_dist 재계산, 라벨 겹침(SK-C2 warning)."""
    report.ran_check("SK-H1")
    for a in spec.arcs:
        A, B = spec.point(a.from_), spec.point(a.to)
        c = computed.get(f"arc.km:{a.from_}-{a.to}")
        want = gc_dist((A.lon, A.lat), (B.lon, B.lat))
        if c is None or abs(c.value - want) > MONO_EPS:
            report.add("SK-H1", f"호 {a.from_}→{a.to} 화면 거리가 gc_dist 계산값({want:.1f} km)이 아니다")
    check_label_overlap(report, label_boxes, TH)

