"""One envelope with the design data another harness asks for. The request is a profile file, not code."""
from modeler3d.contracts.envelope import Envelope, load_envelope
from modeler3d.core.errors import ContractError, ProjectError
from modeler3d.core.parameters import ParameterReader
from modeler3d.core.storage import read_json, write_json

HANDOVER_MODULE = "design-handover"
HANDOVER_VERSION = "1.0.0"
FOLDER = "handoff"


def select(exchange, names, allow_synthetic=False):
    """The requested outputs of a complete exchange file, each validated against the contract.

    Invented data is refused unless the caller declares the whole exercise fictitious (``allow_synthetic``).
    """
    if exchange.get("synthetic_data") and not allow_synthetic:
        raise ContractError("the data of this project is invented: it is not handed to another harness")
    published = {o.name: o for item in exchange["modules"] for o in load_envelope(item).outputs}
    missing = [name for name in names if name not in published]
    if missing:
        raise ContractError(f"nobody publishes: {', '.join(missing)}")
    return [published[name] for name in names]


def read_exchange(project):
    """The exchange file of the last run; a project that was never run has none."""
    path = project.build_path / "exchange.json"
    if not path.is_file():
        raise ProjectError(f"{path}: run the project first")
    return read_json(path)


def write_handover(project, profile_path, allow_synthetic=False):
    """Writes ``.modeler3d/build/handoff/<profile>.json`` from the last run of the project."""
    reader = ParameterReader(read_json(profile_path), "profile")
    exchange = read_exchange(project)
    outputs = select(exchange, reader.raw("outputs"), allow_synthetic)
    envelope = Envelope.create(project.discipline, project.id, HANDOVER_MODULE, HANDOVER_VERSION, outputs)
    return write_json(project.build_path / FOLDER / f"{reader.text('consumer')}.json", envelope.to_dict())
