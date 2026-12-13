"""Build a hardware-specific OpenCore EFI from the staged upstream artifacts."""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import plistlib
import secrets
import shutil
import subprocess
import uuid
from host_tools import opencore_tool

BASE = pathlib.Path(__file__).resolve().parent
DELIVERY = BASE.parent
PARSER = argparse.ArgumentParser()
PARSER.add_argument("staging", type=pathlib.Path)
PARSER.add_argument("--release", action="store_true", help="Use only after the DEBUG setup is accepted")
ARGS = PARSER.parse_args()
STAGE = ARGS.staging.resolve()
VARIANT = "RELEASE" if ARGS.release else "DEBUG"
OPENCORE = STAGE / ("OpenCore" if ARGS.release else "OpenCore-DEBUG")
FINAL = DELIVERY / ("Release-EFI" if ARGS.release else "USB-Root/EFI")
CANDIDATE = FINAL.with_name(FINAL.name + ".build")
OC = CANDIDATE / "OC"
REPORTS = pathlib.Path(os.environ.get("OREKI_REPORT_DIR", DELIVERY / "Reports")).resolve()
REPORTS.mkdir(parents=True, exist_ok=True)

def read_plist(path):
    return plistlib.loads(path.read_bytes())

config = read_plist(OPENCORE / "Docs/Sample.plist")
for key in list(config):
    if key.startswith("#"):
        config.pop(key)

kexts = [
    ("Lilu","Lilu", "Kernel patch dependency"),
    ("VirtualSMC","VirtualSMC", "Apple SMC emulation"),
    ("AppleMCE","AppleMCEReporterDisabler", "iMacPro1,1 AMD MCE workaround"),
    ("Noot","NootedRed", "AMD Cezanne 1002:1638"),
    ("AppleALC","AppleALC", "Optional ALC S1200A; enable after graphics acceptance"),
    ("Lucy","LucyRTL8125Ethernet", "Realtek 10EC:8125 installer and fallback"),
    ("itlwm","itlwm", "Intel AX200 8086:2723; use HeliPort after install"),
    ("USBToolBox","USBToolBox", "USB map dependency"),
    ("UTBWin","UTBMap", "26 ports on 3 observed controllers"),
    ("IntelBluetoothFirmware","IntelBluetoothFirmware", "Intel Bluetooth 8087:0029 firmware"),
    ("IntelBluetoothFirmware","IntelBTPatcher", "Intel Bluetooth stack fix"),
    ("BrcmPatchRAM","BlueToolFixup", "Non-native Bluetooth support in Sequoia"),
]
def locate_component(directory, name):
    items = sorted(p for p in (STAGE / directory).rglob(name + ".kext") if "__MACOSX" not in p.parts and (p / "Contents/Info.plist").is_file())
    if len(items) != 1:
        raise SystemExit(f"Expected one {name}.kext in {directory}, got {len(items)}")
    return items[0]

sources = [(locate_component(folder, name), comment) for folder, name, comment in kexts]
tables = {
    "SSDT-EC-USBX": "Darwin synthetic EC at SBRG and USB port power",
    "SSDT-CPUR": "Twelve CPU ACPI objects from ASUS CPUSSDT",
    "SSDT-RTX-Off": "Darwin-only disable property on RTX 2060 at GPP0",
}
for name in tables:
    p = STAGE / "aml" / (name + ".aml")
    data = p.read_bytes()
    if data[:4] != b"SSDT" or sum(data) % 256:
        raise SystemExit(f"Invalid AML {p.name}")

pins = json.loads((BASE / "pinned-inputs.json").read_text(encoding="utf-8"))
for rel, expected in pins.items():
    path = STAGE / rel
    if not path.is_file() and rel.startswith("UTBWin/"):
        path = STAGE / rel.replace("UTBWin/", "UTBWin/dist/", 1)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Pinned input SHA-256 mismatch: {rel}")

existing_path = FINAL / "OC/config.plist"
if not existing_path.exists():
    existing_path = DELIVERY / "USB-Root/EFI/OC/config.plist"
existing = read_plist(existing_path)["PlatformInfo"]["Generic"] if existing_path.exists() else {}
identity_keys = ("MLB","ROM","SystemSerialNumber","SystemUUID")
identity = {key: existing.get(key) for key in identity_keys}
if not all(identity.values()) or identity["SystemUUID"] == "00000000-0000-0000-0000-000000000000":
    macserial = opencore_tool(OPENCORE, "macserial")
    line = subprocess.check_output([macserial,"-m","iMacPro1,1","-n","1"], text=True).strip()
    serial, mlb = [x.strip() for x in line.split("|",1)]
    if len(serial) != 12 or len(mlb) != 17:
        raise SystemExit("Unexpected macserial output")
    rom = bytes([secrets.randbits(8) & 0xFC | 0x02]) + secrets.token_bytes(5)
    identity = dict(MLB=mlb, ROM=rom, SystemSerialNumber=serial, SystemUUID=str(uuid.uuid4()).upper())

if CANDIDATE.exists():
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    shutil.move(CANDIDATE, BASE / ("build-previous-" + stamp))
for sub in ("ACPI","Kexts","Drivers","Tools"):
    (OC / sub).mkdir(parents=True, exist_ok=True)
(CANDIDATE / "BOOT").mkdir()
source_efi = OPENCORE / "X64/EFI"
shutil.copyfile(source_efi / "BOOT/BOOTx64.efi", CANDIDATE / "BOOT/BOOTx64.efi")
shutil.copyfile(source_efi / "OC/OpenCore.efi", OC / "OpenCore.efi")

config["ACPI"].update(Add=[], Delete=[], Patch=[])
for name, comment in tables.items():
    filename = name + ".aml"
    shutil.copyfile(STAGE / "aml" / filename, OC / "ACPI" / filename)
    config["ACPI"]["Add"].append(dict(Path=filename, Enabled=True, Comment=comment))
config["Booter"].update(MmioWhitelist=[], Patch=[])
config["Booter"]["Quirks"].update(EnableWriteUnprotector=False, RebuildAppleMemoryMap=True, SyncRuntimePermissions=True, SetupVirtualMap=False, ResizeAppleGpuBars=0)
config["DeviceProperties"].update(Add={"PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x6)": {"layout-id": (32).to_bytes(4,"little")}}, Delete={})
config["Kernel"].update(Add=[], Block=[], Force=[])
patches = read_plist(STAGE / "AMD-Vanilla.plist")["Kernel"]["Patch"]
core_patches = [row for row in patches if "Force cpuid_cores_per_package" in row["Comment"]]
assert len(core_patches) == 4
for row in core_patches:
    old = row["Replace"]
    assert old[0] in (0xB8, 0xBA) and old[1] == 0
    row["Replace"] = old[:1] + bytes([6]) + old[2:]
family_patches = [row for row in patches if "_cpuid_set_cpufamily" in row["Comment"] and row["MinKernel"] == "20.4.0"]
if len(family_patches) != 1 or family_patches[0]["Base"].strip() != "_cpuid_set_info":
    raise SystemExit("Unexpected AMD CPU family patch symbol")
family_patches[0]["Base"] = "_cpuid_set_info"
config["Kernel"]["Patch"] = patches
config["Kernel"]["Quirks"].update(ProvideCurrentCpuInfo=True, DisableIoMapper=True, PanicNoKextDump=not ARGS.release, PowerTimeoutKernelPanic=True, XhciPortLimit=False)
versions = {}
loaded = set()
for source, comment in sources:
    info = read_plist(source / "Contents/Info.plist")
    for dependency in info.get("OSBundleLibraries", {}):
        if dependency in {"as.vit9696.Lilu","com.dhinakg.USBToolBox.kext"}:
            assert dependency in loaded, (source,dependency)
    loaded.add(info["CFBundleIdentifier"])
    executable = info.get("CFBundleExecutable")
    if executable:
        assert (source / "Contents/MacOS" / executable).is_file(), source
    shutil.copytree(source, OC / "Kexts" / source.name)
    versions[source.name] = info["CFBundleVersion"]
    config["Kernel"]["Add"].append(dict(Arch="x86_64", BundlePath=source.name, Comment=comment, Enabled=source.name != "AppleALC.kext",
        ExecutablePath=f"Contents/MacOS/{executable}" if executable else "", MaxKernel="24.99.99", MinKernel="24.0.0", PlistPath="Contents/Info.plist"))

config["Misc"].update(BlessOverride=[], Entries=[], Tools=[])
config["Misc"]["Boot"].update(HideAuxiliary=False, Timeout=0, LauncherOption="Disabled", ShowPicker=True)
config["Misc"]["Security"].update(AllowSetDefault=False, DmgLoading="Signed", ScanPolicy=0, SecureBootModel="Disabled", Vault="Optional")
config["Misc"]["Debug"].update(AppleDebug=not ARGS.release, ApplePanic=not ARGS.release, DisableWatchDog=not ARGS.release, Target=0 if ARGS.release else 67, DisplayLevel=2147483650)
apple = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
config["NVRAM"]["Add"] = {apple: {
    "boot-args": "" if ARGS.release else "-v keepsyms=1 debug=0x100",
    "csr-active-config": bytes(4),
    "prev-lang:kbd": b"en-US:0",
    "run-efi-updater": "No",
    "bluetoothExternalDongleFailed": bytes(1),
    "bluetoothInternalControllerInfo": bytes(14),
}}
config["NVRAM"]["Delete"] = {apple: ["boot-args","bluetoothExternalDongleFailed","bluetoothInternalControllerInfo"]}
config["NVRAM"]["WriteFlash"] = False
config["PlatformInfo"].update(Automatic=True, UpdateDataHub=True, UpdateNVRAM=True, UpdateSMBIOS=True, UpdateSMBIOSMode="Create")
config["PlatformInfo"]["Generic"].update(SystemProductName="iMacPro1,1", ProcessorType=0, SystemMemoryStatus="Auto", **identity)
config["UEFI"].update(Drivers=[], ReservedMemory=[])
config["UEFI"]["Quirks"].update(RequestBootVarRouting=True, ForceOcWriteFlash=False, ResizeGpuBars=-1)
for name, comment in [("OpenRuntime.efi","Runtime services"), ("OpenHfsPlus.efi","Install media HFS+ support")]:
    shutil.copyfile(source_efi / "OC/Drivers" / name, OC / "Drivers" / name)
    config["UEFI"]["Drivers"].append(dict(Path=name, Enabled=True, Arguments="", Comment=comment, HideVerbose=False, LoadEarly=False))
config_path = OC / "config.plist"
config_path.write_bytes(plistlib.dumps(config, sort_keys=False))
result = subprocess.run([opencore_tool(OPENCORE, "ocvalidate"), config_path], capture_output=True, text=True)
validation_output = (result.stdout + result.stderr).replace(str(config_path), "EFI.build/OC/config.plist")
validation_output = validation_output.replace(str(DELIVERY), ".")
(REPORTS / f"ocvalidate-{VARIANT}.txt").write_text(validation_output, encoding="utf-8")
if result.returncode:
    raise SystemExit(validation_output)
if FINAL.exists():
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    shutil.move(FINAL, BASE / ("efi-previous-" + stamp))
CANDIDATE.rename(FINAL)
(REPORTS / f"kext-versions-{VARIANT}.json").write_text(json.dumps(versions, indent=2), encoding="utf-8")
print(validation_output)
print(f"OpenCore {VARIANT} EFI: {FINAL}")
