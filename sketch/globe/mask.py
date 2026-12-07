"""나라 마스크·테두리(v7.4.0 지구본 지역도, UF-927) — Natural Earth admin0 그대로(ISO_A3 가 −99 인 나라가 있어 ADM0_A3 도 본다).

마스크: 나라 상자만 경위도 격자(plate carrée, 해상도 = 쓰는 구도의 화면 px/° × tone.mask_ppd_factor)에 다각형을 채워 그리고(구멍은 비움),
표본은 쌍선형 보간 — 가장자리 계단이 화면에 보이지 않는다(가중 격자는 render_globe 가 화면에서 한 번 더 흐린다). 경도는 anchor 경도 기준
±180° 로 감아 날짜변경선을 넘는 나라(미국 알류샨)도 한 상자에 담는다.
테두리: shapely 단순화(party_border.simplify_deg) + 작은 고리 생략(min_area_deg2). 대만은 NE 에서 별도 항목 — 마스크 = NE admin0 그대로.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon

from geo.prep import CACHE
from rules import load_rules

NE_FILE = CACHE / "ne" / "ne_10m_admin_0_countries.geojson"
NE_NAME = "ne_10m_admin_0_countries.geojson"
PB = load_rules().sketch.globe.party_border
BYTE = 255.0


@lru_cache(maxsize=1)
def _features(path: Path = NE_FILE) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Natural Earth admin0 없음: {path} — `python -m geo.prep` 이 받는다")
    return json.loads(path.read_text(encoding="utf-8"))["features"]


def polygons(iso: str) -> list[list[np.ndarray]]:
    """나라 다각형들 — 각 [바깥 고리, 구멍…](경위도 배열). 없는 나라 = KeyError(조용히 넘어가지 않는다, P6)."""
    for f in _features():
        p = f["properties"]
        if iso in (p.get("ISO_A3"), p.get("ADM0_A3")):
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            return [[np.asarray(r, float) for r in poly] for poly in polys]
    raise KeyError(f"Natural Earth admin0 에 {iso} 가 없다")


def wrap(lon: np.ndarray, ref: float) -> np.ndarray:
    return (np.asarray(lon) - ref + 180) % 360 - 180 + ref


class CountryMask:
    def __init__(self, iso: str, ref_lon: float, ppd: float) -> None:
        self.iso, self.ref, self.ppd = iso, ref_lon, ppd
        polys = [[np.column_stack([wrap(r[:, 0], ref_lon), r[:, 1]]) for r in poly] for poly in polygons(iso)]
        allp = np.vstack([r for poly in polys for r in poly])
        pad = 2 / ppd
        self.x0, self.y0 = float(allp[:, 0].min()) - pad, float(allp[:, 1].min()) - pad
        self.x1, self.y1 = float(allp[:, 0].max()) + pad, float(allp[:, 1].max()) + pad
        W, H = int(math.ceil((self.x1 - self.x0) * ppd)), int(math.ceil((self.y1 - self.y0) * ppd))
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        for poly in polys:
            for j, r in enumerate(poly):
                xy = [((x - self.x0) * ppd, (self.y1 - y) * ppd) for x, y in r]
                if len(xy) >= 3:
                    d.polygon(xy, fill=0 if j else int(BYTE))
        self.m = np.asarray(im, np.float32) / BYTE

    def sample(self, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
        """0~1 덮임(쌍선형). 상자 밖 = 0."""
        lw = wrap(lon, self.ref)
        out = np.zeros(len(lon), np.float32)
        ok = (lw >= self.x0) & (lw <= self.x1) & (lat >= self.y0) & (lat <= self.y1)
        if ok.any():
            xx = (lw[ok] - self.x0) * self.ppd - 0.5
            yy = (self.y1 - lat[ok]) * self.ppd - 0.5
            out[ok] = map_coordinates(self.m, [yy, xx], order=1, mode="constant", cval=0.0)
        return out


def border_rings(iso: str) -> list[np.ndarray]:
    """테두리 고리(바깥 고리만, 단순화·작은 섬 생략)."""
    out = []
    for poly in polygons(iso):
        g = Polygon(poly[0])
        if g.area < PB.min_area_deg2:
            continue
        s = g.simplify(PB.simplify_deg, preserve_topology=True)
        if not s.is_empty and s.geom_type == "Polygon":
            out.append(np.asarray(s.exterior.coords, float))
    return out
