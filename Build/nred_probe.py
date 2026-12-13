"""从同一份已验收快照的 EFI 派生独立测试目录，不覆盖原件。"""
import argparse
import copy
import hashlib
from pathlib import Path
import plistlib
import shutil
import tempfile

from host_tools import 运行工具

苹果 = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
核显 = "PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0)"
根目录 = Path(__file__).resolve().parent.parent


def 读取固件(文件):
    数据 = 文件.read_bytes()
    if not 512 <= len(数据) <= 65536 or 数据[:2] != b"\x55\xaa" or 数据[2] * 512 != len(数据) or sum(数据) % 256:
        raise SystemExit("ROM 长度、签名或校验和错误")
    表 = int.from_bytes(数据[0x48:0x4A], "little")
    设备 = int.from_bytes(数据[0x18:0x1A], "little")
    if not 表 or 数据[表+4:表+8] not in (b"ATOM", b"MOTA") or 数据[设备:设备+8] != b"PCIR\x02\x10\x38\x16":
        raise SystemExit("需要本机 1002:1638 的 ATOMBIOS")
    # 绑定实机导出值，避免同一 PCI ID 的其他板卡固件被误用。
    if hashlib.sha256(数据).hexdigest() != "7ce569b1db9c9869bc43f1a40d1310b22d39cfc22b0b9bf2c14312d4d65b5208":
        raise SystemExit("与已核验的本机导出值不符，需重新核实固件来源")
    return 数据


def 生成(版本, 目标, 固件):
    来源 = 根目录 / ("USB-Root/EFI" if 版本 == "DEBUG" else "Release-EFI")
    工具包 = 根目录 / "rebuild-inputs" / ("OpenCore-DEBUG" if 版本 == "DEBUG" else "OpenCore")
    if 目标.exists() or 目标.is_symlink() or 目标.resolve().is_relative_to(来源.resolve()):
        raise SystemExit("请在来源目录外指定新的目标目录")
    配置 = plistlib.loads((来源 / "OC/config.plist").read_bytes())
    脱敏 = copy.deepcopy(配置)
    for 键 in ("MLB", "ROM", "SystemSerialNumber", "SystemUUID"):
        del 脱敏["PlatformInfo"]["Generic"][键]
    快照 = plistlib.loads((根目录 / "Profiles" / f"{版本}.sanitized.plist").read_bytes())
    if plistlib.dumps(脱敏) != plistlib.dumps(快照):
        raise SystemExit("基线配置已变化，请先核对原始 EFI")
    if 固件 is None:
        参数 = 配置["NVRAM"]["Add"][苹果]
        参数["boot-args"] = (参数["boot-args"] + " -NRedOff").strip()
    else:
        配置["DeviceProperties"]["Add"].setdefault(核显, {})["ATY,bin_image"] = 读取固件(固件)
    目标.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=目标.parent) as 临时目录:
        候选 = Path(临时目录) / "EFI"
        shutil.copytree(来源, 候选)
        文件 = 候选 / "OC/config.plist"
        文件.write_bytes(plistlib.dumps(配置, sort_keys=False))
        结果 = 运行工具(工具包, "ocvalidate", 文件)
        if 结果.returncode:
            raise SystemExit(结果.stdout + 结果.stderr)
        候选.rename(目标)
    print(版本, "单变量 EFI 通过 ocvalidate", 目标)


if __name__ == "__main__":
    解析器 = argparse.ArgumentParser(description=__doc__)
    解析器.add_argument("variant", choices=("DEBUG", "RELEASE"))
    解析器.add_argument("output", type=Path)
    模式 = 解析器.add_mutually_exclusive_group(required=True)
    模式.add_argument("--off", action="store_true")
    模式.add_argument("--vbios", type=Path)
    选项 = 解析器.parse_args()
    生成(选项.variant, 选项.output, 选项.vbios)
