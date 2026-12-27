"""Checks: our outputs against the authors' result files (named in advance in log/frozen.txt).

Usage: python3 -I compare.py <inputs_dir> <out_dir>
Writes <out_dir>/checks.txt and returns a non-zero exit code if the main check fails.
"""
import sys
import os
import numpy as np
import pandas as pd

SCEN = ["baseline", "baseline_no_product", "eloundou_baseline", "baseline_with_spill"]
ROWS = ["HighMinusLowEduc", "ManageMinusMiddle", "SaleProfMinusMiddle", "ClericalTechMinusMiddle", "HighMinusLowFemale"]
COLS = ["Baseline", "DropProduct", "Eloundou", "AddSpillovers"]


def need(p):
    if not os.path.exists(p):
        sys.exit(f"input missing: {p}")
    return p


def main(inp, out):
    pkg = os.path.join(inp, "pkg")
    lines = []
    ok_all = {}

    def check(name, ours, theirs, passed, note=""):
        lines.append(f"{'PASS' if passed else 'FAIL'}\t{name}\tours={ours}\tauthors={theirs}\t{note}")
        ok_all[name] = passed

    # ---- Link A: Table 2 column 4 and TargetCoeffs ----
    a = pd.read_csv(need(os.path.join(out, "linkA", "table2_col4.csv"))).set_index("quantity")["value"]
    tc = pd.read_csv(need(os.path.join(pkg, "Data", "ModelData", "TargetCoeffs.csv"))).set_index("label")
    t2 = pd.read_csv(need(os.path.join(pkg, "Results", "Table2_IndControlandInnovationSpill.csv")), header=None, names=range(9), dtype=str)
    panelA = t2.iloc[:t2.index[t2[0] == "B. IV"][0]]

    def printed(label_row_offset, label):
        i = panelA.index[panelA[0].fillna("").str.strip() == label.strip()][0] + label_row_offset
        txt = panelA.loc[i, 4]
        return float(txt.replace("*", "").replace(",", ""))

    tr = float(tc.loc["Ratio 10yr", "OLS"])
    tz = float(tc.loc["Z 10yr", "OLS"])
    check("A1 ratio beta/sqrt(gamma) vs TargetCoeffs 'Ratio 10yr' OLS (rel. diff < 0.5%)",
          f"{a['raw_ratio_beta_over_sqrt_gamma']:.7f}", f"{tr:.7f}", abs(a['raw_ratio_beta_over_sqrt_gamma'] / tr - 1) < 0.005)
    check("A2 raw spill coefficient vs TargetCoeffs 'Z 10yr' OLS (rel. diff < 0.5%)",
          f"{a['raw_b_ind_patent_growth10']:.7f}", f"{tz:.7f}", abs(a['raw_b_ind_patent_growth10'] / tz - 1) < 0.005)
    n_printed = int(panelA.loc[panelA.index[panelA[0] == "N"][0], 4].replace(",", ""))
    check("A3 N of Table 2 col 4", int(a["N"]), n_printed, int(a["N"]) == n_printed)
    for lab, key in [(" Mean Task Exposure", "meanE"), ("Concentration in Task Exposure", "dispE"), ("Industry Spillover", "spill")]:
        pb, ps = printed(0, lab), printed(1, lab)
        b, se, se2 = a[f"b_{key}"], a[f"se_{key}"], a[f"se_{key}_minG"]
        digits_b = len(panelA.loc[panelA.index[panelA[0].fillna('').str.strip() == lab.strip()][0], 4].replace('*', '').split('.')[1])
        check(f"A4 Table 2 col 4 coefficient {key} rounds to printed", f"{b:.4f}", pb, round(b, digits_b) == pb)
        check(f"A5 Table 2 col 4 s.e. {key}, frozen rule (own G per part), rounds to printed", f"{se:.4f}", ps, round(se, 2) == ps)
        lines.append(f"DIAG\tA5b s.e. {key}, reghdfe-style smallest-G factor (diagnostic, chosen after seeing A5)\tours={se2:.4f}\tauthors={ps}\t{'rounds equal' if round(se2, 2) == ps else 'differs'}")
    r2p = float(panelA.loc[panelA.index[panelA[0] == "R2 (Within)"][0], 4])
    check("A6 within R2 rounds to printed", f"{a['r2_within']:.4f}", r2p, round(a["r2_within"], 3) == r2p)
    check("A7 test 8d (must fail to equal): mean coefficient without concentration differs from -8.02",
          f"{a['test8d_b_meanE_without_dispE']:.3f}", "-8.02", round(a["test8d_b_meanE_without_dispE"], 2) != -8.02)

    # ---- Link B: model outputs against the authors' ----
    mo = os.path.join(out, "model", "outputs")
    ao = os.path.join(pkg, "Code", "Model", "outputs")
    for s in SCEN:
        oo = pd.read_csv(need(os.path.join(mo, f"occupation_aggregates_{s}.csv")), dtype={"naics": str})
        oa = pd.read_csv(need(os.path.join(ao, f"occupation_aggregates_{s}.csv")), dtype={"naics": str})
        m = oo.merge(oa, on=["naics", "soc"], suffixes=("_o", "_a"), how="outer", indicator=True)
        same_rows = (m["_merge"] == "both").all() and len(oo) == len(oa)
        d = {c: float(np.nanmax(np.abs(m[c + "_o"] - m[c + "_a"]))) for c in ["dlog_L_of", "dlog_W_of", "dlog_L_of_fixedZZ"]}
        check(f"B1 {s}: occupation rows identical in keys", len(oo), len(oa), bool(same_rows))
        check(f"B2 {s}: max|diff| dlog_L_of < 1e-6", f"{d['dlog_L_of']:.2e}", "0", d["dlog_L_of"] < 1e-6)
        check(f"B3 {s}: max|diff| dlog_W_of < 1e-6", f"{d['dlog_W_of']:.2e}", "0", d["dlog_W_of"] < 1e-6)
        check(f"B4 {s}: max|diff| dlog_L_of_fixedZZ < 1e-6", f"{d['dlog_L_of_fixedZZ']:.2e}", "0", d["dlog_L_of_fixedZZ"] < 1e-6)
        fo = pd.read_csv(need(os.path.join(mo, f"firm_Z_summary_{s}.csv")), dtype={"naics": str})
        fa = pd.read_csv(need(os.path.join(ao, f"firm_Z_summary_{s}.csv")), dtype={"naics": str})
        fm = fo.merge(fa, on="naics", suffixes=("_o", "_a"))
        dz = float(np.max(np.abs(fm["dlog_Z_f_o"] - fm["dlog_Z_f_a"])))
        check(f"B5 {s}: max|diff| dlog_Z_f < 1e-6 ({len(fm)} industries)", f"{dz:.2e}", "0", dz < 1e-6 and len(fm) == len(fa))
        go = pd.read_csv(need(os.path.join(mo, f"aggregates_summary_{s}.csv"))).set_index("aggregate")
        ga = pd.read_csv(need(os.path.join(ao, f"aggregates_summary_{s}.csv"))).set_index("aggregate")
        dg = float(np.max(np.abs(go["dlog"] - ga["dlog"])))
        check(f"B6 {s}: max|diff| aggregate dlog (Wbar, Ybar, Nbar) < 1e-6", f"{dg:.2e}", "0", dg < 1e-6)

    # ---- Link C: Table 6 ----
    t6 = pd.read_csv(need(os.path.join(pkg, "Results", "Table6_Model_AI_empgrowth_scenarios.csv")), index_col=0)
    t6.columns = [c.strip() for c in t6.columns]
    t6 = t6[[c for c in COLS]].apply(pd.to_numeric)
    for tag, f in [("C on the authors' model files", os.path.join(out, "linkC_on_authors_outputs", "table6.csv")),
                   ("D on our model files", os.path.join(out, "table6_ours.csv"))]:
        r = pd.read_csv(need(f))
        n_eq = 0
        for _, row in r.iterrows():
            n_eq += int(round(row["rounded"], 2) == round(float(t6.loc[row["row"], row["column"]]), 2))
        check(f"{tag[0]}1 Table 6 ({tag}): cells equal to the authors' table", f"{n_eq} of {len(r)}", "20 of 20", n_eq == 20)
        if tag.startswith("D"):
            v = float(r[(r["row"] == "HighMinusLowEduc") & (r["column"] == "Baseline")]["value"].iloc[0])
            main_ok = (-0.655 <= v < -0.645) and round(v, 2) == -0.65 and abs(v / -0.65 - 1) < 0.04
            check("MAIN Table 6 col 1 High-low education (unrounded; rule: rounds to -0.65)", f"{v:.6f}", "-0.65", main_ok)
            for c, pv in [("DropProduct", -0.71), ("Eloundou", -1.21)]:
                vv = float(r[(r["row"] == "HighMinusLowEduc") & (r["column"] == c)]["value"].iloc[0])
                check(f"T8c column {c} must not pass the main rule", f"{vv:.4f}", "-0.65", not (-0.655 <= vv < -0.645))

    # ---- tests that must fail (8a, 8b) ----
    for name, f, cond in [("T8a no price shock (delta = 0)", os.path.join(out, "test", "table6_delta0.csv"), None),
                          ("T8b high and low swapped", os.path.join(out, "test", "table6_swapped.csv"), None)]:
        if os.path.exists(f):
            r = pd.read_csv(f)
            v = float(r[(r["row"] == "HighMinusLowEduc") & (r["column"] == "Baseline")]["value"].iloc[0])
            check(f"{name}: must not pass the main rule", f"{v:.4f}", "-0.65", not (-0.655 <= v < -0.645))
        else:
            lines.append(f"NOT RUN\t{name}\t{f} missing")

    # ---- model calibration check printed by the authors' block (type 1) ----
    mr = os.path.join(mo, "model_ratio_type1.txt")
    if os.path.exists(mr):
        m = pd.read_csv(mr)
        lines.append(f"INFO\tmodel ratio at nu={m['nu'].iloc[0]} (authors' block, type 1)\tours={m['model_ratio'].iloc[0]:.6f}\ttarget={m['target_ratio_in_TargetCoeffs'].iloc[0]:.6f}\t")
    with open(os.path.join(out, "checks.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok_all.get("MAIN Table 6 col 1 High-low education (unrounded; rule: rounds to -0.65)") else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
