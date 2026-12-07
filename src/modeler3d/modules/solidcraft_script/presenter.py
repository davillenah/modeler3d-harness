"""Texts of the SolidCraft script report."""
from modeler3d.core.formatting import grouped, number

WORDS = {"es": dict(not_run="No se ejecutó SolidCraft: el guion no está verificado.",
                    failed="SolidCraft falló: {error}", ok="El guion construye lo que describe el modelo.",
                    bad="El guion no coincide con el modelo: {why}."),
         "en": dict(not_run="SolidCraft was not run: the script is not verified.",
                    failed="SolidCraft failed: {error}", ok="The script builds what the model describes.",
                    bad="The script does not match the model: {why}.")}


def extent_text(data):
    """Size of the whole model along x, y and z in metres, or a dash."""
    box = data.get("extent_mm")
    return " × ".join(number((high - low) / 1000, 3) for low, high in zip(box["min"], box["max"])) if box else "–"


def verdict(measured, found, words):
    if not measured["run"]:
        return words["not_run"]
    if "error" in measured:
        return words["failed"].format(error=measured["error"])
    return words["bad"].format(why="; ".join(found)) if found else words["ok"]


def markers(results, tolerance_pct, extent_tolerance_mm, language_code):
    expected, measured = results["expected"], results["measured"]
    return {"COMMAND_COUNT": number(len(results["script"]["commands"]), 0),
            "EXPECTED_BODIES": number(expected["bodies"], 0), "EXPECTED_VOLUME": grouped(expected["volume_mm3"] / 1e9, 4),
            "MEASURED_BODIES": number(measured["bodies"], 0) if "bodies" in measured else "–",
            "MEASURED_VOLUME": grouped(measured["volume_mm3"] / 1e9, 4) if "volume_mm3" in measured else "–",
            "TOLERANCE": number(tolerance_pct, 3), "EXTENT_TOLERANCE": number(extent_tolerance_mm, 1),
            "EXPECTED_EXTENT": extent_text(expected), "MEASURED_EXTENT": extent_text(measured), "VERDICT": verdict(measured, results["problems"], WORDS[language_code])}
