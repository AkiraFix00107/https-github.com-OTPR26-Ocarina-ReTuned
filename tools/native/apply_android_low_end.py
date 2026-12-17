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


def apply(root):
    root = Path(root)
    patch = Path(__file__).parent / 'upstream/triaevum_android_low_end.patch'
    _apply_patch(root, patch)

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