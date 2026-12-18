"""Keep Android shader fallbacks asynchronous and safe to restage."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'tools/native/apply_android_low_end.py'
spec = importlib.util.spec_from_file_location('android_low_end', MODULE)
low_end = importlib.util.module_from_spec(spec)
spec.loader.exec_module(low_end)

SCREEN_PROBE_MODULE = MODULE.parents[1] / 'frontend/apply_screen_probe.py'
screen_probe_spec = importlib.util.spec_from_file_location('screen_probe', SCREEN_PROBE_MODULE)
screen_probe = importlib.util.module_from_spec(screen_probe_spec)
screen_probe_spec.loader.exec_module(screen_probe)


class AndroidLowEndShaderTests(unittest.TestCase):
    def test_android_uses_uber_and_never_completes_specialized_shaders_inline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / 'runtime/three_ds_recomp/src/fast'
            (runtime / 'backends').mkdir(parents=True)
            header = root / 'runtime/three_ds_recomp/include/fast/backends/gfx_vulkan.h'
            header.parent.mkdir(parents=True)
            header.write_text(
                '        bool ResolveVertex = false;\n'
                '        bool Nri = false;\n'
                '        std::vector<uint32_t> VertexSpirv;\n'
                '        std::vector<uint32_t> NriFragmentSpirv;\n'
                '        std::vector<uint32_t> NriVertexSpirv;\n')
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
                '            preparation->Nri = mNriPicaPipelineBridge.Available();\n'
                '            if (preparation->Nri)\n'
                '                preparation->FragmentSource = std::string(effectiveDraw.FragmentShaderSource);\n'
                '            if (preparation->ResolveVertex || preparation->Nri) {\n'
                '                        NativePicaPipelineAcquisition::Libraries);\n'
                '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id)) {\n'
                '        if (selectedPipeline == nullptr) {\n'
                '            const auto completionStart = std::chrono::steady_clock::now();\n'
                '            AdoptNativePicaProgram(shaderIt->second, true);\n'
                '            selectedPipeline = &GetOrCreateNativePicaPipeline(\n'
                '                effectiveDraw, shaderIt->second, shaderVariant.Reactive,\n'
                '                shaderVariant.Domain, shaderVariant.RequestedFeatures,\n'
                '                shaderVariant.AppliedFeatures);\n'
                '            if (mPreparationQueue) {\n'
                '                ++mNativePicaPreparationCounters.CompletedDraws;\n'
                '                const double milliseconds = std::chrono::duration<double, std::milli>(\n'
                '                    std::chrono::steady_clock::now() - completionStart).count();\n'
                '                mNativePicaPreparationCounters.CompleteMilliseconds += milliseconds;\n'
                '                mNativePicaPreparationCounters.MaximumCompleteMilliseconds =\n'
                '                    std::max(mNativePicaPreparationCounters.MaximumCompleteMilliseconds, milliseconds);\n'
                '            }\n'
                '        } else if (selectedProgram == &shaderIt->second) {\n')
            pipelines = runtime / 'backends/gfx_vulkan_pica_pipelines.cpp'
            pipelines.write_text(
                '    const auto fragment = ResolveNativePicaShaderSpirv(draw.FragmentShaderSource,\n'
                '        Oot3d::PicaAotShaderStage::Fragment, false, "native_pica_fallback.frag");\n'
                '    } catch (const std::exception& exception) {\n'
                '        preparation.CompileError = exception.what();\n'
                '        preparation.ResolveVertex = false;\n'
                '        preparation.Nri = false;\n'
                '        preparation.VertexSource = "!";\n'
                '        return;\n'
                '    }\n'
                '    if (!preparation.Nri) return;\n'
                '    if (preparation->ResolveVertex) shader.NriVertexSpirv = std::move(preparation->VertexSpirv);\n'
                '    if (!preparation->Nri) return true;\n')
            display = runtime / 'backends/gfx_vulkan_pica_display.cpp'
            display.write_text(
                '        const auto presentation = FitNativePicaPresentation(\n'
                '            mSwapchainExtent.width, mSwapchainExtent.height,\n'
                '            static_cast<float>(display.Height),\n'
                '            static_cast<float>(display.Width));\n')

            low_end._apply_low_end_shader_fallback(root)
            first_lifecycle = lifecycle.read_text()
            first_draw = draw.read_text()
            first_header = header.read_text()
            first_pipelines = pipelines.read_text()
            low_end._apply_low_end_shader_fallback(root)

            self.assertEqual(lifecycle.read_text(), first_lifecycle)
            self.assertEqual(draw.read_text(), first_draw)
            self.assertEqual(header.read_text(), first_header)
            self.assertEqual(pipelines.read_text(), first_pipelines)
            self.assertEqual(
                display.read_text(),
                '        const auto presentation = FitNativePicaPresentation(\n'
                '            mSwapchainExtent.width, mSwapchainExtent.height,\n'
                '#if defined(__ANDROID__)\n'
                '            static_cast<float>(display.Width),\n'
                '            static_cast<float>(display.Height));\n'
                '#else\n'
                '            static_cast<float>(display.Height),\n'
                '            static_cast<float>(display.Width));\n'
                '#endif\n')
            screen_probe.apply_scanout_probe(display)
            first_display = display.read_text()
            screen_probe.apply_scanout_probe(display)
            self.assertEqual(display.read_text(), first_display)
            self.assertIn('#if defined(__ANDROID__)\n    mNativePicaPreparationMode = NativePicaPreparationMode::Uber;', first_lifecycle)
            self.assertIn('backgroundAcquisition', first_draw)
            self.assertIn('preparation->ResolveVulkanFragment = true;', first_draw)
            self.assertIn('|| preparation->ResolveVulkanFragment', first_draw)
            self.assertIn('AdoptNativePicaProgram(shaderIt->second, false)', first_draw)
            self.assertNotIn(
                'if (mNativePicaPreparationMode == NativePicaPreparationMode::Uber)\n'
                '                return true;',
                first_draw)
            self.assertIn('std::vector<uint32_t> VulkanFragmentSpirv;', first_header)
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
                '#if defined(__ANDROID__)\n'
                '    const auto fragment = shader.VulkanFragmentSpirv.empty()\n',
                first_pipelines)
            self.assertIn(
                '#else\n'
                '    const auto fragment = ResolveNativePicaShaderSpirv(draw.FragmentShaderSource,',
                first_pipelines)
            self.assertIn(
                'shader.VulkanFragmentSpirv = std::move(preparation->VulkanFragmentSpirv);',
                first_pipelines)
            self.assertIn('static_cast<float>(display.Width)', first_display)
            self.assertIn('static_cast<float>(display.Height)', first_display)
            self.assertIn('RetunedFrontend::ScreenProbeEnabled()', first_display)


if __name__ == '__main__':
    unittest.main()
