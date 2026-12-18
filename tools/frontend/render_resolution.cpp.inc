    const bool upscalerOwnsScale = settings.AntiAliasing == AntiAliasingMode::Upscaler;
    ImGui::BeginDisabled(upscalerOwnsScale);
#ifdef __ANDROID__
    if (!mRenderScaleEditing) mPendingRenderScale = settings.InternalResolutionScale;
    if (    ImGui::SliderFloat("Escala de renderizado 3D", &mPendingRenderScale,
                           RetunedFrontend::MinimumRenderScale,
                           RetunedFrontend::MaximumRenderScale, "%.2fx")) {
        mPendingRenderScale = RetunedFrontend::GameplayScale(mPendingRenderScale);
        mRenderScaleEditing = true;
    }
    if (mRenderScaleEditing && ImGui::IsItemDeactivatedAfterEdit()) {
        settings.InternalResolutionScale = mPendingRenderScale;
        mRenderScaleEditing = false;
        changed = true;
    }
    ImGui::EndDisabled();
    if (upscalerOwnsScale) {
        ImGui::TextDisabled("La calidad del escalador determina la escala de renderizado.");
    } else {
        ImGui::TextDisabled("1,00x = 240p; 8,00x = 1920p. El HUD y la interfaz mantienen la resolución de salida.");
    }
#else
    const auto metrics = GraphicsSettingsRuntime::Instance().DisplayMetrics();
    const auto& io = ImGui::GetIO();
    const uint32_t outputWidth = metrics.OutputWidth ? metrics.OutputWidth :
        std::max(1U, uint32_t(std::lround(io.DisplaySize.x * io.DisplayFramebufferScale.x)));
    const uint32_t outputHeight = metrics.OutputHeight ? metrics.OutputHeight :
        std::max(1U, uint32_t(std::lround(io.DisplaySize.y * io.DisplayFramebufferScale.y)));
    const float scale = ResolveInternalResolutionScale(settings);
    const auto extent = RetunedFrontend::GameplayResolution(outputWidth, outputHeight, scale);
    const std::string preview = std::to_string(extent.Width) + " x " + std::to_string(extent.Height);
    if (ImGui::BeginCombo("Resolución de juego", preview.c_str())) {
        for (uint32_t height : {720U, 1080U, 1440U, 2160U}) {
            const float candidate = float(height) / outputHeight;
            if (candidate < RetunedFrontend::MinimumRenderScale - .0001f ||
                candidate > RetunedFrontend::MaximumRenderScale) continue;
            const auto resolution = RetunedFrontend::GameplayResolution(outputWidth, outputHeight, candidate);
            const std::string label = std::to_string(resolution.Width) + " x " +
                std::to_string(resolution.Height) + " (" + std::to_string(height) + "p)";
            const bool selected = extent.Height == height;
            if (ImGui::Selectable(label.c_str(), selected)) {
                settings.InternalResolutionScale = candidate;
                mRenderScaleEditing = false;
                changed = true;
            }
            if (selected) ImGui::SetItemDefaultFocus();
        }
        const bool selected = std::abs(settings.InternalResolutionScale - 1.f) < .0001f;
        if (ImGui::Selectable("Igualar resolución de pantalla", selected)) {
            settings.InternalResolutionScale = 1.f;
            mRenderScaleEditing = false;
            changed = true;
        }
        ImGui::EndCombo();
    }
    if (!mRenderScaleEditing) mPendingRenderScale = settings.InternalResolutionScale;
    float percent = mPendingRenderScale * 100.f;
    if (ImGui::SliderFloat("Escala de renderizado (% de pantalla)", &percent,
                           RetunedFrontend::MinimumRenderScale * 100.f, 200.f, "%.1f%%")) {
        mPendingRenderScale = RetunedFrontend::GameplayScale(percent / 100.f);
        mRenderScaleEditing = true;
    }
    if (mRenderScaleEditing && ImGui::IsItemDeactivatedAfterEdit()) {
        settings.InternalResolutionScale = mPendingRenderScale;
        mRenderScaleEditing = false;
        changed = true;
    }
    ImGui::EndDisabled();
    ImGui::TextWrapped("El juego se renderiza internamente a la resolución indicada y luego se escala a la pantalla. "
                       "100%% iguala la pantalla; no equivale a la resolución nativa de 3DS.");
    ImGui::Text("Pantalla: %u x %u", outputWidth, outputHeight);
    if (upscalerOwnsScale) ImGui::TextDisabled("La calidad del escalador determina la resolución de juego.");
#endif
