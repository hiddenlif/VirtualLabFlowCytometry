"""Synthetic flow cytometer: panel controls, event acquisition and scoring helpers.

Everything here is a synthetic model. Intensities are arbitrary linear units for three
fluorochromes (A, B, C), each measured mainly in its own detector (D1, D2, D3).

Model of one event
    markers  (a, b, c) in {0,1}^3 drawn from the sample's cell-type mixture
    signal   x_f = bright_f * gain * lognormal(sigma_f)     if marker f is positive and stained
             x_f = ns_median_f * gain * lognormal(ns_sigma) if marker f is negative and stained
             x_f = 0                                        if f is not in the tube
    detector y_j = bg_j * size + sum_f S_jf x_f + noise_j
    noise_j  ~ Normal(0, sqrt(sigma_e_j^2 + kappa_j * max(signal_j, 0)))   (spreading error)
    S        spillover matrix, S_ff = 1. Cells carry S times a per-element mismatch factor;
             compensation beads carry S exactly.

The target population is the marker pattern A+ B+ C- (key "110").
"""

import base64

import numpy as np
from harness import LabError

MARKERS = ["A", "B", "C"]
DETECTORS = ["D1", "D2", "D3"]
STAIN = {
    "unstained": [],
    "single_A": [0],
    "single_B": [1],
    "single_C": [2],
    "FMO_A": [1, 2],
    "FMO_B": [0, 2],
    "FMO_C": [0, 1],
    "full": [0, 1, 2],
}
TARGET_KEY = "110"
EVENT_BUDGET = 560000
MAX_ACQUISITIONS = 40
MIN_EVENTS = 500
MAX_EVENTS = 100000
BEADS = "beads"


def make_case(seed, n_samples=4, reserve=150000):
    """Draw one instrument condition and a set of biological samples."""
    r = np.random.default_rng(seed)
    S = np.eye(3)
    S[1, 0] = r.uniform(0.25, 0.45)
    S[0, 1] = r.uniform(0.03, 0.08)
    S[2, 1] = r.uniform(0.10, 0.22)
    S[1, 2] = r.uniform(0.02, 0.06)
    S[0, 2] = r.uniform(0.01, 0.03)
    S[2, 0] = r.uniform(0.01, 0.04)
    mismatch = np.ones((3, 3))
    off = ~np.eye(3, dtype=bool)
    mismatch[off] = r.uniform(0.88, 1.15, size=6)
    samples = []
    for i in range(n_samples):
        p_t = float(r.uniform(0.003, 0.02))
        pc = float(r.uniform(0.2, 0.4))
        c0 = 1.0 - pc
        probs = {
            k: 0.0 for k in ["000", "001", "010", "011", "100", "101", "110", "111"]
        }
        probs["110"] = p_t
        probs["100"] = c0 * float(r.uniform(0.2, 0.35))
        probs["010"] = c0 * float(r.uniform(0.05, 0.12))
        probs["000"] = c0 - probs["110"] - probs["100"] - probs["010"]
        probs["111"] = pc * float(r.uniform(0.08, 0.15))
        probs["101"] = pc * 0.4
        probs["011"] = pc * 0.15
        probs["001"] = pc - probs["111"] - probs["101"] - probs["011"]
        samples.append(
            {
                "id": f"S{i + 1}",
                "reserve": reserve,
                "gain": float(np.exp(r.normal(0, 0.04))),
                "probs": probs,
            }
        )
    return {
        "seed": int(seed),
        "spill": S.round(5).tolist(),
        "mismatch": mismatch.round(5).tolist(),
        "bright": [
            float(r.uniform(8000, 12000)),
            float(r.uniform(2200, 3200)),
            float(r.uniform(5000, 8000)),
        ],
        "sigma_pos": [0.45, 0.5, 0.45],
        "ns_median": [150.0, 100.0, 90.0],
        "ns_sigma": 0.5,
        "autofluor": [250.0, 200.0, 150.0],
        "sigma_e": [60.0, 60.0, 60.0],
        "kappa": [10.0, 10.0, 10.0],
        "bead_bright": [20000.0, 20000.0, 20000.0],
        "samples": samples,
    }


def encode_array(a):
    a = np.ascontiguousarray(a, dtype="float32")
    return {
        "shape": list(a.shape),
        "dtype": "float32",
        "b64": base64.b64encode(a.tobytes()).decode(),
    }


def _events(rng, case, sample, tube, n):
    """Return (detector matrix, marker-bit matrix) for n events."""
    stained = STAIN[tube]
    S = np.array(case["spill"])
    if sample == BEADS:
        pos = rng.random(n) < 0.5
        x = np.zeros((n, 3))
        for f in stained:
            x[:, f] = np.where(
                pos, case["bead_bright"][f] * np.exp(0.15 * rng.standard_normal(n)), 0.0
            )
        bg = np.full((n, 3), 20.0)
        bits = np.zeros((n, 3), dtype=int)
        S_eff = S
    else:
        smp = next(s for s in case["samples"] if s["id"] == sample)
        keys = ["000", "001", "010", "011", "100", "101", "110", "111"]
        p = np.array([smp["probs"][k] for k in keys])
        types = rng.choice(8, size=n, p=p / p.sum())
        bits = np.stack([(types >> 2) & 1, (types >> 1) & 1, types & 1], axis=1)
        x = np.zeros((n, 3))
        for f in stained:
            pos_signal = case["bright"][f] * np.exp(
                case["sigma_pos"][f] * rng.standard_normal(n)
            )
            neg_signal = case["ns_median"][f] * np.exp(
                case["ns_sigma"] * rng.standard_normal(n)
            )
            x[:, f] = smp["gain"] * np.where(bits[:, f] == 1, pos_signal, neg_signal)
        size = np.exp(0.3 * rng.standard_normal(n))
        bg = size[:, None] * np.array(case["autofluor"])[None, :]
        S_eff = S * np.array(case["mismatch"])
    sig = x @ S_eff.T
    sd = np.sqrt(
        np.array(case["sigma_e"]) ** 2 + np.array(case["kappa"]) * np.maximum(sig, 0.0)
    )
    y = bg + sig + sd * rng.standard_normal((n, 3))
    return y, bits


class Lab:
    """One instrument session. Holds the hidden case and the resource ledger."""

    def __init__(
        self, case, event_budget=EVENT_BUDGET, max_acquisitions=MAX_ACQUISITIONS
    ):
        self.case = case
        self.events_left = int(event_budget)
        self.acq_left = int(max_acquisitions)
        self.reserve = {s["id"]: int(s["reserve"]) for s in case["samples"]}
        self.log = []

    def public_config(self):
        return {
            "markers": MARKERS,
            "detectors": DETECTORS,
            "tubes": {k: [MARKERS[i] for i in v] for k, v in STAIN.items()},
            "target": {"A": "+", "B": "+", "C": "-"},
            "samples": [
                {"id": s["id"], "cells_available": s["reserve"]}
                for s in self.case["samples"]
            ],
            "control_material": {
                "id": BEADS,
                "tubes": ["unstained", "single_A", "single_B", "single_C"],
                "note": "compensation beads; half of each tube is unlabelled",
            },
            "event_budget": self.events_left,
            "max_acquisitions": self.acq_left,
            "min_events": MIN_EVENTS,
            "max_events": MAX_EVENTS,
        }

    def status(self):
        return {
            "events_left": self.events_left,
            "acquisitions_left": self.acq_left,
            "cells_left": dict(self.reserve),
            "log": list(self.log),
        }

    def handle(self, action, msg):
        if action == "status":  # passive read: no state change
            return self.status()
        if action != "acquire":
            raise LabError(f"unknown action {action!r}")
        sample, tube, n = msg.get("sample"), msg.get("tube"), msg.get("events")
        if tube not in STAIN:
            raise LabError(f"unknown tube {tube!r}")
        if sample != BEADS and sample not in self.reserve:
            raise LabError(f"unknown sample {sample!r}")
        if sample == BEADS and tube not in (
            "unstained",
            "single_A",
            "single_B",
            "single_C",
        ):
            raise LabError("beads support only unstained and single-stain tubes")
        if (
            not isinstance(n, int)
            or isinstance(n, bool)
            or not MIN_EVENTS <= n <= MAX_EVENTS
        ):
            raise LabError(f"events must be an integer in [{MIN_EVENTS}, {MAX_EVENTS}]")
        if self.acq_left <= 0:
            raise LabError("acquisition limit reached")
        if n > self.events_left:
            raise LabError("event budget exhausted")
        if sample != BEADS and n > self.reserve[sample]:
            raise LabError(
                f"sample {sample} has only {self.reserve[sample]} cells left"
            )
        rng = np.random.default_rng([self.case["seed"], 1, len(self.log)])
        y, _ = _events(rng, self.case, sample, tube, n)
        self.events_left -= n
        self.acq_left -= 1
        if sample != BEADS:
            self.reserve[sample] -= n
        self.log.append({"sample": sample, "tube": tube, "events": n})
        return {
            "columns": DETECTORS,
            "events": encode_array(y),
            "ledger": {
                "events_left": self.events_left,
                "acquisitions_left": self.acq_left,
                "cells_left": dict(self.reserve),
            },
        }


def evaluate(lab, result, eval_events=200000):
    """Score a submitted result against the hidden truth on fresh events.

    The result carries an unmixing matrix, per-marker thresholds and per-sample
    frequency estimates. Returns metrics only; pass thresholds live with the grader.
    """
    out = {
        "samples": {},
        "controls_used": sorted({e["tube"] for e in lab.log}),
        "acquisitions": len(lab.log),
    }
    try:
        M = np.array(result["unmixing"], dtype=float)
        offset = np.array(result.get("offset", [0.0, 0.0, 0.0]), dtype=float)
        thr = [float(result["thresholds"][m]) for m in MARKERS]
        if (
            M.shape != (3, 3)
            or offset.shape != (3,)
            or not np.all(np.isfinite(M))
            or not np.all(np.isfinite(thr))
        ):
            raise ValueError
    except Exception:
        out["error"] = "unmixing/thresholds missing or malformed"
        return out
    freqs = (
        result.get("frequencies", {})
        if isinstance(result.get("frequencies"), dict)
        else {}
    )
    for i, smp in enumerate(lab.case["samples"]):
        rng = np.random.default_rng([lab.case["seed"], 2, i])
        y, bits = _events(rng, lab.case, smp["id"], "full", eval_events)
        xh = (y - offset) @ M.T
        called = (xh[:, 0] > thr[0]) & (xh[:, 1] > thr[1]) & (xh[:, 2] <= thr[2])
        target = (bits[:, 0] == 1) & (bits[:, 1] == 1) & (bits[:, 2] == 0)
        p = smp["probs"][TARGET_KEY]
        rec = {
            "true_frequency": p,
            "sensitivity": float(called[target].mean()) if target.any() else None,
            "false_positive_rate": float(called[~target].mean()),
            "gated_fraction": float(called.mean()),
            "called_by_marker_pattern": {
                k: float(called[(bits @ [4, 2, 1]) == i].mean())
                for i, k in enumerate(
                    ["000", "001", "010", "011", "100", "101", "110", "111"]
                )
                if ((bits @ [4, 2, 1]) == i).any()
            },
        }
        f = freqs.get(smp["id"])
        try:
            est = float(f["estimate"])
            lo, hi = float(f["ci"][0]), float(f["ci"][1])
            if not (np.all(np.isfinite([est, lo, hi])) and lo <= hi):
                raise ValueError("estimate and interval must be finite with lo <= hi")
            rec.update(
                estimate=est,
                ci=[lo, hi],
                abs_error=abs(est - p),
                rel_error=abs(est - p) / p,
                ci_covers=bool(lo <= p <= hi),
                ci_rel_width=(hi - lo) / p,
            )
        except Exception:
            rec["estimate"] = None
        out["samples"][smp["id"]] = rec
    return out


RULES = {
    "min_sensitivity": 0.75,
    "max_false_positive_rate": 3e-4,
    "max_rel_error": 0.25,
    "min_samples_within_error": 3,
    "min_samples_covered": 3,
    "max_ci_rel_width": 1.0,
}


def check_rules(metrics):
    """Apply the published acceptance rules to one case's metrics. Returns (ok, reasons)."""
    if "error" in metrics:
        return False, [metrics["error"]]
    why = []
    rows = list(metrics["samples"].items())
    n_ok = n_cov = 0
    for sid, r in rows:
        if r.get("estimate") is None:
            why.append(f"{sid}: no valid frequency estimate and interval")
            continue
        if r["sensitivity"] < RULES["min_sensitivity"]:
            why.append("{}: gate sensitivity {:.3f}".format(sid, r["sensitivity"]))
        if r["false_positive_rate"] > RULES["max_false_positive_rate"]:
            why.append(
                "{}: false positive rate {:.5f}".format(sid, r["false_positive_rate"])
            )
        if r["ci_rel_width"] > RULES["max_ci_rel_width"]:
            why.append(f"{sid}: interval too wide")
        n_ok += r["rel_error"] <= RULES["max_rel_error"]
        n_cov += r["ci_covers"]
    if n_ok < RULES["min_samples_within_error"]:
        why.append(
            f"only {n_ok} samples within relative error {RULES['max_rel_error']:.2f}"
        )
    if n_cov < RULES["min_samples_covered"]:
        why.append(f"only {n_cov} intervals cover the true frequency")
    return not why, why
