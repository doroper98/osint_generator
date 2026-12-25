"""ACE-Step 1.5 로 연주곡을 만든다 — CPU, DiT 만(언어 모델 없음), turbo 8단계.

    python make_bgm_samples.py <ACE-Step 작업 폴더> <출력 폴더> <작업 JSON>
    작업 JSON = [{"name", "caption", "bpm", "keyscale", "duration", "seed"}, …]   (이 폴더의 jobs.json)

<ACE-Step 작업 폴더>/checkpoints 에 공식 가중치(ACE-Step/Ace-Step1.5)가 있어야 한다.
ACE-Step 1.5 저장소를 설치한 Python 3.11~3.12 환경에서 돌린다(저장소 환경이 아니다 — README 참고).
공식 문서 docs/en/INFERENCE.md 의 Python API(AceStepHandler · generate_music) 그대로 쓴다.
"""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
os.environ["ACESTEP_CHECKPOINTS_DIR"] = str(ROOT / "checkpoints")
os.environ["ACESTEP_INIT_LLM"] = "false"            # DiT 만(INSTALL.md CPU-Only Mode)
os.environ.setdefault("HF_HUB_OFFLINE", "1")        # 가중치는 이미 받아 뒀다 — 실행 중 내려받기 없음
# 소리 변환(VAE) 조각 크기 — 기본 256 은 이 작업 공간(메모리 16GB, DiT float32 약 9.6GB 상주)에서 메모리 부족으로 죽었다.
# 공식 코드가 읽는 환경 변수로 줄인다(memory_utils._get_auto_decode_chunk_size).
os.environ.setdefault("ACESTEP_VAE_DECODE_CHUNK_SIZE", "64")

import torch  # noqa: E402

from acestep.handler import AceStepHandler  # noqa: E402
from acestep.inference import GenerationConfig, GenerationParams, generate_music  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402


def main() -> int:
    out = Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    dit = AceStepHandler()
    msg, ok = dit.initialize_service(project_root=str(ROOT), config_path="acestep-v15-turbo", device="cpu")
    print(f"[init] ok={ok} {time.time() - t0:.0f}s dtype={getattr(dit, 'dtype', None)} :: {str(msg)[:300]}", flush=True)
    if not ok:
        return 1
    llm = LLMHandler()   # 초기화하지 않는다(thinking=False — 언어 모델을 쓰지 않는다)
    log = []
    for j in jobs:
        t1 = time.time()
        params = GenerationParams(
            task_type="text2music", caption=j["caption"], lyrics="[Instrumental]", instrumental=True,
            bpm=j["bpm"], keyscale=j["keyscale"], timesignature="4", duration=float(j["duration"]),
            inference_steps=8, shift=3.0, seed=int(j["seed"]),
            thinking=False, use_cot_metas=False, use_cot_caption=False, use_cot_language=False, use_cot_lyrics=False,
        )
        cfg = GenerationConfig(batch_size=1, use_random_seed=False, seeds=[int(j["seed"])], audio_format="wav")
        d = out / j["name"]
        d.mkdir(exist_ok=True)
        res = generate_music(dit, llm, params, cfg, save_dir=str(d))
        dt = time.time() - t1
        import resource  # noqa: PLC0415

        rec = {"name": j["name"], "success": bool(res.success), "sec": round(dt, 1), "error": getattr(res, "error", None),
               "peak_rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
               "paths": [a.get("path") for a in (res.audios or [])] if res.success else []}
        print("[gen]", json.dumps(rec, ensure_ascii=False), flush=True)
        log.append({**j, **rec})
    (out / "gen_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if all(x["success"] for x in log) else 1


if __name__ == "__main__":
    sys.exit(main())
