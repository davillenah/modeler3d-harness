"""Access to external data: an HTTP transport and a file cache, both injectable.

Certificates are always verified. If Python's own store cannot verify a server, the
operating system's curl (which uses the system store) is tried instead.
"""
import hashlib
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from modeler3d.core.errors import DataSourceError
from modeler3d.core.storage import read_json, write_json

TIMEOUT_S = 90
TOOL_TIMEOUT_S = 600


class HttpTransport:
    """GET a JSON document."""

    def get_json(self, url):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
                return json.load(response)
        except urllib.error.URLError as error:
            if "CERTIFICATE_VERIFY_FAILED" in str(error):
                return self._with_system_curl(url)
            raise DataSourceError(f"request failed: {error}") from error
        except (OSError, ValueError) as error:
            raise DataSourceError(f"request failed: {error}") from error

    def _with_system_curl(self, url):
        curl = shutil.which("curl", path=r"C:\Windows\System32") or shutil.which("curl")
        if not curl:
            raise DataSourceError("certificate cannot be verified and curl is not available")
        try:
            done = subprocess.run([curl, "--silent", "--show-error", "--fail", "--max-time", str(TIMEOUT_S), url],
                                  capture_output=True, timeout=TIMEOUT_S + 10, check=True)
            return json.loads(done.stdout.decode("utf-8"))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"request failed: {error}") from error


class OfflineTransport:
    """Used in tests and offline runs: only cached data is available."""

    def get_json(self, url):
        raise DataSourceError("offline: the requested data is not in the cache")


class CachedSource:
    """Every answer is stored with its request, so runs are reproducible and traceable."""

    def __init__(self, directory, transport):
        self.directory = Path(directory)
        self.transport = transport

    def get_json(self, base_url, query):
        url = base_url + "?" + urllib.parse.urlencode(sorted(query.items()))
        path = self.directory / (hashlib.sha256(url.encode()).hexdigest()[:20] + ".json")
        if path.exists():
            return read_json(path)["response"]
        response = self.transport.get_json(url)
        write_json(path, {"request": url, "response": response})
        return response


class SolidCraftTool:
    """Runs ``solidcraft-cli eval`` on a command script and returns what it measured. Never needed by the tests."""

    NAME = "solidcraft-cli"
    INSTALLED = Path(r"C:\Program Files\SolidCraft\solidcraft-cli.exe")

    def __init__(self, executable):
        self.executable = str(executable)

    @classmethod
    def locate(cls):
        """The installed tool, or None."""
        found = shutil.which(cls.NAME) or (str(cls.INSTALLED) if cls.INSTALLED.is_file() else None)
        return cls(found) if found else None

    def eval(self, script, directory):
        """The measure of the script: bodies and totals, or ``{"error": ...}`` when a step fails."""
        directory = Path(directory)
        write_json(directory / "script.json", script)
        command = [self.executable, "eval", "script.json", "--quiet", "--json-out", "measure.json"]
        try:
            done = subprocess.run(command, cwd=directory, capture_output=True, timeout=TOOL_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"{self.NAME} did not run: {error}") from error
        if done.returncode != 0:
            return {"error": done.stderr.decode("utf-8", "replace").strip()[-600:] or f"exit code {done.returncode}"}
        return read_json(directory / "measure.json")


    def snapshot(self, design_path, image_path, view="iso"):
        """Renders a saved design as a PNG. Returns the error, if any."""
        command = [self.executable, "snapshot", "--in", str(design_path), "--out", str(image_path), "--view", view,
                   "--width", "1200", "--height", "800"]
        try:
            done = subprocess.run(command, capture_output=True, timeout=TOOL_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"{self.NAME} did not run: {error}") from error
        return "" if done.returncode == 0 else done.stderr.decode("utf-8", "replace").strip()[-600:]

    def build(self, script_path, outputs):
        """Runs a script and writes the files ``outputs`` (by their extension: .step, .stl, .sc...). Returns the error, if any."""
        command = [self.executable, "run", str(Path(script_path).resolve()), "--quiet"]
        for path in outputs:
            command += ["--save" if str(path).endswith(".sc") else "--out", str(Path(path).resolve())]
        try:  # from the folder of the script, so that the relative paths of a reference are the ones it will keep
            done = subprocess.run(command, capture_output=True, timeout=TOOL_TIMEOUT_S, cwd=Path(script_path).resolve().parent)
        except (OSError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"{self.NAME} did not run: {error}") from error
        return "" if done.returncode == 0 else done.stderr.decode("utf-8", "replace").strip()[-600:]


class BimCraftTool:
    """Runs ``bimcraft-cli run --script`` and writes the IFC file and the BIMCraft project. Never needed by the tests."""

    NAME = "bimcraft-cli"
    INSTALLED = Path(r"C:\Program Files\BIMCraft\bimcraft-cli.exe")

    def __init__(self, executable):
        self.executable = str(executable)

    @classmethod
    def locate(cls):
        """The installed tool, or None."""
        found = shutil.which(cls.NAME) or (str(cls.INSTALLED) if cls.INSTALLED.is_file() else None)
        return cls(found) if found else None

    def build(self, script_path, outputs):
        """Runs the script and saves ``outputs`` (.ifc, .bimc, .glb). Returns the error, if any."""
        command = [self.executable, "run", "--script", str(Path(script_path).resolve())]
        for path in outputs:
            command += ["--save", str(Path(path).resolve())]
        try:
            done = subprocess.run(command, capture_output=True, timeout=TOOL_TIMEOUT_S, cwd=Path(script_path).resolve().parent)
        except (OSError, subprocess.SubprocessError) as error:
            raise DataSourceError(f"{self.NAME} did not run: {error}") from error
        return "" if done.returncode == 0 else done.stderr.decode("utf-8", "replace").strip()[-600:]


class Services:
    """What a module may use to acquire data. Passed in by the pipeline."""

    def __init__(self, cache_directory, transport=None, tool=None):
        self.source = CachedSource(cache_directory, transport or HttpTransport())
        self.tool = tool
        self.cache_directory = Path(cache_directory)

    def measure(self, script):
        """What the modelling tool measures for a script, kept by the hash of the script; None without the tool."""
        if self.tool is None:
            return None
        key = hashlib.sha256(json.dumps(script, sort_keys=True).encode()).hexdigest()[:20]
        path = self.cache_directory / f"measure-{key}.json"
        if not path.exists():
            write_json(path, self.tool.eval(script, self.cache_directory / f"tool-{key}"))
        return read_json(path)
