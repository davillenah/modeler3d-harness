"""Wording a module chooses from the description of the installation.

A module may ship ``installation.<language>.json``: for a dimension of the installation, the clauses of each of its
values. ``undeclared`` names the option of a project that does not describe its installation; ``fallback`` names the
generic option used, and stated as an open matter, for a value without wording of its own.

A dimension named ``module:<id>`` is not a property of the installation but of the project: its options are
``present`` and ``absent`` according to whether that module is one of the modules the project runs. It lets a
sentence name a memo only when the memo is issued.
"""
from modeler3d.core import clauses
from modeler3d.core.errors import ParameterError
from modeler3d.core.installation import MESSAGES
from modeler3d.core.storage import read_json

MODULE_PREFIX, PRESENT, ABSENT = "module:", "present", "absent"
PLACEHOLDER_COUNTRY = "XX"  # the code the invented examples use: the generic wording is the intended one


def markers(manifest, installation, language, values, system_type="federated", modules_present=()):
    """The clause markers for this installation and the open matters of the choice."""
    path = manifest.directory / f"installation.{language}.json"
    if not path.is_file():
        return {}, []
    wording, matters = {}, []
    for dimension, group in read_json(path).items():
        if dimension.startswith(MODULE_PREFIX):
            present = dimension[len(MODULE_PREFIX):] in modules_present
            wording.update(group["options"][PRESENT if present else ABSENT])
            continue
        value = getattr(installation, dimension) if installation else group["undeclared"]
        if value not in group["options"]:
            if "fallback" not in group:
                raise ParameterError(f"{manifest.id}: there is no wording for {dimension} {value!r}")
            if not (dimension == "country" and value == PLACEHOLDER_COUNTRY):
                matters.append(MESSAGES[language]["generic"].format(value=value))
            value = group["fallback"]
        wording.update(group["options"][value])
    return clauses.render(wording, values), matters
