"""只读比对 J 源 EFI、共享 ESP 目录和这台机器的 Ubuntu 盘外 ZIP。"""
import argparse
from contextlib import contextmanager, ExitStack
import os
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import plistlib
import stat
import sys
import zipfile

# v0.1.0-pre.1 的 J-EFI.sha256 文件本身的 SHA-256。
PUBLIC = '41c63772b7eb650c0cd5d3ed7a3ef319017a5f2330794be7d545cd0c61907c26'
ORIGINAL = {
    'EFI/ubuntu/' + name for name in ('grubx64.efi', 'shimx64.efi', 'mmx64.efi', 'BOOTX64.CSV', 'grub.cfg')
} | {'EFI/BOOT/' + name for name in ('BOOTX64.EFI', 'fbx64.efi', 'mmx64.efi')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files, prefix=''):
    require(all('\r' not in key and '\n' not in key for key in files), '路径含换行符')
    return digest(''.join(f'{value}  {prefix}{key}\n' for key, value in sorted(files.items())).encode())


@contextmanager
def open_dir(path):
    require(os.name == 'posix' and os.listdir in os.supports_fd and os.open in os.supports_dir_fd,
            '需要 macOS 或 Linux 的目录句柄支持')
    require('..' not in path.parts, '请使用无上级跳转的路径')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        fd = os.open(path.anchor or '.', flags)
        stack.callback(os.close, fd)
        for component in path.parts[bool(path.anchor):]:
            fd = os.open(component, flags, dir_fd=fd)
            stack.callback(os.close, fd)
        yield fd


@contextmanager
def regular(parent, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd, 'rb') as f:
        require(stat.S_ISREG(os.fstat(fd).st_mode), '要求普通文件')
        yield f


def 挂载标识(句柄):
    if sys.platform == 'linux':
        # 同一设备上的 bind mount 也会有独立的挂载编号。
        try:
            信息 = Path(f'/proc/self/fdinfo/{句柄}').read_bytes()
        except OSError as 错误:
            raise SystemExit('无法读取 /proc/self/fdinfo，不能核实挂载边界') from 错误
        for 行 in 信息.splitlines():
            if 行.startswith(b'mnt_id:'):
                return int(行.split()[1])
        raise ValueError('无法识别 Linux 挂载编号')
    require(sys.platform == 'darwin', '只支持 macOS 和 Linux')
    return os.fstat(句柄).st_dev


def scan(root, expected=None, expected_dirs=None):
    files, dirs, config = {}, set(), None
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

    def 遍历目录(父目录句柄, 路径前缀, 读取内容):
        nonlocal config
        for name in os.listdir(父目录句柄):
            key = 路径前缀 + name
            require('\n' not in name and '\r' not in name, '路径含换行符')
            info = os.stat(name, dir_fd=父目录句柄, follow_symlinks=False)
            require(info.st_dev == 根设备, '拒绝跨设备的子项')
            if stat.S_ISDIR(info.st_mode):
                require(expected_dirs is None or key in expected_dirs, '发现清单外目录')
                require(key.count('/') < 16, '超过 J 目录深度限制')
                fd = os.open(name, flags, dir_fd=父目录句柄)
                try:
                    require(挂载标识(fd) == 根挂载, '拒绝嵌套挂载')
                    require(os.path.samestat(info, os.fstat(fd)), '目录已被替换')
                    dirs.add(key)
                    遍历目录(fd, key + '/', 读取内容)
                finally:
                    os.close(fd)
                continue
            require(stat.S_ISREG(info.st_mode), '拒绝链接和特殊文件')
            require(expected is None or key in expected, '发现清单外文件')
            if not 读取内容:
                files[key] = None
                continue
            with regular(父目录句柄, name) as f:
                require(挂载标识(f.fileno()) == 根挂载, '拒绝挂载的文件')
                require(os.path.samestat(info, os.fstat(f.fileno())), '文件已被替换')
                if key == 'OC/config.plist':
                    config = f.read(1024 * 1024 + 1)
                    require(len(config) <= 1024 * 1024, '配置大小异常')
                    files[key] = digest(config)
                else:
                    sha = hashlib.sha256()
                    for block in iter(lambda: f.read(1024 * 1024), b''):
                        sha.update(block)
                    files[key] = sha.hexdigest()

    with open_dir(root) as base:
        根设备 = os.fstat(base).st_dev
        根挂载 = 挂载标识(base)
        遍历目录(base, '', False)
        if expected is not None:
            require(files.keys() == expected.keys() and dirs == expected_dirs, '目标路径不符')
        else:
            require(len(files) == 91 and dirs == parents(files) | {'OC/Tools'}, 'J 源路径数量或目录不符')
        预检路径, expected_dirs = set(files), set(dirs)
        expected = dict.fromkeys(预检路径)
        files.clear()
        dirs.clear()
        遍历目录(base, '', True)
        require(files.keys() == 预检路径 and dirs == expected_dirs, '核对期间路径发生变化')
    return files, dirs, config


def parents(files):
    return {p.as_posix() for name in files for p in PurePosixPath(name).parents if p.parts}


def read_backup(path, expected):
    with open_dir(path.parent) as folder, regular(folder, path.name) as f:
        data = f.read(16 * 1024**2 + 1)
        require(len(data) <= 16 * 1024**2, '备份大小异常')
    require(digest(data) == expected, '盘外 ZIP 摘要不符')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        require(len(names) == len(ORIGINAL) + 1 and set(names) == ORIGINAL | {'files.json'}, '备份路径不符')
        require(sum(i.file_size for i in z.infolist()) <= 16 * 1024**2, '解压大小异常')
        files = {key: digest(z.read(key)) for key in ORIGINAL}
        require(files == json.loads(z.read('files.json')), '备份清单与内容不符')
        return files


def check_source(root, expected):
    files, dirs, raw = scan(root)
    require(manifest(files) == expected, '私有 EFI 清单不符')
    require(dirs == parents(files) | {'OC/Tools'}, 'EFI 目录不符')
    key = 'OC/config.plist'
    require(raw is not None, '缺少 J 配置')
    config = plistlib.loads(raw)
    config['PlatformInfo']['Generic'].update(MLB='', ROM=bytes(6), SystemSerialNumber='', SystemUUID='')
    public = {**files, key: digest(plistlib.dumps(config, sort_keys=True))}
    require(manifest(public, 'EFI/') == PUBLIC, '源文件与已发布 J 版本不符')
    return {'EFI/' + path: value for path, value in files.items() if path.startswith('OC/')}


def check_target(root, original, added, phase):
    expected = original.copy()
    expected_dirs = parents(original)
    if phase == 'after':
        expected.update(added)
        expected_dirs |= parents(added) | {'EFI/OC/Tools'}
    files, dirs, _ = scan(root, expected, expected_dirs)
    require(files == expected and dirs == expected_dirs, '目标路径或文件内容与所选阶段不符')
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('before', 'after'))
    parser.add_argument('source', type=Path, help='J 镜像内 EFI 目录')
    parser.add_argument('esp', type=Path, help='已只读挂载的目标 ESP 根目录')
    parser.add_argument('backup', type=Path, help='Ubuntu-ESP-20261214.zip')
    parser.add_argument('--private-manifest-sha256', required=True)
    parser.add_argument('--backup-sha256', required=True)
    args = parser.parse_args()
    original = read_backup(args.backup, args.backup_sha256)
    added = check_source(args.source, args.private_manifest_sha256)
    count = check_target(args.esp, original, added, args.phase)
    print(f'{args.phase} 文件比对通过，目标 {count}，原有 {len(original)}，J 的 OC 子树 {len(added)}')


if __name__ == '__main__':
    main()
