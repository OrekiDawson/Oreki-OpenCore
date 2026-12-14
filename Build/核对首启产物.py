"""在 CI 中按用户命令生成首启版本，核对发布结果并及时释放私有临时副本。"""
import hashlib
import plistlib
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from host_tools import 固定归档
from 生成NRed单变量测试EFI import 根目录, 苹果


def 清单(目录):
    摘要 = {}
    待查 = [目录]
    while 待查:
        当前 = 待查.pop()
        属性 = 当前.lstat()
        if stat.S_ISLNK(属性.st_mode) or getattr(属性, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise SystemExit("首启目录或文件不能是符号链接或重解析点")
        if stat.S_ISDIR(属性.st_mode):
            待查.extend(当前.iterdir())
        elif stat.S_ISREG(属性.st_mode) and 当前 != 目录:
            摘要[当前.relative_to(目录)] = hashlib.sha256(当前.read_bytes()).digest()
        else:
            raise SystemExit("首启目录中只允许普通文件和目录")
    return 摘要


def 核对():
    目录 = 根目录 / "Picker-EFI"
    安装 = 目录 / "Install"
    原始 = 清单(安装)
    for 代号 in ("E", "F", "G", "H", "I", "J"):
        预期 = 原始.copy()
        for 版本 in ("DEBUG", "RELEASE"):
            路径 = Path(版本) / "GoldenGate/EFI/OC/config.plist"
            配置 = plistlib.loads((安装 / 路径).read_bytes())
            配置["NVRAM"]["Add"][苹果]["boot-args"] = "-v keepsyms=1 debug=0x100" if 版本 == "DEBUG" else ""
            配置["Kernel"]["Quirks"]["SetApfsTrimTimeout"] = 0 if 代号 == "F" else -1
            if 代号 == "G":
                配置["Kernel"]["Block"].append({
                    "Arch": "x86_64", "Comment": "G - SATA ATAPI",
                    "Enabled": True, "Identifier": "com.apple.iokit.IOAHCISerialATAPI",
                    "MinKernel": "24.0.0", "MaxKernel": "24.99.99", "Strategy": "Disable"})
            if 代号 == "H":
                配置["Kernel"]["Add"].append({
                    "Arch": "x86_64", "BundlePath": "NVMeFix.kext", "Comment": "H - NVMeFix",
                    "Enabled": True, "ExecutablePath": "Contents/MacOS/NVMeFix", "MaxKernel": "24.99.99",
                    "MinKernel": "24.0.0", "PlistPath": "Contents/Info.plist"})
                if 版本 == "DEBUG":
                    配置["NVRAM"]["Add"][苹果]["boot-args"] += " -nvmefdbg"
                with 固定归档(根目录 / "rebuild-inputs", f"NVMeFix-1.1.4-{版本}.zip") as 包:
                    for 名称 in ("NVMeFix.kext/Contents/Info.plist", "NVMeFix.kext/Contents/MacOS/NVMeFix"):
                        预期[路径.parent / "Kexts" / 名称] = hashlib.sha256(包.read(名称)).digest()
            if 代号 == "J":
                配置["NVRAM"]["Add"][苹果]["boot-args"] = (
                    "-v keepsyms=1 debug=0x100 -NRedOff" if 版本 == "DEBUG" else "-NRedOff")
            if 代号 in ("I", "J"):
                for 项 in 配置["Kernel"]["Add"]:
                    if 项["BundlePath"] in ("itlwm.kext", "IntelBluetoothFirmware.kext",
                                               "IntelBTPatcher.kext", "BlueToolFixup.kext"):
                        项["Enabled"] = False
            预期[路径] = hashlib.sha256(plistlib.dumps(配置, sort_keys=False)).digest()
        with tempfile.TemporaryDirectory(dir=目录) as 临时:
            输出 = Path(临时) / 代号
            subprocess.run([sys.executable, Path(__file__).with_name("生成图形引导.py"),
                            输出, "--first-boot", 代号], check=True)
            if 清单(输出) != 预期:
                raise SystemExit(f"{代号} 图形或文字救援产物与实测差异不符")
            print(代号, "已核对双版本图形配置和文字救援清单")
    if 清单(安装) != 原始:
        raise SystemExit("安装版产物发生变化")


if __name__ == "__main__":
    核对()
