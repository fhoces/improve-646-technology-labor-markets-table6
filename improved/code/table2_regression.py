"""Link A: Table 2, column 4 (OLS, ten-year horizon, industry spillover, sector x year effects) and the
target ratio of the model's calibration, translated from the authors' Stata file Code/Regressions_Spillover.do.

Usage: python3 -I table2_regression.py <package_dir> <out_dir>
Writes <out_dir>/table2_col4.csv (one row per quantity) and prints it.
"""
import sys
import os
import numpy as np
import pandas as pd

F32 = np.float32


def drop_singletons(df, fe):
    """reghdfe drops groups of the absorbed effect with one observation (one effect: one pass is enough)."""
    n = df.groupby(fe)[fe].transform("size")
    return df[n > 1]


def within(df, cols, fe):
    """Subtract group means (double precision)."""
    out = {}
    g = df.groupby(fe)
    for c in cols:
        x = df[c].astype(np.float64)
        out[c] = x - g[c].transform(lambda s: s.astype(np.float64).mean())
    return pd.DataFrame(out, index=df.index)


def ols_twoway(df, y, xs, fe, clusters):
    d = within(df, [y] + xs, fe)
    Y = d[y].to_numpy()
    X = d[xs].to_numpy()
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ Y)
    e = Y - X @ b
    N = len(Y)
    n_fe = df[fe].nunique()
    K = len(xs) + n_fe - 1  # regressors plus absorbed degrees of freedom (no constant reported)
    U = X * e[:, None]

    def meat(keys):
        s = pd.DataFrame(U).groupby(keys.to_numpy()).sum().to_numpy()
        return s.T @ s, s.shape[0]

    c1, c2 = clusters
    M1, G1 = meat(df[c1])
    M2, G2 = meat(df[c2])
    inter = df[c1].astype(str) + "_" + df[c2].astype(str)
    M12, G12 = meat(inter)
    q = (N - 1) / (N - K)
    # each part with its own G/(G-1) (frozen choice 6f)
    V_own = XtX_inv @ (M1 * G1 / (G1 - 1) + M2 * G2 / (G2 - 1) - M12 * G12 / (G12 - 1)) @ XtX_inv * q
    # variant: one factor with the smaller number of clusters (diagnostic only)
    Gm = min(G1, G2)
    V_min = XtX_inv @ (M1 + M2 - M12) @ XtX_inv * q * Gm / (Gm - 1)
    tss = ((Y - Y.mean()) ** 2).sum()
    r2_within = 1 - (e ** 2).sum() / tss
    return dict(b=b, se=np.sqrt(np.diag(V_own)), se_min=np.sqrt(np.abs(np.diag(V_min))), N=N,
                r2_within=r2_within, G=(G1, G2), n_fe=n_fe)


def main(pkg, out_dir):
    path = os.path.join(pkg, "Data", "DataPanel_IndOcc.dta")
    if not os.path.exists(path):
        sys.exit(f"input missing: {path}")
    r = pd.read_stata(path, convert_categoricals=False)
    r["perwt_2"] = r["perwt_weight"].astype(F32)               # gen perwt_2 = perwt_weight (float)
    r["fe"] = r["ind2d"].astype("float64").astype(str) + "#" + r["year"].astype(str)  # ind2d#year
    s, d, g = "s_95_10y", "d_95_10y", "ind_patent_growth10"

    base = r[(r["valid_10"] == 1) & (r["year"] >= 1910)]

    # First regression of the do-file: its sample sets the standard deviations used for standardization.
    need1 = ["gemp10", s, d, "perwt_2", "ind2d", "occcode", "ind1950"]
    s1 = drop_singletons(base.dropna(subset=need1), "fe")
    sd_s = F32(s1[s].astype(np.float64).std(ddof=1))
    sd_d = F32(s1[d].astype(np.float64).std(ddof=1))
    sd_g = F32(s1[g].dropna().astype(np.float64).std(ddof=1))

    r["meanE"] = ((r[s].astype(np.float64) / np.float64(sd_s)).astype(F32).astype(np.float64) / 100).astype(F32)
    r["dispE"] = ((r[d].astype(np.float64) / np.float64(sd_d)).astype(F32).astype(np.float64) / 100).astype(F32)
    r["spill"] = (r[g].astype(np.float64) / np.float64(sd_g) / 100).astype(F32)

    base = r[(r["valid_10"] == 1) & (r["year"] >= 1910)]
    need = ["gemp10", "meanE", "dispE", "spill", "perwt_2", "ind2d", "occcode", "ind1950"]
    smp = drop_singletons(base.dropna(subset=need), "fe")

    std = ols_twoway(smp, "gemp10", ["meanE", "dispE", "spill", "perwt_2"], "fe", ("occcode", "ind1950"))
    raw = ols_twoway(smp, "gemp10", [s, d, g, "perwt_2"], "fe", ("occcode", "ind1950"))
    ratio = raw["b"][0] / np.sqrt(raw["b"][1])
    # test 8d: without the concentration regressor
    nod = ols_twoway(smp, "gemp10", ["meanE", "spill", "perwt_2"], "fe", ("occcode", "ind1950"))

    rows = [
        ("N", std["N"]), ("groups_ind2d_x_year", std["n_fe"]),
        ("clusters_occcode", std["G"][0]), ("clusters_ind1950", std["G"][1]),
        ("sd_s_95_10y", float(sd_s)), ("sd_d_95_10y", float(sd_d)), ("sd_ind_patent_growth10", float(sd_g)),
        ("b_meanE", std["b"][0]), ("se_meanE", std["se"][0]), ("se_meanE_minG", std["se_min"][0]),
        ("b_dispE", std["b"][1]), ("se_dispE", std["se"][1]), ("se_dispE_minG", std["se_min"][1]),
        ("b_spill", std["b"][2]), ("se_spill", std["se"][2]), ("se_spill_minG", std["se_min"][2]),
        ("r2_within", std["r2_within"]),
        ("raw_b_s_95_10y", raw["b"][0]), ("raw_b_d_95_10y", raw["b"][1]), ("raw_b_ind_patent_growth10", raw["b"][2]),
        ("raw_ratio_beta_over_sqrt_gamma", ratio),
        ("test8d_b_meanE_without_dispE", nod["b"][0]),
    ]
    os.makedirs(out_dir, exist_ok=True)
    out = pd.DataFrame(rows, columns=["quantity", "value"])
    out.to_csv(os.path.join(out_dir, "table2_col4.csv"), index=False, float_format="%.10g")
    print(out.to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
