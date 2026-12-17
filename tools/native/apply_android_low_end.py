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
        '                        NativePicaPipelineAcquisition::Libraries);\n',
        '#if defined(__ANDROID__)\n'
        '                        backgroundAcquisition);\n'
        '#else\n'
        '                        NativePicaPipelineAcquisition::Libraries);\n'
        '#endif\n',
        'uber pipeline fallback')
    _edit_runtime(
        draw,
        '        if (selectedPipeline == nullptr) {\n'
        '            const auto completionStart = std::chrono::steady_clock::now();\n'
        '            AdoptNativePicaProgram(shaderIt->second, true);\n',
        '        if (selectedPipeline == nullptr) {\n'
        '#if defined(__ANDROID__)\n'
        '            if (mNativePicaPreparationMode == NativePicaPreparationMode::Uber)\n'
        '                return true;\n'
        '#endif\n'
        '            const auto completionStart = std::chrono::steady_clock::now();\n'
        '            AdoptNativePicaProgram(shaderIt->second, true);\n',
        'nonblocking shader preparation')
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