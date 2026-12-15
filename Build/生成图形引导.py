"""从已有构建结果生成图形选择器和文字救援目录。"""
import argparse
import copy
import ctypes
import json
import os
import plistlib
import re
import secrets
import shutil
import stat
import struct
import sys
import uuid
import tempfile
from pathlib import Path

from host_tools import 固定归档, 运行工具
from 生成NRed单变量测试EFI import 生成, 根目录, 苹果, 核显, 读取固件

主题 = r"Acidanthera\GoldenGate"
图标目录 = "Image/Acidanthera/GoldenGate/"
驱动 = {"OpenCanopy.efi": "", "ResetNvramEntry.efi": "--preserve-boot"}


def 读取资源(暂存):
    资源 = {}
    with 固定归档(暂存, "OcBinaryData.zip") as 包:
        for 项 in 包.namelist():
            路径 = 项.partition("/Resources/")[2]
            if 路径.startswith((图标目录, "Font/", "Label/")) and not 路径.endswith("/"):
                资源[路径] = 包.read(项)
    必选 = {图标目录 + 名 + ".icns" for 名 in
          "Cursor Selected Selector SetDefault Left Right HardDrive AppleRecv ExtAppleRecv".split()}
    必选.update("Font/Font_" + 名 for 名 in ("1x.bin", "1x.png", "2x.bin", "2x.png"))
    必选.update("Label/" + 名 + 扩展 for 名 in
              "EFIBoot Apple AppleRecv AppleTM Windows Other ResetNVRAM SIPDisabled SIPEnabled Shell FirmwareSettings Tool".split()
              for 扩展 in (".lbl", ".l2x"))
    if not 必选.issubset(资源) or not all(资源.values()):
        raise SystemExit("GoldenGate 资源不完整")
    return 资源


def 配置图形(目录, 版本, 日常, 资源):
    暂存 = 根目录 / "rebuild-inputs"
    调试 = 版本 == "DEBUG"
    工具包 = 暂存 / ("OpenCore-DEBUG" if 调试 else "OpenCore")
    文件 = 目录 / "OC/config.plist"
    配置 = plistlib.loads(文件.read_bytes())
    # OpenCore 1.0.8 Configuration，卷图标、固件指针、按启动项类型选择图标。
    配置["Misc"]["Boot"].update(PickerMode="External", PickerVariant=主题,
        PickerAttributes=0x01 | 0x10 | 0x80, ShowPicker=True, HideAuxiliary=日常, Timeout=5 if 日常 else 0)
    配置["Misc"]["Security"]["AllowSetDefault"] = 日常
    配置["Misc"]["BlessOverride"] = [r"\EFI\ubuntu\shimx64.efi"]
    with 固定归档(暂存, "OpenCore-DEBUG.zip" if 调试 else "next-OpenCore.zip") as 包:
        if (目录 / "OC/OpenCore.efi").read_bytes() != 包.read("X64/EFI/OC/OpenCore.efi"):
            raise SystemExit("OpenCore 与所选驱动归档版本不符")
        for 名称, 参数 in 驱动.items():
            路径 = "OC/Drivers/" + 名称
            内容 = 包.read("X64/EFI/" + 路径)
            (目录 / 路径).write_bytes(内容)
            if (目录 / 路径).read_bytes() != 内容:
                raise SystemExit("驱动回读失败")
            配置["UEFI"]["Drivers"].append(dict(Path=名称, Enabled=True, Arguments=参数,
                Comment=名称.removesuffix(".efi"), HideVerbose=False, LoadEarly=False))
    for 路径, 内容 in 资源.items():
        目标 = 目录 / "OC/Resources" / 路径
        目标.parent.mkdir(parents=True, exist_ok=True)
        目标.write_bytes(内容)
        if 目标.read_bytes() != 内容:
            raise SystemExit(f"资源回读失败 {路径}")
    文件.write_bytes(plistlib.dumps(配置, sort_keys=False))
    结果 = 运行工具(工具包, "ocvalidate", 文件)
    if 结果.returncode:
        raise SystemExit(结果.stdout + 结果.stderr)
    return plistlib.loads(文件.read_bytes())


def 发布新目录(工作, 输出):
    if sys.platform == "win32":
        工作.rename(输出)
        return
    # 同一文件系统上一次性发布，拒绝接管其他进程新建的空目录。
    系统库 = ctypes.CDLL(None, use_errno=True)
    源, 目标 = os.fsencode(工作), os.fsencode(输出)
    if sys.platform == "linux" and hasattr(系统库, "renameat2"):
        重命名 = 系统库.renameat2
        重命名.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        参数 = (-100, 源, -100, 目标, 1)  # AT_FDCWD, RENAME_NOREPLACE
    elif sys.platform == "darwin" and hasattr(系统库, "renamex_np"):
        重命名 = 系统库.renamex_np
        重命名.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        参数 = (源, 目标, 4)  # RENAME_EXCL
    else:
        raise SystemExit("系统不支持独占发布目录")
    重命名.restype = ctypes.c_int
    if 重命名(*参数):
        错误码 = ctypes.get_errno()
        raise OSError(错误码, os.strerror(错误码), 输出)


# 本机 BIOS 2803 当前内存映射。仅将 PCIe ECAM 排除在运行时映射之外。
保留映射 = (0xFD200000, 0xFD600000, 0xFEA00000, 0xFEB80000, 0xFEC10000, 0xFEC30000,
          0xFED00000, 0xFED40000, 0xFED80000, 0xFEDC2000, 0xFEDD4000, 0xFF000000)
引导命名空间 = "4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102"


def 设备路径(分区):
    if not isinstance(分区, uuid.UUID) or not 分区.int:
        raise SystemExit("L 需要本机共享 ESP 的 GPT 分区标识")
    # 与内盘 Ubuntu 的 EFI_LOAD_OPTION 对照。HD 节点限定第一分区及扇区范围。
    硬盘 = struct.pack("<BBHIQQ16sBB", 4, 1, 42, 1, 2048, 2201600, 分区.bytes_le, 2, 2)
    路径 = (r"\EFI\UBUNTU\SHIMX64.EFI" + "\0").encode("utf-16le")
    设备 = 硬盘 + struct.pack("<BBH", 4, 4, len(路径) + 4) + 路径 + b"\x7f\xff\x04\x00"
    return 设备


def 启动数据(分区):
    设备 = 设备路径(分区)
    return struct.pack("<IH", 1, len(设备)) + "Ubuntu\0".encode("utf-16le") + 设备


def 核对救援路径(布局, 记录):
    """只接受本机已核验的 sfdisk 布局和原 Ubuntu efivarfs 快照。"""
    表 = 布局["partitiontable"]
    项 = 表["partitions"][0]
    if (表["label"] != "gpt" or 表["unit"] != "sectors" or 表["sectorsize"] != 512
            or 项["node"] != "/dev/nvme0n1p1" or 项["start"] != 2048 or 项["size"] != 2201600
            or 项["type"].upper() != "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"):
        raise SystemExit("共享 ESP 布局变化，停止生成")
    分区 = uuid.UUID(项["uuid"])
    原值 = bytes.fromhex(记录["boot"]["Boot000A"])
    # efivarfs 属性与 EFI_LOAD_OPTION 头共 10 字节，描述是以零结尾的 CHAR16 数组。
    if len(原值) < 12 or struct.unpack_from("<II", 原值) != (7, 1):
        raise SystemExit("原 Ubuntu 启动项属性不符，要求已启用的普通引导项")
    长度 = struct.unpack_from("<H", 原值, 8)[0]
    起点 = next((i + 2 for i in range(10, len(原值) - 1, 2) if 原值[i:i+2] == b"\0\0"), None)
    预期 = 设备路径(分区)
    if 起点 is None or 长度 != len(预期) or 原值[起点:起点+长度] != 预期:
        raise SystemExit("原 Ubuntu 启动项与目标 ESP 不一致")
    # OpenCore 1.0.8 的 AddBootEntryFromBootOption 会丢弃加载参数。
    # 仅接受本机无附加参数的 shim，避免把不同启动语义当作已核验的路径。
    if 起点 + 长度 != len(原值):
        raise SystemExit("Ubuntu 启动项带有额外参数，须先验证 OpenCore 的加载行为")
    return 分区


def 恢复映射(配置):
    引导 = 配置["Booter"]
    菜单 = 配置["Misc"]["Boot"]
    变量 = 配置["NVRAM"]
    if (引导["MmioWhitelist"] or 引导["Quirks"]["DevirtualiseMmio"]
            or not 引导["Quirks"]["ProvideCustomSlide"] or not 菜单["ShowPicker"]
            or 菜单["LauncherOption"] != "Disabled" or 变量["WriteFlash"]
            or not 配置["UEFI"]["Quirks"]["RequestBootVarRouting"]
            or any(键.upper() == 引导命名空间 for 键 in 变量["Add"])):
        raise SystemExit("内存映射或临时启动变量前提不成立")
    菜单["Timeout"] = 5
    引导["MmioWhitelist"] = [dict(Address=地址, Comment="Keep runtime MMIO", Enabled=True) for 地址 in 保留映射]
    引导["Quirks"]["DevirtualiseMmio"] = True


def 救援配置(配置, 分区):
    恢复映射(配置)
    变量 = 配置["NVRAM"]
    # 仅 OpenCore 私有易失变量。已有值由 OpenCore 保留，部署前必须排除冲突。
    变量["Add"][引导命名空间] = {
        "OCBt0090": 启动数据(分区),
        "OCBtNext": b"\x90\x00",
    }


def 生成迷你身份():
    """一次构建的两个变体共用一组候选身份。"""
    工具包 = 根目录 / "rebuild-inputs" / "OpenCore"
    结果 = 运行工具(工具包, "macserial", "-m", "Macmini8,1", "-n", "1")
    配对 = re.fullmatch(r"([A-Z0-9]{12}) *[|] *([A-Z0-9]{17})", 结果.stdout.strip())
    if 结果.returncode or not 配对:
        raise SystemExit("Mac mini 身份生成失败")
    return dict(SystemProductName="Macmini8,1", SystemSerialNumber=配对[1], MLB=配对[2],
                ROM=bytes([(secrets.randbits(8) & 0xFC) | 2]) + secrets.token_bytes(5),
                SystemUUID=str(uuid.uuid4()).upper())


def 首启配置(文件, 版本, 配置, 实验, 固件数据=None, 分区=None, 迷你身份=None):
    """从已通过检查的 D 图形配置重建实测差异，文字救援保持 D 的隔离参数。"""
    参数 = 配置["NVRAM"]["Add"][苹果]
    预期 = "-v keepsyms=1 debug=0x100" if 版本 == "DEBUG" else ""
    if 参数["boot-args"] != (预期 + " -NRedOff").strip() or 配置["Kernel"]["Quirks"]["SetApfsTrimTimeout"] != -1:
        raise SystemExit("首启实验的 D 基线已变化")
    if 实验 != "J":
        参数["boot-args"] = 预期
    if 实验 == "F":
        配置["Kernel"]["Quirks"]["SetApfsTrimTimeout"] = 0
    elif 实验 == "G":
        # 本机 SATA 只连接 DVD 光驱。维持 E 的 NVMe、AHCI 和默认 TRIM。
        配置["Kernel"]["Block"].append(dict(
            Arch="x86_64", Comment="G - SATA ATAPI",
            Enabled=True, Identifier="com.apple.iokit.IOAHCISerialATAPI",
            MinKernel="24.0.0", MaxKernel="24.99.99", Strategy="Disable"))
    elif 实验 == "H":
        # 仅在 H 版图形引导中，允许 NVMeFix 以默认策略处理第三方控制器。
        列表 = 配置["Kernel"]["Add"]
        if not any(项["BundlePath"] == "Lilu.kext" and 项["Enabled"] for 项 in 列表):
            raise SystemExit("NVMeFix 需要先启用 Lilu")
        目录 = 文件.parent / "Kexts/NVMeFix.kext"
        目录.mkdir()
        with 固定归档(根目录 / "rebuild-inputs", f"NVMeFix-1.1.4-{版本}.zip") as 包:
            for 路径 in ("Contents/Info.plist", "Contents/MacOS/NVMeFix"):
                内容 = 包.read("NVMeFix.kext/" + 路径)
                目标 = 目录 / 路径
                目标.parent.mkdir(parents=True, exist_ok=True)
                目标.write_bytes(内容)
                if 目标.read_bytes() != 内容:
                    raise SystemExit("NVMeFix 回读不符")
        列表.append(dict(Arch="x86_64", BundlePath="NVMeFix.kext", Comment="H - NVMeFix",
                       Enabled=True, ExecutablePath="Contents/MacOS/NVMeFix", MaxKernel="24.99.99",
                       MinKernel="24.0.0", PlistPath="Contents/Info.plist"))
        if 版本 == "DEBUG":
            参数["boot-args"] += " -nvmefdbg"
    elif 实验 in ("I", "J", "K", "L", "M", "N"):
        # I 至 L 保持相同的 AX200 隔离。J 保留图形隔离参数。
        无线组 = {"itlwm.kext", "IntelBluetoothFirmware.kext", "IntelBTPatcher.kext", "BlueToolFixup.kext"}
        目标 = [项 for 项 in 配置["Kernel"]["Add"] if 项["BundlePath"] in 无线组]
        if len(目标) != len(无线组) or {项["BundlePath"] for 项 in 目标 if 项["Enabled"]} != 无线组:
            raise SystemExit("AX200 首启基线不匹配")
        for 项 in 目标:
            项["Enabled"] = False
        if 实验 in ("K", "L", "M", "N"):
            if not 固件数据:
                raise SystemExit(f"{实验} 需要校验过的本机核显固件")
            属性 = 配置["DeviceProperties"]["Add"].setdefault(核显, {})
            if "ATY,bin_image" in 属性:
                raise SystemExit("基线已有核显固件，停止生成")
            属性["ATY,bin_image"] = 固件数据
        if 实验 == "L":
            救援配置(配置, 分区)
        elif 实验 in ("M", "N"):
            恢复映射(配置)
            if 实验 == "N":
                平台 = 配置["PlatformInfo"]
                现有 = 平台["Generic"]
                if (not 平台["Automatic"] or 现有["SystemProductName"] != "iMacPro1,1"
                        or 配置["Misc"]["Security"]["SecureBootModel"] != "Disabled"
                        or not 迷你身份 or 迷你身份.get("SystemProductName") != "Macmini8,1"
                        or set(迷你身份) != {"SystemProductName", "MLB", "ROM", "SystemSerialNumber", "SystemUUID"}
                        or any(not 值 or 现有.get(键) == 值 for 键, 值 in 迷你身份.items())):
                    raise SystemExit("N 需要独立的 Mac mini 身份并保留 M 的平台策略")
                现有.update(迷你身份)
    文件.write_bytes(plistlib.dumps(配置, sort_keys=False))
    工具包 = 根目录 / "rebuild-inputs" / ("OpenCore-DEBUG" if 版本 == "DEBUG" else "OpenCore")
    结果 = 运行工具(工具包, "ocvalidate", 文件)
    if 结果.returncode:
        raise SystemExit(结果.stdout + 结果.stderr)


def 读取迷你身份(文件):
    """从已构建的 N 私有配置提取原有 Macmini8,1 身份，供 O 单变量复用。"""
    路径 = Path(文件)
    if not 路径.is_file():
        raise SystemExit("O 需要已生成的 N 私有配置")
    try:
        配置 = plistlib.loads(路径.read_bytes())
        通用 = 配置["PlatformInfo"]["Generic"]
        身份 = {键: 通用[键] for 键 in ("SystemProductName", "MLB", "ROM", "SystemSerialNumber", "SystemUUID")}
    except (KeyError, TypeError, ValueError, plistlib.InvalidFileException) as 错误:
        raise SystemExit("N 私有配置的平台身份不完整") from 错误
    if (身份["SystemProductName"] != "Macmini8,1"
            or type(身份["SystemSerialNumber"]) is not str or len(身份["SystemSerialNumber"]) != 12
            or type(身份["MLB"]) is not str or len(身份["MLB"]) != 17
            or type(身份["ROM"]) is not bytes or len(身份["ROM"]) != 6
            or type(身份["SystemUUID"]) is not str):
        raise SystemExit("N 私有配置的 Macmini8,1 身份格式不合法")
    try:
        if str(uuid.UUID(身份["SystemUUID"])).upper() != 身份["SystemUUID"]:
            raise ValueError
    except ValueError:
        raise SystemExit("N 私有配置的 Macintosh UUID 格式不合法") from None
    return 身份


def 构建(输出, 固件, 实验=None, 实验固件=None, 救援=None, 自动=None, 迷你=None):
    固件数据 = 分区 = 迷你身份 = None
    if 迷你 is not None:
        if any(项 is not None for 项 in (自动, 实验固件, 固件, 实验, 救援)):
            raise SystemExit("N 不能与其他引导模式混用")
        固件数据 = 读取固件(迷你)
        实验 = "N"
    if 自动 is not None:
        if any(项 is not None for 项 in (实验固件, 固件, 实验, 救援)):
            raise SystemExit("M 不能与其他引导模式混用")
        固件数据 = 读取固件(自动)
        实验 = "M"
    if 救援 is not None:
        if any(项 is not None for 项 in (实验固件, 固件, 实验)):
            raise SystemExit("L 不能与其他引导模式混用")
        固件数据 = 读取固件(Path(救援[0]))
        分区 = 核对救援路径(json.loads(Path(救援[1]).read_bytes()), json.loads(Path(救援[2]).read_bytes()))
        实验 = "L"
    if 实验固件 is not None:
        if 实验 is not None or 固件 is not None:
            raise SystemExit("K 不能与其他引导模式混用")
        固件数据 = 读取固件(实验固件)
        实验 = "K"
    日常 = 固件 is not None
    if sys.platform == "win32" and sys.version_info < (3, 12, 4):
        raise SystemExit("Windows 图形构建需支持私有目录权限的 Python 3.12.4 或更新版本")
    if 输出.is_symlink() or 输出.exists():
        raise FileExistsError(输出)
    输出 = 输出.resolve()
    if 输出.is_relative_to(根目录) and not 输出.is_relative_to(根目录 / "Picker-EFI"):
        raise SystemExit("请使用 Picker-EFI 下的新目录，或仓库外的新目录")
    输出.parent.mkdir(parents=True, exist_ok=True)
    资源 = 读取资源(根目录 / "rebuild-inputs")
    if 实验 == "N":
        迷你身份 = 生成迷你身份()
    with tempfile.TemporaryDirectory(dir=输出.parent) as 临时:
        工作 = Path(临时) / "publish"
        工作.mkdir(mode=0o700)
        for 版本 in ("DEBUG", "RELEASE"):
            文字 = 工作 / 版本 / "Text"
            图形 = 工作 / 版本 / "GoldenGate" / "EFI"
            生成(版本, 文字, 固件)
            原配置 = plistlib.loads((文字 / "EFI/OC/config.plist").read_bytes())
            if 原配置["Misc"]["Boot"]["PickerMode"] != "Builtin":
                raise SystemExit("文字救援配置错误")
            shutil.copytree(文字 / "EFI", 图形)
            配置 = 配置图形(图形, 版本, 日常, 资源)
            菜单 = 配置["Misc"]["Boot"]
            if (菜单["PickerMode"], 菜单["PickerVariant"], 菜单["ShowPicker"], 菜单["Timeout"], 菜单["HideAuxiliary"]) != (
                    "External", 主题, True, 5 if 日常 else 0, 日常):
                raise SystemExit("选择器模式与目标阶段不符")
            已启用 = {项["Path"] for 项 in 配置["UEFI"]["Drivers"] if 项["Enabled"]}
            if not 已启用.issuperset(驱动) or not 配置["UEFI"]["Input"]["KeySupport"]:
                raise SystemExit("驱动或键盘支持缺失")
            if any(配置[键] != 原配置[键] for 键 in ("Kernel", "Booter", "ACPI", "DeviceProperties", "PlatformInfo", "NVRAM")):
                raise SystemExit("选择器改变了硬件基线")
            if ("-NRedOff" in 配置["NVRAM"]["Add"][苹果]["boot-args"].split()) == 日常:
                raise SystemExit("启动参数与所选阶段不符")
            if 实验:
                首启配置(图形 / "OC/config.plist", 版本, 配置, 实验, 固件数据, 分区, 迷你身份)
            if 实验 in ("L", "M", "N"):
                (图形 / "ubuntu").mkdir()
                (图形 / "ubuntu/.contentDetails").write_bytes(b"Ubuntu")
            print(版本, 实验 or ("日常" if 日常 else "D"), "GoldenGate 通过 ocvalidate，已核对资源数", len(资源))
        发布新目录(工作, 输出)


def 配置值完全相同(左, 右):
    """连 plist 标量类型一起比较，不把 true 与整数 1 当作相同。"""
    if type(左) is not type(右):
        return False
    if isinstance(左, dict):
        return 左.keys() == 右.keys() and all(配置值完全相同(左[键], 右[键]) for 键 in 左)
    if isinstance(左, list):
        return len(左) == len(右) and all(配置值完全相同(项, 对项) for 项, 对项 in zip(左, 右))
    return 左 == 右


def O配置(基准, 固件数据):
    """从实测 N 配置派生 O，只允许 GoldenGate 启动参数增加 NRedDPDelay。"""
    属性 = 基准["DeviceProperties"]["Add"].get(核显, {})
    if type(属性.get("ATY,bin_image")) is not bytes or 属性["ATY,bin_image"] != 固件数据:
        raise SystemExit("O 基准中的核显固件与本次核验 ROM 不一致")
    基准参数 = 基准["NVRAM"]["Add"][苹果]["boot-args"]
    if type(基准参数) is not str or "-NRedDPDelay" in 基准参数.split():
        raise SystemExit("O 的 N 基准启动参数不合法")
    结果 = copy.deepcopy(基准)
    分隔符 = " " if 基准参数 and not 基准参数[-1].isspace() else ""
    结果["NVRAM"]["Add"][苹果]["boot-args"] = 基准参数 + 分隔符 + "-NRedDPDelay"
    还原 = copy.deepcopy(结果)
    还原["NVRAM"]["Add"][苹果]["boot-args"] = 基准参数
    if not 配置值完全相同(还原, 基准):
        raise SystemExit("O 除启动参数外仍有配置差异")
    return 结果


def 核对EFI载荷(efi, 模式):
    """核对配置引用的 ACPI、驱动、kext 和工具，以及引导与救援入口。"""
    配置路径 = efi / "OC/config.plist"
    for 相对 in ("BOOT/BOOTx64.efi", "OC/OpenCore.efi", "OC/config.plist"):
        if not (efi / 相对).is_file():
            raise SystemExit(f"{模式} 缺少必要引导文件: {相对}")
    配置 = plistlib.loads(配置路径.read_bytes())
    oc = (efi / "OC").resolve()

    def 必须存在(路径):
        实际 = 路径.resolve()
        if not 实际.is_relative_to(oc) or not 实际.is_file():
            raise SystemExit(f"{模式} 缺少配置引用的载荷: {路径.name}")

    for 项 in 配置["ACPI"]["Add"]:
        if 项.get("Enabled") is False:
            continue
        必须存在(oc / "ACPI" / 项["Path"])
    for 项 in 配置["UEFI"]["Drivers"]:
        if 项.get("Enabled") is False:
            continue
        必须存在(oc / "Drivers" / 项["Path"])
    for 项 in 配置["Kernel"]["Add"]:
        if 项.get("Enabled") is False:
            continue
        根 = oc / "Kexts" / 项["BundlePath"]
        if not 根.resolve().is_relative_to(oc) or not 根.is_dir():
            raise SystemExit(f"{模式} 缺少配置引用的 kext: {项['BundlePath']}")
        for 键 in ("PlistPath", "ExecutablePath"):
            if 项.get(键):
                必须存在(根 / 项[键])
    for 项 in 配置["Misc"]["Tools"]:
        if 项.get("Enabled") is False:
            continue
        必须存在(oc / "Tools" / 项["Path"])
    if 模式 == "GoldenGate":
        for 相对 in (
                "Resources/Image/Acidanthera/GoldenGate/Cursor.icns",
                "Resources/Font/Font_1x.bin", "Resources/Font/Font_2x.bin",
                "Resources/Label/EFIBoot.lbl", "ubuntu/.contentDetails"):
            if 相对.startswith("ubuntu/"):
                if not (efi / 相对).is_file():
                    raise SystemExit(f"GoldenGate 缺少 Ubuntu 名称载荷: {相对}")
            else:
                必须存在(efi / "OC" / 相对)


def 核对O基准(快照, 固件数据):
    身份 = []
    for 版本 in ("DEBUG", "RELEASE"):
        for 模式 in ("GoldenGate", "Text"):
            核对EFI载荷(快照 / 版本 / 模式 / "EFI", 模式)
        配置路径 = 快照 / 版本 / "GoldenGate/EFI/OC/config.plist"
        配置 = plistlib.loads(配置路径.read_bytes())
        O配置(配置, 固件数据)
        身份.append(读取迷你身份(配置路径))
    if 身份[0] != 身份[1]:
        raise SystemExit("N 的 DEBUG 与 RELEASE 身份不一致")


def 是链接(路径):
    return 路径.is_symlink() or getattr(路径, "is_junction", lambda: False)()


def 写入O配置(路径, 数据):
    原权限 = 路径.stat().st_mode
    try:
        os.chmod(路径, 原权限 | stat.S_IWUSR)
        路径.write_bytes(数据)
    finally:
        os.chmod(路径, 原权限)


def 复制私有树(源, 目标):
    if sys.platform == "win32" and sys.version_info < (3, 12, 4):
        raise SystemExit("Windows 图形构建需支持私有目录权限的 Python 3.12.4 或更新版本")
    目标.mkdir(mode=0o700)
    for 项 in 源.iterdir():
        if 是链接(项):
            raise SystemExit(f"N 基准包含符号链接或目录联接: {项.name}")
        if 项.is_dir():
            if any(是链接(子项) for 子项 in 项.rglob("*")):
                raise SystemExit(f"N 基准包含符号链接或目录联接: {项.name}")
            shutil.copytree(项, 目标 / 项.name)
        elif 项.is_file():
            shutil.copy2(项, 目标 / 项.name)
        else:
            raise SystemExit("N 基准包含特殊文件")


def 核对O目录(基准, 候选, 固件数据):
    """核对整棵私有 EFI 树；只允许两份 GoldenGate 配置增加延时参数。"""
    def 文件表(目录):
        结果 = {}
        for 路径 in 目录.rglob("*"):
            if 是链接(路径):
                raise SystemExit(f"拒绝对包含链接的目录执行 O 派生: {路径.name}")
            if 路径.is_file():
                结果[路径.relative_to(目录).as_posix()] = 路径
        return 结果

    基准文件 = 文件表(基准)
    候选文件 = 文件表(候选)
    if 基准文件.keys() != 候选文件.keys():
        raise SystemExit("O 与 N 的文件清单不一致")
    允许配置 = {f"{版本}/GoldenGate/EFI/OC/config.plist" for 版本 in ("DEBUG", "RELEASE")}
    for 相对, 基准路径 in 基准文件.items():
        候选路径 = 候选文件[相对]
        if 相对 in 允许配置:
            预期 = O配置(plistlib.loads(基准路径.read_bytes()), 固件数据)
            实际 = plistlib.loads(候选路径.read_bytes())
            if not 配置值完全相同(实际, 预期):
                raise SystemExit(f"O 配置超出允许差异: {相对}")
        elif 基准路径.read_bytes() != 候选路径.read_bytes():
            raise SystemExit(f"O 非配置载荷发生变化: {相对}")


def 构建O(输出, 参数):
    """从实测 N 私有候选原样复制双版本目录，只在两份图形配置增加延时参数。"""
    固件路径, 基准 = Path(参数[0]), Path(参数[1])
    if not 基准.is_dir() or 是链接(基准):
        raise SystemExit("O 需要已实测且含双版本的 N 私有候选目录")
    if any(是链接(路径) for 路径 in 基准.rglob("*")):
        raise SystemExit("N 基准目录包含符号链接或目录联接")
    if 是链接(输出) or 输出.exists():
        raise FileExistsError(输出)
    基准 = 基准.resolve()
    输出 = 输出.resolve()
    if 输出.is_relative_to(根目录) and not 输出.is_relative_to(根目录 / "Picker-EFI"):
        raise SystemExit("请使用 Picker-EFI 下的新目录，或仓库外的新目录")
    if 输出.is_relative_to(基准):
        raise SystemExit("O 输出不能位于 N 基准目录内")
    if sys.platform == "win32" and sys.version_info < (3, 12, 4):
        raise SystemExit("Windows 图形构建需支持私有目录权限的 Python 3.12.4 或更新版本")
    输出.parent.mkdir(parents=True, exist_ok=True)
    固件数据 = 读取固件(固件路径)
    with tempfile.TemporaryDirectory(dir=输出.parent) as 临时:
        快照 = Path(临时) / "N"
        候选 = Path(临时) / "publish"
        复制私有树(基准, 快照)
        核对O基准(快照, 固件数据)
        复制私有树(快照, 候选)
        for 版本 in ("DEBUG", "RELEASE"):
            配置路径 = 候选 / 版本 / "GoldenGate/EFI/OC/config.plist"
            配置 = O配置(plistlib.loads(配置路径.read_bytes()), 固件数据)
            写入O配置(配置路径, plistlib.dumps(配置, sort_keys=False))
            工具包 = 根目录 / "rebuild-inputs" / ("OpenCore-DEBUG" if 版本 == "DEBUG" else "OpenCore")
            结果 = 运行工具(工具包, "ocvalidate", 配置路径)
            if 结果.returncode:
                raise SystemExit(结果.stdout + 结果.stderr)
        核对O目录(快照, 候选, 固件数据)
        发布新目录(候选, 输出)
    print("O", "GoldenGate 通过 ocvalidate；仅 GoldenGate boot-args 增加 -NRedDPDelay", 输出)


if __name__ == "__main__":
    解析器 = argparse.ArgumentParser(description=__doc__)
    解析器.add_argument("output", type=Path)
    模式 = 解析器.add_mutually_exclusive_group()
    模式.add_argument("--first-boot", choices=("E", "F", "G", "H", "I", "J"), help="生成首启实验图形 EFI，保留文字救援")
    模式.add_argument("--daily-vbios", type=Path, help="仅在本机固件对照通过后使用日常配置")
    模式.add_argument("--metal-vbios", type=Path, help="K 实验，仅图形版启用 NootedRed 并提供本机核显固件")
    模式.add_argument("--rescue-l", nargs=3, metavar=("ROM", "LAYOUT", "BOOT_SNAPSHOT"), help="L 实验，仅用于已核验布局的本机内盘")
    模式.add_argument("--macos-m", type=Path, metavar="ROM", help="M 实验，保留 L 的映射和菜单，撤销 Ubuntu 临时选择")
    模式.add_argument("--mini-n", type=Path, metavar="ROM", help="N 实验，从 M 隔离构建 Macmini8,1 图形候选")
    模式.add_argument("--mini-o", nargs=2, metavar=("ROM", "N_ROOT"),
                    help="O 实验，从实测 N 私有候选原样复制，仅在 GoldenGate 配置追加 NRedDPDelay")
    参数 = 解析器.parse_args()
    if 参数.mini_o is not None:
        if any(项 is not None for 项 in (参数.daily_vbios, 参数.first_boot, 参数.metal_vbios,
                                          参数.rescue_l, 参数.macos_m, 参数.mini_n)):
            raise SystemExit("O 不能与其他引导模式混用")
        构建O(参数.output, 参数.mini_o)
    else:
        构建(参数.output, 参数.daily_vbios, 参数.first_boot, 参数.metal_vbios, 参数.rescue_l, 参数.macos_m,
             参数.mini_n)
