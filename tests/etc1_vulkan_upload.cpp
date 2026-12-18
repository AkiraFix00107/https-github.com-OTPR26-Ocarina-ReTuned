#include "../tools/native/etc1_vulkan_upload.h"

#include <cassert>
#include <stdexcept>
#include <utility>
#include <vector>

int main() {
    for (const auto& [width, height] :
         {std::pair{128U, 128U}, std::pair{64U, 32U}, std::pair{16U, 16U},
          std::pair{10U, 13U}}) {
        const auto sourceSize = RetunedAndroidEtc1::PicaEtc1ByteCount(width, height);
        const auto destinationSize = RetunedAndroidEtc1::VulkanEtc1ByteCount(width, height);
        assert(sourceSize >= destinationSize);
        std::vector<uint8_t> source(sourceSize);
        for (size_t index = 0U; index < source.size(); ++index)
            source[index] = static_cast<uint8_t>(index);
        const auto prepared =
            RetunedAndroidEtc1::PrepareVulkanEtc1(width, height, source);
        assert(prepared.size() == destinationSize);
        const uint32_t blocksWide = width / 4U + (width % 4U != 0U);
        const uint32_t blocksHigh = height / 4U + (height % 4U != 0U);
        const uint32_t tilesWide = width / 8U + (width % 8U != 0U);
        for (uint32_t blockY = 0U; blockY < blocksHigh; ++blockY) {
            for (uint32_t blockX = 0U; blockX < blocksWide; ++blockX) {
                const size_t sourceOffset =
                    (static_cast<size_t>(blockY / 2U) * tilesWide + blockX / 2U) * 32U +
                    ((blockY % 2U) * 2U + blockX % 2U) * 8U;
                const size_t destinationOffset =
                    (static_cast<size_t>(blockY) * blocksWide + blockX) * 8U;
                for (size_t byte = 0U; byte < 8U; ++byte)
                    assert(prepared[destinationOffset + byte] ==
                           source[sourceOffset + 7U - byte]);
            }
        }
    }

    for (const auto& [width, height] :
         {std::pair{128U, 128U}, std::pair{64U, 32U}, std::pair{16U, 16U},
          std::pair{10U, 13U}}) {
        auto source = std::vector<uint8_t>(
            RetunedAndroidEtc1::PicaEtc1ByteCount(width, height) - 1U);
        bool rejected = false;
        try {
            (void)RetunedAndroidEtc1::PrepareVulkanEtc1(width, height, source);
        } catch (const std::invalid_argument&) {
            rejected = true;
        }
        assert(rejected);
    }

    bool rejectedZeroSize = false;
    try {
        (void)RetunedAndroidEtc1::PrepareVulkanEtc1(0U, 16U, {});
    } catch (const std::invalid_argument&) {
        rejectedZeroSize = true;
    }
    assert(rejectedZeroSize);
}
