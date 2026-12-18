import tempfile
import unittest
from pathlib import Path
import re
import sys
from prepare_run import title_target, compile_module, prepare
from unittest.mock import Mock


class AndroidPreparationTests(unittest.TestCase):
    def test_startup_report_reads_stderr_in_report_scope(self):
        source = (Path(__file__).resolve().parents[1]
                  / 'native/android/StartupDiagnostics.java').read_text()
        report = source.split('static String report(Context c) {', 1)[1]
        report = report.split('static boolean clearNativeStderr', 1)[0]
        self.assertRegex(report, r'String nativeStderr\s*=\s*readNativeStderr\(c\);')
        self.assertIn('.append(nativeStderr)', report)

    def test_android_profile_rewrites_only_runtime_supported_options(self):
        source = (Path(__file__).resolve().parents[1]
                  / 'native/android/PreparedGameStorage.java').read_text()
        normalization = source.split('private static ArrayList<String> normalizeMediaPaths', 1)[1]
        normalization = normalization.split('private static void setPathArgument', 1)[0]
        options = set(re.findall(r'setPathArgument\(arguments,\s*"(--[a-z-]+)"', normalization))
        supported = {
            '--resource-root', '--config', '--controls-config', '--save-data',
            '--renderer-cache-directory', '--output',
        }
        self.assertEqual(options, supported)

    def test_android_context_uses_prepared_storage_environment(self):
        native_path = Path(__file__).resolve().parents[1] / 'native'
        sys.path.insert(0, str(native_path))
        try:
            from prepare_android_app import (
                patch_android_resource_mount, route_android_context_paths,
                route_android_host_data_path)
        finally:
            sys.path.remove(str(native_path))

        with tempfile.TemporaryDirectory() as directory:
            engine = Path(directory)
            context = engine / 'runtime/three_ds_recomp/src/ship/Context.cpp'
            context.parent.mkdir(parents=True)
            context.write_text(
                '#include <cstring>\n'
                'std::string Context::GetAppBundlePath() {\n'
                '#if defined(__ANDROID__)\n'
                '    const char* externaldir = SDL_AndroidGetExternalStoragePath();\n'
                '#endif\n'
                '}\n'
                'std::string Context::GetAppDirectoryPath(std::string subDir) {\n'
                '#if defined(__ANDROID__)\n'
                '    const char* externaldir = SDL_AndroidGetExternalStoragePath();\n'
                '#endif\n'
                '}\n')
            route_android_context_paths(directory)
            patched = context.read_text()
            self.assertIn('std::getenv("RETUNED_RESOURCE_DIRECTORY")', patched)
            self.assertIn('std::getenv("RETUNED_DATA_DIRECTORY")', patched)
            self.assertIn('#include <cstdlib>', patched)
            route_android_context_paths(directory)
            self.assertEqual(context.read_text(), patched)

            host = engine / 'ports/android/runtime/android_host.cpp'
            host.parent.mkdir(parents=True)
            host.write_text(
                '#include <cstdio>\n'
                '#include <filesystem>\n'
                '#include <stdexcept>\n'
                'void InitializeAndroidGameHost() {\n'
                '    const char* root = SDL_AndroidGetExternalStoragePath();\n'
                '}\n')
            route_android_host_data_path(directory)
            patched_host = host.read_text()
            self.assertIn('std::getenv("RETUNED_DATA_DIRECTORY")', patched_host)
            self.assertIn('Prepared game data directory is unavailable', patched_host)
            self.assertNotIn('SDL_AndroidGetExternalStoragePath()', patched_host)
            route_android_host_data_path(directory)
            self.assertEqual(host.read_text(), patched_host)

            archive_manager = engine / 'runtime/three_ds_recomp/src/ship/resource/archive/ArchiveManager.cpp'
            archive_manager.parent.mkdir(parents=True)
            archive_manager.write_text(
                '#include <filesystem>\n'
                'void AddArchive(const std::string& archivePath) {\n'
                '    const std::filesystem::path path = archivePath;\n'
                '    const std::string extension = path.extension().string();\n'
                '    std::shared_ptr<Archive> archive;\n'
                '    if (StringHelper::IEquals(extension, ".o2r") || StringHelper::IEquals(extension, ".zip")) {\n'
                '        archive = std::make_shared<O2rArchive>(archivePath);\n'
                '    }\n'
                '    if (!archive->IsLoaded()) {\n'
                '        SPDLOG_WARN("Attempting to add unloaded Archive at {} to Archive Manager", archive->GetPath());\n'
                '        return nullptr;\n'
                '    }\n'
                '}\n')
            demo_context = engine / 'tools/oot3d/native_demo_host/oot3d_demo_host_context.cpp'
            demo_context.parent.mkdir(parents=True)
            demo_context.write_text(
                '#include <cstdint>\n'
                'void Init(const Args& args) {\n'
                '    if (!context->InitResourceManager(resourceRoots, {}, 1, false)) {\n'
                '        throw std::runtime_error("failed to mount native demo resources");\n'
                '    }\n'
                '}\n')
            patch_android_resource_mount(directory)
            patched_archives = archive_manager.read_text()
            directory_check = patched_archives.index('std::filesystem::is_directory(path)')
            extension_check = patched_archives.index('StringHelper::IEquals(extension, ".o2r")')
            self.assertLess(directory_check, extension_check)
            self.assertIn('Native resource archive failed: path=', patched_archives)
            self.assertIn('std::strerror(archiveErrno)', patched_archives)
            patched_mount = demo_context.read_text()
            self.assertIn('args.ResourceRoot.string().c_str()', patched_mount)
            self.assertIn('statusError.message().c_str()', patched_mount)
            self.assertIn('std::strerror(mountErrno)', patched_mount)
            patch_android_resource_mount(directory)
            self.assertEqual(archive_manager.read_text(), patched_archives)
            self.assertEqual(demo_context.read_text(), patched_mount)

        storage = (Path(__file__).resolve().parents[1]
                   / 'native/android/PreparedGameStorage.java').read_text()
        self.assertIn('context.getExternalMediaDirs()', storage)
        android_app = (Path(__file__).resolve().parents[1]
                       / 'native/prepare_android_app.py').read_text()
        self.assertIn('Os.setenv("RETUNED_DATA_DIRECTORY", dataRoot, true)', android_app)
        self.assertIn('Os.setenv("RETUNED_RESOURCE_DIRECTORY", dataRoot, true)', android_app)

    def test_android_preparation_kit_update_skips_missing_assets(self):
        native_path = Path(__file__).resolve().parents[1] / 'native'
        sys.path.insert(0, str(native_path))
        try:
            from prepare_android_app import update_android_preparation_kit
        finally:
            sys.path.remove(str(native_path))

        with tempfile.TemporaryDirectory() as directory:
            assets = Path(directory) / 'assets' / 'retuned'
            assets.mkdir(parents=True)
            update_android_preparation_kit(assets)
            archive = assets / 'preparation-kit.zip'
            archive.write_bytes(b'kit')
            update_android_preparation_kit(assets)
            archive.unlink()
            (assets / 'preparation-kit.json').write_text('{}')
            update_android_preparation_kit(assets)
            self.assertEqual(list(assets.iterdir()), [assets / 'preparation-kit.json'])

    def test_retuned_entry_android_constructor_accepts_recovery_modules(self):
        android_path = Path(__file__).resolve().parents[1] / 'native/android'
        sys.path.insert(0, str(android_path))
        try:
            from rom_preparation import AndroidRomSetup
        finally:
            sys.path.remove(str(android_path))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recovered = root / 'recovered.so'
            private = root / 'private.so'
            worker = AndroidRomSetup(
                engine=root / 'engine', ips=root / 'hud.ips', elf=root / 'hud.elf',
                sdk=root / 'sdk', compiler=root / 'libretuned_clang.so',
                linker=root / 'libretuned_lld.so', runtime_library=root / 'libc++_shared.so',
                progress=lambda event: None, cancel=Mock(), profile_root=root / 'userdata',
                preparation_identity='a' * 64, recovered_module=recovered,
                private_module=private)
        self.assertEqual(worker.recovered_module, recovered)
        self.assertEqual(worker.private_module, private)

    def test_android_requires_ndk_and_uses_android_abi(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            config={'target':'android-arm64','ndk':str(root),'json_headers':str(root/'headers')}
            with self.assertRaises(ValueError):title_target(config)
            toolchain=root/'build/cmake/android.toolchain.cmake'
            toolchain.parent.mkdir(parents=True);toolchain.write_text('# fixture')
            flags,name=title_target(config)
            self.assertEqual(name,'triaevum_title_aot.so')
            self.assertIn('-DANDROID_ABI=arm64-v8a',flags)
            self.assertIn('-DANDROID_STL=c++_shared',flags)
            self.assertFalse(any('OSX' in flag for flag in flags))

    def test_device_compilation_uses_existing_backend_without_desktop_tools(self):
        setup, run = Mock(), Mock()
        setup.compile_title.return_value = Path('/private/module.so')
        result = compile_module({'target': 'android-arm64'}, Path('/work'), Path('/generated'), run, setup)
        self.assertEqual(result, Path('/private/module.so'))
        self.assertEqual([call[0] for call in setup.mock_calls],
                         ['compile_title', 'verify_title'])
        setup.compile_title.assert_called_once_with(Path('/work'), Path('/generated'))
        setup.verify_title.assert_called_once_with(result)
        run.assert_not_called()

    def test_device_integrity_failure_never_compiles(self):
        setup = Mock()
        setup.engine = Path('/engine')
        setup.preflight.side_effect = ValueError('SDK integrity')
        with self.assertRaisesRegex(ValueError, 'SDK integrity'):
            prepare({'target': 'android-arm64', 'engine': '/engine'},
                    Path('/seed.json'), android_setup=setup)
        setup.compile_title.assert_not_called()
        setup.run.assert_not_called()

    def test_invalid_device_module_is_not_returned(self):
        setup = Mock()
        setup.verify_title.side_effect = ValueError('ABI mismatch')
        with self.assertRaisesRegex(ValueError, 'ABI mismatch'):
            compile_module({'target': 'android-arm64'}, Path('/work'), Path('/generated'), Mock(), setup)

    def test_device_backend_rejects_other_platforms(self):
        setup = Mock()
        with self.assertRaises(ValueError):
            compile_module({'target': 'mac-arm64'}, Path('/work'), Path('/generated'), Mock(), setup)
        self.assertEqual(setup.mock_calls, [])

    def test_desktop_default_is_unchanged(self):
        flags,name=title_target({})
        self.assertEqual(flags,['-DCMAKE_OSX_ARCHITECTURES=arm64'])
        self.assertEqual(name,'triaevum_title_aot.dylib')
        with self.assertRaises(ValueError):title_target({'target':'unknown'})


if __name__=='__main__':unittest.main()
