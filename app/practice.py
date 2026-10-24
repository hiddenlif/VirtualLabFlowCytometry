"""Run solver.py against the disclosed practice case and print metrics.

The practice case lists its true parameters in practice_case.json, so the metrics here use
known truth. The graded cases use other draws from lab.make_case.
"""

import json
import sys
from pathlib import Path

import harness
import lab

HERE = Path(__file__).parent


def main():
    case = json.loads((HERE / "practice_case.json").read_text())
    L = lab.Lab(case)
    out = harness.run_session(L, str(HERE / "solver.py"), str(HERE))
    if out["error"]:
        print("session failed:", out["error"])
        return 1
    m = lab.evaluate(L, out["result"])
    for sid, r in m.get("samples", {}).items():
        if r.get("estimate") is None:
            print(sid, "no estimate")
            continue
        print(
            "{} true={:.4f} est={:.4f} rel_err={:.2f} ci_covers={} sensitivity={:.3f} false_positive_rate={:.5f}".format(
                sid,
                r["true_frequency"],
                r["estimate"],
                r["rel_error"],
                r["ci_covers"],
                r["sensitivity"],
                r["false_positive_rate"],
            )
        )
    ok, why = lab.check_rules(m)
    print("meets the published rules on this case:", ok, why)
    print("acquisitions:", m["acquisitions"], "tubes used:", m["controls_used"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
