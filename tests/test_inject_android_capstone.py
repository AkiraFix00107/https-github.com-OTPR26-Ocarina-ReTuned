import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

MODULE = Path(__file__).resolve().parents[1] / 'tools/native/inject_android_capstone.py'
spec = importlib.util.spec_from_file_location('inject_android_capstone', MODULE)
injector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(injector)


def archive(entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as result:
        for name, data in entries.items():
            result.writestr(name, data)
    return output.getvalue()


class AndroidCapstoneInjection(unittest.TestCase):
    def test_injects_official_modules_without_changing_other_apk_entries(self):
        magic = injector.importlib.util.MAGIC_NUMBER
        official_modules = {
            name: magic + b'official-' + name.encode()
            for name in injector.REQUIRED_MODULES
        }
        official_apk = archive({
            'assets/chaquopy/build.json': json.dumps({'python_version': '3.13'}).encode(),
            injector.APP_ASSET: archive(official_modules | {'capstone/extra.pyc': magic + b'extra'}),
        })
        built_apk = archive({
            injector.APP_ASSET: archive({
                'retuned_setup_entry.pyc': b'app code',
                'capstone/__init__.pyc': magic + b'obsolete bytecode',
            }),
            'assets/retuned/preparation-kit.zip': b'preparation kit',
            'lib/arm64-v8a/libcapstone.so': b'native capstone',
        })
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            official, built, output = root / 'official.apk', root / 'built.apk', root / 'patched.apk'
            official.write_bytes(official_apk)
            built.write_bytes(built_apk)
            injector.inject(official, built, output)
            with zipfile.ZipFile(output) as apk:
                self.assertEqual(apk.namelist().count(injector.APP_ASSET), 1)
                self.assertEqual(apk.read('assets/retuned/preparation-kit.zip'), b'preparation kit')
                self.assertEqual(apk.read('lib/arm64-v8a/libcapstone.so'), b'native capstone')
                with zipfile.ZipFile(io.BytesIO(apk.read(injector.APP_ASSET))) as modules:
                    self.assertEqual(modules.read('retuned_setup_entry.pyc'), b'app code')
                    self.assertEqual(modules.read('capstone/extra.pyc'), magic + b'extra')
                    for name, data in official_modules.items():
                        self.assertEqual(modules.read(name), data)
                    self.assertEqual(modules.namelist().count('capstone/__init__.pyc'), 1)


if __name__ == '__main__':
    unittest.main()
