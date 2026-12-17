// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#ifdef __ANDROID__
#include <imgui.h>
#include <SDL.h>
#include <jni.h>
#include "fast/oot3d/retuned_frontend_state.h"
namespace RetunedFrontend {
inline void OpenAndroidSaveFiles(const char* action){
 auto* env=static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());auto activity=static_cast<jobject>(SDL_AndroidGetActivity());if(!env||!activity)return;
 auto type=env->GetObjectClass(activity);auto method=env->GetMethodID(type,"retunedOpenSaveFiles","(Ljava/lang/String;)V");auto value=env->NewStringUTF(action);
 if(method)env->CallVoidMethod(activity,method,value);
 if(env->ExceptionCheck()){env->ExceptionClear();SDL_LogError(SDL_LOG_CATEGORY_APPLICATION,"Could not open save-file manager");}
 env->DeleteLocalRef(value);env->DeleteLocalRef(type);env->DeleteLocalRef(activity);
}
inline void DrawAndroidRomPreparation(){
 ImGui::SeparatorText("Preparación del juego");
 ImGui::TextWrapped("Vuelve a preparar la ROM para aplicar las últimas correcciones y funciones. Se conservarán tus partidas, ajustes y texturas.");
 ImGui::BeginDisabled(!StartupVisible);
 if(ImGui::Button("Actualizar preparación del juego")){
  auto* env=static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());auto activity=static_cast<jobject>(SDL_AndroidGetActivity());
  if(env&&activity){
   auto type=env->GetObjectClass(activity);auto method=env->GetMethodID(type,"retunedOpenRomPreparation","()V");
   if(method)env->CallVoidMethod(activity,method);
   if(env->ExceptionCheck()){env->ExceptionClear();SDL_LogError(SDL_LOG_CATEGORY_APPLICATION,"Could not open ROM preparation");}
   env->DeleteLocalRef(type);env->DeleteLocalRef(activity);
  }
 }
 ImGui::EndDisabled();
 if(!StartupVisible)ImGui::TextWrapped("Guarda la partida y vuelve a abrir la aplicación; después elige esta opción antes de empezar a jugar.");
}
inline void DrawAndroidGraphicsDriver(){
 ImGui::SeparatorText("Controlador gráfico");
 auto* env=static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());auto activity=static_cast<jobject>(SDL_AndroidGetActivity());
 if(!env||!activity)return;
 auto type=env->GetObjectClass(activity);
 auto status=env->GetMethodID(type,"retunedGraphicsDriverStatus","()Ljava/lang/String;");
 auto value=status?static_cast<jstring>(env->CallObjectMethod(activity,status)):nullptr;
 if(env->ExceptionCheck())env->ExceptionClear();
 else if(value){const char* text=env->GetStringUTFChars(value,nullptr);if(text){ImGui::TextWrapped("%s",text);env->ReleaseStringUTFChars(value,text);}}
 if(value)env->DeleteLocalRef(value);
 ImGui::BeginDisabled(!StartupVisible);
 auto action=[&](const char* method){auto callback=env->GetMethodID(type,method,"()V");if(callback)env->CallVoidMethod(activity,callback);if(env->ExceptionCheck())env->ExceptionClear();};
 if(ImGui::Button("Elegir controlador personalizado"))action("retunedOpenGraphicsDriver");
 if(ImGui::Button("Usar controlador del sistema"))action("retunedUseSystemDriver");
 auto pending=env->GetMethodID(type,"retunedDriverNeedsRestart","()Z");
 bool restart=pending&&env->CallBooleanMethod(activity,pending);
 if(env->ExceptionCheck())env->ExceptionClear();
 if(restart&&ImGui::Button("Reiniciar para aplicar"))action("retunedRestartForDriver");
 ImGui::EndDisabled();
 ImGui::TextWrapped("Se usa el controlador Vulkan del sistema de forma predeterminada; los controladores personalizados son opcionales. El renderizador admite Vulkan 1.1 y solo usa funciones más recientes cuando están disponibles. La compatibilidad con Mali es experimental.");
 env->DeleteLocalRef(type);env->DeleteLocalRef(activity);
}
inline void DrawAndroidMods(){
 ImGui::SeparatorText("Aspecto del personaje");
 ImGui::TextWrapped("Importa archivos PAK de modelos para Link niño o adulto, o restaura el modelo original.");
 ImGui::BeginDisabled(!StartupVisible);
 if(ImGui::Button("Importar PAK")){
  auto* env=static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());
  auto activity=static_cast<jobject>(SDL_AndroidGetActivity());
  if(env&&activity){
   auto type=env->GetObjectClass(activity);
   auto method=env->GetMethodID(type,"retunedOpenPlayerModels","()V");
   if(method)env->CallVoidMethod(activity,method);
   if(env->ExceptionCheck()){env->ExceptionClear();SDL_LogError(SDL_LOG_CATEGORY_APPLICATION,"Could not open player models");}
   env->DeleteLocalRef(type);env->DeleteLocalRef(activity);
  }
 }
 ImGui::EndDisabled();
 if(!StartupVisible)ImGui::TextWrapped("Guarda la partida y vuelve a abrir la aplicación para importar o cambiar modelos antes de jugar.");
}
inline void DrawAndroidSaveFiles(){
 ImGui::TextWrapped("Transfiere partidas normales de Citra/Azahar o elige una carpeta para Syncthing. Los estados de guardado son independientes.");
 auto* env=static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());auto activity=static_cast<jobject>(SDL_AndroidGetActivity());
 if(env&&activity){
  auto type=env->GetObjectClass(activity);auto method=env->GetMethodID(type,"retunedSaveFilesStatus","()Ljava/lang/String;");
  auto value=method?static_cast<jstring>(env->CallObjectMethod(activity,method)):nullptr;
  if(env->ExceptionCheck())env->ExceptionClear();
  else if(value){const char* text=env->GetStringUTFChars(value,nullptr);if(text){if(*text)ImGui::TextWrapped("%s",text);env->ReleaseStringUTFChars(value,text);}}
  if(value)env->DeleteLocalRef(value);env->DeleteLocalRef(type);env->DeleteLocalRef(activity);
 }
 if(!StartupVisible)ImGui::TextWrapped("Guarda la partida y vuelve a abrir la aplicación para importarla o cambiar la carpeta antes de jugar.");
 ImGui::BeginDisabled(!StartupVisible);
 if(ImGui::Button("Importar partidas"))OpenAndroidSaveFiles("import");
 if(ImGui::Button("Exportar partidas"))OpenAndroidSaveFiles("export");
 if(ImGui::Button("Carpeta personalizada"))OpenAndroidSaveFiles("folder");
 if(ImGui::Button("Administrar partidas"))OpenAndroidSaveFiles("");
 ImGui::EndDisabled();
}
}
#endif
