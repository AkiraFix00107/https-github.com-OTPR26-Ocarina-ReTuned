// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "retuned_game_save.h"
#include <imgui.h>
namespace RetunedFrontend {
inline void DrawDualGameSave(bool dual, bool playing) {
    if (!dual || !playing) return;
    ImGui::BeginDisabled(!GameSave.Available());
    if (ImGui::Button("Guardar partida")) GameSave.Request();
    ImGui::EndDisabled();
    if (!GameSave.Available())
        ImGui::TextWrapped("Vuelve al juego para abrir el diálogo de guardado.");
    ImGui::Spacing();
}
}
