"""用脱敏基线验证 N 与 M 的差异边界。"""
import copy
import os
import plistlib
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import 生成图形引导 as picker
from 生成NRed单变量测试EFI import 苹果, 根目录


class MiniN(unittest.TestCase):
    def test_n_only_changes_model_and_identity(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(picker, '运行工具') as tool:
            tool.return_value.returncode = 0
            tool.return_value.stdout = 'X' * 12 + ' | ' + 'Y' * 17
            ident = picker.生成迷你身份()
            self.assertEqual(tool.call_args.args[1:], ('macserial', '-m', 'Macmini8,1', '-n', '1'))
            self.assertEqual(ident['SystemProductName'], 'Macmini8,1')
            self.assertEqual(len(ident['ROM']), 6)
            path = Path(tmp) / 'config.plist'
            for variant in ('DEBUG', 'RELEASE'):
                with self.subTest(variant=variant):
                    base = plistlib.loads((根目录 / 'Profiles' / f'{variant}.sanitized.plist').read_bytes())
                    args = base['NVRAM']['Add'][苹果]
                    args['boot-args'] = (args['boot-args'] + ' -NRedOff').strip()
                    picker.首启配置(path, variant, copy.deepcopy(base), 'M', b'fixture')
                    expected = plistlib.loads(path.read_bytes())
                    expected['PlatformInfo']['Generic'].update(ident)
                    picker.首启配置(path, variant, copy.deepcopy(base), 'N', b'fixture', 迷你身份=ident)
                    actual = plistlib.loads(path.read_bytes())
                    self.assertEqual(plistlib.dumps(actual, fmt=plistlib.FMT_BINARY, sort_keys=True),
                                     plistlib.dumps(expected, fmt=plistlib.FMT_BINARY, sort_keys=True))
                    for bad in [None, dict(ident, SystemProductName='iMacPro1,1'), dict(ident, MLB='')]:
                        with self.assertRaises(SystemExit):
                            picker.首启配置(path, variant, copy.deepcopy(base), 'N', b'fixture', 迷你身份=bad)
                    base['PlatformInfo']['Generic']['ROM'] = ident['ROM']
                    with self.assertRaises(SystemExit):
                        picker.首启配置(path, variant, base, 'N', b'fixture', 迷你身份=ident)

    def test_rejects_invalid_pair_without_echoing_identifiers(self):
        with patch.object(picker, '运行工具') as tool:
            tool.return_value.returncode = 0
            tool.return_value.stdout = 'sensitive | invalid'
            with self.assertRaises(SystemExit) as result:
                picker.生成迷你身份()
            self.assertNotIn('sensitive', str(result.exception))

    def test_O版仅向N版追加DP延时(self):
        with tempfile.TemporaryDirectory() as 临时目录, patch.object(picker, '运行工具') as 模拟工具:
            模拟工具.return_value.returncode = 0
            身份 = dict(SystemProductName='Macmini8,1', MLB='Y' * 17, ROM=b'123456',
                        SystemSerialNumber='X' * 12, SystemUUID='11111111-2222-3333-4444-555555555555')
            N路径 = Path(临时目录) / 'N.plist'
            for 变体 in ('DEBUG', 'RELEASE'):
                with self.subTest(变体=变体):
                    基线 = plistlib.loads((根目录 / 'Profiles' / f'{变体}.sanitized.plist').read_bytes())
                    参数 = 基线['NVRAM']['Add'][picker.苹果]
                    参数['boot-args'] = (参数['boot-args'] + ' -NRedOff').strip()
                    picker.首启配置(N路径, 变体, copy.deepcopy(基线), 'N', b'fixture', 迷你身份=身份)
                    N配置 = plistlib.loads(N路径.read_bytes())
                    O配置 = picker.O配置(N配置, b'fixture')
                    N参数 = N配置['NVRAM']['Add'][picker.苹果]['boot-args']
                    O参数 = O配置['NVRAM']['Add'][picker.苹果]['boot-args']
                    分隔符 = ' ' if N参数 and not N参数[-1].isspace() else ''
                    self.assertEqual(O参数, N参数 + 分隔符 + '-NRedDPDelay')
                    O配置['NVRAM']['Add'][picker.苹果]['boot-args'] = N参数
                    self.assertTrue(picker.配置值完全相同(O配置, N配置))
                    self.assertEqual(picker.读取迷你身份(N路径), 身份)
                    with self.assertRaises(SystemExit):
                        picker.O配置(N配置, b'other!')
                    with self.assertRaises(SystemExit):
                        picker.O配置(picker.O配置(N配置, b'fixture'), b'fixture')
            带空白 = copy.deepcopy(N配置)
            带空白['NVRAM']['Add'][picker.苹果]['boot-args'] = '  -v keepsyms=1 debug=0x100 '
            self.assertEqual(
                picker.O配置(带空白, b'fixture')['NVRAM']['Add'][picker.苹果]['boot-args'],
                '  -v keepsyms=1 debug=0x100 -NRedDPDelay')

    def test_O版文件树仅允许两份图形配置变化(self):
        with tempfile.TemporaryDirectory() as 临时目录, patch.object(picker, '运行工具') as 模拟工具:
            模拟工具.return_value.returncode = 0
            根 = Path(临时目录) / 'N'
            候选 = Path(临时目录) / 'O'
            身份 = dict(SystemProductName='Macmini8,1', MLB='Y' * 17, ROM=b'123456',
                        SystemSerialNumber='X' * 12, SystemUUID='11111111-2222-3333-4444-555555555555')
            for 变体 in ('DEBUG', 'RELEASE'):
                基线 = plistlib.loads((根目录 / 'Profiles' / f'{变体}.sanitized.plist').read_bytes())
                参数 = 基线['NVRAM']['Add'][picker.苹果]
                参数['boot-args'] = (参数['boot-args'] + ' -NRedOff').strip()
                GoldenGate配置 = 根 / 变体 / 'GoldenGate/EFI/OC/config.plist'
                GoldenGate配置.parent.mkdir(parents=True)
                picker.首启配置(GoldenGate配置, 变体, 基线, 'N', b'fixture', 迷你身份=身份)
                最小配置 = plistlib.loads(GoldenGate配置.read_bytes())
                for 区, 列表 in (('ACPI', ()), ('UEFI', ('Drivers',)), ('Kernel', ('Add',)), ('Misc', ('Tools',))):
                    if 列表:
                        最小配置[区][列表[0]] = []
                    else:
                        最小配置[区]['Add'] = []
                最小配置['ACPI']['Add'] = [dict(Path='Disabled.aml', Enabled=False)]
                GoldenGate配置.write_bytes(plistlib.dumps(最小配置, sort_keys=False))
                for 模式 in ('GoldenGate', 'Text'):
                    EFI目录 = 根 / 变体 / 模式 / 'EFI'
                    for 文件 in ('BOOT/BOOTx64.efi', 'OC/OpenCore.efi'):
                        文件路径 = EFI目录 / 文件
                        文件路径.parent.mkdir(parents=True, exist_ok=True)
                        文件路径.write_bytes(b'fixture')
                    (EFI目录 / 'OC/Resources').mkdir(parents=True)
                for 文件 in (
                        'Image/Acidanthera/GoldenGate/Cursor.icns', 'Font/Font_1x.bin',
                        'Font/Font_2x.bin', 'Label/EFIBoot.lbl'):
                    资源文件路径 = 根 / 变体 / 'GoldenGate/EFI/OC/Resources' / 文件
                    资源文件路径.parent.mkdir(parents=True, exist_ok=True)
                    资源文件路径.write_bytes(b'fixture')
                (根 / 变体 / 'GoldenGate/EFI/ubuntu').mkdir(parents=True)
                (根 / 变体 / 'GoldenGate/EFI/ubuntu/.contentDetails').write_bytes(b'Ubuntu')
                Text配置 = 根 / 变体 / 'Text/EFI/OC/config.plist'
                Text配置.write_bytes(plistlib.dumps(最小配置, sort_keys=False))
                GoldenGate配置.chmod(0o444)
            载荷 = 根 / 'DEBUG/GoldenGate/EFI/OC/Resources/fixture.bin'
            载荷.write_bytes(b'identical payload')
            picker.核对O基准(根, b'fixture')
            picker.复制私有树(根, 候选)
            if os.name != 'nt':
                self.assertEqual(stat.S_IMODE(候选.stat().st_mode), 0o700)
            for 变体 in ('DEBUG', 'RELEASE'):
                路径 = 候选 / 变体 / 'GoldenGate/EFI/OC/config.plist'
                配置 = picker.O配置(plistlib.loads(路径.read_bytes()), b'fixture')
                picker.写入O配置(路径, plistlib.dumps(配置, sort_keys=False))
                if os.name != 'nt':
                    self.assertEqual(stat.S_IMODE(路径.stat().st_mode), 0o444)
            picker.核对O目录(根, 候选, b'fixture')
            载荷.write_bytes(b'changed payload')
            with self.assertRaises(SystemExit):
                picker.核对O目录(根, 候选, b'fixture')
            with self.assertRaises(SystemExit):
                picker.构建O(根 / 'O', ['ignored', str(根)])

    def test_O版拒绝缺失或无效迷你身份(self):
        with tempfile.TemporaryDirectory() as 临时目录, patch.object(picker, '运行工具'):
            配置路径 = Path(临时目录) / 'config.plist'
            身份 = dict(SystemProductName='Macmini8,1', MLB='Y' * 17, ROM=b'123456',
                        SystemSerialNumber='X' * 12, SystemUUID='11111111-2222-3333-4444-555555555555')
            基线 = plistlib.loads((根目录 / 'Profiles' / 'RELEASE.sanitized.plist').read_bytes())
            for 键, 错误值 in (
                    ('SystemProductName', 'iMacPro1,1'),
                    ('SystemSerialNumber', 'X' * 11),
                    ('MLB', 'Y' * 16),
                    ('ROM', b'12345'),
                    ('SystemUUID', 'not-a-uuid')):
                with self.subTest(键=键):
                    配置 = copy.deepcopy(基线)
                    配置['PlatformInfo']['Generic'].update(身份, **{键: 错误值})
                    配置路径.write_bytes(plistlib.dumps(配置))
                    with self.assertRaises(SystemExit):
                        picker.读取迷你身份(配置路径)
            with self.assertRaises(SystemExit):
                picker.读取迷你身份(Path(临时目录) / 'missing.plist')

    def test_O版拒绝Windows目录联接(self):
        class 模拟联接:
            def is_symlink(self):
                return False

            def is_junction(self):
                return True

        self.assertTrue(picker.是链接(模拟联接()))
