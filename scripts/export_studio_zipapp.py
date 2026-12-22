"""Build or check a deterministic single-file offline Studio application."""
import argparse
import hashlib
from pathlib import Path
import stat
import tempfile
import zipfile

from export_studio_portable import ROOT, members

DOWNLOAD = ROOT / "docs/downloads/fixturekit-studio-offline-p1.pyz"
# Digest of the published P1 application. Its bytes stay fixed while the source moves on.
P1_SHA256 = "d0777aa3bdfa7af1d38430edd810224fbbdcf17aec1b07e1c5e78c576ee10e0e"

LAUNCHER = """import sys
import tempfile
from pathlib import Path
import zipfile

from examples.studio import __main__ as offline


def main():
    args = sys.argv[1:]
    if not args or args in (["--help"], ["-h"]):
        print("FixtureKit Studio single-file offline tools (p1)")
        print("Usage: python fixturekit-studio-offline-p1.pyz COMMAND [OPTIONS]")
        print("Commands: " + ", ".join(offline.COMMANDS) + ", authored-demo")
        print("Start with: demo --output-dir baseline")
        print("authored-demo intentionally reports ERROR (exit 2); collection remains available.")
        print("Live execution requires the full source checkout.")
        return 0
    if args[0] not in ("demo", "authored-demo"):
        return offline.main()
    from examples.studio import collect_reports
    demo = "studio-demo" if args[0] == "demo" else "studio-attention-demo"
    # Only fixed embedded report identities are copied to a disposable
    # directory. Never extract arbitrary member paths.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(Path(__file__).parent) as archive:
            for identity in collect_reports.SCOPES["all"]:
                filename = identity + ".json"
                data = archive.read("docs/" + demo + "/" + filename)
                if len(data) > 65536:
                    raise ValueError("embedded report too large")
                (root / filename).write_bytes(data)
        collect_reports.DEMO = root
        return collect_reports.main(["--demo", *args[1:]])


if __name__ == "__main__":
    sys.exit(main())
"""


def export(path):
    files = members()
    files["README.md"] = (ROOT / "examples/studio/ZIPAPP.md").read_bytes()
    files["__main__.py"] = LAUNCHER.encode("utf-8")
    # Python 3.9 zipimport may leave __package__ unset until after
    # module execution. Explicit package imports keep the archived
    # entry point and renderer compatible without changing P1 ZIP.
    for module in ("render_report", "kasa_view"):
        name = f"examples/studio/{module}.py"
        old = b"if __package__:"
        assert files[name].count(old) == 1
        files[name] = files[name].replace(old, b'if __name__ != "__main__" or __package__:', 1)
    name = "examples/studio/__main__.py"
    old = b'importlib.import_module("." + module, __package__)'
    assert files[name].count(old) == 1
    files[name] = files[name].replace(old, b'importlib.import_module("examples.studio." + module)', 1)

    with Path(path).open("xb") as handle, zipfile.ZipFile(handle, "w") as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "studio.pyz"
            export(path)
            raw = path.read_bytes()
    else:
        raw = DOWNLOAD.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    checksum = (digest + "  " + DOWNLOAD.name + "\n").encode("ascii")
    sidecar = DOWNLOAD.with_suffix(".pyz.sha256")
    if args.write:
        DOWNLOAD.write_bytes(raw)
        sidecar.write_bytes(checksum)
    elif digest != P1_SHA256 or sidecar.read_bytes() != checksum:
        parser.exit(2, "Single-file Studio archive differs from the published P1.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
