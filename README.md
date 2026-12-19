# 🇪🇹 ethiopia-lidar-archaeology

AI-assisted archaeological **anomaly detection** over open elevation data —
Lalibela & Aksum, Ethiopia.

> Inspired by Pietro Miotti's "vibe archaeology" run (48 agents, NASA GEDI lidar,
> Maya lowlands, 72 h). This is the same *pipeline idea* applied to a landscape
> that has **no public airborne lidar at all** — so it runs on open DEMs instead.

## What this is — and what it isn't

It is a **candidate generator**. It finds terrain shapes that *look* human-made
(compact raised platforms, terrace-like flat patches with sharp edges) and ranks
them. It does **not** confirm ruins. A blob on a 30 m DEM is not a city. Anything
here needs a human, a ground survey, or an expensive flight before it means
anything.

## Data (all free, no login)

| Source | What | Resolution | URL |
|---|---|---|---|
| Copernicus DEM GLO-30 | DSM elevation, AWS open bucket | 30 m (1 arcsec) | `s3://copernicus-dem-30m` |
| NASA GEDI | spaceborne lidar footprints | ~25 m circles | earthdata.nasa.gov (login) |
| Sentinel-1 SAR | radar backscatter (sees under canopy) | 10 m | Copernicus Data Space |
| CORONA KH-4/7 | declassified 1960s spy imagery | ~2 m | USGS EarthExplorer |

The Copernicus bucket needs no credentials:
`https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N12_00_E039_00_DEM/...tif`

## Pipeline

1. `scripts/download_dem.py` — fetch tiles for a bbox (parallel, resumable)
2. `scripts/scan_anomalies.py` — hillshade + anomaly scoring + PNG/JSON output
3. Inspect the PNG, cross-check candidates against published site registers

### Scoring method (v2)

Naive "elevation minus blurred elevation" fails in mountains — cliffs dominate.
v2 uses:

- **median high-pass** (`dem − median_filter(dem, 15)`) — kills regional slope,
  keeps compact bumps
- **flatter-ness** — local share of low-gradient pixels (ruins sit on chosen flat ground)
- **edge-ness** — local share of high-gradient pixels (walls/terraces have edges)
- `score = highpass⁺ × flatness^1.5 × edgeness^1.5`

Candidates = components above the 99.5th percentile of score, filtered to ≥3 px.

## Results — Lalibela (2026-12-19)

AOI: 38.9–39.2 E, 11.9–12.2 N (720 × 721 px at ~31 m)

- **132 candidates** from 99.5th-percentile threshold
- Top 5 by score:

| lon | lat | score | px |
|---|---|---|---|
| 39.13426 | 12.14602 | 6.81 | 51 |
| 39.19990 | 12.10862 | 6.71 | 11 |
| 39.07216 | 12.08878 | 5.54 | 34 |
| 39.16505 | 12.16269 | 4.92 | 48 |
| 39.06429 | 12.01089 | 4.87 | 39 |

Output: `out/lalibela_hillshade_candidates.png` (red rings), `out/lalibela_candidates.json`

⚠️ Honest assessment: on a 30 m DEM this is **noisy terrain data**, not lidar.
The Lalibela massif is a deeply incised plateau — most of these will be
cliff-edge artefacts. The value is in the *ranking*, not the list.

## Next

- Aksum AOI (14.1 N, 38.7 E) — same pipeline
- Add Sentinel-1 SAR backscatter anomaly layer
- CORONA imagery cropmark detection (the thing that actually works without lidar)
- Cross-reference candidates against `Sites of Ethiopia` / INAH-style registers

## Licence

Code MIT. Data: Copernicus DEM © ESA/Airbus (Copernicus licence, free use with
attribution). Do not treat any output as a verified archaeological site.

## Results — Aksum (2026-12-19)

AOI: 38.6–38.9 E, 14.0–14.3 N (~0.3° × 0.3°, ~1000 px wide)

- **271 candidates** at the same 99.5th-percentile threshold
- Top 5:

| lon | lat | score | px |
|---|---|---|---|
| 38.67864 | 14.11737 | 3.26 | 43 |
| 38.77143 | 14.21028 | 2.99 | 131 |
| 38.61306 | 14.20619 | 2.91 | 72 |
| 38.64443 | 14.06511 | 2.84 | 83 |
| 38.61548 | 14.0... | 2.8 | — |

Output: `out/aksum_hillshade_candidates.png`, `out/aksum_candidates.json`

Scores are **lower** than Lalibela's (3.26 vs 6.81) because Aksum sits on much
gentler terrain — the anomaly signal is weaker, and the DEM resolution (30 m)
is coarser than the Aksum stelae field itself (~1 km across).

---

## Validation — do the candidates mean anything?

We tested this properly. For each candidate we measured the distance to the
nearest known heritage site from OpenStreetMap (Lalibela: 24 features, Aksum:
36), then compared against a null model of random points drawn from the same
bounding box.

**Result: the candidate generator is NOT enriched for known sites. It is
anti-enriched in Aksum.**

### Lalibela (AOI 38.9–39.2 E, 11.9–12.2 N)

| threshold | candidates | random | lift |
|---|---|---|---|
| within 500 m | 2.3% | 1.8% | **×1.29** |
| within 1 km | 5.3% | 6.7% | ×0.79 |
| within 2 km | 6.8% | 24.4% | ×0.28 |

Median nearest-site distance: candidates **8830 m**, random 3146 m.

### Aksum (AOI 38.6–38.9 E, 14.0–14.3 N)

| threshold | candidates | random | lift |
|---|---|---|---|
| within 500 m | 1.5% | 2.7% | ×0.54 |
| within 1 km | 3.3% | 10.2% | ×0.33 |
| within 2 km | 6.6% | 34.0% | ×0.20 |

Adjacent sites. The high-scoring candidates in Aksum sit **far from the
monuments** — they are hilltops and isolated bumps, not urban archaeology.

### What that means

The scorer finds *sharp, flat-topped, isolated bumps in rough terrain*. Known
archaeological sites are not bumps — they cluster along river valleys and
plateaus. So the algorithm is measuring the wrong thing, and it's telling us
so, which is the honest result.

This is the calibration Miotti's run never did: he reported a rediscovered
site, which is necessarily cherry-picked. The statistically interesting
question — *does the pipeline find real sites at a rate above chance?* — has
to be asked against a null model, and here the answer is no.

The pipeline is still useful as a candidate generator for **unpublished**
sites (where there is no register to test against), but these numbers cannot
be quoted as evidence of detection.

---

## CORONA / declassified imagery — what we found

- USGS EarthExplorer hosts Declassified 1 (CORONA KH-1 to KH-4B, 1960–72) and
  requires an EROS account for both download and the M2M API. No tokenless
  route.
- An open, browsable index of declassified scenes exists at
  `spacefromspace.com` (1,012 footprints, GeoJSON at
  `github.com/harryspacefromspace/sfs-map-data`), but Ethiopia coverage in it
  is **2 scenes** — Addis Ababa (KH-9, 1979-05-14) and Metser, South Omo
  (KH-9, 1975-01-12). **No Lalibela, no Aksum.**
- Conclusion: CORONA cropmark work needs a USGS account, and even then
  coverage for our two targets has to be searched per-frame on EarthExplorer.

## Sentinel-1 SAR

The Copernicus Data Space STAC index (stac.dataspace.copernicus.eu) is open and
returns S1 GRD items over both AOIs (e.g. `S1D_IW_GRDH_1SDV_20261219T031600`
coverage over Lalibela). The actual asset download is OIDC-gated: anonymous
OAuth `client_credentials` returns 401. Needs a free CDSE account.

So: **three data sources, three auth walls** — NASA GEDI (Earthdata login),
CDSE Sentinel-1 (CDSE login), USGS CORONA (EROS login). Nothing open left at
the resolution that matters. That's the real state of this field.

## Files

- `scripts/validate.py` — the null-model test
- `out/validation.json` — full numbers
- `out/osm_sites.json` — 60 heritage features pulled from Overpass
