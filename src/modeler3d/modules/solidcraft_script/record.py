"""Calculation record of the SolidCraft script."""


def record(parameters, results):
    return {"commands": len(results["script"]["commands"]), "expected": results["expected"],
            "measured": results["measured"], "problems": results["problems"]}
