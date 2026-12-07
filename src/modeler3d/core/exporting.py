"""Writes the files of a finished run where the user asks: the script of a backend and what its tool builds from it."""
import os
from pathlib import Path

from modeler3d.backends import bimcraft, solidcraft
from modeler3d.shared.layers import only_layer
from modeler3d.core.errors import ContractError, DataSourceError
from modeler3d.core.storage import read_json, write_json

SCRIPT_OUTPUT = "solid.script"
SCRIPT_FILE = "model.solidcraft.json"
BUILT_FILES = ("model.step", "model.sc")
IMAGE_FILE = "model-iso.png"


def solidcraft_script(project):
    """The script published by the last run of the project."""
    exchange = read_json(project.build_path / "exchange.json")
    for envelope in exchange["modules"]:
        for output in envelope["outputs"]:
            if output["name"] == SCRIPT_OUTPUT:
                return output["value"]
    raise ContractError(f"the last run of the project did not publish {SCRIPT_OUTPUT}")


def export_solidcraft(project, directory, tool=None, script=None):
    """Writes the script into ``directory`` and, with the tool, the STEP file and the design it builds."""
    directory = Path(directory)
    script_path = write_json(directory / SCRIPT_FILE, script or solidcraft_script(project))
    if tool is None:
        return [script_path]
    error = tool.build(script_path, [directory / name for name in BUILT_FILES])
    if error:
        raise DataSourceError(f"SolidCraft could not build the script: {error}")
    image = directory / IMAGE_FILE
    error = tool.snapshot(directory / "model.sc", image)
    if error:
        raise DataSourceError(f"SolidCraft could not draw the model: {error}")
    return [script_path, *(directory / name for name in BUILT_FILES), image]


BIM_SCRIPT_FILE = "model.bimcraft.txt"
BIM_FILES = ("model.ifc", "model.bimc")
NEUTRAL_OUTPUT = "model.neutral"


def neutral_model(project):
    """The neutral model published by the last run of the project."""
    exchange = read_json(project.build_path / "exchange.json")
    for envelope in exchange["modules"]:
        for output in envelope["outputs"]:
            if output["name"] == NEUTRAL_OUTPUT:
                return output["value"]
    raise ContractError(f"the last run of the project did not publish {NEUTRAL_OUTPUT}")


def export_parts(project, directory, tool=None, layer=None):
    """Every distinct part of the model on its own, built apart at the origin: one STEP file and one SolidCraft design.

    The assembly (the whole model) is made of instances of these parts. Without the tool nothing is written.
    """
    directory = Path(directory)
    written = []
    if tool is None:
        return written
    for part in only_layer(neutral_model(project), layer)["parts"]:
        script_path = write_json(directory / f"{part['id']}.solidcraft.json", {"commands": solidcraft.part_commands(part)})
        outputs = [directory / f"{part['id']}.step", directory / f"{part['id']}.sc"]
        error = tool.build(script_path, outputs)
        script_path.unlink()
        if error:
            raise DataSourceError(f"SolidCraft could not build the part {part['id']}: {error}")
        written += outputs
    return written


LIBRARY_INDEX = "index.json"


def export_bimcraft(project, directory, tool=None, layer=None, xref=None, library=None):
    """Writes the BIMCraft script into ``directory`` and, with the tool, the IFC4 file and the BIMCraft project.

    With ``library`` (the folder of the components of the harness) each family the model draws is saved there as its
    own file, and the index of the library names it.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    model = only_layer(neutral_model(project), layer)
    reach = None if library is None else os.path.relpath(Path(library).resolve(), directory.resolve()).replace(os.sep, "/")
    script_path = directory / BIM_SCRIPT_FILE
    script_path.write_text(bimcraft.script(model, xref, reach), encoding="utf-8", newline="\n")
    if tool is None:
        return [script_path]
    if library is not None:
        Path(library).mkdir(parents=True, exist_ok=True)
    error = tool.build(script_path, [directory / name for name in BIM_FILES])
    if error:
        raise DataSourceError(f"BIMCraft could not build the script: {error}")
    saved = [] if library is None else _index(Path(library), bimcraft.catalog(model))
    return [script_path, *(directory / name for name in BIM_FILES), *saved]


def _index(library, entries):
    """Adds the families saved in ``library`` to its index (one entry for each file, the newest kept), sorted by name."""
    path = library / LIBRARY_INDEX
    known = {entry["file"]: entry for entry in (read_json(path)["components"] if path.is_file() else [])}
    made = [entry for entry in entries if (library / entry["file"]).is_file()]
    known.update({entry["file"]: entry for entry in made})
    write_json(path, {"components": [known[name] for name in sorted(known)]})
    return [library / entry["file"] for entry in made] + [path]


def layer_script(project, layer, xref=None):
    """The SolidCraft script of one layer of the model; with ``xref`` the other layer comes in as a linked design."""
    return solidcraft.script(only_layer(neutral_model(project), layer), xref)
