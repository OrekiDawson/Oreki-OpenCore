"""Download pinned archives; extract into a fresh build staging directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile
import tempfile

base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("staging", type=Path)
options = parser.parse_args()
stage = options.staging.resolve()
stage.mkdir(parents=True, exist_ok=True)
urls = {
 "OpenCore-DEBUG.zip": ("OpenCore-DEBUG", "https://github.com/acidanthera/OpenCorePkg/releases/download/1.0.8/OpenCore-1.0.8-DEBUG.zip"),
 "next-OpenCore.zip": ("OpenCore", "https://github.com/acidanthera/OpenCorePkg/releases/download/1.0.8/OpenCore-1.0.8-RELEASE.zip"),
 "next-Lilu.zip": ("Lilu", "https://github.com/acidanthera/Lilu/releases/download/1.7.2/Lilu-1.7.2-RELEASE.zip"),
 "next-VirtualSMC.zip": ("VirtualSMC", "https://github.com/acidanthera/VirtualSMC/releases/download/1.3.8/VirtualSMC-1.3.8-RELEASE.zip"),
 "next-Noot.zip": ("Noot", "https://git.chefkiss.dev/AppleHax/NootedRed/releases/download/v0.8.10/NootedRed-0.8.10-RELEASE.zip"),
 "next-AppleALC.zip": ("AppleALC", "https://github.com/acidanthera/AppleALC/releases/download/1.9.8/AppleALC-1.9.8-RELEASE.zip"),
 "Lucy.zip": ("Lucy", "https://github.com/Mieze/LucyRTL8125Ethernet/releases/download/v1.2.4/LucyRTL8125Ethernet-V1.2.4.zip"),
 "USBToolBox.zip": ("USBToolBox", "https://github.com/USBToolBox/kext/releases/download/1.2.0/USBToolBox-1.2.0-RELEASE.zip"),
 "itlwm_v2.3.0_stable.kext.zip": ("itlwm", "https://github.com/OpenIntelWireless/itlwm/releases/download/v2.3.0/itlwm_v2.3.0_stable.kext.zip"),
 "IntelBluetooth-intact.zip": ("IntelBluetoothFirmware", "https://github.com/OpenIntelWireless/IntelBluetoothFirmware/releases/download/v2.4.0/IntelBluetooth-v2.4.0.zip"),
 "BrcmPatchRAM-2.7.2-RELEASE.zip": ("BrcmPatchRAM", "https://github.com/acidanthera/BrcmPatchRAM/releases/download/2.7.2/BrcmPatchRAM-2.7.2-RELEASE.zip"),
 "AppleMCE.zip": ("AppleMCE", "https://github.com/acidanthera/bugtracker/files/3703498/AppleMCEReporterDisabler.kext.zip"),
}
digests = {a["archive"]:a["sha256"] for a in json.loads((base/"upstream-sources.json").read_text())}
for filename, (folder, url) in urls.items():
    path = stage/filename
    if not path.exists():
        tmp = path.with_suffix(".part")
        candidates = [url]
        if filename == "next-Noot.zip":
            candidates.append("https://github.com/ChefKissInc/NootedRed/releases/download/v0.8.10/NootedRed-0.8.10-RELEASE.zip")
        for index, candidate in enumerate(candidates):
            print(f"Downloading {filename} from source {index + 1}", flush=True)
            try:
                request = Request(candidate, headers={"User-Agent": "Oreki-OpenCore-CI/1.0"})
                with urlopen(request, timeout=90) as response, tmp.open("wb") as output:
                    shutil.copyfileobj(response, output)
                break
            except HTTPError as error:
                if error.code != 403 or index == len(candidates) - 1:
                    raise
        tmp.replace(path)
    with path.open("rb") as source:
        if hashlib.file_digest(source,"sha256").hexdigest()!=digests[filename]:
            raise SystemExit(f"Unexpected SHA-256: {filename}")
    target = stage / folder
    if target.exists():
        with zipfile.ZipFile(path) as archive:
            expected = {entry.filename for entry in archive.infolist() if not entry.is_dir()}
            actual = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
            if actual != expected:
                raise SystemExit(f"Existing folder differs from pinned archive: {target}")
            for name in expected:
                if (target/name).read_bytes() != archive.read(name):
                    raise SystemExit(f"Existing file differs from pinned archive: {target/name}")
        continue
    with tempfile.TemporaryDirectory(prefix=f".{folder}-",dir=stage) as scratch:
        candidate = Path(scratch) / folder
        with zipfile.ZipFile(path) as archive:
            archive.extractall(candidate)
        candidate.rename(target)
pins = json.loads((base/"pinned-inputs.json").read_text(encoding="utf-8"))
for relative, checksum in pins.items():
    src = (base/"AMD-Vanilla-upstream.plist") if relative == "AMD-Vanilla.plist" else (base.parent/"Pinned"/relative)
    if hashlib.sha256(src.read_bytes()).hexdigest() != checksum:
        raise SystemExit(f"Source hash mismatch: {src}")
    dst = stage / relative
    if dst.exists():
        if hashlib.sha256(dst.read_bytes()).hexdigest() != checksum:
            raise SystemExit(f"Staged hash mismatch: {dst}")
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
