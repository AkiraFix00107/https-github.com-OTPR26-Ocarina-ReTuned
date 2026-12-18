// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <limits>

namespace RetunedFrontend {
#if defined(__ANDROID__)
inline constexpr float MinimumRenderScale = 1.f;
inline constexpr float MaximumRenderScale = 8.f;
inline constexpr float RenderScaleStep = .05f;
inline constexpr float DefaultRenderScale = 1.f;
#else
inline constexpr float MinimumRenderScale = 1.f / 3.f;
inline constexpr float MaximumRenderScale = 2.f;
inline constexpr float DefaultRenderScale = 1.f;
#endif
struct GameplayExtent { uint32_t Width, Height; };
inline float GameplayScale(float scale) {
    if (!std::isfinite(scale)) return DefaultRenderScale;
    scale = std::clamp(scale, MinimumRenderScale, MaximumRenderScale);
#if defined(__ANDROID__)
    scale = std::round(scale * (1.f / RenderScaleStep)) * RenderScaleStep;
    return std::clamp(scale, MinimumRenderScale, MaximumRenderScale);
#else
    return scale;
#endif
}
inline GameplayExtent GameplayResolution(uint32_t width, uint32_t height, float scale) {
    scale = GameplayScale(scale);
    return {std::max(1U, uint32_t(std::lround(width * scale))),
            std::max(1U, uint32_t(std::lround(height * scale)))};
}
#if defined(__ANDROID__)
inline GameplayExtent AndroidNativeSceneResolution(float scale,
                                                   uint32_t outputWidth = 0U,
                                                   uint32_t outputHeight = 0U) {
    const auto base = GameplayResolution(400U, 240U, scale);
    if (outputWidth == 0U || outputHeight == 0U) return base;
    const double proportionalWidth = std::round(
        static_cast<double>(base.Height) * outputWidth / outputHeight);
    const auto width = static_cast<uint32_t>(std::clamp(
        proportionalWidth, 1.0,
        static_cast<double>(std::numeric_limits<uint32_t>::max())));
    return {width, base.Height};
}
#endif
inline float GameplayScaleForHeight(uint32_t height, uint32_t outputHeight) {
    return outputHeight ? GameplayScale(float(height) / outputHeight) : 1.f;
}
inline float DefaultGameplayScale() {
    const char* value = std::getenv("RETUNED_DEFAULT_RENDER_SCALE");
    if (!value) return DefaultRenderScale;
    char* end = nullptr;
    const float scale = std::strtof(value, &end);
    return end != value && *end == '\0' && std::isfinite(scale) &&
        scale >= MinimumRenderScale - .000001f && scale <= MaximumRenderScale
        ? GameplayScale(scale)
        : DefaultRenderScale;
}
}
