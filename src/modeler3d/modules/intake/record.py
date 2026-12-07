"""Calculation record of the intake."""


def record(parameters, results):
    return {"counts": [{"discipline": d, "elements": n} for d, n in results.counts],
            "matters": list(results.matters),
            "requests": [r.to_dict() for r in results.requests],
            "sources": [{"discipline": s.discipline, "kit": s.kit} for s in parameters.sources], "base": parameters.base is not None,
            "design": parameters.design is not None}
