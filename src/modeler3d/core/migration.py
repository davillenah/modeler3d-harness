"""Move a project laid out the old way (project file, inputs and checklist in view) into the hidden folder."""
import shutil
from pathlib import Path

from modeler3d.core.errors import ProjectError
from modeler3d.core.hidden import ensure_internal
from modeler3d.core.project import PROJECT_FILE

MOVED = (PROJECT_FILE, "inputs", "pending-data.md")


def _move(source, target):
    if target.exists():
        raise ProjectError(f"{target} already exists; the project is half migrated, resolve it by hand")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(target))


def migrate(directory):
    """Returns what was moved, as paths relative to the project. Nothing is overwritten and nothing is lost."""
    directory = Path(directory)
    if not (directory / PROJECT_FILE).is_file():
        raise ProjectError(f"{directory}: no {PROJECT_FILE} in view; there is nothing to migrate")
    hidden, moved = ensure_internal(directory), []
    for name in MOVED:
        if (directory / name).exists():
            _move(directory / name, hidden / name)
            moved.append(name)
    return moved
