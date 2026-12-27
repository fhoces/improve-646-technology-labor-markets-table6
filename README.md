# Improvement of "Technology and Labor Markets: Past, Present, and Future; Evidence from Two Centuries of Innovation" (Liu, Papanikolaou, Schmidt and Seegmiller)

Brookings Papers on Economic Activity, Fall 2025 (final version posted June 2026).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy. The authors' model
of AI and labor demand needs MATLAB, and the step that turns its output into Table 6 needs Stata. Here the authors' MATLAB files
run in GNU Octave with a driver of ours, and the Stata steps behind Table 6 and Table 2, column 4 are translated to Python.
Table 6 comes out as printed in all 20 cells; the main number, high minus low education in column 1, is -0.65 percent a year.
Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://www.brookings.edu/articles/technology-and-labor-markets-past-present-and-future/
- **The authors' replication package**: one zip file, link "Replication files" on the same page (free download). Unpack it and
  place its `ReplicationPackage` folder as `improved/inputs/pkg`. The files used and their checksums are in
  `improved/inputs/SOURCES.tsv`. The package holds the model inputs (Data/ModelData), the prepared panel (Data/DataPanel_IndOcc.dta),
  the authors' MATLAB and Stata code and their results.

## Running

Python 3.11 with pandas and numpy; GNU Octave 10.3 with its statistics package. From `improved/`, with the package in `inputs/pkg`:

    python3 code/run_all.py inputs      # Table 2 col. 4, the model (four scenarios and one test, in parallel), Table 6, checks

It takes about 40 minutes and writes `out/`, with the checks in `out/checks.txt`. If Octave is not on the path, set the
variable OCTAVE to the command that starts it. The optional check of the model's key elasticity is in section 8 of the report.
