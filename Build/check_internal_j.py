"""只读比对 J 源 EFI、共享 ESP 目录和这台机器的 Ubuntu 盘外 ZIP。"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import plistlib
import stat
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
    return digest(''.join(f'{value}  {prefix}{key}\n' for key, value in sorted(files.items())).encode())


def scan(root):
    files, dirs = {}, set()
    pending = [root]
    while pending:
        path = pending.pop()
        name = path.relative_to(root).as_posix()
        info = path.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) &
                stat.FILE_ATTRIBUTE_REPARSE_POINT, '拒绝链接或重解析点')
        if stat.S_ISDIR(info.st_mode):
            if path != root:
                dirs.add(name)
            pending.extend(path.iterdir())
        else:
            require(path != root and stat.S_ISREG(info.st_mode), '要求普通目录和文件')
            with path.open('rb') as f:
                files[name] = hashlib.file_digest(f, 'sha256').hexdigest()
    return files, dirs


def parents(files):
    return {p.as_posix() for name in files for p in PurePosixPath(name).parents if p.parts}


def read_backup(path, expected):
    require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size <= 16 * 1024**2, '备份类型或大小异常')
    data = path.read_bytes()
    require(digest(data) == expected, '盘外 ZIP 摘要不符')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        require(len(names) == len(ORIGINAL) + 1 and set(names) == ORIGINAL | {'files.json'}, '备份路径不符')
        require(sum(i.file_size for i in z.infolist()) <= 16 * 1024**2, '解压大小异常')
        files = {key: digest(z.read(key)) for key in ORIGINAL}
        require(files == json.loads(z.read('files.json')), '备份清单与内容不符')
        return files


def check_source(root, expected):
    files, dirs = scan(root)
    require(manifest(files) == expected, '私有 EFI 清单不符')
    require(dirs == parents(files) | {'OC/Tools'}, 'EFI 目录不符')
    key = 'OC/config.plist'
    raw = (root / key).read_bytes()
    require(digest(raw) == files[key], '核对期间配置变化')
    config = plistlib.loads(raw)
    config['PlatformInfo']['Generic'].update(MLB='', ROM=bytes(6), SystemSerialNumber='', SystemUUID='')
    public = {**files, key: digest(plistlib.dumps(config, sort_keys=True))}
    require(manifest(public, 'EFI/') == PUBLIC, '源文件与已发布 J 版本不符')
    return {'EFI/' + path: value for path, value in files.items() if path.startswith('OC/')}


def check_target(root, original, added, phase):
    files, dirs = scan(root)
    expected = original.copy()
    expected_dirs = parents(original)
    if phase == 'after':
        expected.update(added)
        expected_dirs |= parents(added) | {'EFI/OC/Tools'}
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
