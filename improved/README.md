# Liu, Papanikolaou, Schmidt and Seegmiller (2025): the model behind Table 6 in free software

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/driver.m`: runs the authors' model (their five numerical MATLAB files, unchanged) in GNU Octave, in place of their main
  script, which uses MATLAB's table and string types. Parameters are read from the authors' script at run time.
  Usage: `octave-cli --norc code/driver.m <Code/Model folder> <Data/ModelData folder> <out folder> "<types>" [nu|-] [delta|-]`.
- `code/standins/`: free stand-ins for MATLAB functions that Octave lacks (optimoptions, contains; nansum and regress are
  also supplied by Octave's statistics package, which the driver loads).
- `code/table2_regression.py`: Table 2, column 4 and the calibration target (ratio of raw coefficients).
- `code/table6.py`: Table 6 from the model's output files, as the authors' do-file computes it.
- `code/compare.py`: every check against the authors' result files; writes `out/checks.txt`.
- `code/recalibrate_nu.py`: the optional check of the key elasticity.
- `code/run_all.py`: one command for all: `python3 code/run_all.py inputs`.
