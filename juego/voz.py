"""Salida de voz y braille mediante el lector de pantalla (NVDA, JAWS...) o SAPI."""
from .i18n import tr
import sys
import re
import time
from collections import deque

from . import formato, genero, palabras, registro
from .plataforma import en_android

# Mientras repasas el historial, los mensajes que llegan no te llevan al final: si no, con el GPS o los partes del día
# hablando, Re Pág se quedaba siempre en el mismo mensaje. Se deja de repasar al llegar al último o tras este rato quieto.
REPASO_PAUSA = 20.0


# Con poco detalle se quitan las frases que solo explican qué tecla pulsar: quien ya conoce el juego no las necesita.
_INSTRUCCION = re.compile(tr(r"^(Pulsa |Usa las flechas|Abre el móvil|Con la tecla|Intro para|Escape para|Flechas |F1 |Cámbialo|Elige |Para |Puedes |Recuerda)"), re.I)


# Los canales que pueden hablar con una voz de Windows aparte, en paralelo al lector de pantalla: la radio de la policía
# (la del escáner y la emisora de servicio) y el GPS (indicaciones, cruces, llegada y piloto). Cada uno con su opción
# voz_canal_<nombre> («lector» o «windows») y su velocidad y volumen (voz_canal_<nombre>_velocidad, _volumen).
CANALES = ("policia", "gps")
# Cuántos segundos vale un aviso que espera turno en su canal, y si lo nuevo deja sin valor lo que espera (el GPS solo
# necesita su última indicación; la radio de la policía dice cosas distintas y no se pierde ninguna mientras valga).
CANAL_CADUCA = {"policia": 30.0, "gps": 8.0}
CANAL_SOLO_ULTIMO = {"policia": False, "gps": True}
CANAL_COLA = 6                   # avisos esperando como mucho en un canal: si llegan más, se va el más antiguo


def _sapi_nueva():
    from accessible_output2.outputs.sapi5 import SAPI5
    return SAPI5()


_AVISADOS = set()


def _anotar(clave, texto):
    """Apunta en el registro un fallo de la voz solo la primera vez: estas comprobaciones se hacen en cada fotograma."""
    if clave not in _AVISADOS:
        _AVISADOS.add(clave)
        registro.excepcion("voz", texto)


def _sapi_hablando(salida):
    """¿Está hablando esa voz de Windows? None si no se puede saber."""
    try:
        return int(salida.object.Status.RunningState) == 2         # 1, ha acabado; 2, está hablando (SAPI)
    except Exception:
        _anotar("estado", "No se puede saber si la voz de Windows de un canal está hablando")
        return None


class CanalVoz:
    """Un canal con su propia voz de Windows, aparte del lector de pantalla: habla a la vez que él, sin cortarle ni que
    él le corte. Tiene su cola: un aviso espera a que acabe el anterior del canal, salvo que se pida interrumpir, y se
    tira el que ya no vale (ha esperado más de lo que vale, o, en el GPS, ha llegado una indicación más nueva)."""

    def __init__(self, nombre, crear=None):
        self.nombre = nombre
        self.caduca = CANAL_CADUCA.get(nombre, 15.0)
        self.solo_ultimo = CANAL_SOLO_ULTIMO.get(nombre, False)
        self.cola = deque()
        self.salida = None
        self.ajustes = None
        self._crear = crear or _sapi_nueva
        self._fallo = False

    def abrir(self):
        """La voz de Windows del canal, abierta la primera vez que hace falta. None si no se puede abrir."""
        if self.salida is None and not self._fallo:
            try:
                self.salida = self._crear()
            except Exception:
                registro.excepcion("voz", "No se pudo abrir la voz de Windows del canal %s; va por el lector" % self.nombre)
                self._fallo = True
                return None
            if self.ajustes is not None:
                a, self.ajustes = self.ajustes, None
                self.ajustar(*a)
        return self.salida

    def ajustar(self, velocidad, tono, volumen):
        if (velocidad, tono, volumen) == self.ajustes:
            return
        self.ajustes = (velocidad, tono, volumen)
        s = self.salida
        if s is None:
            return
        for poner, valor, minimo, maximo in ((getattr(s, "set_rate", None), velocidad, -10, 10), (getattr(s, "set_pitch", None), tono, -10, 10),
                                             (getattr(s, "set_volume", None), volumen, 0, 100)):
            try:
                if poner is not None:
                    poner(max(minimo, min(maximo, int(valor))))
            except Exception:
                _anotar("ajuste", "La voz de Windows de un canal no acepta su velocidad, tono o volumen")

    def poner(self, texto, interrumpir=False, ahora=None):
        """Un aviso al canal. Devuelve False si la voz del canal no se puede abrir (entonces lo dice el lector)."""
        if self.abrir() is None:
            return False
        ahora = time.monotonic() if ahora is None else ahora
        if interrumpir:
            self.cola.clear()
            return self._hablar(texto, True)
        if self.solo_ultimo:
            self.cola.clear()                                    # lo que esperaba ya no vale: va lo nuevo
        self.cola.append((texto, ahora))
        while len(self.cola) > CANAL_COLA:
            self.cola.popleft()
        self.avanzar(ahora)
        return True

    def avanzar(self, ahora=None):
        """Si el canal está callado, dice el siguiente aviso que aún vale. Se llama en cada fotograma (Voz.paso)."""
        if not self.cola or self.salida is None or _sapi_hablando(self.salida):
            return
        ahora = time.monotonic() if ahora is None else ahora
        while self.cola:
            texto, t = self.cola.popleft()
            if ahora - t <= self.caduca:
                self._hablar(texto, False)
                return

    def _hablar(self, texto, interrumpir):
        try:
            self.salida.speak(texto, interrupt=interrumpir)
            return True
        except Exception:
            registro.excepcion("voz", "La voz de Windows del canal %s falló al hablar" % self.nombre)
            return True

    def callar(self):
        self.cola.clear()
        if self.salida is not None:
            try:
                self.salida.silence()
            except Exception:
                _anotar("callar_" + self.nombre, "La voz de Windows del canal %s no se pudo callar" % self.nombre)


def _pulir(texto):
    texto = genero.resolver(str(texto))          # «Bienvenid[o|a]» queda como le corresponde al protagonista
    texto = palabras.pulir(texto)                # en otro idioma, ninguna palabra suelta en español
    return formato.en_moneda(texto)              # el dinero, en la moneda de donde estás (sin una propia, tal cual)


def resumir(texto, entero=None):
    """El mismo mensaje sin las frases de instrucciones. Si todo eran instrucciones, se deja como estaba.
    Lo que va en `entero` se dice siempre, aunque empiece como una instrucción: el nombre de la opción de un menú
    («Puedes atacar a la gente de la calle: sí») o la explicación que se ha pedido con F1."""
    hueco = "\x00"
    if entero and entero in texto:
        texto = texto.replace(entero, hueco, 1)
    else:
        entero = None
    partes = re.split(r"(?<=[.!?])\s+", texto)
    quedan = [f for f in partes if hueco in f or not _INSTRUCCION.match(f)]
    dicho = " ".join(quedan) if quedan else texto
    return dicho.replace(hueco, entero) if entero else dicho


class Voz:
    def __init__(self, sapi=False, muda=False, android=None):
        self.historial = deque(maxlen=300)
        self.cursor = 0
        self.repaso_t = -1e9         # cuándo se pulsó por última vez Re Pág o Av Pág
        # Aparte, solo lo que dicen los demás jugadores y el servidor (chat, avisos, quién entra y sale): se repasa con
        # Mayúsculas Re Pág y Av Pág sin que se mezcle con las teclas y los menús.
        self.mensajes = deque(maxlen=100)
        self.cursor_msj = 0
        self.muda = muda
        self.android = en_android() if android is None else bool(android)
        self.salida = None
        self.registro = []          # usado por las pruebas
        self.al_hablar = None       # función(texto): el juego baja el ambiente mientras se habla
        self.detalle = "normal"     # mucho, normal o poco
        self.sapi = sapi
        self._ajustes = (0, 0, 100)
        self.canales = {}            # nombre: CanalVoz, los que hablan con su propia voz de Windows
        self.crear_canal = None      # para las pruebas: función() que devuelve la voz de Windows de un canal
        if not muda:
            self._iniciar(sapi)

    def _iniciar(self, sapi):
        if self.android:
            try:
                from .voz_android import crear_salida
                self.salida = crear_salida()
                self.sapi = True       # voz propia de Android, no SAPI de escritorio
                self.ajustar_sapi(*self._ajustes)
            except Exception:
                registro.excepcion("voz", "No se pudo abrir TextToSpeech de Android")
                print("PUERTOBRAVO_TTS_SIN_SALIDA", file=sys.stderr, flush=True)
                self.salida = None
                self.sapi = True       # no intentar canales SAPI ni accessible_output2
            return
        try:
            if sapi:
                from accessible_output2.outputs.sapi5 import SAPI5
                self.salida = SAPI5()
                self.sapi = True
                self.ajustar_sapi(*self._ajustes)
            else:
                # Con su propia caché de COM y sin rendirse si JAWS falla: prueba NVDA, SAPI... (juego/lector.py)
                from . import lector
                self.salida = lector.crear_salida(avisar=lambda nombre, mensaje, e: registro.aviso(
                    "voz", "Salida de voz %s: %s" % (nombre, mensaje), error="%s: %s" % (type(e).__name__, e)))
                self.sapi = False
                if not self.salida.outputs:
                    registro.aviso("voz", "Ningún lector de pantalla disponible; se usa la voz de Windows")
                    self._iniciar(True)
        except Exception:
            registro.excepcion("voz", "No se pudo abrir la salida de voz")
            self.salida = None
            if not sapi:
                try:                             # último recurso: la voz de Windows
                    self._iniciar(True)
                except Exception:
                    pass

    def cambiar(self, sapi):
        self.callar()                    # que la voz de antes no se quede a media frase con su hilo de sonido en marcha
        self.callar_canales()
        if self.android:
            self.ajustar_sapi(*self._ajustes)
            return                       # en Android no se selecciona SAPI ni un lector de escritorio
        self._iniciar(sapi)

    def canal_aparte(self, canal):
        """El CanalVoz por el que va ese canal, o None si va por la voz de siempre: con su opción en «windows» y solo si
        el juego habla con un lector de pantalla (con la voz de Windows de siempre, todo sigue por ella, sin dos voces de
        Windows a la vez)."""
        cfg = getattr(self, "cfg", None)
        if not canal or cfg is None or self.sapi or self.android or self.salida is None:
            return None
        try:
            if cfg["voz_canal_" + canal] != "windows":
                return None
            ajustes = (cfg["voz_canal_%s_velocidad" % canal], cfg["voz_tono"], cfg["voz_canal_%s_volumen" % canal])
        except KeyError:
            return None
        c = self.canales.get(canal)
        if c is None:
            c = self.canales[canal] = CanalVoz(canal, self.crear_canal)
        c.ajustar(*ajustes)
        return c

    def paso(self):
        """Procesa callbacks Android y hace avanzar los canales de escritorio."""
        if self.android:
            self.configurar_fondo()
        if self.android and self.salida is not None:
            paso = getattr(self.salida, "paso", None)
            if paso is not None:
                paso()
        for c in self.canales.values():
            c.avanzar()

    def callar_canales(self):
        for c in self.canales.values():
            c.callar()

    def ajustar_sapi(self, velocidad, tono, volumen):
        """Aplica los ajustes propios; en Android los convierte a sus escalas."""
        self._ajustes = (velocidad, tono, volumen)
        s = self.salida
        if not self.sapi or s is None or self.muda:
            return
        if self.android:
            ajustes = ((getattr(s, "set_rate", None), 2.0 ** (max(-10, min(10, int(velocidad))) / 10.0)),
                       (getattr(s, "set_pitch", None), 2.0 ** (max(-10, min(10, int(tono))) / 10.0)),
                       (getattr(s, "set_volume", None), max(0, min(100, int(volumen))) / 100.0))
            for poner, valor in ajustes:
                try:
                    if poner is not None:
                        poner(valor)
                except Exception:
                    _anotar("ajuste_android", "TextToSpeech no acepta su velocidad, tono o volumen")
            return
        for poner, valor, minimo, maximo in ((getattr(s, "set_rate", None), velocidad, -10, 10), (getattr(s, "set_pitch", None), tono, -10, 10),
                                             (getattr(s, "set_volume", None), volumen, 0, 100)):
            try:
                if poner is not None:
                    poner(max(minimo, min(maximo, int(valor))))
            except Exception:
                _anotar("ajuste", "La voz de Windows de un canal no acepta su velocidad, tono o volumen")

    def decir(self, texto, interrumpir=False, guardar=True, hablar=True, canal=None, entero=None):
        """Dice un texto. Los avisos del juego no interrumpen; los menús sí. Con canal («policia», «gps»), si su opción
        lo manda a la voz de Windows, lo dice esa voz aparte, sin cortar al lector; interrumpir solo corta a su canal.
        Con poco detalle se quitan las instrucciones, pero nunca lo que va en `entero` (el nombre de una opción)."""
        if not texto:
            return
        if self.android:
            self.configurar_fondo()
        texto = _pulir(texto)
        if self.detalle == "poco":
            texto = resumir(texto, _pulir(entero) if entero else None)
        aparte = self.canal_aparte(canal) if canal and not self.muda else None
        registro.voz(texto, canal if aparte is not None else None)
        if self.al_hablar is not None:
            self.al_hablar(texto)
        if guardar:
            self._guardar(texto)
        if self.muda:
            self.registro.append(texto)
            if len(self.registro) > 2000:
                del self.registro[:1000]
            return
        if self.salida is None or not hablar:
            return
        if aparte is not None and aparte.poner(texto, interrumpir):
            try:
                self.salida.braille(texto)                       # al braille, como lo demás; el lector no lo lee
            except Exception:
                _anotar("braille", "El lector no acepta el braille de lo que dice un canal de voz")
            return
        try:
            self.salida.speak(texto, interrupt=interrumpir)
            try:
                self.salida.braille(texto)
            except Exception:
                pass
        except Exception:
            pass

    def mostrar(self, texto):
        """Para cuando suena una voz grabada: el texto no se lee, pero va al braille, al historial y al registro."""
        texto = _pulir(texto)
        registro.voz(texto)
        self._guardar(texto)
        if self.muda:
            self.registro.append(texto)
            return
        self.callar()
        if self.salida is not None:
            try:
                self.salida.braille(texto)
            except Exception:
                pass

    def hablando(self):
        """True/False si la salida propia lo sabe; None con lector o estado ilegible."""
        if self.muda or not self.sapi:
            return None
        if self.android:
            if self.salida is None:
                return False                  # no dejar una escena seguida esperando a un motor que no existe
            try:
                return self.salida.hablando()
            except Exception:
                registro.excepcion("voz", "No se pudo consultar el estado de TextToSpeech")
                return None
        if self.salida is None:
            return None
        try:
            return int(self.salida.object.Status.RunningState) == 2         # 1, ha acabado; 2, está hablando (SAPI)
        except Exception:
            return None

    def callar(self):
        if self.salida is not None and not self.muda:
            try:
                if hasattr(self.salida, "callar"):
                    self.salida.callar()         # el lector, con su orden de silencio: sin el «en blanco» de NVDA (issue 136)
                else:
                    self.salida.speak("", interrupt=True)
            except Exception:
                pass

    def configurar_fondo(self):
        """Traslada «callar_sin_foco» a la salida Android, sin afectar a escritorio."""
        if not self.android:
            return
        cfg = getattr(self, "cfg", None)
        metodo = getattr(self.salida, "configurar_fondo", None)
        if cfg is None or metodo is None:
            return
        try:
            callar = cfg["callar_sin_foco"]
        except (KeyError, TypeError):
            callar = True
        try:
            metodo(not callar)
        except Exception:
            registro.excepcion("voz", "No se pudo aplicar la opción de voz en segundo plano")

    def foco(self, presente):
        """Notifica foco de ventana sólo a salidas que lo necesitan (Android TTS)."""
        if not self.android:
            return
        self.configurar_fondo()
        metodo = getattr(self.salida, "foco", None)
        if metodo is None:
            return
        try:
            metodo(presente)
        except Exception:
            registro.excepcion("voz", "No se pudo aplicar el foco de la salida de voz")

    def cerrar(self):
        """Libera una salida con ciclo de vida propio; las de escritorio no cambian."""
        if not self.android:
            return
        metodo = getattr(self.salida, "cerrar", None)
        if metodo is None:
            return
        try:
            metodo()
        except Exception:
            registro.excepcion("voz", "No se pudo cerrar la salida de voz")
        if self.android:
            self.salida = None

    def _guardar(self, texto):
        """Un mensaje al historial. Con la opción de seguir al final (la de siempre), el repaso salta a él; si no, y
        estabas repasando, te quedas en el mismo mensaje."""
        al_final = self.cursor >= len(self.historial) - 1
        lleno = len(self.historial) == self.historial.maxlen
        self.historial.append(texto)
        cfg = getattr(self, "cfg", None)
        if self.repasando():
            if lleno:
                self.cursor = max(0, self.cursor - 1)           # el más antiguo se ha ido: el tuyo está un puesto antes
        elif al_final or cfg is None or cfg["historial_al_final"]:
            self.cursor = len(self.historial) - 1
        elif lleno:
            self.cursor = max(0, self.cursor - 1)               # el más antiguo se ha ido: el tuyo está un puesto antes

    def apuntar_mensaje(self, texto):
        """Un mensaje de otro jugador o del servidor, a su historial aparte. Se dice como siempre; esto solo lo guarda."""
        if not texto:
            return
        texto = palabras.pulir(genero.resolver(str(texto)))
        al_final = self.cursor_msj >= len(self.mensajes) - 1
        self.mensajes.append(texto)
        if al_final:
            self.cursor_msj = len(self.mensajes) - 1

    def repasar_mensajes(self, delta):
        """Mayúsculas Re Pág, Av Pág y punto: el anterior, el siguiente o el último de los mensajes de los jugadores y del
        servidor. Lo que se dice al repasar no entra en ningún historial."""
        if not self.mensajes:
            self.decir(tr("Todavía no hay mensajes de otros jugadores ni del servidor."), True, False)
            return
        if delta == 0:
            self.cursor_msj = len(self.mensajes) - 1
            self.decir(tr("Último mensaje. ") + self.mensajes[self.cursor_msj], True, False)
            return
        nuevo = self.cursor_msj + delta
        if nuevo < 0 or nuevo >= len(self.mensajes):
            self.decir((tr("Primer mensaje. ") if nuevo < 0 else tr("Último mensaje. ")) + self.mensajes[self.cursor_msj], True, False)
            return
        self.cursor_msj = nuevo
        self.decir(self.mensajes[nuevo], True, False)

    def repasando(self):
        return time.monotonic() - self.repaso_t < REPASO_PAUSA

    def _marcar_repaso(self):
        """Al llegar al último mensaje dejas de repasar: los nuevos vuelven a llevarte al final."""
        self.repaso_t = -1e9 if self.cursor >= len(self.historial) - 1 else time.monotonic()

    def repasar_extremo(self, al_final):
        """Control Re Pág y Control Av Pág: el primer mensaje del historial, o el último."""
        if not self.historial:
            self.decir(tr("No hay mensajes."), True, False)
            return
        self.cursor = len(self.historial) - 1 if al_final else 0
        self._marcar_repaso()
        self.decir((tr("Último. ") if al_final else tr("Primero. ")) + self.historial[self.cursor], True, False)

    def repasar(self, delta):
        """Recorre el historial de mensajes (delta -1 anterior, +1 siguiente, 0 repetir)."""
        if not self.historial:
            self.decir(tr("No hay mensajes."), True, False)
            return
        nuevo = self.cursor + delta
        self.cursor = max(0, min(len(self.historial) - 1, nuevo))
        self._marcar_repaso()
        # Si ya no hay más, se dice: así se sabe que la tecla ha llegado al borde y no que no responde.
        borde = tr("Primero. ") if nuevo < 0 else tr("Último. ") if delta > 0 and nuevo > self.cursor else ""
        self.decir(borde + self.historial[self.cursor], True, False)

    def ultimo(self):
        return self.historial[-1] if self.historial else ""
