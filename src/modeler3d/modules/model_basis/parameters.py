"""Validated inputs of the model basis."""
from dataclasses import dataclass

from modeler3d.core.errors import ParameterError
from modeler3d.core.parameters import ParameterReader
from modeler3d.shared.model import IDENTIFIER


@dataclass(frozen=True)
class Identity:
    name: str
    client: str
    site: str
    locality: str


@dataclass(frozen=True)
class Material:
    id: str
    name: str
    density_kg_m3: float


@dataclass(frozen=True)
class Parameters:
    identity: Identity
    latitude: object  # degrees, or None when the project does not declare it
    decimals: int
    materials: tuple


def _material(reader):
    identifier = reader.text("id")
    if not IDENTIFIER.match(f"material.{identifier}"):
        raise ParameterError(f"{reader.data!r}: material id {identifier!r} must be lower case words and hyphens")
    return Material(identifier, reader.text("name"), reader.number("density_kg_m3", minimum=0.1))


def parse(raw):
    reader = ParameterReader(raw, "model-basis")
    project = reader.section("project")
    identity = Identity(project.text("name"), project.text("client", ""), project.text("site", ""),
                        project.text("locality", ""))
    latitude = reader.section("location").raw("latitude", None)
    decimals = reader.section("precision").integer("decimals", minimum=0, maximum=6)
    return Parameters(identity, latitude, decimals, tuple(_material(m) for m in reader.items("materials")))
