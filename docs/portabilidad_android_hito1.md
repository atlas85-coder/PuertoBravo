# Portabilidad a Android: contratos PC y gestos simulados

**Fecha de verificación:** 2026-12-17; actualización de empaquetado 2026-12-18
**Estado:** contratos, traductor, modelo neutral, codec JSON y recognizer simulado implementados y probados en PC. La configuración para compilar una APK con GitHub Actions está preparada localmente, pero todavía no se ha publicado ni ejecutado; no existe una APK. Capturador físico, adaptadores y validación Android siguen pendientes.
**Límite:** este documento no declara que Puerto Bravo funcione en Android ni que los gestos físicos, TalkBack, TTS o audio móvil estén validados. Una compilación correcta será un hito de diagnóstico, no la aceptación del juego completo.

## 1. Alcance cerrado y resultado

El hito 1 se cerró en PC con:

- inventariar las fronteras de entrada, audio, voz/TTS, datos y puente;
- fijar sus semánticas actuales con pruebas deterministas;
- dejar un transporte JSON por líneas neutral respecto de la plataforma;
- proponer y obtener la aprobación de una asignación de gestos sobre acciones existentes, sin implementarla;
- registrar comandos, resultados y bloqueos.

Quedaron fuera de ese cierre el APK, la cáscara Kotlin, el empaquetado, el descargador, el workflow Android, el recognizer, los adaptadores Android y las pruebas en teléfono. El recognizer **simulado** añadido después se describe en 4.2; la captura física y Android siguen fuera. No se han cambiado dependencias, URLs, remoto ni licencia.

Los adaptadores y el detector de plataforma exploratorios se retiraron del árbol al reconciliar el trabajo con este alcance. También se revirtieron el cambio de `juego/rutas.py` y la incorporación de la variable `PUERTOBRAVO_DATA`: las pruebas usan el aislamiento ya existente en `pruebas/datos_por_proceso.py`. En aquel cierre permanecían el contrato neutral `juego/puente.py`, las pruebas de las cinco áreas y este documento; las continuaciones añaden el traductor PC descrito en 4.1 y el modelo, JSON y recognizer simulado descritos en 4.2.

## 2. Auditoría de las fronteras actuales

| Área | Implementación actual | Qué se reutiliza | Frontera que falta resolver |
|---|---|---|---|
| Entrada | `App.atender()`, `evento_tecla()`, `evento_texto()` y `Mando` | Teclas funcionales, reasignación, modificadores, pulsación/suelta, texto y contexto `menu`/`pantalla`/`pie`/`coche` | Captura táctil, cancelación, foco y validación del enrutado en Android |
| Mezcla | `audio.Mezclador.render(n)` | Canales, prioridades, posición, volúmenes, ducking, tono y límite `tanh` | Entregar esos bloques a una salida móvil sin cambiar la mezcla |
| Salida clásica | `sounddevice.OutputStream`, WASAPI y `salidas.py` | La separación entre mezclador y stream | PortAudio/WASAPI y recuperación de dispositivos son específicos de Windows |
| Sonido envolvente | `audio_al.py` y OpenAL Soft | La misma lógica de canales y acústica | `disponible()` exige Windows y `soft_oal.dll`; no hay salida envolvente Android validada |
| Archivos de audio | `sintesis.py`, `soundfile`/libsndfile y NumPy | Lectura parcial, conversión a mono/estéreo, remuestreo a 44100 Hz y FLAC | NumPy y una libsndfile compatible con la arquitectura Android; no se ha elegido estrategia |
| Voz | `voz.py`, `lector.py` y SAPI mediante `accessible-output2` | Limpieza, detalle, historial, repaso, braille, ducking y canales policía/GPS | Motor TTS móvil, foco de audio, disponibilidad, idiomas y ciclo de vida asíncrono |
| Datos | `rutas.py`, `cifrado.py` y `datos_por_proceso.py` | Rutas derivadas, JSON legible/protegido, escritura atómica y copias aisladas | Almacenamiento con alcance de Android, assets de solo lectura y migración de partidas |
| Actualización | `actualizador.py` | HTTPS, redirecciones HTTPS, `Range`, reintentos, Ed25519 y SHA-256 | No reutilizar sin adaptación `descargar()`/`extraer()` ni el instalador `.bat`/`PuertoBravo.exe` |
| Puente | `puente.py` y `gestos_protocolo.py` | JSON UTF-8, validación estricta, canal bufferizado y codec semántico de gestos | Transporte, ciclo de vida y adaptadores de una futura integración |

El inventario estático encuentra **67 líneas de importación de pygame en 63 archivos** de `juego/`. Por tanto, no basta con sustituir una clase de salida: la disponibilidad de pygame/SDL y de sus eventos en el runtime elegido debe demostrarse aparte. Que el pygame del host exponga constantes táctiles no demuestra que el juego las use; no se encontraron eventos táctiles en el inventario.

`data` ocupa **847 MiB** según `du -sh data` en este checkout. Es una señal de empaquetado y descarga, no una medida de memoria RAM ni una prueba de espacio necesario en un teléfono.

### Actualizador: reutilizable y no reutilizable

`abrir_red()` acepta solo HTTPS, también en redirecciones, y puede pedir `Range: bytes=N-`. `descargar()` contiene reintentos y comprobación de tamaño/SHA-256; el manifiesto se verifica con Ed25519 antes de usar sus campos. `sha256_de()` es una función pequeña y portable.

En cambio, `descargar()` borra el `.parcial` en varios caminos de fallo, `extraer()` vacía primero el directorio de destino y después exige `PuertoBravo.exe`. Esas operaciones, los errores redactados para Windows y el instalador por lotes no se deben dar por portados. El descargador queda expresamente fuera de este hito.

## 3. Contratos deterministas fijados en PC

### 3.1 Entrada

Pruebas: `pruebas/test_portabilidad_entrada.py` y los casos focalizados de `test_mando.py`.

| Entrada | Contrato actual que debe conservar cualquier interfaz |
|---|---|
| `KEYDOWN` | Traduce la tecla física solo cuando corresponde al contexto; guarda la tecla funcional en `app.teclas` y la despacha a la pantalla superior |
| `KEYUP` | Retira la tecla física y la traducida de `app.teclas`; no vuelve a ejecutar la acción |
| `TEXTINPUT` | Llama a `texto_tecleado()`; no fabrica otra pulsación de tecla |
| Pérdida de foco | Vacía `app.teclas` para no dejar teclas pisadas |
| Teclas reasignadas | El mapa guardado va de **función original → tecla física**; se aplica una sola vez |
| Mando | Ya entrega funciones y está marcado como tal; no vuelve a pasar por el mapa de teclado físico |
| Acciones mantenidas | Conservan su bandera: por ejemplo, atacar usa Espacio y acelerar usa flecha arriba; el contexto decide la acción |

Una futura entrada táctil debe entrar por este despacho, no llamar directamente a métodos de `Partida` o `Menu`. Las pulsaciones continuas necesitan una suelta explícita también al cancelar, desconectar o perder el foco.

### 3.2 Audio PCM y archivos

Pruebas: `pruebas/test_portabilidad_audio.py`.

**Bloque de salida de `Mezclador.render(n)`:**

- `n` tramas, forma `(n, 2)`, dos canales entrelazados `[izquierdo, derecho]`;
- `numpy.float32`, contorno C y frecuencia de mezcla `SR = 44100` Hz;
- muestras finitas y en `[-1.0, 1.0]`; el silencio son ceros exactos;
- es una función **con estado**: la posición, las rampas y los filtros avanzan. La garantía probada es: el mismo estado inicial y la misma secuencia de bloques producen las mismas muestras PCM. No se garantiza que distintos tamaños de bloque produzcan las mismas muestras.

**Lectura de `sintesis.leer_audio()`:**

- devuelve `float32` contiguo y remuestrea a 44100 Hz;
- con `mono=True` devuelve una dimensión; con `mono=False` conserva hasta dos canales si el original los tiene, pero un archivo mono sigue siendo mono;
- `desde` y `maximo` limitan la lectura antes del remuestreo;
- el caso probado convierte 22050 → 44100 Hz, estéreo y mono, y un recorte de 441 tramas de entrada en 882 de salida.

No está probada una salida física, latencia, desconexión de auriculares, segunda salida, OpenAL binaural ni AAudio.

### 3.3 Voz y TTS

Pruebas: `pruebas/test_portabilidad_voz.py` y `pruebas/test_voz_canales.py`.

- `decir()` conserva limpieza de texto, detalle, interrupción, historial, braille y aviso para ducking.
- `hablar=False` guarda el historial y emite el aviso, pero no llama a `speak()` ni a braille.
- `mostrar()` es para una voz grabada: guarda y envía a braille, calla la voz anterior y **no** lee el texto con TTS.
- El historial principal conserva 300 mensajes y el de otros jugadores/servidor, 100. Repasar no duplica mensajes ni pierde los bordes.
- Los canales policía y GPS conservan cola máxima de 6 avisos, caducidad de 30 s y 8 s respectivamente; GPS conserva solo el último aviso pendiente. La voz aparte no debe cortar al lector ni viceversa.

`Voz.hablando()` tiene tres valores, no un booleano simplificado:

| Situación | Resultado |
|---|---|
| Voz muda, lector de pantalla, salida ausente o estado ilegible | `None`: no se sabe |
| SAPI informa `RunningState == 2` | `True` |
| SAPI informa `RunningState == 1` | `False` |

`menus.Dialogo` usa esa distinción para hacer seguir una escena. Una integración asíncrona futura deberá además identificar cada emisión para que un `fin` tardío de una frase interrumpida no termine otra posterior. Ese mecanismo, el motor no disponible y los eventos reales de Android **no** se dan por implementados ni probados aquí.

### 3.4 Datos

Pruebas: `pruebas/test_portabilidad_datos.py` y `pruebas/test_cifrado.py`.

- En un proceso normal, `DATA` es `base()/data`; `DATOS`, `MODS`, `PACKS`, `SONIDOS`, `RADIO`, `MUSICA`, `DOCS` y `CONFIG`, entre otras, se derivan de ella al importar.
- Cambiar la raíz después de importar no basta: hay que reubicar todas las derivadas antes de importar el resto del juego, como hace `datos_por_proceso.usar()`.
- La data montada de pruebas copia lo mutable (`config`, partidas, mods, logs, etc.) y comparte mediante enlace/unión lo grande de solo lectura. Los sonidos de serie se copian porque algunas pruebas los borran y regeneran.
- La unión de solo lectura es una **convención de las pruebas**, no un permiso de sistema de archivos ni una frontera de seguridad.
- JSON legible: UTF-8, admite BOM al leer, escribe LF y usa archivo temporal + `os.replace()`.
- JSON protegido: conserva marca, sal, compresión, XOR y HMAC-SHA256 de `cifrado.py`. La prueba fija la sal para comparar bytes y comprueba también el rechazo de manipulación. Una portación debe seguir leyendo las partidas existentes.

### 3.5 Puente JSON por líneas

Implementación neutral: `juego/puente.py`. Pruebas: `pruebas/test_puente.py`.

1. Cada mensaje es un objeto JSON con `t` que cumple `[a-z][a-z0-9_]{0,63}`.
2. La salida usa claves ordenadas, separadores compactos, UTF-8 sin ASCII forzado y exactamente un LF.
3. El JSON debe ocupar **menos de 65 536 bytes**, sin contar LF; como máximo se admite una trama de 65 536 bytes incluido ese LF. El límite cuenta bytes, no caracteres.
4. Se rechazan claves duplicadas, `NaN`/infinitos (también un desbordamiento como `1e999`), UTF-8 inválido, surrogates aislados, valores que no sean un objeto JSON, CRLF, LF adicional y varios mensajes en una llamada de decodificación.
5. Una anidación que desborda el procesador se convierte en `ErrorProtocolo`, no en una excepción escapada.
6. `Canal` conserva mensajes fragmentados o juntos, serializa escrituras y devuelve `None` solo ante EOF limpio entre mensajes. Una línea parcial o inválida es un error; no se intenta resincronizar desplazando bytes.
7. El canal solo exige una conexión con `makefile("rb")`, `sendall()` y `close()`. No abre sockets abstractos ni decide qué proceso o plataforma los crea.

`VERSION = 1` identifica la revisión del contrato. Esto **no** es un handshake Kotlin terminado ni congela todavía todos los mensajes semánticos de entrada/TTS. Android, SELinux, ciclo de vida y transporte real quedan sin validar.

## 4. Mapa de gestos aprobado — traductor y recognizer simulado en PC

**Aprobación:** el usuario aprobó esta tabla tal cual el 2026-12-17. La aprobación se limita al mapa: no autoriza por sí sola adaptadores Android ni un APK. La tabla no ha cambiado; el traductor PC se describe en 4.1 y el recognizer simulado posterior en 4.2, sin alterar esa asignación.

### Principios

- Gestos en cualquier punto de la superficie, sin depender de botones visibles ni de coordenadas de la partida.
- Reutilizar `App`/`Mando`, sus contextos, acciones, teclas, modificadores y ayuda; no crear acciones paralelas.
- Los toques y deslizamientos discretos emiten pulsación + suelta. Los arrastres y mantenimientos emiten suelta al terminar, cancelar o perder el foco.
- En una combinación con Mayúsculas, se mantiene `K_LSHIFT` en `app.teclas` y se envía `KMOD_SHIFT` en el evento: unas pantallas consultan el conjunto y otras el modificador del evento.
- Como el mando, la entrada funcional no debe reaplicar la reasignación de teclado físico.
- Durante `EntradaTexto` se usa el teclado del sistema y `TEXTINPUT`; esta tabla no sustituye escritura, composición de acentos ni métodos de entrada.
- Valores de partida aprobados, sujetos a validación en dispositivo: deslizamiento desde 48 dp y mantenimiento de 500 ms. Esos dos valores están en el recognizer simulado; la zona muerta 0,35 y el fondo 0,92 se reutilizan en `Mando` para el arrastre.

| Gesto propuesto | Entrada existente | Menús/pantallas | A pie / al volante |
|---|---|---|---|
| Toque con un dedo | Intro, pulsación + suelta | Elegir, aceptar o avanzar según la pantalla | Interactuar |
| Toque con dos dedos | Escape | Volver | Pausa o acción de Escape del contexto |
| Toque con tres dedos | F1 | Ayuda contextual | Ayuda contextual |
| Doble toque con un dedo | Punto (`K_PERIOD`) | Repetir la opción o el último mensaje | Repetir el último mensaje |
| Deslizar un dedo ↑/↓/←/→ | La flecha correspondiente, pulsación + suelta | Mover o cambiar un ajuste; en diálogos, siguiente/repetir/anterior | Movimiento cardinal o giro de 45° según `cfg["movimiento"]` |
| Deslizar dos dedos ↑/↓ | Re Pág/Av Pág | Mensaje anterior/siguiente del historial | Lo mismo |
| Deslizar dos dedos ←/→ | Mayúsculas+Tab / Tab | Reservado, sin acción nueva | Radar anterior/siguiente |
| Deslizar tres dedos ↑/↓ | Control+Re Pág / Control+Av Pág | Primer/último mensaje del historial | Lo mismo |
| Mantener un dedo quieto | Espacio abajo al reconocer; Espacio arriba al soltar/cancelar | El Espacio que ya tenga la pantalla; en escena seguida, parar/seguir | Atacar o freno de mano, según contexto |
| Arrastrar y mantener un dedo | El mismo conjunto de teclas que la palanca izquierda de `Mando.actualizar()` | Navegación con la repetición existente | Caminar; a fondo añade `K_LSHIFT` para correr. En modo giro, izquierda/derecha siguen siendo toques al cruzar el umbral |
| Mantener dos dedos quietos | `K_LSHIFT` abajo/arriba | Modificador para las combinaciones siguientes | Modificador de carrera/segunda función |
| Mantener dos dedos + toque de un tercero | Mayúsculas+Intro | Acción modificada que ya exista, por ejemplo cantidad | Solo donde esa combinación ya tenga semántica |
| Mantener dos dedos + deslizar un tercero ↑/↓ | Mayúsculas+Re Pág / Mayúsculas+Av Pág | Mensaje anterior/siguiente de otros jugadores/servidor | Lo mismo |

**Condiciones de aceptación necesarias:**

1. El mapa queda aprobado; cualquier cambio posterior de la tabla necesita una nueva aprobación. El recognizer simulado debe conservar esta asignación.
2. **Supuesto de enrutado proporcionado por el usuario:** en los juegos, una función del sistema envía los gestos a la app, no al lector. Se registra como supuesto de integración y no como una decisión de producto pendiente ni como un bloqueo que el usuario deba definir. No se ha comprobado ese enrutado en Android o TalkBack ni se afirma que los gestos físicos lleguen a la app; su validación corresponde a la prueba en dispositivo.
3. Probar cancelación, varios dedos, pérdida de foco, rotación, suspensión y liberación de todas las teclas.
4. Si se aprueba, actualizar ayuda, manual y novedades en los idiomas correspondientes; esta propuesta no lo ha hecho.

### 4.1 Incremento posterior: traducción en PC de gestos ya reconocidos

En la continuación del 2026-12-17 se implementó únicamente la frontera semántica en PC:

- `juego/gestos_modelo.py` define el dataclass neutral `Gesto`; `juego/gestos_entrada.py` lo importa y reexporta junto con `TraductorGestos`, de modo que `juego.gestos_entrada.Gesto` sigue siendo importable y es el mismo objeto. `App.atender_gesto(gesto)` es el punto de entrada para el recognizer simulado y cualquier adaptador futuro; el traductor no captura coordenadas, no mide dp/tiempos y no detecta toques.
- Los tipos son `toque`, `doble_toque`, `deslizamiento`, `mantenimiento`, `arrastre` y `cancelar`. Las fases de los gestos mantenidos son `inicio`, `mover`, `fin` y `cancelar`; los discretos usan `pulso`. En un arrastre, `x`/`y` son valores normalizados y `y` positivo es arriba.
- `dedos` cuenta los dedos del gesto discreto. Dos dedos mantenidos activan `K_LSHIFT`; un gesto de un dedo posterior representa al tercero. También se admite `modificador="mayus"` o `"shift"` para marcar explícitamente una combinación de tres dedos. Así, sin Mayúsculas activa, tres dedos sin esa marca siguen significando F1 o Control+Re Pág/Av Pág, y no se confunden con Mayúsculas+Intro. Las combinaciones discretas no listadas se ignoran en vez de ejecutar la acción sin Shift.
- Los discretos usan `Mando.tecla_funcional()` y su evento funcional `_Ev`: llegan a `App.evento_tecla()` sin reaplicar el mapa de teclado físico y se retiran de `app.teclas` después de la pulsación. En una combinación con Mayúsculas, `K_LSHIFT` está en el conjunto durante el despacho y el evento lleva `KMOD_SHIFT`.
- Espacio y Mayúsculas mantenidos se sueltan al terminar o cancelar. La cancelación también se conecta a pérdida de foco, `QUIT`, salida, cierre y apertura/cambio de pantalla. No se vuelve a despachar la acción al soltar.
- El arrastre alimenta `Mando.palanca_virtual()`, una fuente independiente de los ejes físicos. `Mando.actualizar()` comparte su núcleo con la palanca real, conservando contexto, repetición de menús, zona muerta 0,35, fondo 0,92, carrera, modo giro y acciones de vehículo. No hay una segunda implementación de movimiento.
- Durante `EntradaTexto`, los gestos se ignoran y se cancela cualquier mantenimiento previo. `TEXTINPUT` sigue por `App.atender()`/`evento_texto()`; no se fabrica texto ni se sustituye la composición de acentos o los métodos de entrada.

Pruebas: `pruebas/test_gestos_entrada.py`. La pasada focalizada histórica terminó con **17 passed**; después se añadió una integración recognizer → JSON → `App.atender_gesto()` con el `App` real de las pruebas. Son pruebas deterministas del traductor y del despacho en el host, **no** pruebas de gestos físicos ni de Android.

Siguen pendientes la captura física, la cáscara/Android, la validación del enrutado en TalkBack y lectores, suspensión/rotación real, ayuda/manual/novedades en los idiomas y todas las pruebas en dispositivo. La aprobación del mapa no se interpreta como validación de que esos gestos lleguen al juego en un teléfono.

### 4.2 Incremento posterior: modelo neutral, JSON y recognizer simulado

Este incremento separa la semántica de pygame y añade una referencia determinista para probarla en PC:

- `juego/gestos_modelo.py` contiene `Gesto` como dataclass inmutable, sin importaciones de pygame ni coordenadas crudas de captura. La identidad `juego.gestos_entrada.Gesto is juego.gestos_modelo.Gesto` está cubierta por prueba.
- `juego/gestos_protocolo.py` codifica y decodifica mensajes semánticos `t="gesto"`, `v=1`, con `tipo`, `dedos`, `direccion`, `fase`, `x`, `y` y `modificador`. Reutiliza `puente.codificar()`/`decodificar()` y rechaza claves desconocidas, versiones o tipos inválidos, booleanos como números, duplicados y valores no finitos. Es un codec, no un transporte Android terminado.
- `juego/gestos_reconocer.py` recibe `Contacto(id, fase, x, y, tiempo)` sintéticos en dp y ms. No usa pygame, red ni captura de pantalla. Implementa toques, doble toque, deslizamientos, mantenimientos, arrastre, contactos múltiples, cancelación y pérdida de foco; la entrada `y` crece hacia abajo y el arrastre de salida usa `y` positiva hacia arriba.
- Se conservan los valores aprobados de **48 dp** y **500 ms**. Son provisionales los parámetros técnicos de **300 ms** para doble toque, **250 ms** para terminar un deslizamiento, **180 ms** para candidato→arrastre y **96 dp** para normalización; no forman parte del mapa aprobado ni están validados en un dispositivo.
- En `mover` y `arriba`, la coordenada se aplica antes de evaluar los temporizadores. Así, un cruce de 48 dp exactamente a 500 ms no produce primero Espacio y después lo cancela. La llegada de un segundo dedo en ese borde forma el acorde nuevo; con dos dedos ya quietos, el temporizador puede reconocer Mayúsculas antes de aceptar al tercero.
- La ventana de doble toque comienza al soltar el primer toque y su límite es inclusivo para la segunda suelta cuando el contacto tiene prioridad en la misma marca de tiempo. El mantenimiento mide la quietud desde el último cambio real de coordenada; una muestra idéntica no reinicia ese tiempo. `cancelar()`/`perder_foco()` descartan el estado y emiten la cancelación global para liberar el traductor.

Pruebas sintéticas: `pruebas/test_gestos_reconocer.py`, `pruebas/test_gestos_protocolo.py` y la integración de `pruebas/test_gestos_entrada.py`. La pasada conjunta con `pruebas/test_puente.py` terminó con **123 passed in 6.05 s**. Además, 300 secuencias aleatorias válidas de contactos produjeron salidas aceptadas por el codec y ninguna excepción de estado; esta pasada exploratoria no sustituye las pruebas deterministas ni valida gestos reales.

## 5. Verificación ejecutada

### Entorno del host, no entorno Android

| Componente | Versión observada |
|---|---|
| Python | 3.11.2; el proyecto declara `==3.15.*` |
| pygame-ce | 2.5.8, SDL 2.32.10 |
| NumPy | 2.4.6 instalado en el host; el pin del proyecto es 2.5.4 |
| pytest | 9.2.0 |
| soundfile / libsndfile | 0.14.0 / 1.2.2, biblioteca x86_64 del host |
| Sistema | Linux; SDL dummy para las pruebas que lo necesitan |

Por tanto, estos resultados caracterizan el código en PC, pero no validan el pin NumPy 2.5.4, Python 3.15, una rueda arm64 ni Android.

### Contratos nuevos

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_portabilidad_entrada.py \
  pruebas/test_portabilidad_audio.py \
  pruebas/test_portabilidad_voz.py \
  pruebas/test_portabilidad_datos.py \
  pruebas/test_puente.py \
  --disable-warnings --maxfail=1
```

Resultado del hito 1: **39 passed in 2.01 s**.

### Contratos y traductor de gestos, en la continuación

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_portabilidad_entrada.py \
  pruebas/test_portabilidad_audio.py \
  pruebas/test_portabilidad_voz.py \
  pruebas/test_portabilidad_datos.py \
  pruebas/test_puente.py pruebas/test_gestos_entrada.py \
  --disable-warnings --maxfail=1
```

Resultado de una pasada conjunta anterior al incremento 4.2: **56 passed in 5.69 s** (39 contratos y 17 pruebas de gestos). La batería de gestos por separado también terminó con **17 passed** en las repeticiones focalizadas.

### Modelo, protocolo y recognizer simulado

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_gestos_reconocer.py pruebas/test_gestos_protocolo.py \
  pruebas/test_gestos_entrada.py pruebas/test_puente.py \
  --disable-warnings --maxfail=1
```

Resultado sobre el incremento 4.2: **123 passed in 6.05 s**. `py_compile`, Ruff con la selección CI (`E9,F63,F7,F82`) y `git diff --check` terminaron limpios. Los resultados de 117 pasadas citados abajo son anteriores a este incremento.

### Estructura y regresiones relacionadas

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_arquitectura.py pruebas/test_orden_de_partida.py \
  pruebas/test_importaciones.py pruebas/test_formato.py \
  pruebas/test_versiones_en_un_sitio.py --disable-warnings --maxfail=1
```

Resultado del hito 1: **26 passed in 36.67 s**. Repetición después de integrar el traductor: **26 passed in 50.71 s**.

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_voz_canales.py pruebas/test_cifrado.py \
  pruebas/test_rutas_audio.py --disable-warnings --maxfail=1
```

Resultado: **27 passed in 7.15 s**.

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_mando.py::test_mando_en_menus_y_a_pie \
  pruebas/test_mando.py::test_mando_al_volante_y_reasignar \
  pruebas/test_escribir_tildes.py --disable-warnings --maxfail=1
```

Resultado del hito 1: **8 passed in 11.55 s**.

Como regresión adicional del núcleo compartido de palanca se ejecutaron después los dos archivos completos:

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q \
  pruebas/test_mando.py pruebas/test_180_vehiculos.py \
  --disable-warnings --maxfail=1
```

Resultado: **31 passed in 119.39 s**.

### Lint y comprobación de que las pruebas pueden fallar

```bash
.venv/bin/ruff check juego/puente.py \
  pruebas/test_puente.py pruebas/test_portabilidad_entrada.py \
  pruebas/test_portabilidad_audio.py pruebas/test_portabilidad_voz.py \
  pruebas/test_portabilidad_datos.py
```

Resultado: **All checks passed!**

Para los archivos de la continuación se usó la misma selección de reglas que CI (el lint completo de `app.py` y `mando.py` conserva avisos antiguos no relacionados):

```bash
.venv/bin/ruff check --select E9,F63,F7,F82 \
  juego/app.py juego/mando.py juego/gestos_entrada.py \
  pruebas/test_gestos_entrada.py
```

Resultado: **All checks passed!**
`git diff --check`: sin errores.

Se aplicaron cinco mutaciones temporales, una por área: KEYUP volvía a pulsar, PCM pasaba a un canal, `hablando()` perdía su guarda triestado, JSON escribía CRLF y el puente perdía el orden de claves. Las cinco pruebas correspondientes terminaron con código 1, como se esperaba; los cinco archivos se restauraron en el mismo proceso y se comprobó que el diff quedó limpio.

En la continuación se repitió la comprobación sobre el traductor: doble toque cambiado a Espacio, suelta discreta eliminada, cancelación de foco retirada, fondo de carrera alterado y Shift de dos dedos eliminado. **5/5 mutaciones fueron detectadas** con código 1; los archivos se restauraron byte a byte y `git diff --check` quedó limpio.

### Pasada final con el ejecutor de referencia

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python herramientas/probar_rapido.py \
  -n 2 --limite 12 \
  pruebas/test_arquitectura.py pruebas/test_orden_de_partida.py \
  pruebas/test_importaciones.py pruebas/test_formato.py \
  pruebas/test_versiones_en_un_sitio.py \
  pruebas/test_portabilidad_entrada.py pruebas/test_gestos_entrada.py \
  pruebas/test_portabilidad_audio.py pruebas/test_portabilidad_voz.py \
  pruebas/test_portabilidad_datos.py \
  pruebas/test_puente.py pruebas/test_voz_canales.py \
  pruebas/test_cifrado.py pruebas/test_rutas_audio.py \
  pruebas/test_mando.py::test_mando_en_menus_y_a_pie \
  pruebas/test_mando.py::test_mando_al_volante_y_reasignar \
  pruebas/test_escribir_tildes.py
```

Resultado sobre el árbol final de la continuación anterior al incremento 4.2: **117 pasadas, 0 fallidas, 0 omitidas; 59 segundos**, en 16 archivos/tandas con dos procesos. El hito 1 había terminado con 100 pasadas en 50 segundos y 15 tandas.

### Regresión de referencia ampliada con el recognizer

Se repitió el ejecutor de referencia con los 16 objetivos históricos y se añadieron `test_gestos_protocolo.py` y `test_gestos_reconocer.py`:

```bash
PUERTOBRAVO_IDIOMA=es .venv/bin/python herramientas/probar_rapido.py \
  -n 2 --limite 12 \
  pruebas/test_arquitectura.py pruebas/test_orden_de_partida.py \
  pruebas/test_importaciones.py pruebas/test_formato.py \
  pruebas/test_versiones_en_un_sitio.py \
  pruebas/test_portabilidad_entrada.py pruebas/test_gestos_entrada.py \
  pruebas/test_gestos_protocolo.py pruebas/test_gestos_reconocer.py \
  pruebas/test_portabilidad_audio.py pruebas/test_portabilidad_voz.py \
  pruebas/test_portabilidad_datos.py pruebas/test_puente.py \
  pruebas/test_voz_canales.py pruebas/test_cifrado.py pruebas/test_rutas_audio.py \
  pruebas/test_mando.py::test_mando_en_menus_y_a_pie \
  pruebas/test_mando.py::test_mando_al_volante_y_reasignar \
  pruebas/test_escribir_tildes.py
```

Resultado de la repetición sobre el árbol final: **201 pasadas, 0 fallidas, 0 omitidas; 50 segundos**, en 18 archivos/tandas con dos procesos. Como comprobación aislada adicional, `pruebas/test_mando.py` completo terminó con **6 passed in 72.99 s**.

### No ejecutado

- La pasada global de **427 archivos** con `probar_rapido.py -n 2` se intentó dos veces, pero no fue concluyente: se bloqueó en tandas largas del ejecutor paralelo y fue detenida, limpiando después los procesos huérfanos. No se obtiene ni se declara un resultado global de esa suite. Sí pasaron la regresión de referencia ampliada de 201 pruebas y `test_mando.py` completo de forma aislada; la batería completa documentada como de unas dos horas sigue sin validarse.
- Python 3.15 ni el pin NumPy 2.5.4 en este host.
- Compilación, instalación o arranque en Android; ningún dispositivo o emulador.
- Audio/TTS físico, TalkBack, gestos reales, permisos, almacenamiento con alcance, SELinux, suspensión/reanudación o recuperación de dispositivos.
- Compilación, instalación o arranque de la APK; el workflow Android está preparado localmente pero no se ha publicado ni ejecutado.
- Kotlin, capturador físico de gestos, descargador y pruebas en teléfono.

## 6. Bloqueos y decisiones pendientes

| Bloqueo | Estado y decisión necesaria |
|---|---|
| **NumPy** | Para el diagnóstico se ha preparado la receta estable 2.3.0 de p4a, sin cambiar el pin 2.5.4 de `requirements.txt`; todavía no compila ni está validada. NumPy 2.6.0rc1 sólo se inspeccionó, no se adoptó |
| Python/runtime | El host 3.11.2 no puede instalar el pin 2.5.4, que exige Python ≥3.12. La APK de diagnóstico configura Python 3.14.2 de p4a; no sustituye ni valida el runtime Windows 3.15 |
| pygame/SDL | Hay una receta local pygame-ce 2.5.8 pendiente de compilación real; las 67 importaciones en 63 archivos y los eventos siguen sin validarse en Android |
| Audio nativo | Faltan salida móvil, libsndfile para la arquitectura, formatos/códecs, latencia, foco y recuperación; no se ha implementado AAudio |
| TTS | Faltan motor, voces/idiomas, estado asíncrono por ID, eventos tardíos, motor ausente, foco y apagado |
| Datos | El staging de serie mide 861.546.390 bytes; faltan assets de solo lectura, datos mutables fuera de `ANDROID_UNPACK`, espacio, migraciones y permisos |
| Gestos | Mapa aprobado, traductor, codec JSON y recognizer simulado probados en PC. El usuario proporciona como supuesto que una función de juego envía los gestos a la app y no al lector; esto no está comprobado en Android/TalkBack. Faltan capturador físico, adaptadores y pruebas en dispositivo |
| Actualización | HTTPS/firma/hash son reutilizables; descarga destructiva, extracción e instalador Windows necesitan otro diseño y otra aprobación |
| Licencia | `LICENSE` y `LICENCIAS.md` declaran CC BY-NC 4.0 desde 1.8.5 (MIT hasta 1.8.4), mientras `pyproject.toml` declara GPL-3.0-or-later. No se cambia por inferencia |
| Repositorio/URLs | El remoto `origin` no coincide con las URLs del código y la documentación. No se cambia remoto ni URLs por inferencia |

### Observaciones externas sobre NumPy, sin convertirlas en una elección

Consultas realizadas el 2026-12-17:

- El índice de PyPI de NumPy 2.6.0rc1 mostraba ruedas `android_24` para cp313/cp314/cp315 en arm64-v8a y x86_64. No se observó esa disponibilidad para 2.5.4.
- El índice `https://chaquo.com/pypi-13.1/numpy/` terminaba en NumPy 1.26.2/cp313 para Android 24 arm64-v8a/x86_64; no ofrecía las ruedas 2.x consultadas.
- Las noticias de Chaquopy 17.2.0 anuncian Python 3.15.0. Eso elimina el bloqueo general de Chaquopy para esa versión de Python, pero no demuestra compatibilidad de pygame, NumPy ni de este proyecto.

Fuentes: `https://pypi.org/pypi/numpy/2.6.0rc1/json`, `https://pypi.org/pypi/numpy/2.5.4/json`, `https://chaquo.com/pypi-13.1/numpy/` y `https://chaquo.com/chaquopy/news/`. Son observaciones de disponibilidad, no pruebas de funcionamiento ni autorización para cambiar pins.

## 7. Archivos del entregable

- `juego/puente.py`: transporte y validación neutral.
- `juego/gestos_modelo.py`: dataclass semántico neutral, sin pygame.
- `juego/gestos_entrada.py`: traductor de eventos semánticos ya reconocidos; reexporta `Gesto` y no captura contactos.
- `juego/gestos_protocolo.py`: codec JSON estricto `t="gesto"`, `v=1`.
- `juego/gestos_reconocer.py`: recognizer determinista de contactos sintéticos en dp/ms; no es un capturador Android.
- `juego/app.py` y `juego/mando.py`: punto de entrada, cancelación, despacho funcional y palanca virtual compartida.
- `pruebas/test_gestos_entrada.py`: pruebas deterministas del mapa, mantenimiento, cancelación, arrastre e integración JSON/`App` en PC.
- `pruebas/test_gestos_protocolo.py`: roundtrip y rechazo de entradas inválidas del codec.
- `pruebas/test_gestos_reconocer.py`: límites de 48 dp/500 ms, doble toque, quietud, varios dedos, arrastre, cancelación y foco sintéticos.
- `pruebas/test_puente.py`: 22 pruebas del puente.
- `pruebas/test_portabilidad_entrada.py`: despacho, foco, texto y reasignación.
- `pruebas/test_portabilidad_audio.py`: PCM, determinismo, lectura y remuestreo.
- `pruebas/test_portabilidad_voz.py`: voz, braille, historial, ajustes y triestado.
- `pruebas/test_portabilidad_datos.py`: rutas, aislamiento y JSON legible/protegido.
- `docs/portabilidad_android_hito1.md`: auditoría, gestos y verificación.

## 8. Puerta histórica anterior a la solicitud expresa de APK

El mapa de gestos queda aprobado y existe una referencia simulada en PC, pero el siguiente paso no es generar un APK por inercia. El enrutado a la app se adopta como supuesto proporcionado por el usuario, no como una decisión pendiente; deberá comprobarse al probar un adaptador en dispositivo. Separadamente debe aprobarse una estrategia NumPy/runtime. Cualquier capturador físico, adaptador, descargador o proyecto Android necesitará una iteración expresa con pruebas en dispositivo y criterios de aceptación propios.

Esta era la puerta antes de que el usuario pidiera expresamente «Usa actions en github, pero que compile a apk». Se conserva como historial; la preparación y los bloqueos actuales están en la sección 9.

## 9. Preparación de APK con GitHub Actions — 2026-12-18

### Decisión y alcance

La vía solicitada es **GitHub Actions con resultado APK**, para instalarla después en un teléfono Android físico arm64 y probar el juego completo. La configuración usa `python-for-android==2026.5.9`, su Python 3.14.2, bootstrap SDL2, `arm64-v8a`, NDK API/mínima 24, API de compilación 35 y NDK 28.2.13676358. Es una configuración de diagnóstico separada del runtime Windows Python 3.15; no cambia `requirements.txt` ni el mapa de gestos. El paquete será `org.puertobravo.ley`, debug instalable y con nombre **NO_VALIDADO**, sin release ni cambios en `main`.

### Archivos preparados

- `.github/workflows/compilar-apk.yml`: ejecución manual y push de cambios Android en `arena/f7aa50c4-puertobravo`; instala SDK/NDK, compila, verifica y sube el artefacto con retención de siete días. El trigger de push evita depender de que un workflow manual situado solo en una rama secundaria aparezca en la UI de Actions.
- `android/compilar_apk.py`: crea el staging y llama directamente a p4a, sin Buildozer como capa adicional. No considera suficiente la existencia de un ZIP: exige una sola APK, integridad ZIP y bibliotecas `arm64-v8a`.
- `android/recipes/pygame_ce/__init__.py`: receta local para pygame-ce 2.5.8. Su build Meson rechaza Android explícitamente; la receta prueba el `setup.py` legado, corrige las rutas obsoletas de la plantilla Android, genera Cython y exige `_sdl2.controller`, fuente, mixer, display y event. Renombra las extensiones al ABI Android y comprueba la cabecera ELF AArch64 para no aceptar binarios del host disfrazados.
- `herramientas/preparar_android.py`: copia código y únicamente archivos `data` rastreados por Git que superan una allowlist. Excluye configuración, partidas y partidas de prueba, logs, música personal, voces propias/generadas, IA local, modelo GGUF y otros datos mutables aunque estuvieran rastreados. Rechaza enlaces y traversal y no permite borrar todo `build/` por un destino equivocado.
- `android/verificar_apk.py`: inspecciona `assets/private.tar` dentro de la APK sin extraerla; rechaza traversal, enlaces, arquitecturas no solicitadas y las rutas privadas de la allowlist.
- `pruebas/test_android_empaquetado.py`: seis pruebas de allowlist, staging e inspector con APK sintéticas. No simulan un teléfono ni una compilación nativa.

### Comprobaciones realmente ejecutadas

- Staging real: **12.614 archivos de datos de serie, 861.546.390 bytes**; no encontró rutas privadas rastreadas que excluir. Los archivos personales ignorados por Git no se copian porque la entrada es `git ls-files`.
- `PUERTOBRAVO_IDIOMA=es .venv/bin/python -m pytest -q` sobre los cinco contratos históricos y `test_android_empaquetado.py`: **45 passed in 1.66 s**.
- `py_compile` de los scripts y la receta, parseo YAML y `git diff --check`: sin errores. Una prueba auxiliar de la receta con ELF sintética comprobó el renombrado y la aceptación de máquina AArch64; **no es una compilación pygame-ce**.
- No se ha provisionado SDK/NDK en este host, no se ha ejecutado p4a apk, no hay APK, no se ha hecho push y no se ha disparado un run. La API `actions/permissions` devuelve 403 `Resource not accessible by integration`; esto no prueba que Actions esté deshabilitado.

### Puertas que siguen abiertas

1. **Compilación nativa:** la receta pygame-ce y NumPy estable de p4a (2.3.0) deben compilar realmente. NumPy 2.6.0rc1 tiene una rueda Android 24 cp314/arm64 inspeccionada, con OpenBLAS y `libc++_shared`, pero no se adopta solo por disponibilidad ni se cambia el pin 2.5.4 del proyecto. La receta estable tampoco está validada todavía.
2. **Almacenamiento:** p4a desempaqueta en `filesDir/app` y `PythonUtil.unpackAsset(..., true)` puede borrar recursivamente ese directorio al cambiar la versión. Crear carpetas mutables vacías en el staging no resuelve esto. Partidas, configuración y voces generadas deben reubicarse fuera de `ANDROID_UNPACK`, con assets de solo lectura y migración; todavía no se ha implementado.
3. **Juego completo:** faltan salida PCM/AAudio, libsndfile o decodificadores FLAC/Ogg/MP3, OpenAL/envolvente, Android TTS y estado asíncrono, portapapeles, cifrado/almacenamiento, red/actualizador, eventos táctiles, TalkBack y suspensión/reanudación. `sounddevice`, `soundfile`, SAPI/COM, DPAPI, `pywin32` y `wxPython` no quedan portados por empaquetar el código.
4. **Dispositivo:** faltan modelo/versión del teléfono, instalación, una matriz de juego completo y un medio para conservar `adb logcat`. El supuesto de que el sistema envía los gestos a la app y no al lector sigue sin comprobarse.

Después de una autorización explícita de push se debe revisar el log del run y corregir los errores reales. Sólo entonces se podrá descargar y probar la APK; el artefacto no se presentará como juego completo validado hasta que esa prueba física termine.

## 10. Adaptador de eventos táctiles reales — corrección pendiente de validación física

El reporte de que la pantalla y el audio abren pero los gestos no responden señalaba una conexión ausente: `App.atender()` despachaba teclado, texto, mando y ventana, pero no `FINGERDOWN`, `FINGERMOTION` ni `FINGERUP`. El recognizador y el traductor existían; faltaba el adaptador entre SDL/pygame y ellos.

- `juego/gestos_pygame.py` convierte los eventos `FINGER*` en `Contacto`. Usa `pygame.display.get_window_size()` para desnormalizar las coordenadas y `SDL_GetDisplayDPI` para obtener los píxeles por dp. En Android, `ddpi` es `densityDpi`, la densidad lógica que define dp; el DPI físico sólo se usa como reserva identificada en el registro. Si SDL no está disponible, el arranque continúa con una reserva explícita de 1 px/dp y un aviso, no con una medida presentada como real.
- `crear_entrada_android()` solicita `SDL_TOUCH_MOUSE_EVENTS=0` para evitar duplicar el contacto como ratón. `App` crea el adaptador sólo en Android fuera del modo de pruebas. `App.atender()` entrega los eventos crudos y `App.paso()` llama a `avanzar()` para que venzan el doble toque, los mantenimientos y los arrastres aunque no lleguen más eventos.
- Cambiar de pantalla, perder el foco, redimensionar o cerrar cancela contactos y acciones mantenidas. Los movimientos o sueltas sin contacto previo y las secuencias inconsistentes se registran y no cierran el juego. Si una acción abre otra pantalla durante una entrega, las fases restantes de ese gesto se descartan.
- El diagnóstico usa `PUERTOBRAVO_TOUCH_INICIALIZADO`, `PUERTOBRAVO_TOUCH_EVENTO`, `PUERTOBRAVO_GESTO` y `PUERTOBRAVO_TOUCH_AVISO` en logcat. Los primeros eventos crudos se limitan para no inundar el registro; no se anotan partidas ni datos personales.
- `pruebas/test_gestos_pygame.py` ejercita eventos pygame reales con reloj y ventana controlados: toque, doble toque, dos dedos, deslizamiento en dp, mantenimiento, arrastre, cancelación, contactos duplicados, coordenadas inválidas y reserva de SDL. `pruebas/test_gestos_entrada.py` comprueba además `App.atender()` y `App.paso()` con el traductor y `Mando` reales. Son pruebas de host, no de hardware.
- La APK ligera se identifica como `0.1.0-android.2-lite.3`, `numeric_version=1002404`. Su LEEME incluye el mapa provisional y repite que no está validada. El staging copia `juego/gestos_pygame.py`; existe una comprobación sintética de esa inclusión y el inspector de la APK la exige, de modo que una APK anterior sin adaptador queda rechazada como incompleta para esta corrección.

Siguen abiertas la prueba en teléfono, TalkBack/lectores, la cancelación nativa `ACTION_CANCEL`, suspensión/rotación real y la matriz `basico_jugable`. Oír música no demuestra por sí sola que se esté probando otra APK: si el perfil `ligero` no incluye archivos, `MusicaAmbiente._preparar()` registra `componer_ambiente()` en memoria como `musica_<situacion>_base`. Para validar el toque sí hay que identificar la versión instalada y conservar su logcat; ninguna compilación anterior valida este adaptador.

## 11. Continuación local de TextToSpeech — 2026-12-17

La integración TTS posterior está descrita en [`portabilidad_android_tts.md`](portabilidad_android_tts.md). Añade motor Java, proxy PyJNIus, cola por ID, foco/ciclo de vida y opciones Android, con pruebas de host; en ese momento no había compilación ni validación física. El compilador prepara `lite.4`/`1002405`; el resultado posterior de Actions y su artefacto están registrados en la nota enlazada. Nada de ello convierte en válidas las APK `lite.3` ni cierra la matriz `basico_jugable`.

## 11. Almacenamiento persistente (host, sin validar en teléfono)

En Android `juego/rutas.py` pone la data mutable fuera de la carpeta desempaquetada de p4a
(`puertobravo-datos/data`, hermana de `app`): partidas, config, mods, packs descargados y voces
generadas viven ahí; lo de serie se enlaza archivo a archivo (y `datos/` entero) desde el APK, de
solo lectura. Al primer arranque se migra lo mutable de la data antigua y lo instalado según
`componentes.json`, sin pisar lo ya migrado y comprobando espacio libre. Logcat:
`PUERTOBRAVO_DATOS ruta=... libre=... migrados=... enlaces=...`. Pruebas host:
`pruebas/test_android_datos.py`. Escritorio no cambia.

## 12. Contenido opcional por componentes (host, sin validar en teléfono)

Base de la APK ligera: `data/datos` y `data/sonidos/por_defecto` (perfil `ligero` de
`herramientas/preparar_android.py`; el staging completo medía 861.546.390 bytes). Componentes
descargables, uno por carpeta: cada pack de `data/sonidos` (menos por_defecto), música de ambiente,
radio, cada idioma, cada carpeta de voces, cada mod y los manuales (`docs-es`). Se reutiliza el
mecanismo existente (Opciones > Actualizaciones > Componentes, `juego/componentes.py`): catálogo
`componentes.json` firmado, SHA-256 y tamaño verificados, descarga reanudable con progreso hablado,
instalación todo-o-nada en la data persistente. Añadido: repositorio GitHub configurable
(Opciones > Actualizaciones > Repositorio de GitHub, o `PUERTOBRAVO_REPOSITORIO`), dependencias entre
componentes, comprobación de espacio libre, aviso de datos móviles/Wi-Fi en Android, borrar un
componente instalado aparte (vuelve lo de serie enlazado) y logcat `PUERTOBRAVO_COMPONENTES`.
Sin un componente el juego usa los sonidos por defecto y la música se genera en memoria.
Publicar: workflow «Publicar componentes» (`.github/workflows/publicar-componentes.yml`,
`contents: write`) empaqueta con `herramientas/componentes_android.py`, firma el catálogo con el
secreto `PUERTOBRAVO_FIRMA_SEMILLA` y sube ZIP + catálogo al release fijo `componentes`. Para una
versión nueva se lanza con un entero mayor. La clave pública de esa semilla debe estar en
`CLAVES_PUBLICAS` (`juego/actualizador.py`); sin secreto el workflow falla y no publica nada.
El actualizador de escritorio (ZIP/.exe) queda desactivado en Android. Pruebas host:
`pruebas/test_android_componentes.py`.

## 13. Teclado nativo accesible (host, sin validar en teléfono)

En Android, `EntradaTexto` abre un diálogo nativo `AlertDialog` con `EditText`
(`android/recipes/pb_teclado/PuertoBravoTeclado.java`, mismo patrón que `pb_tts`): foco y teclado del
usuario al abrir, título como `contentDescription`, etiqueta con `labelFor`, texto inicial y cursor
al final, tipo texto/contraseña/número, longitud máxima, Aceptar/Cancelar y Atrás cancela. El
resultado vuelve por cola a Python (`juego/teclado_android.py`) sin bloquear el bucle; gestos y
teclas del juego se ignoran mientras está abierto. Si no se puede abrir, respaldo
`SDL_StartTextInput` anunciado en voz alta. Logcat `PUERTOBRAVO_TECLADO`, nunca el texto tecleado.
APK ligera `0.1.0-android.2-lite.6`, `numeric_version=1002407`. Revisados los usos Windows
(`ctypes.windll`, `os.startfile`, DPAPI, cuadro de Windows, portapapeles): fuera de Windows no
fallan, desactivan la función o avisan en voz alta; el actualizador de escritorio no corre en
Android. Pruebas host: `pruebas/test_android_teclado.py`.

## 14. Pruebas físicas pendientes (teléfono, con TalkBack)

1. Abrir el juego: oír el menú. Logcat `PUERTOBRAVO_DATOS ruta=...` y `PUERTOBRAVO_TTS_LISTO`.
2. Guardar partida y opciones, actualizar la APK, reabrir: siguen ahí. `PUERTOBRAVO_DATOS`.
3. Opciones > Actualizaciones > Componentes: oír tamaño e instalados; descargar un pack con
   Wi-Fi, oír progreso y el aviso de datos móviles; borrarlo y oír que vuelve lo de serie.
   Logcat `PUERTOBRAVO_COMPONENTES`.
4. Pedir un nombre (nueva partida o chat): se abre el cuadro del teléfono, TalkBack anuncia el
   título, se escribe con acentos y dictado, Aceptar lo da por escrito. `PUERTOBRAVO_TECLADO abierto`
   y `aceptado`.
5. Repetir y pulsar Atrás: cancela y se oye «Cancelado». `PUERTOBRAVO_TECLADO cancelado`.
6. Contraseña de servidor: el campo oculta lo escrito. `PUERTOBRAVO_TECLADO abierto tipo=contrasena`.
7. Sin un pack instalado: el juego suena con los sonidos por defecto y la música se oye generada.
