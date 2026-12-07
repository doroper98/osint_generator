"""석고 부조 지구본의 원시 층 굽기(UF-925·D939) — 색을 입히기 전의 지형 층을 티어마다 npz 로 굽는다.

    python -m sketch.missile.globe_tex projects/<pid> [--res <출력 프로파일>]

왜 원시 층인가: 테마 색으로 구운 티어 PNG 에는 해안 그림자·모서리 빛을 넣을 수 없다(티어마다 굵기가 달라지고 티어 경계에 이음이 생긴다).
그래서 이 모듈은 색 이전의 층만 굽고, 색·그림자·양각은 `sketch.missile.globe.render_globe` 가 프레임마다 화면 공간에서 만든다.

굽는 대상
1. spec `globe.texture_project`(지구본 지역도 = `world.texture_project`, 프로젝트 폴더 기준 상대 경로)의 `geo.yaml` 티어(전 지구 W) — 해상도 배율 없이(k = 1).
2. 프로젝트 자신의 `geo.yaml` 티어 전부(이름·개수 = geo.yaml, 예: 미사일 W·K) — 출력 프로파일 배율 k 로(`geo.prep.res_spec`).
저장: `geo.prep.assets_dir(<폴더>, <res>)/globe_look/<티어>.npz` — 층(티어 화면 W×H, 메르카토르 행 = 티어 PNG 와 같은 좌표계):
`land` uint8(육지 마스크, 흐림 없음) · `elev` int16(육지 고도 m) · `depth` int16(바다 수심 m) · `hs_land`·`hs_sea` uint8(hillshade × 255)
· 메타 `lon0, lon1, lat0, lat1, ppd, z`.

계산식(mpp·E·ext·바다 수심 원천 줌)은 `geo.prep_tiers.build_tier` 앞부분과 같다(그 모듈은 import 해서 쓰기만 한다).
지형 과장·해 방위/고도·hillshade 앞 고도 흐림(relief_blur_px, 티어 화소) = rules sketch.globe.look. 타일이 없으면 받고, 실패는 오류로 끝낸다(P6).
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from PIL import Image
from scipy.ndimage import gaussian_filter

from engine.style import output_profile
from geo.prep import CACHE, assets_dir, ensure_ne, ensure_tiles, load_conf, res_spec
from geo.prep_geometry import build_geo
from geo.prep_tiers import TILE, TierSpec, hillshade, mosaic, rasterize_land, resample, sea_spec, ym
from rules import load_rules
from sketch.common.spec import SPEC_FILE, load_spec
from sketch.missile.spec import MissileSpec

LOOK_DIR = "globe_look"
LAYERS = ("land", "elev", "depth", "hs_land", "hs_sea")
META = ("lon0", "lon1", "lat0", "lat1", "ppd", "z")
BYTE_MAX = float(np.iinfo(np.uint8).max)
M_PER_DEG = 111320          # geo.prep_tiers.build_tier 와 같은 값(적도 1° 의 m)
GLOBE_KIND = "globe"     # 지구본 지역도 spec kind(sketch/globe)
NEAR_PPD = 64               # 설계 ppd 이 이상이면 가까운 티어(build_tier 의 near 와 같은 경계)


def look_path(assets: Path, tier: str) -> Path:
    return assets / LOOK_DIR / f"{tier}.npz"


def bake_tier(T: TierSpec, G: dict, tiles_dir: Path, k: float) -> dict[str, np.ndarray]:  # noqa: N803
    """티어 하나의 원시 층. T = 장치 티어(ppd × k), k = 출력 프로파일 배율(설계 ppd = T.ppd / k)."""
    look = load_rules().sketch.globe.look
    dppd = T.ppd / k
    M, x0, y0 = mosaic(tiles_dir, T)  # noqa: N806
    S = TILE * 2 ** T.z  # noqa: N806
    ppd = T.ppd
    W = int(round((T.lon1 - T.lon0) * ppd))  # noqa: N806
    H = int(round((ym(T.lat1) - ym(T.lat0)) * ppd))  # noqa: N806
    ext = ((T.lon0 + 180) / 360 * S - x0 * TILE, (1 - ym(T.lat1) / 180) / 2 * S - y0 * TILE,
           (T.lon1 + 180) / 360 * S - x0 * TILE, (1 - ym(T.lat0) / 180) / 2 * S - y0 * TILE)
    E = np.asarray(Image.fromarray(M, "F").transform((W, H), Image.EXTENT, ext, Image.BICUBIC), np.float32)  # noqa: N806
    ss = sea_spec(T)
    if ss is not None:
        Ms, sx0, sy0 = mosaic(tiles_dir, ss)  # noqa: N806
        E_sea = resample(Ms, sx0, sy0, ss.z, T, W, H)  # noqa: N806
    else:
        E_sea = E  # noqa: N806
    lat_rows = np.degrees(2 * np.arctan(np.exp(np.radians(ym(T.lat1) - (np.arange(H) + 0.5) / ppd))) - np.pi / 2)
    mpp = (M_PER_DEG * np.cos(np.radians(lat_rows)) / ppd)[:, None]
    mimg, _ = rasterize_land(G, T, W, H, dppd)
    ex = look.exaggeration[dppd >= NEAR_PPD]
    az, alt = math.radians(look.sun[0]), math.radians(look.sun[1])
    i16 = np.iinfo(np.int16)
    rb = look.relief_blur_px   # hillshade 전에 고도를 흐린다(화면에서 축소될 때 자글거림 방지 — 지형 음영은 은은하게)
    out = dict(
        land=np.asarray(mimg, np.uint8),
        elev=np.clip(np.maximum(E, 0), 0, i16.max).astype(np.int16),
        depth=np.clip(np.maximum(-E_sea, 0), 0, i16.max).astype(np.int16),
        hs_land=np.round(hillshade(gaussian_filter(np.maximum(E, 0), rb), mpp, ex, az, alt) * BYTE_MAX).astype(np.uint8),
        hs_sea=np.round(hillshade(gaussian_filter(np.minimum(E_sea, 0), rb), mpp, ex, az, alt) * BYTE_MAX).astype(np.uint8),
    )
    out.update(lon0=np.float64(T.lon0), lon1=np.float64(T.lon1), lat0=np.float64(T.lat0), lat1=np.float64(T.lat1),
               ppd=np.float64(ppd), z=np.int64(T.z))
    return out


def bake_project(folder: Path, res: str | None, k: float, cache: Path = CACHE) -> list[Path]:
    """geo.yaml 의 티어 전부를 굽는다(prep() 와 같은 순서: NE → 지오메트리 → 타일 → 티어)."""
    conf = load_conf(folder)
    ne_dir, tiles_dir = cache / "ne", cache / "tiles"
    ensure_ne(ne_dir)
    _, G = build_geo(ne_dir, conf.bbox, set(conf.admin1), conf.crimea_to_ua)  # noqa: N806
    dst = assets_dir(folder, res) / LOOK_DIR
    dst.mkdir(parents=True, exist_ok=True)
    paths = []
    for tc in conf.tiers:
        T = res_spec(tc, k)  # noqa: N806
        t0 = time.time()
        ensure_tiles(tiles_dir, T)
        if (ss := sea_spec(T)) is not None:
            ensure_tiles(tiles_dir, ss)
        layers = bake_tier(T, G, tiles_dir, k)
        p = dst / f"{T.name}.npz"
        np.savez_compressed(p, **layers)
        print(f"globe_look {folder.name}/{T.name} {layers['land'].shape[1]}x{layers['land'].shape[0]} "
              f"ppd {T.ppd} z{T.z} {time.time() - t0:.0f}s → {p}", file=sys.stderr, flush=True)
        paths.append(p)
    return paths


def texture_project(project: Path) -> str:
    """전 지구 티어 프로젝트(spec 기준 상대 경로) — 미사일 = globe.texture_project, 지구본 지역도(kind globe) = world.texture_project."""
    kind = yaml.safe_load((project / SPEC_FILE).read_text(encoding="utf-8")).get("kind")
    if kind == GLOBE_KIND:
        from sketch.globe.spec import GlobeSpec  # noqa: PLC0415 — 종류별 spec 은 쓸 때만

        return load_spec(project, GlobeSpec).world.texture_project
    spec = load_spec(project, MissileSpec)
    if spec.globe is None:
        raise ValueError(f"spec 에 globe 블록이 없다: {project}")
    return spec.globe.texture_project


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="python -m sketch.missile.globe_tex — 석고 부조 지구본 원시 층 굽기(UF-925)")
    ap.add_argument("project", type=Path)
    ap.add_argument("--res", default=None, help="출력 프로파일(config engine.output, 기본 = 설계 해상도 480p)")
    args = ap.parse_args(argv)
    project: Path = args.project.resolve()
    out = output_profile(args.res)
    base_h = load_rules().layout_480p.base.h
    rname = None if out.height == base_h else out.name    # geo.prep 와 같은 자산 폴더 규칙(480p = assets/)
    k = out.height / base_h
    try:
        done = bake_project((project / texture_project(project)).resolve(), None, 1)   # 전 지구 텍스처 — k = 1
        done += bake_project(project, rname, k)
    except (OSError, ValueError) as ex:
        print(f"globe_tex 실패: {ex}", file=sys.stderr)
        return 1
    for p in done:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
