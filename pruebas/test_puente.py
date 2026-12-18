"""Contrato en PC del puente JSON por líneas; no necesita Android ni pygame."""
import json
import socket

import pytest

from juego import puente


def test_json_utf8_compacto_y_una_sola_linea():
    mensaje = {"t": "voz", "texto": "Camión áéíóú 你好", "interrumpir": True}
    crudo = puente.codificar(mensaje)
    assert crudo.endswith(b"\n") and crudo.count(b"\n") == 1
    assert b'": ' not in crudo and b", " not in crudo and "Camión".encode() in crudo
    assert puente.decodificar(crudo) == mensaje
    assert list(json.loads(crudo)) == ["interrumpir", "t", "texto"]


@pytest.mark.parametrize("crudo", [
    b"", b"null\n", b"[]\n", b"{}\n", b'{"t":"Voz"}\n', b'{"t":1}\n',
    b'{"t":"voz","t":"otra"}\n', b'{"t":"voz","n":NaN}\n',
    b'{"t":"voz"}\n{"t":"otra"}\n', b'{"t":"voz","x":"\xff"}\n',
    b'{"t":"voz"}\n\n', b'{"t":"voz"}\r\n', b'{"t":"voz","n":1e999}\n',
    b'{"t":"voz","x":"\\ud800"}\n',
])
def test_rechaza_json_que_no_cumple_el_contrato(crudo):
    with pytest.raises(puente.ErrorProtocolo):
        puente.decodificar(crudo)


def test_rechaza_al_codificar_valores_que_no_pueden_hacer_ida_y_vuelta():
    for mensaje in ({"t": "voz", "n": float("inf")}, {"t": "voz", "texto": "\ud800"}):
        with pytest.raises(puente.ErrorProtocolo):
            puente.codificar(mensaje)


def test_rechaza_una_anidacion_que_desborda_el_procesador_json():
    crudo = b'{"t":"voz","x":' + b"[" * 2000 + b"0" + b"]" * 2000 + b"\n"
    with pytest.raises(puente.ErrorProtocolo):
        puente.decodificar(crudo)


def _mensaje_de_tamano(payload):
    base = len(puente.codificar({"t": "x", "datos": ""})) - 1
    return {"t": "x", "datos": "a" * (payload - base)}


def test_el_limite_es_estrictamente_menor_que_64_kib():
    valido = puente.codificar(_mensaje_de_tamano(puente.LIMITE_MENSAJE - 1))
    assert len(valido) == puente.LIMITE_MENSAJE
    assert puente.decodificar(valido)["t"] == "x"
    with pytest.raises(puente.MensajeDemasiadoGrande):
        puente.codificar(_mensaje_de_tamano(puente.LIMITE_MENSAJE))


def test_el_limite_cuenta_bytes_utf8_no_caracteres():
    base = len(puente.codificar({"t": "x", "datos": ""})) - 1
    disponibles = puente.LIMITE_MENSAJE - 1 - base
    texto = "á" * (disponibles // 2) + "a" * (disponibles % 2)
    mensaje = {"t": "x", "datos": texto}
    crudo = puente.codificar(mensaje)
    assert len(crudo) == puente.LIMITE_MENSAJE
    assert len(crudo.decode("utf-8")) < puente.LIMITE_MENSAJE
    assert puente.decodificar(crudo) == mensaje
    mensaje["datos"] += "a"
    with pytest.raises(puente.MensajeDemasiadoGrande):
        puente.codificar(mensaje)


def test_canal_conserva_mensajes_fragmentados_y_juntos():
    a, b = socket.socketpair()
    try:
        with puente.Canal(b) as canal, puente.Canal(a) as emisor:
            primero = puente.codificar({"t": "uno", "n": 1})
            segundo = puente.codificar({"t": "dos", "texto": "á"})
            emisor.conexion.sendall(primero[:3])
            emisor.conexion.sendall(primero[3:] + segundo)
            emisor.cerrar()
            assert canal.recibir() == {"t": "uno", "n": 1}
            assert canal.recibir() == {"t": "dos", "texto": "á"}
            assert canal.recibir() is None
    finally:
        a.close()
        b.close()


def test_canal_rechaza_linea_larga_o_sin_lf():
    for crudo, error in ((b" " * puente.LIMITE_MENSAJE + b"\n", puente.MensajeDemasiadoGrande),
                         (b'{"t":"voz"}', puente.ErrorProtocolo)):
        a, b = socket.socketpair()
        try:
            a.sendall(crudo)
            a.shutdown(socket.SHUT_WR)
            with pytest.raises(error):
                puente.Canal(b).recibir()
        finally:
            a.close()
            b.close()


def test_canal_cerrado_no_envia_ni_recibe():
    a, b = socket.socketpair()
    canal = puente.Canal(b)
    canal.cerrar()
    canal.cerrar()
    try:
        with pytest.raises(OSError, match="cerrado"):
            canal.enviar({"t": "voz"})
        with pytest.raises(OSError, match="cerrado"):
            canal.recibir()
    finally:
        a.close()
        b.close()
