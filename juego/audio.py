"""Mezclador de audio 3D propio.

Cada sonido se coloca alrededor del oyente con panorama de potencia constante,
diferencia de tiempo entre oídos, atenuación por distancia y un filtro que
apaga los sonidos que quedan detrás o lejos. Todo se mezcla con numpy y sale
por sounddevice, de modo que también se puede variar el tono (motores, sirenas).

La salida (1.7.4): la de Windows por defecto, siguiéndola si cambia, o la que elija el jugador; si se desconecta, se
vuelve a abrir sola donde toque (salidas.py). Y, si se pide, una segunda salida con lo mismo, para grabar o retransmitir.
"""
import collections
import math
import random
import threading
import time

import numpy as np
from . import registro

SR = 44100
ITD_MAX = 28.0      # muestras de retardo máximo entre oídos
PAD = 32


def apagar(x, corte=900.0):
    """Versión apagada de un sonido (pasa bajos por FFT)."""
    n = len(x)
    if n < 8:
        return x.copy()
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    g = 1.0 / (1.0 + (f / corte) ** 2)
    if x.ndim == 2:
        g = g[:, None]
    return np.fft.irfft(X * g, n, axis=0).astype(np.float32)


# Los sonidos que son señales de ayuda para orientarse: llevan su propio volumen, aparte del de su categoría.
SENALES = ("baliza", "radar", "tono_", "loc_", "sonar", "lugar_", "semaforo", "cruce", "norte")
# Los bucles que no cuentan para el tope de sonidos a la vez: muchos fuegos juntos lo llenaban (foro 1055).
BUCLES_SIN_TOPE = ("fuego",)

# Grabaciones que son música aunque una escena o la puerta de un local las pidan como interfaz o ambiente: siguen el
# volumen de la música (PR 108, 1.8.5). Las bocinas, las voces, las noticias y las señales de los lugares, no.
SONIDOS_MUSICALES = frozenset(("radio_taller", "musica_local", "afinar_orquesta",
    "concierto_rock", "concierto_pop", "flamenco_palmas", "musica_clasica",
    "opera_aria", "organo", "amb_nc_jazz"))


class Canal:
    """Un sonido en reproducción."""

    def __init__(self):
        self.nombre = ""
        self.datos = None
        self.apag = None
        self.largo = 0
        self.pos = 0.0
        self.rate = 1.0
        self.rate_obj = 1.0
        self.bucle = False
        self.vol = 1.0
        self.cat = "efectos"
        self.xy = None          # posición en el mundo o None si es 2D
        self.pan = 0.0
        self.ref = 5.0
        self.maxd = 70.0
        self.gl = self.gr = 0.0
        self.gl_obj = self.gr_obj = 0.0
        self.dl = self.dr = 0.0
        self.dl_obj = self.dr_obj = 0.0
        self.muf = self.muf_obj = 0.0
        self.parando = False
        self.fin = False
        self.estereo = False
        self.nuevo = True
        self.senal = False      # es una señal de ayuda (baliza, radar, tono de puntería): tiene su propio volumen
        self.protegido = False  # señal de orientación: sin oclusión, ni oído amortiguado, ni bajadas de la mezcla
        self.propio = False     # lo tuyo (pasos, disparos, recarga, golpes que recibes): no pierde su sitio por el tope
        self.alto = 0.0         # altura sobre el suelo, en metros
        self.aparente = None
        self.transmision = 1.
        self.sombra = self.filtro = self.velo = 0.
        self.doppler = 1.
        self.ultima_distancia = None
        self.destino_acustico = None
        self.ganancia_obj = 1.
        self.sombra_obj = 0.
        self.desvio = (0., 0.)
        self.t_oclusion = None
        self.reflejo = False
        self.revision = -1
        self.grupo = ""
        self.historial_filtro = None
        self.eco = False        # que le afecte el eco del lugar aunque no sea un efecto del mundo
        self.callar_dentro = False  # un bucle de la calle (una sirena) que se calla en un interior con el mundo en pausa

    def mover(self, x, y):
        self.xy = (x, y)

    def tono(self, r):
        self.rate_obj = max(0.05, float(r))

    def volumen(self, v):
        self.vol = max(0.0, float(v))

    def parar(self):
        self.parando = True

    @property
    def activo(self):
        return not self.fin and not self.parando


HOLGADO = False          # lo pone el juego al arrancar, según la opción Sonido holgado
# Sonidos a la vez (1.8.4, foro: con un tiroteo grande, oleadas y tráfico, el audio se entrecortaba en un equipo modesto).
# Por grado: (los que se admiten de un sonido cualquiera, de uno importante, de una señal de orientación; y cuántos se
# mezclan de verdad en cada trozo con el motor clásico, los más fuertes: los demás siguen su curso en silencio).
LIMITES = {"normal": (52, 56, 60, 0), "reducido": (32, 36, 40, 24), "minimo": (20, 24, 28, 14)}
IMPORTANTES = ("sirena", "explosion", "disparo_", "latido", "_voz", "voz_", "grito", "aviso")
VIGILAR_CADA = 1.5       # segundos entre cada mirada a la salida de sonido
CORTE = 1.5              # sin que la salida pida sonido en este tiempo, se ha cortado (auriculares desconectados)


class Mezclador:
    envolvente = False

    def __init__(self, dispositivo=True, bloque=1024, holgado=False, salida="", extra=""):
        self.holgado = bool(holgado or HOLGADO)     # búfer grande y sin prisas: algo más de retardo a cambio de no dar chasquidos
        self.con_dispositivo = bool(dispositivo)     # sin él (las pruebas, o el motor envolvente) no se vigila ninguna salida
        self.salida = str(salida or "")             # la elegida en las opciones (nombre corto de Windows); vacío = la de Windows
        self.extra = str(extra or "")               # segunda salida, con lo mismo, para grabar o retransmitir
        self.nombre_salida = ""                     # la que está sonando de verdad
        self.bloque = bloque
        self._t_cb = 0.0                            # cuándo pidió sonido la salida por última vez
        self._t_vigila = 0.0
        self._defecto_visto = ""
        self.stream_extra = None
        self.nombre_extra = ""
        self._cola_extra = collections.deque()
        self._lock_extra = threading.Lock()
        self.sonidos = {}
        self.vol_grupos = {"vehiculos": 1., "combate": 1., "dialogo": 1.}
        self.puerta_interior = None
        self.cabina = 0.0              # dentro de un vehículo con las ventanillas subidas: cuánto se amortigua la calle (ventanillas.py)
        self.tomas = {}
        self.datos_tomas = {}
        self.ultima_toma = {}
        self._azar_tomas = random.Random()
        self._var = {}
        self.canales = []
        self._lock = threading.Lock()
        self._ar = np.arange(8192 + PAD, dtype=np.float64)
        self.oyente = (0.0, 0.0, 0.0)
        self.vols = {"maestro": 0.8, "efectos": 1.0, "ambiente": 0.6, "musica": 0.5, "interfaz": 0.8, "senales": 1.0}
        self._lock_cadena = threading.Lock()
        self.diferidos = {}         # sonidos largos que se cargan cuando hacen falta: nombre -> función que los lee
        self._provisional = {}      # lo que suena mientras tanto: el sonido de serie
        self._dif_estado = {}       # nombre -> "cargando" o "listo"
        self.sincrono = False       # en las pruebas se carga al momento, sin hilo
        self.mapa_acustico = None
        self.obstaculos = ()
        self.instante = 0.
        self.tinnitus = False
        self.oido_hasta = self.combate_hasta = self.aviso_hasta = 0.
        self.mundo_pausado = False
        self.entorno = "calle"      # dónde está el oyente: decide el eco en el motor envolvente
        self.altura = 0.0           # altura del oyente sobre el suelo: en helicóptero, lo demás suena por debajo
        self.mono = False           # los dos oídos oyen lo mismo: para quien oye por uno solo
        self.atenuar = True         # bajar el ambiente y la música mientras habla la voz
        self.duck = 1.0             # cuánto están bajados ahora mismo (1 = nada)
        self.duck_hasta = 0.0
        self.tono_mundo = 1.0       # multiplica el tono de todos los sonidos del mundo (efectos de sustancias)
        self.limites = LIMITES["normal"]
        self.prioridad_propios = True  # tus propios sonidos, por delante en el tope de sonidos a la vez (Opciones, Sonido)
        self.stream = None
        self.error = None
        self.errores_carga = {}
        self._usa_sdl = False
        if dispositivo:
            self._abrir(bloque)

    @staticmethod
    def _wasapi(sd, nombre=""):
        """El índice WASAPI de esa salida (por su nombre corto de Windows), o el de la de por defecto si no se da nombre."""
        from . import salidas
        try:
            for h in sd.query_hostapis():
                if "WASAPI" not in h["name"]:
                    continue
                if not nombre:
                    return h["default_output_device"] if h["default_output_device"] >= 0 else None
                for d in h["devices"]:
                    info = sd.query_devices(d)
                    if info["max_output_channels"] > 0 and salidas.coincide(nombre, info["name"]):
                        return d
        except Exception:
            pass
        return None

    def _abrir(self, bloque):
        """Abre SDL en Android; en escritorio conserva WASAPI/PortAudio."""
        from .plataforma import en_android
        from . import salidas
        self._defecto_visto = salidas.por_defecto()
        if en_android():
            self._usa_sdl = True
            tam = 4096 if self.holgado else bloque
            try:
                from .audio_sdl import FlujoSDL
                self.stream = FlujoSDL(self._cb, samplerate=SR, channels=2, blocksize=tam)
                self.stream.start()
            except Exception as e:
                self.error = str(e)
                self.stream = None
                registro.aviso("sonido", "No se pudo abrir la salida SDL de Android", error=e, bloque=tam)
                return
            self.error = None
            self._t_cb = time.monotonic()
            self.nombre_salida = self.stream.nombre
            if self.extra:
                registro.aviso("sonido", "La segunda salida de escritorio no está disponible en Android")
            registro.info("sonido", "Salida SDL de Android abierta", salida=self.nombre_salida,
                          frecuencia=SR, bloque=self.stream.blocksize)
            return
        self._usa_sdl = False
        try:
            import sounddevice as sd
        except Exception as e:
            self.error = str(e)
            return
        intentos = []
        try:
            elegida = self._wasapi(sd, self.salida) if self.salida else None
            if elegida is not None:
                intentos.append((elegida, sd.WasapiSettings(auto_convert=True), 2048 if self.holgado else 512))
            defecto = self._wasapi(sd)
            if defecto is not None and defecto != elegida:
                intentos.append((defecto, sd.WasapiSettings(auto_convert=True), 2048 if self.holgado else 512))
        except Exception:
            pass
        intentos.append((None, None, 4096 if self.holgado else bloque))
        for dispositivo, extra, tam in intentos:
            try:
                self.stream = sd.OutputStream(samplerate=SR, channels=2, dtype="float32", blocksize=tam,
                                              callback=self._cb, latency="high" if self.holgado else "low", device=dispositivo, extra_settings=extra)
                self.stream.start()
                self.error = None
                self._t_cb = time.monotonic()
                try:
                    self.nombre_salida = sd.query_devices(self.stream.device)["name"]
                except Exception:
                    self.nombre_salida = ""
                self._abrir_extra(sd)
                return
            except Exception as e:  # sin tarjeta de sonido: el juego sigue, mudo
                self.error = str(e)
                self.stream = None
                registro.aviso("sonido", "No se pudo abrir la salida de sonido con esta configuración", error=e, bloque=tam, exclusivo=bool(extra))

    # ---------------------------------------------------------------- sonidos
    def poner_limite(self, grado):
        """Cuántos sonidos a la vez (Opciones, Sonido): normal, reducido o mínimo, para equipos modestos."""
        self.limites = LIMITES.get(grado, LIMITES["normal"])

    def es_propio(self, xy, bucle, cat, protegido):
        """¿Es un sonido tuyo? Un efecto corto sin sitio en el mapa: lo que suena en tu cuerpo (tus pasos, tus disparos, la
        recarga, los golpes que te dan). Lo de los demás siempre suena en su sitio; la interfaz y la música van aparte."""
        return self.prioridad_propios and xy is None and not bucle and cat == "efectos" and not protegido

    def registrar(self, nombre, datos):
        banco = self.datos_tomas if isinstance(nombre, tuple) else self.sonidos
        banco[nombre] = np.ascontiguousarray(datos, dtype=np.float32)
        for k in [k for k in list(self._var) if k[0] == nombre]:
            self._var.pop(k, None)

    # ---------------------------------------------------------------- sonidos que se cargan cuando hacen falta
    def diferir(self, nombre, leer):
        """Deja un sonido largo sin cargar. Hasta que haga falta, con ese nombre suena el que ya hubiera."""
        if nombre in self.sonidos:
            self._provisional[nombre] = self.sonidos[nombre]
            self.diferidos[nombre] = leer
            self._dif_estado.pop(nombre, None)

    def pedir(self, nombre):
        """Pide un sonido diferido. Devuelve True cuando ya se puede usar; mientras se carga, False."""
        if nombre not in self.diferidos or self._dif_estado.get(nombre) == "listo":
            return True
        if self._dif_estado.get(nombre) != "cargando":
            self._dif_estado[nombre] = "cargando"
            if self.sincrono:
                self._cargar_diferido(nombre)
                return True
            threading.Thread(target=self._cargar_diferido, args=(nombre,), daemon=True).start()
        return False

    def _cargar_diferido(self, nombre):
        try:
            d = self.diferidos[nombre]()
            if d is not None and len(d) > 8:
                self.registrar(nombre, d)
        except Exception:
            registro.excepcion("sonido", "No se pudo cargar un sonido bajo demanda")
        self._dif_estado[nombre] = "listo"                # si falla, se queda con el de serie y no se reintenta

    def soltar(self, salvo=()):
        """Libera la memoria de los sonidos diferidos que ya no suenan, salvo los indicados."""
        with self._lock:
            en_uso = {c.nombre for c in self.canales if not c.fin}
        for nombre in list(self.diferidos):
            if self._dif_estado.get(nombre) == "listo" and nombre not in salvo and nombre not in en_uso:
                self.registrar(nombre, self._provisional[nombre])
                self._dif_estado.pop(nombre, None)

    def memoria_diferidos(self):
        """Megas que ocupan ahora los sonidos diferidos ya cargados."""
        return sum(self.sonidos[n].nbytes for n in self.diferidos if self._dif_estado.get(n) == "listo") / 1048576.0

    def _variante(self, nombre, bucle, apagado):
        clave = (nombre, bucle, apagado)
        v = self._var.get(clave)
        if v is None:
            d = self.datos_tomas[nombre] if isinstance(nombre, tuple) else self.sonidos[nombre]
            if apagado:
                d = apagar(d)
            if bucle:
                v = np.concatenate([d, d[:2]])
            else:
                v = np.concatenate([d, np.zeros((2,) + d.shape[1:], np.float32)])
            self._var[clave] = v
        return v

    def duracion(self, nombre):
        d = self.sonidos.get(nombre)
        return 0.0 if d is None else len(d) / SR

    # ------------------------------------------------------------ reproducir
    def posicion(self, c):
        """Por qué muestra va un canal."""
        return float(c.pos)

    def encadenar(self, viejo, nombre, corte, **kw):
        """Hace sonar `nombre` a continuación de un canal que ya suena, alineado con él: la muestra `corte` del viejo es
        la muestra cero del nuevo. Sirve para tocar una canción larga por tramos sin que se note la costura."""
        with self._lock_cadena:
            desde = max(0.0, self.posicion(viejo) - corte) if viejo is not None and not viejo.fin else 0.0
            c = self.sonar(nombre, **kw)
            if not c.fin:
                c.pos = min(desde, max(0.0, c.largo - 1.0))
        return c

    def sonar(self, nombre, vol=1.0, tono=1.0, bucle=False, xy=None, pan=0.0,
              ref=5.0, maxd=70.0, cat="efectos", toma=None, reflejo=False):
        if nombre.removesuffix("_interior").removesuffix("_lejos") in SONIDOS_MUSICALES:
            cat = "musica"                                       # con la música a cero, la del local también calla
        c = Canal()
        # Los bucles conservan la misma toma al reanudarse.
        muestra = nombre
        if toma is not None and toma in self.tomas.get(nombre, ()):
            muestra = toma
        elif not bucle and nombre in self.tomas:
            opciones = self.tomas[nombre]
            muestra = self._azar_tomas.choice([k for k in opciones if k != self.ultima_toma.get(nombre)])
            self.ultima_toma[nombre] = muestra
        if cat == "interfaz" and xy is None and not pan and isinstance(muestra, str) and muestra + "@estereo" in self.sonidos:
            muestra += "@estereo"                                # un aviso sin sitio, en estéreo como su archivo (issue 207, packs.py)
        c.muestra = muestra
        d = self.datos_tomas[muestra] if isinstance(muestra, tuple) else self.sonidos.get(muestra)
        if d is None:
            registro.sonido_falta(nombre)
            c.fin = True
            return c
        registro.sonido(nombre)
        from .acustica import grupo_sonoro, protegido, callar_dentro
        c.senal = nombre.startswith(SENALES)
        c.protegido = c.senal or protegido(nombre)
        c.propio = self.es_propio(xy, bucle, cat, c.protegido)
        c.reflejo = reflejo
        prioritario = c.protegido or c.propio
        with self._lock:
            importante = nombre.startswith(IMPORTANTES)
            normal_, importante_, protegido_ = self.limites[:3]
            limite = protegido_ if c.protegido else importante_ if importante else normal_
            # Los fuegos que arden en bucle tampoco cuentan: con media ciudad ardiendo llenaban el tope y ya no sonaban
            # los pasos ni los disparos. Ni los bucles que ahora no se oyen (motores, sirenas y alarmas lejanos): un bucle no
            # cede su sitio, y con muchos lejos el tope se quedaba lleno y los disparos de cerca salían a trozos.
            ocupados = sum(not v.fin and not (v.bucle and (v.nombre.startswith(BUCLES_SIN_TOPE) or self.callado(v))) for v in self.canales)
            # La interfaz y la música (la radio, el hilo musical, Mi música) no cuentan para el tope: el tramo siguiente de
            # una canción siempre entra (1.8.5, issue 130).
            if ocupados >= limite and not bucle and cat not in ("interfaz", "musica"):
                # Sitio por prioridad: una señal de orientación y lo tuyo nunca se quitan, y quitan lo que sea (si no hay
                # nada que quitar, entran igual: en un tiroteo grande no dejas de oír tus pasos ni tus disparos); lo
                # importante (disparos, explosiones, sirenas, voces) quita el ambiente o un efecto corriente, y un sonido
                # corriente solo quita uno que ya casi no se oye. Siempre el que menos se oye.
                def cede(v):
                    if v.fin or v.bucle or v.protegido or v.propio or v.cat in ("interfaz", "musica"):     # la canción de la radio nunca cede (issue 130)
                        return False
                    if prioritario:
                        return True
                    if importante:
                        return v.cat == "ambiente" or not v.nombre.startswith(IMPORTANTES)
                    return max(v.gl_obj, v.gr_obj) < .03
                menor = min((v for v in self.canales if cede(v)), key=lambda v: max(v.gl_obj, v.gr_obj), default=None)
                if menor is not None:
                    menor.fin = True
                elif not prioritario:
                    c.fin = True
                    return c
            if c.protegido and not bucle and ocupados > 20:
                self.aviso_hasta = time.monotonic() + .35
        c.nombre = nombre
        c.grupo = grupo_sonoro(nombre, cat)
        c.estereo = d.ndim == 2
        c.largo = len(d)
        if self.envolvente:
            c.datos = d  # OpenAL sube esta toma en la siguiente actualización.
        else:
            c.datos = self._variante(muestra, bucle, False)
            if xy is not None and not c.estereo:
                c.apag = self._variante(muestra, bucle, True)
        c.rate = c.rate_obj = max(0.05, float(tono))
        c.bucle = bucle
        c.callar_dentro = bucle and callar_dentro(nombre)
        c.vol = vol
        c.cat = cat
        c.xy = xy
        c.pan = pan
        c.ref = ref
        c.maxd = maxd
        self._calcular(c)
        c.gl, c.gr, c.dl, c.dr, c.muf = c.gl_obj, c.gr_obj, c.dl_obj, c.dr_obj, c.muf_obj
        if bucle:
            c.gl = c.gr = 0.0      # los bucles entran con fundido
        with self._lock:
            self.canales.append(c)
        return c

    def situar_oyente(self, x, y, rumbo):
        self.oyente = (x, y, rumbo)

    def hablando(self, texto):
        """La voz va a decir algo: durante lo que tarde, el ambiente y la música bajan para que se entienda."""
        self.duck_hasta = max(self.duck_hasta, time.time() + min(9.0, 0.7 + len(str(texto)) / 15.0))

    def mezcla_escena(self, c):
        from .acustica import trayectoria
        xy = c.xy
        # las señales de orientación conservan su dirección y su nivel de siempre: no se tapan ni se desvían
        espacial = self.mapa_acustico and xy is not None and not (c.protegido or c.reflejo)
        if espacial and c.revision != self.instante:
            oyente = self.oyente[:2]
            d = math.dist(oyente, xy)
            c.destino_acustico, c.ganancia_obj, c.sombra_obj = None, 1., 0.
            if d < min(180., c.maxd) and max(self.altura, c.alto) < 10:
                coches = ((v.x, v.y) for v in self.obstaculos if not v.muerto
                          and c not in (v.canal, v.sirena, v.alarma, v.fuego))
                aparente, c.ganancia_obj, c.sombra_obj = trayectoria(
                    self.mapa_acustico, oyente, xy, coches, self.altura, c.alto)
                if aparente != xy:
                    c.destino_acustico = aparente
            if c.grupo == "vehiculos" and c.ultima_distancia is not None:
                dt = self.instante - c.revision
                delta = d - c.ultima_distancia
                velocidad = delta / dt if 0 < dt < .5 and abs(delta) < 15 else 0.
                c.doppler = 343. / (343. + max(-65., min(65., velocidad)))
            c.ultima_distancia, c.revision = d, self.instante
        if espacial:
            ahora = time.monotonic()
            # Los disparos nacen con la acústica del sitio. Los motores ya en marcha
            # cruzan el borde de la sombra gradualmente, incluso entre dos sondeos.
            tau = .23 if c.ganancia_obj < c.transmision else .16
            paso = 1. if c.t_oclusion is None else -math.expm1(-(ahora - c.t_oclusion) / tau)
            c.t_oclusion = ahora
            c.transmision += paso * (c.ganancia_obj - c.transmision)
            c.sombra += paso * (c.sombra_obj - c.sombra)
            punto = c.destino_acustico or xy
            ox, oy = c.desvio
            ox += paso * (punto[0] - xy[0] - ox)
            oy += paso * (punto[1] - xy[1] - oy)
            c.desvio = ox, oy
            c.aparente = xy[0] + ox, xy[1] + oy
        else:
            c.aparente, c.transmision, c.sombra = None, 1., 0.
            c.desvio, c.t_oclusion = (0., 0.), None
            c.revision = -1
        g = c.transmision
        g *= self.vol_grupos.get(c.grupo, 1.)
        if c.grupo == "ambiente" and c.cat == "interfaz":
            g *= self.vols["ambiente"] * self.duck
        c.filtro = max(c.sombra, c.velo)
        if not c.protegido and c.cat != "interfaz" and c.grupo != "dialogo":
            ahora = time.monotonic()
            oido = min(1., max(0., self.oido_hasta - ahora) / 2.) if self.tinnitus else 0.
            if c.propio:
                oido *= .5                                   # con el pitido de oídos, lo tuyo se oye menos, pero se oye
            c.filtro = max(c.filtro, oido * .88)
            g *= 1. - .28 * oido
            if c.grupo in ("ambiente", "vehiculos", "musica"):
                g *= 1. - min(1., max(0., self.combate_hasta - ahora)) * (.45 if c.grupo == "ambiente" else .23)
            if c.grupo in ("vehiculos", "combate", "ambiente") and not c.propio:
                g *= 1. - .3 * min(1., max(0., self.aviso_hasta - ahora) / .25)
            if c.grupo == "vehiculos":
                g *= .7 + .3 * self.duck
        if self.cabina and xy and not c.protegido and c.cat != "interfaz" and c.grupo not in ("dialogo", "musica")                 and math.dist(self.oyente[:2], xy) > 4.:           # la calle, desde dentro del coche con las ventanillas subidas
            c.filtro = max(c.filtro, .8 * self.cabina)
            g *= 1. - .45 * self.cabina
        if self.puerta_interior and xy and c.grupo == "vehiculos":
            c.filtro = max(.7, c.filtro)
            return g * .3, self.puerta_interior
        return g, c.aparente or xy

    def pausar_canal(self, c):
        if self.puerta_interior and c.xy and c.grupo == "vehiculos":
            # La calle se oye desde dentro, amortiguada, aunque el mundo esté en pausa; pero entonces nada se mueve, y una
            # sirena que pasaba se quedaría sonando fija en la puerta: esa calla hasta que el mundo vuelve a correr.
            return self.mundo_pausado and c.callar_dentro
        return self.mundo_pausado and c.cat in ("efectos", "ambiente")

    def _calcular(self, c):
        factor, aparente = self.mezcla_escena(c)
        g = factor * c.vol * self.vols.get(c.cat, 1.0)
        if c.senal:
            g *= self.vols["senales"]
        if c.cat in ("ambiente", "musica"):
            g *= self.duck
        if c.xy is None:
            p = max(-1.0, min(1.0, c.pan))
            a = (p + 1.0) * math.pi / 4.0
            if c.estereo:
                c.gl_obj = g * min(1.0, 1.0 - p)
                c.gr_obj = g * min(1.0, 1.0 + p)
            else:
                c.gl_obj = g * math.cos(a) * 1.3
                c.gr_obj = g * math.sin(a) * 1.3
            c.dl_obj = c.dr_obj = 0.0
            c.muf_obj = 0.0
            return
        ox, oy, rumbo = self.oyente
        # la dirección, la del punto aparente (esquina o puerta); la distancia, la de la fuente de verdad
        dx = aparente[0] - ox
        dy = aparente[1] - oy
        horizontal = math.hypot(dx, dy)
        d = math.dist(c.xy, (ox, oy))
        if self.altura > 0 and c.cat in ("efectos", "ambiente"):    # volando, la calle queda abajo: más lejos cuanto más alto
            d = math.hypot(d, self.altura - c.alto)                  # (las señales y la interfaz, no: con ellas te orientas)
        if d >= c.maxd:
            c.gl_obj = c.gr_obj = 0.0
            return
        if d > c.ref:
            g *= c.ref / (c.ref + 1.2 * (d - c.ref))
        borde = c.maxd * 0.25
        if d > c.maxd - borde:
            g *= (c.maxd - d) / borde
        if horizontal < 0.5:
            p = 0.0
            detras = 0.0
        else:
            rel = math.radians(math.degrees(math.atan2(dx, dy)) - rumbo)
            p = math.sin(rel)
            detras = max(0.0, -math.cos(rel))
            cerca = min(1.0, horizontal / 2.0) * horizontal / max(horizontal, d)
            p *= cerca
            detras *= cerca
        a = (p + 1.0) * math.pi / 4.0
        g *= 1.0 - 0.3 * detras
        c.gl_obj = g * math.cos(a) * 1.3
        c.gr_obj = g * math.sin(a) * 1.3
        c.dl_obj = ITD_MAX * p if p > 0 else 0.0
        c.dr_obj = -ITD_MAX * p if p < 0 else 0.0
        c.muf_obj = min(0.95, max(c.filtro, 0.7 * detras + 0.45 * min(1.0, d / c.maxd)))

    def callado(self, c):
        """¿Este sonido no se oye ahora (lejos, o con su volumen a cero)? Lo dice su último cálculo de volumen."""
        return max(c.gl_obj, c.gr_obj) < 1e-4

    def actualizar(self):
        """Recalcula la posición relativa de todos los sonidos. Una vez por fotograma."""
        self.vigilar()
        with self._lock:
            self.canales = [c for c in self.canales if not c.fin]
            lista = list(self.canales)
        voz_grabada = any(c.nombre == "_voz_escena" and c.activo for c in lista)
        objetivo = .45 if self.atenuar and (voz_grabada or time.time() < self.duck_hasta) else 1.
        self.duck += (objetivo - self.duck) * (0.35 if objetivo < self.duck else 0.08)      # baja rápido y vuelve despacio
        for c in lista:
            self._calcular(c)

    def parar_todo(self, cats=("efectos", "ambiente")):
        with self._lock:
            for c in self.canales:
                if c.cat in cats:
                    c.parando = True

    # ----------------------------------------------------------------- mezcla
    def _leer(self, d, idx, L, bucle):
        if bucle:
            idx = np.mod(idx, L)
        else:
            idx = np.clip(idx, 0.0, float(L))
        i0 = idx.astype(np.int64)
        fr = (idx - i0).astype(np.float32)
        if d.ndim == 2:
            fr = fr[:, None]
        a = d[i0]
        return a + (d[i0 + 1] - a) * fr

    def render(self, n):
        mix = np.zeros((n, 2), np.float32)
        with self._lock:
            lista = list(self.canales)
        rampa = self._ar[:n].astype(np.float32) / max(1, n)
        callados = self._sobran(lista)
        for c in lista:
            if c.fin:
                continue
            if c in callados:
                # Hay más de los que el equipo puede mezclar (Sonidos a la vez): los que menos se oyen siguen su curso
                # sin sonar este trozo, como los que están demasiado lejos.
                c.pos += n * (c.rate * self.tono_mundo if c.cat in ("efectos", "ambiente") else c.rate)
                if c.bucle:
                    c.pos %= c.largo
                elif c.pos >= c.largo:
                    c.fin = True
                c.gl = c.gr = 0.0
                continue
            if self.pausar_canal(c) and not c.parando:
                continue
            c.rate += (c.rate_obj * c.doppler - c.rate) * 0.4
            r = c.rate * self.tono_mundo if c.cat in ("efectos", "ambiente") else c.rate
            L = c.largo
            gl1, gr1 = (0.0, 0.0) if c.parando else (c.gl_obj, c.gr_obj)
            if c.gl < 1e-4 and c.gr < 1e-4 and gl1 < 1e-4 and gr1 < 1e-4 and not c.parando:
                # No se oye (está lejos o con el volumen a cero): avanza sin gastar cálculo. Con muchas sirenas y motores, esto es lo que evita los tirones.
                c.pos += n * r
                if c.bucle:
                    c.pos %= L
                elif c.pos >= L:
                    c.fin = True
                c.dl, c.dr, c.muf = c.dl_obj, c.dr_obj, c.muf_obj
                continue
            if c.estereo or c.xy is None:
                idx = c.pos + self._ar[:n] * r
                s = self._leer(c.datos, idx, L, c.bucle)
                if c.filtro > .01:
                    # Media móvil causal; conserva las últimas muestras entre bloques.
                    if c.historial_filtro is None:
                        c.historial_filtro = np.zeros((15,) + s.shape[1:], dtype=np.float32)
                    tramo = np.concatenate((c.historial_filtro, s))
                    suma = np.cumsum(np.concatenate((np.zeros_like(tramo[:1]), tramo)), axis=0)
                    s = s + c.filtro * ((suma[16:] - suma[:-16]) / 16. - s)
                    c.historial_filtro = tramo[-15:].copy()
                else:
                    c.historial_filtro = None
                if c.estereo:
                    mix[:, 0] += s[:, 0] * (c.gl + (gl1 - c.gl) * rampa)
                    mix[:, 1] += s[:, 1] * (c.gr + (gr1 - c.gr) * rampa)
                else:
                    mix[:, 0] += s * (c.gl + (gl1 - c.gl) * rampa)
                    mix[:, 1] += s * (c.gr + (gr1 - c.gr) * rampa)
            else:
                idx = c.pos + (self._ar[:n + PAD] - PAD) * r
                s = self._leer(c.datos, idx, L, c.bucle)
                if c.muf > 0.02 or c.muf_obj > 0.02:
                    sm = self._leer(c.apag, idx, L, c.bucle)
                    m = np.empty(n + PAD, np.float32)
                    m[:PAD] = c.muf
                    m[PAD:] = c.muf + (c.muf_obj - c.muf) * rampa
                    s = s + (sm - s) * m
                base = s[PAD:]
                if c.dl > 0.01 or c.dl_obj > 0.01:
                    q = PAD + self._ar[:n] - (c.dl + (c.dl_obj - c.dl) * rampa)
                    izq = np.interp(q, self._ar[:n + PAD], s)
                else:
                    izq = base
                if c.dr > 0.01 or c.dr_obj > 0.01:
                    q = PAD + self._ar[:n] - (c.dr + (c.dr_obj - c.dr) * rampa)
                    der = np.interp(q, self._ar[:n + PAD], s)
                else:
                    der = base
                mix[:, 0] += izq * (c.gl + (gl1 - c.gl) * rampa)
                mix[:, 1] += der * (c.gr + (gr1 - c.gr) * rampa)
                c.dl, c.dr, c.muf = c.dl_obj, c.dr_obj, c.muf_obj
            c.gl, c.gr = gl1, gr1
            c.pos += n * r
            if c.bucle:
                c.pos %= L
            elif c.pos >= L:
                c.fin = True
            if c.parando and gl1 == 0.0:
                c.fin = True
        mix *= self.vols["maestro"]
        if self.mono:
            m = mix.mean(axis=1)
            mix[:, 0] = m
            mix[:, 1] = m
        np.tanh(mix, out=mix)
        return mix

    def _sobran(self, lista):
        """Los canales que no se mezclan en este trozo: los que menos se oyen, si hay más de los que deja el grado de
        Sonidos a la vez. Nunca una señal de orientación, un sonido tuyo, la interfaz, la música ni una voz."""
        tope = self.limites[3] if len(self.limites) > 3 else 0
        if not tope:
            return ()
        oidos = [c for c in lista if not c.fin and (c.gl_obj > 1e-4 or c.gr_obj > 1e-4 or c.gl > 1e-4 or c.gr > 1e-4)]
        if len(oidos) <= tope:
            return ()
        fijos = [c for c in oidos if c.protegido or c.propio or c.cat in ("interfaz", "musica") or c.grupo == "dialogo"]
        resto = sorted((c for c in oidos if not (c.protegido or c.propio or c.cat in ("interfaz", "musica") or c.grupo == "dialogo")),
                       key=lambda c: max(c.gl_obj, c.gr_obj), reverse=True)
        return set(resto[max(0, tope - len(fijos)):])

    def _cb(self, salida, frames, tiempo, estado):
        self._t_cb = time.monotonic()
        try:
            salida[:] = self.render(frames)
        except Exception:
            salida.fill(0)
        if self.stream_extra is not None:                # lo mismo, para la segunda salida
            with self._lock_extra:
                self._cola_extra.append(salida.copy())
                while sum(len(b) for b in self._cola_extra) > SR // 4:     # sin acumular retraso: lo viejo se tira
                    self._cola_extra.popleft()

    def _cb_extra(self, salida, frames, tiempo, estado):
        pos = 0
        with self._lock_extra:
            while pos < frames and self._cola_extra:
                b = self._cola_extra[0]
                k = min(frames - pos, len(b))
                salida[pos:pos + k] = b[:k]
                if k == len(b):
                    self._cola_extra.popleft()
                else:
                    self._cola_extra[0] = b[k:]
                pos += k
        if pos < frames:
            salida[pos:] = 0

    def _abrir_extra(self, sd):
        """La segunda salida: otra tarjeta, unos auriculares o un cable virtual para grabar o retransmitir."""
        self._cerrar_extra()
        if not self.extra or self.stream is None:
            return
        d = self._wasapi(sd, self.extra)
        if d is None or d == getattr(self.stream, "device", None):
            return
        try:
            self.stream_extra = sd.OutputStream(samplerate=SR, channels=2, dtype="float32", blocksize=self.stream.blocksize or 512,
                                                callback=self._cb_extra, latency="high", device=d, extra_settings=sd.WasapiSettings(auto_convert=True))
            self.stream_extra.start()
            self.nombre_extra = sd.query_devices(d)["name"]
        except Exception as e:
            self.stream_extra = None
            self.nombre_extra = ""
            registro.aviso("sonido", "No se pudo abrir la segunda salida de sonido", error=e)

    def _cerrar_extra(self):
        s, self.stream_extra = self.stream_extra, None
        self.nombre_extra = ""
        if s is not None:
            try:
                s.stop()
                s.close()
            except Exception:
                pass
        with self._lock_extra:
            self._cola_extra.clear()

    # ---------------------------------------------------------------- la salida: seguirla, recuperarla y cambiarla
    def vigilar(self, ahora=None):
        """Cada poco: si la salida se ha cortado (auriculares desconectados), si la de Windows ha cambiado y la seguimos,
        o si ha vuelto la que eligió el jugador, se vuelve a abrir donde toca. Devuelve si la ha reabierto."""
        if not self.con_dispositivo:
            return False
        ahora = time.monotonic() if ahora is None else ahora
        if ahora - self._t_vigila < VIGILAR_CADA:
            return False
        self._t_vigila = ahora
        from . import salidas
        defecto = salidas.por_defecto()
        motivo = None
        if self.stream is None:
            motivo = "sin salida"
        elif ahora - self._t_cb > CORTE:
            motivo = "se ha cortado"
        elif not self.salida and defecto and self._defecto_visto and defecto != self._defecto_visto:
            motivo = "ha cambiado la de Windows"
        elif self.salida and not salidas.coincide(self.salida, self.nombre_salida) and salidas.presente(self.salida):
            motivo = "ha vuelto la elegida"
        elif self.extra and self.stream_extra is None and salidas.presente(self.extra):
            motivo = "ha vuelto la segunda"
        if defecto:
            self._defecto_visto = defecto
        if motivo is None:
            return False
        return self.reabrir(motivo)

    def reabrir(self, motivo=""):
        """Cierra la salida y la vuelve a abrir, con la lista de dispositivos al día. Lo que estaba sonando sigue."""
        antes = self.nombre_salida
        self.cerrar()
        if not self._usa_sdl:
            try:
                import sounddevice as sd
                sd._terminate()                          # PortAudio solo ve los dispositivos nuevos si se reinicia
                sd._initialize()
            except Exception:
                pass
        self._abrir(self.bloque)
        registro.info("sonido", "Salida de sonido abierta de nuevo", motivo=motivo, antes=antes, ahora=self.nombre_salida, extra=self.nombre_extra)
        return self.stream is not None

    def poner_salida(self, nombre="", extra=None):
        """Cambia en caliente la salida (vacío: la de Windows) y, si se da, la segunda salida (vacío: ninguna)."""
        self.salida = str(nombre or "")
        if extra is not None:
            self.extra = str(extra or "")
        if self.con_dispositivo:
            return self.reabrir("cambiada en las opciones")
        return False

    def cerrar(self):
        self._cerrar_extra()
        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None
