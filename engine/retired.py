"""물린 프로젝트·합성 시리즈 차단 (v7.4.0, 사용자 의견 UF-930).

글꼴·그리기 모듈을 부르지 않는다 — 음성 단계(script.plan)도 같은 함수를 부른다.
"""

from __future__ import annotations

import re
from pathlib import Path

from rules import load_rules

REPO = Path(__file__).resolve().parent.parent


class RetiredProjectError(RuntimeError):
    """물린 프로젝트를 다시 만들려 했거나, 영상이 시험 전용 합성 시리즈를 썼다."""


def refuse_retired(proj: Path) -> None:
    """v7.4.0 UF-930(사용자 "기준금리 영상으로 뭘 테스트 하는데 그거 하지 말라고 했는데") — 물린 옛 프로젝트(rules qa_checks.retired_projects)는
    음성·프리뷰·콘티 판·전편을 만들지 않는다. projects/ 의 영상이 시험 전용 합성 시리즈를 쓰면 그것도 오류(가짜 값이 영상에 들어가지 않게)."""
    proj = proj.resolve()
    d = proj / "direction.yaml"
    txt = d.read_text(encoding="utf-8") if d.exists() else ""
    m = re.search(r"^project_id:\s*['\"]?([\w-]+)", txt, re.M)
    why = load_rules().qa_checks.retired_projects
    for pid in (proj.name, m.group(1) if m else ""):
        if pid in why:
            raise RetiredProjectError(f"[retired-project] {pid} 는 다시 만들지 않는다 — {why[pid]}. 고친 것은 지금 만드는 영상이나 합성 입력(tests/fixtures/synthetic_timeline)으로 확인한다")
    syn = load_rules().data.synthetic.prefix
    if proj.parent == REPO / "projects" and re.search(rf"^[^#\n]*\b{re.escape(syn)}", txt, re.M):
        raise RetiredProjectError(f"[synthetic-series] {proj.name}: 시험 전용 합성 시리즈({syn}…)는 영상에 쓰지 않는다 — 실제 레코드(data/series)를 쓴다")
