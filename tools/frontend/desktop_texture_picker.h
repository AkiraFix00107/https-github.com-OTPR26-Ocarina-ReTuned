// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "retuned_desktop_folder_model.h"
#include <imgui.h>
#include <cstdio>

namespace RetunedFrontend {
inline bool DrawDesktopTexturePicker(std::string& selected) {
    using namespace DesktopFolders;
    static Browser browser;
    static char location[32768]{};
    const auto open = [&](const fs::path& path) {
        browser.Open(path);
        std::snprintf(location, sizeof(location), "%s", Text(browser.directory).c_str());
    };
    if (ImGui::Button("Elegir carpeta de texturas")) {
        browser.Begin(selected);
        open(browser.directory);
        ImGui::OpenPopup("Carpeta de texturas");
    }
    bool changed = false;
    const auto available = ImGui::GetIO().DisplaySize;
    ImGui::SetNextWindowSize({std::min(720.f, available.x * .9f),
                              std::min(520.f, available.y * .9f)}, ImGuiCond_Appearing);
    if (ImGui::BeginPopupModal("Carpeta de texturas", nullptr, ImGuiWindowFlags_NoSavedSettings)) {
        ImGui::TextWrapped("Elige el paquete de texturas extraído. Se incluyen las subcarpetas.");
        ImGui::SetNextItemWidth(-70.f);
        bool go = ImGui::InputText("##location", location, sizeof(location), ImGuiInputTextFlags_EnterReturnsTrue);
        ImGui::SameLine();
        go = ImGui::Button("Ir") || go;
        if (go) open(Path(location));
        if (ImGui::Button("Inicio")) open(Home());
        ImGui::SameLine();
        if (ImGui::Button("Carpeta superior")) open(browser.directory.parent_path());
        ImGui::SameLine();
        if (ImGui::BeginCombo("##drives", "Unidades")) {
            for (const auto& root : Roots())
                if (ImGui::Selectable(Text(root).c_str())) open(root);
            ImGui::EndCombo();
        }
        if (!browser.listing.error.empty()) ImGui::TextWrapped("%s", browser.listing.error.c_str());
        if (browser.listing.truncated) ImGui::TextWrapped("Carpeta grande: introduce una ruta o elige una subcarpeta.");
        ImGui::BeginChild("Folders", {0, -ImGui::GetFrameHeightWithSpacing() * 2.f}, true);
        fs::path enter;
        for (const auto& folder : browser.listing.directories) {
            ImGui::PushID(Text(folder).c_str());
            if (ImGui::Selectable(Text(folder.filename()).c_str())) enter = folder;
            ImGui::PopID();
        }
        ImGui::EndChild();
        if (!enter.empty()) open(enter);
        ImGui::BeginDisabled(!browser.CanSelect());
        if (ImGui::Button("Seleccionar esta carpeta")) {
            selected = Text(browser.directory);
            changed = true;
            ImGui::CloseCurrentPopup();
        }
        ImGui::EndDisabled();
        ImGui::SameLine();
        if (ImGui::Button("Cancelar")) ImGui::CloseCurrentPopup();
        ImGui::EndPopup();
    }
    return changed;
}
}
