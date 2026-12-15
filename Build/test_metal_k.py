"""离线检查 K 相对 I 的配置差异。CI 不携带本机 ROM。"""
import copy
import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import 生成图形引导 as picker
from 生成NRed单变量测试EFI import 核显, 苹果, 根目录


class MetalK(unittest.TestCase):
    def test_k_config_delta(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(picker, '运行工具') as tool:
            tool.return_value.returncode = 0
            path = Path(directory) / 'config.plist'
            for variant in ('DEBUG', 'RELEASE'):
                with self.subTest(variant=variant):
                    base = plistlib.loads((根目录 / 'Profiles' / f'{variant}.sanitized.plist').read_bytes())
                    args = base['NVRAM']['Add'][苹果]
                    args['boot-args'] = (args['boot-args'] + ' -NRedOff').strip()
                    picker.首启配置(path, variant, copy.deepcopy(base), 'I')
                    control = plistlib.loads(path.read_bytes())
                    picker.首启配置(path, variant, copy.deepcopy(base), 'K', b'fixture')
                    candidate = plistlib.loads(path.read_bytes())
                    self.assertNotIn('-NRedOff', candidate['NVRAM']['Add'][苹果]['boot-args'].split())
                    self.assertEqual(candidate['DeviceProperties']['Add'].pop(核显), {'ATY,bin_image': b'fixture'})
                    self.assertEqual(candidate, control)
                    with self.assertRaises(SystemExit):
                        picker.首启配置(path, variant, copy.deepcopy(base), 'K')

    def test_bad_rom_rejected_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            rom = Path(directory) / 'invalid.rom'
            rom.write_bytes(bytes(512))
            target = Path(directory) / 'result'
            with self.assertRaisesRegex(SystemExit, 'ROM'):
                picker.构建(target, None, 实验固件=rom)
            self.assertFalse(target.exists())
