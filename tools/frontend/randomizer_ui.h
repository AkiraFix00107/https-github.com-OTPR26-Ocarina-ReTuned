// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "retuned_frontend_state.h"
#include "fast/oot3d/graphics_settings_window.h"
#include <algorithm>
#include <imgui.h>
#include "ship/Context.h"
#include "ship/config/Config.h"

namespace RetunedFrontend {
inline void LoadRandomizerPreferences() {
    static bool loaded = false;
    if (loaded) return;
    auto config = Ship::Context::GetRawInstance()->GetConfig();
    const auto seed = config->GetString("Randomizer.DraftSeed", "");
    std::copy_n(seed.data(), std::min(seed.size(), RandomizerMenu.SeedInput.size()-1), RandomizerMenu.SeedInput.data());
    RandomizerMenu.SelectedAtStartup = config->GetBool("Randomizer.SelectedAtStartup", false);
    loaded = true;
}
inline void SaveRandomizerPreferences() {
    auto config = Ship::Context::GetRawInstance()->GetConfig();
    config->SetString("Randomizer.DraftSeed", RandomizerMenu.SeedInput.data());
    config->SetBool("Randomizer.SelectedAtStartup", RandomizerMenu.SelectedAtStartup);
    config->Save();
}
inline void DrawRandomizerRules() {
    ImGui::TextUnformatted("Aventura original");
    ImGui::TextWrapped("Lógica sin glitches. Empieza como Link niño. Mazmorras y entradas originales. Las canciones y tiendas no cambian. Las llaves permanecen en sus mazmorras.");
}
inline void DrawRandomizerSettings() {
    LoadRandomizerPreferences();
    auto& menu = RandomizerMenu;
    if (!menu.Available()) {
        ImGui::TextWrapped("El aleatorizador no está disponible en este juego preparado.");
        return;
    }
    ImGui::SeparatorText("Próxima partida aleatoria");
    ImGui::TextWrapped("Estos ajustes solo se aplican al crear una partida aleatoria nueva.");
    ImGui::BeginDisabled(menu.Busy || menu.TransferBusy);
    ImGui::InputText("Semilla", menu.SeedInput.data(), menu.SeedInput.size());
    if (ImGui::IsItemDeactivatedAfterEdit()) SaveRandomizerPreferences();
    ImGui::EndDisabled();
    ImGui::TextDisabled("Déjalo en blanco para generar una semilla nueva.");
    ImGui::SeparatorText("Reglas");
    DrawRandomizerRules();
    if (menu.ActiveSlot >= 0) {
        ImGui::SeparatorText("Partida actual");
        ImGui::Text("Espacio aleatorio %d", menu.ActiveSlot + 1);
        ImGui::TextWrapped("Semilla: %s", menu.ActiveSeed.c_str());
        ImGui::TextDisabled("Esta partida conserva las reglas con las que se creó.");
    }
    if (!menu.Status.empty()) ImGui::TextWrapped("%s", menu.Status.c_str());
    if (!menu.TransferStatus.empty()) ImGui::TextWrapped("%s", menu.TransferStatus.c_str());
}
inline void DrawRandomizerSlots(float inset) {
    auto& menu = RandomizerMenu;
    if (!menu.SlotsVisible || !menu.Available()) return;
    if (ImGui::BeginChild("Randomizer games", {-inset, -ImGui::GetFontSize()*2-inset}, ImGuiChildFlags_NavFlattened)) {
        ImGui::SeparatorText("Aleatorizador");
        for (unsigned i = 0; i < menu.Slots.size(); ++i) {
            const auto& slot = menu.Slots[i];
            ImGui::PushID(static_cast<int>(i));
            ImGui::Separator();
            ImGui::Text("Espacio %u", i + 1);
            if (slot.Status == RandomizerSlotStatus::Empty) {
                ImGui::BeginDisabled(!menu.CanCreate(i, StartupVisible));
                if(menu.FocusSlots) {ImGui::SetKeyboardFocusHere();menu.FocusSlots=false;}
                if (ImGui::Button("Nueva partida aleatoria")) menu.Create(i, menu.SeedInput.data());
                if(menu.ChooseImport) {
                    ImGui::SameLine();
                    if(ImGui::Button("Importar partida"))menu.ChooseImport(i);
                }
                ImGui::EndDisabled();
            } else if (slot.Status == RandomizerSlotStatus::Ready) {
                ImGui::TextWrapped("Seed: %s", slot.Seed.c_str());
                ImGui::BeginDisabled(!menu.CanStart(i, StartupVisible));
                if(menu.FocusSlots) {ImGui::SetKeyboardFocusHere();menu.FocusSlots=false;}
                if (ImGui::Button("Continuar")) menu.Start(i);
                if(menu.ChooseExport) {
                    ImGui::SameLine();
                    if(ImGui::Button("Exportar partida"))menu.ChooseExport(i);
                }
                ImGui::EndDisabled();
            } else ImGui::TextWrapped("%s", slot.Message.c_str());
            ImGui::PopID();
        }
        if (!menu.Status.empty()) ImGui::TextWrapped("%s", menu.Status.c_str());
    if (!menu.TransferStatus.empty()) ImGui::TextWrapped("%s", menu.TransferStatus.c_str());
        ImGui::Separator();
        ImGui::BeginDisabled(menu.Busy || menu.TransferBusy);
        if (ImGui::Button("Ajustes del aleatorizador")) {
            RequestedSettingsPage = static_cast<int>(SettingsPage::Randomizer);
            menu.SlotsVisible = false;
            Fast::Oot3d::RequestUnifiedSettings();

        }
        ImGui::SameLine();
        if (ImGui::Button("Volver") || ImGui::IsKeyPressed(ImGuiKey_Escape, false) ||
            ImGui::IsKeyPressed(ImGuiKey_GamepadFaceRight, false)) menu.SlotsVisible = false;
        ImGui::EndDisabled();
    }
    ImGui::EndChild();
    if(menu.DrawTransfer)menu.DrawTransfer();
}
}
