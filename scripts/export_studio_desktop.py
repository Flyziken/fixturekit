"""Export a separate deterministic desktop P2 ZipApp from the accepted P1."""
import argparse
import hashlib
from pathlib import Path
import stat
import tempfile
import zipfile

from export_studio_portable import ROOT
from export_studio_zipapp import DOWNLOAD as P1, P1_SHA256

DOWNLOAD = ROOT / "docs/downloads/fixturekit-studio-desktop-p2.pyz"
MODULES = ("desktop", "desktop_history", "desktop_workspace")
LIMIT = 256 * 1024

DESKTOP_BRANCH = """    if args[0] == "desktop":
        from examples.studio import desktop, desktop_workspace
        # Only fixed demo collection members are materialized; their
        # canonical integrity is checked by create_demo_workspace.
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            with zipfile.ZipFile(Path(__file__).parent) as archive:
                for demo in ("studio-demo", "studio-attention-demo"):
                    target = docs / demo
                    target.mkdir()
                    for filename in ("manifest.json", "dashboard.html", "climate-recovery.json",
                                     "climate-frozen.json", "cosa.json", "kasa-energy.json"):
                        name = "docs/" + demo + "/" + filename
                        if archive.getinfo(name).file_size > 262144:
                            raise ValueError("embedded demo member too large")
                        (target / filename).write_bytes(archive.read(name))
            desktop_workspace.DOCS = docs
            return desktop.main(args[1:])
"""


def export(path):
    raw = P1.read_bytes()
    if hashlib.sha256(raw).hexdigest() != P1_SHA256:
        raise ValueError("unexpected P1 archive digest")
    with zipfile.ZipFile(P1) as z:
        files = {name: z.read(name) for name in z.namelist()}
    for module in MODULES:
        name = f"examples/studio/{module}.py"
        source = ROOT / name
        if not stat.S_ISREG(source.lstat().st_mode) or source.stat().st_size > LIMIT:
            raise ValueError("invalid desktop module")
        files[name] = source.read_bytes()
    files["README.md"] = (ROOT / "examples/studio/DESKTOP_PORTABLE.md").read_bytes()
    launcher = files["__main__.py"].decode("utf-8")
    needle = '    if args[0] not in ("demo", "authored-demo"):'
    assert launcher.count(needle) == 1
    launcher = launcher.replace(needle, DESKTOP_BRANCH + needle)
    launcher = launcher.replace("single-file offline tools (p1)", "desktop offline tools (p2)")
    launcher = launcher.replace("fixturekit-studio-offline-p1.pyz", DOWNLOAD.name)
    launcher = launcher.replace(' + ", authored-demo"', ' + ", authored-demo, desktop"')
    launcher = launcher.replace('print("Start with: demo --output-dir baseline")',
                                'print("Start with: desktop (Tk/display required), or demo --output-dir baseline")')
    files["__main__.py"] = launcher.encode("utf-8")
    with Path(path).open("xb") as handle, zipfile.ZipFile(handle, "w") as z:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "studio.pyz"
        export(candidate)
        raw = candidate.read_bytes()
    checksum = (hashlib.sha256(raw).hexdigest() + "  " + DOWNLOAD.name + "\n").encode("ascii")
    sidecar = DOWNLOAD.with_suffix(".pyz.sha256")
    if args.write:
        DOWNLOAD.write_bytes(raw)
        sidecar.write_bytes(checksum)
    elif DOWNLOAD.read_bytes() != raw or sidecar.read_bytes() != checksum:
        parser.exit(2, "Desktop Studio archive differs from exporter.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
