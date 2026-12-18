"""Contrato determinista de mensajes JSON UTF-8 delimitados por LF.

El módulo solo define codificación, validación y transporte sobre una conexión
parecida a un socket. No importa pygame ni decide qué plataforma abre esa conexión.
Cada mensaje es un objeto con un campo «t»; el JSON ocupa menos de 64 KiB, sin
contar el LF final. No hay mensajes binarios ni longitudes prefijadas.
"""
import json
import re
import threading

VERSION = 1
LIMITE_MENSAJE = 64 * 1024
_TIPO = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")


class ErrorProtocolo(ValueError):
    """Un mensaje no cumple el contrato; quien lo recibe debe cerrar la conexión."""


class MensajeDemasiadoGrande(ErrorProtocolo):
    pass


def _objeto_sin_duplicados(pares):
    out = {}
    for clave, valor in pares:
        if clave in out:
            raise ErrorProtocolo("Clave JSON duplicada: " + clave)
        out[clave] = valor
    return out


def _constante_no_valida(valor):
    raise ErrorProtocolo("Número JSON no finito: " + valor)


def _validar(mensaje):
    if not isinstance(mensaje, dict):
        raise ErrorProtocolo("El mensaje tiene que ser un objeto JSON")
    tipo = mensaje.get("t")
    if not isinstance(tipo, str) or not _TIPO.fullmatch(tipo):
        raise ErrorProtocolo("Falta un tipo de mensaje válido en «t»")
    return mensaje


def _serializar(mensaje):
    return json.dumps(mensaje, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def codificar(mensaje):
    """Devuelve un objeto validado como JSON compacto UTF-8 seguido de LF."""
    _validar(mensaje)
    try:
        crudo = _serializar(mensaje)
    except (TypeError, ValueError, RecursionError) as e:
        raise ErrorProtocolo("El mensaje no se puede codificar como JSON") from e
    if len(crudo) >= LIMITE_MENSAJE:
        raise MensajeDemasiadoGrande("El JSON ocupa 64 KiB o más")
    return crudo + b"\n"


def decodificar(linea):
    """Valida una línea recibida. Admite el LF final, pero no varios mensajes juntos."""
    if not isinstance(linea, (bytes, bytearray, memoryview)):
        raise ErrorProtocolo("El mensaje tiene que llegar como bytes")
    crudo = bytes(linea)
    if crudo.endswith(b"\n"):
        crudo = crudo[:-1]
    if b"\n" in crudo or b"\r" in crudo:
        raise ErrorProtocolo("El mensaje debe ocupar una sola línea LF")
    if len(crudo) >= LIMITE_MENSAJE:
        raise MensajeDemasiadoGrande("El JSON ocupa 64 KiB o más")
    if not crudo:
        raise ErrorProtocolo("Mensaje vacío")
    try:
        texto = crudo.decode("utf-8")
        mensaje = json.loads(texto, object_pairs_hook=_objeto_sin_duplicados,
                             parse_constant=_constante_no_valida)
        _validar(mensaje)
        _serializar(mensaje)               # rechaza infinitos y Unicode que no pueda volver a UTF-8
    except ErrorProtocolo:
        raise
    except (UnicodeDecodeError, ValueError, TypeError, RecursionError) as e:
        raise ErrorProtocolo("JSON UTF-8 no válido") from e
    return mensaje


class Canal:
    """Una conexión con lectura bufferizada y escrituras serializadas.

    `recibir()` devuelve None al terminar limpiamente. Un error de protocolo no se
    intenta recuperar desplazando bytes: se propaga para que el dueño cierre el canal.
    """

    def __init__(self, conexion):
        self.conexion = conexion
        self._lector = conexion.makefile("rb")
        self._escritura = threading.Lock()
        self._cerrado = False

    def enviar(self, mensaje):
        datos = codificar(mensaje)
        with self._escritura:
            if self._cerrado:
                raise OSError("El canal está cerrado")
            self.conexion.sendall(datos)

    def recibir(self):
        if self._cerrado:
            raise OSError("El canal está cerrado")
        linea = self._lector.readline(LIMITE_MENSAJE + 1)
        if not linea:
            return None
        if len(linea) > LIMITE_MENSAJE:
            raise MensajeDemasiadoGrande("La línea supera el límite del puente")
        if not linea.endswith(b"\n"):
            raise ErrorProtocolo("El mensaje no termina en LF")
        return decodificar(linea)

    def cerrar(self):
        if self._cerrado:
            return
        self._cerrado = True
        try:
            self._lector.close()
        finally:
            self.conexion.close()

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traza):
        self.cerrar()
