"""Keep Android shader fallbacks asynchronous and safe to restage."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'tools/native/apply_android_low_end.py'
spec = importlib.util.spec_from_file_location('android_low_end', MODULE)
low_end = importlib.util.module_from_spec(spec)
spec.loader.exec_module(low_end)


class AndroidLowEndShaderTests(unittest.TestCase):
    def test_android_uses_uber_and_never_completes_specialized_shaders_inline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / 'runtime/three_ds_recomp/src/fast'
            (runtime / 'backends').mkdir(parents=True)
            lifecycle = runtime / 'backends/gfx_vulkan_lifecycle.cpp'
            lifecycle.write_text(
                '    if ((mNativePicaPreparationMode == NativePicaPreparationMode::Hybrid ||\n'
                '         mNativePicaPreparationMode == NativePicaPreparationMode::Uber) &&\n'
                '        (!mGraphicsPipelineLibrariesEnabled || !mNriPicaPipelineBridge.OwnedDrawsEnabled())) {\n'
                '        // No prepared parts to link: specialized programs complete instead.\n'
                '        mNativePicaPreparationMode = NativePicaPreparationMode::Complete;\n'
                '    }\n')
            draw = runtime / 'backends/gfx_vulkan_pica_draw.cpp'
            draw.write_text(
                '        const auto backgroundAcquisition = mPreparationQueue\n'
                '            ? NativePicaPipelineAcquisition::Background : NativePicaPipelineAcquisition::Blocking;\n'
                '                        NativePicaPipelineAcquisition::Libraries);\n'
                '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id)) {\n'
                '        if (selectedPipeline == nullptr) {\n'
                '            const auto completionStart = std::chrono::steady_clock::now();\n'
                '            AdoptNativePicaProgram(shaderIt->second, true);\n')

            low_end._apply_low_end_shader_fallback(root)
            first_lifecycle = lifecycle.read_text()
            first_draw = draw.read_text()
            low_end._apply_low_end_shader_fallback(root)

            self.assertEqual(lifecycle.read_text(), first_lifecycle)
            self.assertEqual(draw.read_text(), first_draw)
            self.assertIn('#if defined(__ANDROID__)\n    mNativePicaPreparationMode = NativePicaPreparationMode::Uber;', first_lifecycle)
            self.assertIn('backgroundAcquisition', first_draw)
            self.assertIn('#if defined(__ANDROID__)\n                        backgroundAcquisition);', first_draw)
            self.assertIn(
                '#if defined(__ANDROID__)\n'
                '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id) ||\n'
                '                        uberPipeline.Vulkan != VK_NULL_HANDLE) {\n'
                '#else\n'
                '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id)) {\n'
                '#endif\n',
                first_draw)
            self.assertIn(
                'if (mNativePicaPreparationMode == NativePicaPreparationMode::Uber)\n'
                '                return true;',
                first_draw)
            self.assertNotIn('return false;', first_draw)


if __name__ == '__main__':
    unittest.main()
