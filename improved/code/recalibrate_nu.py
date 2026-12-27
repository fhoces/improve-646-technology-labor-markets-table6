"""Check 7e (optional): the value of nu at which the model's own regression ratio (the authors' block at the end of
their main script, type 1) equals the ratio of Link A. Linear interpolation between two model runs that bracket it.

Usage: python3 -I recalibrate_nu.py <linkA_csv> <model_ratio_file_1> <model_ratio_file_2> [<more files>]
Each model ratio file is written by driver.m (outputs/model_ratio_type1.txt).
"""
import sys
import numpy as np
import pandas as pd

if len(sys.argv) < 4:
    sys.exit(__doc__)
a = pd.read_csv(sys.argv[1]).set_index("quantity")["value"]
target = float(a["raw_ratio_beta_over_sqrt_gamma"])
pts = sorted((float(r["nu"].iloc[0]), float(r["model_ratio"].iloc[0])) for r in (pd.read_csv(f) for f in sys.argv[2:]))
for nu, ratio in pts:
    print(f"nu {nu:.4f}: model ratio {ratio:.7f}")
(n1, r1), (n2, r2) = pts[0], pts[-1]
inside = min(r1, r2) <= target <= max(r1, r2)
nu_star = n1 + (target - r1) * (n2 - n1) / (r2 - r1)
print(f"Link A ratio {target:.7f}; the line through nu {n1} and {n2} meets it at nu* = {nu_star:.4f}"
      f" ({'inside' if inside else 'outside'} the bracket); rounds to {round(nu_star, 2):.2f} (paper: 4.63);"
      f" {'PASS' if round(nu_star, 2) == 4.63 else 'FAIL'} by the frozen rule")
