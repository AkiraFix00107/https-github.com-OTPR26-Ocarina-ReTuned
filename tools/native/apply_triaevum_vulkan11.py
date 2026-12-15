"""Apply the Android Vulkan 1.1 renderer compatibility patch."""
from pathlib import Path
import subprocess


def apply(root):
    root = Path(root)
    patch = Path(__file__).parent / 'upstream/triaevum_vulkan11.patch'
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
    if reverse.returncode == 0:
        return
    raise ValueError('TriAevum Vulkan 1.1 patch context changed: ' + check.stderr.strip())