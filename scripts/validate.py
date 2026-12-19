#!/usr/bin/env python3
"""Validate DEM anomaly candidates against known heritage sites (OSM).

For every candidate we measure the distance to the nearest known site and
report a distribution. If the scorer were finding real things, candidates
should cluster near known sites MORE than random points do. That comparison
is the actual test.
"""
import json, math, sys

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

def main():
    cands_path, sites_path, label = sys.argv[1], sys.argv[2], sys.argv[3]
    cands = json.load(open(cands_path))
    sites = json.load(open(sites_path))[label]
    site_pts = [(s[0], s[1]) for s in sites]
    # dedupe near-identical OSM nodes (stelae are metres apart)
    print("candidates:", len(cands), "| known sites:", len(site_pts))

    def nearest(c):
        return min(haversine(c["lat"], c["lon"], la, lo) for la, lo in site_pts)

    cand_d = [nearest(c) for c in cands]
    cand_d.sort()
    # NULL MODEL: random points in the same bbox
    import random
    random.seed(42)
    lats = [c["lat"] for c in cands]; lons = [c["lon"] for c in cands]
    box = (min(lats), max(lats), min(lons), max(lons))
    null = []
    for _ in range(len(cands)*20):
        la = random.uniform(box[0], box[1]); lo = random.uniform(box[2], box[3])
        null.append(min(haversine(la, lo, sla, slo) for sla, slo in site_pts))
    null.sort()

    import statistics as st
    print("candidate nearest-site distance (m): median %.0f mean %.0f p10 %.0f" %
          (st.median(cand_d), st.mean(cand_d), cand_d[len(cand_d)//10]))
    print("NULL      nearest-site distance (m): median %.0f mean %.0f p10 %.0f" %
          (st.median(null), st.mean(null), null[len(null)//10]))

    # fraction within 500 m / 1 km / 2 km
    for r in (250, 500, 1000, 2000):
        fc = sum(1 for d in cand_d if d <= r)/len(cand_d)
        fn = sum(1 for d in null if d <= r)/len(null)
        print("  within %4dm: candidates %.1f%% | random %.1f%% | lift x%.2f" %
              (r, fc*100, fn*100, (fc/fn if fn else float('inf'))))

if __name__ == "__main__":
    main()
