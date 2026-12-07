"""Calculation record of the model basis."""
from modeler3d.modules.model_basis import domain


def record(parameters, results):
    return {"settings": results, "problems": domain.problems(parameters)}
