"""Writes the files of a finished run where the user asks: the script of a backend and what its tool builds from it."""
import os
from pathlib import Path

from modeler3d.backends import bimcraft, solidcraft
from modeler3d.shared.layers import only_layer
from modeler3d.core.errors import ContractError, DataSourceError
from modeler3d.core.handover import read_exchange
from modeler3d.core.hidden import ensure_internal
from modeler3d.core.storage import read_json, write_json

SCRIPT_OUTPUT = "solid.script"
BASE, DESIGN = "base", "design"
STEMS = {None: "model", BASE: "model-base", DESIGN: "model-con-panel"}  # one name for each layer, one folder for all
PARTS_FOLDER = "parts"  # inside the hidden folder: each part built apart is for the harness, not for the user


def stem_of(layer):
    """File name, without extension, of the model of a layer (or of the whole model)."""
    return STEMS[layer]


def _keep(path, directory):
    """Move a file the user does not read (a script, an image) into the hidden folder, replacing an earlier one."""
    target = Path(directory) / Path(path).name
    os.replace(path, target)
    return target


def solidcraft_script(project):
    """The script published by the last run of the project."""
    exchange = read_exchange(project)
    for envelope in exchange["modules"]:
        for output in envelope["outputs"]:
            if output["name"] == SCRIPT_OUTPUT:
                return output["value"]
    raise ContractError(f"the last run of the project did not publish {SCRIPT_OUTPUT}")


def export_solidcraft(project, directory, tool=None, script=None, stem="model"):
    """Writes the STEP file and the design the script builds into ``directory``; the script and the picture go hidden.

    The script is built from ``directory`` so that the relative paths of a reference are the ones the design keeps.
    Without the tool only the script is written.
    """
    directory = Path(directory)
    hidden = ensure_internal(directory)
    script_path = write_json(directory / f"{stem}.solidcraft.json", script or solidcraft_script(project))
    built = [directory / f"{stem}.step", directory / f"{stem}.sc"]
    try:
        error = None if tool is None else tool.build(script_path, built)
    finally:
        script_path = _keep(script_path, hidden)
    if tool is None:
        return [script_path]
    if error:
        raise DataSourceError(f"SolidCraft could not build the script: {error}")
    image = hidden / f"{stem}-iso.png"
    error = tool.snapshot(directory / f"{stem}.sc", image)
    if error:
        raise DataSourceError(f"SolidCraft could not draw the model: {error}")
    return [script_path, *built, image]


BIM_EXTENSIONS = (".ifc", ".bimc")
NEUTRAL_OUTPUT = "model.neutral"


def neutral_model(project):
    """The neutral model published by the last run of the project."""
    exchange = read_exchange(project)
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


def _reach(target, start):
    """The path from ``start`` to ``target`` with forward slashes; absolute when they are on different drives."""
    try:
        return os.path.relpath(target, start).replace(os.sep, "/")
    except ValueError:
        return Path(target).as_posix()


def export_bimcraft(project, directory, tool=None, layer=None, xref=None, library=None, stem="model"):
    """Writes the IFC4 file and the BIMCraft project into ``directory``; the script that builds them goes hidden.

    With ``library`` (the folder of the components of the harness) each family the model draws is saved there as its
    own file, and the index of the library names it.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    model = only_layer(neutral_model(project), layer)
    reach = None if library is None else _reach(Path(library).resolve(), directory.resolve())
    script_path = directory / f"{stem}.bimcraft.txt"
    script_path.write_text(bimcraft.script(model, xref, reach), encoding="utf-8", newline="\n")
    built = [directory / f"{stem}{extension}" for extension in BIM_EXTENSIONS]
    if library is not None and tool is not None:
        Path(library).mkdir(parents=True, exist_ok=True)
    try:
        error = None if tool is None else tool.build(script_path, built)
    finally:
        script_path = _keep(script_path, ensure_internal(directory))
    if tool is None:
        return [script_path]
    if error:
        raise DataSourceError(f"BIMCraft could not build the script: {error}")
    saved = [] if library is None else _index(Path(library), bimcraft.catalog(model))
    return [script_path, *built, *saved]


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
