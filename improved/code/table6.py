"""Link C: Table 6 of the paper from the model's output files, translated from the authors' Stata file
Code/Model/Table6OutputSimulationResults.do.

Usage: python3 -I table6.py <modeldata_dir> <model_outputs_dir> <out_csv> [--swap-high-low] [--baseline-only]
Reads the four scenarios' files (occupation_aggregates_<suffix>.csv, firm_Z_summary_<suffix>.csv,
aggregates_summary_<suffix>.csv) and writes the 5 x 4 table, rounded as the authors' do-file rounds, plus the
unrounded values.
"""
import sys
import os
import numpy as np
import pandas as pd

F32 = np.float32
SUFFIXES = [("Baseline", "_baseline", False), ("DropProduct", "_baseline_no_product", False),
            ("Eloundou", "_eloundou_baseline", True), ("AddSpillovers", "_baseline_with_spill", False)]
ROWS = ["HighMinusLowEduc", "ManageMinusMiddle", "SaleProfMinusMiddle", "ClericalTechMinusMiddle", "HighMinusLowFemale"]


def need(path):
    if not os.path.exists(path):
        sys.exit(f"input missing: {path}")
    return path


def import_delimited(path, text_cols=("naics",)):
    """Stata's import delimited: decimal numbers stored as float (single precision); codes as text where needed."""
    df = pd.read_csv(need(path), dtype={c: str for c in text_cols})
    df.columns = [c.lower() for c in df.columns]  # Stata lower-cases imported names
    for c in df.columns:
        if c in text_cols or df[c].dtype == object:
            continue
        if np.issubdtype(df[c].dtype, np.floating):
            df[c] = df[c].astype(F32)
    return df


def weighted_xtile(x, w, nq=5):
    """xtile/gquantiles with aweights: cut k = first sorted value whose cumulative weight exceeds k/nq of the total;
    when it equals it exactly, the mean of that value and the next. Category = 1 + number of cuts below the value."""
    ok = x.notna() & w.notna()
    xs = x[ok].astype(np.float64).to_numpy()
    ws = w[ok].astype(np.float64).to_numpy()
    o = np.argsort(xs, kind="mergesort")
    xs, ws = xs[o], ws[o]
    cw = np.cumsum(ws)
    W = cw[-1]
    cuts = []
    for k in range(1, nq):
        P = W * k / nq
        i = np.searchsorted(cw, P, side="left")  # first index with cw >= P
        if cw[i] == P and i + 1 < len(xs):
            cuts.append((xs[i] + xs[i + 1]) / 2)
        else:
            i = np.searchsorted(cw, P, side="right")  # first index with cw > P
            cuts.append(xs[i])
    cuts = np.array(cuts)
    cat = pd.Series(np.nan, index=x.index)
    xv = x[ok].astype(np.float64).to_numpy()
    cat[ok] = 1 + (xv[:, None] > cuts[None, :]).sum(axis=1)
    return cat


def wmean(df, mask, y="dlog_l_of", w="employmentshare"):
    m = mask & df[y].notna() & df[w].notna()
    yy = df.loc[m, y].astype(np.float64)
    ww = df.loc[m, w].astype(np.float64)
    return float((yy * ww).sum() / ww.sum())


def one_scenario(md, mo, suffix, eloundou):
    dist = import_delimited(os.path.join(md, "occupation_distribution_consolidated.csv"))
    occ = import_delimited(os.path.join(mo, f"occupation_aggregates{suffix}.csv"))
    firm = import_delimited(os.path.join(mo, f"firm_Z_summary{suffix}.csv"))
    shares_file = "occupation_exposed_task_shares_3cat.csv" if eloundou else "occupation_exposed_task_shares_cognitive_3cat.csv"
    sh = import_delimited(os.path.join(md, shares_file))[["mean", "variance", "soc"]].drop_duplicates()
    edu = pd.read_stata(need(os.path.join(md, "broad_occ_educ_female_share_by_soc.dta")), convert_categoricals=False)

    df = dist.merge(occ, on=["soc", "naics"], how="outer", validate="1:1")
    df = df.merge(firm, on="naics", how="outer", validate="m:1")
    df = df.merge(sh, on="soc", how="left", validate="m:1")
    df = df.merge(edu, on="soc", how="left", validate="m:1")
    # w = employmentshare * indempshare, computed in double and stored as float
    df["w"] = (df["employmentshare"].astype(np.float64) * df["indempshare"].astype(np.float64)).astype(F32)
    df["occ_female_share5"] = weighted_xtile(df["occ_female_share"], df["w"])
    df["occ_edscore5"] = weighted_xtile(df["edscore"], df["w"])

    ob = df["orderbroad2"]
    low_e, high_e = wmean(df, df["occ_edscore5"] == 1), wmean(df, df["occ_edscore5"] == 5)
    middle = wmean(df, ob.isin([3, 4, 5]))
    cler = wmean(df, ob.isin([6, 8]))
    sale = wmean(df, ob.isin([7, 9]))
    manage = wmean(df, ob == 10)
    low_f, high_f = wmean(df, df["occ_female_share5"] == 1), wmean(df, df["occ_female_share5"] == 5)
    vals = [10 * (high_e - low_e), 10 * (manage - middle), 10 * (sale - middle), 10 * (cler - middle),
            10 * (high_f - low_f)]
    info = dict(n_rows=len(df), n_with_model=int(df["dlog_l_of"].notna().sum()),
                n_edq1=int((df["occ_edscore5"] == 1).sum()), n_edq5=int((df["occ_edscore5"] == 5).sum()),
                mean_low_educ=low_e, mean_high_educ=high_e)
    return vals, info


def stata_round(x, unit=0.01):
    return float(np.floor(x / unit + 0.5) * unit)


def main(md, mo, out_csv, swap=False, baseline_only=False):
    rows = []
    for name, suffix, elo in (SUFFIXES[:1] if baseline_only else SUFFIXES):
        vals, info = one_scenario(md, mo, suffix, elo)
        if swap:
            vals[0] = -vals[0]
        for rname, v in zip(ROWS, vals):
            rows.append(dict(row=rname, column=name, value=v, rounded=round(stata_round(v), 2)))
        print(name, info)
    out = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    out.to_csv(out_csv, index=False, float_format="%.10g")
    print(out.pivot(index="row", columns="column", values="rounded").loc[ROWS])


if __name__ == "__main__":
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(pos) != 3 or any(f not in ("--swap-high-low", "--baseline-only") for f in flags):
        sys.exit(__doc__)
    main(pos[0], pos[1], pos[2], swap="--swap-high-low" in flags, baseline_only="--baseline-only" in flags)
