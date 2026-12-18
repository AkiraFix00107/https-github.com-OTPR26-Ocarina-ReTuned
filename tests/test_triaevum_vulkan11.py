"""Regression tests for the Android Vulkan 1.1 renderer patch."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'tools/native/apply_triaevum_vulkan11.py'
spec = importlib.util.spec_from_file_location('triaevum_vulkan11', MODULE)
vulkan11 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vulkan11)


PICA_SOURCE = '''\
void GfxRenderingAPIVulkan::CreateNativePicaRenderPass() {
    const auto createRenderPass2 = reinterpret_cast<PFN_vkCreateRenderPass2>(
        vkGetDeviceProcAddr(mDevice, "vkCreateRenderPass2"));
    if (createRenderPass2 == nullptr) {
        throw std::runtime_error("native PICA requires Vulkan vkCreateRenderPass2");
    }
    const auto createRenderPass = [this, createRenderPass2](uint32_t colorCount, VkRenderPass& renderPass) {
        const bool multisampled = mNativePicaSampleCount != VK_SAMPLE_COUNT_1_BIT;
        std::vector<VkAttachmentDescription2> attachments;
        VkSubpassDescriptionDepthStencilResolve depthResolve{};
        VkSubpassDescription2 subpass{};
        const uint32_t resolveBase = 1U;
        std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> colorReferences{};
        std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> resolveReferences{};
        for (uint32_t index = 0; index < Oot3d::kPicaColorAttachmentCount; ++index) {
            colorReferences[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, index,
                                       VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
                                       VK_IMAGE_ASPECT_COLOR_BIT };
            resolveReferences[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, resolveBase + index,
                                         VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
                                         VK_IMAGE_ASPECT_COLOR_BIT };
        }
        subpass.pColorAttachments = colorReferences.data();
        subpass.pResolveAttachments = multisampled ? resolveReferences.data() : nullptr;
        subpass.pNext = multisampled ? &depthResolve : nullptr;
        std::array<VkSubpassDependency2, 2> dependencies{};
        VkRenderPassCreateInfo2 info{};
        CheckNativeVk(createRenderPass2(mDevice, &info, nullptr, &renderPass), "vkCreateRenderPass2(native PICA)");
    };
}
'''

DEVICE_SOURCE = '''\
void GfxRenderingAPIVulkan::SelectPhysicalDevice() {
    VkPhysicalDeviceProperties properties{};
    VkPhysicalDeviceDepthStencilResolveProperties resolveProperties{
        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DEPTH_STENCIL_RESOLVE_PROPERTIES};
    VkPhysicalDeviceProperties2 properties2{
        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};
    properties2.pNext = &resolveProperties;
    RequiredInstanceCommand<PFN_vkGetPhysicalDeviceProperties2>(mInstance, "vkGetPhysicalDeviceProperties2")(
        mPhysicalDevice, &properties2);
    if ((resolveProperties.supportedDepthResolveModes &
         VK_RESOLVE_MODE_MIN_BIT) != 0U) {
        mNativePicaDepthResolveMode = VK_RESOLVE_MODE_MIN_BIT;
    } else if ((resolveProperties.supportedDepthResolveModes &
                VK_RESOLVE_MODE_SAMPLE_ZERO_BIT) != 0U) {
        mNativePicaDepthResolveMode = VK_RESOLVE_MODE_SAMPLE_ZERO_BIT;
    }
}
void GfxRenderingAPIVulkan::CreateLogicalDevice() {
    const auto hasExtension = [](const char* name) { return true; };
    std::vector<const char*> extensions = { VK_KHR_SWAPCHAIN_EXTENSION_NAME };
    VkPhysicalDeviceProperties deviceProperties{};
    const bool hasVulkan12 = deviceProperties.apiVersion >= VK_API_VERSION_1_2;
    const bool hasSynchronization2Extension = false;
}
'''


class TriaevumVulkan11Patch(unittest.TestCase):
    def test_native_pica_falls_back_and_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pica_path = root / 'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_pica.cpp'
            device_path = root / 'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_device.cpp'
            pica_path.parent.mkdir(parents=True)
            pica_path.write_text(PICA_SOURCE)
            device_path.write_text(DEVICE_SOURCE)

            vulkan11.patch_native_pica_render_pass(root)
            patched_pica = pica_path.read_text()
            patched_device = device_path.read_text()
            vulkan11.patch_native_pica_render_pass(root)

            self.assertEqual(pica_path.read_text(), patched_pica)
            self.assertEqual(device_path.read_text(), patched_device)
            self.assertIn('"vkCreateRenderPass2KHR"', patched_pica)
            self.assertIn('vkCreateRenderPass2KHR(native PICA)', patched_pica)
            self.assertIn('vkCreateRenderPass(mDevice, &legacyInfo', patched_pica)
            self.assertIn('mNativePicaSampleCount = VK_SAMPLE_COUNT_1_BIT;', patched_pica)
            self.assertIn('const std::vector<VkAttachmentReference> inputReferences =', patched_pica)
            self.assertIn('const std::vector<VkAttachmentReference> colorReferences =', patched_pica)
            self.assertIn('const std::vector<VkAttachmentReference> resolveReferences =', patched_pica)
            self.assertIn(
                'result.push_back({references[index].attachment, references[index].layout});',
                patched_pica)
            self.assertIn('VkAttachmentReference depthStencilReference{};', patched_pica)
            self.assertIn('depthStencilReference = {reference.attachment, reference.layout};', patched_pica)
            self.assertIn('VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> colorReferences2{};', patched_pica)
            self.assertIn('VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> resolveReferences2{};', patched_pica)
            self.assertIn('subpass.pColorAttachments = colorReferences2.data();', patched_pica)
            self.assertIn('subpass.pResolveAttachments = multisampled ? resolveReferences2.data() : nullptr;', patched_pica)
            self.assertNotIn('std::vector<VkAttachmentReference2> inputReferences', patched_pica)
            self.assertNotIn('std::vector<VkAttachmentReference2> colorReferences', patched_pica)
            self.assertNotIn('std::vector<VkAttachmentReference2> resolveReferences', patched_pica)
            self.assertNotIn('native PICA requires Vulkan vkCreateRenderPass2', patched_pica)
            self.assertIn('if (supportsDepthResolve)', patched_device)
            self.assertIn('hasRenderPass2Extension && hasDepthResolveExtension', patched_device)


if __name__ == '__main__':
    unittest.main()
