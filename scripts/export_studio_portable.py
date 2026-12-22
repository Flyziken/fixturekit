"""Export the fixed offline Studio source subset and synthetic reports."""
import argparse
import hashlib
from pathlib import Path
import stat
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "examples/studio"
DOWNLOAD = ROOT / "docs/downloads/fixturekit-studio-offline-p1.zip"
MODULES = (
    "collect_reports", "render_report", "compatibility_view", "kasa_view",
    "chaos_view", "verify_collection", "compare_collections", "comparison_view",
    "export_summary", "github_summary", "history", "history_view", "history_browser",
)
DEMOS = {
    "studio-demo": ("climate-recovery", "climate-frozen", "cosa", "kasa-energy"),
    "studio-attention-demo": ("climate-recovery", "climate-frozen", "cosa", "kasa-energy"),
}
# Digest of the published P1 archive. Its bytes stay fixed while the source moves on.
P1_SHA256 = "3f960079cfbdacbb69163e9cf46b418b09376dce6df5b7f8c0309e742deac966"
LIMIT = 256 * 1024


def members():
    sources = {"LICENSE": ROOT / "LICENSE", "README.md": STUDIO / "PORTABLE.md"}
    for module in MODULES:
        name = f"examples/studio/{module}.py"
        sources[name] = ROOT / name
    for demo, ids in DEMOS.items():
        for filename in ("dashboard.html", "manifest.json", *(i + ".json" for i in ids)):
            name = f"docs/{demo}/{filename}"
            sources[name] = ROOT / name
    result = {}
    for name, path in sources.items():
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
            raise ValueError("invalid portable source")
        with path.open("rb") as f:
            data = f.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("portable member too large")
        result[name] = data
    result["examples/__init__.py"] = b""
    result["examples/studio/__init__.py"] = b""
    # The portable entry point is fixed and does not expose live execution.
    result["examples/studio/__main__.py"] = PORTABLE_ENTRY.encode("utf-8")
    return result


PORTABLE_ENTRY = """import importlib
import sys

COMMANDS = {
    "demo": ("collect_reports", ["--demo"]),
    "verify": ("verify_collection", []),
    "render": ("render_report", []),
    "summary": ("export_summary", []),
    "compare": ("compare_collections", []),
    "history": ("history", []),
    "github-summary": ("github_summary", []),
}

def main():
    args = sys.argv[1:]
    if not args or args in (["--help"], ["-h"]):
        print("FixtureKit Studio portable offline tools (p1)")
        print("Usage: python -m examples.studio COMMAND [OPTIONS]")
        print("Commands: " + ", ".join(COMMANDS))
        print("Live execution requires the full source checkout.")
        return 0
    command = args.pop(0)
    if command not in COMMANDS:
        print("Unsupported offline Studio command. Use --help.", file=sys.stderr)
        return 2
    module, prefix = COMMANDS[command]
    return importlib.import_module("." + module, __package__).main(prefix + args)

if __name__ == "__main__":
    sys.exit(main())
"""


def export(path):
    with Path(path).open("xb") as handle, zipfile.ZipFile(handle, "w") as archive:
        for name, data in sorted(members().items()):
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
            path = Path(tmp) / "studio.zip"
            export(path)
            data = path.read_bytes()
    else:
        data = DOWNLOAD.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    checksum = (digest + "  " + DOWNLOAD.name + "\n").encode("ascii")
    sidecar = DOWNLOAD.with_suffix(".zip.sha256")
    if args.write:
        DOWNLOAD.write_bytes(data)
        sidecar.write_bytes(checksum)
    elif digest != P1_SHA256 or sidecar.read_bytes() != checksum:
        parser.exit(2, "Portable Studio archive differs from the published P1.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
