"""Check the SHA-256 hashes recorded in the plan files (results/*_plan.md) against the files in this repository.

Run from the repository root:  python verify_hashes.py

Each plan lists hashes written before its run, either as "<hash> *<path>" (sha256sum output) or "<path>  <hash>".
A code or data file matches if its current bytes give the recorded hash. A plan that hashed itself, or "the rules
above", was hashed before its results were appended, so it matches if some leading part of the file, ending at a
line break, gives the recorded hash; the script prints the last line of that part.
Hashes of data files that are not distributed here (data/...) are reported as not checkable.
"""
import glob
import hashlib
import os
import re
import sys

HEX = re.compile(r"\b[0-9a-f]{64}\b")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def prefix_match(path, target):
    b = open(path, "rb").read()
    for i in range(1, len(b) + 1):
        if b[i - 1:i] == b"\n" or i == len(b):
            for cand in (b[:i], b[:i].replace(b"\r\n", b"\n")):
                if sha(cand) == target:
                    return b[:i].decode("utf8", "replace").splitlines()[-1].strip()
    return None


def main():
    bad = unchecked = good = 0
    for plan in sorted(glob.glob("results/*plan*.md")):
        rows = []
        for line in open(plan, encoding="utf8"):
            h = HEX.findall(line)
            if len(h) != 1:
                continue
            rest = line.replace(h[0], " ").replace("*", " ").split()
            path = next((t for t in rest if "/" in t or "\\" in t), None)
            rows.append((h[0], path.replace("\\", "/") if path else None, line.strip()[:60]))
        if not rows:
            continue
        print(f"\n{plan}")
        for h, path, line in rows:
            if path and os.path.exists(path) and sha(open(path, "rb").read()) == h:
                print(f"  ok        {path}")
                good += 1
            elif path is None or os.path.normpath(path) == os.path.normpath(plan):
                last = prefix_match(plan, h)
                if last is not None:
                    print(f"  ok        plan text up to: {last[:70]}")
                    good += 1
                else:
                    print(f"  MISMATCH  {line}")
                    bad += 1
            elif not os.path.exists(path):
                print(f"  not here  {path}")
                unchecked += 1
            else:
                print(f"  MISMATCH  {path}")
                bad += 1
    print(f"\n{good} hashes match, {bad} do not, {unchecked} refer to files not distributed here.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
