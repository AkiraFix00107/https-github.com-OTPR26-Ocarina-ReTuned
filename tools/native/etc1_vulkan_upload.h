// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>
#include <stdexcept>
#include <vector>

namespace RetunedAndroidEtc1 {

inline size_t CheckedByteCount(uint64_t blocksWide, uint64_t blocksHigh,
                               uint64_t bytesPerBlock) {
    if (blocksWide == 0U || blocksHigh == 0U ||
        blocksWide > std::numeric_limits<size_t>::max() / blocksHigh ||
        blocksWide * blocksHigh >
            std::numeric_limits<size_t>::max() / bytesPerBlock) {
        throw std::invalid_argument("ETC1 texture dimensions are invalid");
    }
    return static_cast<size_t>(blocksWide * blocksHigh * bytesPerBlock);
}

inline size_t PicaEtc1ByteCount(uint32_t width, uint32_t height) {
    if (width == 0U || height == 0U)
        throw std::invalid_argument("ETC1 texture dimensions must be nonzero");
    const uint64_t tilesWide = width / 8U + (width % 8U != 0U);
    const uint64_t tilesHigh = height / 8U + (height % 8U != 0U);
    return CheckedByteCount(tilesWide, tilesHigh, 32U);
}

inline size_t VulkanEtc1ByteCount(uint32_t width, uint32_t height) {
    if (width == 0U || height == 0U)
        throw std::invalid_argument("ETC1 texture dimensions must be nonzero");
    const uint64_t blocksWide = width / 4U + (width % 4U != 0U);
    const uint64_t blocksHigh = height / 4U + (height % 4U != 0U);
    return CheckedByteCount(blocksWide, blocksHigh, 8U);
}

inline std::vector<uint8_t> PrepareVulkanEtc1(
    uint32_t width, uint32_t height, std::span<const uint8_t> picaBytes) {
    const size_t expectedSourceBytes = PicaEtc1ByteCount(width, height);
    if (picaBytes.size() != expectedSourceBytes)
        throw std::invalid_argument("PICA ETC1 source byte count is invalid");

    const uint32_t blocksWide = width / 4U + (width % 4U != 0U);
    const uint32_t blocksHigh = height / 4U + (height % 4U != 0U);
    const uint32_t tilesWide = width / 8U + (width % 8U != 0U);
    std::vector<uint8_t> result(VulkanEtc1ByteCount(width, height));

    for (uint32_t blockY = 0U; blockY < blocksHigh; ++blockY) {
        for (uint32_t blockX = 0U; blockX < blocksWide; ++blockX) {
            const uint32_t tileX = blockX / 2U;
            const uint32_t tileY = blockY / 2U;
            const uint32_t blockInTile = (blockY % 2U) * 2U + blockX % 2U;
            const size_t sourceOffset =
                (static_cast<size_t>(tileY) * tilesWide + tileX) * 32U +
                static_cast<size_t>(blockInTile) * 8U;
            const size_t destinationOffset =
                (static_cast<size_t>(blockY) * blocksWide + blockX) * 8U;
            for (size_t byte = 0U; byte < 8U; ++byte)
                result[destinationOffset + byte] = picaBytes[sourceOffset + 7U - byte];
        }
    }
    return result;
}

} // namespace RetunedAndroidEtc1
