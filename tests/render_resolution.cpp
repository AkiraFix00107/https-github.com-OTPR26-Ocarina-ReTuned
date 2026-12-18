#include "../tools/frontend/render_resolution.h"
#include "../tools/native/apple/television_resolution.h"
#include <cassert>
#include <cmath>
#include <limits>
#include <string>
int main() {
    using namespace RetunedFrontend;
#if defined(__ANDROID__)
    static_assert(MinimumRenderScale == 1.f);
    static_assert(DefaultRenderScale == 1.f);
    static_assert(RenderScaleStep == .05f);
    auto extent = GameplayResolution(400, 240, 1.f);
    assert(extent.Width == 400 && extent.Height == 240);
    extent = AndroidNativeSceneResolution(1.f);
    assert(extent.Width == 400 && extent.Height == 240);
    extent = AndroidNativeSceneResolution(2.f);
    assert(extent.Width == 800 && extent.Height == 480);
    extent = AndroidNativeSceneResolution(8.f);
    assert(extent.Width == 3200 && extent.Height == 1920);
    extent = AndroidNativeSceneResolution(1.f, 2297U, 1080U);
    assert(extent.Width == 510 && extent.Height == 240);
    extent = AndroidNativeSceneResolution(2.f, 2297U, 1080U);
    assert(extent.Width == 1021 && extent.Height == 480);
    extent = AndroidNativeSceneResolution(1.f, 2400U, 1080U);
    assert(extent.Width == 533 && extent.Height == 240);
    extent = AndroidNativeSceneResolution(1.f, 0U, 1080U);
    assert(extent.Width == 400 && extent.Height == 240);
    extent = GameplayResolution(640, 480, 1.5f);
    assert(extent.Width == 960 && extent.Height == 720);
    extent = GameplayResolution(640, 480, 8.f);
    assert(extent.Width == 5120 && extent.Height == 3840);
    assert(GameplayScale(0.f) == 1.f);
    assert(std::abs(GameplayScale(1.53f) - 1.55f) < .0001f);
    assert(GameplayScale(3.f) == 3.f);
    assert(GameplayScale(8.5f) == 8.f);
    assert(GameplayScale(std::numeric_limits<float>::quiet_NaN()) == DefaultRenderScale);
#else
    const auto scale = GameplayScaleForHeight(720, 2160);
    auto extent = GameplayResolution(3840, 2160, scale);
    assert(extent.Width == 1280 && extent.Height == 720);
    extent = GameplayResolution(3840, 2160, .5f);
    assert(extent.Width == 1920 && extent.Height == 1080);
    extent = GameplayResolution(3840, 2160, 1.f);
    assert(extent.Width == 3840 && extent.Height == 2160);
    extent = GameplayResolution(1920, 1080, GameplayScaleForHeight(720, 1080));
    assert(extent.Width == 1280 && extent.Height == 720);
    extent = GameplayResolution(2560, 1600, GameplayScaleForHeight(720, 1600));
    assert(extent.Width == 1152 && extent.Height == 720);
    assert(GameplayScale(0.f) == MinimumRenderScale);
    assert(GameplayScale(3.f) == 2.f);
    assert(GameplayScale(std::numeric_limits<float>::quiet_NaN()) == 1.f);
#endif
    assert(RetunedTV::UseDefaultResolution(false, false, 0.0));
    assert(RetunedTV::UseDefaultResolution(false, true, 1.0));
    assert(!RetunedTV::UseDefaultResolution(false, true, .5));
    assert(!RetunedTV::UseDefaultResolution(false, true, 1.0 / 3.0));
    assert(!RetunedTV::UseDefaultResolution(true, true, 1.0));
#if !defined(_WIN32)
    unsetenv("RETUNED_DEFAULT_RENDER_SCALE");
#if defined(__ANDROID__)
    assert(DefaultGameplayScale() == 1.f);
    setenv("RETUNED_DEFAULT_RENDER_SCALE", "1.53", 1);
    assert(std::abs(DefaultGameplayScale() - 1.55f) < .0001f);
#else
    assert(DefaultGameplayScale() == 1.f);
    for (const auto height : {720U, 1080U, 2160U}) {
        const auto value = std::to_string(GameplayScaleForHeight(720, height));
        setenv("RETUNED_DEFAULT_RENDER_SCALE", value.c_str(), 1);
        assert(GameplayResolution(height * 16 / 9, height, DefaultGameplayScale()).Height == 720);
    }
#endif
    setenv("RETUNED_DEFAULT_RENDER_SCALE", "invalid", 1);
    assert(DefaultGameplayScale() == DefaultRenderScale);
    unsetenv("RETUNED_DEFAULT_RENDER_SCALE");
#endif
}
