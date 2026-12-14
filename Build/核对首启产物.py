"""在 CI 中按用户命令生成首启版本，核对发布结果并及时释放私有临时副本。"""
import hashlib
import plistlib
import subprocess
import sys
import tempfile
from pathlib import Path

from 生成NRed单变量测试EFI import 根目录, 苹果


def 清单(目录):
    return {文件.relative_to(目录): hashlib.sha256(文件.read_bytes()).digest()
            for 文件 in 目录.rglob("*") if 文件.is_file()}


def 核对():
    目录 = 根目录 / "Picker-EFI"
    安装 = 目录 / "Install"
    原始 = 清单(安装)
    for 代号 in ("E", "F"):
        预期 = 原始.copy()
        for 版本 in ("DEBUG", "RELEASE"):
            路径 = Path(版本) / "GoldenGate/EFI/OC/config.plist"
            配置 = plistlib.loads((安装 / 路径).read_bytes())
            配置["NVRAM"]["Add"][苹果]["boot-args"] = "-v keepsyms=1 debug=0x100" if 版本 == "DEBUG" else ""
            配置["Kernel"]["Quirks"]["SetApfsTrimTimeout"] = 0 if 代号 == "F" else -1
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
