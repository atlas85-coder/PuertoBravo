"""Pruebas locales del empaquetado Android; no simulan un teléfono."""
from __future__ import annotations

import io
import json
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

import pytest

from android import compilar_apk, verificar_apk
from android.verificar_apk import inspeccionar
from herramientas import preparar_android


def test_allowlist_admite_datos_de_serie_y_rechaza_lo_mutable():
    for nombre in (
        "data/datos/mundo.json",
        "data/mods/costa_dorada.json",
        "data/sonidos/por_defecto/paso.flac",
        "data/voces/historia_principal_es/oc01.ogg",
    ):
        assert preparar_android.es_dato_de_serie(nombre)
    for nombre in (
        "data/config/opciones.json",
        "data/partidas/uno.pbs",
        "data/partidas_pruebas_1/uno.pbs",
        "data/radio/mi_musica/cancion.ogg",
        "data/voces/propias/mi_voz.ogg",
        "data/voces_generadas/frase.ogg",
        "data/phonon/model.q8.gguf",
        "data/sonidos/_prueba/tono.flac",
        "data/otra_carpeta/archivo.json",
    ):
        assert not preparar_android.es_dato_de_serie(nombre), nombre


def test_allowlist_rechaza_rutas_absolutas_y_traversal():
    for nombre in ("/data/datos/mundo.json", "../data/datos/mundo.json", "data/../../secreto"):
        with pytest.raises(ValueError):
            preparar_android.es_dato_de_serie(nombre)


def test_staging_copia_solo_tracked_y_crea_destinos_mutables(tmp_path, monkeypatch):
    raiz = tmp_path / "proyecto"
    (raiz / "juego").mkdir(parents=True)
    (raiz / "juego" / "app.py").write_text("# app\n", encoding="utf-8")
    (raiz / "juego" / "gestos_pygame.py").write_text("# tacto\n", encoding="utf-8")
    (raiz / "main.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    (raiz / "android").mkdir()
    (raiz / "android" / "entrada_android.py").write_text("# entrada de prueba\n", encoding="utf-8")
    for nombre in (
        "data/datos/mundo.json",
        "data/config/opciones.json",
        "data/partidas/uno.pbs",
        "data/voces/propias/mi_voz.ogg",
    ):
        archivo = raiz / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(nombre, encoding="utf-8")
    tracked = [PurePosixPath(n) for n in (
        "data/datos/mundo.json", "data/config/opciones.json",
        "data/partidas/uno.pbs", "data/voces/propias/mi_voz.ogg",
    )]
    monkeypatch.setattr(preparar_android, "_archivos_tracked", lambda _raiz: tracked)
    destino = raiz / "build" / "android_src"
    manifiesto = preparar_android.preparar(raiz, destino)
    assert (destino / "data/datos/mundo.json").is_file()
    assert not (destino / "data/config/opciones.json").exists()
    assert not (destino / "data/partidas/uno.pbs").exists()
    assert not (destino / "data/voces/propias/mi_voz.ogg").exists()
    assert (destino / "data/config").is_dir()
    assert (destino / "data/partidas").is_dir()
    assert (destino / "main.py").read_text(encoding="utf-8") == "# entrada de prueba\n"
    assert (destino / "juego/gestos_pygame.py").read_text(encoding="utf-8") == "# tacto\n"
    assert manifiesto["archivos_datos_de_serie"] == 1
    assert len(manifiesto["rutas_privadas_excluidas"]) == 3
    with pytest.raises(ValueError):
        preparar_android.preparar(raiz, raiz / "build")


def test_staging_ligero_solo_copia_lo_basico_y_sonidos_por_defecto(tmp_path, monkeypatch):
    raiz = tmp_path / "proyecto"
    (raiz / "juego").mkdir(parents=True)
    (raiz / "juego" / "app.py").write_text("# app\n", encoding="utf-8")
    (raiz / "main.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    (raiz / "android").mkdir()
    (raiz / "android" / "entrada_android.py").write_text("# entrada de prueba\n", encoding="utf-8")
    incluidos = (
        "data/datos/mundo.json",
        "data/sonidos/por_defecto/paso.flac",
    )
    for nombre in incluidos:
        archivo = raiz / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(nombre, encoding="utf-8")
    tracked = [PurePosixPath(n) for n in (
        *incluidos,
        "data/config/opciones.json",
        "data/docs/manual.html",
        "data/idiomas/en/textos.json",
        "data/mods/costa_dorada.json",
        "data/musica/menu/menu_1.mp3",
        "data/phonon/otro.safetensors",
        "data/radio/bravo.mp3",
        "data/sonidos/alternativo/paso.flac",
        "data/sonidos/envolvente/paso.flac",
        "data/sonidos/realista/paso.flac",
        "data/sonidos/retro/paso.flac",
        "data/voces/historia_principal_es/oc01.ogg",
    )]
    monkeypatch.setattr(preparar_android, "_archivos_tracked", lambda _raiz: tracked)
    destino = raiz / "build" / "android_src_ligero"
    manifiesto = preparar_android.preparar(raiz, destino, perfil="ligero")
    assert manifiesto["perfil"] == "ligero"
    assert set(manifiesto["datos_de_serie"]) == set(incluidos)
    assert manifiesto["prefijos_datos"] == ["data/datos/", "data/sonidos/por_defecto/"]
    for nombre in incluidos:
        assert (destino / nombre).is_file()
    for nombre in tracked:
        if nombre.as_posix() not in incluidos:
            assert not (destino / nombre).exists()
    assert "data/config/opciones.json" in manifiesto["rutas_privadas_excluidas"]


def _apk_falsa(
    ruta: Path,
    privado: str = "data/datos/mundo.json",
    adicionales: tuple[str, ...] = (),
    decodificador: bool = True,
    adaptador_touch: bool = True,
    tts: bool = True,
    puente_java: bool = True,
    proxy_jni: bool = True,
) -> None:
    memoria = io.BytesIO()
    codigo = ["main.py", "puertobravo_main.py", "juego/app.py"]
    if adaptador_touch:
        codigo.append("juego/gestos_pygame.py")
    if tts:
        codigo.extend(("juego/voz_android.py", "juego/voz_android_jni.py", "juego/teclado_android.py"))
    with tarfile.open(fileobj=memoria, mode="w:gz") as tar:
        for nombre in (*codigo, privado, *adicionales):
            datos = nombre.encode("utf-8")
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            tar.addfile(info, io.BytesIO(datos))
    with zipfile.ZipFile(ruta, "w") as apk:
        apk.writestr("assets/private.tar", memoria.getvalue())
        apk.writestr("lib/arm64-v8a/libSDL2.so", b"SDL")
        if decodificador:
            apk.writestr("lib/arm64-v8a/libpb_flac.so", b"FLAC")
        apk.writestr("lib/arm64-v8a/libmain.so", b"main")
        dex = b"dex-sintetico\n"
        if tts and puente_java:
            dex += b"Lorg/puertobravo/ley/PuertoBravoTTS;Lorg/puertobravo/ley/PuertoBravoTeclado;"
        if proxy_jni:
            dex += b"Lorg/jnius/NativeInvocationHandler;"
        apk.writestr("AndroidManifest.xml",
                     "android.intent.action.TTS_SERVICE".encode("utf-16-le"))
        apk.writestr("classes.dex", dex)


def test_inspector_acepta_estructura_sin_datos_privados(tmp_path):
    apk = tmp_path / "diagnostico.apk"
    _apk_falsa(apk)
    informe = inspeccionar(apk)
    assert informe["arquitectura"] == "arm64-v8a"
    assert informe["datos_privados_detectados"] == []
    assert informe["entradas_private_tar"] == 8


def test_inspector_rechaza_una_apk_sin_el_adaptador_touch(tmp_path):
    apk = tmp_path / "anterior-sin-touch.apk"
    _apk_falsa(apk, adaptador_touch=False)
    with pytest.raises(ValueError, match="juego/gestos_pygame.py"):
        inspeccionar(apk)


def test_inspector_rechaza_una_apk_sin_el_modulo_tts(tmp_path):
    apk = tmp_path / "anterior-sin-tts.apk"
    _apk_falsa(apk, tts=False)
    with pytest.raises(ValueError, match="juego/voz_android.py"):
        inspeccionar(apk)


def test_inspector_rechaza_una_apk_sin_la_clase_java_tts(tmp_path):
    apk = tmp_path / "sin-clase-tts.apk"
    _apk_falsa(apk, puente_java=False)
    with pytest.raises(ValueError, match="PuertoBravoTTS"):
        inspeccionar(apk)


def test_inspector_rechaza_una_apk_sin_el_proxy_de_pyjnius(tmp_path):
    apk = tmp_path / "sin-proxy-jni.apk"
    _apk_falsa(apk, proxy_jni=False)
    with pytest.raises(ValueError, match="NativeInvocationHandler"):
        inspeccionar(apk)


def test_inspector_exige_el_decodificador_flac(tmp_path):
    apk = tmp_path / "sin-decodificador.apk"
    _apk_falsa(apk, decodificador=False)
    with pytest.raises(ValueError, match="libpb_flac.so"):
        inspeccionar(apk)


def test_inspector_rechaza_una_partida_incluida(tmp_path):
    apk = tmp_path / "privada.apk"
    _apk_falsa(apk, "data/partidas/uno.pbs")
    with pytest.raises(ValueError, match="Dato privado"):
        inspeccionar(apk)


def test_inspector_rechaza_traversal_en_private_tar(tmp_path):
    apk = tmp_path / "insegura.apk"
    memoria = io.BytesIO()
    with tarfile.open(fileobj=memoria, mode="w:gz") as tar:
        info = tarfile.TarInfo("../secreto")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    with zipfile.ZipFile(apk, "w") as paquete:
        paquete.writestr("assets/private.tar", memoria.getvalue())
        paquete.writestr("lib/arm64-v8a/libSDL2.so", b"SDL")
        paquete.writestr("lib/arm64-v8a/libpb_flac.so", b"FLAC")
        paquete.writestr("lib/arm64-v8a/libmain.so", b"main")
    with pytest.raises(ValueError, match="Ruta insegura"):
        inspeccionar(apk)


def test_inspector_ligero_acepta_datos_basicos_y_sonidos_por_defecto(tmp_path):
    apk = tmp_path / "ligera.apk"
    sonido = "data/sonidos/por_defecto/paso.flac"
    _apk_falsa(apk, adicionales=(sonido,))
    informe = inspeccionar(apk, perfil="ligero")
    assert informe["perfil"] == "ligero"
    assert informe["archivos_datos"] == 2
    assert informe["bytes_datos"] == len("data/datos/mundo.json") + len(sonido)


def test_inspector_ligero_rechaza_contenido_opcional(tmp_path):
    apk = tmp_path / "ligera-con-voces.apk"
    _apk_falsa(apk, privado="data/voces/historia_principal_es/oc01.ogg")
    assert inspeccionar(apk)["perfil"] == "completo"
    with pytest.raises(ValueError, match="perfil ligero"):
        inspeccionar(apk, perfil="ligero")


def _comando_de_prueba(reutilizar):
    return compilar_apk.construir_comando_p4a(
        ejecutable="p4a",
        raiz=Path("/proyecto"),
        build=Path("/proyecto/build"),
        staging=Path("/proyecto/build/android_src"),
        sdk="/sdk",
        ndk="/ndk",
        configuracion=compilar_apk.PERFILES["ligero"],
        reutilizar_dist=reutilizar,
    )


def _dist_restaurada(tmp_path, hostpython=True):
    build = tmp_path / "build"
    config = compilar_apk.PERFILES["ligero"]
    dist = build / "p4a-storage/dists" / config["dist_name"]
    dist.mkdir(parents=True)
    ejecutable = tmp_path / "hostpython"
    if hostpython:
        ejecutable.write_text("python\n", encoding="utf-8")
    (dist / "dist_info.json").write_text(
        json.dumps({"hostpython": str(ejecutable)}), encoding="utf-8",
    )
    (dist / "build.py").write_text("# build\n", encoding="utf-8")
    (dist / "gradlew").write_text("# gradlew\n", encoding="utf-8")
    (dist / f"_python_bundle__{compilar_apk.ARCH}").mkdir()
    (dist / "libs" / compilar_apk.ARCH).mkdir(parents=True)
    return build, config


def test_dist_restaurada_valida_hostpython_y_bundles(tmp_path):
    build, config = _dist_restaurada(tmp_path)
    assert compilar_apk.validar_dist_para_reutilizar(build, config)


def test_dist_restaurada_rechaza_hostpython_ausente(tmp_path):
    build, config = _dist_restaurada(tmp_path, hostpython=False)
    with pytest.raises(RuntimeError, match="hostpython no existe"):
        compilar_apk.validar_dist_para_reutilizar(build, config)


def test_dist_restaurada_rechaza_bundle_ausente(tmp_path):
    build, config = _dist_restaurada(tmp_path)
    dist = build / "p4a-storage/dists" / config["dist_name"]
    (dist / f"_python_bundle__{compilar_apk.ARCH}").rmdir()
    with pytest.raises(RuntimeError, match="_python_bundle__arm64-v8a"):
        compilar_apk.validar_dist_para_reutilizar(build, config)


def test_ausencia_de_dist_no_la_marca_como_validada(tmp_path):
    assert not compilar_apk.validar_dist_para_reutilizar(
        tmp_path / "build", compilar_apk.PERFILES["ligero"],
    )


def test_compilacion_local_conserva_reconstruccion_forzada():
    comando = _comando_de_prueba(False)
    assert "--force-build" in comando
    assert "--allow-replace-dist" in comando


def test_reutilizacion_ci_no_fuerza_ni_reemplaza_una_dist_incompatible():
    comando = _comando_de_prueba(True)
    assert "--force-build" not in comando
    assert "--allow-replace-dist" not in comando
    assert "--no-allow-replace-dist" in comando
    assert comando[comando.index("--arch") + 1] == "arm64-v8a"
    assert comando[comando.index("--ndk-api") + 1] == "24"


def test_perfiles_ligeros_coinciden_y_no_sobrescriben_el_completo():
    assert verificar_apk.PERFILES_CONTENIDO["ligero"] == preparar_android.PERFILES_DATOS["ligero"]
    completo = compilar_apk.PERFILES["completo"]
    ligero = compilar_apk.PERFILES["ligero"]
    assert ligero["archivo"] == "PuertoBravo-LIGERA-NO_VALIDADO-arm64.apk"
    assert ligero["dist_name"] != completo["dist_name"]
    assert int(ligero["numeric_version"]) > int(completo["numeric_version"])
