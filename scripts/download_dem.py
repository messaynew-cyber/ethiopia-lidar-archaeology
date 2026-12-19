#!/usr/bin/env python3
"""Download Copernicus DEM GLO-30 tiles for a bbox (free, no auth, AWS open data bucket)."""
import os, sys, urllib.request, concurrent.futures

BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"

def tile_name(lat, lon):
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return "Copernicus_DSM_COG_10_%s%02d_00_%s%03d_00_DEM" % (ns, abs(lat), ew, abs(lon))

def fetch(tile, outdir):
    name = tile_name(*tile)
    url = BUCKET + "/" + name + "/" + name + ".tif"
    dest = os.path.join(outdir, name + ".tif")
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return "skip " + name
    tmp = dest + ".part"
    try:
        urllib.request.urlretrieve(url, tmp)
        os.rename(tmp, dest)
        return "ok   %s %dMB" % (name, os.path.getsize(dest)//1048576)
    except Exception as e:
        return "FAIL %s: %s" % (name, e)

def main():
    outdir = sys.argv[1]
    lat0, lat1, lon0, lon1 = [float(x) for x in sys.argv[2:6]]
    os.makedirs(outdir, exist_ok=True)
    tiles = [(la, lo) for la in range(int(lat0), int(lat1)+1) for lo in range(int(lon0), int(lon1)+1)]
    print("%d tiles" % len(tiles))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for res in ex.map(lambda t: fetch(t, outdir), tiles):
            print(res, flush=True)

if __name__ == "__main__":
    main()
