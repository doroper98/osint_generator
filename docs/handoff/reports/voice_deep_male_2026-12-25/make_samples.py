"""호르무즈 첫 네 문장을 Supertonic 3 의 다른 남성 스타일로 합성한다 — 표준 음성(M3 ×0.95)과 같은 처리로.

    python docs/handoff/reports/voice_deep_male_2026-12-25/make_samples.py <출력 폴더> <스타일> [<스타일> …]   예: … out M3 M2 M5

처리 순서는 script.plan 과 같다: 합성(문장마다, 속도·단계·시드 규칙 = config tts.supertonic) → mp3 → MMS 강제 정렬
→ 문장 끝 억양 보정(rules tts_rules.prosody.final_fall) → 트림 → 문장 사이 간격(rules layout_480p.timeline_gaps.gap_sec)으로 이어 붙임.
바꾸는 것은 목소리 스타일 하나뿐이다(config·규칙 파일은 읽기만 한다). 스타일 파일은 assets/tts/supertonic/voice_styles/<스타일>.json.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[4]   # docs/handoff/reports/<이 폴더>/make_samples.py
sys.path.insert(0, str(REPO))

from rules import load_rules  # noqa: E402
from script.lint import load_pronounce_dict, pronounce_tts  # noqa: E402
from script.schema import Script  # noqa: E402
from script.timeline import sentence_rows  # noqa: E402
from script.tts import forced_align, prosody, supertonic  # noqa: E402
from script.tts.trim import SR, decode, trim  # noqa: E402

PROJECT = "hormuz_korea"
N_SENTENCES = 4
R = load_rules()
FF = R.tts_rules.prosody.final_fall


def sentences() -> list[tuple[str, str, str]]:
    """(sid, 화면 문장, 발음 텍스트) — plan 과 같은 발음 사전 치환."""
    script = Script.model_validate(yaml.safe_load((REPO / "projects" / PROJECT / "script.yaml").read_text(encoding="utf-8")))
    pron = load_pronounce_dict()
    return [(x["sid"], x["text"], pronounce_tts(x["tts"], pron)) for x in sentence_rows(script)[:N_SENTENCES]]


def f0_stats(a: np.ndarray) -> dict:
    """들리는 유성 프레임의 음높이 — 억양 보정과 같은 추적기·게이트(pyworld harvest + stonemask, rules f0 범위)."""
    import pyworld as pw  # noqa: PLC0415

    x = a.astype(np.float64)
    f0, t = pw.harvest(x, SR, f0_floor=FF.f0_floor_hz, f0_ceil=FF.f0_ceil_hz, frame_period=FF.frame_ms)
    f0 = pw.stonemask(x, f0, t, SR)
    oc = FF.octave_clean
    v = f0[prosody.gate_mask(x, f0, t, oc.gate_db, oc.rms_ms)]
    return {"median_hz": round(float(np.median(v)), 1), "p10_hz": round(float(np.percentile(v, 10)), 1),
            "p90_hz": round(float(np.percentile(v, 90)), 1), "voiced_frames": int(len(v))}


def make(style: str, out: Path) -> dict:
    cfg = supertonic.config().model_copy(update={"voice_style": style})
    work = out / "work" / style
    work.mkdir(parents=True, exist_ok=True)
    gap = np.zeros(int(R.layout_480p.timeline_gaps.gap_sec * SR), np.float32)
    parts, rows = [], []
    for sid, text, tts in sentences():
        mp3 = work / f"{sid}.mp3"
        supertonic.synth_one(tts, mp3, cfg)
        al = forced_align.align_file(mp3, tts)
        raw = decode(mp3)
        audio, rec = prosody.final_fall(raw, al, tts, FF)
        a, _ = trim(audio, ref=raw)
        a = a / (np.abs(a).max() + R.audio.norm_eps) * R.audio.narration_peak   # 믹서와 같은 피크 정규화(audio.mix)
        rows.append({"sid": sid, "text": text, "tts": tts, "dur_sec": round(len(a) / SR, 3), "final_fall": rec.model_dump(),
                     "f0": f0_stats(a)})
        parts += [a.astype(np.float32), gap]
    y = np.concatenate(parts[:-1])
    dest = out / f"hormuz4_{style}_speed{cfg.speed:g}.mp3"
    supertonic.write_mp3(y, SR, dest)
    style_file = REPO / cfg.asset_dir / "voice_styles" / f"{style}.json"
    return {"style": style, "file": dest.name, "voice": supertonic.voice_label(cfg), "dur_sec": round(len(y) / SR, 2),
            "f0": f0_stats(y), "sentences": rows, "style_sha1": hashlib.sha1(style_file.read_bytes()).hexdigest(),
            "mp3_sha1": hashlib.sha1(dest.read_bytes()).hexdigest(), "mp3_bytes": dest.stat().st_size}


def main() -> int:
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    recs = [make(s, out) for s in sys.argv[2:]]
    meta = {"schema_version": 1, "project": PROJECT, "sentences": N_SENTENCES, "sample_rate": SR,
            "speed": supertonic.config().speed, "total_step": supertonic.config().total_step,
            "final_fall": {"suffix": FF.suffix, "span_chars": FF.span_chars, "semitones": FF.semitones},
            "sentence_gap_sec": R.layout_480p.timeline_gaps.gap_sec, "samples": recs}
    (out / "measurements.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in recs:
        print(f"{r['file']}: {r['dur_sec']}초, 음높이 중앙 {r['f0']['median_hz']}Hz (p10~p90 {r['f0']['p10_hz']}~{r['f0']['p90_hz']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
