"""Native host tools. Keep all writes away from installed boot volumes."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import tempfile


def opencore_tool(root, name):
    suffix = {"Windows": ".exe", "Linux": ".linux", "Darwin": ""}.get(platform.system())
    if suffix is None or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("Use Windows, Linux or macOS on x86_64")
    tool = root / "Utilities" / name / (name + suffix)
    if tool.is_symlink() or not tool.is_file():
        raise SystemExit(f"Missing regular OpenCore utility: {tool}")
    if os.name == "posix" and not os.access(tool, os.X_OK):
        # ZipFile.extractall does not restore Unix execute bits.
        tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    return tool


def check_acpi():
    iasl = shutil.which("iasl.exe" if os.name == "nt" else "iasl")
    if not iasl:
        raise SystemExit("Install ACPICA iasl and include it in PATH")
    with tempfile.TemporaryDirectory() as out:
        for source in sorted(Path(__file__).resolve().with_name("ACPI").glob("*.dsl")):
            subprocess.run([iasl, "-p", Path(out) / source.stem, source], check=True)


def compare(source, target):
    paths = [str(path.resolve(strict=True)) for path in (source, target)]
    if not all(Path(path).is_dir() for path in paths):
        raise SystemExit("Expected two existing directories")
    if os.name == "nt":
        msys = Path(os.environ.get("MSYS2_ROOT", "C:/msys64")) / "usr/bin"
        rsync = msys / "rsync.exe"
        paths = [subprocess.check_output([msys / "cygpath.exe", "-u", path],
                                         encoding="utf-8").strip() for path in paths]
    else:
        rsync = "rsync"
    result = subprocess.run([rsync, "-rcnvi", "--delete", "--out-format=%i|%n%L", "--",
                             *(path.rstrip("/") + "/" for path in paths)],
                            check=True, stdout=subprocess.PIPE)
    differences = [line for line in result.stdout.splitlines() if b"|" in line or b"*deleting" in line]
    if differences:
        for line in differences:
            print(os.fsdecode(line))
        raise SystemExit("Directories differ (dry run only)")
    print("No rsync differences (dry run only)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("acpi")
    diff = actions.add_parser("compare")
    diff.add_argument("source", type=Path)
    diff.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.action == "acpi":
        check_acpi()
    else:
        compare(args.source, args.target)
