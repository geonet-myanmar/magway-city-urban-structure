"""Extract GlobalBuildingAtlas footprints within Magway City, Myanmar.

Magway City's AOI (lon 94.884–95.017°E) straddles the 95°E tile boundary.
Two GBA.ODbLPolygon tiles are required:
  1. asiawest/e090_n25_e095_n20  (lon 90–95°E, lat 20–25°N) — covers western portion
  2. asiawest/e095_n25_e100_n20  (lon 95–100°E, lat 20–25°N) — covers eastern sliver

The second tile is already cached from the Mandalay run; the first is new.
Both are clipped to the AOI, merged with deduplication on (id, source), and
written as gzip-compressed GeoJSON.
"""

from __future__ import annotations

import gzip
import os
import shutil
import tempfile
import time
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent
DATA_RAW = ROOT / "data_raw"

# --- GBA tile definitions ---------------------------------------------------
BASE_URL = "https://huggingface.co/datasets/zhu-xlab/GBA.ODbLPolygon/resolve/main"

TILES = [
    {
        "name": "e090_n25_e095_n20",
        "url": f"{BASE_URL}/asiawest/e090_n25_e095_n20.geojson",
        "cache": Path(
            os.environ.get(
                "GBA_TILE_WEST", "/tmp/gba_asiawest_e090_n25_e095_n20.geojson"
            )
        ),
    },
    {
        "name": "e095_n25_e100_n20",
        "url": f"{BASE_URL}/asiawest/e095_n25_e100_n20.geojson",
        "cache": Path(
            os.environ.get(
                "GBA_TILE_EAST", "/tmp/gba_asiawest_e095_n25_e100_n20.geojson"
            )
        ),
    },
]

AOI_PATH = DATA_RAW / "magway_city_aoi.geojson"
OUT = DATA_RAW / "magway_city_buildings.geojson"
OUT_GZ = DATA_RAW / "magway_city_buildings.geojson.gz"


def download_tile(tile: dict) -> None:
    """Download a GBA tile if not already cached. Prints cache info."""
    if tile["cache"].exists():
        size_mb = tile["cache"].stat().st_size / 1e6
        print(f"  Using cached tile: {tile['cache']} ({size_mb:.0f} MB)")
        return
    print(f"  Downloading tile {tile['name']} from HuggingFace...")
    tile["cache"].parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(tile["url"], tile["cache"])
        size_mb = tile["cache"].stat().st_size / 1e6
        print(f"  Downloaded {tile['name']}: {size_mb:.0f} MB")
    except Exception as e:
        print(f"  ERROR downloading {tile['name']}: {e}")
        raise


def clip_tile(
    tile_cache: Path, aoi_geom_3857, bbox_3857: tuple
) -> gpd.GeoDataFrame:
    """Read one tile with bbox prefilter + intersects predicate.

    Args:
        tile_cache: path to the GBA tile file
        aoi_geom_3857: Shapely geometry of AOI in EPSG:3857
        bbox_3857: bounding box tuple (minx, miny, maxx, maxy) in EPSG:3857

    Returns:
        GeoDataFrame in EPSG:3857 with buildings intersecting the AOI.
    """
    print(f"  Reading {tile_cache.name} with bbox prefilter...")
    gdf = gpd.read_file(tile_cache, bbox=bbox_3857, engine="pyogrio")
    if gdf.empty:
        print(f"    No features found in this tile for the AOI bbox")
        return gpd.GeoDataFrame()
    gdf = gdf.set_crs("EPSG:3857", allow_override=True)
    inside = gdf.loc[gdf.geometry.intersects(aoi_geom_3857)].copy()
    print(f"    {len(inside):,} features intersect the AOI")
    return inside


def main() -> None:
    t0 = time.time()

    # 1. Load AOI polygon, reproject to EPSG:3857, compute bbox
    print("[clip] Loading AOI polygon...")
    aoi = gpd.read_file(AOI_PATH)
    if aoi.crs != "EPSG:3857":
        aoi = aoi.to_crs("EPSG:3857")
    bbox_3857 = tuple(aoi.total_bounds)  # (minx, miny, maxx, maxy)
    aoi_geom = aoi.geometry.iloc[0]
    print(
        f"  AOI bbox in EPSG:3857: {bbox_3857[0]:.0f}, {bbox_3857[1]:.0f}, "
        f"{bbox_3857[2]:.0f}, {bbox_3857[3]:.0f}"
    )

    # 2. Download both tiles (idempotent)
    print("[clip] Checking/downloading GBA tiles...")
    for tile in TILES:
        download_tile(tile)

    # 3. Clip each tile
    print("[clip] Clipping tiles to AOI...")
    frames = []
    for tile in TILES:
        gdf = clip_tile(tile["cache"], aoi_geom, bbox_3857)
        if not gdf.empty:
            frames.append(gdf)

    if not frames:
        raise RuntimeError(
            "No buildings found in either GBA tile for the Magway City AOI"
        )

    # 4. Concatenate and deduplicate
    print("[clip] Concatenating and deduplicating...")
    combined = gpd.GeoDataFrame(
        pd.concat(frames, ignore_index=True), crs="EPSG:3857"
    )
    before = len(combined)
    if {"id", "source"}.issubset(combined.columns):
        combined = combined.drop_duplicates(subset=["id", "source"])
    after = len(combined)
    if before > after:
        print(f"  Deduplicated: {before} → {after} ({before - after} removed)")
    else:
        print(f"  No duplicates found: {after} total")

    # 5. Reproject to EPSG:4326, write plain GeoJSON
    print("[clip] Writing to GeoJSON...")
    combined_4326 = combined.to_crs("EPSG:4326")
    combined_4326.to_file(OUT, driver="GeoJSON", engine="pyogrio")
    size_mb = OUT.stat().st_size / 1e6
    print(f"  Wrote {OUT} ({size_mb:.1f} MB)")

    # 6. Gzip compress
    print("[clip] Gzip compressing...")
    with open(OUT, "rb") as f_in, gzip.open(OUT_GZ, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)
    OUT.unlink()  # Delete uncompressed version
    size_gz_mb = OUT_GZ.stat().st_size / 1e6
    print(f"  Wrote {OUT_GZ} ({size_gz_mb:.1f} MB)")
    print(f"[clip] Done in {time.time() - t0:.1f}s ({after:,} buildings)")


if __name__ == "__main__":
    main()
