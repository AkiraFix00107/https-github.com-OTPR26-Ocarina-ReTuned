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
    def test_android_uses_uber_and_completes_missing_specialized_pipeline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / 'runtime/three_ds_recomp/src/fast'
            (runtime / 'backends').mkdir(parents=True)
            header = root / 'runtime/three_ds_recomp/include/fast/backends/gfx_vulkan.h'
            header.parent.mkdir(parents=True)
            shaders = runtime / 'backends/gfx_vulkan_shaders.cpp'
            shaders.write_text(
                '        std::fprintf(stderr, "TRIAEVUM_FRAGMENT_ARTIFACT_MISS stage=%.*s source=%llu bytes=%zu\\n",\n'
                '    mCompiledShaderCache.Configure(VulkanShaderCacheDirectory(), Renderer::ShadercCompilerContract());\n'
                '    mNriInterop.Shaders().Configure(VulkanShaderCacheDirectory());\n')
            header.write_text(
                '        bool ResolveVertex = false;\n'
                '        bool Nri = false;\n'
                '        std::vector<uint32_t> VertexSpirv;\n'
                '        std::vector<uint32_t> NriFragmentSpirv;\n'
                '        std::vector<uint32_t> NriVertexSpirv;\n'
                '    std::map<NativePicaTextureKey, TextureRecord> mNativePicaTextures;\n')
            lifecycle = runtime / 'backends/gfx_vulkan_lifecycle.cpp'
            lifecycle.write_text(
                '#include "gfx_vulkan_internal.h"\n'
                'void GfxRenderingAPIVulkan::Init() {\n'
                '    if ((mNativePicaPreparationMode == NativePicaPreparationMode::Hybrid ||\n'
                '         mNativePicaPreparationMode == NativePicaPreparationMode::Uber) &&\n'
                '        (!mGraphicsPipelineLibrariesEnabled || !mNriPicaPipelineBridge.OwnedDrawsEnabled())) {\n'
                '        // No prepared parts to link: specialized programs complete instead.\n'
                '        mNativePicaPreparationMode = NativePicaPreparationMode::Complete;\n'
                '    }\n')
            textures = runtime / 'backends/gfx_vulkan_pica_textures.cpp'
            textures.write_text(
                '#include "gfx_vulkan_pica_internal.h"\n'
                '        size_t baseDecodedBytes =\n'
                '            static_cast<size_t>(texture.Width) * texture.Height * 4U;\n'
                '        VkFormat imageFormat = VK_FORMAT_R8G8B8A8_UNORM;\n'
                '        uint32_t mipLevels = 1U;\n'
                '            size_t nativeOffset = 0U;\n'
                '            for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
                '            Oot3d::GrassTextureSourceCache::Instance().ObserveDecoded(\n'
                '                baseLevelContentHash.value_or(key.ContentHash),\n'
                '                key.Width, key.Height,\n'
                '                std::span<const uint8_t>(pixels).first(baseDecodedBytes));\n'
                '        uint32_t uploadWidth = texture.Width;\n'
                '        uint32_t uploadHeight = texture.Height;\n'
                '                            .NativeRgba8 =\n'
                '                                std::span<const uint8_t>(pixels)\n'
                '                                    .first(baseDecodedBytes),\n'
                '    const auto expectedBytes = NativePicaDecodedMipChainSize(width, height, mipLevels);\n'
                '    if (!expectedBytes.has_value() || pixels.size() != *expectedBytes || pixels.empty())\n'
                '        throw std::runtime_error("native PICA texture upload size is invalid");\n'
                '    CreateNativePicaTextureStorage(texture, width, height, mipLevels, format, storageView);\n'
                '    size_t offset = 0U;\n'
                '    for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
                '        const uint32_t mipWidth = std::max(1U, width >> level);\n'
                '        const uint32_t mipHeight = std::max(1U, height >> level);\n'
                '        const size_t bytes = static_cast<size_t>(mipWidth) * mipHeight * 4U;\n'
                '    if (rowCount == 0U || rowOffset > height || rowCount > height - rowOffset ||\n'
                '        static_cast<uint64_t>(width) * rowCount * 4U != pixels.size())\n')
            upload_pass = runtime / 'oot3d/nri_pica_texture_upload_pass.cpp'
            upload_pass.parent.mkdir(parents=True)
            upload_pass.write_text(
                '    if (!Available() || desc.Image == VK_NULL_HANDLE ||\n'
                '        desc.Format == VK_FORMAT_UNDEFINED || desc.Width == 0U ||\n')
            draw = runtime / 'backends/gfx_vulkan_pica_draw.cpp'
            draw.write_text(
                '        const auto backgroundAcquisition = mPreparationQueue\n'
                '            ? NativePicaPipelineAcquisition::Background : NativePicaPipelineAcquisition::Blocking;\n'
                '            preparation->Nri = mNriPicaPipelineBridge.Available();\n'
                '            if (preparation->Nri)\n'
                '                preparation->FragmentSource = std::string(effectiveDraw.FragmentShaderSource);\n'
                '            if (preparation->ResolveVertex || preparation->Nri) {\n'
                '                if (mPreparationQueue) {\n'
                '                    preparation->Task = mPreparationQueue->Submit(\n'
                '                        [this, preparation] { PrepareNativePicaProgram(*preparation); });\n'
                '                    ++mNativePicaPreparationCounters.ProgramTasks;\n'
                '                } else {\n'
                '                    PrepareNativePicaProgram(*preparation);\n'
                '                }\n'
                '                shader.Preparation = std::move(preparation);\n'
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
                '        } else if (selectedProgram == &shaderIt->second) {\n'
                '        std::vector<Oot3d::PicaNriSourceVertexStream>\n'
                '            nriDrawSourceStreams;\n'
                '        std::vector<Oot3d::PicaNriSourceVertexAttribute>\n'
                '            nriDrawSourceAttributes;\n'
                '        nriDrawSourceStreams.reserve(draw.VertexBindings.size());\n'
                '        for (const auto& binding : draw.VertexBindings) {\n'
                '            nriDrawSourceStreams.push_back(\n'
                '                { { binding.Binding, binding.ByteStride, binding.PerInstance }, binding.Bytes });\n'
                '        }\n'
                '        nriDrawSourceAttributes.reserve(draw.VertexAttributes.size());\n'
                '        for (const auto& attribute : draw.VertexAttributes) {\n'
                '            nriDrawSourceAttributes.push_back({ attribute.Location, attribute.Binding,\n'
                '                                                static_cast<Oot3d::PicaNriVertexScalar>(attribute.Format),\n'
                '                                                attribute.ComponentCount, attribute.ByteOffset });\n'
                '        }\n'
                '        std::vector<std::pair<uint32_t, VkDeviceSize>> bindingOffsets;\n'
                '        bindingOffsets.reserve(geometry.SourceBindings.size());\n'
                '        for (const auto& binding : geometry.SourceBindings) {\n'
                '            bindingOffsets.emplace_back(binding.Binding, geometryBaseOffset + binding.Offset);\n'
                '        }\n'
                '        std::vector<Oot3d::NriPicaVertexBufferBindingDesc>\n'
                '            nriVertexBindings;\n'
                '        if (geometry.PackedValid) {\n'
                '            nriVertexBindings.reserve(geometry.PackedBindings.size());\n'
                '            for (const auto& binding : geometry.PackedBindings) {\n'
                '                nriVertexBindings.push_back({\n'
                '                    binding.Binding,\n'
                '                    geometryBaseOffset + binding.Offset,\n'
                '                    binding.Size,\n'
                '                    binding.Stride,\n'
                '                });\n'
                '            }\n'
                '        }\n'
                '        mDiagnostics.RecordNriPicaShaderContract(\n'
                '            selectedProgram->NriDescriptorContract,\n')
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
            composite = runtime / 'oot3d/scene_composite.cpp'
            composite.parent.mkdir(parents=True, exist_ok=True)
            composite.write_text('    imageStore(composite_output,pixel,color);\n')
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
            first_shaders = shaders.read_text()
            low_end._apply_low_end_shader_fallback(root)

            self.assertEqual(lifecycle.read_text(), first_lifecycle)
            self.assertEqual(draw.read_text(), first_draw)
            self.assertEqual(header.read_text(), first_header)
            self.assertEqual(pipelines.read_text(), first_pipelines)
            self.assertEqual(shaders.read_text(), first_shaders)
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
            self.assertIn(
                '#if defined(__ANDROID__)\n'
                '                    throw std::runtime_error(\n'
                '                        "Android PICA shader preparation requires a worker queue");\n'
                '#else\n',
                first_draw)
            self.assertIn('nriDrawSourceStreamStorage{}', first_draw)
            self.assertIn('nriDrawSourceAttributeStorage{}', first_draw)
            self.assertNotIn('nriDrawSourceStreams.reserve(', first_draw)
            self.assertIn('bindingOffsetStorage{}', first_draw)
            self.assertIn('nriVertexBindingStorage{}', first_draw)
            self.assertNotIn('bindingOffsets.reserve(', first_draw)
            self.assertNotIn('nriVertexBindings.reserve(', first_draw)
            self.assertNotIn('AdoptNativePicaProgram(shaderIt->second, false)', first_draw)
            self.assertNotIn('                    return true;\n', first_draw)
            self.assertNotIn(
                'if (mNativePicaPreparationMode != NativePicaPreparationMode::Uber)',
                first_draw)
            self.assertIn(
                'if (selectedPipeline == nullptr) {\n'
                '            const auto completionStart = std::chrono::steady_clock::now();\n'
                '            AdoptNativePicaProgram(shaderIt->second, true);',
                first_draw)
            self.assertIn(
                'if (selectedPipeline == nullptr || selectedProgram == nullptr || selectedDraw == nullptr)',
                first_draw)
            self.assertIn('std::vector<uint32_t> VulkanFragmentSpirv;', first_header)
            self.assertIn(
                '#if defined(__ANDROID__)\n'
                '                        NativePicaPipelineAcquisition::Blocking);\n'
                '#else\n',
                first_draw)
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
            self.assertIn('TRIAEVUM_BUILTIN_FRAGMENT_ARTIFACT_MISS', first_shaders)
            texture_source = (root / 'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_pica_textures.cpp').read_text()
            self.assertIn(
                '#if defined(__ANDROID__) && !defined(RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD)\n'
                '#define RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD 0\n'
                '#endif',
                texture_source)
            self.assertIn(
                'mRetunedEtc1Compressed = RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD != 0 &&',
                texture_source)
            self.assertIn('VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK', texture_source)
            self.assertIn('VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT', texture_source)
            self.assertIn('VK_FORMAT_FEATURE_TRANSFER_DST_BIT', texture_source)
            self.assertIn('texture.NativeFormat == 12U && mRetunedEtc1Compressed', texture_source)
            self.assertIn('retunedCompressedEtc', texture_source)
            self.assertIn('RetunedAndroidEtc1::PrepareVulkanEtc1', texture_source)
            self.assertIn('baseDecodedBytes = auxiliaryRgba8.size()', texture_source)
            self.assertIn('.NativeRgba8 = nativeRgba8', texture_source)
            etc1_header = root / 'runtime/three_ds_recomp/include/fast/backends/retuned_etc1_upload.h'
            self.assertEqual(
                etc1_header.read_text(),
                (Path(__file__).resolve().parents[1] /
                 'tools/native/etc1_vulkan_upload.h').read_text())
            self.assertIn(
                'if (desc.Format == VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK)\n'
                '        return false;',
                upload_pass.read_text())
            self.assertIn('#include <sys/resource.h>', lifecycle.read_text())
            self.assertIn('::setpriority(PRIO_PROCESS, 0, -8)', lifecycle.read_text())
            overlay = Path(__file__).resolve().parents[1] / 'tools/native/android/TouchOverlay.java'
            overlayText = overlay.read_text()
            self.assertIn('liveFps', overlayText)
            self.assertIn('fpsFrameCount++', overlayText)
            self.assertIn('FPS', overlayText)
            self.assertIn('retunedDetail*0.18', composite.read_text())
            self.assertNotIn('\n#endif\n    imageStore(composite_output,pixel,color);', composite.read_text())
            for patched_file in (header, shaders, lifecycle, draw, pipelines, display, textures, composite):
                directives = []
                patched_path = Path(patched_file)
                for line_number, line in enumerate(patched_path.read_text().splitlines(), 1):
                    directive = line.lstrip().split(maxsplit=1)[0] if line.lstrip().startswith('#') else ''
                    if directive in ('#if', '#ifdef', '#ifndef'):
                        directives.append(line_number)
                    elif directive == '#endif':
                        self.assertTrue(directives, f'unmatched #endif in {patched_path}:{line_number}')
                        directives.pop()
                self.assertFalse(directives, f'unclosed conditional in {patched_path}: {directives}')
            self.assertIn(
                'TRIAEVUM_SPIRV_CACHE_CONFIG spirv_enabled=%d pass_enabled=%d path=%s',
                first_shaders)


if __name__ == '__main__':
    unittest.main()
