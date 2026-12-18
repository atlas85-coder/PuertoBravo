"""Entrada Android que deja visible cualquier excepción de arranque.

El traceback completo se escribe en logcat y en ``puertobravo-crash.txt``;
la última etapa queda en ``puertobravo-arranque.txt``. Primero se intenta
un diálogo nativo mediante SDL y después una pantalla
desplazada con pygame; no añade pyjnius ni otras dependencias. Tampoco captura
una señal nativa fatal. No demuestra por sí sola que el juego funcione.
"""
from pathlib import Path
import os
import sys
import textwrap
import traceback


NOMBRE_ARCHIVO_ERROR = "puertobravo-crash.txt"
NOMBRE_ARCHIVO_ETAPA = "puertobravo-arranque.txt"


def registrar_etapa(etapa, raiz):
    """Deja una pista incluso si después el proceso recibe una señal fatal."""
    print(f"PUERTOBRAVO_ETAPA={etapa}", file=sys.stderr, flush=True)
    base = Path(os.environ.get("ANDROID_PRIVATE") or raiz)
    ruta = base / NOMBRE_ARCHIVO_ETAPA
    try:
        base.mkdir(parents=True, exist_ok=True)
        ruta.write_text(etapa + "\n", encoding="utf-8", newline="\n")
    except OSError as error:
        print(f"PUERTOBRAVO_ETAPA_ARCHIVO_ERROR={error}", file=sys.stderr, flush=True)
        return None
    return ruta


def registrar_error(texto, raiz):
    """Registra el error completo antes de intentar abrir ninguna ventana."""
    print(
        "\nPUERTOBRAVO_TRACEBACK_INICIO\n" + texto +
        "PUERTOBRAVO_TRACEBACK_FIN\n",
        file=sys.stderr,
        flush=True,
    )
    base = Path(os.environ.get("ANDROID_PRIVATE") or raiz)
    base.mkdir(parents=True, exist_ok=True)
    ruta = base / NOMBRE_ARCHIVO_ERROR
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    print(f"PUERTOBRAVO_CRASH_FILE={ruta}", file=sys.stderr, flush=True)
    return ruta


def _lineas_ajustadas(texto, ancho=88):
    lineas = []
    for linea in texto.splitlines():
        lineas.extend(textwrap.wrap(
            linea,
            width=ancho,
            replace_whitespace=False,
            drop_whitespace=False,
        ) or [""])
    return lineas


def mostrar_error_nativo(texto, ruta):
    """Usa SDL, sin importar pygame; en Android bloquea hasta pulsar OK."""
    import ctypes

    sdl = ctypes.CDLL("libSDL2.so")
    mostrar = sdl.SDL_ShowSimpleMessageBox
    mostrar.argtypes = [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p]
    mostrar.restype = ctypes.c_int
    extracto = texto[-1600:]
    if len(extracto) < len(texto):
        extracto = "... Inicio omitido; consulta la copia completa ...\n" + extracto
    ubicacion = str(ruta) if ruta else NOMBRE_ARCHIVO_ERROR
    mensaje = (
        "Puerto Bravo no pudo arrancar.\n"
        f"Copia completa: {ubicacion}\n"
        "También está entre PUERTOBRAVO_TRACEBACK_INICIO/FIN en logcat.\n\n"
        + extracto
    ).replace("\x00", "\\0")
    titulo = "Error de arranque de Puerto Bravo"
    # SDL_MESSAGEBOX_ERROR = 0x10. SDL 2.30.11 lo implementa con AlertDialog.
    resultado = mostrar(
        0x10,
        titulo.encode("utf-8"),
        mensaje.encode("utf-8"),
        None,
    )
    if resultado != 0:
        raise RuntimeError(f"SDL_ShowSimpleMessageBox devolvió {resultado}")
    print("PUERTOBRAVO_ERROR_VISIBLE=SDL", file=sys.stderr, flush=True)
    return True


def mostrar_error(texto, ruta):
    """Alternativa desplazable si el diálogo nativo de SDL no está disponible."""
    import pygame

    pygame.init()
    try:
        info = pygame.display.Info()
        ancho = max(320, min(960, info.current_w - 24))
        alto = max(240, min(640, info.current_h - 24))
        pantalla = pygame.display.set_mode((ancho, alto))
        pygame.display.set_caption("Puerto Bravo — error de arranque")
        fuente = pygame.font.Font(None, 22)
        titulo_fuente = pygame.font.Font(None, 28)
        reloj = pygame.time.Clock()

        visible = texto[-12000:]
        if len(visible) < len(texto):
            visible = "... Inicio omitido; la copia completa está en el archivo y logcat ...\n" + visible
        superficies = [
            fuente.render(linea, True, (235, 235, 235))
            for linea in _lineas_ajustadas(visible)
        ]
        alto_linea = max(20, fuente.get_linesize())
        zona_texto = pygame.Rect(0, 58, ancho, alto - 140)
        maximo = max(0, len(superficies) * alto_linea - zona_texto.height)
        desplazamiento = maximo
        boton = pygame.Rect(ancho - 130, alto - 44, 110, 32)
        titulo = titulo_fuente.render("Error de arranque — desliza", True, (255, 255, 255))
        nota = pygame.font.Font(None, 18).render(
            "Archivo: puertobravo-crash.txt", True, (210, 210, 210),
        )
        etiqueta_boton = fuente.render("Cerrar", True, (255, 255, 255))
        arrastrando = False
        ultimo_y = 0

        def limitar(valor):
            return max(0, min(maximo, valor))

        while True:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    return
                if evento.type == pygame.KEYDOWN:
                    if evento.key in (pygame.K_ESCAPE, pygame.K_q):
                        return
                    if evento.key == pygame.K_DOWN:
                        desplazamiento = limitar(desplazamiento + alto_linea * 2)
                    elif evento.key == pygame.K_UP:
                        desplazamiento = limitar(desplazamiento - alto_linea * 2)
                    elif evento.key == pygame.K_PAGEDOWN:
                        desplazamiento = limitar(desplazamiento + zona_texto.height)
                    elif evento.key == pygame.K_PAGEUP:
                        desplazamiento = limitar(desplazamiento - zona_texto.height)
                    elif evento.key == pygame.K_HOME:
                        desplazamiento = 0
                    elif evento.key == pygame.K_END:
                        desplazamiento = maximo
                elif evento.type == pygame.MOUSEBUTTONDOWN:
                    if evento.button == 1:
                        if boton.collidepoint(evento.pos):
                            return
                        arrastrando = True
                        ultimo_y = evento.pos[1]
                    elif evento.button == 4:
                        desplazamiento = limitar(desplazamiento - alto_linea * 3)
                    elif evento.button == 5:
                        desplazamiento = limitar(desplazamiento + alto_linea * 3)
                elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                    arrastrando = False
                elif evento.type == pygame.MOUSEMOTION and arrastrando:
                    y = evento.pos[1]
                    desplazamiento = limitar(desplazamiento - (y - ultimo_y))
                    ultimo_y = y
                elif evento.type == pygame.FINGERDOWN:
                    posicion = (evento.x * ancho, evento.y * alto)
                    if boton.collidepoint(posicion):
                        return
                    arrastrando = True
                    ultimo_y = posicion[1]
                elif evento.type == pygame.FINGERUP:
                    arrastrando = False
                elif evento.type == pygame.FINGERMOTION and arrastrando:
                    y = evento.y * alto
                    desplazamiento = limitar(desplazamiento - (y - ultimo_y))
                    ultimo_y = y

            pantalla.fill((25, 25, 30))
            pantalla.set_clip(zona_texto)
            y = zona_texto.top - desplazamiento
            for superficie in superficies:
                pantalla.blit(superficie, (12, y))
                y += alto_linea
            pantalla.set_clip(None)
            pantalla.blit(titulo, (12, 16))
            pantalla.blit(nota, (12, alto - 76))
            pygame.draw.rect(pantalla, (110, 45, 55), boton)
            pantalla.blit(etiqueta_boton, etiqueta_boton.get_rect(center=boton.center))
            pygame.display.flip()
            reloj.tick(30)
    finally:
        pygame.quit()


def ejecutar(main, raiz):
    """Ejecuta el juego y convierte una excepción en un informe legible."""
    try:
        return main()
    except BaseException:
        registrar_etapa("excepcion_python", raiz)
        texto = traceback.format_exc()
        try:
            ruta = registrar_error(texto, raiz)
        except Exception:
            ruta = None
            print("No se pudo guardar puertobravo-crash.txt", file=sys.stderr, flush=True)
            traceback.print_exc()
        try:
            if mostrar_error_nativo(texto, ruta):
                return 1
        except Exception:
            print("No se pudo mostrar el diálogo nativo de SDL", file=sys.stderr, flush=True)
            traceback.print_exc()
        try:
            mostrar_error(texto, ruta)
        except Exception:
            print("No se pudo mostrar la pantalla de error de pygame", file=sys.stderr, flush=True)
            traceback.print_exc()
        return 1


def principal():
    raiz = Path(__file__).resolve().parent
    registrar_etapa("entrada_android", raiz)
    os.chdir(raiz)
    os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    def arrancar():
        registrar_etapa("importando_juego", raiz)
        from puertobravo_main import main
        registrar_etapa("ejecutando_juego", raiz)
        resultado = main()
        registrar_etapa(f"salida_normal={resultado}", raiz)
        return resultado

    return ejecutar(arrancar, raiz)


if __name__ == "__main__":
    sys.exit(principal())
