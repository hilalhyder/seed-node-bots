"""Random-miss removal on rings that earn 3% follow-backs (rules: results/removal_random_test_plan.md).
Same code as removal_hard.py, but bots are caught in removal.py's random order.
Run:  python -I removal_random.py <edge list> <out csv> <reps> <samples>
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import removal_hard as rh                                  # adds the user's package folder first
import numpy as np


def random_order(A, n, rep):
    return n + np.random.default_rng([52, rep]).permutation(A.shape[0] - n)     # as removal.keepers


rh.bot_order = random_order
rh.ATT = [("farm", 20), ("ring+back@3", 5), ("ring+back@3", 20)]

if __name__ == "__main__":
    rh.main()
