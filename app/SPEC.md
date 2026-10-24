# Flow cytometry virtual lab: specification

All data are synthetic. The model below is what the simulator implements; the graded
instrument conditions are other draws from `lab.make_case`.

## Protocol

The harness starts `solver.py` and sends one line, `{"type": "hello", "config": {...}}`, with
the panel, the sample list and the limits. The solver then writes one JSON object per line and
reads one reply per line: `{"ok": true, "result": ...}` or `{"ok": false, "error": "..."}`.
`labclient.Instrument` wraps this. The final line from the solver is
`{"action": "submit", "result": {...}}`.

The grader runs `solver.py` as an unprivileged user with `/app` read-only and no network access; each case has a 900-second wall-clock limit and at most 5000 messages. Standard output carries only protocol lines, so write diagnostics to standard error. A message that is not a JSON object with an `action` field, or a protocol line longer than 1,048,576 characters, ends the session.

### Actions

- `status`: returns events left, acquisitions left, cells left per sample and the acquisition log. Changes nothing.
- `acquire` with `sample`, `tube`, `events`:
  - `sample` is a sample id from the config, or `"beads"`. Beads accept only the unstained and single-stain tubes. Half the beads in a tube are unlabelled.
  - `tube` is one of `unstained`, `single_A`, `single_B`, `single_C`, `FMO_A`, `FMO_B`, `FMO_C`, `full`. A tube stains the listed markers only (`FMO_A` stains B and C).
  - `events` is an integer from 500 to 100000.
  - The reply holds `events`, an array object (`shape`, `dtype`, `b64`) for an events-by-3 matrix of detector readings, `columns`, and the updated ledger. `labclient.decode_array` decodes it.
  - Each acquisition uses its events from the event budget, one acquisition, and (for samples) the same number of cells from the sample. Events are drawn fresh each time; acquiring more does not add biological replicates, because each sample is one biological specimen.
  - Refusals: unknown sample or tube, events outside the range, budget or acquisition limit reached, or not enough cells left in the sample.

Limits in the practice and graded cases: event budget 560000, 40 acquisitions, 150000 cells per sample.

## Model

For an event with marker bits (a, b, c) from the sample's cell-type mixture:

- stained marker f: x_f = bright_f * gain * LogNormal(0, sigma_f) if positive, x_f = ns_median_f * gain * LogNormal(0, ns_sigma) if negative (background staining); x_f = 0 if f is not in the tube
- detector j: y_j = autofluor_j * size + signal_j + e_j, with signal_j = sum_f S_jf x_f (autofluorescence excluded), size log-normal (sigma 0.3) and e_j Normal(0, sqrt(sigma_e_j^2 + kappa_j * max(signal_j, 0)))
- S has unit diagonal. Cells carry S multiplied elementwise by a mismatch matrix near 1 (cells and beads do not spill identically); beads carry S exactly.
- gain is a per-sample staining factor near 1.
- beads: half of a tube is labelled with x_f = bead_bright_f * LogNormal(0, 0.15) for the stained marker, the other half has x_f = 0; bead background is a constant 20 in every detector (no size term); noise e_j as above.

The target pattern is (1, 1, 0). Samples also contain A+ B+ C+ cells, which a gate that ignores C will call.

## Submission

```
{"unmixing": 3x3 list, "offset": [3 numbers] (optional), "thresholds": {"A": x, "B": x, "C": x},
 "frequencies": {"S1": {"estimate": f, "ci": [lo, hi]}, ...}}
```
A cell is called target when `xhat = (y - offset) @ unmixing.T` has xhat_A > A, xhat_B > B and xhat_C <= C.

## Scoring quantities (`lab.evaluate`)

On 200000 fresh events per sample with labels: gate sensitivity, false positive rate, and for each sample the estimate's relative error, interval coverage and relative interval width. `lab.check_rules` applies the acceptance rules in `TASK.md`.
