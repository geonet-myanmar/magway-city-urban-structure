# Magway City — Ward-level Urban Structure

Open, reproducible geospatial analysis of building footprints across the wards of **Magway City, Myanmar**. Outputs include:

- ward-level urban-structure indicators (density, built-up ratio, footprint-size distribution, shape metrics)
- static PNG maps and charts
- interactive Leaflet/Folium maps
- a self-contained static website in `docs/` that can be served via **GitHub Pages**

**Live site:** https://geonet-myanmar.github.io/magway-city-urban-structure/

---

## Quick Start

Requires Python 3.10+.

```bash
git clone https://github.com/geonet-myanmar/magway-city-urban-structure
cd magway-city-urban-structure
pip install -r requirements.txt

python clip_magway.py          # fetch building footprints from GlobalBuildingAtlas (one-time)
python run_all.py              # full analysis pipeline (~1 min after data)
```

Or run individual steps:

```bash
python -m scripts.prepare_wards
python -m scripts.audit_data
python -m scripts.spatial_join
python -m scripts.compute_indicators
python -m scripts.make_charts
python -m scripts.make_maps
python -m scripts.make_interactive_map
python -m scripts.build_site
```

---

## Pipeline

| Step | Script | Reads | Writes |
|------|--------|-------|--------|
| 1 | `prepare_wards` | admin-4 layer (MIMU zip) + AOI | `data_processed/magway_wards.geojson` |
| 2 | `audit_data` | buildings + wards | `data_processed/audit_report.json` |
| 3 | `spatial_join` | buildings + wards | `data_processed/buildings_with_township.parquet` |
| 4 | `compute_indicators` | joined parquet | `outputs/tables/*.csv`, enriched wards geojson |
| 5 | `make_charts` | summary tables | `outputs/charts/*.png` |
| 6 | `make_maps` | enriched wards, buildings | `outputs/maps/*.png` |
| 7 | `make_interactive_map` | enriched wards, buildings | `docs/interactive/*.html` |
| 8 | `build_site` | charts, maps, tables | `docs/index.html`, `docs/assets/...` |

All spatial operations use **EPSG:32646 (UTM 46N)**, metres — a single metric CRS for every area, length, and shape measurement in the city.

---

## Data Sources

- **Building footprints** — clipped from [GlobalBuildingAtlas](https://github.com/zhu-xlab/GlobalBuildingAtlas) tiles `asiawest/e090_n25_e095_n20` and `asiawest/e095_n25_e100_n20`, a merge of OpenStreetMap (© OSM contributors, ODbL) and Microsoft Building Footprints (ODbL). Every feature carries a `source` attribute of `osm` or `ms`.
- **Ward boundaries (admin-4)** — MIMU / UN OCHA Myanmar common operational datasets, filtered to wards intersecting the Magway City AOI.

The AOI (area of interest) is defined as: lon 94.884453–95.017490, lat 20.106234–20.211784 (EPSG:4326).

---

## Indicators

Per ward, `outputs/tables/township_summary.csv` contains:

| column | meaning |
|--------|---------|
| `adm3_pcode`, `adm3_name` | ward identifier |
| `township_area_km2` | area (km²) computed in EPSG:32646 |
| `building_count` | number of footprints whose centroid falls inside |
| `total_builtup_area_m2` / `_km2` | sum of footprint areas |
| `mean_/median_/min_/max_/std_building_area_m2` | footprint-size stats |
| `building_density_per_km2` | buildings / km² |
| `builtup_ratio` | built-up area / ward area (0–1) |
| `builtup_area_per_km2` | built-up m² / km² |
| `mean_compactness_pp` | Polsby-Popper (4π·A/P²); 1 = circle |
| `mean_mrr_fill` | footprint area / min-rotated-rectangle area |
| `mean_mrr_elongation` | MRR short-side / long-side |
| `share_footprint_ge_1000m2` | share of footprints ≥ 1000 m² |

Size-class breaks (m²): `30 / 80 / 200 / 1000` → *very small, small, medium, large, very large* (see `scripts/config.py` for justification).

---

## GitHub Pages Deployment

The `docs/` folder is a fully static, self-contained site — no build step, no runtime dependencies.

### To enable GitHub Pages:

1. Go to your GitHub repository **Settings** → **Pages**
2. Under "Build and deployment", select:
   - **Source:** Deploy from a branch
   - **Branch:** `main`
   - **Folder:** `/docs`
3. Click **Save**. Site will be live at `https://geonet-myanmar.github.io/magway-city-urban-structure/` within 1–2 minutes.

The interactive maps use the Leaflet CDN, so they render directly from GitHub Pages with no backend required.

---

## Licenses

- **Code** — MIT (see `LICENSE`).
- **Derived data** — ODbL 1.0, inherited from GBA / OSM / Microsoft. Any redistribution must preserve attribution and share-alike.
- **Admin boundaries** — MIMU terms, redistributed unchanged.

---

## Citation

If you use this dataset or the derived indicators, please cite the upstream GBA project:

> Sun, X., Zhu, X. X., et al. *GlobalBuildingAtlas: A global building dataset with AI-derived polygons, heights, and LoD1 3D models.* https://github.com/zhu-xlab/GlobalBuildingAtlas
