#include "fast/oot3d/vulkan_adapter_policy.h"

#include <string>
#include <vector>

int main() {
    using namespace Fast::Oot3d;

    VulkanAdapterCandidate candidate;
    candidate.Name = "Android Vulkan 1.1 adapter";
    candidate.HasGraphicsQueue = true;
    candidate.HasPresentQueue = true;
    candidate.HasSwapchainExtension = true;
    candidate.HasSurfaceFormats = true;
    candidate.HasPresentModes = true;
    candidate.ApiMajor = 1;
    candidate.ApiMinor = 1;
    if (!IsVulkanAdapterSuitable(candidate))
        return 1;

    const auto selected = SelectVulkanAdapter({candidate});
    if (!selected.CandidatePosition || *selected.CandidatePosition != 0U)
        return 2;

    candidate.ApiMinor = 0;
    const auto outdated = SelectVulkanAdapter({candidate});
    if (outdated.CandidatePosition ||
        outdated.Reason.find("Vulkan 1.1") == std::string::npos)
        return 3;

    return 0;
}
