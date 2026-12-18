# Voz Android con TextToSpeech — integración local pendiente de validación

**Fecha:** 2026-12-17

**Estado:** cambio local sin compilar. No existe una APK con esta integración, no se ha probado en un teléfono y no hay logcat de TTS. La autorización recibida permite preparar el cambio, pero exige pedir autorización aparte antes de compilar o publicar.

## Alcance

La salida usa el `TextToSpeech` del sistema para las direcciones, los lugares y los avisos que ya pasan por `Voz.decir()`. El perfil previsto es `ligero` (`basico_jugable`), todavía no aceptado en dispositivo. Escritorio, SAPI, lectores de pantalla, Phonon, generación local de voces, voces grabadas, mezcla y ducking conservan sus caminos separados. `Voz.mostrar()` sigue sin convertir en TTS el texto de una voz grabada.

## Implementación

- `juego/voz_android.py`: cola acotada de 32 frases, una utterance activa, inicialización asíncrona, identificadores únicos, interrupción, eventos tardíos, foco, pausa/reanudación/destrucción y diagnósticos sin el texto hablado.
- `juego/voz_android_jni.py`: proxy `PythonJavaClass` para la interfaz Java, cola segura entre hilos y operaciones programadas con `android.runnable.Runnable`. p4a conserva las referencias fuertes de `Runnable` y del ciclo de vida; el motor conserva el receptor.
- `android/recipes/pb_tts/PuertoBravoTTS.java`: listeners reales de `TextToSpeech` y `AudioManager`; `UtteranceProgressListener` queda en Java porque es una clase abstracta con callbacks multihilo. La receta local declara `pyjnius` y copia la fuente a `ctx.javaclass_dir` en `postbuild_arch()`, que p4a ejecuta aunque `should_build()` devuelva falso.
- `juego/voz.py` y `juego/app.py`: selección explícita mediante `en_android()`, ajustes, procesamiento por fotograma, foco de ventana y cierre. Pausa y destrucción también piden el paro/cierre Java inmediatamente, sin depender de que SDL siga procesando fotogramas. La opción existente `callar_sin_foco` se propaga a ventana y pausa nativa; su valor predeterminado sigue callando.
- `juego/opciones_voz_android.py`: prueba de voz y ajustes Android en el menú y el asistente. No ofrece SAPI ni los canales Windows en Android; escritorio conserva sus opciones.

La cola sólo avanza con `onDone`/`onError` del ID activo. `isSpeaking()` no se usa como sustituto del final de una frase. Interrumpir invalida el ID antes de `stop()`; un callback tardío no puede terminar la frase nueva. Perder foco o pausar cancela lo pendiente y no lo reanuda automáticamente al volver. Un error permanente devuelve `False` en `hablando()` para no dejar una escena seguida esperando indefinidamente; inicialización y pausa devuelven `None`.

Los diagnósticos usan categorías `PUERTOBRAVO_TTS_*` y no registran las frases. La disponibilidad real de voces e idiomas depende del motor instalado en el teléfono; `setLanguage()` informa del resultado y un idioma no disponible queda registrado como aviso.

La revisión de las fuentes fijadas no justifica cambiar el orden de arranque: PyJNIus 1.7.0 enlaza `SDL2`; `PythonUtil.loadLibraries()` carga `libSDL2.so` mediante `System.loadLibrary` antes de `main`, y `nativeRunMain()` guarda el `JNIEnv` del hilo SDL. Esto no sustituye a una prueba de carga en el teléfono.

## Empaquetado preparado, no ejecutado

`android/compilar_apk.py` añade `pb_tts` a los requisitos y prepara la identidad `0.1.0-android.2-lite.4`, `numeric_version=1002405`, para no reutilizar la identidad histórica `lite.3`/`1002404`. El inspector exige `juego/voz_android.py` y `juego/voz_android_jni.py` en `private.tar`, y busca en todos los `classes*.dex` los descriptores de `PuertoBravoTTS` y `org/jnius/NativeInvocationHandler`. La huella ya incluye las recetas locales. Estas comprobaciones no demuestran que Gradle haya compilado el puente ni que PyJNIus cargue su proxy en Android.

## Comprobaciones en PC

Las pruebas nuevas usan un motor falso y dependencias JNI falsas; no simulan un teléfono ni compilan Java:

- `pruebas/test_voz_android.py`: inicialización pendiente, orden por ID, interrupción y callbacks tardíos, error por frase, límite de cola, foco, pausa/destrucción, ajustes, `mostrar()`, foco de `App` y separación de las opciones Android/escritorio.
- `pruebas/test_android_tts.py`: interfaz y firmas del proxy, referencias y registro del ciclo de vida, orden con `Runnable` aplazado, paro inmediato, cierre idempotente, cola acotada, copia real de la receta y requisitos/versión.
- `pruebas/test_android_empaquetado.py`: aceptación del staging con TTS y rechazo explícito de una APK sintética anterior sin esos módulos.

También se ejecutaron las pruebas existentes de arquitectura, importaciones, portabilidad, gestos, opciones y escenas. Los fallos de entorno ya conocidos —`accessible_output2` ausente en el host, una prueba de registro que exige Windows y el parseo de Python 3.15 con el Python 3.11 del host— no se ocultan modificando esas pruebas.

## Puertas que siguen abiertas

1. Autorización separada para compilar; después revisar el log real de p4a/Gradle y la inclusión de `PuertoBravoTTS`, `NativeInvocationHandler` y el binario PyJNIus sincronizado.
2. Identificar modelo, versión de Android, versión/numericVersion y SHA-256 de la APK instalada. Una APK anterior no valida este cambio.
3. Probar dirección, lugar y avisos con el idioma y las voces TTS instaladas; interrupción, cola, cambio de velocidad/tono/volumen y ausencia del motor o del idioma.
4. Probar llamada entrante y otra app con audio, pérdida/recuperación de foco, segundo plano, reanudación, rotación, destrucción y `ACTION_CANCEL`. Conservar `adb logcat -e PUERTOBRAVO_TTS` si está disponible.
5. Comprobar que las voces grabadas y Phonon no se han convertido en TTS y que escritorio/SAPI no han cambiado.
6. Ejecutar y registrar la matriz `basico_jugable`. Hasta entonces, esta integración no se presenta como funcional en hardware ni como juego completo validado.
