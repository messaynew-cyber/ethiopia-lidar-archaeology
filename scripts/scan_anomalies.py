#!/usr/bin/env python3
"""Anomaly scan v2 — robust for steep mountain terrain (Lalibela / Aksum).

Approach: instead of raw residual (which is dominated by slope), detrend with
a local PLANE fit so cliff faces don't swamp the signal. Then look for
compact positive deviations from the plane + measure "terrace-ness".
"""
import sys, os, json
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from scipy import ndimage

def load_dem(paths, bbox):
    lon0, lat0, lon1, lat1 = bbox
    best = None
    for p in sorted(paths):
        with rasterio.open(p) as ds:
            b = ds.bounds
            if b.right < lon0 or b.left > lon1 or b.top < lat0 or b.bottom > lat1:
                continue
            win = from_bounds(max(lon0, b.left), max(lat0, b.bottom),
                              min(lon1, b.right), min(lat1, b.top), ds.transform)
            arr = ds.read(1, window=win)
            tr = ds.window_transform(win)
            if best is None or arr.size > best[0].size:
                best = (arr.astype("float32"), tr)
    if best is None:
        raise SystemExit("no tiles")
    return best

def hillshade(dem, res_m, az=315.0, alt=45.0):
    azr, altr = np.deg2rad(az), np.deg2rad(alt)
    gy, gx = np.gradient(dem, res_m)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(np.sin(altr)*np.cos(slope) + np.cos(altr)*np.sin(slope)*np.cos(azr - aspect), 0, 1)

def main():
    demdir, outbase = sys.argv[1], sys.argv[2]
    bbox = [float(x) for x in sys.argv[3:7]]
    paths = [os.path.join(demdir, f) for f in os.listdir(demdir) if f.endswith(".tif")]
    dem, tr = load_dem(paths, bbox)
    lat_c = (tr.f + dem.shape[0]*tr.e) * 0.5
    res_y = abs(tr.e)*111320.0
    res_x = abs(tr.a)*111320.0*np.cos(np.deg2rad(lat_c))
    print("shape", dem.shape, "res_m", round(res_x,1), round(res_y,1))

    # normalise pixel size to square metres grid (keeps filters isotropic)
    dem_img = dem

    # 1) PLANE-TREND removal with big window: kills the regional slope/cliff
    k = 41
    win_mean = ndimage.uniform_filter(dem_img, k, mode="nearest")
    # rough plane tilt estimate from smoothed gradient
    gy, gx = np.gradient(win_mean, res_y, res_x)
    yy, xx = np.mgrid[0:dem_img.shape[0], 0:dem_img.shape[1]]
    # local plane prediction at each pixel using local gradient * offset (small)
    # simpler and stable: high-pass = dem - median-filtered dem (median kills cliffs)
    med = ndimage.median_filter(dem_img, size=15, mode="nearest")
    hp = dem_img - med
    print("hp pct", np.round(np.percentile(hp, [1,50,99,99.9,100]),1))

    # 2) "terrace" score: flat-ish patches with sharp STEP edges around them
    #    gradient magnitude
    gy2, gx2 = np.gradient(dem_img, res_y, res_x)
    gmag = np.hypot(gx2, gy2)
    flat = ndimage.uniform_filter((gmag < np.percentile(gmag, 55)).astype("float32"), 11)
    edge = ndimage.uniform_filter((gmag > np.percentile(gmag, 90)).astype("float32"), 11)

    score = np.clip(hp, 0, None) * (flat**1.5) * (edge**1.5)
    print("score pct", np.round(np.percentile(score, [99, 99.5, 99.9]), 3))

    thr = np.percentile(score, 99.5)
    cand = score > thr
    lab, n = ndimage.label(cand)
    sizes = ndimage.sum(cand, lab, range(1, n+1))
    coms = ndimage.center_of_mass(cand, lab, range(1, n+1))
    out = []
    for i, (s, (cy, cx)) in enumerate(zip(sizes, coms), 1):
        if s < 3: continue
        lon = tr.c + tr.a*(cx+0.5); lat = tr.f + tr.e*(cy+0.5)
        p = float(score[lab == i].max())
        out.append({"id": int(i), "lon": round(lon,5), "lat": round(lat,5),
                    "px": int(s), "cy": int(cy), "cx": int(cx),
                    "score": round(p,2)})
    out.sort(key=lambda d: -d["score"])
    print("candidates:", len(out))
    for c in out[:20]: print(c)
    json.dump(out, open(outbase+".json","w"), indent=1)

    from PIL import Image
    hs = hillshade(dem_img, res_x)
    gray = (hs*255).astype("uint8")
    rgb = np.dstack([gray,gray,gray]).copy()
    for c in out[:20]:
        r = 10
        for ang in np.linspace(0, 2*np.pi, 90):
            y = int(c["cy"] + r*np.sin(ang)); x = int(c["cx"] + r*np.cos(ang))
            if 0<=y<rgb.shape[0] and 0<=x<rgb.shape[1]: rgb[y,x] = (255,40,40)
    Image.fromarray(rgb).save(outbase+".png")
    print("wrote", outbase+".png")

if __name__ == "__main__":
    main()
