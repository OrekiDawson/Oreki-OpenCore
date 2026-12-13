"""从固定版本的 OpenCore 归档运行宿主工具，并提供只读介质校验。"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import tempfile
import zipfile


def 固定归档(目录, 文件名):
    来源 = json.loads(Path(__file__).with_name("upstream-sources.json").read_bytes())
    摘要 = next(项["sha256"] for 项 in 来源 if 项["archive"] == 文件名)
    标志 = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(目录 / 文件名, 标志), "rb") as 输入:
        if not stat.S_ISREG(os.fstat(输入.fileno()).st_mode):
            raise SystemExit(f"OpenCore 归档必须是普通文件 {文件名}")
        数据 = 输入.read(32 * 1024 * 1024)
        if 输入.read(1):
            raise SystemExit(f"固定 OpenCore 归档异常过大 {文件名}")
    if hashlib.sha256(数据).hexdigest() != 摘要:
        raise SystemExit(f"OpenCore 归档校验失败 {文件名}")
    return zipfile.ZipFile(io.BytesIO(数据))


def 运行工具(目录, 名称, *参数):
    后缀 = {"Windows": ".exe", "Linux": ".linux", "Darwin": ""}.get(platform.system())
    if 后缀 is None or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("需要 Windows、Linux 或 macOS x86_64 宿主")
    文件名 = {"OpenCore": "next-OpenCore.zip", "OpenCore-DEBUG": "OpenCore-DEBUG.zip"}[目录.name]
    if 名称 not in ("macserial", "ocvalidate"):
        raise ValueError(名称)
    临时根目录 = os.environ.get("OPENCORE_TOOL_TMPDIR") or None
    with tempfile.TemporaryDirectory(dir=临时根目录) as 临时目录, 固定归档(目录.parent, 文件名) as 归档:
        工具 = Path(临时目录) / (名称 + 后缀)
        工具.write_bytes(归档.read(f"Utilities/{名称}/{工具.name}"))
        if os.name == "posix":
            工具.chmod(0o700)
        try:
            return subprocess.run([工具.resolve(), *参数], capture_output=True, text=True)
        except PermissionError as 错误:
            raise SystemExit(f"无法启动 {名称}，请将 OPENCORE_TOOL_TMPDIR 指向可写且允许执行的可信目录") from 错误


def 校验表():
    编译器 = shutil.which("iasl.exe" if os.name == "nt" else "iasl")
    if not 编译器:
        raise SystemExit("请将 ACPICA iasl 加入 PATH")
    源目录 = Path(__file__).resolve().with_name("ACPI")
    源文件 = sorted(路径 for 路径 in 源目录.glob("*.dsl") if 路径.is_file())
    if not 源文件:
        raise SystemExit("未找到 ACPI DSL 源文件")
    with tempfile.TemporaryDirectory() as 临时目录:
        for 路径 in 源文件:
            subprocess.run([编译器, "-p", Path(临时目录) / 路径.stem, 路径], check=True)


def 比较目录(源目录, 目标目录):
    路径列表 = [str(路径.resolve(strict=True)) for 路径 in (源目录, 目标目录)]
    if not all(Path(路径).is_dir() for 路径 in 路径列表):
        raise SystemExit("请指定两个已有目录")
    if os.name == "nt":
        工具目录 = Path(os.environ.get("MSYS2_ROOT", "C:/msys64")) / "usr/bin"
        命令 = 工具目录 / "rsync.exe"
        路径列表 = [subprocess.check_output([工具目录 / "cygpath.exe", "-u", 路径],
                                         encoding="utf-8").rstrip("\r\n") for 路径 in 路径列表]
    else:
        命令 = "rsync"
    参数 = [命令, "-rcnvi", "--links", "--delete", "--out-format=%i|%n%L", "--",
          *(路径.rstrip("/") + "/" for 路径 in 路径列表)]
    有差异 = False
    with subprocess.Popen(参数, stdout=subprocess.PIPE) as 进程:
        for 行 in 进程.stdout:
            if b"|" in 行 or b"*deleting" in 行 or b"skipping" in 行:
                print(os.fsdecode(行).rstrip(), flush=True)
                有差异 = True
        if 进程.wait():
            raise SystemExit(f"rsync 执行失败，退出码 {进程.returncode}")
    if 有差异:
        raise SystemExit("目录存在差异，仅预演")
    print("只读 rsync 比对无差异")


if __name__ == "__main__":
    解析器 = argparse.ArgumentParser()
    操作 = 解析器.add_subparsers(dest="action", required=True)
    操作.add_parser("acpi")
    比对 = 操作.add_parser("compare")
    比对.add_argument("source", type=Path)
    比对.add_argument("target", type=Path)
    选项 = 解析器.parse_args()
    if 选项.action == "acpi":
        校验表()
    else:
        比较目录(选项.source, 选项.target)
