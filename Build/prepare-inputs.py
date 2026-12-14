"""Download pinned archives; extract into a fresh build staging directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import importlib.util
import zipfile
import tempfile

base = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pinned_download", base/"pinned-download.py")
pinned_download = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pinned_download)
parser = argparse.ArgumentParser()
parser.add_argument("staging", type=Path)
parser.add_argument("--canopy", action="store_true", help="准备 OpenCanopy 所需官方资源")
parser.add_argument("--nvmefix", action="store_true", help="准备 H 的两套固定 NVMeFix 归档")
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
sources = json.loads((base/"upstream-sources.json").read_bytes())
digests = {a["archive"]:a["sha256"] for a in sources}
if options.nvmefix:
    for 版本 in ("DEBUG", "RELEASE"):
        文件名 = f"NVMeFix-1.1.4-{版本}.zip"
        固定源 = next(a for a in sources if a["archive"] == 文件名)
        pinned_download.download_pinned(stage / 文件名, [固定源["source"]], 固定源["sha256"])
if options.canopy:
    图形资源 = next(a for a in sources if a["archive"] == "OcBinaryData.zip")
    pinned_download.download_pinned(stage / 图形资源["archive"], [图形资源["source"]], 图形资源["sha256"])
for filename, (folder, url) in urls.items():
    path = stage/filename
    candidates = [url]
    if filename == "next-Noot.zip":
        candidates.append("https://github.com/ChefKissInc/NootedRed/releases/download/v0.8.10/NootedRed-0.8.10-RELEASE.zip")
    pinned_download.download_pinned(path, candidates, digests[filename])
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
