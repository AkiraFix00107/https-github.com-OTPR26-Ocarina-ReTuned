"""Install the shared NRI object-destruction lifetime correction."""
from pathlib import Path
import shutil


def register_patch(cmake, patch):
    source = cmake.read_text()
    anchor = '-P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/patches/oot3d_nri_storage_view_sampled.cmake'
    count = source.count(patch)
    if count == 2:
        return
    if count != 0 or source.count(anchor) != 2:
        raise ValueError('NRI dependency patch context changed')
    start = 0
    for source_dir in ('${THREE_DS_RECOMP_NRI_SOURCE_DIR}', '<SOURCE_DIR>'):
        position = source.index(anchor, start)
        command = ('\n\t\t\t\tCOMMAND ${CMAKE_COMMAND}\n'
                   '\t\t\t\t\t-DNRI_SOURCE_DIR=' + source_dir + '\n'
                   '\t\t\t\t\t-P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/patches/' + patch)
        replacement = anchor + command
        source = source[:position] + replacement + source[position + len(anchor):]
        start = position + len(replacement)
    cmake.write_text(source)


def apply_vulkan11(root):
    base = Path(root) / 'runtime/three_ds_recomp'
    destination = base / 'cmake/patches'
    shutil.copy2(Path(__file__).with_name('nri_vulkan11_apply.cmake'), destination / 'nri_vulkan11_apply.cmake')
    shutil.copy2(Path(__file__).parent / 'upstream/nri_vulkan11.patch', destination / 'nri_vulkan11.patch')
    register_patch(base / 'CMakeLists.txt', 'nri_vulkan11_apply.cmake')


def apply(root):
    base = Path(root) / 'runtime/three_ds_recomp'
    shutil.copy2(Path(__file__).with_name('nri_destroy_lifetime.cmake'),
                 base / 'cmake/patches/nri_destroy_lifetime.cmake')
    register_patch(base / 'CMakeLists.txt', 'nri_destroy_lifetime.cmake')
