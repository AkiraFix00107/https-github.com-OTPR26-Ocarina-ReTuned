// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
namespace RetunedFrontend {
enum class SettingsPage { General, Controls, Touch, Graphics, Audio, Hud, QualityOfLife, About, SaveStates, Advanced, SaveFiles, Mods, Cheats, Randomizer };
struct SettingsCategory { SettingsPage Page; const char* Label; const char* Description; };
inline constexpr std::array SettingsCategories{
 SettingsCategory{SettingsPage::General,"General","Personaliza Ocarina ReTuned para tu pantalla."},
 SettingsCategory{SettingsPage::Controls,"Controles","Configura el mando y los controles del juego."},
 SettingsCategory{SettingsPage::Touch,"Pantalla táctil","Ajusta los controles táctiles y los iconos de objetos."},
 SettingsCategory{SettingsPage::Graphics,"Gráficos","Rendimiento, cámara, resolución y texturas personalizadas."},
 SettingsCategory{SettingsPage::Audio,"Sonido","Audio y volumen."},
 SettingsCategory{SettingsPage::Hud,"HUD","Ajusta el HUD y conserva la distribución elegida."},
 SettingsCategory{SettingsPage::QualityOfLife,"Comodidad","Pequeños ajustes para una aventura más cómoda."},
 SettingsCategory{SettingsPage::Cheats,"Trucos","Trucos opcionales para recursos e inventario."},
 SettingsCategory{SettingsPage::Mods,"Modelos","Aspecto del personaje y modelos importados."},
 SettingsCategory{SettingsPage::Randomizer,"Aleatorizador","Configura una aventura aleatoria y consulta la semilla actual."},
 SettingsCategory{SettingsPage::About,"Acerca de","Información sobre Ocarina ReTuned y sus colaboradores."},
 SettingsCategory{SettingsPage::SaveStates,"Estados de guardado","Administra los estados de guardado."},
 SettingsCategory{SettingsPage::Advanced,"Avanzado","Opciones adicionales de renderizado."},
 SettingsCategory{SettingsPage::SaveFiles,"Partidas","Importa, exporta y elige una carpeta para las partidas."}
};
inline constexpr bool CategoryVisible(SettingsPage page,bool mobile,bool touch,bool randomizer=false) {
 if(page==SettingsPage::Randomizer)return randomizer;
 if(page==SettingsPage::SaveFiles){
#ifdef __ANDROID__
 return true;
#else
 return false;
#endif
 }
#ifdef RETUNED_SWITCH_DEKO
 if(page==SettingsPage::Touch||page==SettingsPage::Advanced)return false;
#endif
 if(page==SettingsPage::Touch)return touch;
 if(page==SettingsPage::SaveStates||page==SettingsPage::Advanced)return !mobile;
 return true;
}
}
