import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_android_app', ROOT/'tools/native/prepare_android_app.py')
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)


class AndroidDocumentsTests(unittest.TestCase):
    def test_preparation_kit_updates_sources_and_preserves_binary_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            assets = Path(directory)
            archive = assets / 'preparation-kit.zip'
            preserved = {
                'sdk/compiler.so': b'\x00native-binary\xff',
                'engine/preparation-runtime.json': b'{"files":{"kept":"manifest"}}',
                'project/tools/native/rom_setup.py': b'old base',
                'project/tools/native/android/rom_preparation.py': b'old android setup',
            }
            with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
                for name, contents in preserved.items():
                    bundle.writestr(name, contents)
            metadata = {'format': 'retuned_preparation_asset_v1',
                        'preparation_identity': 'a' * 64, 'sha256': '0' * 64,
                        'unpacked_bytes': 0}
            (assets / 'preparation-kit.json').write_text(json.dumps(metadata))

            patch.update_android_preparation_kit(assets)

            with zipfile.ZipFile(archive) as bundle:
                names = bundle.namelist()
                for name, contents in preserved.items():
                    if name.startswith('sdk/') or name.startswith('engine/'):
                        self.assertEqual(bundle.read(name), contents)
                expected_sources = {
                    'project/tools/native/rom_setup.py': ROOT / 'tools/native/rom_setup.py',
                    'project/tools/native/android/rom_preparation.py':
                        ROOT / 'tools/native/android/rom_preparation.py',
                    'project/tools/native/android/retuned_setup_entry.py':
                        ROOT / 'tools/native/android/retuned_setup_entry.py',
                }
                for name, source in expected_sources.items():
                    self.assertEqual(names.count(name), 1)
                    self.assertEqual(bundle.read(name), source.read_bytes())
                unpacked_bytes = sum(entry.file_size for entry in bundle.infolist())
            updated_metadata = json.loads((assets / 'preparation-kit.json').read_text())
            self.assertEqual(updated_metadata['preparation_identity'], 'a' * 64)
            self.assertEqual(updated_metadata['sha256'], hashlib.sha256(archive.read_bytes()).hexdigest())
            self.assertEqual(updated_metadata['unpacked_bytes'], unpacked_bytes)

    def test_activity_patch_is_repeatable(self):
        with tempfile.TemporaryDirectory() as directory:
            activity = Path(directory)/'RetunedGameActivity.java'
            activity.write_text('''class RetunedGameActivity {
    private TextureFolder retunedTextures;
    void onCreate(){
        retunedTextures=new TextureFolder(this);
    }
    void onActivityResult(int request,int result,Intent data){
        if(request==GraphicsDriver.PICK_REQUEST)return;
        if(request==TextureFolder.REQUEST)return;
    }
}''')
            patch.install_randomizer_documents(activity)
            first = activity.read_text()
            patch.install_randomizer_documents(activity)
            self.assertEqual(first, activity.read_text())
            self.assertEqual(first.count('new RandomizerDocuments(this)'), 1)
            self.assertEqual(first.count('retunedRuns.result(request,result,data)'), 1)
            self.assertLess(first.index('retunedRuns.result'), first.index('request==TextureFolder.REQUEST'))
            self.assertTrue(activity.with_name('RandomizerDocuments.java').is_file())

    def test_android_stream_limits(self):
        sdk = Path(os.environ.get('ANDROID_HOME', Path.home()/'Library/Android/sdk'))
        jar = sdk/'platforms/android-35/android.jar'
        java = Path('/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin')
        if not jar.exists() or not (java/'javac').exists():
            self.skipTest('Android SDK and JDK are not available')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            test = root/'DocumentStreamTest.java'
            test.write_text('''package org.triaevum.android;
import java.io.*;
import java.util.Arrays;
public class DocumentStreamTest {
 public static void main(String[] args) throws Exception {
  byte[] bytes="run bytes: 🎲".getBytes("UTF-8");
  if(!Arrays.equals(bytes,RandomizerDocuments.readBounded(new ByteArrayInputStream(bytes))))throw new AssertionError();
  int limit=10*1024*1024;
  if(RandomizerDocuments.readBounded(new ByteArrayInputStream(new byte[limit])).length!=limit)throw new AssertionError();
  for(int size:new int[]{0,limit+1}) {
   try{RandomizerDocuments.readBounded(new ByteArrayInputStream(new byte[size]));throw new AssertionError();}
   catch(IOException expected){}
  }
  InputStream failing=new InputStream(){public int read() throws IOException{throw new IOException("provider failed");}};
  try{RandomizerDocuments.readBounded(failing);throw new AssertionError();}catch(IOException expected){}
 }
}''')
            subprocess.run([str(java/'javac'), '-classpath', str(jar), '-d', str(root),
                            str(ROOT/'tools/native/android/RandomizerDocuments.java'), str(test)], check=True)
            subprocess.run([str(java/'java'), '-cp', os.pathsep.join([str(root), str(jar)]),
                            'org.triaevum.android.DocumentStreamTest'], check=True)


if __name__ == '__main__':
    unittest.main()
