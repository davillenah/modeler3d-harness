"""A project holds the data of one job; the engine and the modules hold none."""
from dataclasses import dataclass
from pathlib import Path

from modeler3d.core import installation
from modeler3d.core.errors import ProjectError
from modeler3d.core.hidden import INTERNAL
from modeler3d.core.parameters import ParameterReader
from modeler3d.core.storage import read_json

PROJECT_FILE = "project.json"
FEDERATED = "federated"  # models of several disciplines in one federated model
SYSTEM_TYPES = (FEDERATED, "single-discipline")


def home(directory):
    """Where the project file and the inputs live: the hidden folder; a project laid out the old way keeps them in view."""
    directory = Path(directory)
    hidden = directory / INTERNAL
    return hidden if (hidden / PROJECT_FILE).is_file() or not (directory / PROJECT_FILE).is_file() else directory


def _flag(reader, key):
    value = reader.raw(key, False)
    if not isinstance(value, bool):
        raise ProjectError(f"project.{key}: use true or false")
    return value


@dataclass(frozen=True)
class Project:
    id: str
    discipline: str
    modules: tuple
    imports: tuple
    plugin_directories: tuple
    publish: dict
    directory: Path
    system_type: str = FEDERATED
    installation: object = None  # core.installation.Installation, when the project declares it
    synthetic_data: bool = False  # invented inputs: every report says so and stays open
    template_prefix: str = ""  # optional set of templates, e.g. "AR-": modules without that set use their default
    language: str = "es"  # the language the user chose for what is delivered

    @classmethod
    def load(cls, directory):
        directory = Path(directory).resolve()
        reader = ParameterReader(read_json(home(directory) / PROJECT_FILE), "project")
        system = reader.text("system_type", FEDERATED)
        if system not in SYSTEM_TYPES:
            raise ProjectError(f"project.system_type: use one of {', '.join(SYSTEM_TYPES)}")
        return cls(reader.text("id"), reader.text("discipline"), tuple(reader.raw("modules")),
                   tuple(directory / p for p in reader.raw("imports", [])),
                   tuple(directory / p for p in reader.raw("plugin_directories", [])),
                   reader.raw("publish", {}), directory, system,
                   installation.parse(reader.raw("installation", None)), _flag(reader, "synthetic_data"),
                   reader.text("template_prefix", ""), reader.text("language", "es"))

    @property
    def home(self):
        return home(self.directory)

    def inputs_path(self, module_id):
        return self.home / "inputs" / f"{module_id}.json"

    def assets_path(self, module_id):
        """Static files (photos, drawings) that the module report references."""
        return self.directory / "assets" / module_id

    def translation_path(self, module_id, language):
        """Translated wording of the inputs of one module."""
        return self.home / "inputs" / "i18n" / language / f"{module_id}.json"

    def translated_assets_path(self, module_id, language):
        return self.directory / "assets" / "i18n" / language / module_id

    @property
    def build_path(self):
        return self.directory / INTERNAL / "build"

    @property
    def cache_path(self):
        return self.directory / INTERNAL / "cache"
