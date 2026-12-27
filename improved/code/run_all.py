"""Run the whole improvement of study 646 (Liu, Papanikolaou, Schmidt and Seegmiller, BPEA Fall 2025).

Usage: python3 run_all.py <inputs_dir> [<out_dir>]
  <inputs_dir> holds pkg/, the unpacked replication package (see SOURCES.tsv); <out_dir> defaults to ../out beside code/.
  The Octave command is taken from the environment variable OCTAVE (default "octave-cli --norc").
Steps: Link A (Table 2 column 4 and the calibration target, Python); Link B (the authors' model in GNU Octave, four
scenarios in parallel, plus the test run with no price shock); Link C (Table 6, Python) on the authors' model files and
on ours; the swapped-sign test; the checks.
"""
import os
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, log=None):
    print("+", " ".join(cmd), flush=True)
    if log:
        with open(log, "w") as fh:
            subprocess.run(cmd, check=True, stdout=fh, stderr=subprocess.STDOUT)
    else:
        subprocess.run(cmd, check=True)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    inp = os.path.abspath(sys.argv[1])
    out = os.path.abspath(sys.argv[2]) if len(sys.argv) == 3 else os.path.join(os.path.dirname(HERE), "out")
    pkg = os.path.join(inp, "pkg")
    for p in ["Data/DataPanel_IndOcc.dta", "Data/ModelData/TargetCoeffs.csv", "Code/Model/run_ge_aggregates_with_products.m",
              "Code/Model/solve_task_wages.m", "Results/Table6_Model_AI_empgrowth_scenarios.csv"]:
        if not os.path.exists(os.path.join(pkg, p)):
            sys.exit(f"input missing: {os.path.join(pkg, p)}")
    os.makedirs(os.path.join(out, "logs"), exist_ok=True)
    py = [sys.executable, "-I"]
    md = os.path.join(pkg, "Data", "ModelData")
    model_dir = os.path.join(pkg, "Code", "Model")

    # Link A
    run(py + [os.path.join(HERE, "table2_regression.py"), pkg, os.path.join(out, "linkA")])

    # Link B, and test 8a (type 1 with no capital price shock), in parallel
    octave = shlex.split(os.environ.get("OCTAVE", "octave-cli --norc"))
    jobs = []
    for t in ["1", "2", "3", "4"]:
        jobs.append((f"model type {t}", subprocess.Popen(
            octave + [os.path.join(HERE, "driver.m"), model_dir, md, os.path.join(out, "model"), t],
            stdout=open(os.path.join(out, "logs", f"model_type{t}.log"), "w"), stderr=subprocess.STDOUT)))
    jobs.append(("test delta 0", subprocess.Popen(
        octave + [os.path.join(HERE, "driver.m"), model_dir, md, os.path.join(out, "test", "model_delta0"), "1", "-", "0"],
        stdout=open(os.path.join(out, "logs", "model_delta0.log"), "w"), stderr=subprocess.STDOUT)))
    for name, p in jobs:
        if p.wait() != 0:
            sys.exit(f"{name} failed; see {out}/logs")

    # Link C on the authors' model files (tests the translation alone) and on ours
    run(py + [os.path.join(HERE, "table6.py"), md, os.path.join(model_dir, "outputs"),
              os.path.join(out, "linkC_on_authors_outputs", "table6.csv")])
    run(py + [os.path.join(HERE, "table6.py"), md, os.path.join(out, "model", "outputs"), os.path.join(out, "table6_ours.csv")])
    # tests 8a and 8b
    run(py + [os.path.join(HERE, "table6.py"), md, os.path.join(out, "test", "model_delta0", "outputs"),
              os.path.join(out, "test", "table6_delta0.csv"), "--baseline-only"])
    run(py + [os.path.join(HERE, "table6.py"), md, os.path.join(out, "model", "outputs"),
              os.path.join(out, "test", "table6_swapped.csv"), "--swap-high-low", "--baseline-only"])
    # checks
    r = subprocess.run(py + [os.path.join(HERE, "compare.py"), inp, out])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
