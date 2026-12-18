#!/usr/bin/env python3
"""Inject the official Capstone Python package into a built Chaquopy APK."""
import argparse
import binascii
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import tempfile
import zipfile

APP_ASSET = 'assets/chaquopy/app.imy'
REQUIRED_MODULES = {
    'capstone/__init__.pyc',
    'capstone/arm.pyc',
    'capstone/arm_const.pyc',
    'capstone/arm64.pyc',
    'capstone/arm64_const.pyc',
}
EOCD = struct.Struct('<4s4H2LH')
CENTRAL = struct.Struct('<4s6H3L5H2L')


def capstone_package(official_apk):
    with zipfile.ZipFile(official_apk) as apk:
        if apk.namelist().count('assets/chaquopy/build.json') != 1:
            raise ValueError('Official APK has no unique Chaquopy build manifest.')
        if apk.namelist().count(APP_ASSET) != 1:
            raise ValueError('Official APK has no unique Chaquopy app archive.')
        build = json.loads(apk.read('assets/chaquopy/build.json'))
        if build.get('python_version') != '3.13':
            raise ValueError('Official Capstone bytecode is not for Python 3.13.')
        with zipfile.ZipFile(io.BytesIO(apk.read(APP_ASSET))) as modules:
            names = modules.namelist()
            if not REQUIRED_MODULES <= set(names):
                raise ValueError('Official Chaquopy app archive lacks Capstone modules.')
            if len(names) != len(set(names)):
                raise ValueError('Official Chaquopy app archive has duplicate paths.')
            package = {}
            for entry in modules.infolist():
                name = entry.filename
                if not name.startswith('capstone/'):
                    continue
                path = PurePosixPath(name)
                if (path.is_absolute() or '..' in path.parts or '\\' in name or
                        entry.flag_bits & 1 or stat.S_ISLNK(entry.external_attr >> 16)):
                    raise ValueError('Unsafe path in official Capstone package.')
                if entry.is_dir():
                    continue
                data = modules.read(entry)
                if name.endswith('.pyc') and data[:4] != importlib.util.MAGIC_NUMBER:
                    raise ValueError('Official Capstone bytecode does not match Python 3.13.')
                package[name] = data
    if not REQUIRED_MODULES <= package.keys():
        raise ValueError('Official Capstone package is incomplete.')
    return package


def replace_capstone_app_archive(current, package):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(current)) as source, zipfile.ZipFile(
            output, 'w', compression=zipfile.ZIP_DEFLATED) as target:
        for entry in source.infolist():
            if entry.filename.startswith('capstone/'):
                continue
            target.writestr(entry, source.read(entry))
        for name, data in sorted(package.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            target.writestr(info, data)
    return output.getvalue()


def _central_directory(stream, file_size):
    tail_size = min(file_size, 65557)
    stream.seek(file_size - tail_size)
    tail = stream.read(tail_size)
    position = tail.rfind(b'PK\x05\x06')
    if position < 0:
        raise ValueError('APK has no ZIP end-of-central-directory record.')
    record = tail[position:position + EOCD.size]
    if len(record) != EOCD.size:
        raise ValueError('APK has a truncated ZIP directory record.')
    _, disk, directory_disk, disk_entries, entries, size, offset, comment_size = EOCD.unpack(record)
    eocd_offset = file_size - tail_size + position
    comment = tail[position + EOCD.size:]
    if (disk or directory_disk or disk_entries != entries or entries == 0xffff or
            size == 0xffffffff or offset == 0xffffffff or
            len(comment) != comment_size or offset + size != eocd_offset):
        raise ValueError('APK has an unsupported ZIP directory layout.')
    stream.seek(offset)
    raw_directory = stream.read(size)
    if len(raw_directory) != size:
        raise ValueError('APK has a truncated ZIP central directory.')
    records = []
    cursor = 0
    matches = 0
    while cursor < len(raw_directory):
        if raw_directory[cursor:cursor + 4] != b'PK\x01\x02':
            raise ValueError('APK has an invalid ZIP central directory.')
        fields = CENTRAL.unpack_from(raw_directory, cursor)
        name_size, extra_size, entry_comment_size = fields[10:13]
        end = cursor + CENTRAL.size + name_size + extra_size + entry_comment_size
        if end > len(raw_directory):
            raise ValueError('APK has a truncated ZIP central directory entry.')
        entry = raw_directory[cursor:end]
        name_bytes = raw_directory[cursor + CENTRAL.size:cursor + CENTRAL.size + name_size]
        name = name_bytes.decode('utf-8' if fields[3] & 0x800 else 'cp437')
        if name == APP_ASSET:
            matches += 1
        else:
            records.append(entry)
        cursor = end
    if cursor != len(raw_directory) or matches != 1 or len(records) + matches != entries:
        raise ValueError('APK must contain exactly one Chaquopy app archive.')
    return offset, entries, comment, records


def inject(official_apk, built_apk, output_apk):
    official_apk, built_apk, output_apk = map(Path, (official_apk, built_apk, output_apk))
    if built_apk.resolve() == output_apk.resolve() or output_apk.exists():
        raise ValueError('Choose a new APK output path.')
    package = capstone_package(official_apk)
    with zipfile.ZipFile(built_apk) as apk:
        if apk.namelist().count(APP_ASSET) != 1:
            raise ValueError('Built APK has no unique Chaquopy app archive.')
        app_archive = replace_capstone_app_archive(apk.read(APP_ASSET), package)

    name = APP_ASSET.encode('ascii')
    crc = binascii.crc32(app_archive) & 0xffffffff
    length = len(app_archive)
    if length > 0xffffffff:
        raise ValueError('Updated Chaquopy app archive exceeds ZIP limits.')
    local = struct.pack('<4s5H3L2H', b'PK\x03\x04', 20, 0, zipfile.ZIP_STORED,
                        0, 33, crc, length, length, len(name), 0) + name + app_archive
    with built_apk.open('rb') as source:
        directory_offset, _, comment, records = _central_directory(source, built_apk.stat().st_size)
    new_offset = directory_offset
    if new_offset > 0xffffffff:
        raise ValueError('Built APK exceeds ZIP limits.')
    central = CENTRAL.pack(b'PK\x01\x02', (3 << 8) | 20, 20, 0, zipfile.ZIP_STORED,
        0, 33, crc, length, length, len(name), 0, 0, 0, 0,
        (stat.S_IFREG | 0o644) << 16, new_offset) + name

    output_apk.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix=output_apk.name + '.', suffix='.partial',
                dir=output_apk.parent, delete=False) as output, built_apk.open('rb') as source:
            temporary = Path(output.name)
            remaining = directory_offset
            while remaining:
                block = source.read(min(1024 * 1024, remaining))
                if not block:
                    raise ValueError('Built APK ended before its ZIP directory.')
                output.write(block)
                remaining -= len(block)
            output.write(local)
            central_offset = output.tell()
            for entry in records:
                output.write(entry)
            output.write(central)
            central_size = output.tell() - central_offset
            total_entries = len(records) + 1
            if total_entries > 0xffff or central_size > 0xffffffff or central_offset > 0xffffffff:
                raise ValueError('Updated APK exceeds ZIP directory limits.')
            output.write(EOCD.pack(b'PK\x05\x06', 0, 0, total_entries, total_entries,
                                   central_size, central_offset, len(comment)))
            output.write(comment)
        with zipfile.ZipFile(temporary) as updated:
            if updated.namelist().count(APP_ASSET) != 1:
                raise ValueError('Updated APK does not contain a unique Chaquopy app archive.')
            with zipfile.ZipFile(io.BytesIO(updated.read(APP_ASSET))) as modules:
                if not REQUIRED_MODULES <= set(modules.namelist()):
                    raise ValueError('Updated APK is missing Capstone Python modules.')
        os.replace(temporary, output_apk)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return output_apk


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--official-apk', required=True, type=Path)
    parser.add_argument('--built-apk', required=True, type=Path)
    parser.add_argument('--output-apk', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(inject(args.official_apk, args.built_apk, args.output_apk))
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        parser.exit(1, f'Capstone APK injection failed: {error}\n')
