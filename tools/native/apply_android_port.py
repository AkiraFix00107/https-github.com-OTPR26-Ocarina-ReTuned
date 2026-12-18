#!/usr/bin/env python3
"""Keep CTest registration rooted in the engine when Android embeds it."""
import argparse
from pathlib import Path
import subprocess
from apply_common_port import apply as apply_common
from apply_android_driver import edit
from apply_triaevum_vulkan11 import apply as apply_vulkan11
from apply_android_low_end import apply as apply_low_end
from apply_nri_lifetime import apply_vulkan11 as apply_nri_vulkan11

REVISION = '17218b0cfdb944645bb5cde5249f313dca7e53ce'


def apply_shared_sdl(root):
    runtime = root / 'ports/android/runtime/CMakeLists.txt'
    anchor = 'add_subdirectory("${root}" product)'
    edit(runtime, anchor, 'set(SDL_SHARED ON CACHE BOOL "" FORCE)\n'
         'set(SDL_STATIC OFF CACHE BOOL "" FORCE)\n' + anchor +
         '\nget_target_property(retuned_sdl_type SDL2::SDL2 TYPE)\n'
         'if(NOT retuned_sdl_type STREQUAL "SHARED_LIBRARY")\n'
         '    message(FATAL_ERROR "Android requires a shared SDL2 library for JNI")\nendif()')


def apply_android_renderer_fixes(root):
    runtime = root / 'runtime/three_ds_recomp'
    cmake = runtime / 'src/fast/CMakeLists.txt'
    anchor = 'list(FILTER Source_Files__Oot3dRenderer EXCLUDE REGEX "^oot3d/.*_binaries\\\\.cpp$")'
    exclusion = ('if(ANDROID)\n'
                 '    list(FILTER Source_Files__Oot3dRenderer EXCLUDE REGEX\n'
                 '        "^oot3d/(dlss_module_loader|mxao_pass|mxao_settings_panel)\\\\.cpp$")\n'
                 'endif()')
    value = cmake.read_text()
    if exclusion not in value:
        if value.count(anchor) != 1:
            raise ValueError('Android renderer source-list context changed')
        cmake.write_text(value.replace(anchor, anchor + '\n' + exclusion))

    def replace_once(path, before, after, description):
        source = path.read_text()
        if after in source:
            return
        if source.count(before) != 1:
            raise ValueError(f'Android DLSS {description} context changed')
        path.write_text(source.replace(before, after, 1))

    antialiasing = runtime / 'src/fast/oot3d/graphics_settings_antialiasing_panel.cpp'
    replace_once(
        antialiasing,
        '#include "fast/oot3d/dlss_module_loader.h"\n',
        '#ifndef __ANDROID__\n#include "fast/oot3d/dlss_module_loader.h"\n#endif\n',
        'panel include')
    replace_once(
        antialiasing,
        '            if (const auto* module = DlssModule(); module != nullptr && module->Attribution != nullptr)\n'
        '                ImGui::TextWrapped("%s", module->Attribution);\n',
        '#ifndef __ANDROID__\n'
        '            if (const auto* module = DlssModule(); module != nullptr && module->Attribution != nullptr)\n'
        '                ImGui::TextWrapped("%s", module->Attribution);\n'
        '#endif\n',
        'panel module call')

    requirements = runtime / 'src/fast/oot3d/nri_ngx_vulkan_requirements.cpp'
    replace_once(
        requirements,
        '#include "fast/oot3d/dlss_module_loader.h"\n',
        '#ifndef __ANDROID__\n#include "fast/oot3d/dlss_module_loader.h"\n#endif\n',
        'NGX requirements include')
    before = ('const NriNgxVulkanRequirements& GetNriNgxVulkanRequirements() {\n'
              '    static const NriNgxVulkanRequirements requirements = [] {')
    after = ('const NriNgxVulkanRequirements& GetNriNgxVulkanRequirements() {\n'
             '#ifdef __ANDROID__\n'
             '    static const NriNgxVulkanRequirements requirements{\n'
             '        false, {}, {}, "unknown", "DLSS module is not available on Android"};\n'
             '    return requirements;\n'
             '#else\n'
             '    static const NriNgxVulkanRequirements requirements = [] {')
    replace_once(requirements, before, after, 'NGX requirements branch')
    replace_once(requirements,
        '    }();\n    return requirements;\n}\n',
        '    }();\n    return requirements;\n#endif\n}\n',
        'NGX requirements end')

    adapter_policy = runtime / 'src/fast/oot3d/vulkan_adapter_policy.cpp'
    replace_once(
        adapter_policy,
        'namespace Fast::Oot3d {\n',
        'namespace Fast::Oot3d {\n\n'
        '#if defined(__ANDROID__)\n'
        'constexpr uint32_t kMinimumVulkanMinor = 1U;\n'
        'constexpr char kMinimumVulkanVersion[] = "1.1";\n'
        '#else\n'
        'constexpr uint32_t kMinimumVulkanMinor = 2U;\n'
        'constexpr char kMinimumVulkanVersion[] = "1.2";\n'
        '#endif\n',
        'Vulkan version policy')
    replace_once(
        adapter_policy,
        '           (candidate.ApiMajor > 1 ||\n'
        '            (candidate.ApiMajor == 1 && candidate.ApiMinor >= 2));\n',
        '           (candidate.ApiMajor > 1 ||\n'
        '            (candidate.ApiMajor == 1 &&\n'
        '             candidate.ApiMinor >= kMinimumVulkanMinor));\n',
        'Vulkan adapter minimum')
    replace_once(
        runtime / 'include/fast/oot3d/vulkan_adapter_policy.h',
        "    // The device's Vulkan version: the renderer needs 1.2 (render pass 2,\n"
        "    // the 1.2 features NRI relies on).\n",
        "    // The device's Vulkan version: Android needs 1.1; other hosts need 1.2.\n",
        'Vulkan adapter version documentation')
    replace_once(
        adapter_policy,
        "           \"; TriAevum needs Vulkan 1.2 or newer: update the graphics driver from the GPU maker's site\";\n",
        '           "; TriAevum needs Vulkan " + kMinimumVulkanVersion +\n'
        "           \" or newer: update the graphics driver from the GPU maker's site\";\n",
        'Vulkan version diagnostic')

    interop = runtime / 'src/fast/oot3d/nri_interop_context.cpp'
    replace_once(
        interop,
        '#include "fast/oot3d/dlss_module_loader.h"\n',
        '#ifndef __ANDROID__\n#include "fast/oot3d/dlss_module_loader.h"\n#endif\n',
        'interop include')
    replace_once(
        interop,
        "    // DLSS is the DLSS module's (triaevum/dlss_module.h), on this device.\n"
        '    const TriaevumDlssModule* DlssModule = nullptr;\n'
        '    TriaevumDlssDevice* DlssDevice = nullptr;\n'
        '    UpscalerInstances<TriaevumDlssFeature*> Dlss;\n'
        '    std::string DlssReason = "the DLSS module is unavailable";\n',
        '#ifndef __ANDROID__\n'
        '    // DLSS is the separately distributed module, when available.\n'
        '    const TriaevumDlssModule* DlssModule = nullptr;\n'
        '    TriaevumDlssDevice* DlssDevice = nullptr;\n'
        '    UpscalerInstances<TriaevumDlssFeature*> Dlss;\n'
        '#endif\n'
        '    std::string DlssReason = "the DLSS module is unavailable";\n',
        'interop state')
    replace_once(
        interop,
        '    auto DlssDestroyer() {\n'
        '        return [this](TriaevumDlssFeature* feature) {\n'
        '            if (DlssModule != nullptr) DlssModule->DestroyFeature(feature);\n'
        '        };\n'
        '    }\n',
        '#ifndef __ANDROID__\n'
        '    auto DlssDestroyer() {\n'
        '        return [this](TriaevumDlssFeature* feature) {\n'
        '            if (DlssModule != nullptr) DlssModule->DestroyFeature(feature);\n'
        '        };\n'
        '    }\n'
        '#endif\n',
        'interop feature destroyer')
    start = ('    // DLSS through the DLSS module on this device: offered on NVIDIA GPUs\n'
             '    // when the module is installed and NGX confirms DLSS Super Resolution.\n'
             '    void InitializeDlss(VkInstance instance, VkPhysicalDevice physicalDevice, VkDevice device) {')
    end = ('        DlssReason = DlssDevice != nullptr ? std::string{} : std::string(reason.data());\n'
           '    }\n')
    source = interop.read_text()
    if '#ifndef __ANDROID__\n' + start not in source:
        if start not in source or end not in source:
            raise ValueError('Android DLSS interop initializer context changed')
        body = source.split(start, 1)[1].split(end, 1)[0]
        replace_once(interop, start + body + end,
                    '#ifndef __ANDROID__\n' + start + body + end + '#endif\n',
                    'interop initializer')
    replace_once(
        interop,
        '    mImpl->InitializeDlss(instance, physicalDevice, device);\n',
        '#ifndef __ANDROID__\n'
        '    mImpl->InitializeDlss(instance, physicalDevice, device);\n'
        '#else\n'
        '    mImpl->DlssReason = "DLSS module is not available on Android";\n'
        '#endif\n',
        'interop initialization call')
    replace_once(
        interop,
        '        mImpl->Dlss.Clear(mImpl->DlssDestroyer());\n'
        '        if (mImpl->DlssDevice != nullptr)\n'
        '            mImpl->DlssModule->DestroyDevice(mImpl->DlssDevice);\n'
        '        mImpl->DlssDevice = nullptr;\n'
        '        mImpl->DlssReason = "the DLSS module is unavailable";\n',
        '#ifndef __ANDROID__\n'
        '        mImpl->Dlss.Clear(mImpl->DlssDestroyer());\n'
        '        if (mImpl->DlssDevice != nullptr)\n'
        '            mImpl->DlssModule->DestroyDevice(mImpl->DlssDevice);\n'
        '        mImpl->DlssDevice = nullptr;\n'
        '#endif\n'
        '        mImpl->DlssReason = "the DLSS module is unavailable";\n',
        'interop shutdown')
    for signature in (
        'bool NriInteropContext::DlssAvailable() const {\n',
        'bool NriInteropContext::EnsureDlssFeature(uint32_t frameIndex,\n'
        '                                          const NriDlssFeatureKey& key) {\n',
        'bool NriInteropContext::PrepareDlss(uint32_t frameIndex,\n'
        '                                    const NriDlssFeatureKey& key) {\n',
        'std::vector<NriDlssFeatureKey> NriInteropContext::DlssFeatures() const {\n',
        'uint64_t NriInteropContext::DlssFeatureGeneration() const {\n',
        'bool NriInteropContext::DispatchDlss(\n'
        '    const NriTemporalUpscaleDispatchDesc& desc) {\n',
    ):
        replace_once(
            interop,
            signature + '#ifdef ENABLE_OOT3D_NRI\n',
            signature + '#if defined(ENABLE_OOT3D_NRI) && !defined(__ANDROID__)\n',
            'interop method guard')


def apply(root):
    root = Path(root)
    if subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() != REVISION:
        raise ValueError('Unexpected native runtime revision.')
    apply_vulkan11(root)
    apply_low_end(root)
    apply_shared_sdl(root)
    apply_android_renderer_fixes(root)
    apply_common(root)
    apply_nri_vulkan11(root)
    from apply_android_clock import apply as apply_clock
    apply_clock(root)
    from apply_android_driver import apply as apply_driver
    apply_driver(root)
    window=root/'runtime/three_ds_recomp/src/fast/backends/gfx_sdl2.cpp'
    def mobile_window(before,after):
        value=window.read_text()
        if after in value:return
        if value.count(before)!=1:raise ValueError('Android window context changed')
        window.write_text(value.replace(before,after))
    mobile_window('void GfxWindowBackendSDL2::SetFullscreenImpl(bool on, bool call_callback) {',
                  'void GfxWindowBackendSDL2::SetFullscreenImpl(bool on, bool call_callback) {\n#ifdef __ANDROID__\n    on=true;\n#endif')
    legacy='#ifdef __ANDROID__\n    flags |= SDL_WINDOW_FULLSCREEN;\n#endif\n'
    window.write_text(window.read_text().replace(legacy,''))
    mobile_window('    if (mUsesVulkan) {\n#ifndef _WIN32',
                  '#ifdef __ANDROID__\n    flags |= SDL_WINDOW_FULLSCREEN;\n    startFullScreen=true;\n#endif\n    if (mUsesVulkan) {\n#ifndef _WIN32')
    frame=root/'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_frame.cpp'
    before='    const Oot3d::TitlePresentationSettingsView& settings,\n    std::string* error) {'
    after='    const Oot3d::TitlePresentationSettingsView& requestedSettings,\n    std::string* error) {\n    auto settings=requestedSettings;\n#ifdef __ANDROID__\n    settings.WindowMode=1;\n    int32_t outputX=0,outputY=0;\n    mWindowBackend->GetDimensions(&settings.Width,&settings.Height,&outputX,&outputY);\n#endif'
    value=frame.read_text()
    if after not in value:
        if value.count(before)!=1:raise ValueError('Android presentation context changed')
        frame.write_text(value.replace(before,after))
    path = root / 'CMake/oot3d/tests.cmake'
    source = path.read_text()
    if source.count('${CMAKE_CURRENT_SOURCE_DIR}') == 3:
        return
    if source.count('${CMAKE_SOURCE_DIR}') != 3:
        raise ValueError('Native test-registration context changed.')
    path.write_text(source.replace('${CMAKE_SOURCE_DIR}', '${CMAKE_CURRENT_SOURCE_DIR}'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine', type=Path)
    apply(parser.parse_args().engine)
