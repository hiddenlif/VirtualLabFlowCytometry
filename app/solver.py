"""Starter solver. Replace plan() with your own acquisition and analysis.

The instrument is driven through `inst.call(action, **kwargs)`; see SPEC.md.
"""
import numpy as np

from labclient import Instrument, decode_array


def acquire(inst, sample, tube, events):
    reply = inst.call("acquire", sample=sample, tube=tube, events=events)
    return decode_array(reply["events"])  # events x 3 detector matrix


def plan(inst):
    """Return the result dict described in SPEC.md ("Submission")."""
    raise NotImplementedError


if __name__ == "__main__":
    instrument = Instrument()
    instrument.submit(plan(instrument))
