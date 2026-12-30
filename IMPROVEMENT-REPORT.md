# Improvement report: the model's forecast of AI and employment by education, run with free software

| | |
|---|---|
| Study | Technology and Labor Markets: Past, Present, and Future; Evidence from Two Centuries of Innovation |
| Authors | Huben Liu, Dimitris Papanikolaou, Lawrence D. W. Schmidt, Bryan Seegmiller, 2025 |
| Version used | Brookings Papers on Economic Activity, Fall 2025, pages 215 to 272, final version with comments and online appendix posted June 2026 (https://www.brookings.edu/articles/technology-and-labor-markets-past-present-and-future/) |
| Census score before | 3 of 6: licensed software: needs Stata and Matlab; code and processed data are public |
| Census score after | 5 of 6: Table 6 runs from the authors' processed model inputs with free software and matches in all 20 cells; marks "the authors' MATLAB code in GNU Octave", "our translation of the Stata code", "the authors' processed data" |
| Date | 26 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 14.70 dollars at API list prices: 6.32 for the searches, the code and its checks and 8.38 for the second check and this repository |

## 1. Summary
The authors published their code and processed data, but the code needs MATLAB and Stata, two licensed programs. This repository runs the authors' model with GNU Octave, a free program, and translates the Stata steps to Python. The main number, that AI lowers employment growth in high-education occupations by 0.65 percent a year relative to low-education ones (Table 6, column 1), comes out at -0.6471, which rounds to the printed -0.65, and all 20 cells of Table 6 agree. The new score means that the paper's AI forecast can be run again from the authors' processed files without licensed software, but not from raw data.

## 2. What the authors published
- A replication package, one zip file of 46 MB, linked as "Replication files" on the Brookings page of the paper. It holds a ReadMe, the Stata do-files and MATLAB files of the empirical part and of the model, the prepared panels (Data/DataPanel_*.dta), the model inputs (Data/ModelData), part of the raw inputs (Data/Raw: crosswalks, census employment weights, the exposure measures produced by three language models), and the authors' results (Results/ and Code/Model/outputs/). No license is stated.
- The code that builds the exposure measures from patents and task descriptions with language models, and the code that builds the model inputs in Data/ModelData, are not in the package.
- Places searched for other materials on 23 December 2026 (by the census intake): the Brookings page (the package above), the pages of three of the authors (no code or data link for this paper), GitHub (no repository), Zenodo (nothing related), Hugging Face (nothing), a web search (the NBER working paper 34386 and an earlier draft, no other package). OSF, Harvard Dataverse and the NBER page refused the script; openICPSR gave a server error.
- Searched again on 26 December 2026: GitHub, two searches (no repository), and DataCite (no candidate).

## 3. What was improved
**The model in free software (folder code/, file driver.m).** The authors' main model script uses MATLAB's table and text types, which GNU Octave does not have. Our driver does the same steps in the same order with plain arrays and calls the authors' five numerical files without any change: the calibration of the scale parameter, the solver of task wages, the residual and the forward step of the general equilibrium, and the output function. The driver reads the authors' parameter block and two of their formulas from their own script at run time, so no parameter value is typed in our code. Free stand-ins replace MATLAB functions that Octave lacks (folder code/standins/): optimoptions (mapped to Octave's optimset) and contains. Two more, nansum and regress, come from Octave's free statistics package, which the driver loads; our own versions of those two in the same folder are then not used. The model runs the four scenarios of Table 6.

**Table 6 (code/table6.py).** A Python translation of the authors' do-file that turns the model's output into Table 6: the merges, the weighted quintiles of education and of the female share, the broad occupation groups, the weighted means and the rounding.

**The calibration target (code/table2_regression.py).** A Python translation of the regression of Table 2, column 4 (ten-year employment growth on mean exposure, concentration of exposure and the industry spillover, with sector by year effects), and of the ratio of the raw coefficients that the model's key elasticity is set to match.

**The checks (code/compare.py) and one command for all (code/run_all.py).**

## 4. How it was checked
All checks are in out/checks.txt, each with our number and the authors'. The targets were named before any run.
- Main number: Table 6, column 1, high minus low education: -0.6471 from our model run, printed -0.65. The same translation on the authors' own model output gives -0.6471 as well.
- Table 6: all 20 cells (five rows, four scenarios) equal the authors' table, both from our model run and from the authors' model output.
- The model: in each of the four scenarios, the 1,881 rows (occupations within industries) and the 19 industries are the same as in the authors' output files. Employment changes differ by at most 4.7 in ten million, industry cost indices by at most 5 in a hundred million. One frozen threshold was missed: wage changes in the baseline differ by 1.1 in a million against a limit of 1 in a million. The two solvers stop at slightly different points.
- The calibration target: our ratio of raw coefficients is -0.5365386, the authors' file gives -0.5365386. The raw spillover coefficient is 0.2127942, the same as the authors' 0.21279417. Table 2, column 4: N = 137,192 as printed; coefficients -8.02, 4.64 and 10.6 as printed; within R squared 0.007 as printed.
- Standard errors of Table 2, column 4: by the rule we fixed in advance, two of three miss the printed digits by 0.01 (2.04 against 2.05, 1.85 against 1.86). A variant found afterwards, which applies the smaller number of clusters to all parts, gives 2.05, 1.86 and 1.78, all as printed. It is shown as a diagnostic.
- The key elasticity (an optional check): the paper sets the elasticity between AI capital and labor in a task, 4.63, so that the model's own regression ratio matches the data's. At 4.63 our model run gives a ratio of -0.5356, against the target of -0.5365. Two more runs, at 4.60 and 4.66, give -0.5347 and -0.5365; the ratio meets the target at about 4.66, not 4.63, so this check fails by the rule fixed in advance. The ratio moves little with the elasticity, so a small gap in the ratio means a larger gap in the elasticity. The main number moves little: -0.6438 at 4.60, -0.6471 at 4.63, -0.6503 at 4.66. The last still rounds to -0.65; the first would round to -0.64. The main number uses the printed 4.63, as the authors' script does.
- Tests that must fail, and did: a model run with no fall in the price of AI capital gives +0.09, not -0.65; swapping high and low gives +0.65; columns 2 and 3 (-0.71 and -1.21) do not pass the rule for column 1; leaving out the concentration regressor moves the mean coefficient to -4.20.
- The whole chain was run again from a fresh copy of the code and inputs: the model outputs, Table 6 and the regression table were identical to the byte.

## 5. What it does not do
- It does not rebuild the exposure measures, the industry AI patent ratios or the occupation and industry employment shares. They come as the authors' processed files, and the code that made them is not in the package. This is why the score stops at 5.
- It does not rebuild the prepared panels (Data/DataPanel_*.dta) from Data/Raw; the authors' do-file PrepareData.do was not translated.
- It does not reproduce the authors' search for the key elasticity: the model uses the printed value 4.63, as the authors' script does. Section 4 shows what a search with our runs gives.
- It does not translate the other tables and figures of the paper, nor the instrumental-variable columns of Table 2.

## 6. Choices the paper does not state
All are listed in out/choices.tsv. The ones that matter:
- Octave's equation solver replaces MATLAB's, with the authors' tolerances. Results differ at most in the sixth decimal (wage changes, 1.1 in a million; employment changes, 4.7 in ten million).
- Stata stores imported numbers in single precision; the Table 6 translation does the same for the imported columns and the weights.
- Quintiles follow Stata's weighted rule with the weights of the authors' do-file (an occupation's share of its industry times the industry's share), while group means are weighted by the occupation's share of its industry alone, as in the do-file.
- The industry AI patent ratio is matched to industries by position, as in the authors' script; we check that both files list the 19 industries in the same order.

## 7. How to get the data
All inputs are in the authors' replication package, a free download from the Brookings page of the paper (link "Replication files"). Unpack it and place its ReplicationPackage folder as inputs/pkg. The file inputs/SOURCES.tsv gives the address and a checksum for each file used. This repository holds no data.

## 8. How to run it
- Software: Python 3.11 with pandas 2.2 and numpy 1.26; GNU Octave 10.3 with its statistics package (1.4.3).
- From the folder `improved/`, with the package unpacked as `inputs/pkg`: `python3 code/run_all.py inputs` (the Octave command can be set in the variable OCTAVE). It takes about 40 minutes: the four scenarios and one test run in parallel. It writes out/ and returns exit code 0 when the main check passes.
- Optional check of the key elasticity, from the folder `improved/`: `octave-cli --norc code/driver.m inputs/pkg/Code/Model inputs/pkg/Data/ModelData out/nu_4.60 1 4.60`, the same with 4.66, then `python3 code/recalibrate_nu.py out/linkA/table2_col4.csv out/nu_4.60/outputs/model_ratio_type1.txt out/nu_4.66/outputs/model_ratio_type1.txt`.

## 9. Files
- README.md: what this is, where to get the authors' materials, how to run.
- improved/code/: driver.m and its helpers (octave/, standins/), table2_regression.py, table6.py, compare.py, run_all.py, recalibrate_nu.py.
- improved/inputs/SOURCES.tsv: the address and checksum of every input file.
- improved/out/: checks.txt, choices.tsv, Table 6 from our run (table6_ours.csv) and from the authors' model files (linkC_on_authors_outputs/), Table 2 column 4 (linkA/), the elasticity check (nu_recalibration.txt) and the tables of the tests (test/). The model's occupation-level output files are not included: run_all.py writes them.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 5 of 6, does not change.
