"""Apply the Android Vulkan 1.1 renderer compatibility patch."""
from pathlib import Path
import subprocess


def patch_native_pica_render_pass(root):
    source_path = Path(root) / 'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_pica.cpp'
    source = source_path.read_text()

    reference_renames = (
        (
            'std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> colorReferences{};',
            'std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> colorReferences2{};',
        ),
        (
            'colorReferences[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, index,',
            'colorReferences2[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, index,',
        ),
        (
            'std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> resolveReferences{};',
            'std::array<VkAttachmentReference2, Oot3d::kPicaColorAttachmentCount> resolveReferences2{};',
        ),
        (
            'resolveReferences[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, resolveBase + index,',
            'resolveReferences2[index] = { VK_STRUCTURE_TYPE_ATTACHMENT_REFERENCE_2, nullptr, resolveBase + index,',
        ),
        ('subpass.pColorAttachments = colorReferences.data();',
         'subpass.pColorAttachments = colorReferences2.data();'),
        ('subpass.pResolveAttachments = multisampled ? resolveReferences.data() : nullptr;',
         'subpass.pResolveAttachments = multisampled ? resolveReferences2.data() : nullptr;'),
    )
    for before, after in reference_renames:
        if after not in source:
            if source.count(before) != 1:
                raise ValueError('Native PICA Vulkan 1.1 reference context changed')
            source = source.replace(before, after, 1)

    lookup = (
        '    const auto createRenderPass2 = reinterpret_cast<PFN_vkCreateRenderPass2>(\n'
        '        vkGetDeviceProcAddr(mDevice, "vkCreateRenderPass2"));\n'
        '    if (createRenderPass2 == nullptr) {\n'
        '        throw std::runtime_error("native PICA requires Vulkan vkCreateRenderPass2");\n'
        '    }')
    lookup_replacement = (
        '    const auto createRenderPass2 = reinterpret_cast<PFN_vkCreateRenderPass2>(\n'
        '        vkGetDeviceProcAddr(mDevice, "vkCreateRenderPass2"));\n'
        '    const auto createRenderPass2KHR = reinterpret_cast<PFN_vkCreateRenderPass2KHR>(\n'
        '        vkGetDeviceProcAddr(mDevice, "vkCreateRenderPass2KHR"));\n'
        '    if (createRenderPass2 == nullptr && createRenderPass2KHR == nullptr) {\n'
        '        // Legacy render passes cannot express the PICA depth-resolve pNext chain.\n'
        '        mNativePicaSampleCount = VK_SAMPLE_COUNT_1_BIT;\n'
        '    }')
    if lookup_replacement not in source:
        if source.count(lookup) != 1:
            raise ValueError('Native PICA render-pass lookup context changed')
        source = source.replace(lookup, lookup_replacement, 1)

    capture = '    const auto createRenderPass = [this, createRenderPass2](uint32_t colorCount, VkRenderPass& renderPass) {'
    capture_replacement = (
        '    const auto createRenderPass = [this, createRenderPass2, createRenderPass2KHR](\n'
        '                                    uint32_t colorCount, VkRenderPass& renderPass) {')
    if capture_replacement not in source:
        if source.count(capture) != 1:
            raise ValueError('Native PICA render-pass lambda context changed')
        source = source.replace(capture, capture_replacement, 1)

    create_call = (
        '        CheckNativeVk(createRenderPass2(mDevice, &info, nullptr, &renderPass), "vkCreateRenderPass2(native PICA)");')
    create_compatibility = (
        '        if (createRenderPass2 != nullptr) {\n'
        '            CheckNativeVk(createRenderPass2(mDevice, &info, nullptr, &renderPass),\n'
        '                          "vkCreateRenderPass2(native PICA)");\n'
        '            return;\n'
        '        }\n'
        '        if (createRenderPass2KHR != nullptr) {\n'
        '            CheckNativeVk(createRenderPass2KHR(mDevice, &info, nullptr, &renderPass),\n'
        '                          "vkCreateRenderPass2KHR(native PICA)");\n'
        '            return;\n'
        '        }\n'
        '        if (info.pNext != nullptr || subpass.pNext != nullptr || subpass.viewMask != 0U) {\n'
        '            throw std::runtime_error(\n'
        '                "native PICA Vulkan 1.1 render-pass fallback cannot translate extension chains or multiview");\n'
        '        }\n'
        '        std::vector<VkAttachmentDescription> legacyAttachments;\n'
        '        legacyAttachments.reserve(attachments.size());\n'
        '        for (const auto& attachment : attachments) {\n'
        '            if (attachment.pNext != nullptr) {\n'
        '                throw std::runtime_error(\n'
        '                    "native PICA Vulkan 1.1 render-pass fallback cannot translate attachment extensions");\n'
        '            }\n'
        '            VkAttachmentDescription legacy{};\n'
        '            legacy.flags = attachment.flags;\n'
        '            legacy.format = attachment.format;\n'
        '            legacy.samples = attachment.samples;\n'
        '            legacy.loadOp = attachment.loadOp;\n'
        '            legacy.storeOp = attachment.storeOp;\n'
        '            legacy.stencilLoadOp = attachment.stencilLoadOp;\n'
        '            legacy.stencilStoreOp = attachment.stencilStoreOp;\n'
        '            legacy.initialLayout = attachment.initialLayout;\n'
        '            legacy.finalLayout = attachment.finalLayout;\n'
        '            legacyAttachments.push_back(legacy);\n'
        '        }\n'
        '        const auto convertReferences = [](uint32_t count, const VkAttachmentReference2* references) {\n'
        '            std::vector<VkAttachmentReference> result;\n'
        '            result.reserve(count);\n'
        '            for (uint32_t index = 0; index < count; ++index) {\n'
        '                if (references[index].pNext != nullptr) {\n'
        '                    throw std::runtime_error(\n'
        '                        "native PICA Vulkan 1.1 render-pass fallback cannot translate reference extensions");\n'
        '                }\n'
        '                result.push_back({references[index].attachment, references[index].layout});\n'
        '            }\n'
        '            return result;\n'
        '        };\n'
        '        const std::vector<VkAttachmentReference> inputReferences =\n'
        '            convertReferences(subpass.inputAttachmentCount, subpass.pInputAttachments);\n'
        '        const std::vector<VkAttachmentReference> colorReferences =\n'
        '            convertReferences(subpass.colorAttachmentCount, subpass.pColorAttachments);\n'
        '        const std::vector<VkAttachmentReference> resolveReferences = subpass.pResolveAttachments == nullptr\n'
        '            ? std::vector<VkAttachmentReference>{}\n'
        '            : convertReferences(subpass.colorAttachmentCount, subpass.pResolveAttachments);\n'
        '        VkAttachmentReference depthStencilReference{};\n'
        '        const VkAttachmentReference* depthStencilReferencePointer = nullptr;\n'
        '        if (subpass.pDepthStencilAttachment != nullptr) {\n'
        '            const auto& reference = *subpass.pDepthStencilAttachment;\n'
        '            if (reference.pNext != nullptr) {\n'
        '                throw std::runtime_error(\n'
        '                    "native PICA Vulkan 1.1 render-pass fallback cannot translate depth-reference extensions");\n'
        '            }\n'
        '            depthStencilReference = {reference.attachment, reference.layout};\n'
        '            depthStencilReferencePointer = &depthStencilReference;\n'
        '        }\n'
        '        VkSubpassDescription legacySubpass{};\n'
        '        legacySubpass.flags = subpass.flags;\n'
        '        legacySubpass.pipelineBindPoint = subpass.pipelineBindPoint;\n'
        '        legacySubpass.inputAttachmentCount = subpass.inputAttachmentCount;\n'
        '        legacySubpass.pInputAttachments = inputReferences.data();\n'
        '        legacySubpass.colorAttachmentCount = subpass.colorAttachmentCount;\n'
        '        legacySubpass.pColorAttachments = colorReferences.data();\n'
        '        legacySubpass.pResolveAttachments = subpass.pResolveAttachments == nullptr\n'
        '            ? nullptr : resolveReferences.data();\n'
        '        legacySubpass.pDepthStencilAttachment = depthStencilReferencePointer;\n'
        '        legacySubpass.preserveAttachmentCount = subpass.preserveAttachmentCount;\n'
        '        legacySubpass.pPreserveAttachments = subpass.pPreserveAttachments;\n'
        '        std::vector<VkSubpassDependency> legacyDependencies;\n'
        '        legacyDependencies.reserve(dependencies.size());\n'
        '        for (const auto& dependency : dependencies) {\n'
        '            if (dependency.pNext != nullptr || dependency.viewOffset != 0) {\n'
        '                throw std::runtime_error(\n'
        '                    "native PICA Vulkan 1.1 render-pass fallback cannot translate dependency extensions or view offsets");\n'
        '            }\n'
        '            VkSubpassDependency legacy{};\n'
        '            legacy.srcSubpass = dependency.srcSubpass;\n'
        '            legacy.dstSubpass = dependency.dstSubpass;\n'
        '            legacy.srcStageMask = dependency.srcStageMask;\n'
        '            legacy.dstStageMask = dependency.dstStageMask;\n'
        '            legacy.srcAccessMask = dependency.srcAccessMask;\n'
        '            legacy.dstAccessMask = dependency.dstAccessMask;\n'
        '            legacy.dependencyFlags = dependency.dependencyFlags;\n'
        '            legacyDependencies.push_back(legacy);\n'
        '        }\n'
        '        VkRenderPassCreateInfo legacyInfo{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};\n'
        '        legacyInfo.flags = info.flags;\n'
        '        legacyInfo.attachmentCount = static_cast<uint32_t>(legacyAttachments.size());\n'
        '        legacyInfo.pAttachments = legacyAttachments.data();\n'
        '        legacyInfo.subpassCount = 1;\n'
        '        legacyInfo.pSubpasses = &legacySubpass;\n'
        '        legacyInfo.dependencyCount = static_cast<uint32_t>(legacyDependencies.size());\n'
        '        legacyInfo.pDependencies = legacyDependencies.data();\n'
        '        CheckNativeVk(vkCreateRenderPass(mDevice, &legacyInfo, nullptr, &renderPass),\n'
        '                      "vkCreateRenderPass(native PICA Vulkan 1.1)");')
    if create_compatibility not in source:
        if source.count(create_call) != 1:
            raise ValueError('Native PICA render-pass creation context changed')
        source = source.replace(create_call, create_compatibility, 1)
    source_path.write_text(source)

    device_path = Path(root) / 'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_device.cpp'
    source = device_path.read_text()
    resolve_query = (
        '    VkPhysicalDeviceDepthStencilResolveProperties resolveProperties{\n'
        '        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DEPTH_STENCIL_RESOLVE_PROPERTIES};\n'
        '    VkPhysicalDeviceProperties2 properties2{\n'
        '        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};\n'
        '    properties2.pNext = &resolveProperties;\n'
        '    RequiredInstanceCommand<PFN_vkGetPhysicalDeviceProperties2>(mInstance, "vkGetPhysicalDeviceProperties2")(\n'
        '        mPhysicalDevice, &properties2);\n'
        '    if ((resolveProperties.supportedDepthResolveModes &\n'
        '         VK_RESOLVE_MODE_MIN_BIT) != 0U) {\n'
        '        mNativePicaDepthResolveMode = VK_RESOLVE_MODE_MIN_BIT;\n'
        '    } else if ((resolveProperties.supportedDepthResolveModes &\n'
        '                VK_RESOLVE_MODE_SAMPLE_ZERO_BIT) != 0U) {\n'
        '        mNativePicaDepthResolveMode = VK_RESOLVE_MODE_SAMPLE_ZERO_BIT;\n'
        '    }')
    resolve_query_replacement = (
        '    uint32_t resolveExtensionCount = 0;\n'
        '    CheckVk(vkEnumerateDeviceExtensionProperties(mPhysicalDevice, nullptr,\n'
        '                                                  &resolveExtensionCount, nullptr),\n'
        '            "vkEnumerateDeviceExtensionProperties(depth resolve)");\n'
        '    std::vector<VkExtensionProperties> resolveExtensions(resolveExtensionCount);\n'
        '    CheckVk(vkEnumerateDeviceExtensionProperties(mPhysicalDevice, nullptr,\n'
        '                                                  &resolveExtensionCount,\n'
        '                                                  resolveExtensions.data()),\n'
        '            "vkEnumerateDeviceExtensionProperties(depth resolve)");\n'
        '    const bool supportsDepthResolve = properties.apiVersion >= VK_API_VERSION_1_2 ||\n'
        '        std::any_of(resolveExtensions.begin(), resolveExtensions.end(),\n'
        '                    [](const VkExtensionProperties& extension) {\n'
        '                        return std::strcmp(extension.extensionName,\n'
        '                                           VK_KHR_DEPTH_STENCIL_RESOLVE_EXTENSION_NAME) == 0;\n'
        '                    });\n'
        '    if (supportsDepthResolve) {\n'
        '        VkPhysicalDeviceDepthStencilResolveProperties resolveProperties{\n'
        '            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DEPTH_STENCIL_RESOLVE_PROPERTIES};\n'
        '        VkPhysicalDeviceProperties2 properties2{\n'
        '            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};\n'
        '        properties2.pNext = &resolveProperties;\n'
        '        RequiredInstanceCommand<PFN_vkGetPhysicalDeviceProperties2>(mInstance, "vkGetPhysicalDeviceProperties2")(\n'
        '            mPhysicalDevice, &properties2);\n'
        '        if ((resolveProperties.supportedDepthResolveModes &\n'
        '             VK_RESOLVE_MODE_MIN_BIT) != 0U) {\n'
        '            mNativePicaDepthResolveMode = VK_RESOLVE_MODE_MIN_BIT;\n'
        '        } else if ((resolveProperties.supportedDepthResolveModes &\n'
        '                    VK_RESOLVE_MODE_SAMPLE_ZERO_BIT) != 0U) {\n'
        '            mNativePicaDepthResolveMode = VK_RESOLVE_MODE_SAMPLE_ZERO_BIT;\n'
        '        }\n'
        '    }')
    if resolve_query_replacement not in source:
        if source.count(resolve_query) != 1:
            raise ValueError('Native PICA depth-resolve query context changed')
        source = source.replace(resolve_query, resolve_query_replacement, 1)

    extension_anchor = '    const bool hasVulkan12 = deviceProperties.apiVersion >= VK_API_VERSION_1_2;\n'
    extension_replacement = (
        extension_anchor
        + '    const bool hasRenderPass2Extension =\n'
        '        hasExtension(VK_KHR_CREATE_RENDERPASS_2_EXTENSION_NAME);\n'
        '    const bool hasDepthResolveExtension =\n'
        '        hasExtension(VK_KHR_DEPTH_STENCIL_RESOLVE_EXTENSION_NAME);\n'
        '    if (!hasVulkan12 && hasRenderPass2Extension)\n'
        '        extensions.push_back(VK_KHR_CREATE_RENDERPASS_2_EXTENSION_NAME);\n'
        '    if (!hasVulkan12 && hasRenderPass2Extension && hasDepthResolveExtension)\n'
        '        extensions.push_back(VK_KHR_DEPTH_STENCIL_RESOLVE_EXTENSION_NAME);\n')
    if extension_replacement not in source:
        if source.count(extension_anchor) != 1:
            raise ValueError('Native PICA Vulkan extension context changed')
        source = source.replace(extension_anchor, extension_replacement, 1)
    device_path.write_text(source)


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
    else:
        reverse = subprocess.run(
            ['git', 'apply', '--reverse', '--check', str(patch)],
            cwd=root, text=True, capture_output=True)
        if reverse.returncode != 0:
            raise ValueError('TriAevum Vulkan 1.1 patch context changed: '
                             + check.stderr.strip())
    patch_native_pica_render_pass(root)
