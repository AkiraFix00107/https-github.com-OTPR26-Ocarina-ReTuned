# Ocarina ReTuned: Edición Gama Baja (Vulkan 1.1 / Mali)

## Aviso de fork y créditos originales

Este repositorio es un **fork derivado de [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)**. Todo el crédito por el proyecto original, su diseño, su integración y su equipo corresponde a **OTPR26**, a [coccofresco/TriAevum](https://github.com/coccofresco/TriAevum) y a los colaboradores que mantienen ReFramed, los recursos derivados y los componentes asociados.

El propósito de esta edición no es competir con el proyecto original ni reemplazarlo. Si tu dispositivo cumple los requisitos oficiales, **se recomienda descargar y usar la versión oficial desde [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)**. Las compilaciones oficiales reciben soporte y pruebas mucho más amplias. Esta edición existe únicamente para explorar compatibilidad técnica en hardware limitado.

**Naturaleza experimental y uso de Inteligencia Artificial:** este fork nació como un experimento técnico desarrollado con asistencia de herramientas de Inteligencia Artificial, incluidos agentes de código, para adaptar el motor a dispositivos con recursos reducidos. Debe considerarse una versión experimental, destinada a pruebas en equipos de gama baja, especialmente dispositivos ARM Mali que ofrecen Vulkan 1.1 y no cumplen los requisitos del port original. El resultado depende de la GPU, los controladores, la memoria disponible y cada revisión de Android.

> Esta edición no distribuye ROMs, archivos extraídos de juego, guardados, módulos preparados ni credenciales. Debes aportar una copia legalmente obtenida de una ROM USA o europea compatible.

**Estado de la licencia:** el código de esta edición se distribuye bajo **GNU General Public License v3.0 (GPL-3.0)**. El archivo [LICENSE](LICENSE) contiene el texto íntegro de la licencia. Los componentes incluidos, incluidos los recursos derivados de terceros, conservan sus propias licencias y avisos; la licencia GPL no concede derechos sobre contenido del juego.

## Qué es esta edición

Es una recompilación nativa de una sola pantalla de Ocarina of Time 3D para Windows, macOS, Linux, Android, iOS, Apple TV y Nintendo Switch experimental. Conserva la base de ejecución y traducción de TriAevum y añade la integración de Ocarina ReFramed, una interfaz propia, preparación local de ROM y soporte por plataforma.

Las principales características de esta rama son:

- Renderer TriAevum adaptado para Vulkan 1.1 y SPIR-V 1.3 en Android.
- Compatibilidad más conservadora con GPUs ARM Mali y otros dispositivos sin extensiones modernas.
- Rutas de sincronización compatibles y probe de controladores diseñado para evitar fallos prematuros.
- Menor carga gráfica inicial para hardware modesto.
- Resolución 3D ajustable sin cambiar el HUD ni la interfaz.
- Preparador de ROM optimizado, con Capstone integrado y caché de preparación.
- Interfaz táctil configurable, salto manual y soporte opcional de pantallas duales.
- Importación PAK de modelos de jugador compatibles en Android y escritorio.
- Fuentes de diálogo HD ReTuned basadas en Liberation Sans.
- Soporte de paquetes de texturas según el presupuesto de memoria de cada plataforma.

## Mejoras técnicas profundas frente al proyecto original

### Vulkan 1.1 y compatibilidad Mali

La versión original requiere las rutas gráficas modernas previstas por sus dependencias. Esta rama aplica ajustes específicos de Android a TriAevum y a NRI para permitir su funcionamiento nativo con Vulkan 1.1/SPIR-V 1.3, sin exigir al usuario instalar controladores externos ni módulos NRI adicionales.

- **TriAevum:** se aplica una adaptación del port y un fallback gráfico conservador.
- **NRI:** se aplica soporte Vulkan 1.1 y una corrección de tiempo de vida para evitar destrucción incorrecta de objetos.
- **GPU Mali:** se mejora la detección y preparación de controladores ARM Mali. Las funciones que no estén disponibles se omiten o se sustituyen por rutas compatibles.
- **Probe de controladores:** el tiempo máximo de espera se amplió a **30 segundos** para dar a dispositivos lentos tiempo suficiente para inicializar, consultar y seleccionar el backend.
- **Sin dependencias externas para Vulkan:** el objetivo es que el APK funcione con el controlador Vulkan ya disponible en el dispositivo, cuando la API y las capacidades sean suficientes.

Esta compatibilidad no garantiza la ausencia de artefactos, cierres o caídas de rendimiento. Vulkan 1.1 es el mínimo tecnológico de la adaptación, no una garantía de 60 FPS.

### Eliminación de módulos gráficos pesados

En el port Android se eliminan o deshabilitan los componentes separadamente distribuidos:

- El módulo **MXAO/iMMERSE** no se incluye ni se carga.
- El cargador DLSS y sus rutas de integración no se distribuyen como parte del APK.
- Se usan valores seguros y rutas alternativas para evitar que una GPU sin soporte intercepte efectos que no puede ejecutar.

Los archivos y rutas de módulo pueden seguir documentados en código multiplataforma, pero no forman parte de esta distribución Android.

### Costes gráficos iniciales reducidos

La hierba procedural, la oclusión ambiental y otros efectos costosos —como reflejos, iluminación global y técnicas similares— comienzan desactivados o con ajustes conservadores. El usuario puede activar solo los efectos que su GPU pueda soportar.

### Resolución interna continua

Android incorpora un deslizador continuo de resolución interna entre **1.50x y 5.00x**, en incrementos de **0.05x**.

- 1.50x equivale aproximadamente a 360p sobre la base de 240p.
- 5.00x equivale aproximadamente a 1200p sobre esa misma base.
- La escala modifica la escena 3D y el trabajo de renderizado.
- El HUD, los menús y la interfaz conservan la resolución de salida nativa para mantener los controles legibles.

Reducir la escala puede aumentar la estabilidad y los FPS en dispositivos modestos a cambio de menor nitidez.

### Preparación de ROM optimizada

El preparador de ROM se amplió e optimizó para el APK:

- Se incluye o puede inyectarse **Capstone** para el análisis de código binario ARM.
- El APK puede usar una versión nativa preparada en el proceso de compilación.
- La instalación conserva cachés y realiza actualizaciones incrementales cuando corresponda.
- El flujo muestra progreso, tiempo estimado y operaciones locales sin enviar la ROM a servidores.

El preparador puede tardar varios minutos en teléfonos antiguos, pero no necesita un ordenador externo.

## Comparativa breve

| Aspecto | Proyecto oficial OTPR26/Ocarina-ReTuned | Esta edición Gama Baja |
| --- | --- | --- |
| Público objetivo | Dispositivos compatibles con el port oficial | Dispositivos de gama baja y Mali Vulkan 1.1 |
| Vulkan Android | Requisitos gráficos modernos originales | Adaptación nativa a Vulkan 1.1/SPIR-V 1.3 |
| Controladores externos | Según la configuración original | Sin requisito de cargador externo |
| MXAO/iMMERSE | Conservados según el proyecto/compilación aplicable | Eliminados o no cargados en Android |
| DLSS | Conservado según plataforma y disponibilidad | Cargador separado desactivado/no distribuido en Android |
| Hierba y efectos pesados | Según los valores originales | Desactivados por defecto en perfiles Android conservadores |
| Resolución 3D | Escala definida por el proyecto original | 1.50x–5.00x, paso continuo de 0.05x |
| HUD | Escala definida por el port original | Resolución nativa del HUD e interfaz |
| Probe de controlador | Timeout original | 30 segundos en esta adaptación |
| Preparación Android | Flujo original | Caché, actualización y Capstone optimizado |
| Finalidad | Producto general oficial | Experimento técnico de compatibilidad |

## Diferencias funcionales heredadas

- HUD y controles de Ocarina ReFramed en una sola pantalla.
- Diseños táctiles Android/iOS ajustables y minimapa por toque.
- Doble pantalla opcional en Android y soporte experimental de iPhone Duo.
- Salto manual asignable a X o ZR.
- Cargador PAK para modelos compatibles de niño y adulto.
- Menús propios de inicio, ajustes y preparación.
- Fuentes de diálogo Regular/Bold y soporte de paquetes de texturas.

## Qué necesitas

Debes aportar una ROM europea o estadounidense compatible, **desencriptada** y obtenida legalmente, en formato `.3ds` o `.cci`.

- Las ROM europeas incluyen inglés, alemán, francés, español e italiano.
- Las ROM japonesas, coreanas y taiwanesas no están garantizadas por esta edición.
- La preparación rechaza revisiones incompatibles.
- Los paquetes no incluyen ROM, módulo preparado ni guardados.
- El procesamiento es local y puede tardar bastante.

## Descargas e instalación

Usa primero la versión oficial para hardware compatible:

- [Proyecto oficial OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)
- [Releases oficiales](https://github.com/OTPR26/Ocarina-ReTuned/releases)
- [Informar de un problema original](https://github.com/OTPR26/Ocarina-ReTuned/issues)

Los paquetes publicados en este fork deben conservar nombres distintivos y una marca claramente identificable. No reutilices archivos o enlaces del repositorio oficial como si fueran compilaciones de esta edición.

| Plataforma | Consideraciones |
| --- | --- |
| Android ARM64 | Instala el APK, selecciona tu ROM y espera a la preparación. No necesita compañero de escritorio. |
| Windows x64 | Ejecuta el archivo exportado tras extraer el paquete. Incluye herramientas de preparación. |
| macOS | Extracción y preparación mediante Apple C++; la firma puede ser ad-hoc y no notarizada. |
| Linux x86_64 | Requiere un sistema compatible con glibc 2.38 o posterior y C++20. |
| iOS/tvOS | Paquetes sin firmar; requieren preparación y firma con un Mac y Xcode. |
| Windows/Linux ARM64 | Experimental. No se garantiza ejecución física ni rendimiento. |
| Nintendo Switch | Experimental y orientado a emulación o pruebas específicas. |

Antes de jugar, permite que termine la preparación. Conserva una copia separada de tus guardados y usa siempre el mismo canal de firma para actualizaciones Android.

### iOS y Apple TV

Los paquetes Apple sin firmar requieren:

1. Un Mac con Xcode.
2. Tu ROM compatible obtenida legalmente.
3. Una identidad de firma y un perfil de aprovisionamiento propios.

Instalar una IPA no es suficiente: primero debe prepararse el juego. El proceso no está disponible en Windows ni Linux.

La sincronización iCloud está desactivada en los paquetes de descarga. Activarla requiere configuración y firma específicas.

## Limitaciones actuales

- Resoluciones altas, interpolación y texturas grandes dependen del hardware.
- La primera preparación puede ser larga.
- Los cambios de fuente pueden requerir reiniciar.
- macOS, Linux y Apple tienen requisitos adicionales de herramientas.
- Android puede presentar cierres o artefactos con controladores Mali defectuosos.
- El soporte Vulkan 1.1 no garantiza compatibilidad con todas las implementaciones.
- Las funciones regionales pueden depender de una ROM europea y una preparación específica.

Las importaciones PAK y configuración por plataforma se describen en [Modelos de jugador](documentation/Player-models.md). Los guardados Android se explican en [Android-saves](documentation/Android-saves.md).

## Próximos pasos

- Validación física en dispositivos Mali reales y recopilación de diagnósticos.
- Mejorar el diagnóstico de errores de swapchain y buffer sin preparar una ROM.
- Comparar versiones de controladores Mali antes de ampliar compatibilidad.
- Continuar la caché incremental de preparación.
- Ampliar la selección regional y las opciones de rendimiento.
- Preparar iOS/tvOS desde sistemas Windows/Linux sin depender de un Mac.

## Retroalimentación

Al [informar de un problema](https://github.com/OTPR26/Ocarina-ReTuned/issues), indica plataforma, dispositivo, versión, controlador, ajustes gráficos y pasos exactos para reproducirlo. Menciona si se usa un paquete de texturas.

**No adjuntes ROMs, módulos preparados, claves de firma, credenciales ni información personal.**

## Desarrollo y pruebas

Se requiere Python 3.11 o posterior:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m retuned inspect-rom /path/to/game.3ds
PYTHONPATH=src python3 -m retuned inspect-textures /path/to/textures
```

[Source pins](resources/source-pins.json) y [native targets](resources/native-targets.json) registran las referencias y plataformas objetivo. Las ROMs, datos extraídos, módulos generados, guardados y material de firma permanecen locales y quedan excluidos de la distribución.

## Créditos y licencias

- [OTPR26](https://github.com/OTPR26) — creador y equipo del proyecto [Ocarina ReTuned](https://github.com/OTPR26/Ocarina-ReTuned).
- [TriAevum de coccofresco](https://github.com/coccofresco/TriAevum) — runtime nativo y base de traducción.
- [Ocarina ReFramed](https://github.com/OTPR26/OOT3DHud) — integración de juego y recursos HUD, incluido el trabajo derivado de Project Restoration.
- [Majora ReMasked / DekUI](https://github.com/OTPR26/DekUI-Fork) — referencia de inicio y ajustes.
- Colaboradores y probadores enumerados en los históricos, avisos y documentación del proyecto.

ReTuned Dialogue deriva de [Liberation Sans](https://github.com/liberationfonts/liberation-fonts) bajo la [SIL Open Font License](resources/fonts/LICENSE.txt).

Los componentes incluidos conservan sus licencias y avisos originales. Las licencias del código fuente no conceden derechos sobre el contenido del juego.
