"""从同一份已验收快照的 EFI 派生独立测试目录，不覆盖原件。"""
import argparse
import copy
import hashlib
import json
import os
import stat
from pathlib import Path
import plistlib
import shutil
import tempfile

from host_tools import 运行工具

苹果 = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
核显 = "PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0)"
根目录 = Path(__file__).resolve().parent.parent


def 读取固件(文件):
    标志 = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(文件, 标志), "rb") as 输入:
        if not stat.S_ISREG(os.fstat(输入.fileno()).st_mode):
            raise SystemExit("请选择普通 ROM 文件")
        数据 = 输入.read(65537)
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


def 读取基线(版本):
    报告 = Path(os.environ.get("OREKI_REPORT_DIR", 根目录 / "Reports")) / "artifact-checks.json"
    if not 报告.is_file():
        raise SystemExit("请先使用 check-efi.py 生成并保存本轮基线报告")
    return next(项 for 项 in json.loads(报告.read_bytes()) if 项["variant"] == 版本)


def 复核文件(目录, 基线):
    预期 = 基线["files"]
    实际 = {}
    配置数据 = None
    for 路径 in 目录.rglob("*"):
        if 路径.is_symlink() or getattr(路径, "is_junction", lambda: False)():
            raise SystemExit("拒绝使用包含链接的 EFI")
        if 路径.is_file():
            相对路径 = 路径.relative_to(目录).as_posix()
            if 相对路径 not in 预期:
                raise SystemExit("EFI 存在清单外文件")
            标志 = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
            with os.fdopen(os.open(路径, 标志), "rb") as 输入:
                if not stat.S_ISREG(os.fstat(输入.fileno()).st_mode):
                    raise SystemExit("EFI 中存在特殊文件")
                if 相对路径 == "OC/config.plist":
                    长度 = 基线.get("config_bytes")
                    if type(长度) is not int or 长度 <= 0:
                        raise SystemExit("请用新版 check-efi.py 生成带有配置长度的基线报告")
                    if os.fstat(输入.fileno()).st_size != 长度:
                        raise SystemExit("配置长度与基线不符")
                    with tempfile.SpooledTemporaryFile(max_size=1024*1024) as 副本:
                        摘要 = hashlib.sha256()
                        while 长度:
                            块 = 输入.read(min(长度, 65536))
                            if not 块:
                                raise SystemExit("读取期间配置被截断")
                            副本.write(块)
                            摘要.update(块)
                            长度 -= len(块)
                        实际[相对路径] = 摘要.hexdigest()
                        if 输入.read(1) or 实际[相对路径] != 预期[相对路径]:
                            raise SystemExit("配置内容与基线不符")
                        副本.seek(0)
                        配置数据 = 副本.read()
                else:
                    实际[相对路径] = hashlib.file_digest(输入, "sha256").hexdigest()
        elif not 路径.is_dir():
            raise SystemExit("EFI 中存在特殊文件")
    if 实际 != 预期 or 配置数据 is None:
        raise SystemExit("EFI 文件清单或摘要与本轮基线不符")
    return 配置数据


def 核验配置(配置数据, 版本):
    配置 = plistlib.loads(配置数据)
    脱敏 = copy.deepcopy(配置)
    for 键 in ("MLB", "ROM", "SystemSerialNumber", "SystemUUID"):
        del 脱敏["PlatformInfo"]["Generic"][键]
    快照 = plistlib.loads((根目录 / "Profiles" / f"{版本}.sanitized.plist").read_bytes())
    if plistlib.dumps(脱敏) != plistlib.dumps(快照):
        raise SystemExit("基线配置已变化，请先核对原始 EFI")
    return 配置


def 生成(版本, 目标, 固件):
    来源 = 根目录 / ("USB-Root/EFI" if 版本 == "DEBUG" else "Release-EFI")
    工具包 = 根目录 / "rebuild-inputs" / ("OpenCore-DEBUG" if 版本 == "DEBUG" else "OpenCore")
    if 目标.exists() or 目标.is_symlink() or any(目标.resolve().is_relative_to((根目录 / 路径).resolve())
                                        for 路径 in ("USB-Root/EFI", "Release-EFI")):
        raise SystemExit("请在来源目录外指定新的目标目录")
    if 来源.resolve() != 来源:
        raise SystemExit("EFI 基线目录不能是链接")
    基线 = 读取基线(版本)
    核验配置(复核文件(来源, 基线), 版本)
    目标.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=目标.parent) as 临时目录:
        候选 = Path(临时目录) / "EFI"
        shutil.copytree(来源, 候选, symlinks=True)
        文件 = 候选 / "OC/config.plist"
        配置 = 核验配置(复核文件(候选, 基线), 版本)
        if 固件 is None:
            参数 = 配置["NVRAM"]["Add"][苹果]
            参数["boot-args"] = (参数["boot-args"] + " -NRedOff").strip()
        else:
            配置["DeviceProperties"]["Add"].setdefault(核显, {})["ATY,bin_image"] = 读取固件(固件)
        文件.write_bytes(plistlib.dumps(配置, sort_keys=False))
        结果 = 运行工具(工具包, "ocvalidate", 文件)
        if 结果.returncode:
            raise SystemExit(结果.stdout + 结果.stderr)
        目标.mkdir(mode=0o700)
        try:
            候选.rename(目标 / "EFI")
        except OSError as 错误:
            # 发布失败后无法保证路径仍归本进程所有。
            错误.add_note("请核对输出目录归属，重试时选择新目录。")
            raise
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
