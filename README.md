# Ocarina ReTuned — experimento Android Vulkan 1.1

**Índice / Quick links:** [Español](#español) · [English](#english)

---

## Español

### Estado del proyecto

**Experimento técnico finalizado; desarrollo activo archivado.** Este fork nació por curiosidad técnica: comprobar si la recompilación estática dedicada de *Ocarina ReTuned v0.8.1* podía arrancar y renderizar en un teléfono Android de gama media cuya GPU solo expone Vulkan 1.1. En ese mismo dispositivo, el autor observó que emuladores como *Citra MMJ* y recompiladores multi-juego como *Pocket Native* ejecutaban el juego con fluidez, pero no ofrecían la misma flexibilidad de mods que una recompilación dedicada.

La hipótesis quedó **confirmada en sentido técnico: sí fue posible arrancar y renderizar el juego usando la ruta Vulkan 1.1**, entrar en escenas 3D y adaptar TriAevum/NRI para el dispositivo probado. Esto no significa que el renderizador esté terminado, que la experiencia sea estable en todas las sesiones ni que el rendimiento sea adecuado. El trabajo fue asistido principalmente mediante herramientas de inteligencia artificial. El autor da por terminado su desarrollo activo por falta de tiempo y de experiencia especializada en ingeniería gráfica C++ para rediseñar el renderizador. El repositorio queda como base pública para que desarrolladores con experiencia puedan inspeccionarlo, bifurcarlo y continuar el trabajo.

No se garantiza soporte, mantenimiento, compatibilidad general ni una tasa de cuadros determinada. Las observaciones de esta página corresponden al dispositivo y a las revisiones indicadas abajo; otras GPU y controladores pueden comportarse de forma distinta.

### Dispositivo de pruebas

- **Dispositivo:** Xiaomi Redmi 10 (`21061119AL`), Android 13 (API 33).
- **SoC/CPU:** MediaTek Helio G88, 2 núcleos Cortex-A75 y 6 núcleos Cortex-A55.
- **RAM:** 4 GB (aproximadamente 3708 MiB totales).
- **GPU:** ARM Mali-G52 MC2.
- **Vulkan:** `1.1.131`, `vendor=0x13B5`, `driver=0x06800000`.
- **Capacidades ausentes reportadas por este dispositivo:** `dynamicRendering`, `extendedDynamicState` y `vkCreateRenderPass2` en el core de Vulkan.

### Logros técnicos observados

- Adaptación de TriAevum y NRI para inicializar y renderizar usando Vulkan 1.1.131 sin exigir Vulkan 1.2/1.3.
- Fallback de renderizado PICA basado en `vkCreateRenderPass`, compatible con el camino Vulkan 1.1 cuando no está disponible `dynamicRendering`.
- Almacenamiento Android preparado bajo `/storage/emulated/0/Android/media/io.github.otpr26.ocarinaretuned`, conservado entre actualizaciones de la aplicación.
- Superación de problemas de arranque y entrada observada en el mundo 3D, incluyendo pantalla de título, selección de archivo, Casa de Link y Bosque Kokiri.
- Traducción al español de las interfaces y menús de Android y de configuración incorporados por esta rama. No hay un selector en la aplicación para volver al inglés; otro desarrollador tendría que implementarlo.
- Presupuestos de memoria reducidos para dispositivos con 4 GB de RAM: 48 MiB de presupuesto de texturas decodificadas y 96 MiB de presupuesto GPU.
- Resolución interna 3D escalable y panorámica, con composición al tamaño de salida y HUD/interfaz Android separados de la escala de escena.
- Overlay Android con contador de FPS, y filtro de nitidez ligero en el pase de composición.
- Preparación de shaders y selección de fallback Uber para Vulkan; cambios que buscan evitar compilar shaders especializados de forma síncrona en el hilo de renderizado.
- Fix en `b645ff3` que completa el fallback cuando no se obtiene un pipeline Uber y valida la selección antes de desreferenciarla, evitando el camino conocido de `selectedPipeline` nulo.

Estos logros describen código integrado y resultados observados durante las pruebas del autor; no equivalen a una certificación exhaustiva del APK ni a una garantía de que todos los fallos de ejecución estén resueltos.

### Limitaciones conocidas y trabajo pendiente

- **Rendimiento limitado por CPU:** en las mediciones del dispositivo, escenas 3D registraron aproximadamente `cpu_ms=60–75 ms` (en algunas capturas, más), equivalente a unos 12–15 FPS. `submit_ms` de GPU fue inferior a 0.5 ms en ejemplos, por lo que la preparación CPU de comandos PICA, el renderizado y las rutas de compatibilidad Vulkan 1.1 siguen siendo áreas de trabajo.
- **Compilación de shaders en caliente:** los mensajes `TRIAEVUM_BUILTIN_FRAGMENT_ARTIFACT_MISS` indican shaders de fragmentos sin artefacto precargado. Aunque existe una caché SPIR-V persistente y preparación en worker, se observaron compilaciones en tiempo de juego y congelamientos de varios segundos. La reutilización y cobertura de esa caché no deben considerarse completas.
- **Nitidez y resolución:** se reportó que la imagen a `1.00x` se veía borrosa. La escala interna no equivale por sí sola a una presentación nítida; quedan por validar filtro, formato, relación de aspecto y ruta de composición en distintos dispositivos.
- **HUD 3D panorámico:** se observaron elementos del HUD del juego —corazones, magia y textos— estirados o desalineados con la relación de aspecto panorámica. El overlay táctil Android y el HUD del juego son capas diferentes; el ajuste de una no demuestra que la otra esté alineada.
- **Contador FPS:** el contador del overlay mide los repintados de la vista Android y puede reflejar la frecuencia de refresco de pantalla (por ejemplo, cerca de 60 Hz), no necesariamente los cuadros 3D presentados por el núcleo del juego.
- **Pantalla completa:** SDL ha reportado `SDL rejected the requested fullscreen flavor`; el comportamiento depende de la ventana y de la versión de Android.
- **ETC1 comprimido en hardware:** la ruta experimental de subida directa a `VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK` está desactivada por defecto mediante `RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD=0`. La ruta comprimida produjo `SIGSEGV` al procesar la primera textura 3D en el dispositivo de prueba. Se mantiene la decodificación estándar segura; cualquier reactivación exige corregir y probar toda la ruta de bloques, staging, `VkBufferImageCopy`, sincronización y formatos en hardware real.
- **Validación final en dispositivo:** el fix de pipeline nulo se añadió al código y superó pruebas automatizadas disponibles, pero debe volver a probarse en el Redmi 10 y en otros controladores. No se afirma que `b645ff3` esté confirmado en un APK físico posterior a ese cambio.
- **Coste por draw y renderizador:** quedan por perfilar asignaciones, validación de estado, creación/reutilización de objetos Vulkan, carga de texturas ETC1 y el camino completo de composición. Un rediseño profundo del renderizador C++ queda fuera del alcance de este experimento.

### Hitos y commits

Los hashes se conservan en el historial de `main`. “Base funcional” significa que aporta una capacidad observada o una corrección útil, no que sea una release certificada.

| Commit | Clasificación | Hito o regresión |
| --- | --- | --- |
| `1dd02e0` | Base funcional | Render passes PICA nativos compatibles con Vulkan 1.1. |
| `86808c5` | Base funcional | Corrección de tipos de referencias de attachments en Vulkan 1.1. |
| `1e14741`, `66303fe` | Base funcional | Datos de la aplicación en `Android/media` y montaje de directorios Android con puntos. |
| `26ee44f` | Base funcional | Perfil Android de gama baja y traducción de la interfaz. |
| `123ab5e` | Iteración con regresión visual | Optimización/fallback inicial; se observó pantalla negra después de separar resolución interna y swapchain. |
| `12aa701` | Corrección | Recuperación de presentación visible en Vulkan 1.1. |
| `4af8402` | Corrección de integración | Hace compatibles entre sí los parches del probe de pantalla y scanout. |
| `f9cf1f4` | Base funcional | Extensión panorámica de la resolución de escena. |
| `246ae47` | Base funcional | Mantiene la preparación PICA fuera del hilo de renderizado. |
| `7d0d6f0`, `81b1801` | Iteraciones con regresión | Cambios de fallback Uber, shaders y resolución; la selección de pipeline podía dejar un puntero nulo cuando faltaba el pipeline Uber. |
| `8e5e518`, `e80f12a` | Base funcional/corrección | Overlay FPS y nitidez; corrección del bloque del shader de composición. |
| `a369beb` | Corrección | Ajustes a guards de preprocesador Android. |
| `3d45999` | Experimental con regresión | Introdujo la ruta ETC1 comprimida que se asoció con un `SIGSEGV` en la primera textura 3D. |
| `2142b2b` | Mitigación | Deja ETC1 comprimido desactivado por defecto y conserva la decodificación estándar. |
| `b645ff3` | Fix final de código | Añade fallback cuando no está disponible el pipeline Uber y validación antes de usar los punteros del draw. Requiere verificación en dispositivo físico. |

El merge de la línea Android Vulkan 1.1 en `main` preserva todos los commits anteriores; el merge no reescribe el historial.

### Compilar con GitHub Actions

El flujo tiene dos etapas:

1. **Android ARM64 native host** (`.github/workflows/android-native-host.yml`): ejecutar `workflow_dispatch` en la revisión deseada. Si termina correctamente, guardar el **Run ID** y el **SHA exacto** de esa ejecución.
2. **Android native app prototype** (`.github/workflows/android-native-app.yml`): ejecutar `workflow_dispatch` con `host_run` igual al Run ID exitoso y `host_revision` igual al SHA de ese run. El flujo valida que coincidan repositorio, workflow, SHA y conclusión antes de descargar el artefacto y empaquetar el APK prototipo.

El empaquetado puede depender de secretos de firma configurados en GitHub. El APK prototipo no contiene una ROM ni código AOT privado del título. Para reproducir los resultados se necesita un dispositivo y una copia de juego obtenida legalmente; no se deben subir ROMs, claves ni datos personales a los logs o artefactos.

### Créditos, relación con el upstream y licencias

Este es un fork experimental de [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned), basado en el runtime [TriAevum](https://github.com/coccofresco/TriAevum). El proyecto original, sus autores, colaboradores, recursos y componentes de terceros conservan sus propios créditos y términos. El código de este repositorio se distribuye bajo GPL-3.0; consulta [LICENSE](LICENSE). La licencia del código no concede derechos sobre el juego ni sobre sus contenidos.

El trabajo no distribuye ROMs, archivos de juego, guardados, claves de firma ni módulos privados del título. Las instrucciones de Android para datos y guardados se encuentran en [Android startup](documentation/Android-startup.md) y [Android saves](documentation/Android-saves.md).

---

## English

### Project status

**Technical experiment completed; active development archived.** This fork began out of technical curiosity: to find out whether the dedicated static recompilation in *Ocarina ReTuned v0.8.1* could start and render on a mid-range Android phone whose GPU exposes only Vulkan 1.1. On the same device, the author observed the game running smoothly in emulators such as *Citra MMJ* and multi-game recompilers such as *Pocket Native*, but those did not offer the same modding flexibility as a dedicated recompilation.

The hypothesis was **confirmed in the technical sense: the game could start and render through the Vulkan 1.1 path**, enter 3D scenes, and use TriAevum/NRI adaptations for the tested device. This does not mean the renderer is complete, every session is stable, or performance is adequate. Development was assisted primarily by artificial-intelligence tools. The author is ending active development because of limited time and lack of specialized C++ graphics-engineering experience needed to redesign the renderer. The repository is left as a public base for experienced developers to inspect, fork, and continue.

Support, maintenance, general compatibility, and any particular frame rate are not guaranteed. The observations on this page refer to the device and revisions listed below; other GPUs and drivers may behave differently.

### Test device

- **Device:** Xiaomi Redmi 10 (`21061119AL`), Android 13 (API 33).
- **SoC/CPU:** MediaTek Helio G88, 2 Cortex-A75 cores and 6 Cortex-A55 cores.
- **RAM:** 4 GB (approximately 3708 MiB total).
- **GPU:** ARM Mali-G52 MC2.
- **Vulkan:** `1.1.131`, `vendor=0x13B5`, `driver=0x06800000`.
- **Capabilities reported as unavailable on this device:** `dynamicRendering`, `extendedDynamicState`, and core Vulkan `vkCreateRenderPass2`.

### Technical milestones observed

- Adapted TriAevum and NRI to initialize and render using Vulkan 1.1.131 without requiring Vulkan 1.2/1.3.
- Added a PICA render-pass fallback based on `vkCreateRenderPass`, for the Vulkan 1.1 path when `dynamicRendering` is unavailable.
- Stored prepared Android application data under `/storage/emulated/0/Android/media/io.github.otpr26.ocarinaretuned`, retained across app updates.
- Resolved startup issues and observed entry into 3D areas, including the title screen, file selection, Link's House, and Kokiri Forest.
- Translated the Android interfaces and configuration menus included by this branch into Spanish. The app has no language selector to switch back to English; another developer would need to implement one.
- Reduced memory budgets for 4 GB devices: 48 MiB decoded-texture budget and 96 MiB GPU budget.
- Added scalable panoramic internal 3D resolution, composition to the output size, and separation of the Android HUD/interface from scene scaling.
- Added an Android FPS overlay and a lightweight sharpening filter in the composition pass.
- Added shader preparation and Uber fallback selection for Vulkan, aiming to avoid synchronous specialized-shader compilation on the render thread.
- Commit `b645ff3` completes the fallback when an Uber pipeline cannot be obtained and validates selection before dereferencing it, avoiding the known null `selectedPipeline` path.

These milestones describe integrated code and results observed during the author's testing; they are not an exhaustive APK certification or a guarantee that every runtime issue has been resolved.

### Known limitations and remaining work

- **CPU-limited performance:** measurements on the device showed approximately `cpu_ms=60–75 ms` in 3D scenes (higher in some captures), or about 12–15 FPS. GPU `submit_ms` was below 0.5 ms in some examples, so CPU-side PICA command preparation, rendering, and Vulkan 1.1 compatibility remain areas for investigation.
- **Runtime shader compilation:** `TRIAEVUM_BUILTIN_FRAGMENT_ARTIFACT_MISS` messages indicate fragment shaders without a preloaded artifact. A persistent SPIR-V cache and worker preparation exist, but runtime compilation and multi-second freezes were still observed. Cache reuse and coverage should not be considered complete.
- **Sharpness and resolution:** the image at `1.00x` was reported as blurry. Internal scale alone does not ensure a sharp presentation; filtering, formats, aspect ratio, and composition need validation on different devices.
- **Panoramic 3D HUD:** in-game HUD elements—hearts, magic meter, and text—were observed stretched or misaligned with the panoramic aspect ratio. The Android touch overlay and in-game HUD are separate layers; aligning one does not prove the other is aligned.
- **FPS counter:** the overlay counter measures Android view redraws and may reflect the screen refresh rate (for example, close to 60 Hz), not necessarily the 3D frames presented by the game core.
- **Fullscreen:** SDL has reported `SDL rejected the requested fullscreen flavor`; behavior depends on the window and Android version.
- **Hardware-compressed ETC1:** direct upload through `VK_FORMAT_ETC2_R8G8B8_UNORM_BLOCK` is disabled by default with `RETUNED_ANDROID_ETC1_COMPRESSED_UPLOAD=0`. The compressed path caused a `SIGSEGV` while processing the first 3D texture on the test device. The standard decode path remains in use; re-enabling compression requires fixing and testing the complete block, staging, `VkBufferImageCopy`, synchronization, and format path on real hardware.
- **Final device validation:** the null-pipeline fix was added to the code and passed the available automated tests, but it must be retested on the Redmi 10 and other drivers. `b645ff3` is not claimed to have been confirmed in a physical APK built after that change.
- **Per-draw cost and renderer:** allocation, state validation, Vulkan object creation/reuse, ETC1 texture loading, and the complete composition path still need profiling. A major C++ renderer redesign is outside the scope of this experiment.

### Milestones and commits

Hashes are preserved in `main` history. “Functional baseline” means a useful capability or correction was observed; it does not mean a certified release.

| Commit | Classification | Milestone or regression |
| --- | --- | --- |
| `1dd02e0` | Functional baseline | Native PICA render passes compatible with Vulkan 1.1. |
| `86808c5` | Functional baseline | Fixed Vulkan 1.1 attachment reference types. |
| `1e14741`, `66303fe` | Functional baseline | App data under `Android/media` and mounting Android directories containing dots. |
| `26ee44f` | Functional baseline | Android low-end profile and interface translation. |
| `123ab5e` | Iteration with visual regression | Initial rendering optimization/fallback; black screen observed after separating internal resolution from the swapchain. |
| `12aa701` | Fix | Restored visible presentation on Vulkan 1.1. |
| `4af8402` | Integration fix | Made screen-probe and scanout patches composable. |
| `f9cf1f4` | Functional baseline | Panoramic scene-render extent. |
| `246ae47` | Functional baseline | Keeps PICA preparation off the render thread. |
| `7d0d6f0`, `81b1801` | Iterations with regression | Uber fallback, shader, and resolution changes; pipeline selection could leave a null pointer when the Uber pipeline was unavailable. |
| `8e5e518`, `e80f12a` | Functional baseline/fix | FPS overlay and sharpening; fixed the composition shader block. |
| `a369beb` | Fix | Android preprocessor-guard adjustments. |
| `3d45999` | Experimental with regression | Introduced the compressed ETC1 path associated with a `SIGSEGV` on the first 3D texture. |
| `2142b2b` | Mitigation | Disables compressed ETC1 by default and retains standard decoding. |
| `b645ff3` | Final code fix | Adds fallback when the Uber pipeline is unavailable and validates draw pointers before use. Physical-device verification is still required. |

The merge of the Android Vulkan 1.1 line into `main` preserves all previous commits; the merge does not rewrite history.

### Build with GitHub Actions

The workflow has two stages:

1. **Android ARM64 native host** (`.github/workflows/android-native-host.yml`): run `workflow_dispatch` for the desired revision. On success, record the run's **Run ID** and exact **SHA**.
2. **Android native app prototype** (`.github/workflows/android-native-app.yml`): run `workflow_dispatch` with `host_run` set to the successful Run ID and `host_revision` set to that run's SHA. The workflow verifies repository, workflow, SHA, and conclusion before downloading the artifact and packaging the prototype APK.

Packaging may require signing secrets configured in GitHub. The prototype APK does not contain a ROM or private title AOT code. Reproducing the results requires a device and a legally obtained game copy; do not upload ROMs, keys, or personal data to logs or artifacts.

### Credits, upstream relationship, and licenses

This is an experimental fork of [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned), based on the [TriAevum](https://github.com/coccofresco/TriAevum) runtime. The original project, its authors, contributors, resources, and third-party components retain their own credits and terms. Code in this repository is distributed under GPL-3.0; see [LICENSE](LICENSE). The code license does not grant rights to the game or its content.

This work does not distribute ROMs, game files, save data, signing keys, or private title modules. Android data and save guidance is available in [Android startup](documentation/Android-startup.md) and [Android saves](documentation/Android-saves.md).
