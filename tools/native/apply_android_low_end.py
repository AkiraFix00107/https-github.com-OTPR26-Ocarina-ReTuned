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
        '#if defined(__ANDROID__)\n'
        '            if (mNativePicaPreparationMode == NativePicaPreparationMode::Uber) {\n'
        '                if (!AdoptNativePicaProgram(shaderIt->second, false))\n'
        '                    return true;\n'
        '                selectedPipeline = &GetOrCreateNativePicaPipeline(\n'
        '                    effectiveDraw, shaderIt->second, shaderVariant.Reactive,\n'
        '                    shaderVariant.Domain, shaderVariant.RequestedFeatures,\n'
        '                    shaderVariant.AppliedFeatures, true, false, false,\n'
        '                    backgroundAcquisition);\n'
        '                if (selectedPipeline->Vulkan == VK_NULL_HANDLE &&\n'
        '                    !mNriPicaPipelineBridge.OwnedPipelineReady(selectedPipeline->Id))\n'
        '                    return true;\n'
        '                selectedProgram = &shaderIt->second;\n'
        '                selectedDraw = &effectiveDraw;\n'
        '            }\n'
        '#endif\n'
        '            if (selectedPipeline == nullptr) {\n'
        '                const auto completionStart = std::chrono::steady_clock::now();\n'
        '                AdoptNativePicaProgram(shaderIt->second, true);\n'
        '                selectedPipeline = &GetOrCreateNativePicaPipeline(\n'
        '                    effectiveDraw, shaderIt->second, shaderVariant.Reactive,\n'
        '                    shaderVariant.Domain, shaderVariant.RequestedFeatures,\n'
        '                    shaderVariant.AppliedFeatures);\n'
        '                if (mPreparationQueue) {\n'
        '                    ++mNativePicaPreparationCounters.CompletedDraws;\n'
        '                    const double milliseconds = std::chrono::duration<double, std::milli>(\n'
        '                        std::chrono::steady_clock::now() - completionStart).count();\n'
        '                    mNativePicaPreparationCounters.CompleteMilliseconds += milliseconds;\n'
        '                    mNativePicaPreparationCounters.MaximumCompleteMilliseconds =\n'
        '                        std::max(mNativePicaPreparationCounters.MaximumCompleteMilliseconds, milliseconds);\n'
        '                }\n'
        '            }\n'
        '        } else if (selectedProgram == &shaderIt->second) {\n',
        'nonblocking specialized fallback')

    _edit_runtime(
        draw,
        '                        NativePicaPipelineAcquisition::Libraries);\n',
        '#if defined(__ANDROID__)\n'
        '                        backgroundAcquisition);\n'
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