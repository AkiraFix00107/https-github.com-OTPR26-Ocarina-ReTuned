# Ocarina ReTuned: Edición Gama Baja (Vulkan 1.1 / Mali)

> **Modificación exclusivamente para Android.** Todas las modificaciones, parches de Vulkan 1.1, optimizaciones de rendimiento y controles de resolución descritos en este repositorio están diseñados **únicamente para Android**, especialmente para APK ARM64 ejecutados en dispositivos Mali y otros equipos de gama baja con Vulkan 1.1. Esta edición no modifica ni documenta versiones para otros sistemas o dispositivos.

## Aviso de fork y créditos originales

Este repositorio es un **fork derivado exclusivamente de [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)**. Todo el crédito por el proyecto original, su diseño, su integración y su equipo corresponde a **OTPR26**, a [coccofresco/TriAevum](https://github.com/coccofresco/TriAevum) y a los colaboradores que mantienen ReFramed, los recursos derivados y los componentes asociados.

El propósito de esta edición no es competir con el proyecto original ni reemplazarlo. Si tu dispositivo Android cumple los requisitos oficiales, **se recomienda descargar y utilizar la versión oficial desde [OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)**. Las compilaciones oficiales reciben soporte y pruebas mucho más amplias. Esta edición existe únicamente para explorar compatibilidad técnica en hardware Android limitado.

**Naturaleza experimental y uso de Inteligencia Artificial:** esta edición nació como un experimento técnico desarrollado con asistencia de herramientas de Inteligencia Artificial, incluidos agentes de código, para adaptar el motor a dispositivos Android con recursos reducidos. Debe considerarse una versión experimental pensada para probarse en equipos de gama baja, especialmente GPUs ARM Mali que ofrecen Vulkan 1.1 y no cumplen los requisitos del port Android original. El resultado depende de la GPU, los controladores, la memoria disponible y la revisión concreta de Android.

> Esta edición no distribuye ROMs, archivos extraídos de juego, guardados, módulos preparados ni credenciales. Debes aportar una copia legalmente obtenida de una ROM estadounidense o europea compatible.

**Estado de la licencia:** el código de esta edición se distribuye bajo **GNU General Public License v3.0 (GPL-3.0)**. El archivo [LICENSE](LICENSE) contiene el texto íntegro de la licencia. Los componentes incluidos, incluidos los recursos derivados de terceros, conservan sus propias licencias y avisos; la licencia GPL no concede derechos sobre contenido del juego.

## Qué es esta edición

Es una adaptación experimental de una sola pantalla de Ocarina of Time 3D basada en TriAevum y Ocarina ReTuned, enfocada exclusivamente en APK Android ARM64.

Las modificaciones Android de esta rama son:

- Adaptación del renderer TriAevum a Vulkan 1.1 y SPIR-V 1.3.
- Compatibilidad conservadora con GPUs ARM Mali y otros controladores sin extensiones modernas.
- Rutas de sincronización compatibles y un probe de controladores ampliado a 30 segundos.
- Menor carga gráfica inicial para hardware modesto.
- Resolución 3D ajustable sin cambiar el HUD ni la interfaz.
- Preparador de ROM optimizado, con Capstone integrado y caché de preparación.
- Interfaz táctil configurable y salto manual.
- Importación PAK de modelos de jugador compatibles.
- Fuentes de diálogo HD ReTuned basadas en Liberation Sans.
- Soporte de paquetes de texturas según el presupuesto de memoria del dispositivo.

## Mejoras técnicas Android

### Vulkan 1.1 y compatibilidad Mali

El proyecto original requiere rutas gráficas modernas previstas por sus dependencias. Esta edición aplica ajustes específicos de Android a TriAevum y a NRI para permitir su funcionamiento nativo con Vulkan 1.1 y SPIR-V 1.3, sin exigir al usuario instalar controladores externos ni módulos NRI adicionales.

- **TriAevum:** adaptación del port Android y fallback gráfico conservador.
- **NRI:** soporte Vulkan 1.1 y corrección del tiempo de vida de objetos.
- **GPU Mali:** detección y preparación de controladores Android ARM Mali.
- **Probe de controladores:** espera máxima ampliada a **30 segundos** para dar tiempo a dispositivos lentos.
- **Sin controladores externos:** el APK utiliza el controlador Vulkan disponible en el dispositivo cuando la API y las capacidades son suficientes.

Esta compatibilidad no garantiza ausencia de artefactos, cierres o una tasa de cuadros concreta. Vulkan 1.1 es el mínimo técnico de la adaptación, no una garantía de 60 FPS.

### Eliminación de módulos gráficos pesados

En el APK Android se eliminan o deshabilitan componentes separados:

- El módulo **MXAO/iMMERSE** no se incluye ni se carga.
- El cargador DLSS y sus rutas de integración no se distribuyen con la versión Android.
- Se usan valores seguros y rutas alternativas para evitar efectos que una GPU limitada no puede ejecutar.

### Costes gráficos iniciales reducidos

En Android, la hierba procedural, la oclusión ambiental y otros efectos costosos —como reflejos e iluminación global— comienzan desactivados o con ajustes conservadores. El usuario puede activar únicamente los efectos que el dispositivo pueda soportar.

### Resolución interna continua

El APK Android incorpora un deslizador continuo de resolución interna entre **1.50x y 5.00x**, en incrementos de **0.05x**.

- 1.50x equivale aproximadamente a 360p sobre la base de 240p.
- 5.00x equivale aproximadamente a 1200p sobre esa misma base.
- La escala modifica únicamente la escena 3D y el trabajo de renderizado.
- El HUD, los menús y la interfaz conservan la resolución de salida nativa para mantener los controles legibles.

Reducir la escala puede aumentar la estabilidad y los FPS en dispositivos modestos a cambio de menor nitidez.

### Preparación de ROM en Android

El preparador de ROM del APK se amplió y optimizó:

- Incluye o puede inyectar **Capstone** para analizar código binario ARM.
- Conserva cachés y realiza actualizaciones incrementales cuando corresponde.
- Muestra progreso, tiempo estimado y operaciones locales.
- Procesa la ROM íntegramente en el dispositivo, sin enviarla a servidores.

El preparador puede tardar varios minutos en teléfonos antiguos.

## Comparativa con el proyecto oficial

| Aspecto | Proyecto oficial OTPR26/Ocarina-ReTuned | Esta edición Android |
| --- | --- | --- |
| Público objetivo | Dispositivos compatibles con el port oficial | Android ARM64 de gama baja y Mali Vulkan 1.1 |
| Vulkan Android | Requisitos gráficos modernos originales | Adaptación nativa a Vulkan 1.1/SPIR-V 1.3 |
| Controladores externos | Según la configuración original | Sin requisito de cargador externo |
| MXAO/iMMERSE | Conservados según la compilación aplicable | Eliminados o no cargados en Android |
| DLSS | Conservado según disponibilidad | Cargador separado desactivado y no distribuido |
| Hierba y efectos pesados | Según los valores originales | Desactivados por defecto en Android |
| Resolución 3D | Escala definida por el proyecto original | 1.50x–5.00x, paso continuo de 0.05x |
| HUD | Escala definida por el port original | Resolución nativa del HUD e interfaz |
| Probe de controlador | Timeout original | 30 segundos en esta adaptación |
| Preparación | Flujo original | Caché, actualización y Capstone optimizado |
| Finalidad | Producto general oficial | Experimento técnico exclusivo de compatibilidad Android |

## Funciones Android

- HUD y controles de Ocarina ReFramed en una sola pantalla.
- Diseños táctiles Android ajustables y minimapa por toque.
- Salto manual asignable a X o ZR.
- Cargador PAK para modelos compatibles de niño y adulto.
- Menús propios de inicio, ajustes y preparación.
- Fuentes de diálogo Regular/Bold.
- Paquetes de texturas según el presupuesto de memoria del dispositivo.

## Qué necesitas

Debes aportar una ROM europea o estadounidense compatible, **desencriptada** y obtenida legalmente, en formato `.3ds` o `.cci`.

- Las ROM europeas incluyen inglés, alemán, francés, español e italiano.
- Las ROM japonesas, coreanas y taiwanesas no están garantizadas por esta edición.
- La preparación rechaza revisiones incompatibles.
- El APK no incluye ROM, módulo preparado ni guardados.
- El procesamiento es local y puede tardar bastante.

Antes de jugar, permite que termine la preparación. Conserva una copia separada de tus guardados y utiliza el mismo canal de firma para actualizar el APK.

## Descargas

Usa primero la versión oficial para hardware compatible:

- [Proyecto oficial OTPR26/Ocarina-ReTuned](https://github.com/OTPR26/Ocarina-ReTuned)
- [Releases oficiales](https://github.com/OTPR26/Ocarina-ReTuned/releases)
- [Informar de un problema original](https://github.com/OTPR26/Ocarina-ReTuned/issues)

Esta edición publica únicamente adaptaciones Android.

## Limitaciones actuales en Android

- Resoluciones altas, interpolación y texturas grandes dependen del dispositivo.
- La primera preparación puede ser larga.
- Los cambios de fuente pueden requerir reiniciar el APK.
- Algunos controladores Mali pueden presentar cierres o artefactos.
- Vulkan 1.1 no garantiza compatibilidad con todas las implementaciones.
- El rendimiento no está garantizado, aunque se hayan reducido los requisitos.

Las importaciones PAK se describen en [Modelos de jugador](documentation/Player-models.md). Los guardados Android se explican en [Android-saves](documentation/Android-saves.md).

## Próximos pasos de Android

- Validación física en dispositivos Mali reales y recopilación de diagnósticos.
- Mejorar el diagnóstico de errores de swapchain y buffer sin preparar una ROM.
- Comparar versiones de controladores Mali antes de ampliar compatibilidad.
- Continuar la caché incremental de preparación.
- Ampliar la selección regional y las opciones de rendimiento Android.

## Retroalimentación

Al [informar de un problema Android](https://github.com/OTPR26/Ocarina-ReTuned/issues), indica el modelo del dispositivo, versión de Android, versión del APK, controlador, ajustes gráficos y pasos exactos para reproducirlo. Menciona si se usa un paquete de texturas.

**No adjuntes ROMs, módulos preparados, claves de firma, credenciales ni información personal.**

## Créditos y licencias

- [OTPR26](https://github.com/OTPR26) — creador y equipo del proyecto [Ocarina ReTuned](https://github.com/OTPR26/Ocarina-ReTuned).
- [TriAevum de coccofresco](https://github.com/coccofresco/TriAevum) — runtime nativo y base de traducción.
- [Ocarina ReFramed](https://github.com/OTPR26/OOT3DHud) — integración de juego y recursos HUD, incluido el trabajo derivado de Project Restoration.
- [Majora ReMasked / DekUI](https://github.com/OTPR26/DekUI-Fork) — referencia de inicio y ajustes.
- Colaboradores y probadores enumerados en los históricos, avisos y documentación del proyecto.

ReTuned Dialogue deriva de [Liberation Sans](https://github.com/liberationfonts/liberation-fonts) bajo la [SIL Open Font License](resources/fonts/LICENSE.txt).

Los componentes incluidos conservan sus licencias y avisos originales. Las licencias del código fuente no conceden derechos sobre el contenido del juego.
