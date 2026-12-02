#!/usr/bin/env python3
"""Check that a modified image leaves the protected regions of the stock image untouched.

Usage: python3 -I tools/protected_check.py BASELINE.json STOCK.bin CANDIDATE.bin
BASELINE.json is a file from docs/baselines/ (for example DISPLAY_V0108_protected.json). It names the stock image's
SHA-256, its link base and a list of regions [start, end) in runtime addresses that boot, bank selection, the updater
and the flash driver depend on. The script
  1. checks that STOCK.bin has the SHA-256 the baseline was written for (addresses only hold for that image),
  2. checks that every region lies inside the image and that no two regions overlap,
  3. compares each region byte for byte between STOCK.bin and CANDIDATE.bin.
It prints one line per region and exits 0 if every region is identical, 1 if a region differs or CANDIDATE.bin is
shorter than a region, 2 if the baseline or the stock image is wrong. The idea is from the FTX-1 project's
protected.json baselines (github.com/SernRounder/ftx1_rev); this is our own implementation.

It only compares bytes. A patch can still break a protected function from outside (a changed callee, a hook in front
of it, a write to the registers listed under runtime_rules), so a pass is necessary, not sufficient.
"""
import hashlib
import json
import sys


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    with open(argv[0], encoding="utf-8") as fh:
        base = json.load(fh)
    with open(argv[1], "rb") as fh:
        stock = fh.read()
    with open(argv[2], "rb") as fh:
        cand = fh.read()

    digest = hashlib.sha256(stock).hexdigest()
    if digest != base["sha256"]:
        print(f"stock image {argv[1]}: SHA-256 {digest}, baseline expects {base['sha256']}")
        return 2
    link = int(base["link_base"], 16)
    regions = sorted((int(r["start"], 16), int(r["end"], 16), r["what"]) for r in base["regions"])
    prev_end = link
    for start, end, what in regions:
        if not (link <= start < end <= link + len(stock)):
            print(f"region 0x{start:08X}..0x{end:08X} is outside the image")
            return 2
        if start < prev_end:
            print(f"region 0x{start:08X}..0x{end:08X} overlaps the one before it")
            return 2
        prev_end = end

    bad = 0
    for start, end, what in regions:
        lo, hi = start - link, end - link
        if hi > len(cand):
            status = "CANDIDATE TOO SHORT"
            bad += 1
        elif stock[lo:hi] != cand[lo:hi]:
            first = next(i for i in range(lo, hi) if stock[i] != cand[i])
            status = f"DIFFERS (first at 0x{link + first:08X}, file offset 0x{first:X})"
            bad += 1
        else:
            status = "same"
        print(f"0x{start:08X}..0x{end:08X} {end - start:5d} B  {status}  {what.split(':')[0][:60]}")
    total = sum(e - s for s, e, _ in regions)
    print(f"{base['module']} {base['version']}: {len(regions)} regions, {total} bytes, {bad} changed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
