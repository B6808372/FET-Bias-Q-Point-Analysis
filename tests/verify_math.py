#!/usr/bin/env python3
"""
Independent math / contract verification for Lab 06 — FET Bias & Q-Point Analyzer.

This script NEVER executes or trusts the JavaScript solver. It re-derives every
operating point directly from the device law + bias-line equations:

    device : I_D = k (V_GS - Vt)^2   for V_GS > Vt,   I_D = 0 otherwise
             JFET / d-MOSFET : Vt = V_P (< 0), k = I_DS S / V_P^2
             e-MOSFET        : Vt = V_T (> 0), k = K
    bias   : V_GS = a - m * I_D
             fixed  a = V_GG,                m = 0
             self   a = 0,                   m = R_S
             div    a = V_DD*R2/(R1+R2),     m = R_S
             fb     a = V_DD,                m = R_D
    nodes  : V_S = I_D*R_S, V_D = V_DD - I_D*R_D, V_DS = V_D - V_S

For m > 0 the root is found by 200-step bisection on [Vt, a] (a completely
different numerical method from the quadratic formula in index.html), and the
quadratic-formula root is checked as a secondary identity.

Checks performed
  1. REF_CASES / DEMOS in index.html match the known circuit data.
  2. EE01–EE09 against the expected table (IDQ, VGSQ, VDSQ, VG, VS, VD, status)
     plus exact residual checks of device law, bias relation and KVL.
  3. Demo scenarios: RS 1→2 kΩ, VGG=1 (Cutoff), VDD=6 (region fail), R2=800
     (JFET forward bias) + extra cutoff boundary cases.
  4. Input validation contract (errorKey highlights the offending field).
  5. Randomised property tests over all 9 device/bias combinations.
  6. If tests/js_results.json exists: compares the browser-captured output of
     the real `solveCircuit` JavaScript against this independent solver.

Usage
  python tests/verify_math.py                 # run everything (uses js_results.json if present)
  python tests/verify_math.py --write-cases <path>   # dump inputs used for the JS cross-check
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "index.html"
JS_RESULTS_PATH = ROOT / "tests" / "js_results.json"

# ---------------------------------------------------------------------------
# Circuit contract (kept deliberately redundant with index.html so drift fails)
# ---------------------------------------------------------------------------
PARAM_KEYS = {
    ("JFET", "fixed"): ["VDD", "VGG", "RD", "RG", "IDSS", "VP"],
    ("JFET", "self"): ["VDD", "RD", "RS", "RG", "IDSS", "VP"],
    ("JFET", "div"): ["VDD", "RD", "RS", "R1", "R2", "IDSS", "VP"],
    ("d-MOSFET", "fixed"): ["VDD", "VGG", "RD", "RG", "IDSS", "VP"],
    ("d-MOSFET", "self"): ["VDD", "RD", "RS", "RG", "IDSS", "VP"],
    ("d-MOSFET", "div"): ["VDD", "RD", "RS", "R1", "R2", "IDSS", "VP"],
    ("e-MOSFET", "fixed"): ["VDD", "VGG", "RD", "RG", "VT", "K"],
    ("e-MOSFET", "div"): ["VDD", "RD", "RS", "R1", "R2", "VT", "K"],
    ("e-MOSFET", "fb"): ["VDD", "RD", "RG", "VT", "K"],
}

BISECTION_STEPS = 200
EPS = 1e-9          # model tolerance used for saturation / boundary checks
CUTOFF_EPS = 1e-12  # tolerance for a - Vt <= 0

# ---------------------------------------------------------------------------
# Small test framework
# ---------------------------------------------------------------------------
FAILURES: list[str] = []
CHECKS = 0


def check(cond: bool, msg: str) -> bool:
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILURES.append(msg)
    return cond


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def rel_close(a: float, b: float, rel: float = 1e-7, abs_tol: float = 1e-9) -> bool:
    return math.isclose(a, b, rel_tol=rel, abs_tol=abs_tol)


# ---------------------------------------------------------------------------
# Independent solver
# ---------------------------------------------------------------------------
def invalid(error_key: str | None, type_: str, bias: str, p: dict | None = None) -> dict:
    return {"ok": False, "accepted": False, "status": "input_invalid",
            "errorKey": error_key, "type": type_, "bias": bias, "p": p or {}}


def solve(type_: str, bias: str, raw: dict | None) -> dict:
    """Independent DC solver (bisection for m > 0). Mirrors the documented contract."""
    keys = PARAM_KEYS.get((type_, bias))
    if keys is None:
        return invalid(None, type_, bias)

    p: dict[str, float] = {}
    for k in keys:
        v = raw.get(k) if raw else None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return invalid(k, type_, bias, p)
        p[k] = float(v)

    def bad(k: str) -> dict:
        return invalid(k, type_, bias, p)

    if p["VDD"] <= 0:
        return bad("VDD")
    if p["RD"] <= 0:
        return bad("RD")
    if "RS" in keys and p["RS"] <= 0:
        return bad("RS")
    if "RG" in keys and p["RG"] <= 0:
        return bad("RG")
    if "R1" in keys and p["R1"] <= 0:
        return bad("R1")
    if "R2" in keys and p["R2"] <= 0:
        return bad("R2")

    is_e = type_ == "e-MOSFET"
    if is_e:
        if p["VT"] <= 0:
            return bad("VT")
        if p["K"] <= 0:
            return bad("K")
        vt, vt_name, k = p["VT"], "VT", p["K"]
    else:
        if p["IDSS"] <= 0:
            return bad("IDSS")
        if p["VP"] >= 0:
            return bad("VP")
        vt, vt_name = p["VP"], "VP"
        k = p["IDSS"] / (p["VP"] ** 2)

    vg_div = None
    if bias == "fixed":
        a, m = p["VGG"], 0.0
    elif bias == "self":
        a, m = 0.0, p["RS"]
    elif bias == "div":
        vg_div = p["VDD"] * p["R2"] / (p["R1"] + p["R2"])
        a, m = vg_div, p["RS"]
    else:  # feedback
        a, m = p["VDD"], p["RD"]

    over = a - vt
    cutoff = over <= CUTOFF_EPS
    quad = None
    vgs_rejected = None

    if cutoff:
        ID, VGS = 0.0, a
    elif m == 0.0:
        VGS = a
        ID = k * over * over
    else:
        # f(VGS) = k(VGS - Vt)^2 + (VGS - a)/m ; f(Vt) = (Vt - a)/m < 0, f(a) = k(a-Vt)^2 > 0
        lo, hi = vt, a
        for _ in range(BISECTION_STEPS):
            mid = 0.5 * (lo + hi)
            f = k * (mid - vt) ** 2 + (mid - a) / m
            if f < 0.0:
                lo = mid
            else:
                hi = mid
        VGS = 0.5 * (lo + hi)
        ID = k * (VGS - vt) ** 2

        # Secondary identity: quadratic in VGS with the physical (+) root.
        A = m * k
        B = 1.0 - 2.0 * m * k * vt
        C = m * k * vt * vt - a
        D = B * B - 4.0 * A * C
        quad = {"A": A, "B": B, "C": C, "D": D}
        if D >= 0.0:
            sq = math.sqrt(D)
            x_phys = (-B + sq) / (2.0 * A)
            x_rej = (-B - sq) / (2.0 * A)
            quad["xPhys"], quad["xRej"] = x_phys, x_rej
            vgs_rejected = x_rej

    if ID < 0.0:
        ID = 0.0

    has_rs = "RS" in keys
    RS = p["RS"] if has_rs else 0.0
    VS = ID * RS
    VD = p["VDD"] - ID * p["RD"]
    VDS = VD - VS
    if bias == "fixed":
        VG = p["VGG"]
    elif bias == "self":
        VG = 0.0
    elif bias == "div":
        VG = vg_div
    else:
        VG = VD

    region_min = VGS - vt
    if cutoff:
        status, accepted = "cutoff", False
    elif type_ == "JFET" and VGS > 1e-9:
        status, accepted = "forward_bias", False
    elif VDS < region_min - EPS:
        status, accepted = "not_saturation", False
    else:
        status, accepted = "valid", True

    return {
        "ok": True, "accepted": accepted, "status": status, "errorKey": None,
        "type": type_, "bias": bias, "isE": is_e, "p": p, "keys": keys,
        "hasRS": has_rs, "RS": RS, "vt": vt, "vtName": vt_name, "k": k,
        "a": a, "m": m, "VGdiv": vg_div, "over": over, "cutoff": cutoff,
        "quad": quad, "vgsRejected": vgs_rejected,
        "ID": ID, "VGS": VGS, "VS": VS, "VD": VD, "VDS": VDS, "VG": VG,
        "regionMin": region_min,
    }


# ---------------------------------------------------------------------------
# Parse circuit data out of index.html (to detect data drift)
# ---------------------------------------------------------------------------
CASE_RE = re.compile(
    r"id:\s*'([^']+)'\s*,\s*(?:label:\s*'[^']*'\s*,\s*)?type:\s*'([^']+)'\s*,\s*"
    r"bias:\s*'([^']+)'\s*,\s*params:\s*\{([^}]*)\}",
    re.S,
)


def parse_cases(html: str, name: str) -> list[dict]:
    m = re.search(r"const\s+" + re.escape(name) + r"\s*=\s*\[(.*?)\n\];", html, re.S)
    if not m:
        raise SystemExit(f"Could not locate const {name} [...] in index.html")
    body = m.group(1)
    out = []
    for mm in CASE_RE.finditer(body):
        cid, type_, bias, pbody = mm.groups()
        params = {k: float(v) for k, v in re.findall(r"(\w+)\s*:\s*(-?\d+(?:\.\d+)?)", pbody)}
        out.append({"id": cid, "type": type_, "bias": bias, "params": params})
    return out


# ---------------------------------------------------------------------------
# Expected reference data (Lab 06 sheet / README table)
# ---------------------------------------------------------------------------
J = {"VDD": 15, "RD": 2, "IDSS": 8, "VP": -4}
D = {"VDD": 15, "RD": 0.5, "IDSS": 8, "VP": -4}
E = {"VDD": 15, "RD": 2, "VT": 2, "K": 1}


def P(base: dict, **extra) -> dict:
    d = dict(base)
    d.update(extra)
    return d


REFERENCE = [
    # id, type, bias, params, expected (rounding of 3 decimals shown in UI)
    ("EE01", "JFET", "fixed", P(J, VGG=-2, RG=1000),
     dict(ID=2.0, VGS=-2.0, VDS=11.0, VG=-2.0, VS=0.0, VD=11.0, regionMin=2.0)),
    ("EE02", "JFET", "self", P(J, RS=1, RG=1000),
     dict(ID=2.0, VGS=-2.0, VDS=9.0, VG=0.0, VS=2.0, VD=11.0, regionMin=2.0)),
    ("EE03", "JFET", "div", P(J, RD=1, RS=1, R1=400, R2=100),
     dict(ID=4.127, VGS=-1.127, VDS=6.746, VG=3.0, VS=4.127, VD=10.873, regionMin=2.873)),
    ("EE04", "d-MOSFET", "fixed", P(D, VGG=1, RG=1000),
     dict(ID=12.5, VGS=1.0, VDS=8.75, VG=1.0, VS=0.0, VD=8.75, regionMin=5.0)),
    ("EE05", "d-MOSFET", "self", P(D, RS=0.2, RG=1000),
     dict(ID=4.689, VGS=-0.938, VDS=11.718, VG=0.0, VS=0.938, VD=12.656, regionMin=3.062)),
    ("EE06", "d-MOSFET", "div", P(D, RS=0.2, R1=400, R2=100),
     dict(ID=11.266, VGS=0.747, VDS=7.114, VG=3.0, VS=2.253, VD=9.367, regionMin=4.747)),
    ("EE07", "e-MOSFET", "fixed", P(E, VGG=4, RG=1000),
     dict(ID=4.0, VGS=4.0, VDS=7.0, VG=4.0, VS=0.0, VD=7.0, regionMin=2.0)),
    ("EE08", "e-MOSFET", "div", P(E, RS=0.5, K=0.5, R1=200, R2=100),
     dict(ID=2.0, VGS=4.0, VDS=10.0, VG=5.0, VS=1.0, VD=11.0, regionMin=2.0)),
    ("EE09", "e-MOSFET", "fb", P(E, VDD=12, RG=1000),
     dict(ID=4.0, VGS=4.0, VDS=4.0, VG=4.0, VS=0.0, VD=4.0, regionMin=2.0)),
]

EXPECTED_DEMOS = {
    "DEMO-RS":  dict(status="valid", ID=1.219, VGS=-2.438, VDS=10.123, VG=0.0, VS=2.438, VD=12.562),
    "DEMO-CUT": dict(status="cutoff", ID=0.0, VGS=1.0, VDS=15.0, VG=1.0, VS=0.0, VD=15.0),
    "DEMO-REG": dict(status="not_saturation", ID=2.0, VGS=-2.0, VDS=0.0, VG=0.0, VS=2.0, VD=2.0),
    "DEMO-FWD": dict(status="forward_bias", ID=9.615, VGS=0.385, VDS=-4.230, VG=10.0, VS=9.615, VD=5.385),
}

# Extra status-boundary cases (hand-computed)
EXTRA_CASES = [
    # JFET fixed exactly at pinch-off -> Cutoff (boundary)
    ("JFET cutoff at VGG = VP", "JFET", "fixed", P(J, VGG=-4, RG=1000),
     dict(status="cutoff", ID=0.0, VGS=-4.0, VDS=15.0, VG=-4.0, VS=0.0, VD=15.0, regionMin=0.0)),
    # JFET fixed below pinch-off -> Cutoff
    ("JFET cutoff below VP", "JFET", "fixed", P(J, VGG=-5, RG=1000),
     dict(status="cutoff", ID=0.0, VGS=-5.0, VDS=15.0, VG=-5.0, VS=0.0, VD=15.0, regionMin=-1.0)),
    # d-MOSFET fixed negative gate beyond VP -> Cutoff
    ("d-MOSFET cutoff below VP", "d-MOSFET", "fixed", P(D, VGG=-4.5, RG=1000),
     dict(status="cutoff", ID=0.0, VGS=-4.5, VDS=15.0, VG=-4.5, VS=0.0, VD=15.0, regionMin=-0.5)),
    # e-MOSFET divider, VG below VT -> Cutoff (VG = 15*20/220 = 1.3636 V)
    ("e-MOSFET divider cutoff", "e-MOSFET", "div", P(E, RS=0.5, K=0.5, R1=200, R2=20),
     dict(status="cutoff", ID=0.0, VGS=15 * 20 / 220, VDS=15.0, VG=15 * 20 / 220, VS=0.0, VD=15.0, regionMin=-0.636)),
    # e-MOSFET feedback with VDD = VT (a = VT) -> Cutoff boundary
    ("e-MOSFET feedback cutoff at VDD = VT", "e-MOSFET", "fb", P(E, VDD=2, RD=2, RG=1000),
     dict(status="cutoff", ID=0.0, VGS=2.0, VDS=2.0, VG=2.0, VS=0.0, VD=2.0, regionMin=0.0)),
    # e-MOSFET fixed VGG below VT but positive -> Cutoff
    ("e-MOSFET fixed cutoff", "e-MOSFET", "fixed", P(E, VGG=1.5, RG=1000),
     dict(status="cutoff", ID=0.0, VGS=1.5, VDS=15.0, VG=1.5, VS=0.0, VD=15.0, regionMin=-0.5)),
    # e-MOSFET fixed with large RD: VGS=4 -> ID=4 mA, VD = 15-16 = -1 V -> VDS < VGS-VT
    ("e-MOSFET region fail (VDS < 0)", "e-MOSFET", "fixed", P(E, VGG=4, RD=4, RG=1000),
     dict(status="not_saturation", ID=4.0, VGS=4.0, VDS=-1.0, VG=4.0, VS=0.0, VD=-1.0, regionMin=2.0)),
    # JFET fixed forward bias (saturation inequality would hold, but VGS > 0)
    ("JFET forward bias (fixed)", "JFET", "fixed", P(J, VGG=1, RG=1000),
     dict(status="forward_bias", ID=12.5, VGS=1.0, VDS=-10.0, VG=1.0, VS=0.0, VD=-10.0, regionMin=5.0)),
    # d-MOSFET positive VGS is legitimate (not forward-bias error)
    ("d-MOSFET positive VGS is valid", "d-MOSFET", "fixed", P(D, VGG=2, RD=0.1, RG=1000),
     dict(status="valid", ID=18.0, VGS=2.0, VDS=13.2, VG=2.0, VS=0.0, VD=13.2, regionMin=6.0)),
    # self-bias with huge RS: VGS approaches VP from above but never reaches cutoff.
    # x = VGS-VP solves 500x^2 + x - 4 = 0  ->  x = (sqrt(8001)-1)/1000 = 0.0884483 V
    ("JFET self-bias with RS=1 MOhm stays valid", "JFET", "self", P(J, RS=1000, RG=1000),
     dict(status="valid", ID=0.0039116, VGS=-3.91155, VDS=11.08063, VG=0.0, VS=3.91155, VD=14.99218,
          regionMin=0.088448)),
]

# Invalid-input cases: (type, bias, params, expected errorKey)
INVALID_CASES = [
    ("JFET", "self", P(J, RS=None, RG=1000), "RS"),
    ("JFET", "self", P(J, RS=0, RG=1000), "RS"),
    ("JFET", "self", P(J, RS=-1, RG=1000), "RS"),
    ("JFET", "self", P(J, VDD=0, RS=1, RG=1000), "VDD"),
    ("JFET", "self", P(J, VDD=-5, RS=1, RG=1000), "VDD"),
    ("JFET", "self", P(J, RD=0, RS=1, RG=1000), "RD"),
    ("JFET", "self", P(J, RD=-2, RS=1, RG=1000), "RD"),
    ("JFET", "self", P(J, RS=1, RG=0), "RG"),
    ("JFET", "div", P(J, RS=1, R1=0, R2=100), "R1"),
    ("JFET", "div", P(J, RS=1, R1=400, R2=-10), "R2"),
    ("JFET", "div", P(J, RS=1, R1=400, R2=None), "R2"),
    ("JFET", "self", P(J, RS=1, RG=1000, IDSS=0), "IDSS"),
    ("JFET", "self", P(J, RS=1, RG=1000, IDSS=-8), "IDSS"),
    ("JFET", "self", P(J, RS=1, RG=1000, VP=0), "VP"),
    ("JFET", "self", P(J, RS=1, RG=1000, VP=2), "VP"),
    ("d-MOSFET", "fixed", P(D, VGG=1, RG=1000, VP=1), "VP"),
    ("e-MOSFET", "fixed", P(E, VGG=4, RG=1000, VT=0), "VT"),
    ("e-MOSFET", "fixed", P(E, VGG=4, RG=1000, VT=-2), "VT"),
    ("e-MOSFET", "fixed", P(E, VGG=4, RG=1000, K=0), "K"),
    ("e-MOSFET", "fixed", P(E, VGG=4, RG=1000, K=-0.5), "K"),
    ("e-MOSFET", "self", P(E, RS=1, RG=1000), None),   # not an allowed Lab 06 combination
    ("JFET", "fb", P(J, RG=1000), None),               # not an allowed Lab 06 combination
    ("unknown", "fixed", {"VDD": 12}, None),
]


# ---------------------------------------------------------------------------
# Check helpers
# ---------------------------------------------------------------------------
def check_physics(r: dict, label: str) -> None:
    """Device law, bias line, KVL and quadratic identities for a solved circuit."""
    if not r["ok"]:
        return
    p, k, vt = r["p"], r["k"], r["vt"]
    if r["status"] == "cutoff":
        check(r["cutoff"] is True and r["over"] <= CUTOFF_EPS, f"{label}: cutoff flag inconsistent")
        check(abs(r["ID"]) < 1e-15, f"{label}: cutoff must have ID = 0")
        check(r["VGS"] == r["a"], f"{label}: cutoff must have VGS = a")
        return
    scale = max(1.0, abs(r["ID"]), abs(r["VGS"]))
    check(abs(r["ID"] - k * (r["VGS"] - vt) ** 2) <= 1e-7 * scale,
          f"{label}: device law residual too large")
    check(abs(r["VGS"] - (r["a"] - r["m"] * r["ID"])) <= 1e-7 * scale,
          f"{label}: bias-line residual too large")
    check(r["VGS"] > vt - 1e-12, f"{label}: conducting solution must satisfy VGS > Vt")
    # quadratic identity (for m > 0)
    if r["m"] > 0:
        qd = r["quad"]
        check(qd is not None and qd["xPhys"] > vt, f"{label}: physical quadratic root missing")
        if qd is not None:
            check(rel_close(qd["xPhys"], r["VGS"], rel=1e-7, abs_tol=1e-9),
                  f"{label}: quadratic root != bisection root ({qd['xPhys']} vs {r['VGS']})")
            A, B, C = qd["A"], qd["B"], qd["C"]
            res = A * r["VGS"] ** 2 + B * r["VGS"] + C
            check(abs(res) <= 1e-6 * max(1.0, abs(A * r["VGS"] ** 2)),
                  f"{label}: quadratic residual too large ({res})")
            check(qd["xRej"] <= vt, f"{label}: rejected root should lie on/below Vt")
            # D = 1 + 4*m*k*(a - Vt) > 0 whenever a > Vt (conduction case)
            check(qd["D"] > 0, f"{label}: discriminant should be positive for a conducting root")
    # KVL / node voltages
    rs = r["RS"]
    check(rel_close(r["VS"], r["ID"] * rs, abs_tol=1e-12), f"{label}: VS KVL")
    check(rel_close(r["VD"], p["VDD"] - r["ID"] * p["RD"], abs_tol=1e-12), f"{label}: VD KVL")
    check(rel_close(r["VDS"], r["VD"] - r["VS"], abs_tol=1e-12), f"{label}: VDS = VD - VS")
    check(rel_close(r["VDS"], p["VDD"] - r["ID"] * (p["RD"] + rs), abs_tol=1e-12),
          f"{label}: load-line KVL")
    # gate node
    if r["bias"] == "fixed":
        check(r["VG"] == p["VGG"], f"{label}: VG fixed")
    elif r["bias"] == "self":
        check(r["VG"] == 0.0, f"{label}: VG self")
    elif r["bias"] == "div":
        check(rel_close(r["VG"], p["VDD"] * p["R2"] / (p["R1"] + p["R2"])), f"{label}: VG divider")
    else:
        check(abs(r["VG"] - r["VD"]) < 1e-12, f"{label}: VG feedback = VD")
    # threshold / region consistency
    check(rel_close(r["regionMin"], r["VGS"] - vt, abs_tol=1e-12), f"{label}: VGS - Vt")
    # classification contract
    st = r["status"]
    if st == "valid":
        check(r["VDS"] >= r["regionMin"] - EPS, f"{label}: valid but not in saturation")
        check(not (r["type"] == "JFET" and r["VGS"] > 1e-9), f"{label}: valid JFET with VGS > 0")
        check(r["accepted"] is True, f"{label}: valid must be accepted")
    elif st == "forward_bias":
        check(r["type"] == "JFET" and r["VGS"] > 1e-9, f"{label}: forward_bias needs JFET VGS > 0")
        check(r["accepted"] is False, f"{label}: forward_bias must not be accepted")
        check(not r["cutoff"], f"{label}: forward_bias is not cutoff")
    elif st == "not_saturation":
        check(r["VDS"] < r["regionMin"] - EPS, f"{label}: not_saturation needs VDS < VGS - Vt")
        check(r["accepted"] is False, f"{label}: not_saturation must not be accepted")
        check(not r["cutoff"] and not (r["type"] == "JFET" and r["VGS"] > 1e-9),
              f"{label}: not_saturation precedence")
    else:
        check(False, f"{label}: unexpected status {st}")


def check_expected(r: dict, exp: dict, label: str, status: str = "valid",
                   tol: float = 6e-4) -> None:
    check(r["status"] == status, f"{label}: status {r['status']} != {status}")
    check(r["accepted"] is (status == "valid"), f"{label}: accepted flag")
    for key in ("ID", "VGS", "VDS", "VG", "VS", "VD", "regionMin"):
        if key in exp:
            got = r.get(key)
            ok = got is not None and math.isfinite(got) and close(got, exp[key], tol)
            check(ok, f"{label}: {key} = {got} expected {exp[key]} (tol {tol})")


# ---------------------------------------------------------------------------
# Randomised case generation (deterministic)
# ---------------------------------------------------------------------------
RNG_SEED = 20261222
N_PER_PAIR = 15


def random_cases(n_per_pair: int = N_PER_PAIR, seed: int = RNG_SEED) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for (type_, bias) in PARAM_KEYS:
        for _ in range(n_per_pair):
            p = {
                "VDD": round(rng.uniform(3.0, 30.0), 2),
                "RD": round(rng.uniform(0.2, 5.0), 2),
                "RG": float(rng.choice([100, 470, 1000, 2200])),
            }
            if "RS" in PARAM_KEYS[(type_, bias)]:
                p["RS"] = round(rng.uniform(0.1, 3.0), 2)
            if "VGG" in PARAM_KEYS[(type_, bias)]:
                p["VGG"] = round(rng.uniform(-8.0, 8.0) if type_ != "e-MOSFET" else rng.uniform(-1.0, 8.0), 2)
            if bias == "div":
                p["R1"] = round(rng.uniform(40.0, 800.0), 1)
                p["R2"] = round(rng.uniform(20.0, 800.0), 1)
            if type_ == "e-MOSFET":
                p["VT"] = round(rng.uniform(0.5, 4.0), 2)
                p["K"] = round(rng.uniform(0.1, 4.0), 2)
            else:
                p["IDSS"] = round(rng.uniform(2.0, 16.0), 2)
                p["VP"] = round(rng.uniform(-8.0, -1.0), 2)
            out.append({"type": type_, "bias": bias, "params": p})
    return out


def build_js_cases(html: str) -> list[dict]:
    """All cases sent to the real JS solver for the cross-check file."""
    cases = []
    for c in parse_cases(html, "REF_CASES"):
        cases.append({"type": c["type"], "bias": c["bias"], "params": c["params"]})
    for c in parse_cases(html, "DEMOS"):
        cases.append({"type": c["type"], "bias": c["bias"], "params": c["params"]})
    for _, type_, bias, params, _exp in EXTRA_CASES:
        cases.append({"type": type_, "bias": bias, "params": params})
    for type_, bias, params, _ek in INVALID_CASES:
        cases.append({"type": type_, "bias": bias, "params": params})
    cases.extend(random_cases())
    return cases


# ---------------------------------------------------------------------------
# Test sections
# ---------------------------------------------------------------------------
def test_reference(html: str) -> None:
    print("\n[1] Reference cases EE01–EE09 (expected table + physics identities)")
    html_ref = parse_cases(html, "REF_CASES")
    check(len(html_ref) == 9, f"index.html should define 9 REF_CASES, got {len(html_ref)}")
    check([c["id"] for c in html_ref] == [r[0] for r in REFERENCE],
          "REF_CASES ids/order differ from EE01..EE09")
    for (cid, type_, bias, params, exp), hc in zip(REFERENCE, html_ref):
        label = cid
        check(hc["id"] == cid and hc["type"] == type_ and hc["bias"] == bias,
              f"{label}: type/bias drift in index.html")
        check(hc["params"] == {k: float(v) for k, v in params.items()},
              f"{label}: params drift in index.html ({hc['params']} vs {params})")
        r = solve(type_, bias, params)
        check_physics(r, label)
        check_expected(r, exp, label)
        print(f"  {cid} {type_:<9} {bias:<5}  ID={r['ID']:8.4f} mA  VGS={r['VGS']:8.4f} V  "
              f"VDS={r['VDS']:8.4f} V  VG={r['VG']:7.4f}  VS={r['VS']:8.4f}  VD={r['VD']:8.4f}  "
              f"[{r['status']}]")


def test_demos(html: str) -> None:
    print("\n[2] Demo scenarios (index.html DEMOS) and extra boundary cases")
    html_demos = parse_cases(html, "DEMOS")
    check(len(html_demos) == 4, f"index.html should define 4 DEMOS, got {len(html_demos)}")
    for hd in html_demos:
        label = hd["id"]
        exp = EXPECTED_DEMOS.get(label)
        if not check(exp is not None, f"{label}: unknown demo id in index.html"):
            continue
        r = solve(hd["type"], hd["bias"], hd["params"])
        check_physics(r, label)
        check_expected(r, exp, label, status=exp["status"])
        print(f"  {label:<9} {hd['type']}/{hd['bias']}: ID={r['ID']:.4f} mA  VGS={r['VGS']:.4f} V  "
              f"VDS={r['VDS']:.4f} V  status={r['status']}")
    check([d["id"] for d in html_demos] == list(EXPECTED_DEMOS), "DEMOS ids differ")
    for label, type_, bias, params, exp in EXTRA_CASES:
        r = solve(type_, bias, params)
        check_physics(r, label)
        if exp["status"] == "valid":
            check_expected(r, exp, label)
        else:
            check_expected(r, exp, label, status=exp["status"])
        print(f"  extra  {label:<44} -> {r['status']:<14} ID={r['ID']:.4f}  VGS={r['VGS']:.4f}  VDS={r['VDS']:.4f}")


def test_invalid() -> None:
    print("\n[3] Input validation contract (INPUT_INVALID + highlighted field)")
    for type_, bias, params, exp_key in INVALID_CASES:
        r = solve(type_, bias, params)
        label = f"{type_}/{bias} {params}"
        check(r["status"] == "input_invalid", f"invalid case not rejected: {label}")
        check(r["accepted"] is False, f"invalid case accepted: {label}")
        check(r["errorKey"] == exp_key, f"invalid case errorKey {r['errorKey']} != {exp_key}: {label}")
    print(f"  {len(INVALID_CASES)} invalid inputs rejected with the expected errorKey")


def test_random() -> None:
    print("\n[4] Randomised property tests (bisection vs quadratic formula, KVL, classification)")
    cases = random_cases()
    stats: dict[str, int] = {}
    combos: set[tuple[str, str]] = set()
    for i, c in enumerate(cases):
        r = solve(c["type"], c["bias"], c["params"])
        label = f"rand[{i}] {c['type']}/{c['bias']}"
        check(r["ok"], f"{label}: random valid-range input was rejected")
        check_physics(r, label)
        stats[r["status"]] = stats.get(r["status"], 0) + 1
        combos.add((c["type"], c["bias"]))
    check(len(combos) == 9, f"expected 9 device/bias combos, covered {len(combos)}")
    check(stats.get("valid", 0) > 0 and stats.get("cutoff", 0) > 0 and
          stats.get("not_saturation", 0) > 0 and stats.get("forward_bias", 0) > 0,
          f"random coverage should hit all statuses, got {stats}")
    print(f"  {len(cases)} random circuits across {len(combos)} device/bias combinations")
    print("  status distribution:", ", ".join(f"{k}={v}" for k, v in sorted(stats.items())))


def test_js_results(html: str) -> None:
    print("\n[5] Cross-check against browser-captured JS solver output (tests/js_results.json)")
    if not JS_RESULTS_PATH.exists():
        print("  SKIPPED — file not present (run the browser capture described in docs/validation.md)")
        return
    payload = json.loads(JS_RESULTS_PATH.read_text(encoding="utf-8"))
    rows = payload["results"] if isinstance(payload, dict) else payload
    cases = build_js_cases(html)
    check(len(rows) == len(cases), f"js_results count {len(rows)} != expected case count {len(cases)}")
    fields = ("ID", "VGS", "VDS", "VG", "VS", "VD", "regionMin", "k", "a", "m")
    mismatches = 0
    for i, (row, case) in enumerate(zip(rows, cases)):
        r = solve(case["type"], case["bias"], case["params"])
        label = f"js[{i}] {case['type']}/{case['bias']}"
        same = (row.get("status") == r["status"]) and (bool(row.get("accepted")) == bool(r["accepted"]))
        if not same:
            mismatches += 1
            check(False, f"{label}: status JS={row.get('status')} PY={r['status']}")
            continue
        ek_js = row.get("errorKey")
        if not check((ek_js or None) == (r.get("errorKey") or None),
                     f"{label}: errorKey JS={ek_js} PY={r.get('errorKey')}"):
            mismatches += 1
            continue
        if r["ok"]:
            for f in fields:
                a, b = row.get(f), r.get(f)
                if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and
                        math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-9)):
                    mismatches += 1
                    check(False, f"{label}: {f} JS={a} PY={b}")
    check(mismatches == 0, f"{mismatches} mismatches between JS solver and independent Python model")
    when = payload.get("generated", "?") if isinstance(payload, dict) else "?"
    print(f"  compared {len(rows)} circuits — JS (index.html solveCircuit, captured {when}) vs Python: "
          f"{'all match' if mismatches == 0 else str(mismatches) + ' MISMATCHES'}")


def main(argv: list[str]) -> int:
    html = HTML_PATH.read_text(encoding="utf-8")
    if len(argv) == 3 and argv[1] == "--write-cases":
        Path(argv[2]).write_text(json.dumps(build_js_cases(html), ensure_ascii=False), encoding="utf-8")
        print(f"wrote {len(build_js_cases(html))} JS cross-check input cases to {argv[2]}")
        return 0

    print("Lab 06 — Independent verification of FET Bias & Q-Point Analyzer")
    print(f"reading {HTML_PATH}")
    test_reference(html)
    test_demos(html)
    test_invalid()
    test_random()
    test_js_results(html)

    print("\n" + "=" * 70)
    if FAILURES:
        print(f"FAILED — {len(FAILURES)} of {CHECKS} checks failed:")
        for f in FAILURES[:40]:
            print("  ✗", f)
        if len(FAILURES) > 40:
            print(f"  ... and {len(FAILURES) - 40} more")
        return 1
    print(f"ALL PASSED — {CHECKS} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
