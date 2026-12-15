"""L 在 K 的硬件基线上只调整运行时映射和救援选择。"""
import copy
import plistlib
import struct
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import 生成图形引导 as picker
from 生成NRed单变量测试EFI import 苹果, 根目录


class RescueL(unittest.TestCase):
    def test_source_mismatch(self):
        part = uuid.UUID(int=1)
        entry = dict(node='/dev/nvme0n1p1', start=2048, size=2201600, uuid=str(part),
                     type='C12A7328-F81F-11D2-BA4B-00A0C93EC93B')
        layout = dict(partitiontable=dict(label='gpt', unit='sectors', sectorsize=512, partitions=[entry]))
        hd = bytes.fromhex('04012a000100000000080000000000000098210000000000') + part.bytes_le + b'\x02\x02'
        shim = b'\x04\x04\x34\x00' + '\\EFI\\UBUNTU\\SHIMX64.EFI\0'.encode('utf-16le')
        raw = bytes.fromhex('07000000010000006200') + 'ubuntu test\0'.encode('utf-16le') + hd + shim + bytes.fromhex('7fff0400')
        boot = dict(boot=dict(Boot000A=raw.hex()))
        with self.assertRaisesRegex(SystemExit, '额外参数'):
            picker.核对救援路径(layout, dict(boot=dict(Boot000A=raw.hex() + 'aa55')))
        for bad in (raw[:4] + struct.pack('<I', 0x101) + raw[8:], raw[:-1], raw[:8] + b'\x61' + raw[9:], raw.replace(shim, shim[:-4] + bytes(4))):
            with self.assertRaises(SystemExit):
                picker.核对救援路径(layout, dict(boot=dict(Boot000A=bad.hex())))
        self.assertEqual(picker.核对救援路径(layout, boot), part)
        for field, value in [('size', 2201601), ('start', 4096), ('node', '/dev/nvme0n1p2'), ('uuid', str(uuid.UUID(int=2)))]:
            changed = copy.deepcopy(layout)
            changed['partitiontable']['partitions'][0][field] = value
            with self.assertRaises(SystemExit):
                picker.核对救援路径(changed, boot)

    def test_l_delta(self):
        part = uuid.UUID(int=1)
        with tempfile.TemporaryDirectory() as tmp, patch.object(picker, '运行工具') as tool:
            tool.return_value.returncode = 0
            path = Path(tmp) / 'config.plist'
            for variant in ('DEBUG', 'RELEASE'):
                with self.subTest(variant=variant):
                    base = plistlib.loads((根目录 / 'Profiles' / f'{variant}.sanitized.plist').read_bytes())
                    args = base['NVRAM']['Add'][苹果]
                    args['boot-args'] = (args['boot-args'] + ' -NRedOff').strip()
                    base['Misc']['Boot'].update(ShowPicker=True, Timeout=0)
                    picker.首启配置(path, variant, copy.deepcopy(base), 'K', b'fixture')
                    control = plistlib.loads(path.read_bytes())
                    picker.首启配置(path, variant, copy.deepcopy(base), 'L', b'fixture', part)
                    result = plistlib.loads(path.read_bytes())
                    options = result['NVRAM']['Add'].pop(picker.引导命名空间)
                    self.assertEqual(set(options), {'OCBt0090', 'OCBtNext'})
                    self.assertEqual(options['OCBtNext'], b'\x90\x00')
                    data = options['OCBt0090']
                    self.assertEqual(struct.unpack_from('<IH', data), (1, len(data) - 20))
                    self.assertEqual(data[6:20].decode('utf-16le'), 'Ubuntu\0')
                    self.assertEqual(uuid.UUID(bytes_le=data[44:60]), part)
                    self.assertEqual(data[66:-4].decode('utf-16le').lower(), '\\efi\\ubuntu\\shimx64.efi\0')
                    self.assertEqual(data[-4:], b'\x7f\xff\x04\x00')
                    mmio = result['Booter']['MmioWhitelist']
                    addresses = {row['Address'] for row in mmio if row['Enabled']}
                    self.assertEqual(len(addresses), 12)
                    self.assertFalse(any(0xF0000000 <= addr < 0xF8000000 for addr in addresses))
                    control['Booter']['MmioWhitelist'] = mmio
                    control['Booter']['Quirks']['DevirtualiseMmio'] = True
                    control['Misc']['Boot']['Timeout'] = 5
                    self.assertEqual(result, control)
                    # M 必须恰好等于移除 L 私有选择项后的完整配置。
                    picker.首启配置(path, variant, copy.deepcopy(base), 'M', b'fixture')
                    macos = plistlib.loads(path.read_bytes())
                    self.assertEqual(macos, result)
                    self.assertNotIn(picker.引导命名空间, macos['NVRAM']['Add'])
                    for group, key, bad in [('NVRAM', 'WriteFlash', True), ('UEFI', 'Quirks', {'RequestBootVarRouting': False})]:
                        cfg = copy.deepcopy(base)
                        cfg[group][key] = bad
                        with self.assertRaises(SystemExit):
                            picker.救援配置(cfg, part)
                    with self.assertRaises(SystemExit):
                        picker.救援配置(base, uuid.UUID(int=0))
