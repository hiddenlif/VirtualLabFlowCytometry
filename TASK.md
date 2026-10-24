Implement `/app/solver.py`, a program that operates a simulated flow cytometer and reports how common one rare cell population is in each of four synthetic biological samples.

The target population is A+ B+ C-. Each event is measured in three detectors (D1, D2, D3), one per fluorochrome (A, B, C). Fluorochromes spill into neighbouring detectors, stained cells that do not carry a marker still show some background staining, and the signal spreads wider as it gets brighter. The run has a fixed event budget and a limit on the number of acquisitions. Each sample holds a finite number of cells, and every tube you run from a sample uses up cells from it. Compensation beads are a separate material that does not use sample cells but does use budget events.

Your program talks to the instrument over standard input and standard output using newline-delimited JSON, through `labclient.py`. You choose which tubes to acquire, from which sample, and how many events. The tube menu is unstained, single-stain for each marker, fluorescence-minus-one (FMO) for each marker, and the full stain. Every acquisition returns newly simulated events; nothing is returned for tubes you do not acquire. Asking for `status` reads the ledger and changes nothing.

Submit one result containing:

- an unmixing matrix (and optional per-detector offset) that converts detector readings to marker intensities,
- one threshold per marker, defining the gate A+ B+ C-,
- for each sample, an estimate of the target population's frequency with a confidence interval.

The unmixing matrix and thresholds are applied by the grader to fresh events from each sample. A result is accepted for an instrument condition when, in every sample, the gate's sensitivity is at least 0.75 and its false positive rate is at most 0.0003, every estimate and interval is finite with its lower end not above its upper end and no wider than the true frequency, at least three of the four estimates are within 25% of the true frequency (relative error), and at least three of the four intervals contain it. At least 6 of the 8 held-out cases must be accepted; the margin allows for the sampling variation a correct analysis still shows. The instrument conditions differ in spillover, brightness, background and sample composition.

`/app/SPEC.md` gives the protocol and the exact model. `python3 /app/practice.py` runs your `solver.py` on a disclosed practice case whose true parameters are in `/app/practice_case.json`.
