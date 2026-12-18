"""Apply Android's low-end profile and omit the separately licensed AO module."""
from pathlib import Path
import shutil
import subprocess


def _apply_patch(root, patch):
    check = subprocess.run(
        ['git', 'apply', '--check', '--whitespace=error', str(patch)],
        cwd=root, text=True, capture_output=True)
    if check.returncode == 0:
        subprocess.run(
            ['git', 'apply', '--whitespace=error', str(patch)],
            cwd=root, check=True)
        return

    reverse = subprocess.run(
        ['git', 'apply', '--reverse', '--check', str(patch)],
        cwd=root, text=True, capture_output=True)
    if reverse.returncode != 0:
        raise ValueError('Android low-end patch context changed: ' + check.stderr.strip())


def _edit_runtime(path, before, after, description):
    source = path.read_text()
    if after in source:
        return
    if source.count(before) != 1:
        raise ValueError('Android low-end ' + description + ' context changed: ' + str(path))
    path.write_text(source.replace(before, after, 1))


def _apply_low_end_shader_fallback(root):
    runtime = root / 'runtime/three_ds_recomp/src/fast'
    vulkan_header = root / 'runtime/three_ds_recomp/include/fast/backends/gfx_vulkan.h'
    shaders = runtime / 'backends/gfx_vulkan_shaders.cpp'
    _edit_runtime(
        shaders,
        '        std::fprintf(stderr, "TRIAEVUM_FRAGMENT_ARTIFACT_MISS stage=%.*s source=%llu bytes=%zu\\n",\n',
        '        std::fprintf(stderr, "TRIAEVUM_BUILTIN_FRAGMENT_ARTIFACT_MISS stage=%.*s source=%llu bytes=%zu\\n",\n',
        'built-in shader artifact miss diagnostic')
    _edit_runtime(
        shaders,
        '    mCompiledShaderCache.Configure(VulkanShaderCacheDirectory(), Renderer::ShadercCompilerContract());\n'
        '    mNriInterop.Shaders().Configure(VulkanShaderCacheDirectory());\n',
        '    const auto cacheDirectory = VulkanShaderCacheDirectory();\n'
        '    mCompiledShaderCache.Configure(cacheDirectory, Renderer::ShadercCompilerContract());\n'
        '    mNriInterop.Shaders().Configure(cacheDirectory);\n'
        '#if defined(__ANDROID__)\n'
        '    const auto spirvCacheDirectory = cacheDirectory.empty()\n'
        '        ? std::string{} : (cacheDirectory / "spirv-v2").string();\n'
        '    std::fprintf(stderr, "TRIAEVUM_SPIRV_CACHE_CONFIG spirv_enabled=%d pass_enabled=%d path=%s\\n",\n'
        '                 mCompiledShaderCache.Enabled() ? 1 : 0,\n'
        '                 mNriInterop.Shaders().Enabled() ? 1 : 0,\n'
        '                 spirvCacheDirectory.c_str());\n'
        '#endif\n',
        'Android SPIR-V cache configuration diagnostic')
    _edit_runtime(
        vulkan_header,
        '        bool ResolveVertex = false;\n'
        '        bool Nri = false;\n',
        '        bool ResolveVertex = false;\n'
        '#if defined(__ANDROID__)\n'
        '        bool ResolveVulkanFragment = false;\n'
        '#endif\n'
        '        bool Nri = false;\n',
        'asynchronous fragment preparation state')
    _edit_runtime(
        vulkan_header,
        '        std::vector<uint32_t> VertexSpirv;\n'
        '        std::vector<uint32_t> NriFragmentSpirv;\n',
        '        std::vector<uint32_t> VertexSpirv;\n'
        '#if defined(__ANDROID__)\n'
        '        std::vector<uint32_t> VulkanFragmentSpirv;\n'
        '        std::string VulkanFragmentCompileError;\n'
        '#endif\n'
        '        std::vector<uint32_t> NriFragmentSpirv;\n',
        'asynchronous fragment result state')
    _edit_runtime(
        vulkan_header,
        '        std::vector<uint32_t> NriVertexSpirv;\n',
        '        std::vector<uint32_t> NriVertexSpirv;\n'
        '#if defined(__ANDROID__)\n'
        '        std::vector<uint32_t> VulkanFragmentSpirv;\n'
        '#endif\n',
        'specialized fragment module state')

    pipelines = runtime / 'backends/gfx_vulkan_pica_pipelines.cpp'
    _edit_runtime(
        pipelines,
        '    const auto fragment = ResolveNativePicaShaderSpirv(draw.FragmentShaderSource,\n'
        '        Oot3d::PicaAotShaderStage::Fragment, false, "native_pica_fallback.frag");\n',
        '#if defined(__ANDROID__)\n'
        '    const auto fragment = shader.VulkanFragmentSpirv.empty()\n'
        '        ? ResolveNativePicaShaderSpirv(draw.FragmentShaderSource,\n'
        '              Oot3d::PicaAotShaderStage::Fragment, false, "native_pica_fallback.frag")\n'
        '        : shader.VulkanFragmentSpirv;\n'
        '#else\n'
        '    const auto fragment = ResolveNativePicaShaderSpirv(draw.FragmentShaderSource,\n'
        '        Oot3d::PicaAotShaderStage::Fragment, false, "native_pica_fallback.frag");\n'
        '#endif\n',
        'asynchronous Vulkan fragment consumption')
    _edit_runtime(
        pipelines,
        '    } catch (const std::exception& exception) {\n'
        '        preparation.CompileError = exception.what();\n'
        '        preparation.ResolveVertex = false;\n'
        '        preparation.Nri = false;\n'
        '        preparation.VertexSource = "!";\n'
        '        return;\n'
        '    }\n'
        '    if (!preparation.Nri) return;\n',
        '    } catch (const std::exception& exception) {\n'
        '        preparation.CompileError = exception.what();\n'
        '        preparation.ResolveVertex = false;\n'
        '        preparation.Nri = false;\n'
        '        preparation.VertexSource = "!";\n'
        '        return;\n'
        '    }\n'
        '#if defined(__ANDROID__)\n'
        '    if (preparation.ResolveVulkanFragment) {\n'
        '        try {\n'
        '            preparation.VulkanFragmentSpirv = ResolveNativePicaShaderSpirv(\n'
        '                preparation.FragmentSource, Oot3d::PicaAotShaderStage::Fragment,\n'
        '                false, (preparation.Stem + "_fallback.frag").c_str());\n'
        '        } catch (const std::exception& exception) {\n'
        '            preparation.VulkanFragmentCompileError = exception.what();\n'
        '            return;\n'
        '        }\n'
        '    }\n'
        '#endif\n'
        '    if (!preparation.Nri) return;\n',
        'asynchronous Vulkan fragment compilation')
    _edit_runtime(
        pipelines,
        '    if (preparation->ResolveVertex) shader.NriVertexSpirv = std::move(preparation->VertexSpirv);\n'
        '    if (!preparation->Nri) return true;\n',
        '    if (preparation->ResolveVertex) shader.NriVertexSpirv = std::move(preparation->VertexSpirv);\n'
        '#if defined(__ANDROID__)\n'
        '    if (!preparation->VulkanFragmentCompileError.empty())\n'
        '        throw std::runtime_error(preparation->VulkanFragmentCompileError);\n'
        '    shader.VulkanFragmentSpirv = std::move(preparation->VulkanFragmentSpirv);\n'
        '#endif\n'
        '    if (!preparation->Nri) return true;\n',
        'asynchronous Vulkan fragment adoption')

    lifecycle = runtime / 'backends/gfx_vulkan_lifecycle.cpp'
    lifecycle_text = lifecycle.read_text()
    if '#include <sys/resource.h>' not in lifecycle_text:
        lifecycle.write_text('#include <sys/resource.h>\n' + lifecycle_text)
    _edit_runtime(
        lifecycle,
        '    if ((mNativePicaPreparationMode == NativePicaPreparationMode::Hybrid ||\n'
        '         mNativePicaPreparationMode == NativePicaPreparationMode::Uber) &&\n'
        '        (!mGraphicsPipelineLibrariesEnabled || !mNriPicaPipelineBridge.OwnedDrawsEnabled())) {\n'
        '        // No prepared parts to link: specialized programs complete instead.\n'
        '        mNativePicaPreparationMode = NativePicaPreparationMode::Complete;\n'
        '    }\n',
        '#if defined(__ANDROID__)\n'
        '    mNativePicaPreparationMode = NativePicaPreparationMode::Uber;\n'
        '#else\n'
        '    if ((mNativePicaPreparationMode == NativePicaPreparationMode::Hybrid ||\n'
        '         mNativePicaPreparationMode == NativePicaPreparationMode::Uber) &&\n'
        '        (!mGraphicsPipelineLibrariesEnabled || !mNriPicaPipelineBridge.OwnedDrawsEnabled())) {\n'
        '        // No prepared parts to link: specialized programs complete instead.\n'
        '        mNativePicaPreparationMode = NativePicaPreparationMode::Complete;\n'
        '    }\n'
        '#endif\n',
        'shader fallback mode')

    _edit_runtime(
        lifecycle,
        'void GfxRenderingAPIVulkan::Init() {\n',
        'void GfxRenderingAPIVulkan::Init() {\n'
        '#if defined(__ANDROID__)\n'
        '    ::setpriority(PRIO_PROCESS, 0, -8);\n'
        '#endif\n',
        'Android render thread priority')

    vulkan_header = root / 'runtime/three_ds_recomp/include/fast/backends/gfx_vulkan.h'
    _edit_runtime(
        vulkan_header,
        '    std::map<NativePicaTextureKey, TextureRecord> mNativePicaTextures;\n',
        '    bool mRetunedEtc1Compressed = false;\n'
        '    bool mRetunedEtc1FormatQueried = false;\n'
        '    std::map<NativePicaTextureKey, TextureRecord> mNativePicaTextures;\n',
        'Android ETC1 texture format state')

    textures = runtime / 'backends/gfx_vulkan_pica_textures.cpp'
    etc1_header = root / 'runtime/three_ds_recomp/include/fast/backends/retuned_etc1_upload.h'
    etc1_header.parent.mkdir(parents=True, exist_ok=True)
    etc1_header.write_text(
        (Path(__file__).with_name('etc1_vulkan_upload.h')).read_text())
    _edit_runtime(
        textures,
        '#include "gfx_vulkan_pica_internal.h"\n',
        '#include "gfx_vulkan_pica_internal.h"\n'
        '#if defined(__ANDROID__) && !defined(RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD)\n'
        '#define RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD 0\n'
        '#endif\n'
        '#if defined(__ANDROID__)\n'
        '#include "fast/backends/retuned_etc1_upload.h"\n'
        '#endif\n',
        'Android ETC1 upload helper include')
    _edit_runtime(
        textures,
        '        size_t baseDecodedBytes =\n'
        '            static_cast<size_t>(texture.Width) * texture.Height * 4U;\n',
        '        size_t baseDecodedBytes =\n'
        '            static_cast<size_t>(texture.Width) * texture.Height * 4U;\n'
        '        std::vector<uint8_t> auxiliaryRgba8;\n',
        'Android ETC1 auxiliary decoded texture data')
    _edit_runtime(
        textures,
        '        VkFormat imageFormat = VK_FORMAT_R8G8B8A8_UNORM;\n'
        '        uint32_t mipLevels = 1U;\n',
        '        VkFormat imageFormat = VK_FORMAT_R8G8B8A8_UNORM;\n'
        '        uint32_t mipLevels = 1U;\n'
        '#if defined(__ANDROID__)\n'
        '        if (!mRetunedEtc1FormatQueried) {\n'
        '            mRetunedEtc1FormatQueried = true;\n'
        '            VkFormatProperties formatProperties{};\n'
        '            vkGetPhysicalDeviceFormatProperties(\n'
        '                mPhysicalDevice, VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK,\n'
        '                &formatProperties);\n'
        '            mRetunedEtc1Compressed = RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD != 0 &&\n'
        '                (formatProperties.optimalTilingFeatures &\n'
        '                 (VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT |\n'
        '                  VK_FORMAT_FEATURE_TRANSFER_DST_BIT)) ==\n'
        '                (VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT |\n'
        '                 VK_FORMAT_FEATURE_TRANSFER_DST_BIT);\n'
        '            std::fprintf(stderr, "TRIAEVUM_ETC1_HW_SUPPORT compressed=%d\\n",\n'
        '                         mRetunedEtc1Compressed ? 1 : 0);\n'
        '        }\n'
        '#endif\n',
        'Android ETC1 format capability probe')

    upload_pass = runtime / 'oot3d/nri_pica_texture_upload_pass.cpp'
    _edit_runtime(
        upload_pass,
        '    if (!Available() || desc.Image == VK_NULL_HANDLE ||\n'
        '        desc.Format == VK_FORMAT_UNDEFINED || desc.Width == 0U ||\n',
        '    if (desc.Format == VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK)\n'
        '        return false;\n'
        '    if (!Available() || desc.Image == VK_NULL_HANDLE ||\n'
        '        desc.Format == VK_FORMAT_UNDEFINED || desc.Width == 0U ||\n',
        'ETC1 upload uses the block-aware Vulkan fallback')

    _edit_runtime(
        textures,
        '            size_t nativeOffset = 0U;\n'
        '            for (uint32_t level = 0U; level < mipLevels; ++level) {\n',
        '            size_t nativeOffset = 0U;\n'
        '#if defined(__ANDROID__)\n'
        '            if (texture.NativeFormat == 12U && mRetunedEtc1Compressed) {\n'
        '                imageFormat = VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK;\n'
        '                for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
        '                    const uint32_t mipWidth = std::max(1U, static_cast<uint32_t>(texture.Width) >> level);\n'
        '                    const uint32_t mipHeight = std::max(1U, static_cast<uint32_t>(texture.Height) >> level);\n'
        '                    const auto encodedBytes = NativePicaEncodedMipSize(\n'
        '                        texture.NativeFormat, mipWidth, mipHeight);\n'
        '                    if (!encodedBytes.has_value() || nativeOffset > texture.NativeBytes.size() ||\n'
        '                        *encodedBytes > texture.NativeBytes.size() - nativeOffset)\n'
        '                        throw std::runtime_error("native PICA ETC1 mip chain is truncated");\n'
        '                    const auto vulkanBlocks = RetunedAndroidEtc1::PrepareVulkanEtc1(\n'
        '                        mipWidth, mipHeight,\n'
        '                        texture.NativeBytes.subspan(nativeOffset, *encodedBytes));\n'
        '                    if (level == 0U) {\n'
        '                        baseNativeBytes = *encodedBytes;\n'
        '                        if (!Oot3d::DecodePicaTextureRgba8(\n'
        '                                texture.NativeFormat, static_cast<uint16_t>(mipWidth),\n'
        '                                static_cast<uint16_t>(mipHeight),\n'
        '                                texture.NativeBytes.subspan(nativeOffset, *encodedBytes),\n'
        '                                auxiliaryRgba8, &decodeError))\n'
        '                            throw std::runtime_error(\n'
        '                                "native PICA ETC1 auxiliary decode failed: " + decodeError);\n'
        '                        baseDecodedBytes = auxiliaryRgba8.size();\n'
        '                    }\n'
        '                    pixels.insert(pixels.end(), vulkanBlocks.begin(), vulkanBlocks.end());\n'
        '                    nativeOffset += *encodedBytes;\n'
        '                }\n'
        '            } else\n'
        '#endif\n'
        '            for (uint32_t level = 0U; level < mipLevels; ++level) {\n',
        'Android ETC1 compressed mip packing')

    _edit_runtime(
        textures,
        '    const auto expectedBytes = NativePicaDecodedMipChainSize(width, height, mipLevels);\n'
        '    if (!expectedBytes.has_value() || pixels.size() != *expectedBytes || pixels.empty())\n'
        '        throw std::runtime_error("native PICA texture upload size is invalid");\n'
        '    CreateNativePicaTextureStorage(texture, width, height, mipLevels, format, storageView);\n'
        '    size_t offset = 0U;\n'
        '    for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
        '        const uint32_t mipWidth = std::max(1U, width >> level);\n'
        '        const uint32_t mipHeight = std::max(1U, height >> level);\n'
        '        const size_t bytes = static_cast<size_t>(mipWidth) * mipHeight * 4U;\n',
        '    const bool retunedCompressedEtc = format == VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK;\n'
        '    if (width == 0U || height == 0U || mipLevels == 0U)\n'
        '        throw std::runtime_error("native PICA texture dimensions are invalid");\n'
        '    size_t expectedBytes = 0U;\n'
        '    for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
        '        const uint32_t mipWidth = std::max(1U, width >> level);\n'
        '        const uint32_t mipHeight = std::max(1U, height >> level);\n'
        '        expectedBytes += retunedCompressedEtc\n'
        '            ? static_cast<size_t>((mipWidth + 3U) / 4U) * ((mipHeight + 3U) / 4U) * 8U\n'
        '            : static_cast<size_t>(mipWidth) * mipHeight * 4U;\n'
        '    }\n'
        '    if (pixels.size() != expectedBytes || pixels.empty())\n'
        '        throw std::runtime_error("native PICA texture upload size is invalid");\n'
        '    CreateNativePicaTextureStorage(texture, width, height, mipLevels, format, storageView);\n'
        '    size_t offset = 0U;\n'
        '    for (uint32_t level = 0U; level < mipLevels; ++level) {\n'
        '        const uint32_t mipWidth = std::max(1U, width >> level);\n'
        '        const uint32_t mipHeight = std::max(1U, height >> level);\n'
        '        const size_t bytes = retunedCompressedEtc\n'
        '            ? static_cast<size_t>((mipWidth + 3U) / 4U) * ((mipHeight + 3U) / 4U) * 8U\n'
        '            : static_cast<size_t>(mipWidth) * mipHeight * 4U;\n',
        'ETC1 compressed CreateNativePicaTextureImage')

    _edit_runtime(
        textures,
        '    if (rowCount == 0U || rowOffset > height || rowCount > height - rowOffset ||\n'
        '        static_cast<uint64_t>(width) * rowCount * 4U != pixels.size())\n',
        '    const bool retunedCompressedEtc = format == VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK;\n'
        '    const uint64_t expectedBytes = retunedCompressedEtc\n'
        '        ? static_cast<uint64_t>((width + 3U) / 4U) * ((rowCount + 3U) / 4U) * 8U\n'
        '        : static_cast<uint64_t>(width) * rowCount * 4U;\n'
        '    if (width == 0U || height == 0U || rowCount == 0U ||\n'
        '        rowOffset > height || rowCount > height - rowOffset ||\n'
        '        expectedBytes != pixels.size())\n',
        'ETC1 compressed UploadNativePicaTextureRows')

    _edit_runtime(
        textures,
        '            Oot3d::GrassTextureSourceCache::Instance().ObserveDecoded(\n'
        '                baseLevelContentHash.value_or(key.ContentHash),\n'
        '                key.Width, key.Height,\n'
        '                std::span<const uint8_t>(pixels).first(baseDecodedBytes));\n',
        '            std::span<const uint8_t> decodedBasePixels =\n'
        '                std::span<const uint8_t>(pixels).first(baseDecodedBytes);\n'
        '#if defined(__ANDROID__)\n'
        '            if (texture.NativeFormat == 12U && mRetunedEtc1Compressed)\n'
        '                decodedBasePixels = auxiliaryRgba8;\n'
        '#endif\n'
        '            Oot3d::GrassTextureSourceCache::Instance().ObserveDecoded(\n'
        '                baseLevelContentHash.value_or(key.ContentHash),\n'
        '                key.Width, key.Height,\n'
        '                decodedBasePixels);\n',
        'Android compressed ETC1 decoded texture consumers')
    _edit_runtime(
        textures,
        '        uint32_t uploadWidth = texture.Width;\n'
        '        uint32_t uploadHeight = texture.Height;\n',
        '        std::span<const uint8_t> nativeRgba8 =\n'
        '            std::span<const uint8_t>(pixels).first(baseDecodedBytes);\n'
        '#if defined(__ANDROID__)\n'
        '        if (texture.NativeFormat == 12U && mRetunedEtc1Compressed)\n'
        '            nativeRgba8 = auxiliaryRgba8;\n'
        '#endif\n'
        '        uint32_t uploadWidth = texture.Width;\n'
        '        uint32_t uploadHeight = texture.Height;\n',
        'Android ETC1 decoded texture-pack view')
    _edit_runtime(
        textures,
        '                            .NativeRgba8 =\n'
        '                                std::span<const uint8_t>(pixels)\n'
        '                                    .first(baseDecodedBytes),\n',
        '                            .NativeRgba8 = nativeRgba8,\n',
        'Android compressed ETC1 texture-pack input bounds')

    composite = runtime / 'oot3d/scene_composite.cpp'
    _edit_runtime(
        composite,
        '    imageStore(composite_output,pixel,color);\n',
        '    vec3 retunedSharpRight=texture(sampler2D(scene_color,composite_sampler),\n'
        '        clamp(uv+vec2(state.inverse_size.x,0.0),vec2(0.0),vec2(1.0))).rgb;\n'
        '    vec3 retunedSharpLeft=texture(sampler2D(scene_color,composite_sampler),\n'
        '        clamp(uv-vec2(state.inverse_size.x,0.0),vec2(0.0),vec2(1.0))).rgb;\n'
        '    vec3 retunedSharpDown=texture(sampler2D(scene_color,composite_sampler),\n'
        '        clamp(uv+vec2(0.0,state.inverse_size.y),vec2(0.0),vec2(1.0))).rgb;\n'
        '    vec3 retunedSharpUp=texture(sampler2D(scene_color,composite_sampler),\n'
        '        clamp(uv-vec2(0.0,state.inverse_size.y),vec2(0.0),vec2(1.0))).rgb;\n'
        '    vec3 retunedBlur=(retunedSharpLeft+retunedSharpRight+retunedSharpUp+retunedSharpDown)*0.25;\n'
        '    vec3 retunedDetail=color.rgb-retunedBlur;\n'
        '    color.rgb=clamp(color.rgb+retunedDetail*0.18,vec3(0.0),vec3(1.0));\n'
        '    imageStore(composite_output,pixel,color);\n',
        'Android light scene sharpening')

    draw = runtime / 'backends/gfx_vulkan_pica_draw.cpp'
    _edit_runtime(
        draw,
        '            preparation->Nri = mNriPicaPipelineBridge.Available();\n'
        '            if (preparation->Nri)\n'
        '                preparation->FragmentSource = std::string(effectiveDraw.FragmentShaderSource);\n',
        '            preparation->Nri = mNriPicaPipelineBridge.Available();\n'
        '#if defined(__ANDROID__)\n'
        '            preparation->ResolveVulkanFragment = true;\n'
        '            preparation->FragmentSource = std::string(effectiveDraw.FragmentShaderSource);\n'
        '#else\n'
        '            if (preparation->Nri)\n'
        '                preparation->FragmentSource = std::string(effectiveDraw.FragmentShaderSource);\n'
        '#endif\n',
        'Android specialized fragment preparation')
    _edit_runtime(
        draw,
        '            if (preparation->ResolveVertex || preparation->Nri) {\n',
        '            if (preparation->ResolveVertex || preparation->Nri\n'
        '#if defined(__ANDROID__)\n'
        '                || preparation->ResolveVulkanFragment\n'
        '#endif\n'
        '            ) {\n',
        'Android asynchronous shader task scheduling')
    _edit_runtime(
        draw,
        '                } else {\n'
        '                    PrepareNativePicaProgram(*preparation);\n'
        '                }\n'
        '                shader.Preparation = std::move(preparation);\n',
        '                } else {\n'
        '#if defined(__ANDROID__)\n'
        '                    throw std::runtime_error(\n'
        '                        "Android PICA shader preparation requires a worker queue");\n'
        '#else\n'
        '                    PrepareNativePicaProgram(*preparation);\n'
        '#endif\n'
        '                }\n'
        '                shader.Preparation = std::move(preparation);\n',
        'Android shader compilation must stay asynchronous')
    _edit_runtime(
        draw,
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
        '        }\n',
        '        std::array<Oot3d::PicaNriSourceVertexStream, 16>\n'
        '            nriDrawSourceStreamStorage{};\n'
        '        std::array<Oot3d::PicaNriSourceVertexAttribute, 16>\n'
        '            nriDrawSourceAttributeStorage{};\n'
        '        if (draw.VertexBindings.size() > nriDrawSourceStreamStorage.size() ||\n'
        '            draw.VertexAttributes.size() > nriDrawSourceAttributeStorage.size())\n'
        '            throw std::runtime_error("native PICA vertex inputs exceed Vulkan limits");\n'
        '        for (size_t index = 0; index < draw.VertexBindings.size(); ++index) {\n'
        '            const auto& binding = draw.VertexBindings[index];\n'
        '            nriDrawSourceStreamStorage[index] =\n'
        '                { { binding.Binding, binding.ByteStride, binding.PerInstance }, binding.Bytes };\n'
        '        }\n'
        '        for (size_t index = 0; index < draw.VertexAttributes.size(); ++index) {\n'
        '            const auto& attribute = draw.VertexAttributes[index];\n'
        '            nriDrawSourceAttributeStorage[index] = {\n'
        '                attribute.Location, attribute.Binding,\n'
        '                static_cast<Oot3d::PicaNriVertexScalar>(attribute.Format),\n'
        '                attribute.ComponentCount, attribute.ByteOffset };\n'
        '        }\n'
        '        const std::span<const Oot3d::PicaNriSourceVertexStream>\n'
        '            nriDrawSourceStreams(nriDrawSourceStreamStorage.data(),\n'
        '                                 draw.VertexBindings.size());\n'
        '        const std::span<const Oot3d::PicaNriSourceVertexAttribute>\n'
        '            nriDrawSourceAttributes(nriDrawSourceAttributeStorage.data(),\n'
        '                                    draw.VertexAttributes.size());\n',
        'per-draw vertex input allocation removal')
    _edit_runtime(
        draw,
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
        '        }\n',
        '        std::array<std::pair<uint32_t, VkDeviceSize>, 16>\n'
        '            bindingOffsetStorage{};\n'
        '        std::array<Oot3d::NriPicaVertexBufferBindingDesc, 16>\n'
        '            nriVertexBindingStorage{};\n'
        '        if (geometry.SourceBindings.size() > bindingOffsetStorage.size() ||\n'
        '            (geometry.PackedValid &&\n'
        '             geometry.PackedBindings.size() > nriVertexBindingStorage.size()))\n'
        '            throw std::runtime_error("native PICA geometry exceeds Vulkan binding limits");\n'
        '        for (size_t index = 0; index < geometry.SourceBindings.size(); ++index) {\n'
        '            const auto& binding = geometry.SourceBindings[index];\n'
        '            bindingOffsetStorage[index] =\n'
        '                {binding.Binding, geometryBaseOffset + binding.Offset};\n'
        '        }\n'
        '        if (geometry.PackedValid) {\n'
        '            for (size_t index = 0; index < geometry.PackedBindings.size(); ++index) {\n'
        '                const auto& binding = geometry.PackedBindings[index];\n'
        '                nriVertexBindingStorage[index] = {\n'
        '                    binding.Binding, geometryBaseOffset + binding.Offset,\n'
        '                    binding.Size, binding.Stride};\n'
        '            }\n'
        '        }\n'
        '        const std::span<const std::pair<uint32_t, VkDeviceSize>>\n'
        '            bindingOffsets(bindingOffsetStorage.data(),\n'
        '                           geometry.SourceBindings.size());\n'
        '        const std::span<const Oot3d::NriPicaVertexBufferBindingDesc>\n'
        '            nriVertexBindings(nriVertexBindingStorage.data(),\n'
        '                geometry.PackedValid ? geometry.PackedBindings.size() : 0U);\n',
        'per-draw geometry binding allocation removal')
    _edit_runtime(
        draw,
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
        '        } else if (selectedProgram == &shaderIt->second) {\n',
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
        '        } else if (selectedProgram == &shaderIt->second) {\n',
        'specialized fallback when the uber pipeline is unavailable')
    _edit_runtime(
        draw,
        '        mDiagnostics.RecordNriPicaShaderContract(\n'
        '            selectedProgram->NriDescriptorContract,\n',
        '        if (selectedPipeline == nullptr || selectedProgram == nullptr || selectedDraw == nullptr)\n'
        '            throw std::runtime_error("native PICA draw pipeline selection failed");\n'
        '        mDiagnostics.RecordNriPicaShaderContract(\n'
        '            selectedProgram->NriDescriptorContract,\n',
        'selected native PICA draw pipeline validation')

    _edit_runtime(
        draw,
        '                        NativePicaPipelineAcquisition::Libraries);\n',
        '#if defined(__ANDROID__)\n'
        '                        NativePicaPipelineAcquisition::Blocking);\n'
        '#else\n'
        '                        NativePicaPipelineAcquisition::Libraries);\n'
        '#endif\n',
        'uber pipeline fallback')
    _edit_runtime(
        draw,
        '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id)) {\n',
        '#if defined(__ANDROID__)\n'
        '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id) ||\n'
        '                        uberPipeline.Vulkan != VK_NULL_HANDLE) {\n'
        '#else\n'
        '                    if (mNriPicaPipelineBridge.OwnedPipelineReady(uberPipeline.Id)) {\n'
        '#endif\n',
        'native uber pipeline selection')
    _edit_runtime(
        runtime / 'backends/gfx_vulkan_pica_display.cpp',
        '        const auto presentation = FitNativePicaPresentation(\n'
        '            mSwapchainExtent.width, mSwapchainExtent.height,\n'
        '            static_cast<float>(display.Height),\n'
        '            static_cast<float>(display.Width));\n',
        '        const auto presentation = FitNativePicaPresentation(\n'
        '            mSwapchainExtent.width, mSwapchainExtent.height,\n'
        '#if defined(__ANDROID__)\n'
        '            static_cast<float>(display.Width),\n'
        '            static_cast<float>(display.Height));\n'
        '#else\n'
        '            static_cast<float>(display.Height),\n'
        '            static_cast<float>(display.Width));\n'
        '#endif\n',
        'Android scanout aspect')


def apply(root):
    root = Path(root)
    patch = Path(__file__).parent / 'upstream/triaevum_android_low_end.patch'
    _apply_patch(root, patch)
    _apply_low_end_shader_fallback(root)

    runtime = root / 'runtime/three_ds_recomp'
    graphics_defaults = (runtime / 'include/fast/oot3d/graphics_settings.h').read_text()
    if ('bool LoadCustomTextures = false;' not in graphics_defaults or
            'float InternalResolutionScale = 1.0F;' not in graphics_defaults):
        raise ValueError('Android low-end graphics defaults changed unexpectedly')

    shutil.rmtree(runtime / 'src/fast/immerse', ignore_errors=True)
    for relative in (
        'include/fast/oot3d/immerse_module_loader.h',
        'include/fast/oot3d/mxao_pass.h',
        'module_interface/triaevum/immerse_module.h',
        'src/fast/oot3d/immerse_module_loader.cpp',
        'src/fast/oot3d/mxao_pass.cpp',
        'src/fast/oot3d/mxao_settings_panel.cpp',
    ):
        (runtime / relative).unlink(missing_ok=True)