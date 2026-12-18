"""Install the blue unified menu and the shared Reframed option bridge."""
from pathlib import Path
import argparse,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reframed'))
from apply_native_port import edit

def apply(engine):
    source=Path(__file__).parent
    from apply_movement_stick import apply as apply_movement
    apply_movement(engine)
    runtime=engine/'tools/oot3d/native_game_runtime'
    gui=engine/'runtime/three_ds_recomp/src/fast/Fast3dGui.cpp'
    text=gui.read_text()
    marker='// ReTuned frontend is shared with the Switch OpenGL backend.\n#if defined(__SWITCH__)\n'
    if marker in text:
        start=text.index(marker);end=text.index('#endif',start)+len('#endif')
        text=text[:start]+text[start:end].replace('#if defined(__SWITCH__)\n','').replace('#endif','')+text[end:]
        gui.write_text(text)
    for path in (runtime/'oot3d_native_a32_window_setup.cpp',runtime/'oot3d_native_a32_window_frame.cpp',engine/'runtime/three_ds_recomp/src/fast/Fast3dGui.cpp'):
        seen=set();lines=[]
        for line in path.read_text().splitlines(keepends=True):
            if line.startswith('#include ') and 'retuned_' in line:
                if line in seen:continue
                seen.add(line)
            lines.append(line)
        path.write_text(''.join(lines))
    (runtime/'retuned_reframed_settings.h').write_text((source/'reframed_settings.h').read_text())
    (runtime/'retuned_ocarina_lifecycle.h').write_text((source/'ocarina_lifecycle.h').read_text())
    include=engine/'runtime/three_ds_recomp/include/fast/oot3d'
    (include/'retuned_blue_style.h').write_text((source/'blue_style.h').read_text())
    (include/'retuned_android_save_files.h').write_text((source.parents[1]/'tools/native/android/save_files_ui.h').read_text())
    graphics=engine/'runtime/three_ds_recomp/src/fast/oot3d/graphics_settings_window.cpp'
    from panel_staging import refresh_panel_draw
    refresh_panel_draw(engine)
    edit(graphics,'#include <algorithm>','#include <algorithm>\n#include <atomic>')
    edit(graphics,'#include <algorithm>','#include <algorithm>\n#include "fast/oot3d/retuned_android_save_files.h"')
    edit(graphics,'namespace Fast::Oot3d {','namespace Fast::Oot3d {\nnamespace { std::atomic<bool> UnifiedSettingsRequested{false}; std::atomic<bool> UnifiedSettingsToggleRequested{false}; }\nvoid RequestUnifiedSettings() { UnifiedSettingsRequested.store(true); }\nbool TakeUnifiedSettingsRequest() { return UnifiedSettingsRequested.exchange(false); }\nvoid RequestUnifiedSettingsToggle() { UnifiedSettingsToggleRequested.store(true); }\nbool TakeUnifiedSettingsToggleRequest() { return UnifiedSettingsToggleRequested.exchange(false); }')
    edit(include/'graphics_settings_window.h','void DrawDisplayConfirmation();','void DrawDisplayConfirmation();\nvoid RequestUnifiedSettings();\nbool TakeUnifiedSettingsRequest();\nvoid RequestUnifiedSettingsToggle();\nbool TakeUnifiedSettingsToggleRequest();')
    gui=engine/'runtime/three_ds_recomp/src/fast/Fast3dGui.cpp'
    edit(gui,'#include "fast/oot3d/graphics_settings_window.h"','#include "fast/oot3d/graphics_settings_window.h"\n#include "fast/oot3d/retuned_blue_style.h"')
    text=gui.read_text();start=text.index('    void Draw() override {',text.index('class Oot3dGraphicsSettingsWindow'));end=text.index('\n  protected:',start)
    text=text[:start]+(source/'gui_draw.cpp.inc').read_text()+text[end:];gui.write_text(text)
    edit(gui,'sdlEvent.key.keysym.scancode == SDL_SCANCODE_F1 &&','(sdlEvent.key.keysym.scancode == SDL_SCANCODE_F1 || sdlEvent.key.keysym.scancode == SDL_SCANCODE_AC_BACK ||\n                         (sdlEvent.key.keysym.scancode == SDL_SCANCODE_COMMA && (sdlEvent.key.keysym.mod & (KMOD_GUI|KMOD_CTRL)))) &&')
    setup=runtime/'oot3d_native_a32_window_setup.cpp'
    edit(setup,'#include "oot3d_native_a32_window_session.h"','#include "oot3d_native_a32_window_session.h"\n#include "retuned_reframed_settings.h"')
    edit(setup, '  if (!launch.TopScreenTextureOverridePackPath.empty()) {\n    const auto fontPath = launch.TopScreenTextureOverridePackPath.parent_path() / "font_coverage.zip";',
         '  {\n    const auto fontPath = launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed\n        ? launch.A32ProcessManifestPath.parent_path() / "font_coverage.zip"\n        : launch.TopScreenTextureOverridePackPath.parent_path() / "font_coverage.zip";')
    if 'hostConfig.OpenFrontendSettings =' not in setup.read_text():
        edit(setup,'  hostConfig.SystemLanguage = languageSettings->SystemId();','  hostConfig.OpenFrontendSettings = [] { Fast::Oot3d::RequestUnifiedSettings(); };\n  hostConfig.SystemLanguage = languageSettings->SystemId();')
    text=setup.read_text()
    text=re.sub(r'  if \(launch\.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed\)\n    for \(const auto\* page : \{[^\n]+\}\)\n      applicationSettingsTabs\.push_back\(std::make_shared<RetunedFrontend::Panel>\(page\)\);\n', '', text)
    marker='  // F1 order: the scene lights join Lighting > Lights & Shadows; then'
    registration='  if (launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed)\n    for (const auto* page : {"Camera", "Reframed controls", "HUD", "Quality of life"})\n      applicationSettingsTabs.push_back(std::make_shared<RetunedFrontend::Panel>(page));\n'
    assert marker in text
    setup.write_text(text.replace(marker,registration+marker,1))
    if 'RetunedFrontend::Current().Initialize(launch.A32ProcessManifestPath);' not in setup.read_text():
        edit(setup,'  context = Ship::Context::GetRawInstance();','  context = Ship::Context::GetRawInstance();\n  if (launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed) RetunedFrontend::Current().Initialize(launch.A32ProcessManifestPath);')
    frame=runtime/'oot3d_native_a32_window_frame.cpp'
    edit(frame,'#include "oot3d_native_a32_window_session.h"','#include "oot3d_native_a32_window_session.h"\n#include "retuned_reframed_settings.h"')
    edit(frame,'  const auto hidUpdate = hostServices.AdvanceHidToCurrentTick(',
         '  if (launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed) RetunedFrontend::Current().Apply(process);\n  const auto hidUpdate = hostServices.AdvanceHidToCurrentTick(')
    edit(runtime/'oot3d_native_a32_ctr_host.h','struct NativeA32CtrHostConfig {','struct NativeA32CtrHostConfig {\n    std::function<void()> OpenFrontendSettings;')
    edit(runtime/'oot3d_native_a32_ctr_host.cpp','    case 0x08: {','    case 0x7E: {\n        event.Name = "OpenFrontendSettings";\n        if (!mConfig.OpenFrontendSettings) return {NativeA32HostAction::Fault};\n        mConfig.OpenFrontendSettings();state.r[0]=kResultSuccess;event.Handled=true;\n        mSvcEvents.push_back(std::move(event));return {NativeA32HostAction::Resume};\n    }\n    case 0x08: {')
    controls_panel=runtime/'oot3d_native_controls_settings_panel.cpp'
    panel=controls_panel.read_text()
    body=panel.index('  void Draw() override {')
    marker='    ImGui::TextDisabled("Select a binding' if '    ImGui::TextDisabled("Select a binding' in panel else '    DrawProfile();'
    start=panel.index(marker,body)
    end=panel.index('    DrawBindingCapture();',start)
    panel=panel[:start]+(source/'controls_sections.cpp.inc').read_text()+panel[end:]
    start=panel.index('    if (mControlDraft != frameStartDraft)',body)
    end=panel.index('    DrawPersistence();',start)
    panel=panel[:start]+(source/'control_changes.cpp.inc').read_text()+panel[end:]
    start=panel.index('  void DrawBindings()');end=panel.index('  void DrawBindingGroup(',start)
    panel=panel[:start]+(source/'bindings_draw.cpp.inc').read_text()+panel[end:]
    start=panel.index('  void DrawBindingGroup(');end=panel.index('\n  void DrawAnalog()',start)
    panel=panel[:start]+(source/'binding_rows.cpp.inc').read_text()+panel[end:]
    controls_panel.write_text(panel)
    actions_before='''constexpr std::array<const char*, kNativeControlActionCount> kActionLabels{
    "Move forward", "Move backward", "Move left", "Move right",
    "A", "B", "X", "Y", "L", "R", "ZL", "ZR", "Select", "Start",
    "D-pad up", "D-pad down", "D-pad left", "D-pad right",
    "Gear page", "Map page", "Items page",
    "Look up", "Look down", "Look left", "Look right",
};'''
    actions_before_android=actions_before.replace('"Select", "Start"','"Inventory / pause", "Settings"')
    actions_after='''constexpr std::array<const char*, kNativeControlActionCount> kActionLabels{
    "Avanzar", "Retroceder", "Mover a la izquierda", "Mover a la derecha",
    "A", "B", "X", "Y", "L", "R", "ZL", "ZR", "Inventario / pausa", "Ajustes",
    "Cruceta arriba", "Cruceta abajo", "Cruceta izquierda", "Cruceta derecha",
    "Página de equipo", "Página del mapa", "Página de objetos",
    "Mirar arriba", "Mirar abajo", "Mirar a la izquierda", "Mirar a la derecha",
};'''
    panel=controls_panel.read_text()
    action_start=panel.index('constexpr std::array<const char*, kNativeControlActionCount> kActionLabels{')
    action_end=panel.index('};',action_start)+2
    current_actions=panel[action_start:action_end]
    if current_actions!=actions_after:
        if current_actions not in (actions_before,actions_before_android):
            raise ValueError('Native control action labels changed unexpectedly')
        panel=panel[:action_start]+actions_after+panel[action_end:]
        controls_panel.write_text(panel)
    groups_before='''constexpr std::array<BindingGroup, 5> kBindingGroups{{
    {"Movement", 0, 4}, {"Game buttons", 4, 14}, {"D-pad", 14, 18},
    {"Menu shortcuts", 18, 21}, {"Look directions", 21, 25},
}};'''
    groups_after='''constexpr std::array<BindingGroup, 5> kBindingGroups{{
    {"Movimiento", 0, 4}, {"Botones del juego", 4, 14}, {"Cruceta", 14, 18},
    {"Accesos directos del menú", 18, 21}, {"Direcciones de mirada", 21, 25},
}};'''
    edit(controls_panel,groups_before,groups_after)
    panel=controls_panel.read_text()
    control_labels=(
        ('return "Controls";','return "Controles";'),
        ('"Listen..."','"Escuchar..."'),
        ('"Find input..."','"Buscar entrada..."'),
        ('"TopScreen profile is not active"','"El perfil de pantalla superior no está activo"'),
        ('"Assign input"','"Asignar entrada"'),
        ('"Primary key"','"Tecla principal"'),
        ('"Alternate key"','"Tecla alternativa"'),
        ('"Mouse button"','"Botón del ratón"'),
        ('"Controller button"','"Botón del mando"'),
        ('"Release held inputs..."','"Suelta los controles que estés manteniendo..."'),
        ('"Press the input to assign..."','"Pulsa el control que quieras asignar..."'),
        ('"Presets..."','"Perfiles..."'),
        ('"Load control preset"','"Cargar perfil de control"'),
        ('"Replace bindings and device settings?"','"¿Reemplazar las asignaciones y la configuración de dispositivos?"'),
        ('"Apply preset"','"Aplicar perfil"'),
        ('"Keyboard"','"Teclado"'),
        ('"Mouse"','"Ratón"'),
        ('"Controller"','"Mando"'),
        ('"Capture mouse during gameplay"','"Capturar el ratón durante el juego"'),
        ('"Controller touchpad"','"Panel táctil del mando"'),
        ('"Touchpad index"','"Índice del panel táctil"'),
        ('"Active controller"','"Mando activo"'),
        ('"Automatic"','"Automático"'),
        ('"Configured controller (disconnected)"','"Mando configurado (desconectado)"'),
        ('" (model)"','" (modelo)"'),
        ('" | active"','" | activo"'),
        ('" | gyro"','" | giroscopio"'),
        ('" | accelerometer"','" | acelerómetro"'),
        ('" | touchpad"','" | panel táctil"'),
        ('"No SDL controller connected"','"No hay ningún mando SDL conectado"'),
        ('"No serial available: preference identifies the controller model."','"No hay número de serie; se usa la preferencia para identificar el modelo del mando."'),
        ('"No matching controls"','"No hay controles coincidentes."'),
        ('"Movement"','"Movimiento"'),
        ('"Movement stick"','"Stick de movimiento"'),
        ('"Movement dead zone"','"Zona muerta del movimiento"'),
        ('"Look dead zone"','"Zona muerta de la mirada"'),
        ('"Trigger dead zone"','"Zona muerta del gatillo"'),
        ('"Aim source"','"Origen del apuntado"'),
        ('"Mouse aim sensitivity"','"Sensibilidad del apuntado con ratón"'),
        ('"Right-stick aim speed"','"Velocidad de apuntado con el stick derecho"'),
        ('"Gyroscope sensitivity"','"Sensibilidad del giroscopio"'),
        ('"Accelerometer sensitivity"','"Sensibilidad del acelerómetro"'),
        ('"Invert native aim X"','"Invertir eje X del apuntado"'),
        ('"Invert native aim Y"','"Invertir eje Y del apuntado"'),
        ('"Free-camera source"','"Origen de la cámara libre"'),
        ('"Free-camera mouse sensitivity"','"Sensibilidad del ratón para la cámara libre"'),
        ('"Free camera disabled"','"Cámara libre desactivada"'),
        ('"Sensor samples: gyro %s | accelerometer %s"','"Muestras del sensor: giroscopio %s | acelerómetro %s"'),
        ('"received"','"recibidas"'),
        ('"unavailable"','"no disponibles"'),
        ('"Calibrate controller motion"','"Calibrar el movimiento del mando"'),
        ('"Cancel calibration"','"Cancelar calibración"'),
        ('"Waiting for a stationary controller"','"Esperando a que el mando permanezca quieto"'),
        ('"Reset motion calibration"','"Restablecer calibración de movimiento"'),
        ('"Motion calibration reset"','"Calibración de movimiento restablecida"'),
        ('"Calibrate with the controller still in its neutral aiming position."','"Calibra con el mando quieto y en la posición neutra de apuntado."'),
        ('"Save controls"','"Guardar controles"'),
        ('"Saved"','"Guardado"'),
        ('"Revert changes"','"Descartar cambios"'),
        ('"Restored saved controls"','"Se restauraron los controles guardados"'),
        ('"Restore saved bindings, camera and shortcuts. HUD layout is unchanged."','"Restaura las asignaciones, la cámara y los accesos directos guardados. No cambia la distribución del HUD."'),
        ('"Unsaved changes"','"Cambios sin guardar"'),
        ('"No pending changes"','"No hay cambios pendientes"'),
        ('"Live preview"','"Vista previa en vivo"'),
        ('ImGui::Button("Cancel"','ImGui::Button("Cancelar"'),
    )
    for before,after in control_labels:
        if before in panel:
            panel=panel.replace(before,after)
        elif after not in panel:
            raise ValueError('Spanish controls-label context changed: '+before)
    controls_panel.write_text(panel)
    widgets=runtime/'oot3d_control_settings_widgets.h'
    for before,after in (
        ('return "Unassigned";','return "Sin asignar";'),
        ('return "Keyboard + mouse";','return "Teclado + ratón";'),
        ('return "Look direction keys";','return "Teclas de dirección de la mirada";'),
        ('return "Controller gyro + accelerometer";','return "Giroscopio y acelerómetro del mando";'),
    ):
        edit(widgets,before,after)
    edit(widgets,'    std::string result(name);','''    if (std::strcmp(name, "keyboard") == 0) return "Teclado";
    if (std::strcmp(name, "controller") == 0) return "Mando";
    if (std::strcmp(name, "custom") == 0) return "Personalizado";
    if (std::strcmp(name, "disabled") == 0) return "Desactivado";
    if (std::strcmp(name, "digital_look") == 0) return "Mirada con teclas";
    if (std::strcmp(name, "mouse") == 0) return "Ratón";
    if (std::strcmp(name, "right_stick") == 0) return "Stick derecho";
    if (std::strcmp(name, "left_stick") == 0) return "Stick izquierdo";
    if (std::strcmp(name, "left") == 0) return "Izquierda";
    if (std::strcmp(name, "right") == 0) return "Derecha";
    if (std::strcmp(name, "middle") == 0) return "Central";
    if (std::strcmp(name, "back") == 0) return "Atrás";
    if (std::strcmp(name, "forward") == 0) return "Adelante";
    if (std::strcmp(name, "guide") == 0) return "Guía";
    if (std::strcmp(name, "start") == 0) return "Inicio";
    if (std::strcmp(name, "controller_gyroscope") == 0) return "Giroscopio del mando";
    if (std::strcmp(name, "controller_accelerometer") == 0) return "Acelerómetro del mando";
    if (std::strcmp(name, "automatic") == 0) return "Automático";
    if (std::strcmp(name, "escape") == 0) return "Escape";
    if (std::strcmp(name, "backspace") == 0) return "Retroceso";
    if (std::strcmp(name, "enter") == 0) return "Intro";
    if (std::strcmp(name, "control") == 0) return "Control";
    if (std::strcmp(name, "shift") == 0 || std::strcmp(name, "right_shift") == 0) return "Mayús";
    if (std::strcmp(name, "alt") == 0) return "Alt";
    if (std::strcmp(name, "space") == 0) return "Espacio";
    if (std::strcmp(name, "unbound") == 0) return "Sin asignar";
    if (std::strcmp(name, "left_shoulder") == 0) return "Botón superior izquierdo";
    if (std::strcmp(name, "right_shoulder") == 0) return "Botón superior derecho";
    if (std::strcmp(name, "dpad_up") == 0) return "Cruceta arriba";
    if (std::strcmp(name, "dpad_down") == 0) return "Cruceta abajo";
    if (std::strcmp(name, "dpad_left") == 0) return "Cruceta izquierda";
    if (std::strcmp(name, "dpad_right") == 0) return "Cruceta derecha";
    std::string result(name);''')
    for styled in (controls_panel,graphics):
        text=styled.read_text()
        if '#include "fast/oot3d/retuned_blue_style.h"' not in text:
            text='#include "fast/oot3d/retuned_blue_style.h"\n'+text
        styled.write_text(text.replace('ImGui::Checkbox(', 'RetunedFrontend::Toggle('))
    fonts=source.parents[1]/'resources/fonts/interface'
    faces={'InterfaceFont':'FiraSans-Regular.ttf','InterfaceBold':'FiraSans-Bold.ttf',
           'InterfaceHeading':'FiraSansCondensed-Regular.ttf','InterfaceHeadingBold':'FiraSansCondensed-Bold.ttf',
           'InterfaceDisplay':'AlegreyaSC-Regular.ttf'}
    font_header=include/'retuned_interface_font.h'
    font_header.write_text('#pragma once\nnamespace RetunedFrontend {\n'+''.join(
        'inline unsigned char '+symbol+'[] = {'+','.join(str(byte) for byte in (fonts/name).read_bytes())+'};\n'
        for symbol,name in faces.items())+'}\n')
    gui_core=engine/'runtime/three_ds_recomp/src/ship/window/gui/Gui.cpp'
    edit(gui_core,'#include "ship/window/gui/Gui.h"','#include "ship/window/gui/Gui.h"\n#include "fast/oot3d/retuned_interface_font.h"\n#include "fast/oot3d/retuned_interface_metrics.h"')
    edit(gui_core,'    mImGuiIo->Fonts->AddFontDefault();',
         '    ImFontConfig interfaceFont; interfaceFont.FontDataOwnedByAtlas=false;\n    interfaceFont.OversampleH=2; interfaceFont.OversampleV=2;\n    mImGuiIo->Fonts->AddFontFromMemoryTTF(RetunedFrontend::InterfaceFont,sizeof(RetunedFrontend::InterfaceFont),RetunedFrontend::InterfaceFontPixels(),&interfaceFont);\n    mImGuiIo->FontGlobalScale=RetunedFrontend::InterfaceFontScale();')
    edit(gui_core,'                                                          &iconsConfig, sIconsRanges);',
         '                                                          &iconsConfig, sIconsRanges);\n    RetunedFrontend::InterfaceBoldFont=mImGuiIo->Fonts->AddFontFromMemoryTTF(RetunedFrontend::InterfaceBold,sizeof(RetunedFrontend::InterfaceBold),RetunedFrontend::InterfaceFontPixels(),&interfaceFont);')
    extra_fonts='\n'.join('    RetunedFrontend::'+pointer+'=mImGuiIo->Fonts->AddFontFromMemoryTTF(RetunedFrontend::'+symbol+',sizeof(RetunedFrontend::'+symbol+'),RetunedFrontend::InterfaceFontPixels(),&interfaceFont);'
        for pointer,symbol in (('InterfaceHeadingFont','InterfaceHeading'),('InterfaceHeadingBoldFont','InterfaceHeadingBold'),('InterfaceDisplayFont','InterfaceDisplay')))
    if 'RetunedFrontend::InterfaceHeadingFont=' not in gui_core.read_text():
        line='    RetunedFrontend::InterfaceBoldFont=mImGuiIo->Fonts->AddFontFromMemoryTTF(RetunedFrontend::InterfaceBold,sizeof(RetunedFrontend::InterfaceBold),RetunedFrontend::InterfaceFontPixels(),&interfaceFont);'
        edit(gui_core,line,line+'\n'+extra_fonts)
    edit(gui_core,'    float baseFontSize = 13.0f;','    float baseFontSize = RetunedFrontend::InterfaceFontPixels();')
    (include/'retuned_texture_aliases.h').write_text((source/'texture_aliases.h').read_text())
    (runtime/'retuned_load_texture_aliases.h').write_text((source/'load_texture_aliases.h').read_text())
    texture_header=engine/'runtime/three_ds_recomp/include/oot3d/renderer/azahar_texture_pack.h'
    texture_cpp=engine/'runtime/three_ds_recomp/src/fast/oot3d/azahar_texture_pack.cpp'
    edit(texture_header,'#pragma once','#pragma once\n#include "fast/oot3d/retuned_texture_aliases.h"')
    edit(texture_header,'    void Configure(AzaharTexturePackConfiguration configuration);','    void Configure(AzaharTexturePackConfiguration configuration);\n    void SetHashAliases(std::vector<TextureHashAlias> aliases);')
    edit(texture_cpp,'    void Configure(AzaharTexturePackConfiguration configuration) {',
         '    void SetHashAliases(std::vector<TextureHashAlias> aliases) {\n        std::scoped_lock lock(mMutex);\n        if(mHashAliases==aliases)return;\n        mHashAliases=std::move(aliases);\n        if(mConfigured)RequestRebuildLocked();\n    }\n    void Configure(AzaharTexturePackConfiguration configuration) {')
    edit(texture_cpp,'    PackState mPack;','    PackState mPack;\n    std::vector<TextureHashAlias> mHashAliases;')
    edit(texture_cpp,'            index = IndexTexturePack(loadDirectory, pack, unsupported, materials, &error);',
         '            index = IndexTexturePack(loadDirectory, pack, unsupported, materials, &error);\n            {std::scoped_lock lock(mMutex);ApplyTextureHashAliases(index,mHashAliases,pack.UseNewHash);}')
    edit(texture_cpp,'void AzaharTexturePackRuntime::Reload() {',
         'void AzaharTexturePackRuntime::SetHashAliases(std::vector<TextureHashAlias> aliases) { mImpl->SetHashAliases(std::move(aliases)); }\n\nvoid AzaharTexturePackRuntime::Reload() {')
    if '#include "retuned_load_texture_aliases.h"' not in setup.read_text():
        setup.write_text('#include "retuned_load_texture_aliases.h"\n'+setup.read_text())
    edit(setup,'  hostConfig.WritableHidSharedMemory = launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed;',
         '  if(launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed)RetunedFrontend::LoadTextureAliases(launch.A32ProcessManifestPath);\n  hostConfig.WritableHidSharedMemory = launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed;')
    (include/'retuned_tab_hints.h').write_text((source/'tab_hints.h').read_text())
    (include/'retuned_settings_button.h').write_text((source/'settings_button.h').read_text())
    edit(frame,'#include "retuned_reframed_settings.h"','#include "retuned_reframed_settings.h"\n#include "fast/oot3d/retuned_settings_button.h"')
    edit(gui,'#include "fast/oot3d/retuned_blue_style.h"','#include "fast/oot3d/retuned_blue_style.h"\n#include "fast/oot3d/retuned_tab_hints.h"')
    if 'RetunedFrontend::DrawTabHints();' not in gui.read_text():
        edit(gui,'void Fast3dGui::DrawMenu() {\n    Ship::Gui::DrawMenu();',
             'void Fast3dGui::DrawMenu() {\n    Ship::Gui::DrawMenu();\n    if(!GetAnyGuiWindowVisible())RetunedFrontend::DrawTabHints();')
    host=runtime/'oot3d_native_a32_ctr_host.cpp'
    edit(runtime/'oot3d_native_a32_ctr_host.h','    std::function<void()> OpenFrontendSettings;','    std::function<void()> OpenFrontendSettings;\n    std::function<void()> PublishPauseTabHints;')
    if '#include "fast/oot3d/retuned_tab_hints.h"' not in setup.read_text():
        setup.write_text('#include "fast/oot3d/retuned_tab_hints.h"\n'+setup.read_text())
    edit(setup,'  hostConfig.OpenFrontendSettings = [] { Fast::Oot3d::RequestUnifiedSettings(); };','  hostConfig.OpenFrontendSettings = [] { Fast::Oot3d::RequestUnifiedSettings(); };\n  hostConfig.PublishPauseTabHints = [] { RetunedFrontend::PublishTabHints(); };')
    edit(host,'    case 0x7E: {','    case 0x7D: {\n        if(mConfig.PublishPauseTabHints)mConfig.PublishPauseTabHints();state.r[0]=kResultSuccess;\n        event.Name="ShowPauseTabHints";event.Handled=true;mSvcEvents.push_back(std::move(event));\n        return {NativeA32HostAction::Resume};\n    }\n    case 0x7E: {')
    edit(runtime/'oot3d_native_a32_window_session.h','  bool quickSaveKeyWasDown', '  bool reframedSettingsHeld=false;\n  bool quickSaveKeyWasDown')
    edit(frame,'  if (physicalInputFrame.Exit || devLabQuit) {',
         '  if(launch.UiProfile == Oot3dNativeGame::Oot3dUiProfile::Reframed) {\n    const auto settingsButton=Oot3dNativeGame::NativeA32HidButtonMask(Oot3dNativeGame::NativeA32HidButton::Start);\n    if(RetunedFrontend::RouteSettingsButton(physicalInputFrame.Hid.Buttons,settingsButton,reframedSettingsHeld,\n        controlConfigRuntime->BindingCaptureStatus().Phase != ThreeDsRecomp::Input::BindingCapturePhase::Idle &&\n        controlConfigRuntime->BindingCaptureStatus().Phase != ThreeDsRecomp::Input::BindingCapturePhase::Cancelled))Fast::Oot3d::RequestUnifiedSettingsToggle();\n  }\n  if (physicalInputFrame.Exit || devLabQuit) {')
    window_input=runtime/'oot3d_native_a32_window_input.cpp'
    edit(window_input,'  ThreeDsRecomp::Input::SampleSdlController(',
         '  if(hostGuiVisible) {\n    const auto index=static_cast<size_t>(NativeControlAction::Start);\n    host.Actions[index]=ThreeDsRecomp::Input::IsHostBindingHeld(config.Bindings[index],enabledDevices,rawButtonSource);\n  }\n\n  ThreeDsRecomp::Input::SampleSdlController(')
    controls=runtime/'oot3d_native_control_config.cpp'
    edit(controls,'SetKeyboardBinding(config, NativeControlAction::Select,\n                     NativeKeyboardKey::Tab, NativeKeyboardKey::Backspace);\n  SetKeyboardBinding(config, NativeControlAction::Start,\n                     NativeKeyboardKey::Enter);','SetKeyboardBinding(config, NativeControlAction::Select,\n                     NativeKeyboardKey::Enter);\n  SetKeyboardBinding(config, NativeControlAction::Start,\n                     NativeKeyboardKey::Tab, NativeKeyboardKey::Backspace);')
    edit(controls,'SetGamepadBinding(config, NativeControlAction::Select,\n                    NativeGamepadButton::Back);\n  SetGamepadBinding(config, NativeControlAction::Start,\n                    NativeGamepadButton::Start);','SetGamepadBinding(config, NativeControlAction::Select,\n                    NativeGamepadButton::Start);\n  SetGamepadBinding(config, NativeControlAction::Start,\n                    NativeGamepadButton::Back);')

    from apply_product_identity import apply as apply_identity
    apply_identity(engine)

    from apply_mobile_frontend import apply as apply_mobile
    apply_mobile(engine)
    bootstrap=engine/'tools/oot3d/native_game_runtime/oot3d_native_game_bootstrap.cpp'
    edit(bootstrap,'launch.Host.ApplicationName = "TriAevum \\xE2\\x80\\x94 Echoes of Time";',
         'launch.Host.ApplicationName = "Ocarina ReTuned: Edicion Gama Baja (Vulkan 1.1 / Mali)";')
    import sys
    sys.path.insert(0,str(source.parents[1]/"tools/native/apple"))
    from apply_save_sync import apply as apply_save_sync
    apply_save_sync(engine)
    sys.path.insert(0,str(source.parents[1]/"tools/native/setup"))
    from apply_setup import apply as apply_setup
    apply_setup(engine)
    from apply_graphics_settings_trace import apply as apply_graphics_trace
    apply_graphics_trace(engine)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('engine',type=Path);apply(p.parse_args().engine)
