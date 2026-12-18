"""Download the public SNAP graphs into data/ and check them against the copies used in the paper.

Run from the repository root:  python data/get_data.py [--skip-higgs]
Higgs-Twitter (about 150 MB compressed) is needed only for the scale test.
TwiBot-22 is not public: see data/README.md.
"""
import gzip
import hashlib
import os
import shutil
import sys
import urllib.request

BASE = "https://snap.stanford.edu/data/"
FILES = {  # target path: (SNAP file, sha256 of the decompressed file used in the paper)
    "data/email-Eu-core/email-Eu-core.txt":
        ("email-Eu-core.txt.gz", "23e0ca0bce21a053025e78f7e9691ac9210ae806a0689bd5edff3c3bac572d4c"),
    "data/soc-Epinions1/soc-Epinions1.txt":
        ("soc-Epinions1.txt.gz", "3e42b000e66cada74053ac7f8b24de291f9837264421dc2f3730b45cc58d17b1"),
    "data/soc-Slashdot0902/soc-Slashdot0902.txt":
        ("soc-Slashdot0902.txt.gz", "f503f1fea1caa322c10cd2c02bffbd8cac97834375c7cec30cdc8bf3bf2bb756"),
    "data/ego-Twitter/twitter_combined.txt":
        ("twitter_combined.txt.gz", "6bc15ae46e4e4e29c4d338366d188583690d8f0db8f9d6ad42f7f0826afeb4fa"),
    "data/higgs-twitter/higgs-social_network.edgelist":
        ("higgs-social_network.edgelist.gz", "750140b26a566551b9144f744a0342b3e12b9a3bac3e483ccb11883f9950e64d"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    skip_higgs = "--skip-higgs" in sys.argv
    ok = True
    for target, (name, digest) in FILES.items():
        if skip_higgs and "higgs" in target:
            continue
        if not os.path.exists(target):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            gz = target + ".gz"
            print(f"downloading {BASE + name}")
            urllib.request.urlretrieve(BASE + name, gz)
            with gzip.open(gz, "rb") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
        match = sha256(target) == digest
        ok &= match
        print(f"{'ok      ' if match else 'DIFFERS '} {target}")
    if not ok:
        print("\nA file differs from the copy used in the paper; SNAP may have changed it. Results may differ slightly.")


if __name__ == "__main__":
    main()
