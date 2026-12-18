    if(RetunedFrontend::MobileSettingsPlatform()) {
        bool changed=RetunedFrontend::Toggle("Usar texturas personalizadas",&settings.LoadCustomTextures);
#if defined(__ANDROID__)
        const char* memoryMode=settings.AdaptiveTextureMemory?"Automática":"Desactivada";
        if(ImGui::BeginCombo("Memoria de texturas adaptable",memoryMode)) {
            if(ImGui::Selectable("Automática",settings.AdaptiveTextureMemory)) {
                settings.AdaptiveTextureMemory=true;changed=true;
            }
            if(ImGui::Selectable("Desactivada",!settings.AdaptiveTextureMemory)) {
                settings.AdaptiveTextureMemory=false;changed=true;
            }
            ImGui::EndCombo();
        }
        ImGui::TextWrapped("La opción automática reduce el uso de memoria en dispositivos con poca RAM. Desactivada, las texturas no tienen límite de caché.");
#endif
        auto& folders=RetunedFrontend::TextureFolders;
        if(folders.TakeSelection){
            const auto selected=folders.TakeSelection();
            if(!selected.empty()){settings.LoadDirectory=selected;settings.LoadCustomTextures=true;changed=true;}
        }
        if(folders.Choose && ImGui::Button("Elegir carpeta de texturas"))folders.Choose();
        if(folders.Status){const auto message=folders.Status();if(!message.empty())ImGui::TextWrapped("%s",message.c_str());}
        if(RetunedFrontend::TelevisionPlatform())
            ImGui::TextWrapped("Usa el paquete de texturas incluido en esta instalación, también en sus subcarpetas. Para cambiarlo en Apple TV, inclúyelo al preparar y firmar la aplicación.");
        else ImGui::TextWrapped("Busca en la carpeta seleccionada y en todas sus subcarpetas. Puedes cambiarla antes o durante la partida.");
        auto& packs=::Oot3d::Renderer::AzaharTexturePackRuntime::Instance();
        if(ImGui::Button("Recargar texturas"))packs.Reload();
        const auto status=packs.Snapshot();
        if(status.IndexPending)ImGui::TextWrapped("Buscando texturas...");
        else if(status.IndexedTextures==0)ImGui::TextWrapped(folders.Choose?"No se encontraron texturas. Elige una carpeta.":"No se encontró ningún paquete de texturas.");
        else ImGui::TextWrapped("%zu texturas disponibles; %zu cargadas",status.IndexedTextures,status.LoadedTextures);
        if(status.PendingLoads)ImGui::Text("Cargando: %zu",status.PendingLoads);
        if(status.FailedLoads)ImGui::Text("No se pudieron cargar: %zu",status.FailedLoads);
        if(!status.LastError.empty())ImGui::TextWrapped("%s",status.LastError.c_str());
        return changed;
    }
