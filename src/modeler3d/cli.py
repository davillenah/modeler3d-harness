"""Command line interface."""
import argparse
import os
import json
import datetime
import sys
from pathlib import Path

from modeler3d.contracts.envelope import load_envelope
from modeler3d.core.council import DECISIONS, Council
from modeler3d.core.errors import ContractError, HarnessError, KnowledgeError, ProjectError
from modeler3d.core.handover import write_handover
from modeler3d.core.language import DEFAULT, LANGUAGES
from modeler3d.core import scaffold
from modeler3d.core.pipeline import STATUS_FILE, Pipeline
from modeler3d.core.project import add_import
from modeler3d.core.show import SUBJECTS, read as read_subject
from modeler3d.core.project import FEDERATED, SYSTEM_TYPES, Project
from modeler3d.core.registry import Registry
from modeler3d.core.schema import infer
from modeler3d.core.migration import migrate
from modeler3d.core.exporting import (BASE, DESIGN, PARTS_FOLDER, export_bimcraft, export_parts, export_solidcraft,
                                       layer_script, stem_of)
from modeler3d.core.hidden import ensure_internal
from modeler3d.core.services import BimCraftTool, OfflineTransport, SolidCraftTool
from modeler3d.core.simulation import latest_number, refresh, revise, simulate
from modeler3d.core.storage import read_json, read_text, write_json
from modeler3d.knowledge.library import FOLDER as LIBRARY_FOLDER
from modeler3d.knowledge.library import BLOCK_PAGES, Library
from modeler3d.knowledge.standards import Standards
from modeler3d.knowledge.repository import STATUSES, KnowledgeBase

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KNOWLEDGE = ROOT / "knowledge" / "research.json"
COMPONENTS = ROOT / "components"
PROFILES = ROOT / "handoffs"
INPUT_SCHEMAS = ROOT / "schemas" / "inputs"
LIBRARY = ROOT / LIBRARY_FOLDER
STANDARDS = ROOT / "knowledge" / "standards"


def _add_library(commands):
    library = commands.add_parser("library", help="private standards and documents the experts learn from")
    library.add_argument("--root", default=str(LIBRARY))
    steps = library.add_subparsers(dest="action")
    done = steps.add_parser("done", help="record that an expert studied a document")
    done.add_argument("document")
    done.add_argument("--by", required=True)
    split = steps.add_parser("split", help="write the text of a document in blocks of pages")
    split.add_argument("document")
    split.add_argument("--pages", type=int, default=BLOCK_PAGES)


def _add_standards(commands):
    standards = commands.add_parser("standards", help="data extracted from published standards")
    steps = standards.add_subparsers(dest="action")
    find = steps.add_parser("search", help="tables whose title or keywords contain every word")
    find.add_argument("words", nargs="+")
    show = steps.add_parser("show", help="print one table as JSON")
    show.add_argument("standard")
    show.add_argument("table")


def _add_council(commands):
    council = commands.add_parser("council", help="debate and decision of the design of a project")
    council.add_argument("project", help="project directory")
    steps = council.add_subparsers(dest="action")
    steps.add_parser("propose", help="record the proposal of the council").add_argument("file")
    decide = steps.add_parser("decide", help="record the decision of the user")
    decide.add_argument("decision", choices=DECISIONS)
    decide.add_argument("--reason", default="")


def _add_run(commands):
    run = commands.add_parser("run", help="run every module of a project")
    run.add_argument("project", help="project directory")
    run.add_argument("--no-figures", action="store_true")
    run.add_argument("--offline", action="store_true", help="use only cached external data")
    run.add_argument("--no-tool", action="store_true", help="do not run the modelling tools to verify the outputs")
    run.add_argument("--all", action="store_true", help="calculate every module again, even the unchanged ones")
    run.add_argument("--lang", default=DEFAULT, choices=sorted(LANGUAGES), help="report language")


def _add_export(commands):
    export = commands.add_parser("export", help="write the model (SolidCraft, STEP, IFC, BIMCraft) and each part apart")
    export.add_argument("project", help="project directory, already run")
    export.add_argument("--out", required=True, help="folder of the models, normally the folder of the project; keep it outside the repository")
    export.add_argument("--parts-folder", default=PARTS_FOLDER, help="folder, inside the hidden folder of --out, for each part built apart")
    export.add_argument("--layer", choices=(BASE, DESIGN), help="export only this layer of the model (default: all)")
    export.add_argument("--xref-folder", help="folder of the base layer to link; default: --out, where model-base was exported")
    export.add_argument("--no-tool", action="store_true", help="write only the scripts")
    export.add_argument("--library-folder", default=str(COMPONENTS), help="folder of the library of components: every family is saved there")
    export.add_argument("--no-library", action="store_true", help="do not save the families in the library")


def _add_handoff(commands):
    showing = commands.add_parser("show", help="print, as JSON, what this harness knows about a project (read-only)")
    showing.add_argument("project", help="project directory")
    showing.add_argument("what", choices=SUBJECTS)
    imported = commands.add_parser("import", help="list an envelope from another discipline under the imports of this project")
    imported.add_argument("project", help="project directory")
    imported.add_argument("envelope", help="envelope file to list")
    handoff = commands.add_parser("handoff", help="write the design data requested by another harness")
    handoff.add_argument("project", help="project directory, already run")
    handoff.add_argument("--profile", required=True, help="name of a file in handoffs/")
    handoff.add_argument("--allow-synthetic", action="store_true",
                         help="hand over invented data too (only for a project declared fictitious by the coordinator)")


def build_parser():
    parser = argparse.ArgumentParser(prog="modeler3d", description="3D modeler harness: one federated model from the data of any discipline")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("modules", help="list the available modules")
    _add_run(commands)
    _add_export(commands)
    commands.add_parser("migrate", help="move the project file, the inputs and the checklist of an old project into the hidden folder").add_argument("project")
    _add_handoff(commands)
    new = commands.add_parser("new", help="create a blank project with every datum to be filled in")
    new.add_argument("directory")
    new.add_argument("--from", dest="source", help="existing project whose modules and wording are kept")
    new.add_argument("--system", default=FEDERATED, choices=SYSTEM_TYPES, help="without --from")
    simulation = commands.add_parser("simulate", help="run the design, in the language the user chose, into the next numbered simulation folder")
    simulation.add_argument("project", help="project directory")
    simulation.add_argument("--no-figures", action="store_true")
    simulation.add_argument("--offline", action="store_true", help="use only cached external data")
    simulation.add_argument("--no-tool", action="store_true", help="do not run the modelling tools to verify the outputs")
    simulation.add_argument("--revise", type=int, metavar="NNN",
                            help="run the design again inside this existing simulation instead of creating a new one")
    simulation.add_argument("--lang", nargs="+", choices=sorted(LANGUAGES), default=None,
                            help="language(s) to produce; default: the project language (project.json \"language\", else es)")
    simulation.add_argument("--reason", default="", help="why the simulation is revised (with --revise)")
    status = commands.add_parser("status", help="tell whether the documents of a project may be issued")
    status.add_argument("project", help="project directory, already run")
    missing = commands.add_parser("missing", help="list the input values of a project that are still empty")
    missing.add_argument("project", help="project directory")
    schemas = commands.add_parser("schemas", help="regenerate the input schemas from a project")
    schemas.add_argument("project", help="project directory")
    check = commands.add_parser("validate", help="validate an exchange envelope or exchange file")
    check.add_argument("file")
    _add_library(commands)
    _add_standards(commands)
    _add_council(commands)
    knowledge = commands.add_parser("knowledge", help="research knowledge base")
    knowledge.add_argument("--file", default=str(DEFAULT_KNOWLEDGE))
    actions = knowledge.add_subparsers(dest="action", required=True)
    actions.add_parser("search").add_argument("query")
    actions.add_parser("list", help="every stored question: read it before researching")
    actions.add_parser("import", help="add a JSON list of research results").add_argument("results")
    add = actions.add_parser("add")
    for name in ("topic", "question", "finding"):
        add.add_argument(f"--{name}", required=True)
    add.add_argument("--status", required=True, choices=STATUSES)
    add.add_argument("--source", action="append", default=[])
    return parser


def _modules(_arguments):
    registry = Registry.discover()
    for module_id in registry.ids():
        manifest = registry.get(module_id)
        print(f"{manifest.id} {manifest.version} - {manifest.title}")


def _run(arguments):
    project = Project.load(arguments.project)
    registry = Registry.discover(*project.plugin_directories)
    transport = OfflineTransport() if arguments.offline else None
    pipeline = Pipeline(project, registry, draw_figures=not arguments.no_figures, transport=transport,
                        report_language=arguments.lang, force=arguments.all,
                        tool=None if arguments.no_tool else SolidCraftTool.locate())
    for report in pipeline.run():
        state = "unchanged" if report.module_id in pipeline.reused else "calculated"
        print(f"[ok] {report.module_id}: {len(report.envelope.outputs)} outputs ({state})")
        if report.changed:
            print("     changed since last run: " + ", ".join(report.changed))
        for warning in report.warnings:
            print("     WARNING: " + warning)
        for path in report.published:
            print(f"     published: {path}")
    for module_id, reason in pipeline.skipped.items():
        print(f"[skipped] {module_id}: {reason}")
    print(f"Build directory: {project.build_path}")


def _export(arguments):
    project = Project.load(arguments.project)
    tool = None if arguments.no_tool else SolidCraftTool.locate()
    bim = None if arguments.no_tool else BimCraftTool.locate()
    layer, stem = arguments.layer, stem_of(arguments.layer)
    xref_sc = xref_bim = None
    if layer == DESIGN:
        base = arguments.xref_folder or arguments.out
        xref_sc, xref_bim = (_relative(base, arguments.out, f"{stem_of(BASE)}{ext}") for ext in (".sc", ".bimc"))
        if not arguments.no_tool and not (Path(base) / f"{stem_of(BASE)}.bimc").is_file():
            raise ProjectError(f"{stem_of(DESIGN)} links {stem_of(BASE)}: export the base layer first (--layer base)")
    script = layer_script(project, layer, xref_sc) if layer else None
    for path in export_solidcraft(project, arguments.out, tool, script, stem):
        print(f"written: {path}")
    parts = ensure_internal(arguments.out) / arguments.parts_folder
    for path in export_parts(project, parts, tool, layer):
        print(f"written: {path}")
    library = None if arguments.no_library else arguments.library_folder
    for path in export_bimcraft(project, arguments.out, bim, layer, xref_bim, library, stem):
        print(f"written: {path}")
    if tool is None:
        print("the tool was not run: only the script was written")


def _relative(folder, out, name):
    """Path of a file of ``folder`` as seen from ``out``: the reference keeps working when both move together."""
    return os.path.relpath(Path(folder) / name, Path(out)).replace("\\", "/")


def _migrate(arguments):
    for name in migrate(arguments.project):
        print(f"moved into the hidden folder: {name}")


def _show(arguments):
    print(json.dumps(read_subject(arguments.what, arguments.project), ensure_ascii=False, indent=1))


def _import(arguments):
    print("imported" if add_import(arguments.project, arguments.envelope) else "already imported")


def _handoff(arguments):
    project = Project.load(arguments.project)
    profile = PROFILES / f"{arguments.profile}.json"
    if not profile.is_file():
        offered = ", ".join(sorted(p.stem for p in PROFILES.glob("*.json"))) or "none"
        raise ProjectError(f"no handoff profile named {arguments.profile!r}; available: {offered}")
    print(f"written: {write_handover(project, profile, arguments.allow_synthetic)}")


def _new(arguments):
    if arguments.source:
        count = scaffold.from_project(arguments.directory, arguments.source)
    else:
        registry = Registry.discover()
        modules = [m for m in registry.ids()
                   if not registry.get(m).systems or arguments.system in registry.get(m).systems]
        count = scaffold.from_schemas(arguments.directory, INPUT_SCHEMAS, modules, arguments.system)
    print(f"created {arguments.directory}: {count} values to fill in, listed in {scaffold.PENDING_FILE}")


def _missing(arguments):
    """Every empty input value at once, by module: a run stops at the first one it meets. Some may be derived by the design."""
    project = Project.load(arguments.project)
    total = 0
    for module_id in project.modules:
        file = Project.inputs_file(project.directory, module_id)
        if not file.is_file():
            continue
        empty = scaffold.pending(read_json(file), module_id)
        total += len(empty)
        if empty:
            print(f"{module_id}: {len(empty)}")
            for path in empty:
                print(f"  {path}")
    print(f"{total} empty values")


def _simulate(arguments):
    project = Project.load(arguments.project)
    registry = Registry.discover(*project.plugin_directories)
    transport = OfflineTransport() if arguments.offline else None
    tool = None if arguments.no_tool else SolidCraftTool.locate()
    if arguments.revise:
        done = revise(project, registry, arguments.revise, arguments.reason, not arguments.no_figures, transport,
                      tool=tool, languages=arguments.lang)
    else:
        if arguments.reason:
            raise ProjectError("--reason is only used with --revise")
        done = simulate(project, registry, not arguments.no_figures, transport, tool=tool, languages=arguments.lang)
    for report in done.reports:
        for warning in report.warnings:
            print(f"WARNING {report.module_id}: {warning}")
    print(f"simulation {done.number:03d} ({done.status['state']}): {done.directory}")


def _record_council(arguments, project, council, number):
    if arguments.action == "propose":
        entry = council.propose(project.system_type, number, read_text(Path(arguments.file)),
                                datetime.date.today().isoformat())
        print(f"proposal {entry['id']} of simulation {number:03d} recorded: waiting for the decision of the user")
        for warning in entry["warnings"]:
            print(f"WARNING: {warning}")
    else:
        entry = council.decide(project.system_type, number, arguments.decision, arguments.reason)
        print(f"proposal {entry['id']} {entry['status']}")
    refresh(project, Registry.discover(), number)


def _council(arguments):
    project = Project.load(arguments.project)
    council, number = Council(project.directory), latest_number(project)
    if arguments.action:
        if not number:
            raise ProjectError("simulate the project before the debate")
        _record_council(arguments, project, council, number)
        return
    print(f"simulation {number:03d}: {council.state(project.system_type, number)}")
    print(f"demands in force: {len(council.demands_in_force(project.system_type))}")
    for entry in council.proposals():
        print(f"  {entry['id']} [{entry['status']}] {entry['system_type']}, sim-{entry['simulation']:03d}")


def _status(arguments):
    path = Project.load(arguments.project).build_path / STATUS_FILE
    if not path.is_file():
        raise ProjectError(f"{path}: run the project first")
    status = read_json(path)
    print(f"state: {status['state']}")
    for module_id, matters in status["blockers"].items():
        print(f"  {module_id}: {len(matters)} open")
        for matter in matters:
            print(f"    - {matter}")


def _schemas(arguments):
    project = Project.load(arguments.project)
    held = [m for m in project.modules if project.inputs_path(m).is_file()]  # a module left out has no inputs
    for module_id in held:
        schema = infer(read_json(project.inputs_path(module_id)))
        write_json(INPUT_SCHEMAS / f"{module_id}.schema.json", dict(title=f"Inputs of {module_id}", **schema))
    print(f"written: {len(held)} schemas in {INPUT_SCHEMAS}")


def _validate(arguments):
    data = read_json(arguments.file)
    if not isinstance(data, dict):
        raise ContractError(f"{arguments.file}: give an envelope or an exchange file (a JSON object)")
    items = data.get("modules", [data])
    if not isinstance(items, list):
        raise ContractError(f"{arguments.file}: modules must be a list of envelopes")
    envelopes = [load_envelope(item) for item in items]
    print(f"valid: {len(envelopes)} envelope(s)")


def _library(arguments):
    library = Library(arguments.root)
    if arguments.action == "done":
        library.mark_studied(arguments.document, arguments.by)
        print(f"studied: {arguments.document} ({arguments.by})")
        return
    if arguments.action == "split":
        blocks = library.split(arguments.document, arguments.pages)
        for path in blocks:
            print(path)
        print(f"{len(blocks)} blocks")
        return
    library.prepare()
    documents = library.documents()
    for document in documents:
        print(f"[{document.status}] {document.path} {', '.join(document.experts)}".rstrip())
    pending = sum(d.status != "studied" for d in documents)
    print(f"{len(documents)} documents, {pending} to study, in {library.root}")


def _standards(arguments):
    standards = Standards(STANDARDS)
    if arguments.action == "show":
        print(json.dumps(standards.table(arguments.standard, arguments.table), ensure_ascii=False, indent=1))
        return
    for name, table in standards.search(arguments.words if arguments.action == "search" else []):
        pages = ", ".join(map(str, table["source"]["pages"]))
        print(f"{name} {table['id']}: {table['title']} (p. {pages})")


def _results(file):
    """The research results of a file: a list of objects."""
    data = read_json(file)
    if not isinstance(data, list):
        raise KnowledgeError(f"{file}: give a list of results")
    return data


def _knowledge(arguments):
    base = KnowledgeBase(arguments.file)
    if arguments.action == "search":
        for entry in base.search(arguments.query):
            print(f"{entry.id} [{entry.status}] {entry.question}\n    {entry.finding}")
            for source in entry.sources:
                print(f"    {source}")
    elif arguments.action == "list":
        for entry in base.entries:
            print(f"{entry.id} [{entry.status}] {entry.topic}: {entry.question}")
        print(f"{len(base.entries)} stored")
    elif arguments.action == "import":
        target = Path(arguments.file).resolve()
        shared = [DEFAULT_KNOWLEDGE, *DEFAULT_KNOWLEDGE.parent.glob("experts/*.json")]
        shared += Library(LIBRARY).memory_files()
        others = [KnowledgeBase(p) for p in shared if p.resolve() != target]
        added, rejected = base.add_many(datetime.date.today().isoformat(), _results(arguments.results), others)
        for question, reason in rejected:
            print(f"rejected: {question} ({reason})")
        print(f"added {len(added)}, rejected {len(rejected)}")
    else:
        entry = base.add(datetime.date.today().isoformat(), arguments.topic, arguments.question,
                         arguments.finding, arguments.status, arguments.source)
        print(f"saved {entry.id}")


HANDLERS = {"modules": _modules, "run": _run, "handoff": _handoff, "import": _import, "show": _show, "export": _export, "migrate": _migrate, "new": _new, "simulate": _simulate, "status": _status, "missing": _missing,
            "schemas": _schemas, "validate": _validate, "library": _library, "standards": _standards, "knowledge": _knowledge,
            "council": _council}


def main(argv=None):
    arguments = build_parser().parse_args(argv)
    try:
        HANDLERS[arguments.command](arguments)
    except HarnessError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:  # a file that cannot be written, a read-only folder, a name that is not allowed
        print(f"error: {error.strerror or error}: {error.filename}", file=sys.stderr)
        return 1
    return 0
