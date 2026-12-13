"""Assemble a GPT/FAT32 disk image from USB-Root. This opens regular files only."""
import argparse
import hashlib
import tempfile
from pathlib import Path
import shutil
import struct
import uuid
import zlib

from pyfatfs.PyFat import PyFat
from pyfatfs.PyFatFS import PyFatFS

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("image", type=Path)
args = parser.parse_args()
source = args.source.resolve(strict=True)
image = args.image.resolve()
if image.suffix.lower() != ".img" or image.exists():
    raise SystemExit("Choose a new regular .img file.")
image.parent.mkdir(parents=True, exist_ok=True)
paths = sorted(p for p in source.rglob("*") if p.is_file())
total = sum(p.stat().st_size for p in paths)
if any(p.stat().st_size >= 0x100000000 for p in paths):
    raise SystemExit("A single source file exceeds FAT32; keep the full InstallAssistant.pkg outside the image.")
if not (source/"EFI/BOOT/BOOTx64.efi").is_file():
    raise SystemExit("The source directory lacks EFI/BOOT/BOOTx64.efi.")
mib = 1024 * 1024
gib = 1024 * mib
required = total + max(128 * mib, (total + 9) // 10)
volume_bytes = max(4 * gib, ((required + 64 * mib - 1) // (64 * mib)) * 64 * mib)
tmpdir = tempfile.TemporaryDirectory(prefix="oreki-fat32-", dir=image.parent)
fat_image = Path(tmpdir.name) / "partition.fat32"
sector = 512
start = 2048
volume_sectors = volume_bytes // sector
finish = start + volume_sectors - 1
physical_end = finish + 34

with fat_image.open("xb") as file:
    file.truncate(volume_sectors * sector)
formatter = PyFat()
formatter.mkfs(str(fat_image), fat_type=PyFat.FAT_TYPE_FAT32, label="OREKIOC", sector_size=sector)
formatter.close()
with PyFatFS(str(fat_image)) as fat:
    for path in paths:
        rel = path.relative_to(source).as_posix()
        fat.makedirs(str(path.relative_to(source).parent).replace("\\", "/"), recreate=True)
        with path.open("rb") as src, fat.openbin(rel, "w") as dst:
            shutil.copyfileobj(src, dst, 4 * 1024 * 1024)
    for path in paths:
        rel = path.relative_to(source).as_posix()
        with path.open("rb") as src, fat.openbin(rel, "r") as dst:
            assert hashlib.file_digest(src, "sha256").digest() == hashlib.file_digest(dst, "sha256").digest(), rel

mbr = bytearray(sector)
mbr[446:462] = struct.pack("<BBBBBBBBII", 0,0,2,0,0xEE,255,255,255,1,physical_end)
mbr[-2:] = b"\x55\xaa"
entries = bytearray(128 * 128)
esp_type = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b").bytes_le
struct.pack_into("<16s16sQQQ72s", entries, 0, esp_type, uuid.uuid4().bytes_le, start, finish, 0,
                 "OREKI OPENCORE".encode("utf-16le"))
disk_guid = uuid.uuid4().bytes_le

def header(current, other, table):
    data = bytearray(sector)
    struct.pack_into("<8sIIIIQQQQ16sQIII", data, 0, b"EFI PART", 0x10000, 92, 0, 0,
                     current, other, 34, physical_end-33, disk_guid, table, 128, 128, zlib.crc32(entries))
    struct.pack_into("<I", data, 16, zlib.crc32(data[:92]))
    return data

with image.open("xb") as target, fat_image.open("rb") as partition:
    target.write(mbr)
    target.write(header(1, physical_end, 2))
    target.write(entries)
    target.seek(start*sector)
    shutil.copyfileobj(partition, target, 8*1024*1024)
    target.seek((physical_end-32)*sector)
    target.write(entries)
    target.write(header(physical_end, 1, physical_end-32))
    assert target.tell() == (physical_end+1)*sector
tmpdir.cleanup()
print(f"GPT image contains {len(paths)} SHA-256 verified files in a {volume_bytes // mib} MiB FAT32 partition.")
