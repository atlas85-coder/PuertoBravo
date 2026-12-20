# Voz Android con TextToSpeech — integración pendiente de validación

**Fecha:** 2026-12-17

**Estado:** `lite.5` compiló correctamente en Actions y superó la verificación estructural, de firma y de contenido privado. Sigue pendiente de instalar y escuchar en un teléfono; la compilación no demuestra que se haya resuelto el silencio de menús informado con `lite.4`. La descarga local del artefacto y del log falló con `EOF`, no hay SHA-256 local de la APK ni logcat de TTS. No se ha publicado una versión estable.

## Alcance

La salida usa el `TextToSpeech` del sistema para las direcciones, los lugares y los avisos que ya pasan por `Voz.decir()`. El perfil previsto es `ligero` (`basico_jugable`), todavía no aceptado en dispositivo. Escritorio, SAPI, lectores de pantalla, Phonon, generación local de voces, voces grabadas, mezcla y ducking conservan sus caminos separados. `Voz.mostrar()` sigue sin convertir en TTS el texto de una voz grabada.

## Resultado de GitHub Actions — 2026-12-18

- Run [50365533836](https://github.com/atlas85-coder/PuertoBravo/actions/runs/50365533836), job `155378525431`, sobre el SHA `0a2930585b80823cf9e9eaaec6681b243f88bde1`: **success en 14 min 53 s**. Pasaron las pruebas del host, staging/sintaxis, compilación arm64, verificación de estructura/firma/contenido privado y publicación del artefacto.
- Artefacto [17259385486](https://github.com/atlas85-coder/PuertoBravo/actions/runs/50365533836/artifacts/17259385486), `PuertoBravo-LIGERA-NO_VALIDADO-arm64-17`: 83.888.463 bytes; caduca `2026-12-25T19:09:17Z`.
- Digest del **ZIP del artefacto** informado por GitHub: `sha256:a7e887d052b30ba7d303c6f1ec350c8a8831835adf82c83874195a0a02c76069`. No es el SHA-256 de la APK interior.
- La descarga local falló con `EOF` en el almacenamiento firmado. No quedó un ZIP parcial y no se afirma tener un SHA-256 local de la APK. No se reintentó mediante una URL alternativa.
- Comprobaciones locales anteriores al push: 63 pruebas con el comando `--noconftest` del workflow y 111 pruebas focales de voz, arquitectura, gestos, opciones y escenas.

## Resultado de GitHub Actions — lite.5

- Run [50653326549](https://github.com/atlas85-coder/PuertoBravo/actions/runs/50653326549), job `156299589973`, sobre el SHA `efd9619ed2bdce1e2c9a9add1180bf519944bf69`: **success en 15 min 33 s**. Pasaron las pruebas aisladas del host, staging/sintaxis, compilación arm64, verificación de estructura/firma/contenido privado y publicación del artefacto.
- Artefacto [17378230426](https://github.com/atlas85-coder/PuertoBravo/actions/runs/50653326549/artifacts/17378230426), `PuertoBravo-LIGERA-NO_VALIDADO-arm64-18`: 83.887.390 bytes; caduca `2026-12-27T17:11:22Z`.
- Digest del **ZIP del artefacto** informado por GitHub: `sha256:58c20d7accd9c938bc3d73630588a469f0fb60b07d039ed973be524985f906d8`. No es el SHA-256 de la APK interior.
- La descarga local del artefacto y la del log fallaron con `EOF`. No quedó un ZIP parcial; se eliminó el log vacío. No se reintentó mediante una URL alternativa ni se afirma tener un SHA-256 local de la APK.

## Corrección de la interrupción de los menús

La reproducción estructural con `MotorFalso` registraba una operación redundante cuando una frase interrumpía otra: `stop()` y después `speak(..., QUEUE_FLUSH)`. Los menús usan precisamente ese camino, mientras que avisos y direcciones pueden encolarse. Es una diferencia concreta que corregir, no una causa demostrada del silencio físico: si no había locución activa, el código anterior ya omitía ese `stop()`. `lite.5` elimina el `stop()` previo de la interrupción y conserva `QUEUE_FLUSH`, que ya cancela la locución anterior en Android. `callar()` conserva su parada explícita.

Se añadieron pruebas del recorrido `Menu`/`MenuSeccion` → `App` → `Voz` → `SalidaTTSAndroid` para apertura, navegación, cambio de valor, ayuda F1, buscador y opciones dependientes, y otra que comprueba `hablar(..., True)` en el proxy JNI. Son pruebas del host, no una reproducción del motor del teléfono ni una demostración de que el fallo físico haya desaparecido: la compilación ya terminó, pero falta instalar y escuchar la actualización en el dispositivo.

## Implementación

- `juego/voz_android.py`: cola acotada de 32 frases, una utterance activa, inicialización asíncrona, identificadores únicos, interrupción, eventos tardíos, foco, pausa/reanudación/destrucción y diagnósticos sin el texto hablado.
- `juego/voz_android_jni.py`: proxy `PythonJavaClass` para la interfaz Java, cola segura entre hilos y operaciones programadas con `android.runnable.Runnable`. p4a conserva las referencias fuertes de `Runnable` y del ciclo de vida; el motor conserva el receptor.
- `android/recipes/pb_tts/PuertoBravoTTS.java`: listeners reales de `TextToSpeech` y `AudioManager`; `UtteranceProgressListener` queda en Java porque es una clase abstracta con callbacks multihilo. La receta local declara `pyjnius` y copia la fuente a `ctx.javaclass_dir` en `postbuild_arch()`, que p4a ejecuta aunque `should_build()` devuelva falso.
- `juego/voz.py` y `juego/app.py`: selección explícita mediante `en_android()`, ajustes, procesamiento por fotograma, foco de ventana y cierre. Pausa y destrucción también piden el paro/cierre Java inmediatamente, sin depender de que SDL siga procesando fotogramas. La opción existente `callar_sin_foco` se propaga a ventana y pausa nativa; su valor predeterminado sigue callando.
- `juego/opciones_voz_android.py`: prueba de voz y ajustes Android en el menú y el asistente. No ofrece SAPI ni los canales Windows en Android; escritorio conserva sus opciones.

La cola sólo avanza con `onDone`/`onError` del ID activo. `isSpeaking()` no se usa como sustituto del final de una frase. Interrumpir invalida el ID antes de `QUEUE_FLUSH`; un callback tardío no puede terminar la frase nueva. Perder foco o pausar cancela lo pendiente y no lo reanuda automáticamente al volver. Un error permanente devuelve `False` en `hablando()` para no dejar una escena seguida esperando indefinidamente; inicialización y pausa devuelven `None`.

Los diagnósticos usan categorías `PUERTOBRAVO_TTS_*` y no registran las frases. La disponibilidad real de voces e idiomas depende del motor instalado en el teléfono; `setLanguage()` informa del resultado y un idioma no disponible queda registrado como aviso.

La revisión de las fuentes fijadas no justifica cambiar el orden de arranque: PyJNIus 1.7.0 enlaza `SDL2`; `PythonUtil.loadLibraries()` carga `libSDL2.so` mediante `System.loadLibrary` antes de `main`, y `nativeRunMain()` guarda el `JNIEnv` del hilo SDL. Esto no sustituye a una prueba de carga en el teléfono.

## Empaquetado y comprobación estructural

`android/compilar_apk.py` añade `pb_tts` a los requisitos y prepara la identidad `0.1.0-android.2-lite.5`, `numeric_version=1002406`, para no reutilizar la identidad `lite.4`/`1002405` ya compilada ni la histórica `lite.3`/`1002404`. El inspector exige `juego/voz_android.py` y `juego/voz_android_jni.py` en `private.tar`, y busca en todos los `classes*.dex` los descriptores de `PuertoBravoTTS` y `org/jnius/NativeInvocationHandler`. La huella ya incluye las recetas locales. El run `50365533836` completó Gradle y la inspección DEX; esto verifica el empaquetado, no que PyJNIus cargue su proxy durante el arranque de Android.

## Comprobaciones en PC

Las pruebas nuevas usan un motor falso y dependencias JNI falsas; no simulan un teléfono ni compilan Java:

- `pruebas/test_voz_android.py`: inicialización pendiente, orden por ID, interrupción y callbacks tardíos, error por frase, límite de cola, foco, pausa/destrucción, ajustes, `mostrar()`, foco de `App`, apertura/navegación/valor/F1, secciones dependientes, buscador y separación de las opciones Android/escritorio.
- `pruebas/test_android_tts.py`: interfaz y firmas del proxy, referencias y registro del ciclo de vida, orden con `Runnable` aplazado, paro inmediato, cierre idempotente, cola acotada, copia real de la receta y requisitos/versión.
- `pruebas/test_android_empaquetado.py`: aceptación del staging con TTS y rechazo explícito de una APK sintética anterior sin esos módulos.

Comprobaciones de esta corrección en PC con Python 3.11: **28/28** pruebas de voz y transporte TTS; **297/297** en la suite focal de voz, arquitectura, importaciones, gestos, opciones, escenas y empaquetado Android; y **63/63** con el comando aislado `--noconftest -q pruebas/test_android_*.py` que usa Actions. Al ejecutar los tres nuevos recorridos contra la implementación anterior de `HEAD`, los tres fallaron por los `stop()` intercalados; después se restauró el archivo corregido y se repitieron las suites. Esto verifica que las pruebas detectan el cambio, no que reproduzcan el motor físico.

La primera ejecución focal se detuvo porque faltaba `accessible_output2`; tras instalar la versión fijada `0.17`, la suite focal terminó sin fallos. No se ejecutó toda la suite del proyecto: continúan las limitaciones de entorno ya conocidas, incluida una prueba que exige Windows y código de pruebas con sintaxis de Python 3.15 que el Python 3.11 del host no puede parsear.

## Puertas que siguen abiertas

1. Descargar el artefacto `17378230426` desde Actions, comprobar que Android reconoce `lite.5`/`1002406` como actualización e instalarla en el teléfono. La descarga local falló; el artefacto remoto sigue disponible según la API.
2. Comprobar en el teléfono la carga real de PyJNIus y del proxy. La compilación y la verificación estructural ya pasaron en Actions para `lite.5`, pero eso no demuestra que el puente funcione durante el arranque ni que los menús suenen.
3. Identificar modelo, versión de Android, versión/numericVersion y SHA-256 de la APK instalada. Una APK anterior no valida este cambio.
4. Probar dirección, lugar y avisos con el idioma y las voces TTS instaladas; apertura y navegación de menús, opción seleccionada, ayuda F1, cambio de valores y secciones compartidas; interrupción, cola, cambio de velocidad/tono/volumen y ausencia del motor o del idioma.
5. Probar llamada entrante y otra app con audio, pérdida/recuperación de foco, segundo plano, reanudación, rotación, destrucción y `ACTION_CANCEL`. Conservar `adb logcat -e PUERTOBRAVO_TTS` si está disponible.
6. Comprobar que las voces grabadas y Phonon no se han convertido en TTS y que escritorio/SAPI no han cambiado.
7. Ejecutar y registrar la matriz `basico_jugable`. Hasta entonces, esta integración no se presenta como funcional en hardware ni como juego completo validado.
