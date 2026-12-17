"""Keep mobile settings focused on controls the fullscreen app can apply."""
from pathlib import Path
from apply_native_port import edit

def apply(engine):
    engine=Path(engine)
    graphics=engine/'runtime/three_ds_recomp/src/fast/oot3d'
    runtime=engine/'tools/oot3d/native_game_runtime'
    def header(path):
        marker='#include "fast/oot3d/retuned_interface_metrics.h"'
        if marker not in path.read_text():path.write_text(marker+'\n'+path.read_text())
    display=graphics/'graphics_settings_display_panel.cpp';header(display)
    s=display.read_text()
    if '// Desktop display controls' not in s:
        start=s.index('    const auto observed =')
        end=s.index('    if (!mRenderScaleEditing)',start)
        s=s[:start]+'    // Desktop display controls\n    if(!RetunedFrontend::MobileSettingsPlatform()) {\n'+s[start:end]+'    }\n'+s[end:]
        s=s.replace('    changed |= ImGui::Checkbox("VSync", &settings.VSync);','    if(!RetunedFrontend::MobileSettingsPlatform())changed |= ImGui::Checkbox("VSync", &settings.VSync);')
        display.write_text(s)
    def translate(path, labels):
        text=path.read_text()
        for before,after in labels:
            if before in text:
                text=text.replace(before,after)
            elif after not in text:
                raise ValueError('Spanish graphics-label context changed: '+before)
        path.write_text(text)
    translate(display,(
        ('ImGui::SeparatorText("Screen")','ImGui::SeparatorText("Pantalla")'),
        ('"Output framebuffer: %u x %u (%.3f:1)"','"Framebuffer de salida: %u x %u (%.3f:1)"'),
        ('"Scene image: %u x %u (%.2fx)"','"Imagen de escena: %u x %u (%.2fx)"'),
        ('"Windowed"','"En ventana"'),
        ('"Borderless"','"Sin bordes"'),
        ('"Exclusive fullscreen"','"Pantalla completa exclusiva"'),
        ('"Window mode"','"Modo de ventana"'),
        ('"Requested resolution"','"Resolución solicitada"'),
        ('"Output resolution"','"Resolución de salida"'),
        ('" (custom)"','" (personalizada)"'),
        ('"Borderless uses the desktop resolution."','"El modo sin bordes usa la resolución del escritorio."'),
        ('ImGui::Checkbox("VSync"','ImGui::Checkbox("Sincronización vertical (VSync)"'),
        ('ImGui::SeparatorText("Motion and camera")','ImGui::SeparatorText("Movimiento y cámara")'),
        ('"Original 30 FPS"','"Original: 30 FPS"'),
        ('"Interpolated 2x (60 FPS)"','"Interpolados 2x (60 FPS)"'),
        ('"Interpolated 3x (90 FPS)"','"Interpolados 3x (90 FPS)"'),
        ('"Uncapped"','"Sin límite"'),
        ('"Frame rate"','"Frecuencia de fotogramas"'),
        ('"Global scene FOV"','"Campo de visión global de la escena"'),
        ('"Extended draw distance"','"Ampliar distancia de dibujado"'),
        ('"Draws and updates actors up to 5x farther, spawns bush, rock and tree groups farther "',
         '"Dibuja y actualiza actores hasta 5 veces más lejos, genera grupos de arbustos, rocas y árboles "'),
        ('"away and removes the Kokiri fade. Distant actors keep moving, so gameplay can differ "',
         '"más lejos y elimina el fundido de Kokiri. Los actores lejanos siguen moviéndose, por lo que la partida puede diferir "'),
        ('"from the original."','"de la versión original."'),
    ))
    antialiasing=graphics/'graphics_settings_antialiasing_panel.cpp'
    text=antialiasing.read_text()
    if '"Antialiasing y escalado"' not in text:
        before = '"Antialiasing and upscaling"'
        if text.count(before) != 1:
            raise ValueError('Antialiasing panel title context changed')
        antialiasing.write_text(text.replace(before, '"Antialiasing y escalado"', 1))
    translate(antialiasing,(
        ('"Off"','"Desactivado"'),
        ('"SMAA 1x (High)"','"SMAA 1x (alta)"'),
        ('"Temporal AA"','"AA temporal"'),
        ('"NRI Upscaler"','"Escalador NRI"'),
        ('"Mode"','"Modo"'),
        ('"Samples"','"Muestras"'),
        ('"History weight"','"Peso del historial"'),
        ('"Clamp expansion"','"Expansión del límite"'),
        ('"Sharpness"','"Nitidez"'),
        ('"Provider"','"Proveedor"'),
        ('"Quality"','"Calidad"'),
        ('"Native"','"Nativa"'),
        ('"Ultra quality"','"Calidad ultra"'),
        ('"Balanced"','"Equilibrada"'),
        ('"Performance"','"Rendimiento"'),
        ('"Ultra performance"','"Rendimiento ultra"'),
        ('"DLSS model"','"Modelo DLSS"'),
        ('"Default"','"Predeterminado"'),
        ('"Transformer (K)"','"Transformer (K)"'),
        ('"CNN (E/F)"','"CNN (E/F)"'),
        ('"Transformer: the sharpest, most stable image. CNN: the convolutional network "',
         '"Transformer: la imagen más nítida y estable. CNN: la red neuronal convolucional "'),
        ('"(preset F at Ultra performance), about half the transformer\'s cost. Default: "',
         '"(perfil F en rendimiento ultra), con aproximadamente la mitad del coste de Transformer. Predeterminado: "'),
        ('"the runtime\'s choice, the most expensive on the RTX 3060 measured."',
         '"la opción del runtime, la más costosa en la RTX 3060 medida."'),
    ))
    widgets=engine/'runtime/three_ds_recomp/include/fast/oot3d/settings_panel_widgets.h';header(widgets)
    edit(widgets,'        ImGui::BeginDisabled(!supported);','        if(RetunedFrontend::MobileSettingsPlatform() && !supported && current!=option)continue;\n        ImGui::BeginDisabled(!supported);')
    textures=graphics/'azahar_texture_pack_panel.cpp';header(textures)
    header_marker='#include "fast/oot3d/retuned_texture_folder.h"'
    text=textures.read_text()
    style='#include "fast/oot3d/retuned_blue_style.h"'
    if style not in text:textures.write_text(style+'\n'+text)
    text=textures.read_text()
    if header_marker not in text:text=header_marker+'\n'+text
    picker_marker='#include "fast/oot3d/retuned_desktop_texture_picker.h"'
    if picker_marker not in text:text=picker_marker+'\n'+text
    start=text.index('bool DrawAzaharTexturePackPanel(')
    body=text.index('{',start)+1
    end=text.index('\n    SynchronizeDirectoryInputs(settings, state);',body)+1
    text=text[:body]+'\n'+Path(__file__).with_name('mobile_textures.cpp.inc').read_text()+'''#if !defined(__SWITCH__) && !defined(__IOS__) && !defined(__ANDROID__)
    if(RetunedFrontend::DrawDesktopTexturePicker(settings.LoadDirectory)) {
        settings.LoadCustomTextures=true;
        SynchronizeDirectoryInputs(settings,state);
        return true;
    }
#endif
'''+text[end:]
    textures.write_text(text)
    loader=graphics/'azahar_texture_pack.cpp'
    text=loader.read_text()
    if header_marker not in text:loader.write_text(header_marker+'\n'+text)
    edit(loader,'std::vector<uint8_t> ReadBinaryFile(const std::filesystem::path& path) {',
         'std::vector<uint8_t> ReadBinaryFile(const std::filesystem::path& path) {\n    if(RetunedFrontend::TextureFolders.Read && RetunedFrontend::IsTextureDocument(path.string()))return RetunedFrontend::ReadTextureDocument(path.string());')
    frame=engine/'runtime/three_ds_recomp/src/fast/backends/gfx_vulkan_frame.cpp'
    for field in ('LoadDirectory','DumpDirectory'):
        old='graphicsSettings.TexturePacks.Azahar.'+field+','
        edit(frame,old,'std::filesystem::u8path(graphicsSettings.TexturePacks.Azahar.'+field+'),')
    controls=runtime/'oot3d_native_controls_settings_panel.cpp';header(controls)
    edit(controls,'  void DrawDevices() {','''  void DrawDevices() {
    if(RetunedFrontend::MobileSettingsPlatform()) {
      if(RetunedFrontend::Toggle("Usar mando conectado",&mControlDraft.ControllerEnabled))MarkCustom(mControlDraft,mControlDirty);
      return;
    }''')
    states=runtime/'oot3d_savestate_panel.cpp';header(states)
    for desktop,mobile in [('Save state (F5)','Save state'),('Save state + settings (Shift+F5)','Save state + settings'),('Load last state (F8)','Load last state'),('Load last state + settings (Shift+F8)','Load last state + settings')]:
        edit(states,'ImGui::Button("'+desktop+'")','ImGui::Button(RetunedFrontend::MobileSettingsPlatform()?"'+mobile+'":"'+desktop+'")')
    edit(states,'  void DrawFolder(bool fixedSlot) {','''  void DrawFolder(bool fixedSlot) {
    if(RetunedFrontend::MobileSettingsPlatform()){ImGui::TextWrapped("Save states are stored in this app.");return;}''')
    edit(states,'    if (ImGui::Button("Choose a state file...")) {','    if (!RetunedFrontend::MobileSettingsPlatform() && ImGui::Button("Choose a state file...")) {')
    s=states.read_text().replace('    ImGui::SameLine();','    if(!RetunedFrontend::MobileSettingsPlatform())ImGui::SameLine();');states.write_text(s)
    edit(states,'    ImGui::TextDisabled("Select a state to make it the one F8 loads.");','    ImGui::TextWrapped("Select a state to use with Load last state.");')
    from apply_render_resolution import apply as apply_resolution
    apply_resolution(engine)
    from apply_texture_memory import apply as apply_memory
    apply_memory(engine)
