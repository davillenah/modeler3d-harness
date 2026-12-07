"""Writes the files of a finished run where the user asks: the script of a backend and what its tool builds from it."""
from pathlib import Path

from modeler3d.backends import bimcraft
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


def export_solidcraft(project, directory, tool=None):
    """Writes the script into ``directory`` and, with the tool, the STEP file and the design it builds."""
    directory = Path(directory)
    script_path = write_json(directory / SCRIPT_FILE, solidcraft_script(project))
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


def export_bimcraft(project, directory, tool=None):
    """Writes the BIMCraft script into ``directory`` and, with the tool, the IFC4 file and the BIMCraft project."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    script_path = directory / BIM_SCRIPT_FILE
    script_path.write_text(bimcraft.script(neutral_model(project)), encoding="utf-8", newline="\n")
    if tool is None:
        return [script_path]
    error = tool.build(script_path, [directory / name for name in BIM_FILES])
    if error:
        raise DataSourceError(f"BIMCraft could not build the script: {error}")
    return [script_path, *(directory / name for name in BIM_FILES)]
