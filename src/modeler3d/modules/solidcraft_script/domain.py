"""Pure comparison of what the model describes with what the tool measured."""


def _volume_gap_pct(expected, measured):
    return abs(measured - expected) / expected * 100 if expected else 0.0


def summarize(measure):
    """The bodies and total volume of a measure of the tool, or a note that it did not run or failed."""
    if measure is None:
        return {"run": False}
    if "error" in measure:
        return {"error": measure["error"], "run": True}
    boxes = [body["bbox"] for body in measure["bodies"]]
    extent = {"max": [round(max(b["max"][i] for b in boxes), 3) for i in range(3)],
              "min": [round(min(b["min"][i] for b in boxes), 3) for i in range(3)]} if boxes else None
    return {"bodies": measure["body_count"], "extent_mm": extent, "run": True,
            "volume_mm3": round(measure["total"]["volume_mm3"], 3)}


def _extent_gap_mm(expected, measured):
    """The largest difference, along any axis, between the corners of the expected and the measured extent."""
    if not expected["extent_mm"] or not measured.get("extent_mm"):
        return 0.0
    return max(abs(a - b) for key in ("min", "max") for a, b in zip(expected["extent_mm"][key], measured["extent_mm"][key]))


def problems(expected, measured, tolerance_pct, extent_tolerance_mm):
    """Why the script does not build the model; empty when it does or when the tool did not run."""
    if not measured["run"]:
        return []
    if "error" in measured:
        return [f"SolidCraft failed: {measured['error']}"]
    found = []
    if measured["bodies"] != expected["bodies"]:
        found.append(f"SolidCraft built {measured['bodies']} bodies and the model has {expected['bodies']}")
    gap = _volume_gap_pct(expected["volume_mm3"], measured["volume_mm3"])
    if gap > tolerance_pct:
        found.append(f"the volume differs by {gap:.3f} % (more than {tolerance_pct:g} %)")
    shift = _extent_gap_mm(expected, measured)
    if shift > extent_tolerance_mm:
        found.append(f"the extent differs by {shift:.1f} mm (more than {extent_tolerance_mm:g} mm): placement or orientation")
    return found
