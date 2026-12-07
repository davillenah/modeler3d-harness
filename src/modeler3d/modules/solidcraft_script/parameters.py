"""Validated inputs of the SolidCraft script."""
from dataclasses import dataclass

from modeler3d.core.parameters import ParameterReader


@dataclass(frozen=True)
class Parameters:
    volume_tolerance_pct: float
    extent_tolerance_mm: float
    measure: object = None  # what the tool measures for a script; None when the tool is not available


def parse(raw):
    reader = ParameterReader(raw, "solidcraft-script")
    return Parameters(reader.number("volume_tolerance_pct", minimum=0, maximum=10),
                      reader.number("extent_tolerance_mm", minimum=0, maximum=1000))
