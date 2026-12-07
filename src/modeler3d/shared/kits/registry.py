"""The kits the harness has, by name. A new discipline adds a kit here without touching the modules."""
from modeler3d.core.errors import ParameterError
from modeler3d.shared.kits import photovoltaic

KITS = {"photovoltaic": photovoltaic}


def kit_named(name):
    try:
        return KITS[name]
    except KeyError as error:
        raise ParameterError(f"unknown kit {name!r}; available: {', '.join(sorted(KITS))}") from error


def published_names():
    """Every output name some kit reads: they are optional requirements of the intake."""
    return sorted({name for kit in KITS.values() for name in kit.NAMES})
