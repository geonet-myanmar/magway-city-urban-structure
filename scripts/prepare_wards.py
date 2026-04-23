"""Step 2 — extract Magway City ward polygons (admin-4 level).

Reads mmr_admin4.geojson from the admin-boundaries zip, filters to wards
that spatially intersect the Magway City AOI, renames adm4_* columns to
adm3_* (to match the pipeline's column-name contract), and writes a minimal
GeoJSON used by every downstream step.
"""

from __future__ import annotations

import geopandas as gpd

from scripts import config as C
from scripts.io_utils import extract_admin_layer


KEEP_COLS = [
    "adm3_pcode",
    "adm3_name",
    "adm3_name1",
    "area_sqkm",
    "center_lat",
    "center_lon",
    "geometry",
]


def build_wards() -> gpd.GeoDataFrame:
    """Extract admin4 (ward) boundaries from MIMU zip and clip to Magway AOI.

    Returns:
        GeoDataFrame of wards with columns renamed to adm3_* for pipeline compatibility.
    """
    print("[wards] Extracting admin4 from MIMU zip...")
    admin4_path = extract_admin_layer(
        C.ADMIN_ZIP, "mmr_admin4.geojson", C.DATA_PROCESSED
    )
    gdf = gpd.read_file(admin4_path)  # EPSG:4326
    print(f"[wards] Loaded {len(gdf):,} total admin-4 features")

    # Drop features with null adm4_pcode (6 known nulls in the dataset)
    before_filter = len(gdf)
    gdf = gdf[gdf["adm4_pcode"].notna()].copy()
    print(
        f"[wards] Dropped {before_filter - len(gdf)} features with null pcode"
    )

    # Spatial intersection with AOI
    print("[wards] Filtering to AOI bounds...")
    aoi = gpd.read_file(C.AOI_GEOJSON)
    joined = gpd.sjoin(
        gdf, aoi[["geometry"]], how="inner", predicate="intersects"
    )
    wards = gdf.loc[joined.index.unique()].copy()
    print(f"[wards] Found {len(wards)} wards intersecting the AOI")

    # Rename adm4_* columns to adm3_* for pipeline contract.
    # Drop any pre-existing adm3_* columns first to avoid duplicate labels.
    wards = wards.drop(
        columns=[c for c in ["adm3_pcode", "adm3_name", "adm3_name1"] if c in wards.columns]
    )
    wards = wards.rename(
        columns={
            "adm4_pcode": "adm3_pcode",
            "adm4_name": "adm3_name",
            "adm4_name1": "adm3_name1",
        }
    )

    # Keep only required columns (guard for optional ones)
    wards = wards[[c for c in KEEP_COLS if c in wards.columns]]
    wards = wards.sort_values("adm3_pcode").reset_index(drop=True)
    return wards


def main() -> None:
    C.ensure_dirs()
    wards = build_wards()
    wards.to_file(C.TOWNSHIPS_GEOJSON, driver="GeoJSON")
    print(f"[wards] wrote {len(wards)} wards to {C.TOWNSHIPS_GEOJSON}")
    print(wards.drop(columns="geometry").to_string(index=False))


if __name__ == "__main__":
    main()
