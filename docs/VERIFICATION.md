# Software verification record — repository tooling and inference utility

**Recorded:** 2026-11-20.
**Revision:** branch `chore/daily-2026-11-20-glial-neuronal-rewiring`, merged
into `main` with `--no-ff`.
**Environment:** Python 3.11.2, CPU, numpy 2.4.6, pytest 9.2.0, Debian 12
container.

This record states what was executed against the committed code of this
revision. It is a record about the **repository**, not about the science.

**It covers no scientific result.** Every placeholder in
[`docs/RESULTS.md`](RESULTS.md) — Tables 1 to 5 and Figures 1 to 2 — remains
*pending*. The ROSMAP data-use agreement has still not been granted, so no
stage-resolved inference, rewiring statistic, multiple-testing control or
replication result exists, and none is claimed anywhere in this file.

## What was executed

| Command | Outcome |
|---|---|
| `python -m pip install -e ".[test]"` in a fresh virtual environment | installs numpy 2.4.6 and pytest 9.2.0; `import src.signaling` resolves |
| `python -m pytest -q` | `59 passed in 0.48 s` (0.46 s and 0.48 s on two further runs) |
| `python -m unittest discover -s tests` | `Ran 59 tests in 0.215 s`, `OK` |
| `python -m pytest --collect-only -q` | `59 tests collected in 0.21 s` |
| `python -m pytest -q <repo>/tests` from an unrelated working directory | `59 passed in 0.47 s` |
| `python tools/check_test_count.py` | `OK: every test-count claim in 1 file(s) matches the collected count (59).` |
| `python -m py_compile` on every tracked Python file | clean, no output |
| GitHub Actions run 44691161365 on `main` @ `9f5d07b` | six jobs, every step of every job concluded `success`; the five matrix jobs reported `59 passed` twice each — once from the repository root and once from an unrelated working directory — and the guard job reported `OK` |

The planted-conversation checks quoted in the README were re-executed
against the code of this revision and reproduce the values recorded in
`docs/RESULTS.md` Table 6: the planted TGFB1 to TGFBR1+TGFBR2 edge scores
0.64, the planted CX3CL1 to CX3CR1 edge scores 0.64, both reach permutation
p = 0.005 at 199 permutations with seed 7, and the median background
permutation p-value is 1.0.

## Defects found and fixed in this revision

| Defect | How it was proved | Fix | Issue |
|---|---|---|---|
| The suite could not be collected from any working directory other than the repository root. Without a pytest configuration file, pytest derived its rootdir from the invocation, so the repository-root `conftest.py` was never loaded and the import of `src.signaling` failed before the first assertion. | `pytest <repo>/tests` run from an unrelated directory failed with `ModuleNotFoundError: No module named 'src'`; after the fix the same command reports `rootdir: <repo>` and `configfile: pyproject.toml` and collects the whole suite | `pyproject.toml` with a `[tool.pytest.ini_options]` section pinning `testpaths` and `pythonpath` | #17 |
| No dependency was declared anywhere in the repository, so the documented install step could not be followed. `docs/METHODS.md` nevertheless claimed "Python packaging with a `pytest` entry point" and `README.md` told the reader to install requirements that did not exist. | `pyproject.toml`, `setup.py`, `setup.cfg` and `requirements*.txt` were all absent from the tree | PEP 621 `pyproject.toml` declaring numpy as the runtime dependency and pytest in a `test` extra, plus a `.gitignore` for bytecode and build artifacts | #17 |
| A whitespace-padded gene symbol was accepted and then silently dropped every ligand–receptor pair that referenced it, so the caller received an empty edge list with no warning. Two symbols differing only by padding also passed the duplicate check, although the validator's own docstring rejects duplicates because they make the column lookup ambiguous. | the pre-fix implementation returned zero edges for a padded symbol, and did not raise for `["TGFB1", "TGFB1 "]`; three regression tests fail against the pre-fix implementation and pass with the fix | `_validate_genes` strips symbols before the emptiness and duplicate checks, the same normalization `_validate_labels` already applies to context and stage labels | #18 |
| The suite had never run automatically: the repository had no `.github/` directory, so no push could exercise it. | the repository had no workflow, and no workflow run existed for any revision | `.github/workflows/ci.yml` with a Python x NumPy matrix, a cross-working-directory collection step, and a second job that runs the documentation-drift guard | #19 |
| The documentation quoted a test count that no longer matched the suite, and nothing detected the drift. | the new guard exits 1 on the pre-fix README, which quoted 56 while the suite collects 59 | `tools/check_test_count.py`, plus the README and this record updated to the measured count | #19 |
| `docs/METHODS.md` listed closed issue #4 among "five open issues" and claimed packaging that did not exist. | the live issue tracker reports issue #4 closed on 2026-10-07 with fifteen issues still open | the "Done" section of `docs/METHODS.md` corrected to match the tracker and the shipped tree; no planned analysis, threshold or decision rule was changed | #19 |

## What this record does not cover

- **No real-data analysis.** The ROSMAP data-use agreement (issue #3) is not
  granted, so no stage-resolved network, rewiring statistic, FDR control,
  ROSMAP replication or figure was produced, and no number in
  `docs/RESULTS.md` outside Table 6 changed.
- **Tables 1 to 5 and Figures 1 to 2 of `docs/RESULTS.md` remain
  *pending*.** They are placeholders that fix in advance what will be
  reported; this revision fills none of them.
- **Table 6 of `docs/RESULTS.md` was not amended.** It is the dated
  validation record of issue #4 at `main` @ `bb80c67` (2026-10-21) and
  states what was true at that revision. It is therefore exempt from the
  documentation-drift guard, and the exemption and its reason are printed
  on every guard run.
- **The CI status of the revision that carries the code.** The code-bearing
  merge is `9f5d07b`, and the GitHub Actions run for that commit is
  [44691161365](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/actions/runs/44691161365);
  it concluded `success` with six jobs, and every step of every job concluded
  `success`. The commit that adds this line changes documentation only, so
  the code it describes is unchanged since `9f5d07b`.
