"""Project Manager — ProjectManifest 의 생성·재개·전이 책임.

본 모듈은 `projects/{project_id}/project_manifest.json` 의 유일한 쓰기자입니다.
TUI / CLI 는 본 모듈을 통해서만 manifest 를 갱신합니다.

원칙
----
- `state_history` 는 append-only 입니다. 기존 항목 수정 금지.
- 모든 전이는 `state_machine.validate_transition` 을 통과해야 합니다.
- 디스크 쓰기는 항상 `updated_at` 을 갱신합니다.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml
from pydantic import ValidationError

from orchestrator.config import AppConfig, load_config, project_dir
from orchestrator.errors import ManifestCorruptError, ManifestVersionError
from orchestrator.state_machine import (
    GATES, ROLLBACKS, coerce, is_rollback, next_state, validate_reopen, validate_script_fix_rollback, validate_transition,
)
from schemas.models import (
    MANIFEST_SCHEMA_VERSION,
    Category,
    GateDecision,
    GatePacket,
    GatePacketPreview,
    GatePacketScript,
    StageRecord,
    ProjectManifest,
    ProjectState,
    ReopenRecord,
    RollbackRecord,
    StateTransition,
)


logger = logging.getLogger(__name__)


MANIFEST_FILENAME = "project_manifest.json"

# project_id slug 정규식. 영문 소문자·숫자·하이픈·언더스코어를 허용하며,
# 첫 글자는 영문 소문자 또는 숫자여야 한다 (선두 `-` / `_` 차단).
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-_]*$")


def validate_project_id(project_id: str) -> str:
    """project_id slug 정책을 외부 호출 지점에서 강제하는 공개 가드.

    `new_project` 의 내부 검증을 web/CLI/외부 통합 코드에서 재사용할 수 있게 분리.
    v0.3.1: codex 4차 리뷰 C1 (web {project_id} path traversal) 의 구조적 조치.

    raises
    ------
    ValueError : project_id 가 _SLUG_RE 패턴에 맞지 않으면. 메시지에 사용자 입력 자체는
                 노출하지 않고 정책만 명시 (정찰 가치를 낮춤).
    """
    if not isinstance(project_id, str) or not _SLUG_RE.match(project_id):
        raise ValueError(
            "잘못된 project_id 입니다. "
            "영문 소문자·숫자·하이픈·언더스코어만 허용되며 첫 글자는 영숫자입니다."
        )
    return project_id


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# 경로 헬퍼
# ---------------------------------------------------------------------------


def manifest_path(project_id: str, cfg: Optional[AppConfig] = None) -> Path:
    return project_dir(project_id, cfg) / MANIFEST_FILENAME


# 16 §6 산출물 지도(프로젝트 기준 상대 경로). 오케스트레이터는 경로를 관리·표시할 뿐 엔진 입력을 쓰지 않는다(15 P1).
# direction 은 선언형 direction.yaml(17 §2, v3.1.0 — 옛 direction.py 삭제).
PROJECT_PATHS: dict[str, str] = {
    "sources": "intake/sources.json",          # v3.2.0 — 18 §2 소스 레코드
    "claims": "intake/claims.json",            # v3.2.0 — 18 §3-6 주장
    "screenshots": "intake/screenshots",       # X 캡처(비공개 보관)
    "script": "script.yaml",
    "script_labels": "script_labels.json",
    "plan": "plan.json",
    "tts": "tts",
    "assets": "assets",
    "media": "media",
    "direction": "direction.yaml",
    "prev": "prev",
    "prev_sheet": "prev/sheet.jpg",
    "prev_provenance": "prev/provenance.json",
    "out": "out",
    "final": "out/final.mp4",
    "provenance": "out/provenance.json",
}


def project_paths(project_id: str, cfg: Optional[AppConfig] = None) -> dict[str, Path]:
    """16 §6 산출물 절대 경로."""
    pdir = project_dir(project_id, cfg or load_config())
    return {k: pdir / v for k, v in PROJECT_PATHS.items()}


def artifact_status(project_id: str, cfg: Optional[AppConfig] = None) -> dict[str, bool]:
    """산출물 존재 여부(게이트·대시보드 표시용, 읽기만)."""
    return {k: p.exists() for k, p in project_paths(project_id, cfg).items()}


def _ensure_project_layout(project_id: str, cfg: AppConfig) -> Path:
    """프로젝트 디렉토리 골격을 만듭니다. 이미 존재하면 그대로 둡니다."""
    pdir = project_dir(project_id, cfg)
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "03_tasks").mkdir(parents=True, exist_ok=True)
    (pdir / "03_tasks" / "task_results").mkdir(parents=True, exist_ok=True)
    (pdir / "logs" / "workers").mkdir(parents=True, exist_ok=True)
    return pdir


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------


def _write_manifest(manifest: ProjectManifest, cfg: AppConfig) -> Path:
    """manifest 를 디스크에 직렬화. 항상 updated_at 을 현재시간으로 갱신.

    Atomic **visibility** vs **durability** 를 분리해 보장:

    - Visibility (외부 reader 가 half-written 상태를 보지 못함):
      tmp 파일에 먼저 write 한 뒤 `Path.replace` 로 교체. POSIX `rename(2)`
      와 Windows `os.replace` 는 동일한 inode/path 교체 의미에서 atomic.
      이 단계까지만 보장하면 TUI 의 라이브 manifest reload 같은 동시 reader
      가 깨진 JSON 을 잠깐도 볼 수 없다.

    - Durability (전원장애·강제종료에도 마지막 write 가 살아남음):
      tmp write 직후 `flush()` + `os.fsync()` 로 데이터가 디스크 매체에 도달함을
      보장한 뒤 rename. 추가로 부모 디렉토리도 fsync (POSIX 한정, Windows 는
      `O_DIRECTORY` 미지원이라 best-effort skip) 해 rename 사실 자체도 durable.

    - 예외 안전: write 중간 실패 시 tmp 파일을 best-effort cleanup. `replace`
      이후의 tmp 는 이미 path 로 옮겨졌으므로 잔존 없음.
    """
    manifest.updated_at = utc_now()
    path = manifest_path(manifest.project_id, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    data = manifest.model_dump_json(indent=2)
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except Exception:
        # 실패 시 leftover tmp 정리 (best-effort, 실패해도 원본 예외만 전파).
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    # 부모 디렉토리 fsync — rename 사실 자체를 durable 하게 만든다 (POSIX).
    # Windows 는 directory fd open 이 막혀있어 best-effort skip.
    # 실패는 흡수하되 (rename 자체는 이미 visible) 운영자에게 신호하기 위해
    # platform · errno 를 포함해 warning 로그를 남긴다. docstring 의 durability
    # 보장 문구와 runtime 현실의 어긋남을 가시화.
    try:
        dir_fd = os.open(path.parent, getattr(os, "O_DIRECTORY", os.O_RDONLY))
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError as e:
        logger.warning(
            "dir fsync 실패 (rename durability 약화 가능): "
            "path=%s platform=%s errno=%s msg=%s",
            path.parent,
            os.name,
            e.errno,
            e,
        )
    return path


def load_manifest(project_id: str, cfg: Optional[AppConfig] = None) -> ProjectManifest:
    """디스크의 project_manifest.json 을 읽어 ProjectManifest 로 검증.

    손상 → ManifestCorruptError, schema_version ≠ 2 → ManifestVersionError (v3.0.0, 15 P6 — 폴백 없음).
    """
    cfg = cfg or load_config()
    path = manifest_path(project_id, cfg)
    if not path.exists():
        raise FileNotFoundError(f"project_manifest.json 이 없습니다: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ManifestCorruptError(path, f"JSON 아님 ({e})") from e
    if not isinstance(raw, dict):
        raise ManifestCorruptError(path, "최상위가 객체가 아님")
    found = raw.get("schema_version")
    if found != MANIFEST_SCHEMA_VERSION:
        raise ManifestVersionError(path, found, MANIFEST_SCHEMA_VERSION)
    try:
        return ProjectManifest.model_validate(raw)
    except ValidationError as e:
        raise ManifestCorruptError(path, f"스키마 불일치 ({e.error_count()}건: {e.errors()[0]['loc']})") from e


# ---------------------------------------------------------------------------
# 공개 API
# ---------------------------------------------------------------------------


INITIAL_LINK_MAX_LEN: int = 2048
INITIAL_LINK_MAX_COUNT: int = 50


def _normalize_initial_links(links: Optional[list[str]]) -> list[str]:
    """사용자 제공 링크를 신뢰 경계에서 정규화.

    링크는 IntakePlanner 프롬프트에 삽입되므로 (trust boundary) 제어문자·개행으로
    프롬프트 구조를 깨거나 비-URL 텍스트로 prompt-injection 을 시도하지 못하게 한다.

    - 제어문자·공백을 모두 제거 (URL 에 내부 공백은 없음).
    - http:// 또는 https:// 로 시작하는 것만 유지 (그 외는 drop).
    - 링크당 최대 INITIAL_LINK_MAX_LEN, 최대 INITIAL_LINK_MAX_COUNT 개.
    """
    if not links:
        return []
    out: list[str] = []
    for raw in links:
        if raw is None:
            continue
        s = "".join(ch for ch in str(raw) if ch.isprintable() and not ch.isspace())
        if not (s.startswith("http://") or s.startswith("https://")):
            continue
        if len(s) > INITIAL_LINK_MAX_LEN:
            continue
        out.append(s)
        if len(out) >= INITIAL_LINK_MAX_COUNT:
            break
    return out


def new_project(
    project_id: str,
    title: str,
    category: Category | str,
    target_duration_min: int = 18,
    topic_summary: str = "",
    initial_links: Optional[list[str]] = None,
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """새 프로젝트 manifest 를 생성·저장하고 반환합니다.

    - 이미 동일 project_id 가 존재하면 FileExistsError.
    - project_id 는 영문 소문자/숫자/하이픈/언더스코어만 허용.
    - initial_links : 생성 시 사용자가 미리 제공한 자료 링크. IntakePlanner 가 참고.
    """
    cfg = cfg or load_config()

    validate_project_id(project_id)

    path = manifest_path(project_id, cfg)
    if path.exists():
        raise FileExistsError(
            f"이미 존재하는 프로젝트입니다: {project_id} (manifest: {path})"
        )

    cat = category if isinstance(category, Category) else Category(category)

    manifest = ProjectManifest(
        project_id=project_id,
        title=title,
        category=cat,
        target_duration_min=target_duration_min,
        topic_summary=topic_summary,
        initial_links=_normalize_initial_links(initial_links),
        current_state=ProjectState.CREATED,
        state_history=[],
        paths=dict(PROJECT_PATHS),   # v3.0.0 — 16 §6
    )

    _ensure_project_layout(project_id, cfg)
    _write_new_order(path.parent, title, topic_summary)
    _write_manifest(manifest, cfg)
    return manifest


def _write_new_order(pdir: Path, title: str, topic_summary: str) -> None:
    """새 영상의 주문(v8.0.0 UF-931) — 장르는 open(틀 없음). 이미 있으면 그대로 둔다."""
    from genres.load import NEW_GENRE, ORDER_FILE  # noqa: PLC0415
    from schemas.order_models import Order, OrderMedia  # noqa: PLC0415

    p = pdir / ORDER_FILE
    if p.exists():
        return
    order = Order(topic=title, genre=NEW_GENRE, instructions=[topic_summary.strip() or title],
                  media=OrderMedia(wanted=["주제의 핵심 사진과 영상"], rights="권리 기록이 있는 자료만(RULES.md 4)"))
    body = yaml.safe_dump(order.model_dump(mode="json", exclude_defaults=True) | {"schema_version": 1, "genre": NEW_GENRE},
                          allow_unicode=True, sort_keys=False)
    p.write_text("# 영상 주문. 고정 규정은 저장소 루트의 RULES.md 한 쪽, 나머지는 주제에 맞게 정한다.\n" + body, encoding="utf-8")


def resume_project(
    project_id: str,
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """기존 프로젝트를 로드. manifest 가 없으면 FileNotFoundError.

    manifest 검증을 먼저 수행한 뒤 누락된 하위 폴더만 보강합니다
    (미존재 프로젝트로 resume 호출 시 빈 폴더가 생기는 것을 막기 위해).
    """
    cfg = cfg or load_config()
    manifest = load_manifest(project_id, cfg)
    _ensure_project_layout(project_id, cfg)
    return manifest


def transition_state(
    manifest: ProjectManifest,
    next_state: ProjectState | str,
    reason: str = "",
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """current_state 를 next_state 로 전이.

    잘못된 전이는 ValueError. state_history 에 append-only 로 기록 후 디스크 저장.
    승인 게이트(16 §5)에서 나가는 전이는 `approve_gate`·`reject_gate` 로만 한다 — 여기서는 ValueError.
    """
    cur = coerce(manifest.current_state)
    if cur in GATES:
        raise ValueError(
            f"'{cur.value}' 는 사용자 승인 게이트다 — approve / reject 로만 나간다(16 §5)"
        )
    return _apply_transition(manifest, next_state, reason, cfg or load_config())


def _apply_transition(
    manifest: ProjectManifest, next_state: ProjectState | str, reason: str, cfg: AppConfig, reopen: bool = False,
    script_fix: bool = False,
) -> ProjectManifest:
    target = coerce(next_state)
    if reopen:
        validate_reopen(manifest.current_state, target)
    elif script_fix:
        validate_script_fix_rollback(manifest.current_state, target)
    else:
        validate_transition(manifest.current_state, target)
    if target == ProjectState.SCRIPT_APPROVAL:   # v3.2.0 18 §7 — claim id 없는 주장 문장이 있으면 게이트 ① 전에 차단
        from orchestrator.source_completeness_checker import check_script_sources  # noqa: PLC0415

        blocked = check_script_sources(project_dir(manifest.project_id, cfg))
        if blocked:
            raise ValueError("원고 출처 미완결 — script_approval 로 갈 수 없다(18 §7):\n" + "\n".join(blocked[:20]))
    manifest.state_history.append(StateTransition(
        from_state=coerce(manifest.current_state), to_state=target, transitioned_at=utc_now(), reason=reason,
    ))
    manifest.current_state = target.value   # type: ignore[assignment] — 로드한 manifest 와 같은 모양(use_enum_values)
    _write_manifest(manifest, cfg)
    return manifest


def latest_direction_version(pdir: Path) -> Optional[int]:
    """direction.v{N}.yaml 중 가장 큰 N(없으면 None)."""
    ns = [int(m.group(1)) for f in pdir.glob("direction.v*.yaml") if (m := re.fullmatch(r"direction\.v(\d+)\.yaml", f.name))]
    return max(ns) if ns else None


def reopen(
    manifest: ProjectManifest,
    to: ProjectState | str,
    by: str,
    reason: str,
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """렌더 이후 → direction 되돌림(v4.7.0 back_and_forth D-0104 D4). 사유 필수, manifest.reopens 에 사유·판 번호 기록.
    사유는 이 프로젝트의 수정 지시로만 남긴다(규칙·프롬프트 자동 반영 금지, 15 P11)."""
    cfg = cfg or load_config()
    tgt = coerce(to)
    validate_reopen(manifest.current_state, tgt)
    if not reason.strip():
        raise ValueError("reopen 사유(reason)가 비었다 — 무엇을 왜 다시 연출하는지 적는다")
    ver = latest_direction_version(project_dir(manifest.project_id, cfg))
    manifest.reopens.append(ReopenRecord(from_state=coerce(manifest.current_state), to_state=tgt, by=by, reason=reason,
                                         direction_version=ver))
    return _apply_transition(manifest, tgt, f"reopen → {tgt.value} — {by}: {reason}", cfg, reopen=True)


def rollback(
    manifest: ProjectManifest,
    to: ProjectState | str,
    by: str,
    reason: str,
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """게이트 ① 승인 뒤 원고 사실 수정 → script_draft(v7.4.0 back_and_forth D-0237, D246). 사유 필수, manifest.rollbacks 에
    사유·되돌리는 시점의 원고 지문. 그 뒤 게이트 ① 을 다시 승인해야 게이트 ② 가 통과한다(approved_script_sha1 ↔ 현재 원고 대조, require_preview)."""
    cfg = cfg or load_config()
    tgt = coerce(to)
    validate_script_fix_rollback(manifest.current_state, tgt)
    if not reason.strip():
        raise ValueError("rollback 사유(reason)가 비었다 — 원고의 무엇을 왜 고치는지 적는다")
    fp = script_sha1(project_dir(manifest.project_id, cfg)) or None
    manifest.rollbacks.append(RollbackRecord(from_state=coerce(manifest.current_state), to_state=tgt, by=by, reason=reason,
                                             script_fingerprint_before=fp))
    return _apply_transition(manifest, tgt, f"rollback → {tgt.value} — {by}: {reason}", cfg, script_fix=True)


def record_stage(manifest: ProjectManifest, record: StageRecord, cfg: Optional[AppConfig] = None) -> ProjectManifest:
    """엔진 단계 실행 요약을 append 하고 저장한다(상태는 바꾸지 않는다)."""
    manifest.stage_records.append(record)
    _write_manifest(manifest, cfg or load_config())
    return manifest


def _require_gate(manifest: ProjectManifest, gate: ProjectState | str) -> ProjectState:
    cur = coerce(manifest.current_state)
    g = coerce(gate)
    if g not in GATES:
        raise ValueError(f"'{g.value}' 는 승인 게이트가 아니다 — 게이트: {', '.join(sorted(x.value for x in GATES))}")
    if cur != g:
        raise ValueError(f"현재 상태 '{cur.value}' — '{g.value}' 게이트에 있지 않다")
    return g


def approve_gate(
    manifest: ProjectManifest,
    gate: ProjectState | str,
    by: str,
    comment: str = "",
    shown: Optional[dict[str, str]] = None,
    cfg: Optional[AppConfig] = None,
    chosen_version: Optional[int] = None,
) -> ProjectManifest:
    """게이트 승인 → 기록(누가·언제·코멘트·본 것) → 다음 상태.
    chosen_version(게이트 ② 전용, D-0049 쟁점 3): 사람이 고른 AI 연출 판을 direction.yaml 로 되돌리고 qa_loop.json 선택을 사람으로 기록."""
    cfg = cfg or load_config()
    g = _require_gate(manifest, gate)
    nxt = next_state(g)
    assert nxt is not None
    if (shown or {}).get("lint_crash"):   # v7.4.0 감독 D621 ④(PIPELINE-AP-027) — 린트가 결과 없이 죽었으면 개수 대신 기록 거부(우회 플래그 없음)
        raise ValueError(f"린트 실행 실패 — 승인 기록 거부: {shown['lint_crash']} (환경을 고치고 gate-view 로 린트 결과를 다시 본다)")
    if g == ProjectState.SCRIPT_APPROVAL:   # v5.6.0 — 승인한 원고의 지문(게이트 ② 에서 현재 원고와 대조 — 승인 뒤 고친 원고 거부)
        pdir = project_dir(manifest.project_id, cfg)
        shown = {**(shown or {}), "script_sha1": script_sha1(pdir),
                 "media_plan": require_script_gate(pdir)}   # v5.19.0 D-0163 §2 — 사진 목표 미달 = 문장 단위 사유 필수(P6). v7.4.0 D-0355 out/ 없으면 gate packet
    if g == ProjectState.PREVIEW_APPROVAL:   # v7.4.0 UF-914 — 콘티 판 단계 폐지. 게이트 ② 근거 = 현재 원고·연출·음성으로 만든 프리뷰 기록
        shown = {**(shown or {}), "preview": require_preview(project_dir(manifest.project_id, cfg), approved_script_sha1(manifest)),
                 "user_feedback": require_feedback_guards(project=manifest.project_id),   # v7.0.0 D217·D218 — 이 영상 의견 open = 경고, 앞선 영상 의견 open = 거부
                 "asset_library": require_asset_library(project_dir(manifest.project_id, cfg))}   # v5.22.4 UF-69(C8.7)
    if chosen_version is not None:
        if g != ProjectState.PREVIEW_APPROVAL:
            raise ValueError("chosen_version 은 게이트 ②(preview_approval)에서만 쓴다")
        _choose_version(project_dir(manifest.project_id, cfg), chosen_version, by)
    manifest.gate_decisions.append(GateDecision(gate=g, decision="approved", by=by, comment=comment, shown=shown or {},
                                                chosen_version=chosen_version))
    return _apply_transition(manifest, nxt, f"{g.value} 승인 — {by}", cfg)


class MediaPlanError(ValueError):
    """게이트 ① 미디어 계획 표에 오류가 있다(사진 목표 미달인데 문장 단위 사유 없음 등)."""


def require_media_plan(pdir: Path) -> str:
    """v5.19.0 D-0163 §2·D-0173 §3 — 미디어 계획 표(script.media_table)가 통과해야 게이트 ① 승인. 우회 플래그 없음.
    원고가 없으면(게이트 기록만 다루는 상태 기계 시험 등) 표를 만들 수 없음을 기록에 남기고 통과한다 — 원고 승인 대상이 없다."""
    from script.media_table import MediaTableError, media_table  # noqa: PLC0415

    if not (pdir / "script.yaml").exists():
        return "원고 없음 — 미디어 계획 표 없음"
    try:
        t = media_table(pdir)
    except MediaTableError as e:
        raise MediaPlanError(f"미디어 계획 표 오류 — {e}") from e
    if t.errors:
        raise MediaPlanError("미디어 계획 표 미통과 — 게이트 ① 승인 불가(D-0163 §2, P6):\n" + "\n".join(t.errors[:20])
                             + (f"\n… {len(t.errors) - 20}건 더" if len(t.errors) > 20 else ""))
    return f"사진 {t.photo_selected}/{t.photo_target} · 기사 후보 {t.article_candidates}문장 · {t.total_sec:.0f}초({t.total_source})"


class PreviewRecordError(ValueError):
    """게이트 ② 승인 근거(프리뷰 기록 prev/provenance.json)가 없거나 현재 원고·연출·음성과 맞지 않는다(v7.4.0 UF-914). 우회 플래그 없음."""


PREVIEW_TOTAL_TOL_SEC = 0.05   # 프리뷰 기록 total_sec ↔ plan.json total 허용 차(같은 음성 타임라인인지)
PREVIEW_PROV = Path("prev") / "provenance.json"   # 프리뷰(engine.render --preview)가 남기는 기록 — 게이트 ② 근거


def script_sha1(pdir: Path) -> str:
    """원고(script.yaml) 바이트 지문. 없으면 빈 문자열."""
    p = pdir / "script.yaml"
    return hashlib.sha1(p.read_bytes()).hexdigest() if p.exists() else ""


def approved_script_sha1(manifest: ProjectManifest) -> str | None:
    """마지막 게이트 ① 승인 기록의 원고 지문(v5.6.0). 승인 기록이 없거나 지문이 없으면 None."""
    for d in reversed(manifest.gate_decisions):
        gate = d.gate if isinstance(d.gate, str) else d.gate.value
        if gate == ProjectState.SCRIPT_APPROVAL.value and d.decision == "approved":
            return (d.shown or {}).get("script_sha1") or None
    return None


class AssetLibraryPendingError(ValueError):
    """게이트 ② 승인 전에 공용 자산으로 올리지 않은 초상·휘장이 프로젝트에 있다(v5.22.4 UF-69, CLAUDE.md C8.7)."""


def require_asset_library(pdir: Path) -> str:
    """`tools/asset_library.py check` 와 같은 판정 — 승격 안 된 초상·휘장이 있으면 AssetLibraryPendingError(우회 플래그 없음).
    사용자 결정(2026-10-04) "제작한 자산은 공용 자산으로 보관해 다음 영상에서 다시 만들지 않는다"(PIPELINE-AP-016)."""
    from tools.asset_library import pending  # noqa: PLC0415

    if preview_uses_gate_packet(pdir):   # v7.4.0 D-0355 — 감독 작업 트리(out/·prev/·assets 미추적 없음): 만든 때 같은 판정 결과를 packet 에서
        pv = load_gate_packet(pdir).preview
        if pv is None:
            raise GatePacketError(f"gate packet 에 게이트 ② 구역(preview)이 없다 — {GATE_PACKET_HOW}")
        p = {"people": pv.pending_people, "emblems": pv.pending_emblems}
    else:
        p = pending(pdir)
    if p["people"] or p["emblems"]:
        raise AssetLibraryPendingError(f"공용 자산 미승격 — 초상 {p['people']} · 휘장 {p['emblems']}. "
                                       f"`python tools/asset_library.py promote {pdir}` 로 권리 기록과 함께 올린 뒤 승인한다(C8.7)")
    return "공용 자산 미승격 0"


class FeedbackUnguardedError(ValueError):
    """게이트 ② 승인 전에 기한이 지난(앞선 영상의) 장치 없는 사용자 의견이 원장에 있다(v5.22.0 D-0200, v7.0.0 D218)."""


def require_feedback_guards(path: Path | None = None, project: str | None = None) -> str:
    """사용자 의견 원장(rules/user_feedback.yaml) 장치 확인 — 게이트 기록용 한 줄을 돌려준다.
    v7.0.0 사용자 결정 D217("잠금 풀어")·D218("재발방지를 위한 검사는 다음번 영상에서 적용해야지 당연히"):
    - 장치 없는(open) 의견이 **이 영상(project)** 의 의견이면 거부하지 않고 경고 줄로 남긴다 — 그 영상은 고쳐서 먼저 보낸다.
    - 장치 없는 의견이 **다른(앞선) 영상** 의 의견이면 FeedbackUnguardedError — 기한(다음 영상 게이트 전 장치 완성)이 지났다.
    기록 의무(C12-1)는 그대로. 우회 플래그 없음. project 를 모르면(None) 모든 open 을 기한 지난 것으로 본다."""
    from rules import load_user_feedback  # noqa: PLC0415

    led = load_user_feedback(path)
    op = led.open_entries()
    line = lambda e: f"  {e.id} ({e.date} {e.project} · {e.at}) \"{e.quote}\""  # noqa: E731
    late = [e for e in op if e.project != project]
    if late:
        raise FeedbackUnguardedError(f"재발 방지 장치 기한이 지난 사용자 의견 {len(late)}건(앞선 영상 의견 — 다음 영상 게이트 전 장치 완성, D218) — "
                                     f"장치(검사·테스트·규칙 키)를 만들어 rules/user_feedback.yaml guards 에 적고 status guarded 로 바꾼 뒤 "
                                     "승인한다(CLAUDE.md C12):\n" + "\n".join(line(e) for e in late))
    if op:
        return (f"경고: 이 영상 의견 {len(op)}건 장치 없음 — 영상 전달 뒤 첫 작업으로 장치(D217·D218): "
                + " · ".join(f"{e.id} \"{e.quote[:40]}\"" for e in op))
    return f"사용자 의견 {len(led.entries)}건 모두 장치 있음(최근 {led.entries[-1].id})"


def _check_preview(script_now: str, approved_sha1: str | None, direction_now: str, direction_rec: str,
                   total_rec: float | None, plan_total: float | None, hard: int | None, how: str) -> None:
    """게이트 ② 판정(작업 트리·gate packet 공용) — 하나라도 어긋나면 PreviewRecordError."""
    if approved_sha1 is None:
        raise PreviewRecordError("게이트 ① 기록(원고 지문)이 없다 — `approve --gate script_approval` 로 기록한 뒤 진행한다"
                                 "(원고 → 게이트 ① → 음성 → 연출 → 프리뷰 → 게이트 ②, WORKFLOWS W0, PIPELINE-AP-015)")
    if script_now != approved_sha1:
        raise PreviewRecordError(f"원고를 게이트 ① 승인 뒤에 고쳤다(승인 {approved_sha1[:10]} ≠ 현재 script.yaml {script_now[:10] or '없음'}) — "
                                 "게이트 ① 을 다시 기록하고 음성·프리뷰를 다시 만든다(PIPELINE-AP-015)")
    if direction_rec != direction_now:
        raise PreviewRecordError(f"프리뷰를 만든 연출 {direction_rec[:10] or '없음'} ≠ 현재 direction.yaml {direction_now[:10] or '없음'} — "
                                 f"옛 연출로 만든 프리뷰다. {how}")
    if plan_total is not None and total_rec is not None and abs(total_rec - plan_total) > PREVIEW_TOTAL_TOL_SEC:
        raise PreviewRecordError(f"프리뷰 길이 {total_rec}초 ≠ 현재 plan {plan_total:.2f}초 — 옛 음성으로 만든 프리뷰다. {how}")
    if hard != 0:
        raise PreviewRecordError(f"프리뷰 checks hard {'기록 없음' if hard is None else hard} — hard 0 인 프리뷰만 게이트 ② 에 올린다. {how}")


def _plan_total(pdir: Path) -> float | None:
    plan = pdir / "plan.json"
    return float(json.loads(plan.read_text(encoding="utf-8"))["total"]) if plan.exists() else None


def require_preview(pdir: Path, approved_sha1: str | None = None) -> str:
    """게이트 ② 근거 확인(v7.4.0 사용자 결정 UF-914 "콘티 단계 없애. 그냥 바로 영상 제작으로 간다") — 게이트 기록용 한 줄을 돌려준다.
    콘티 판은 만들지도·요구하지도 않는다. 대신 ① 게이트 ① 승인 원고 지문 = 현재 script.yaml(승인 뒤 고친 원고 거부, PIPELINE-AP-015)
    ② 프리뷰 기록(prev/provenance.json)이 현재 direction.yaml 로 만들어졌고 ③ 현재 음성 타임라인(plan.json total) 길이이며 ④ checks hard 0.
    프리뷰 기록이 없는 작업 트리(감독 세션 — out/·prev/ 미추적)는 gate packet 의 같은 판정 입력으로 본다(preview_uses_gate_packet). 우회 플래그 없음."""
    from engine.provenance import direction_sha1  # noqa: PLC0415

    how = f"`python -m engine.render {pdir} --preview auto` 로 현재 원고·연출·음성의 프리뷰를 다시 만든 뒤 승인한다(WORKFLOWS W0)"
    script_now, direction_now, plan_total = script_sha1(pdir), direction_sha1(pdir) or "", _plan_total(pdir)
    if preview_uses_gate_packet(pdir):   # v7.4.0 D-0355 — 감독 작업 트리 = gate packet 으로 같은 판정
        pkt = load_gate_packet(pdir)
        pv = pkt.preview
        hp = GATE_PACKET_HOW.replace("{pid}", pdir.name)
        if pv is None:
            raise GatePacketError(f"gate packet 에 게이트 ② 구역(preview)이 없다 — {hp}")
        if pv.preview_provenance_sha1 is None:
            raise GatePacketError(f"옛 콘티 판 기반 gate packet 이다(프리뷰 기록 필드 없음, UF-914 콘티 판 단계 폐지) — 프리뷰 기록으로 다시 만든다. {hp}")
        _check_preview(script_now, approved_sha1, direction_now, pv.direction_sha1, pv.total_sec, plan_total, pv.checks_hard, how)
        return (f"{pv.preview_dir} · {pv.preview_frames}컷 · direction {pv.direction_sha1[:10] or '없음'} · script {script_now[:10]}"
                f" · gate packet {pkt.digest[:10]}(만든 {pkt.created_by} · {pkt.commit[:10]})")
    pp = pdir / PREVIEW_PROV
    if not pp.exists():
        raise PreviewRecordError(f"프리뷰 기록 없음({pp}) — 게이트 ② 는 프리뷰 없이 승인할 수 없다. {how}")
    prov = json.loads(pp.read_text(encoding="utf-8"))
    pv = prov.get("preview")
    if not isinstance(pv, dict):
        raise PreviewRecordError(f"{pp} 에 preview 기록이 없다 — 프리뷰 렌더가 끝나지 않았다. {how}")
    total = prov.get("total_sec")
    _check_preview(script_now, approved_sha1, direction_now, str(pv.get("direction_sha1") or ""),
                   float(total) if total is not None else None, plan_total, (prov.get("checks") or {}).get("hard"), how)
    return (f"{pdir.name}/{pv.get('dir', 'prev')} · {pv.get('frames')}컷 · direction {str(pv.get('direction_sha1') or '없음')[:10]}"
            f" · script {script_now[:10]}")


GATE_PACKET = "gate_packet.json"
GATE_PACKET_SOURCES = ("script.yaml", "direction.yaml", "plan.json")   # 추적 파일 — 만든 때와 승인 때 바이트 지문이 같아야 한다
GATE_PACKET_HOW = "구현 세션이 `python tools/gate_packet.py projects/{pid}` 로 다시 만들어 push 한 뒤 감독 세션이 approve 한다(D-0355)"


class GatePacketError(ValueError):
    """gate packet 이 없거나·지문이 어긋나거나·판정 구역이 없다(v7.4.0 D-0355). 우회 플래그 없음."""


def uses_gate_packet(pdir: Path) -> bool:
    """out/ 이 없는 작업 트리(감독 세션 — out/ 은 저장소 미추적)면 승인 판정을 gate packet 으로 한다. out/ 이 있으면 지금처럼 out/ 로."""
    return not (pdir / "out").exists()


def preview_uses_gate_packet(pdir: Path) -> bool:
    """게이트 ② 판정 출처(v7.4.0 UF-914): out/ 도 프리뷰 기록(prev/provenance.json)도 없는 작업 트리(감독 세션 — 둘 다 미추적)면
    gate packet, 하나라도 있으면(구현 세션) 작업 트리의 프리뷰 기록·자산으로 판정한다."""
    return uses_gate_packet(pdir) and not (pdir / PREVIEW_PROV).exists()


def _file_sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


GATE_PACKET_PREVIEW_OPTIONAL = ("animatic_provenance_sha1", "animatic_script_sha1",   # 옛 콘티 판 기반 packet 만(읽기 호환)
                                "preview_provenance_sha1", "preview_dir", "preview_frames", "checks_hard")   # v7.4.0 UF-914 프리뷰 기록


def gate_packet_digest(pkt: GatePacket) -> str:
    """digest 를 뺀 묶음의 정규 JSON sha1. 게이트 ② 구역의 선택 필드는 값이 없으면(None) 빼고 잰다 — 필드를 더하기 전에 만든
    옛 packet(콘티 판 기반, 추적 파일)의 digest 가 그대로 맞는다(C3 호환, v7.4.0 UF-914)."""
    body = pkt.model_dump(mode="json", exclude={"digest"})
    if isinstance(body.get("preview"), dict):
        body["preview"] = {k: v for k, v in body["preview"].items() if not (k in GATE_PACKET_PREVIEW_OPTIONAL and v is None)}
    return hashlib.sha1(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _git_head(pdir: Path) -> str:
    import subprocess  # noqa: PLC0415

    try:
        return subprocess.run(["git", "-C", str(pdir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def build_gate_packet(pdir: Path, created_by: str, script: bool = True, preview: bool = True) -> GatePacket:
    """구현 세션(out/ 또는 프리뷰 기록·자산이 있는 작업 트리)에서 승인 판정 입력을 묶어 projects/{pid}/gate_packet.json 에 쓴다.
    판정은 approve 와 같은 값으로 한다 — 미디어 계획 표가 실패하거나 프리뷰 기록이 없거나 옛 연출·hard 가 남은 프리뷰면 packet 을 만들지 않는다(P6).
    게이트 ② 구역은 프리뷰 기록(prev/provenance.json)에서 만든다(v7.4.0 UF-914 — 콘티 판 단계 폐지)."""
    from engine.provenance import direction_sha1  # noqa: PLC0415
    from tools.asset_library import pending  # noqa: PLC0415

    if preview_uses_gate_packet(pdir):
        raise GatePacketError(f"{pdir}/out·{PREVIEW_PROV} 이 없다 — gate packet 은 프리뷰 기록·자산이 있는 구현 작업 트리에서 만든다")
    sources = {n: _file_sha1(pdir / n) for n in GATE_PACKET_SOURCES if (pdir / n).exists()}
    sec_script = sec_preview = None
    if script:
        sha = script_sha1(pdir)
        if not sha:
            raise GatePacketError(f"{pdir}/script.yaml 없음 — 게이트 ① 구역을 만들 수 없다")
        sec_script = GatePacketScript(script_sha1=sha, media_plan=require_media_plan(pdir))
    if preview:
        pp = pdir / PREVIEW_PROV
        if not pp.exists():
            raise PreviewRecordError(f"프리뷰 기록 없음({pp}) — 게이트 ② 구역을 만들 수 없다")
        prov = json.loads(pp.read_text(encoding="utf-8"))
        pv = prov.get("preview")
        if not isinstance(pv, dict):
            raise PreviewRecordError(f"{pp} 에 preview 기록이 없다 — 프리뷰 렌더가 끝나지 않았다")
        rec_dir, cur_dir = str(pv.get("direction_sha1") or ""), direction_sha1(pdir) or ""
        if rec_dir != cur_dir:
            raise PreviewRecordError(f"프리뷰를 만든 연출 {rec_dir[:10] or '없음'} ≠ 현재 direction.yaml {cur_dir[:10] or '없음'} — "
                                     "지금 연출로 프리뷰를 다시 만든 뒤 게이트 ② 구역을 만든다(옛 프리뷰로 승인받지 않는다)")
        hard = (prov.get("checks") or {}).get("hard")
        if hard != 0:
            raise PreviewRecordError(f"프리뷰 checks hard {hard} — hard 0 인 프리뷰만 게이트 ② 구역에 넣는다")
        plan_total = _plan_total(pdir)
        pend = pending(pdir)
        sec_preview = GatePacketPreview(preview_provenance_sha1=_file_sha1(pp), preview_dir=str(pv.get("dir") or "prev"),
                                        preview_frames=int(pv.get("frames") or 0), checks_hard=hard,
                                        total_sec=float(prov.get("total_sec", -1.0)),
                                        plan_total=plan_total if plan_total is not None else -1.0, direction_sha1=rec_dir,
                                        rendered_at=str(prov.get("rendered_at") or prov.get("created_at") or ""),
                                        pending_people=pend["people"], pending_emblems=pend["emblems"])
    pkt = GatePacket(project_id=pdir.name, created_by=created_by, commit=_git_head(pdir), sources=sources,
                     script=sec_script, preview=sec_preview)
    pkt.digest = gate_packet_digest(pkt)
    (pdir / GATE_PACKET).write_text(pkt.model_dump_json(indent=1) + "\n", encoding="utf-8")
    return pkt


def load_gate_packet(pdir: Path) -> GatePacket:
    """gate packet 을 읽고 지문을 확인한다 — 없거나·digest 가 어긋나거나·추적 원천 파일이 만든 때와 다르면 GatePacketError."""
    how = GATE_PACKET_HOW.replace("{pid}", pdir.name)
    p = pdir / GATE_PACKET
    if not p.exists():
        raise GatePacketError(f"gate packet 없음({p}) — out/ 없는 작업 트리에서는 packet 으로만 승인 판정을 한다. {how}")
    try:
        pkt = GatePacket.model_validate_json(p.read_text(encoding="utf-8"))
    except ValidationError as e:
        raise GatePacketError(f"gate packet 스키마 오류({p}): {e}") from e
    if pkt.project_id != pdir.name:
        raise GatePacketError(f"gate packet project_id {pkt.project_id!r} ≠ {pdir.name!r}")
    if pkt.digest != gate_packet_digest(pkt):
        raise GatePacketError(f"gate packet 지문(digest) 불일치 — 손으로 고친 값이다. {how}")
    for name, sha in pkt.sources.items():
        f = pdir / name
        cur = _file_sha1(f) if f.exists() else ""
        if cur != sha:
            raise GatePacketError(f"gate packet 을 만든 뒤 {name} 가 바뀌었다({sha[:10]} → {cur[:10] or '없음'}) — 바뀐 입력으로 승인하지 않는다. {how}")
    return pkt


def require_script_gate(pdir: Path) -> str:
    """게이트 ① 판정 — out/ 이 없고 gate packet 이 있으면 packet 게이트 ① 구역(D-0355, 지문이 어긋나면 거부), 그 밖은 지금처럼
    미디어 계획 표(require_media_plan). 게이트 ① 은 음성 전이라 구현 트리에도 out/ 이 없는 것이 보통이다 — out/ 유무만으로는 감독 트리와
    구별되지 않아, packet 이 없으면 원래 판정(원고·미디어 계획 표는 추적 파일이라 감독 트리에서도 돈다)을 한다."""
    if not uses_gate_packet(pdir) or not (pdir / GATE_PACKET).exists():
        return require_media_plan(pdir)
    pkt = load_gate_packet(pdir)
    if pkt.script is None:
        raise GatePacketError(f"gate packet 에 게이트 ① 구역(script)이 없다 — {GATE_PACKET_HOW.replace('{pid}', pdir.name)}")
    cur = script_sha1(pdir)
    if pkt.script.script_sha1 != cur:
        raise GatePacketError(f"gate packet 원고 지문 {pkt.script.script_sha1[:10]} ≠ 현재 원고 {cur[:10]} — "
                              f"{GATE_PACKET_HOW.replace('{pid}', pdir.name)}")
    return f"{pkt.script.media_plan} · gate packet {pkt.digest[:10]}"


GATE_PACKET = "gate_packet.json"
GATE_PACKET_SOURCES = ("script.yaml", "direction.yaml", "plan.json")   # 추적 파일 — 만든 때와 승인 때 바이트 지문이 같아야 한다
GATE_PACKET_HOW = "구현 세션이 `python tools/gate_packet.py projects/{pid}` 로 다시 만들어 push 한 뒤 감독 세션이 approve 한다(D-0355)"



def _choose_version(pdir: Path, version: int, by: str) -> None:
    from engine.qa import QALoopPick, QALoopRecord  # noqa: PLC0415
    from workers.direction_io import restore_version  # noqa: PLC0415

    p = pdir / "prev" / "qa_loop.json"
    if not p.exists():
        raise ValueError("AI 검수 기록(prev/qa_loop.json)이 없다 — 고를 판이 없음")
    rec = QALoopRecord.model_validate_json(p.read_text(encoding="utf-8"))
    if version not in {r.version for r in rec.rounds}:
        raise ValueError(f"v{version} 은 판 목록에 없다: {[r.version for r in rec.rounds]}")
    restore_version(pdir, version)
    rec.selected = QALoopPick(version=version, by="human", reason=f"게이트 ② {by} 선택")
    p.write_text(rec.model_dump_json(indent=1), encoding="utf-8")


def reject_gate(
    manifest: ProjectManifest,
    gate: ProjectState | str,
    to: ProjectState | str,
    by: str,
    comment: str,
    shown: Optional[dict[str, str]] = None,
    cfg: Optional[AppConfig] = None,
) -> ProjectManifest:
    """게이트 반려 → 16 §2 역전이. 코멘트는 이 프로젝트의 수정 지시로만 남긴다(규칙·프롬프트 자동 반영 금지, 15 P11)."""
    cfg = cfg or load_config()
    g = _require_gate(manifest, gate)
    tgt = coerce(to)
    if not is_rollback(g, tgt):
        allowed = ", ".join(sorted(x.value for x in ROLLBACKS[g]))
        raise ValueError(f"'{g.value}' 반려는 {allowed} 로만 되돌린다(16 §2): {tgt.value}")
    if not comment.strip():
        raise ValueError("반려 사유(comment)가 비었다 — 16 §2 '반려 사유 첨부'")
    manifest.gate_decisions.append(GateDecision(gate=g, decision="rejected", by=by, comment=comment,
                                                rollback_to=tgt, shown=shown or {}))
    return _apply_transition(manifest, tgt, f"{g.value} 반려 → {tgt.value} — {by}: {comment}", cfg)
