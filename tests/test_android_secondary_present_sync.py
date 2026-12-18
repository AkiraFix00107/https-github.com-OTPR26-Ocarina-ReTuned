from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class AndroidSecondaryPresentSyncTests(unittest.TestCase):
    def test_present_waits_on_a_per_image_binary_semaphore(self):
        source = (ROOT / 'tools/native/android/dual_screen/secondary_swapchain.h').read_text()
        self.assertNotIn('vkQueueWaitIdle', source)
        self.assertIn('std::vector<VkSemaphore> PresentSemaphores', source)
        self.assertIn('VkSemaphore SignalSemaphore()const', source)
        self.assertIn('p.pWaitSemaphores=&wait', source)

    def test_frame_submission_signals_secondary_present_semaphore(self):
        staging = (ROOT / 'tools/native/android/apply_dual_screen_probe.py').read_text()
        self.assertIn('VkSemaphore signalAdditional = VK_NULL_HANDLE', staging)
        self.assertIn('mAndroidLower.SignalSemaphore()', staging)
        self.assertIn('androidLowerSignal);', staging)
        self.assertIn('TRIAEVUM_PERF_TIMING cpu_ms=', staging)
        self.assertIn('RetunedPerf.PresentMs', staging)


if __name__ == '__main__':
    unittest.main()
