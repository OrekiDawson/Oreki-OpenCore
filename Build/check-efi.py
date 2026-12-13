import pathlib,plistlib,struct,hashlib,uuid,json,copy,os
import stat
base=pathlib.Path(__file__).resolve().parent.parent
report_dir=pathlib.Path(os.environ.get("OREKI_REPORT_DIR",base/"Reports")).resolve()
report_dir.mkdir(parents=True, exist_ok=True)
def 打开普通文件(路径):
    标志 = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    描述符 = os.open(路径, 标志)
    try:
        if not stat.S_ISREG(os.fstat(描述符).st_mode):
            raise SystemExit("EFI 输入必须为普通文件")
        return os.fdopen(描述符, "rb")
    except BaseException:
        os.close(描述符)
        raise

def plist(path): return plistlib.loads(path.read_bytes())
checks=[]
configs = {}
for loc, variant in (("USB-Root/EFI","DEBUG"),("Release-EFI","RELEASE")):
    e=base/loc
    oc=e/"OC"
    with 打开普通文件(oc/"config.plist") as 输入:
        配置字节=输入.read()
    p=plistlib.loads(配置字节)
    configs[variant] = p
    assert (e/"BOOT/BOOTx64.efi").read_bytes()[:2]==b"MZ"
    assert (oc/"OpenCore.efi").read_bytes()[:2]==b"MZ"
    g=p["PlatformInfo"]["Generic"]
    assert g["SystemProductName"]=="iMacPro1,1" and g["ProcessorType"]==0 and g["SystemMemoryStatus"]=="Auto"
    assert uuid.UUID(g["SystemUUID"]).version==4 and len(g["ROM"])==6 and len(g["MLB"])==17 and len(g["SystemSerialNumber"])==12
    for a in p["ACPI"]["Add"]:
        f=(oc/"ACPI"/a["Path"]).read_bytes()
        assert f[:4]==b"SSDT" and len(f)==int.from_bytes(f[4:8],"little") and sum(f)%256==0
    for driver in p["UEFI"]["Drivers"]:
        assert (oc/"Drivers"/driver["Path"]).read_bytes()[:2]==b"MZ"
    order=[]
    for entry in p["Kernel"]["Add"]:
        order.append(entry["BundlePath"])
        f=oc/"Kexts"/entry["BundlePath"]
        assert (f/entry["PlistPath"]).is_file()
        if entry["ExecutablePath"]: assert (f/entry["ExecutablePath"]).stat().st_size>0
    pairs=[("Lilu","NootedRed"),("Lilu","BlueToolFixup"),("USBToolBox","UTBMap"),("IntelBluetoothFirmware","IntelBTPatcher")]
    assert all(order.index(a+".kext")<order.index(b+".kext") for a,b in pairs)
    assert next(row for row in p["Kernel"]["Add"] if row["BundlePath"]=="AppleALC.kext")["Enabled"] is False
    assert order.index("NootedRed.kext") < order.index("AppleALC.kext")
    assert not any(n in order for n in ("WhateverGreen.kext","IntelBluetoothInjector.kext","UTBDefault.kext"))
    assert not p["Kernel"]["Quirks"]["XhciPortLimit"]
    patch=[a for a in p["Kernel"]["Patch"] if "Force cpuid_cores_per_package" in a["Comment"]]
    assert len(patch)==4 and all(a["Replace"][1]==6 for a in patch)
    family=[a for a in p["Kernel"]["Patch"] if "_cpuid_set_cpufamily" in a["Comment"] and a["MinKernel"]=="20.4.0"]
    assert len(family)==1 and family[0]["Enabled"] and family[0]["Base"]=="_cpuid_set_info"
    assert all(a.get("Base","")==a.get("Base","").strip() for a in p["Kernel"]["Patch"] if a["Enabled"])
    snapshot=plist(base/"Profiles"/(variant+".sanitized.plist"))
    sanitized=copy.deepcopy(p)
    for field in ("MLB","ROM","SystemSerialNumber","SystemUUID"):
        sanitized["PlatformInfo"]["Generic"].pop(field,None)
    assert plistlib.dumps(sanitized,fmt=plistlib.FMT_BINARY,sort_keys=True)==plistlib.dumps(snapshot,fmt=plistlib.FMT_BINARY,sort_keys=True), variant+" snapshot differs in type or value from generated configuration"
    m=plist(oc/"Kexts/UTBMap.kext/Contents/Info.plist")["IOKitPersonalities"]
    ports={a["IONameMatch"]:a["IOProviderMergeProperties"]["ports"] for a in m.values()}
    assert {k:len(v) for k,v in ports.items()}=={"PTXH":14,"XHC0":6,"XHC1":6}
    assert any(int.from_bytes(port["port"],"little")==9 and port["UsbConnector"]==255 for port in ports["PTXH"].values())
    bf=plist(oc/"Kexts/IntelBluetoothFirmware.kext/Contents/Info.plist")["IOKitPersonalities"]
    evidence=[name for name,item in bf.items() if "0x0029" in str(item) or (item.get("idVendor")==0x8087 and item.get("idProduct")==0x0029)]
    if not evidence:
        print("Firmware personalities:", [(k,v.get("idVendor"),v.get("idProduct")) for k,v in bf.items()][:12])
        raise AssertionError("8087:0029 firmware match missing")
    assert (p["Misc"]["Debug"]["Target"] & 64)!=0 if variant=="DEBUG" else p["Misc"]["Debug"]["Target"]==0
    print(variant,"EFI references, identities, AML checksums, core count, USB map, Bluetooth device match checked")
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    pins = json.loads((base/"Build/pinned-inputs.json").read_text(encoding="utf-8"))
    assert sha(base/"Build/AMD-Vanilla-upstream.plist") == pins["AMD-Vanilla.plist"]
    for name in p["ACPI"]["Add"]:
        rel = name["Path"]
        assert sha(oc/"ACPI"/rel) == pins["aml/"+rel]
    assert sha(oc/"Kexts/UTBMap.kext/Contents/Info.plist") == pins["UTBWin/UTBMap.kext/Contents/Info.plist"]
    文件摘要 = {}
    for 文件 in sorted(e.rglob("*")):
        if 文件.is_file():
            with 打开普通文件(文件) as 输入:
                文件摘要[文件.relative_to(e).as_posix()] = hashlib.file_digest(输入, "sha256").hexdigest()
    if 文件摘要.get("OC/config.plist") != hashlib.sha256(配置字节).hexdigest():
        raise SystemExit("验收期间 EFI 配置被替换或移走，请在构建结束后重新校验")
    checks.append(dict(
        variant=variant, core_count=6, config_bytes=len(配置字节),
        cpu_replacements=[a["Replace"].hex() for a in patch],
        usb_ports={k:len(v) for k,v in ports.items()},
        internal_bluetooth=dict(controller="PTXH", port=9, connector=255),
        kexts=[dict(bundle=a["BundlePath"],enabled=a["Enabled"],order=i) for i,a in enumerate(p["Kernel"]["Add"])],
        matched_bt_personalities=evidence,
        booter={k:p["Booter"]["Quirks"][k] for k in ("SetupVirtualMap","SyncRuntimePermissions","RebuildAppleMemoryMap","EnableWriteUnprotector","ResizeAppleGpuBars")},
        files=文件摘要,
    ))
debug = configs["DEBUG"]
release = configs["RELEASE"]
assert debug["Kernel"]["Add"] == release["Kernel"]["Add"]
assert debug["Kernel"]["Patch"] == release["Kernel"]["Patch"]
assert debug["ACPI"] == release["ACPI"]
assert debug["Booter"] == release["Booter"]
assert debug["DeviceProperties"] == release["DeviceProperties"]
assert debug["UEFI"] == release["UEFI"]
assert debug["PlatformInfo"] == release["PlatformInfo"]
(report_dir/"artifact-checks.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
