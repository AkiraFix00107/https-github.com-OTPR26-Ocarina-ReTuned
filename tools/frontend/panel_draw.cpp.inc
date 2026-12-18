void GraphicsSettingsPanel::Draw() {
    using RetunedFrontend::SettingsPage;
    static auto page=SettingsPage::General;
    const bool mobile=RetunedFrontend::MobileSettingsPlatform(),touch=RetunedFrontend::TouchPlatform();
    if(RetunedFrontend::RequestedSettingsPage>=0){
        const auto requested=static_cast<SettingsPage>(RetunedFrontend::RequestedSettingsPage);
        for(const auto& category:RetunedFrontend::SettingsCategories)
            if(category.Page==requested && RetunedFrontend::CategoryVisible(requested,mobile,touch,RetunedFrontend::RandomizerMenu.Available()))page=requested;
        RetunedFrontend::RequestedSettingsPage=-1;
    }
    static auto previousPage=page;
    const float font=ImGui::GetFontSize();
    ImGui::BeginChild("##Navigation",ImVec2(RetunedFrontend::NavigationWidth(ImGui::GetContentRegionAvail().x,font),0),true);
    float selectedCategoryY=0;
    for(const auto& category:RetunedFrontend::SettingsCategories){
        if(!RetunedFrontend::CategoryVisible(category.Page,mobile,touch,RetunedFrontend::RandomizerMenu.Available()))continue;
        const bool selected=page==category.Page;
        if(selected)ImGui::PushStyleColor(ImGuiCol_Button,ImGui::GetStyleColorVec4(ImGuiCol_Header));
        const bool activated=ImGui::Button(category.Label,ImVec2(-1,std::max(font*2.5f,44.f)));
        if(selected || activated){
            RetunedFrontend::SettingsNav.SelectedCategory=ImGui::GetItemID();
            selectedCategoryY=ImGui::GetItemRectMin().y-ImGui::GetWindowPos().y+font;
        }
        if(activated){page=category.Page;RetunedFrontend::SettingsNav.ActivateCategory(ImGui::GetItemID());}
        if(selected)ImGui::PopStyleColor();
    }
    RetunedFrontend::SettingsNav.CategoriesDrawn(selectedCategoryY);
    ImGui::EndChild();ImGui::SameLine();
    if(page!=previousPage){ImGui::SetNextWindowScroll({0,0});previousPage=page;}
    ImGui::BeginChild("##SettingsPage",ImVec2(0,0),true);
    RetunedFrontend::SettingsNav.PageBegun();
    for(const auto& category:RetunedFrontend::SettingsCategories)if(category.Page==page){
        if(RetunedFrontend::InterfaceHeadingFont)ImGui::PushFont(RetunedFrontend::InterfaceHeadingFont);
        ImGui::SetWindowFontScale(RetunedFrontend::InterfaceHeadingSize/RetunedFrontend::InterfaceBodySize);
        ImGui::TextColored(ImGui::GetStyleColorVec4(ImGuiCol_CheckMark),"%s",category.Label);
        ImGui::SetWindowFontScale(1.f);
        if(RetunedFrontend::InterfaceHeadingFont)ImGui::PopFont();
        ImGui::TextWrapped("%s",category.Description);
    }
    ImGui::Separator();ImGui::Spacing();
    auto drawTabs=[&](const char* label){for(const auto& tab:SnapshotPanelTabs())if(std::string_view(tab->Label())==label){ImGui::PushID(tab->Label());tab->Draw();ImGui::PopID();}};
    ImGui::PushItemWidth(std::min(ImGui::GetContentRegionAvail().x*.58f,font*18));
    switch(page){
      case SettingsPage::General: {
        RetunedFrontend::DrawDualGameSave(RetunedFrontend::ProbeGuestDualActive.load(),!RetunedFrontend::StartupVisible);
        drawTabs("Language");ImGui::Spacing();
#if defined(_WIN32)
        if(RetunedFrontend::RequestPortableMode) {
            ImGui::SeparatorText("Modo portable");
            if(RetunedFrontend::PortableModeActive) {
                ImGui::TextWrapped("El modo portable está activado. Los datos se guardan en la carpeta de usuario junto a la aplicación. Mueve la carpeta completa para conservarlos.");
            } else {
                ImGui::TextWrapped("Copia las partidas, los ajustes y los datos preparados a una carpeta de usuario junto a la aplicación. Los datos originales seguirán en AppData y las carpetas externas de texturas no se moverán.");
                ImGui::BeginDisabled(!RetunedFrontend::StartupVisible);
                if(ImGui::Button("Activar modo portable..."))ImGui::OpenPopup("¿Activar modo portable?");
                ImGui::EndDisabled();
                if(!RetunedFrontend::StartupVisible)ImGui::TextWrapped("Guarda la partida y reinicia la aplicación antes de cambiar el almacenamiento.");
                if(ImGui::BeginPopupModal("¿Activar modo portable?",nullptr,ImGuiWindowFlags_AlwaysAutoResize)) {
                    ImGui::TextUnformatted("La aplicación se cerrará, copiará y verificará tus datos, y después volverá a abrirse.\nCierra antes cualquier otra instancia de Ocarina ReTuned.\nCopiar paquetes grandes de texturas puede tardar varios minutos.");
                    if(ImGui::Button("Copiar datos y reiniciar")) {ImGui::CloseCurrentPopup();RetunedFrontend::RequestPortableMode();}
                    ImGui::SameLine();if(ImGui::Button("Cancelar"))ImGui::CloseCurrentPopup();
                    ImGui::EndPopup();
                }
            }
        }
#endif
#ifdef __ANDROID__
        RetunedFrontend::DrawAndroidRomPreparation();
#endif
        if(RetunedFrontend::RequestGamePreparation){
            ImGui::SeparatorText("Preparación del juego");
            ImGui::TextWrapped("Actualiza el juego preparado con tu ROM o los archivos locales verificados. Se conservarán las partidas, los ajustes y las texturas.");
            ImGui::BeginDisabled(!RetunedFrontend::StartupVisible);
            if(ImGui::Button("Actualizar preparación del juego"))RetunedFrontend::RequestGamePreparation();
            ImGui::EndDisabled();
            if(!RetunedFrontend::StartupVisible)ImGui::TextWrapped("Guarda la partida y vuelve a abrir la aplicación; después elige esta opción antes de empezar a jugar.");
        }
#ifdef __APPLE__
        ImGui::SeparatorText("Partidas de iCloud");
        bool cloudEnabled=RetunedSaveSyncEnabled();
        if(RetunedFrontend::Toggle("Sincronizar partidas con iCloud",&cloudEnabled))RetunedSaveSyncSetEnabled(cloudEnabled);
        char cloudStatus[384];RetunedSaveSyncStatus(cloudStatus,sizeof(cloudStatus));
        ImGui::TextWrapped("%s",cloudStatus);
        if(cloudEnabled && ImGui::Button("Sincronizar ahora"))RetunedSaveSyncRequest();
        if(RetunedSaveSyncConflict()) {
            ImGui::TextWrapped("Tus dispositivos tienen avances distintos. Se hará una copia de seguridad antes de reemplazar las partidas.");
            ImGui::BeginDisabled(!RetunedFrontend::StartupVisible);
            if(ImGui::Button("Usar las partidas de este dispositivo"))RetunedSaveSyncResolve(false);
            if(ImGui::Button("Usar las partidas de iCloud"))RetunedSaveSyncResolve(true);
            ImGui::EndDisabled();
            if(!RetunedFrontend::StartupVisible)ImGui::TextWrapped("Vuelve a la pantalla de inicio de la aplicación para elegir las partidas de forma segura.");
        }
        ImGui::TextWrapped("Solo se sincronizan las partidas. Los gráficos, controles y carpetas de texturas permanecen en este dispositivo.");
#endif
        auto config=Ship::Context::GetRawInstance()->GetConfig();
        RetunedFrontend::DrawPlatformDisplaySettings(config,RetunedFrontend::Toggle);
        ImGui::SeparatorText("Menú");
        ImGui::SliderFloat("Tamaño del menú",&RetunedFrontend::MenuSize,.8f,1.25f,"%.2fx");
        bool saveSize=ImGui::IsItemDeactivatedAfterEdit();
        if(ImGui::Button("Restablecer tamaño del menú")){RetunedFrontend::MenuSize=1.f;saveSize=true;}
        if(saveSize){config->SetFloat("Interface.Scale",RetunedFrontend::MenuSize);config->Save();}
        if(mobile && ImGui::CollapsingHeader("Estados de guardado"))drawTabs("Save states");
        break;
      }
      case SettingsPage::Controls:
        if(ImGui::CollapsingHeader("Opciones de control del juego")){drawTabs("Reframed controls");ImGui::Separator();}
        drawTabs("Controles");break;
      case SettingsPage::Touch:RetunedFrontend::DrawTouchSettings();break;
      case SettingsPage::Graphics:
#ifdef RETUNED_SWITCH_DEKO
        DrawSettingsSections({&GraphicsSettingsPanel::DrawMotionSettings});
        drawTabs("Camera");
        ImGui::TextWrapped("Switch output: 1280 x 720. Desktop effects and display modes are unavailable.");
        ImGui::SeparatorText("Texturas personalizadas");DrawTextureSettings();
#else
        if(!mobile)DrawPresetSelector();
        DrawSettingsSections({&GraphicsSettingsPanel::DrawMotionSettings});
        drawTabs("Camera");
        DrawSettingsSections({&GraphicsSettingsPanel::DrawDisplaySettings,&GraphicsSettingsPanel::DrawAntialiasingSettings});
        ImGui::SeparatorText("Texturas personalizadas");DrawTextureSettings();
#ifdef __ANDROID__
        RetunedFrontend::DrawAndroidGraphicsDriver();
#endif
        if(ImGui::CollapsingHeader("Iluminación")){
            std::vector<std::shared_ptr<GraphicsSettingsPanelTab>> lighting;
            for(const auto& tab:SnapshotPanelTabs())if(tab->Group() && std::string_view(tab->Group())==kLightingSettingsGroup)lighting.push_back(tab);
            DrawLightingTab(lighting);
        }
#endif
        break;
      case SettingsPage::Audio: {
        auto config=Ship::Context::GetRawInstance()->GetConfig();
        bool muted=Retuned::OutputMuted.load();
        if(RetunedFrontend::Toggle("Silenciar audio",&muted)){
            Retuned::OutputMuted=muted;config->SetBool("Audio.Muted",muted);config->Save();
        }
        float volume=Retuned::OutputVolume.load()*100.f;
        if(ImGui::SliderFloat("Volumen",&volume,0.f,100.f,"%.0f%%"))Retuned::OutputVolume=volume/100.f;
        if(ImGui::IsItemDeactivatedAfterEdit()){config->SetFloat("Audio.Volume",Retuned::OutputVolume.load());config->Save();}
        ImGui::TextWrapped("Controla todo el sonido del juego. El volumen del dispositivo se ajusta por separado.");
        break;
      }
      case SettingsPage::Hud: {
        ImGui::SeparatorText("Diálogos");
        auto config=Ship::Context::GetRawInstance()->GetConfig();
        int weight=config->GetString("Interface.DialogueFontWeight","bold")=="regular" ? 0 : 1;
        ImGui::BeginDisabled(!RetunedFrontend::DialogueFontChoicesAvailable);
        if(ImGui::Combo("Fuente de diálogo",&weight,"Normal\0Negrita\0")) {
            config->SetString("Interface.DialogueFontWeight",weight==0 ? "regular" : "bold");
            config->Save();
        }
        ImGui::EndDisabled();
        if(!RetunedFrontend::DialogueFontChoicesAvailable)
            ImGui::TextWrapped("Actualiza la configuración del juego para activar ambas fuentes de diálogo.");
        else if(RetunedFrontend::ActiveDialogueFontWeight!=(weight==0 ? "regular" : "bold"))
            ImGui::TextWrapped("Reinicia la aplicación para aplicar la fuente de diálogo. Guarda la partida antes.");
        else ImGui::TextWrapped("Las fuentes normal y negrita usan el mismo renderizado nítido.");
        ImGui::Separator();drawTabs("HUD");break;
      }
      case SettingsPage::QualityOfLife:
        ImGui::SeparatorText("Movimiento de Link");drawTabs("Quality of life");break;
      case SettingsPage::Cheats:RetunedFrontend::DrawCheats();break;
      case SettingsPage::Randomizer:RetunedFrontend::DrawRandomizerSettings();break;
      case SettingsPage::Mods:
#ifdef __ANDROID__
        RetunedFrontend::DrawAndroidMods();
#else
        ImGui::SeparatorText("Aspecto del personaje");
        if(RetunedFrontend::RequestPlayerModels) {
          ImGui::TextWrapped("Importa un archivo PAK del modelo de Link niño o adulto, o restaura el modelo original.");
          ImGui::BeginDisabled(!RetunedFrontend::StartupVisible);
          if(ImGui::Button("Importar PAK"))RetunedFrontend::RequestPlayerModels();
          ImGui::EndDisabled();
          if(!RetunedFrontend::StartupVisible)ImGui::TextWrapped("Guarda la partida y vuelve a abrir la aplicación para cambiar los modelos antes de jugar.");
        } else {
          ImGui::TextWrapped("Elige los archivos PAK de los modelos niño y adulto durante la preparación en el ordenador; después instala o copia aquí el juego preparado.");
        }
#endif
        break;
      case SettingsPage::About:
        ImGui::TextUnformatted("Ocarina ReTuned");ImGui::TextDisabled("Vista previa 0.6.6");
        ImGui::Spacing();ImGui::TextWrapped("Ocarina of Time 3D con el HUD de una sola pantalla de Reframed.");
        ImGui::SeparatorText("Colaboradores");
        ImGui::TextWrapped("Motor original: TriAevum, de coccofresco. Usa libultraship, SDL, Dear ImGui y MoltenVK en dispositivos Apple. Fuentes: Fira Sans, Fira Sans Condensed y Alegreya SC (licencia SIL Open Font).");
        break;
      case SettingsPage::SaveStates:drawTabs("Save states");break;
      case SettingsPage::SaveFiles:
#ifdef __ANDROID__
        RetunedFrontend::DrawAndroidSaveFiles();
#endif
        break;
      case SettingsPage::Advanced:DrawGrassSettings();ImGui::Separator();DrawMaterialsTab();break;
    }
    ImGui::PopItemWidth();ImGui::EndChild();
}
