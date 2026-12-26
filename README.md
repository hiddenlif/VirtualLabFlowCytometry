<h1>
<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/cover-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/cover-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/cover-dark.svg">
  <img src="docs/repository/cover.svg" width="100%" alt="Virtual Lab Task: Flow Cytometry Acquisition and Analysis. Schematic drawing of a ribbon of dots that narrows to single file, crosses one upright marker, and widens again">
</picture>
</h1>

<p align="center"><a href="TASK.md"><b>Task</b></a> · <a href="#package-status"><b>Status</b></a> · <a href="#use"><b>Run</b></a> · <a href="app/"><b>Files</b></a></p>

Choose controls and event allocations on a simulated flow cytometer, then use the returned multichannel events to unmix spillover, set gates and estimate how common a rare cell population is in four synthetic samples. Acquisition choices change the observations and use up a shared event budget and finite sample cells.

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/guide-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/guide-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/guide-dark.svg">
  <img src="docs/repository/guide.svg" width="100%" alt="Simulated acquisition. 4 samples, one public practice case. 8 held out, private evaluation.">
</picture>

**On download.** The starter has no working solver. The eight-case score comes from a separate private reference run.

**Task type:** Interactive simulated experimentation. **Version:** 1.0.0.

All specimens, measurements and instrument conditions are synthetic. This is not a validated assay or a clinical tool; the instrument model is a simplified linear-spillover model with signal-dependent noise.

For an engineering project that runs on public data, see [Cytometry Gating](https://github.com/hiddenlif/CytometryGating). The two are separate and share no results.

## Package status

| Stage | What to expect from `practice.py` |
|---|---|
| On download | It prints `session failed: solver exited without submitting`, names `NotImplementedError` and exits with code 1. That is the expected first run. |
| After you replace `app/solver.py` | It prints metrics for the one disclosed practice case. |
| Private | The held-out cases and the grader. The practice runner does not include them. |

## Contents

- `TASK.md`: scientific task, deliverable and acceptance rules.
- `app/SPEC.md`: protocol and simulator model.
- `app/lab.py`: simulator, ledger and scoring helpers. `app/harness.py` and `app/labclient.py`: the JSON-lines protocol.
- `app/solver.py`: starter to replace. `app/practice.py` and `app/practice_case.json`: disclosed practice case with known truth.
- `SOURCES.md`: source-to-mechanism table, invented fixtures and modeling limitations.
- `Dockerfile`: dependency environment.

## Use

```sh
docker build -t virtual-lab-flow-cytometry .
docker run --rm virtual-lab-flow-cytometry python3 /app/practice.py
```

The starter raises `NotImplementedError`; the practice runner reports metrics once `solver.py` submits a result.

## Private reference check

This result depends on private files and cannot be reproduced from this checkout.

In a local Docker run of the grader, a reference solution was accepted on 8 of 8 held-out cases (reward 1) and the unchanged starter scored 0. These are local simulator results. The project has had no blind solver trial or external review. It lacks validation against laboratory data. A fixed acquisition plan is a valid solution, so the task does not require adaptivity.

## Reference and verifier

The reference solution, held-out cases, grader, comparison routes and correctness checks are kept in a separate private repository. They are not part of this repository.
