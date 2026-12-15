"""用脱敏基线验证 N 与 M 的差异边界。"""
import copy
import plistlib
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
