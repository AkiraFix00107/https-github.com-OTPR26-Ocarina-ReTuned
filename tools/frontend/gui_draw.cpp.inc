    void Draw() override {
        if (Oot3d::TakeUnifiedSettingsRequest()) SetVisibility(true);
        if (Oot3d::TakeUnifiedSettingsToggleRequest()) SetVisibility(!IsVisible());
        if (!IsVisible()) {
            Oot3d::GraphicsSettingsRuntime::Instance().SavePending();
            Oot3d::EndGraphicsSettingsPreviews();
            return;
        }
        RetunedFrontend::SettingsNav.Begin(RetunedFrontend::TelevisionPlatform());
        auto& runtime=Oot3d::GraphicsSettingsRuntime::Instance();
        if(!ImGui::IsAnyItemActive())runtime.SavePending();
        const ImGuiStyle previous=ImGui::GetStyle();
        const float previousFontScale=ImGui::GetIO().FontGlobalScale;
        RetunedFrontend::BlueStyle(ImGui::GetStyle());
        const auto* viewport=ImGui::GetMainViewport();
        const float scale=RetunedFrontend::MenuScale(viewport->WorkSize.y);
        ImGui::GetIO().FontGlobalScale=RetunedFrontend::InterfaceFontScale(scale);
        ImGui::GetStyle().ScaleAllSizes(scale);
        ImGui::PushFont(ImGui::GetFont());
        ImGui::SetNextWindowPos(viewport->WorkPos,ImGuiCond_Always);
        ImGui::SetNextWindowSize(viewport->WorkSize,ImGuiCond_Always);
        if(RetunedFrontend::MobileSettingsPlatform()){
            ImGui::GetStyle().FramePadding.y=std::max(ImGui::GetStyle().FramePadding.y,12.f*scale);
            ImGui::GetStyle().WindowPadding.x=std::max(ImGui::GetStyle().WindowPadding.x,40.f*scale);
        }
        constexpr auto flags=ImGuiWindowFlags_NoDecoration|ImGuiWindowFlags_NoMove|ImGuiWindowFlags_NoSavedSettings|ImGuiWindowFlags_NoDocking;
        if(ImGui::Begin("Ocarina ReTuned / Ajustes",nullptr,flags)) {
            ImGui::SetWindowFontScale(1.0f);
            ImGui::TextColored(ImGui::GetStyleColorVec4(ImGuiCol_CheckMark),"Ocarina ReTuned");
            ImGui::SameLine();ImGui::TextUnformatted(" / Ajustes");
            ImGui::SameLine(std::max(ImGui::GetCursorPosX(),ImGui::GetWindowWidth()-ImGui::GetFontSize()*8));
            if(ImGui::Button(RetunedFrontend::StartupVisible?"Volver":"Reanudar",ImVec2(ImGui::GetFontSize()*6,0)))SetVisibility(false);
#ifdef __APPLE__
            if(RetunedFrontend::TelevisionPlatform())ImGui::TextDisabled("Atrás / B: categorías y después cerrar. Vista / Menos o L3 + R3: ajustes.");
            else if(!RetunedFrontend::TouchPlatform())ImGui::TextDisabled("Select / Vista / Menos o L3 + R3: ajustes.");
#else
            if(!RetunedFrontend::TouchPlatform())ImGui::TextDisabled("Control + coma: ajustes.");
#endif
            ImGui::Separator();
            ImGui::BeginChild("##UnifiedContents",ImVec2(0,-ImGui::GetFontSize()*2.2f));mPanel.Draw();ImGui::EndChild();
            ImGui::Spacing();ImGui::TextDisabled(RetunedFrontend::TelevisionPlatform()?"Direcciones: moverse. Derecha / clic / A: abrir página. Izquierda / Atrás / B: categorías. Atrás / B de nuevo: cerrar.":"Los ajustes se guardan automáticamente. Toca una opción o usa el mando.");
        }
        ImGui::End();ImGui::GetStyle()=previous;ImGui::GetIO().FontGlobalScale=previousFontScale;ImGui::PopFont();
        RetunedFrontend::SettingsNav.End();
        if(RetunedFrontend::SettingsNav.Close)SetVisibility(false);
        if(RetunedFrontend::GameSave.Pending())SetVisibility(false);
        if(!IsVisible())Oot3d::EndGraphicsSettingsPreviews();
    }
