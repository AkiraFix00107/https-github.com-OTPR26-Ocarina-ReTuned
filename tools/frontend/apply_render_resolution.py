"""Expose the platform's internal gameplay-resolution controls."""
from pathlib import Path
from apply_native_port import edit


def apply(engine):
    root = Path(engine) / 'runtime/three_ds_recomp'
    include = root / 'include/fast/oot3d'
    graphics = root / 'src/fast/oot3d'
    source = Path(__file__).parent
    (include / 'retuned_render_resolution.h').write_text((source / 'render_resolution.h').read_text())

    def add_header(path):
        marker = '#include "fast/oot3d/retuned_render_resolution.h"'
        text = path.read_text()
        if marker not in text:
            path.write_text(marker + '\n' + text)

    policy = include / 'render_resolution_policy.h'
    add_header(policy)
    text = policy.read_text()
    native_target = (
        '    RenderExtent base = guestExtent;\n'
        '    if (IsNativeTopScreenTarget(guestExtent) &&\n'
        '        outputExtent.Width != 0U && outputExtent.Height != 0U) {\n'
        '        // Stored rotated: physical X spans the output\'s height.\n'
        '        base = {outputExtent.Height * (NativeTopScreenAtPresentedDensity(outputExtent) ? 1U : 2U),\n'
        '                outputExtent.Width};\n'
        '    }\n'
        '    return ScaleRenderExtent(base, internalScale);')
    native_target_mobile = (
        '    RenderExtent base = guestExtent;\n'
        '#if defined(__ANDROID__)\n'
        '    if (IsNativeTopScreenTarget(guestExtent)) {\n'
        '        const auto native = RetunedFrontend::AndroidNativeSceneResolution(\n'
        '            internalScale, outputExtent.Width, outputExtent.Height);\n'
        '        return {native.Width, native.Height};\n'
        '    }\n'
        '#else\n'
        '    if (IsNativeTopScreenTarget(guestExtent) &&\n'
        '        outputExtent.Width != 0U && outputExtent.Height != 0U) {\n'
        '        // Stored rotated: physical X spans the output\'s height.\n'
        '        base = {outputExtent.Height * (NativeTopScreenAtPresentedDensity(outputExtent) ? 1U : 2U),\n'
        '                outputExtent.Width};\n'
        '    }\n'
        '#endif\n'
        '    return ScaleRenderExtent(base, internalScale);')
    if native_target_mobile not in text:
        if text.count(native_target) != 1:
            raise ValueError('Native Android render-target context changed: ' + str(policy))
        policy.write_text(text.replace(native_target, native_target_mobile, 1))
    def replace_scale(path, before, after, android_profile):
        text = path.read_text()
        if after in text:
            return
        if text.count(before) == 1:
            edit(path, before, after)
        elif text.count(android_profile) == 1:
            return
        else:
            raise ValueError('Render-scale policy context changed: ' + str(path))

    replace_scale(policy,
                  'std::clamp(settings.InternalResolutionScale, 0.5F, 2.0F)',
                  'RetunedFrontend::GameplayScale(settings.InternalResolutionScale)',
                  'std::clamp(settings.InternalResolutionScale, 1.0F, 5.0F)')
    validation = graphics / 'graphics_settings.cpp'
    add_header(validation)
    replace_scale(validation,
                  'std::clamp(value.InternalResolutionScale, 0.5F, 2.0F)',
                  'RetunedFrontend::GameplayScale(value.InternalResolutionScale)',
                  'std::clamp(std::round(value.InternalResolutionScale * 20.0F) / 20.0F,\n                   1.0F, 5.0F)')
    runtime = graphics / 'graphics_settings_runtime.cpp'
    add_header(runtime)
    edit(runtime, 'parsed >= 0.5F', 'parsed >= RetunedFrontend::MinimumRenderScale')
    edit(runtime, 'initial.InternalResolutionScale = defaults.InternalResolutionScale;',
         'initial.InternalResolutionScale = RetunedFrontend::DefaultGameplayScale();')
    display = graphics / 'graphics_settings_display_panel.cpp'
    add_header(display)
    text = display.read_text()
    marker = '#include "fast/oot3d/render_resolution_policy.h"'
    if marker not in text:
        text = marker + '\n' + text
    if '"Resolución de juego"' not in text:
        start = text.index('    if (!mRenderScaleEditing)')
        end_markers = (
            '    if(!RetunedFrontend::MobileSettingsPlatform())changed |= ImGui::Checkbox("VSync"',
            '    if(!RetunedFrontend::MobileSettingsPlatform())changed |= ImGui::Checkbox("Sincronización vertical (VSync)"',
            '    changed |= ImGui::Checkbox("VSync"',
            '    changed |= ImGui::Checkbox("Sincronización vertical (VSync)"',
        )
        ends = [text.find(marker, start) for marker in end_markers]
        ends = [index for index in ends if index >= 0]
        if len(ends) != 1:
            raise ValueError('Render-scale display-panel context changed: ' + str(display))
        end = ends[0]
        text = text[:start] + (source / 'render_resolution.cpp.inc').read_text() + '\n' + text[end:]
    display.write_text(text)
