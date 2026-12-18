"""El menú de Opciones, con todas sus secciones.

Sale de juego/menus_juego.py (issue 102, 1.8.5). menus_juego lo vuelve a importar: todo se llama como antes."""
from .i18n import tr
from . import esquiva, muelle_gente, packs, contratos
from . import banda_chofer, banda_negocios, banda_romance, banda_viva, alquileres, carnes, clientela, deportes, familia_prota, reglas, robo_casas, bajos_fondos, heridas, combate_mas, vehiculos_mas, negocios_vivos, pesca_mas, ciudad_mas, vida_mas, mundo_vida, sonido_mas, historia_mas, adultos_ciudad, cruces, fiestas_mas, metas, oficios_jugados, salud, movil_vivo, negocios_mas, noqueo, tragaperras, calle_ausencia      # las opciones de la 1.8.6
from . import carretera, contrabando_pesado, parque_rampas, piloto_vehiculos, palmares, torre      # carreteras, tráileres y su contrabando, piloto en todo, parque de rampas, palmarés y la radio con la torre
from . import llamar_encargado, banda_encargos, proteccion_vecinos      # llamar a tus encargados; los encargos de tu banda; lo que hacen los vecinos según lo que cobras
from . import afluencia, dependiente, sucesos_volante      # cuánta gente entra en tus negocios y los eventos; la paciencia de tus clientes; pararse al volante ante un suceso
from . import taller_restaurar      # el encargado vende los coches restaurados
from . import tratos_hampa      # el infiltrado en la comisaría, el abogado de la banda, el casino y los golpes a la policía
from . import coche_funebre, sepulturero, carpinteria_ataudes, funeraria_propia, funeraria_comun      # noqa: F401  el trabajo en la funeraria (issue 168)
from . import mercado_precios       # el mercado de casas, negocios, armas y vehículos (issue 171)
from . import alcaldia_red      # la alcaldía de un servidor en línea (issue 171)
from . import decisiones_pendientes
from . import vehiculos_electricos
from . import arsenal_red, golpes_red      # el armero, el taller de armas y los golpes grandes de las bandas en línea (issue 171)
from . import accesibilidad, alcaldia, apagones, grada, prestigio_vivo, arsenal_banda, ascensos, asistente, avisos_juego, banco_intereses, banda_heridos, bano, cafeina, caos, constructor, defensa, desarme, desgaste, epocas, gestor_mods, golpes_oficios, habilidades_mas, inquilinos_trato, joyas_puestas, mascotas_mas, menus_actualizar, menus_charla, menus_registro, menus_trucos, mercado_vivo, mision_al_entrar, mundo_abierto, musica, negocios_vida, ninera, nochevieja, novatos, pareja_se_entera, policia_golpes, portatil, ropa_hijos, sedes_banda, seguridad_privada, suplantacion, taller_modelos, venta_casa, ventanillas, votar, vozgen      # las opciones de la 1.8.5
from . import academia_policia, agente_servicio, clasificaciones, menus_contenido, patrulla_ordenes, patrulla_operacion, policia_dureza, policia_equipo, policia_pruebas, reserva_policia
from . import opciones_propias      # las opciones de juego propias de cada partida
from . import opciones_serie as serie      # si cada opción es nueva, está cambiada o de serie
from . import suenos_noche, tiempo_real, voluntad      # los sueños al dormir, el tiempo real y las sustancias que quitan la voluntad
from . import marli      # Marli, la curandera de Fuentefría, y su historia
from . import vida_honrada      # la Oficina de Empleo, las licitaciones, lo que se oye trabajando y el puesto del mercado
from . import vida_civica, estilos, gestion_locales, casino_juegos, naturaleza, casa_encargo, coaliciones, asociacion_bandas, sucesos_entorno      # los rescates graves, los juicios orales y el informante del periódico; los estilos de juego
from . import adicciones_pareja, agresion_social, conocidos_mas, padrinos, pareja_altibajos, pareja_banda, pareja_complice      # las relaciones que se tuercen o se estrechan (foro)
from . import aspecto_gente      # cómo es la gente (issue 213)
from . import vehiculos_calle    # el atropello con escena (PR 226)
from . import radio_propia, taxi_alquilado, voz_canales, opciones_voz_android      # Mi música, taxi, canales de voz y opciones TTS Android
from . import instituto      # el instituto y el permiso para salir de tus hijos adolescentes (issue 224)
from .config import OPCIONES
from .opciones_pantalla import opciones_pantalla      # la ventana para baja visión
from .plataforma import en_android
from .menus import Menu, Opcion


def _clave(o, clave):
    """Apunta en la opción qué opción de la configuración cambia: así se pueden recorrer (asistente.py, Lo que has cambiado)."""
    o.clave = clave
    return o


def opciones(app, abrir=True, construir=False):
    """Opciones organizadas por secciones. Cada sección termina con «Volver». Las opciones que dependen de otra no se ven
    cuando no tienen efecto (1.8.3, opciones_dep.py): cada constructor acepta depende=. Con abrir=False devuelve el menú
    sin abrirlo, con su registro de opciones (para el buscador y las opciones de juego de cada partida). Con construir, devuelve la lista de secciones (cada opción con o.clave y cada sección con o.hijas), para «Lo que has cambiado» (asistente.py)."""
    from .menus_juego import MUESTRA_PACK, _cambiar_salida, _canciones_txt, _salida_extra_txt, _salida_txt, abrir_mi_musica, menu_sucesos, mi_musica, opciones_teclado, teclas_y_mando, volumen_sonidos  # sigue allí, o se importa allí (issue 102)
    cfg = app.cfg
    android = en_android()
    from . import opciones_dep as dep
    from . import vida_sigue as VSG
    reg = dep.Registro(cfg)
    D = dep.Depende
    nombres = {"brujula": tr("brújula, cada flecha va a un punto cardinal"), "giro": tr("con giros, izquierda y derecha giran"),
               "asistida": tr("asistida, el coche sigue el carril solo"), "libre": tr("libre, tú llevas el volante"),
               "completa": tr("completa, apunta sola al enemigo más cercano"), "manual": tr("manual, hay que encararse al enemigo"),
               "a_mano": tr("a mano, girando la mira con el clic que te guía"),
               "facil": tr("fácil"), "normal": tr("normal"), "dificil": tr("difícil"),
               "cardinal": tr("puntos cardinales"), "reloj": tr("horas del reloj"), "relativa": tr("delante, derecha, detrás, izquierda"),
               "todos": tr("todo el mundo"), "mujeres": tr("las mujeres"), "hombres": tr("los hombres"), "x": tr("prefiero no decirlo"), "h": tr("hombre"), "m": tr("mujer"),
               "nada": tr("nunca"), "pocas": tr("pocas veces"), "algunas": tr("de vez en cuando"), "muchas": tr("a menudo"),
               "apagado": tr("apagado, nadie intenta quitártelos"), "tranquilo": tr("tranquilo, pocos asaltos y con mucho plazo"), "duro": tr("duro, asaltos seguidos y con poco plazo"),
               "no": tr("no, te esperan los mismos vayas con quien vayas"), "moderado": tr("moderado, algo más de oposición si vas acompañado"),
               "fuerte": tr("fuerte, bastante más oposición si vas acompañado"),
               "suave": tr("suave, se nota sin agobiar"), "exigente": tr("exigente, todo pesa más"),
               "ambos": tr("con su nombre y su número: lunes, día 22"), "numero": tr("con su número: día 22"), "nombre": tr("con su nombre: lunes"),
               "alfabetico": tr("en orden alfabético"), "cercania": tr("de más cerca a más lejos")}
    from .honrado import AJ as HON
    from .reconquista import AJ as REC
    from .agente import AJ as POL
    from . import vehiculos_calle as VCA                  # los segundos de la salida de los atascos (1.8.4)
    from .duracion_dia import AJ as DIA

    def _m_x(grado, clave):
        """Los metros de una acción con la X en ese grado del margen (1.8.5, issue 100)."""
        return int(round(VCA.AJ(clave) * VCA.margen_x({"margen_x": grado})[0]))
    OPCIONES.setdefault("detalle_voz", ["poco", "normal", "mucho"])
    nombres.update({"poco": tr("poco, sin recordar las teclas"), "mucho": tr("mucho, con la explicación de cada opción")})

    def numero(clave, nombre, minimo, maximo, paso, ayuda_=None, depende=None):
        def aj(d):
            cfg[clave] = max(minimo, min(maximo, cfg[clave] + paso * d))
            app.aplicar_volumenes()
            if (android and clave in ("voz_velocidad", "voz_tono", "voz_volumen")) or (not android and cfg["voz_sapi"]):
                app.decir(f"{nombre}: {cfg[clave]}", True)
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {cfg[clave]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)
    canal = {"vol_efectos": "efectos", "vol_ambiente": "ambiente", "vol_musica": "musica", "vol_interfaz": "interfaz", "vol_ambiente_musical": "musica"}

    def vol(clave, nombre, ayuda_=tr("Cámbialo con las flechas izquierda y derecha."), depende=None):
        def aj(d):
            cfg[clave] = round(max(0.0, min(1.0, cfg[clave] + 0.1 * d)), 1)
            app.aplicar_volumenes()
            muestras = {"vol_vehiculos": "claxon", "vol_dialogo": "dialogo", "vol_combate": "disparo_pistola"}
            if clave in muestras:
                app.mez.sonar(muestras[clave], vol=.45)
                return
            app.mez.sonar("baliza" if clave not in ("vol_musica", "vol_ambiente_musical") else "menu_ok", cat=canal.get(clave, "interfaz"))
        return _clave(dep.marcar(Opcion(lambda: tr('{nombre}: {int} por ciento').format(nombre=(nombre), int=(int(cfg[clave] * 100))), ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def lista(clave, nombre, ayuda_=None, depende=None):
        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {nombres[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def lista_p(clave, nombre, propios, ayuda_=None, muestra=None, depende=None):
        """Una opción de varias, cada una con su nombre (1.8.3: el aguante, la respiración y las caídas de la moto)."""
        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
            if muestra:
                muestra()
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {propios[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def muestra_respiracion():
        v = cfg["respiracion_volumen"]
        if v != "apagada":
            app.mez.sonar("respiracion_agitada", cat="interfaz", vol={"baja": 0.4, "alta": 1.0}.get(v, 0.7))

    def lista_c(clave, nombre, ayuda_=None, depende=None):
        propios = {"apagado": tr("apagado, todo como en versiones anteriores"), "suave": tr("suave, se nota sin agobiar"), "normal": tr("normal"), "exigente": tr("exigente, todo pesa más")}

        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {propios[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def si_no(clave, nombre, ayuda_=None, al_cambiar=None, depende=None):
        def aj(d):
            cfg[clave] = not cfg[clave]
            if al_cambiar:
                al_cambiar()
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {tr('sí') if cfg[clave] else tr('no')}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def estilo_piloto():
        from .conduccion import ESTILOS_PILOTO
        propios = {"normal": tr("normal, a velocidad de ciudad"), "prisa": tr("con prisa, pero para en los semáforos"),
                   "mucha_prisa": tr("con mucha prisa, sin parar en los semáforos"),
                   "temerario": tr("temerario, a toda velocidad y sin frenar por nada")}

        def aj(d):
            ops = list(ESTILOS_PILOTO)
            actual = cfg["piloto_estilo"] if cfg["piloto_estilo"] in ops else "normal"
            cfg["piloto_estilo"] = ops[(ops.index(actual) + d) % len(ops)]
        return dep.marcar(Opcion(lambda: tr("Cómo conduce el piloto del GPS") + ": " + propios.get(cfg["piloto_estilo"], propios["normal"]), ajuste=aj,
                      ayuda=tr("Normal: va a velocidad de ciudad, para en los semáforos y se detiene al llegar. Con prisa: corre más, como en un trabajo contra el reloj, "
                               "pero sigue parando en rojo. Con mucha prisa: va a todo lo que da el vehículo y no para en los semáforos, para huir de la policía o llegar a tiempo; "
                               "frena solo lo justo para tomar las curvas y para no chocar con el de delante. Temerario: a toda la velocidad del vehículo, sin parar en los semáforos "
                               "y sin frenar por el que va delante, así que choca a menudo; solo frena para las curvas. Si no te busca la policía, correr así te puede costar multas. "
                               "Al volante se cambia también con Mayúsculas Y.")), "piloto_estilo", tr("Cómo conduce el piloto del GPS"))

    def idioma_voces(depende=None):
        """Idioma de las voces grabadas (1.8.3): automático o uno fijo de los que haya grabados."""
        from . import i18n, voces

        def ops():
            return [voces.AUTO] + voces.idiomas_grabados()

        def aj(d):
            lista_ = ops()
            actual = cfg["voces_idioma"] if cfg["voces_idioma"] in lista_ else voces.AUTO
            cfg["voces_idioma"] = lista_[(lista_.index(actual) + d) % len(lista_)]
            voces.refrescar()
            if getattr(app, "partida", None) is not None:      # con un personaje propio, sus frases en el idioma nuevo
                try:
                    vozgen.al_jugar(app.partida)
                except Exception:
                    pass

        def texto():
            v = cfg["voces_idioma"]
            if v == voces.AUTO or v not in ops():
                que = tr("automático, el del juego y, si no hay, el inglés")
            else:
                que = i18n.nombre_en(v)
            return tr("Idioma de las voces grabadas") + ": " + que
        return dep.marcar(Opcion(texto, ajuste=aj,
                      ayuda=tr("Las voces de las escenas están grabadas en unos pocos idiomas: español, inglés y polaco en casi todas las historias. "
                               "Con automático, que es lo de serie, suenan en el idioma del juego y, si una historia no lo tiene grabado, en inglés, y si tampoco, en español. "
                               "O elige uno fijo de los que hay: cada historia y cada mod suena en ese idioma si lo tiene, y si no, en el siguiente que tenga (el del juego, el inglés o el español). "
                               "El texto en pantalla y lo que lee tu lector siguen en el idioma del juego. Las frases que se generan para tu propio personaje van en el mismo idioma, si el generador lo tiene. "
                               "Cámbialo con las flechas izquierda y derecha.")), "voces_idioma", tr("Idioma de las voces grabadas"), depende)

    def seccion(titulo, ops, ayuda_=None):
        reg.seccion(titulo, ops)

        def abrir():
            volver = Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de opciones. También sirve Escape."))
            volver.es_volver = True
            m = dep.MenuSeccion(app, titulo, ops + [volver], reg,
                                al_cerrar=cfg.guardar, intro=tr("Cambia cada opción con las flechas izquierda y derecha. F1 explica la opción"))
            app.abrir(m)
        o = Opcion(titulo, abrir, ayuda=ayuda_)
        o.hijas = ops                                         # para recorrer las opciones sin abrirlas (asistente.py)
        return o

    def nombre_pack():
        actual = cfg["pack_sonidos"]
        if not actual:
            return tr("por defecto")
        for pk in packs.listar():
            if pk["id"] == actual:
                return tr('{nombre}, {n} sonidos, {clase}').format(nombre=(pk['nombre']), n=(pk['n']), clase=packs.clase_txt(pk["clase"]))
        return tr('{actual}, no instalado').format(actual=(actual))

    def cambiar_pack(d):
        ids = [""] + [pk["id"] for pk in packs.listar()]
        actual = cfg["pack_sonidos"] if cfg["pack_sonidos"] in ids else ""
        cfg["pack_sonidos"] = ids[(ids.index(actual) + d) % len(ids)]
        cfg.guardar()
        if len(ids) == 1:
            app.recargar_sonidos()
            app.decir(tr("No hay ningún pack instalado. Copia la carpeta de un pack dentro de data, sonidos."), True)
            return
        if cfg["pack_cambio"] == "al_momento":
            app.recargar_sonidos()
            app.mez.sonar("puerta_coche", cat="interfaz", vol=0.8)      # una muestra, para oír el cambio
            c = (app.info_sonidos or {}).get("clase")
        else:
            # Recorrer la lista con las flechas no carga un pack entero en cada pulsación: en un equipo modesto eran
            # segundos de espera por cada una (foro, 1.8.4). Se carga al pararte en uno; mientras, suena su muestra.
            app.recargar_sonidos_luego()
            p = cfg["pack_sonidos"]
            muestra = packs.muestra(p, "puerta_coche", cfg)[0] if p else None
            if muestra is None:
                muestra = packs.muestra_de_serie("puerta_coche", cfg)
            if muestra is not None:
                app.mez.registrar(MUESTRA_PACK, muestra)
                app.mez.sonar(MUESTRA_PACK, cat="interfaz", vol=0.8)
                app.mez.sonidos.pop(MUESTRA_PACK, None)                  # suena igual; así no sale en las listas de sonidos
            else:
                app.mez.sonar("puerta_coche", cat="interfaz", vol=0.8)
            c = next((pk["clase"] for pk in packs.listar() if pk["id"] == p), None)
        if cfg["pack_sonidos"] and c:                                      # el juego dice qué clase de pack es (1.8.3)
            app.decir(packs.clase_txt(c) + (tr(". Sus opciones están justo debajo") if c["tipo"] == "extendido" else ""), False)

    def adultos(d):
        from . import menus_adultos
        menus_adultos.alternar_modo(app)

    def mando():
        from . import menus_extra
        menus_extra.opciones_mando(app)

    from . import i18n

    def idioma_txt():
        if cfg["idioma"] == "auto":                       # cada idioma, en el tuyo y en el suyo: «vietnamita (Tiếng Việt)»
            t = tr('Idioma: automático, el de tu sistema ({nombre})').format(nombre=i18n.idioma_en(i18n.elegir("auto")))
        else:
            t = tr('Idioma: {nombre}').format(nombre=i18n.nombre_en(cfg["idioma"]))
        return t + (tr(". Se aplica al volver a abrir el juego") if i18n.elegir(cfg["idioma"]) != i18n.actual() else "")

    def cambiar_idioma(d):
        ops = ["auto"] + list(i18n.disponibles())
        actual = cfg["idioma"] if cfg["idioma"] in ops else "auto"
        cfg["idioma"] = ops[(ops.index(actual) + d) % len(ops)]
        cfg.guardar()

    SAPI = D("voz_sapi", cuando=lambda c: c["voz_sapi"] or bool(getattr(getattr(app, "voz", None), "sapi", False)))     # o sin lector de pantalla
    ENVOLVENTE = D("motor_sonido", "sonido_mono", cuando=lambda c: c["motor_sonido"] == "envolvente" and not c["sonido_mono"])
    CLASICO = D("motor_sonido", "sonido_mono", cuando=lambda c: c["motor_sonido"] != "envolvente" or c["sonido_mono"])
    ASISTIDA = D("conduccion", cuando=lambda c: c["conduccion"] == "asistida")
    LIBRE = D("conduccion", cuando=lambda c: c["conduccion"] == "libre")
    CON_POLICIA = D("sin_policia", cuando=lambda c: not c["sin_policia"])
    SENTIMENTAL = D("adultos", "pareja_familiar", cuando=lambda c: c["adultos"] or c["pareja_familiar"], cadena=False)
    buscar_op = Opcion(tr("Buscar una opción"), lambda: dep.menu_buscar(app, reg),
                       ayuda=tr("Escribe una palabra, como hambre, policía o radio, y salen las opciones de todas las secciones que la tienen en su nombre o en su explicación. "
                                "Cada una se cambia allí mismo y dice en qué sección está. Encuentra también las que ahora no se ven porque no tienen efecto."))
    secciones = [
        Opcion(idioma_txt, ajuste=cambiar_idioma,
               ayuda=tr("Cámbialo con las flechas izquierda y derecha. Automático usa el idioma de tu sistema: si es español, el juego va en español; "
                        "si no, en ese idioma si está instalado, y si no, en inglés. El cambio se aplica al volver a abrir el juego. "
                        "Los idiomas nuevos se instalan desde Opciones, Actualizaciones, Componentes, o copiando su carpeta en data, idiomas.")),
        buscar_op,
        si_no("opciones_todas", tr("Mostrar también las opciones que ahora no tienen efecto"),
              tr("Muchas opciones solo tienen efecto según cómo tengas otra: la respiración al cansarte, si te cansas al correr; la guía del policía, si puedes trabajar de policía; "
                 "las del contenido para adultos, si está activado. Con no, que es lo de serie, esas opciones no se ven mientras no tienen efecto, y aparecen al momento "
                 "en cuanto cambias la opción de la que dependen; el menú dice cuántas aparecen o se ocultan, y no pierden lo que tenías elegido. "
                 "Con sí, se ven todas, y las que ahora no tienen efecto lo dicen. La ayuda F1 de cada opción dice de cuál depende o cuáles dependen de ella.")),
        serie.opcion(lista_p),      # decir en cada opción si es nueva, cambiada o de serie
        *asistente.entradas_opciones(app, reg),     # el asistente, los perfiles, las opciones nuevas y tus opciones, tras el idioma
        seccion(tr("Voz"), [
            *(opciones_voz_android.entradas(app, numero) if android else [
               si_no("voz_sapi", tr("Usar la voz de Windows en lugar del lector de pantalla"),
                     tr("Con sí, el juego habla con la voz de Windows, que se ajusta justo debajo. Con no, habla tu lector de pantalla, y si no tienes ninguno abierto, la voz de Windows. Se aplica al momento."), al_cambiar=lambda: app.voz.cambiar(cfg["voz_sapi"])),
               numero("voz_velocidad", tr("Velocidad de la voz de Windows"), -10, 10, 1, tr("De menos diez a diez. Solo afecta a la voz de Windows; si usas un lector de pantalla, la velocidad se cambia en el lector."), depende=SAPI),
               numero("voz_tono", tr("Tono de la voz de Windows"), -10, 10, 1, tr("De menos diez, más grave, a diez, más agudo. Solo afecta a la voz de Windows."), depende=SAPI),
               numero("voz_volumen", tr("Volumen de la voz de Windows"), 0, 100, 10, tr("De cero a cien. Solo afecta a la voz de Windows."), depende=SAPI)]),
            *([] if android else voz_canales.opciones(app, lista_p)),         # los canales SAPI no se ofrecen en Android
            lista("detalle_voz", tr("Cuánto explica el juego al hablar"),
                  tr("Con poco, se quitan las frases que solo recuerdan qué tecla pulsar. Con mucho, en los menús se lee además la explicación de cada opción, sin tener que pulsar F1. Normal es lo de siempre.")),
            si_no("menu_posicion", tr("Decir la posición en los menús, por ejemplo 3 de 9"),
                  tr("Al moverte por un menú, después de cada opción dice cuál es y cuántas hay.")),
            si_no("callar_sin_foco", tr("Callar mientras el juego está en segundo plano"),
                  tr("Con sí, que es como viene, cuando cambias a otra ventana el juego deja de hablar, para no interrumpir a tu lector de pantalla en lo que estés haciendo. "
                  "Lo que pase mientras tanto va al historial: al volver, lo repasas con Re Pág. Los sonidos siguen. Con no, habla aunque estés en otra ventana, como antes.")),
            si_no("historial_al_final", tr("Al llegar un mensaje nuevo, el historial salta al final"),
                  tr("El historial de mensajes se repasa con Re Pág y Av Pág; Control Re Pág va al primero y Control Av Pág al último. Con sí, cada mensaje nuevo te lleva al final, "
                  "como siempre. Con no, si estás repasando, sigues donde estabas aunque lleguen mensajes, y vas al último con Control Av Pág.")),
            si_no("historial_menus", tr("Guardar en el historial lo que se lee al moverse por los menús"),
                  tr("Con no, el historial guarda lo que pasa y no se repite: diálogos, conversaciones, compras, pagos y avisos. Lo que se lee al abrir un menú o al moverte por sus opciones "
                  "no entra, porque se vuelve a oír volviendo a él. Con sí, entra todo, como antes.")),
            si_no("voces_grabadas", tr("Voces en las escenas"),
                  ayuda_=tr("Con sí, las escenas de las misiones suenan con una voz distinta para cada personaje, en lugar de leerlas tu lector de pantalla, y el texto sigue saliendo en braille. "
                         "Te llaman por el nombre del personaje con el que juegas y te hablan en masculino o en femenino, según hayas elegido. La frase que no tenga voz la dice tu lector. "
                         "Con no, todo lo dice tu lector de pantalla o, si no usas lector, la voz de Windows.")),
            idioma_voces(depende="voces_grabadas"),
            lista_p("voces_subtitulos", tr("Con las voces grabadas, que tu lector lea también el texto"),
                    {"no": tr("no"), "otro_idioma": tr("solo si la voz va en otro idioma"), "siempre": tr("siempre")},
                    tr("Como unos subtítulos leídos. Con no, que es lo de serie, la frase que tiene voz grabada solo suena con esa voz, y el texto va al braille y al historial. "
                       "Con solo si la voz va en otro idioma, cuando la escena suena en un idioma distinto del juego, por ejemplo el doblaje en inglés jugando en vietnamita, "
                       "tu lector lee además la frase en el idioma del juego, a la vez que la voz. Con siempre, la lee también cuando la voz va en tu idioma. "
                       "Con el idioma de las voces en automático, la voz va en otro idioma cuando una historia no está grabada en el del juego."), depende="voces_grabadas"),
            si_no("voces_seguidas", tr("Reproducir los diálogos seguidos hasta el final"),
                  ayuda_=tr("Como una película. Con sí, que es lo de serie, en una escena con voces grabadas cada frase empieza sola al acabar la anterior, sin el sonido "
                         "de aviso de cada frase; y si usas la voz de Windows en lugar del lector, también las frases sin grabar. Cada frase va igual al braille, al historial "
                         "y a la pantalla. Intro o flecha abajo pasan a la siguiente, flecha arriba la repite, flecha izquierda vuelve a la anterior, Espacio para o sigue, "
                         "F1 para y dice las teclas, y Escape salta la escena entera. Una frase sin voz grabada que lee tu lector de pantalla espera a que pulses Intro, "
                         "porque el juego no sabe cuándo acaba de hablar tu lector. Con no, cada frase se pasa a mano, como antes."), depende="voces_grabadas"),
            si_no("voces_propias", tr("Generar las voces de tu propio personaje"),
                  ayuda_=tr("Solo cuenta si juegas con un personaje hecho por ti. Con sí, las frases de la historia que dicen tu nombre se generan en tu ordenador, con las voces de los personajes, la primera vez que juegas con ese nombre: "
                         "unos segundos de espera al empezar y el resto mientras juegas. Con no, o si tu equipo no puede con el generador, esas frases las dice tu lector de pantalla. ") + vozgen.motivo(),
                  depende="voces_grabadas"),
            lista_p("cuadro_windows", tr("Escribir en el cuadro de texto de Windows"),
                    {"f2": tr("con F2"), "siempre": tr("siempre"), "no": tr("nunca")},
                    tr("Para escribir en cualquier idioma y con cualquier método de entrada, y editar a gusto un texto largo. Con F2, que es lo de serie, "
                       "en cualquier cuadro de texto del juego (el chat, los nombres, las notas) F2 abre un cuadro de edición de Windows con lo que "
                       "lleves escrito: lo lee tu lector como cualquier otro, y Aceptar lo da por escrito. Con siempre, se abre solo cada vez que el "
                       "juego te pide un texto. Con nunca, solo el cuadro del juego. Con el mando, siempre el del juego.")),
        ], tr("Con qué voz habla el juego.")),
        seccion(tr("Pantalla para baja visión"), opciones_pantalla(app, lista_p, si_no),
                tr("Para quien ve algo: el tamaño de la letra, los colores, el tamaño de la ventana y una línea de estado. Quien juega solo con el lector no nota nada.")),
        seccion(tr("Sonido y música"), [
            vol("vol_maestro", tr("Volumen general"), tr("Sube o baja a la vez todo el sonido del juego, de diez en diez. La voz de tu lector de pantalla no cambia. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_efectos", tr("Volumen de efectos"), tr("Los sonidos de lo que pasa a tu alrededor: motores, pasos, disparos, puertas y golpes. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_ambiente", tr("Volumen del ambiente"), tr("El fondo de cada sitio: la ciudad, el mar, los pájaros, la lluvia, los truenos y las campanas. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_vehiculos", tr("Volumen de vehículos")),
            vol("vol_combate", tr("Volumen de combate")),
            vol("vol_dialogo", tr("Volumen de diálogo grabado")),
            vol("vol_interfaz", tr("Volumen de avisos y balizas"), tr("Los sonidos de los menús, del dinero, de los mensajes y de las misiones, y las balizas. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_senales", tr("Volumen de las señales de ayuda"), tr("Baliza del GPS, radar, tono de puntería, sensor de proximidad, semáforos y el sonido propio de cada lugar. "
                "Se aplica además del volumen de su grupo: bájalo si las señales te tapan lo demás, o baja lo demás y deja este al máximo. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_musica", tr("Volumen de la radio y la música"), tr("La radio de los vehículos, el reproductor con auriculares y la música de ambiente. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            lista_p("musica_igualar", tr("Igualar el volumen de la música"),
                    {"no": tr("no, como antes"), "suave": tr("suave"), "normal": tr("normal"), "fuerte": tr("fuerte")},
                    tr("Para que todas las canciones de la radio, de Mi música y de la música de ambiente suenen igual de fuertes. Con suave, cada canción se lleva al mismo volumen "
                       "tal como se oye, y los golpes más fuertes se redondean en vez de bajar la canción entera. Con normal, que es lo de serie, además se acercan un poco los "
                       "pasajes flojos y los fuertes de una misma canción. Con fuerte, se acercan mucho: todo suena casi al mismo volumen, como en una radio de coche. "
                       "Con no, como antes de esta versión: solo se iguala el nivel medio, y una canción con golpes muy fuertes puede quedar más baja. "
                       "Se aplica desde la canción siguiente. No cambia los archivos de tu música."),
                    muestra=lambda: musica.poner_igualar(cfg["musica_igualar"])),
            si_no("musica_ambiente", tr("Música de ambiente"), tr("Música de fondo que cambia con la situación. Se calla sola cuando pones la radio en un vehículo y vuelve cuando la apagas o te bajas.")),
            vol("vol_ambiente_musical", tr("Volumen de la música de ambiente"), tr("Respecto a la radio. Cámbialo con las flechas izquierda y derecha."), depende="musica_ambiente"),
            _clave(Opcion(lambda: tr('La radio, al bajarte del vehículo: {v}').format(v=(tr('se queda en pausa y sigue luego por donde iba') if cfg['radio_pausa'] else tr('sigue sonando sin ti, como una emisora de verdad'))),
                   ajuste=lambda d: (cfg.__setitem__("radio_pausa", not cfg["radio_pausa"]), setattr(app.radio, "pausa", bool(cfg["radio_pausa"]))),
                   ayuda=tr("Vale para todas las emisoras y para Mi música. En pausa: al bajarte, la canción se detiene, y al subir a cualquier vehículo sigue justo donde se quedó; "
                         "cada emisora recuerda la suya, así que al volver a una que dejaste, sigue con su canción. Sin pausa: la emisora sigue su curso aunque no la oigas, "
                         "y al volver te la encuentras más adelante. Las canciones de menos de un minuto y medio empiezan siempre desde el principio.")), "radio_pausa"),
            *radio_propia.opciones(si_no, lista_p),      # Mi música, una sola parada en la R, y las noticias a pie (foro)
            si_no("radio_coches", tr("En un servidor, oír la radio de los vehículos de otros jugadores"),
                  tr("Con sí, cuando tienes cerca el vehículo de otro jugador que lleva puesta una emisora del juego, la oyes floja y apagada, desde donde está su vehículo, "
                  "y se pierde al alejarte. Solo suena si tú no llevas tu propia radio puesta, y solo una a la vez. Nunca se oye la música propia de nadie: de «Mi música» "
                  "no sale nada de tu ordenador, solo se cuenta qué emisora del juego llevas. Con no, no oyes la radio de nadie; los demás siguen oyendo la tuya.")),
            Opcion(tr("Mi música: cómo poner tus canciones en la radio, paso a paso"), lambda: mi_musica(app),
                   ayuda=tr("Los cuatro pasos para oír tu propia música en la radio de los vehículos, y la opción que abre la carpeta donde se copian las canciones.")),
            Opcion(lambda: tr('Abrir la carpeta de mi música: {_canciones_txt}').format(_canciones_txt=(_canciones_txt(app))), lambda: abrir_mi_musica(app),
                   ayuda=tr("Abre en el Explorador de Windows la carpeta donde se copian tus canciones, y la crea si no existe. Lo que copies ahí, en mp3, ogg, flac o wav, "
                         "suena en la emisora Mi música, que está en la radio de cualquier vehículo: se cambia de emisora con la R. No hace falta cerrar el juego: "
                         "al volver a sintonizar Mi música ya están las canciones nuevas.")),
            si_no("atenuar_al_hablar", tr("Bajar el ambiente y la música mientras habla la voz"),
                  tr("Cada vez que el juego dice algo, el sonido de fondo y la música bajan un momento para que se entienda mejor. Los efectos importantes, como motores, pasos y disparos, no bajan."),
                  al_cambiar=app.aplicar_volumenes),
            si_no("sonido_mono", tr("Sonido mono, lo mismo por los dos oídos"),
                  tr("Para quien oye por un solo oído o usa un solo auricular. Se pierde la sensación de izquierda y derecha: oriéntate con el radar, el escáner y el GPS hablado."),
                  al_cambiar=app.aplicar_volumenes),
            si_no("sonido_interfaz_estereo", tr("Sonidos de los menús y de los avisos en estéreo"),
                  tr("Con sí, que es como viene, los sonidos de los menús, del móvil y de los avisos que no salen de ningún sitio del mundo suenan en estéreo si su archivo es estéreo, "
                  "como en un pack de sonidos grabado así. Los sonidos que se colocan a tu alrededor (pasos, coches, disparos, lugares) siguen en mono, porque el juego los pone a la izquierda "
                  "o a la derecha. Con no, todo suena en mono, como antes. Los sonidos de serie ya son casi todos mono: se nota sobre todo con packs. Con el sonido mono encendido se oye todo igual por los dos oídos."),
                  al_cambiar=app.recargar_sonidos),
            si_no("pasos_alternos", tr("Tus pasos, uno a cada lado"),
                  tr("Con sí, que es como viene, tus pasos suenan uno un poco a la izquierda y el siguiente un poco a la derecha, como los dos pies. "
                  "Con no, todos suenan al centro, delante de ti. Vale con los dos motores de sonido.")),
            _clave(Opcion(lambda: tr('Cambio de marchas al acelerar: {v}').format(v={"marchas": tr("con marchas, como un coche de verdad"), "sin_golpe": tr("con marchas, sin el golpe de la palanca"),
                                                                              "continuo": tr("automático suave, sin marchas")}.get(cfg["sonido_marchas"], tr("con marchas, como un coche de verdad"))),
                   ajuste=lambda d: cfg.__setitem__("sonido_marchas", OPCIONES["sonido_marchas"][(OPCIONES["sonido_marchas"].index(cfg["sonido_marchas"]) + d) % 3]),
                   ayuda=tr("Al acelerar, tu vehículo mete las marchas como uno de verdad: el motor sube de vueltas, suena el golpe de la palanca y baja, varias veces, hasta que llega a la velocidad que lleva. "
                         "No es que algo vaya mal: es el cambio de marchas, y al frenar las baja. Con marchas, sin el golpe de la palanca, el motor sube y baja igual pero no suena el golpe. "
                         "Con automático suave no hay marchas: el motor sube de tono poco a poco con la velocidad, sin subidas ni bajadas. Solo cambia cómo suena: el vehículo va igual. Las flechas izquierda y derecha lo cambian.")), "sonido_marchas"),
            si_no("tinnitus", tr("Oído amortiguado tras disparos y explosiones"),
                  tr("Los impactos cercanos apagan brevemente los sonidos del mundo. Las voces y las señales de orientación siguen claras."),
                  al_cambiar=app.aplicar_volumenes),
            dep.marcar(Opcion(lambda: tr('Motor de sonido: {v}').format(v=(tr('envolvente, binaural') if cfg['motor_sonido'] == 'envolvente' else tr('clásico'))) +
                   (tr(". Se aplicará al volver a abrir el juego") if (cfg["motor_sonido"] == "envolvente") != bool(getattr(app.mez, "envolvente", False)) else ""),
                   ajuste=lambda d: cfg.__setitem__("motor_sonido", "clasico" if cfg["motor_sonido"] == "envolvente" else "envolvente"),
                   ayuda=tr("El motor envolvente usa sonido binaural: con auriculares se distingue si algo suena delante o detrás, y no solo a izquierda o derecha. "
                         "Además mezcla el sonido fuera del programa, así que no da tirones cuando hay muchos sonidos a la vez. El clásico es el de siempre. "
                         "El cambio se aplica al cerrar y volver a abrir el juego. En ordenadores con procesador antiguo, y con el sonido mono activado, se usa siempre el clásico.")),
                       "motor_sonido", tr("Motor de sonido")),
            si_no("eco_lugares", tr("Eco según el lugar, solo con el motor envolvente"),
                  tr("Con el motor envolvente, los sonidos del mundo llevan el eco del sitio donde estás: poco en el campo y en la playa, algo en la calle, más entre naves, largo en la montaña y corto y cercano dentro de un local. "
                  "Además, lo que vuela suena por encima, y si vuelas tú, la ciudad suena por debajo. Con el motor clásico esta opción no hace nada."),
                  al_cambiar=app.aplicar_volumenes, depende=ENVOLVENTE),
            Opcion(lambda: _salida_txt(app), ajuste=lambda d: _cambiar_salida(app, "salida_sonido", d),
                   ayuda=tr("Por dónde suena el juego. De serie, la salida de Windows: si conectas o quitas los auriculares, o cambias la salida en Windows, el juego se va con ella, "
                         "y si se corta, vuelve a sonar solo en cuanto hay otra. También puedes elegir una con las flechas izquierda y derecha: el cambio es al momento, y suena una muestra "
                         "por la nueva. Si la elegida se desconecta, el juego suena por la de Windows hasta que vuelva. La voz de tu lector de pantalla sale por donde la tenga puesta él.")),
            dep.marcar(Opcion(lambda: _salida_extra_txt(app), ajuste=lambda d: _cambiar_salida(app, "salida_extra", d),
                   ayuda=tr("Además de la salida de arriba, el mismo sonido del juego por otra a la vez: por ejemplo un cable de audio virtual que recoja un programa de grabación "
                         "o de retransmisión, o unos segundos auriculares. Para grabar o emitir sin cambiar por dónde lo oyes tú. Solo con el motor clásico: con el envolvente, "
                         "los programas como OBS pueden recoger el sonido del juego directamente, con la captura de audio de una aplicación.")),
                       "salida_extra", tr("Segunda salida, para grabar o retransmitir"), CLASICO),
            dep.marcar(Opcion(lambda: tr('Sonido holgado, para equipos donde el audio da chasquidos o cortes: {v}').format(v=(tr('sí') if cfg['sonido_holgado'] else tr('no'))) +
                   (tr(". Se aplicará al volver a abrir el juego") if bool(cfg["sonido_holgado"]) != bool(getattr(app.mez, "holgado", False)) and not getattr(app.mez, "envolvente", False) else ""),
                   ajuste=lambda d: cfg.__setitem__("sonido_holgado", not cfg["sonido_holgado"]),
                   ayuda=tr("Con el motor clásico, el juego prepara el sonido en trozos más grandes. Los sonidos llegan unas centésimas de segundo más tarde, "
                         "pero dejan de oírse chasquidos, cortes o tartamudeos en ordenadores justos de potencia o con tarjetas de sonido delicadas. "
                         "Pruébalo si el audio te da tirones; otra solución es el motor envolvente. El cambio se aplica al cerrar y volver a abrir el juego.")),
                       "sonido_holgado", tr("Sonido holgado, para equipos donde el audio da chasquidos o cortes"), CLASICO),
            lista_p("sonidos_a_la_vez", tr("Sonidos a la vez"),
                    {"normal": tr("normal"), "reducido": tr("reducido, para equipos modestos"), "minimo": tr("mínimo, para equipos muy justos")},
                    tr("Cuántos sonidos pueden sonar a la vez. Con un tiroteo grande, muchos vehículos, ambulancias y bomberos juntos, un ordenador modesto no da abasto "
                       "y el sonido se entrecorta. Con normal, que es lo de serie, hasta unos cincuenta. Con reducido, unos treinta, y con mínimo, unos veinte; "
                       "con el motor clásico, además, solo se mezclan los más fuertes de cada momento. Siempre tienen prioridad las señales para orientarte, "
                       "los avisos, las voces, los disparos, las explosiones y las sirenas; lo primero que se deja de oír es el ambiente y lo que suena más flojo o más lejos. "
                       "Se aplica al momento."), muestra=lambda: app.mez.poner_limite(cfg["sonidos_a_la_vez"])),
            si_no("sonidos_propios", tr("Tus propios sonidos, siempre por delante"),
                  tr("Con sí, que es lo de serie, tus pasos, tus disparos, la recarga y los golpes que recibes nunca se quedan sin sonar por el tope de sonidos a la vez: "
                     "en un tiroteo grande, con sirenas, helicóptero y explosiones, sigues oyendo por dónde andas y cuándo disparas, y lo que cede su sitio es lo de "
                     "los demás que menos se oye. Con no, tus sonidos compiten con los demás como antes. Se aplica al momento."),
                  al_cambiar=lambda: setattr(app.mez, "prioridad_propios", bool(cfg["sonidos_propios"]))),
            dep.marcar(Opcion(lambda: tr('Pack de sonidos: {nombre_pack}').format(nombre_pack=(nombre_pack())), ajuste=cambiar_pack,
                   ayuda=tr("Elige con las flechas izquierda y derecha entre los sonidos por defecto y los packs, que son las subcarpetas de data, sonidos. Se aplica al momento. Los sonidos que el pack no trae siguen sonando con el original. "
                         "El juego dice si el pack es normal, con los sonidos del juego, o extendido: uno que trae además disparos y explosiones oídos de lejos o desde dentro de un local, "
                         "y pitidos de oídos. Con un pack extendido aparecen debajo sus opciones; con uno normal o con los de serie no se ven.")),
                       "pack_sonidos", tr("Pack de sonidos")),
            lista_p("pack_cambio", tr("Al elegir pack con las flechas, se carga"),
                    {"al_pararse": tr("al pararte en uno"), "al_momento": tr("en cada pulsación")},
                    tr("Cargar un pack entero lleva unos segundos en un ordenador modesto. Con al pararte en uno, que es lo de serie, al recorrer la lista con las flechas "
                       "suena solo una muestra de cada pack, y el que elijas se carga cuando te paras en él menos de un segundo; el juego dice entonces que está cargado. "
                       "Con en cada pulsación, como antes: cada pack se carga al momento, aunque solo estés pasando por él.")),
            si_no("pack_extendido", tr("Usar los sonidos extendidos del pack"),
                  tr("Solo con un pack extendido. Con sí, que es lo de serie, el juego usa lo que el pack trae de más: los disparos y las explosiones oídos de lejos, "
                     "los oídos desde dentro de un local y los pitidos de oídos, cada cosa según sus opciones de debajo. Con no, el pack suena como uno normal."),
                  depende=D("pack_sonidos", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]))),
            si_no("pack_ext_lejos", tr("Disparos y explosiones oídos de lejos"),
                  tr("Con sí, que es lo de serie, a partir de cierta distancia un disparo o una explosión suena con su versión lejana: sin el chasquido de cerca, "
                     "solo el estampido que rueda por la calle y sin agudos, como de verdad. Con no, suena el de cerca, más bajo."),
                  depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            numero("pack_ext_lejos_m", tr("Metros a partir de los que suena de lejos"), 60, 300, 20,
                   tr("La distancia, en metros, desde la que un disparo o una explosión suena con su versión lejana. De 60 a 300; de serie, 120."),
                   depende=D("pack_ext_lejos", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"] and c["pack_ext_lejos"])),
            si_no("pack_ext_interior", tr("Disparos y explosiones oídos desde dentro de un local"),
                  tr("Con sí, que es lo de serie, si estás dentro de un local y fuera hay tiros o una explosión, suenan con su versión oída a través del muro y la ventana: "
                     "graves, apagados y con el eco corto de la habitación. Con no, suenan como en la calle."),
                  depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            lista_p("pack_ext_pitido", tr("Pitido de oídos tras un estallido cercano"),
                    {"normal": tr("normal"), "solo_muy_cerca": tr("solo muy cerca"), "a_menudo": tr("a menudo"), "no": tr("no")},
                    tr("Tras un disparo o una explosión muy cerca de ti, suena uno de los pitidos de oídos del pack: un tono agudo y limpio que se apaga en unos segundos, "
                       "al centro y sin eco. Con normal, que es lo de serie, con un estallido cercano; con solo muy cerca, solo si es casi encima; con a menudo, también algo más lejos; "
                       "con no, nunca. Suena uno a la vez. Va aparte de Oído amortiguado, que apaga el mundo un momento."),
                    depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            si_no("igualar_volumen", tr("Igualar el volumen de los sonidos cambiados"), tr("Lleva cada sonido de un pack, o que hayas sustituido a mano, al mismo nivel que tenía el original, para que ninguno quede demasiado fuerte ni demasiado flojo."), al_cambiar=app.recargar_sonidos),
            serie.contiene(Opcion(tr("Ajustar el volumen de cada sonido"), lambda: volumen_sonidos(app), ayuda=tr("Todos los sonidos del juego, por los mismos grupos que en Aprender los sonidos, y con un buscador. Intro los hace sonar y las flechas izquierda y derecha suben o bajan ese sonido en concreto, del 30 al 200 por ciento. Se suma a los volúmenes generales de arriba: primero se aplica el de cada sonido y encima el de efectos, ambiente o avisos. Dice cuántos tienes cambiados y deja restablecer uno, un grupo o todos.")), ("vol_sonidos",)),
            *sonido_mas.opciones(si_no),         # enciclopedia, subtítulos, silbar, grabadora y oído (1.8.6, issue 144)
        ], tr("Volúmenes, música de ambiente y packs de sonidos.")),
        serie.contiene(Opcion(tr("Teclas y mando"), lambda: teclas_y_mando(app, mando),
               ayuda=tr("El teclado y el mando: cambiar las teclas por categorías, cambiar los botones por funciones o botón a botón, la vibración y los nombres de los botones, "
                        "y consultar todas las teclas y los botones que tienes ahora.")), serie.EN_TECLAS_Y_MANDO),
        seccion(tr("Movimiento y conducción"), [
            lista("movimiento", tr("Movimiento a pie"), tr("En modo brújula el oído mira siempre al norte. Con giros, el sonido gira contigo.")),
            si_no("correr_alternar", tr("Correr con una pulsación, sin mantener la tecla"),
                  tr("Con sí, una pulsación de Mayúsculas te pone a correr y otra te devuelve al paso, sin tener que mantenerla. Con no, corres mientras la mantienes pulsada.")),
            lista_p("aguante_correr", tr("Aguante al correr"),
                    {"normal": tr("normal"), "poco": tr("poco, te cansas enseguida"), "mucho": tr("mucho, aguantas corriendo largo rato"), "sin": tr("sin cansancio, corres sin límite como antes")},
                    tr("Corriendo con Mayúsculas se gasta el aliento, y andando o parad[o|a] se recupera. Cuando se acaba pasas a andar sol[o|a], el juego lo dice y se oye tu respiración agitada; "
                       "cuando te recuperas, lo dice y puedes volver a correr. Con normal, que es lo de serie, aguantas corriendo cerca de un minuto, más con la habilidad de resistencia, "
                       "en forma o huyendo de la policía, y menos con kilos de más o con una lesión. Con poco te cansas antes y te recuperas más despacio; con mucho, al revés. "
                       "Con sin cansancio se corre como siempre, sin límite. La V dice el aliento que te queda. Caminar solo con la U sigue funcionando: si te cansas, anda en vez de correr.")),
            lista_p("respiracion_volumen", tr("Volumen de la respiración al cansarte"),
                    {"normal": tr("normal"), "baja": tr("baja, más suave"), "alta": tr("alta, más fuerte"), "apagada": tr("apagada, sin respiración")},
                    tr("Cómo de fuerte se oye tu respiración agitada cuando te falta el aliento. Suena desde tu personaje, más fuerte cuanto más cansad[o|a] estás. Con apagada no suena, "
                       "y el juego sigue diciendo con palabras cuándo te cansas y cuándo te recuperas. Al cambiarla se oye una muestra."), muestra=muestra_respiracion,
                    depende=D("aguante_correr", cuando=lambda c: c["aguante_correr"] != "sin")),
            lista_p("respiracion_frecuencia", tr("Frecuencia de la respiración al cansarte"),
                    {"normal": tr("normal"), "lenta": tr("lenta, se oye menos a menudo"), "rapida": tr("rápida, se oye más a menudo")},
                    tr("Cada cuánto se repite tu respiración agitada mientras te falta el aliento: normal, más espaciada o más seguida."),
                    depende=D("respiracion_volumen", cuando=lambda c: c["respiracion_volumen"] != "apagada")),
            si_no("paseo_sucesos", tr("Caminando solo, pararse cuando pasa algo cerca"),
                  tr("Con sí, que es lo de serie, si vas caminando solo con la U y empieza un suceso cerca (un atraco, algo perdido, una pelea), "
                     "te paras para que decidas si vas. Con no, solo suena el aviso y sigues caminando: eres tú quien decide pararse.")),
            *sucesos_volante.opciones(lista_p, D),      # al volante, pararse cuando pasa algo cerca
            si_no("paseo_esperar", tr("Caminando solo, esperar a que pasen los vehículos y el tren"),
                  tr("Con sí, que es lo de serie, cuando caminas solo con la U hasta el destino del GPS, antes de cruzar una calzada o una vía te paras en la acera "
                  "a que pase el coche o el tren que viene, y sigues cuando no hay peligro. Nunca te para encima de una vía ni en medio de la calzada: si ya estás en ella, terminas de cruzar. "
                  "Si te busca la policía, no se para nunca. Con no, sigues andando sin esperar, y tienes que estar atent[o|a] tú al tráfico.")),
            lista("conduccion", tr("Conducción"), tr("También se cambia durante el juego con F2.")),
            si_no("frenada_auto", tr("Frenada automática ante el tráfico"), tr("En conducción asistida, el coche frena solo para no chocar con el vehículo de delante. Mantén A para adelantarlo."), depende=ASISTIDA),
            lista_p("piloto_frena", tr("Ante quién frena el piloto de tu coche"), {"todos": tr("ante todos"), "policia": tr("solo ante la policía"), "nadie": tr("ante nadie")},
                    tr("Para el piloto del GPS cuando lleva tu coche y para la frenada automática. Con ante todos, que es lo de serie, frena por el que va delante y por el que cruza. "
                       "Con solo ante la policía, a los demás coches los embiste, con sus daños y sus consecuencias, pero no a un coche de policía. Con ante nadie, no frena por nadie, "
                       "como el estilo temerario. Tu chófer y quien conduce por ti frenan siempre ante todos.")),   # issue 228
            si_no("crucero", tr("Mantener la velocidad con una tecla"),
                  tr("En conducción asistida, la tecla Fin deja el coche a la velocidad que llevas, sin mantener la flecha arriba, y otra pulsación la suelta. "
                     "Mayúsculas Fin la fija al límite de la ciudad, y con la velocidad fija, Mayúsculas flecha arriba y Mayúsculas flecha abajo la suben y la bajan de diez en diez. "
                     "Frenar la suelta; acelerar no: al soltar la flecha arriba se queda fija la nueva. La frenada automática sigue frenando por el que va delante. Con no, la tecla Fin no hace nada.")),
            si_no("motor_al_subir", tr("Arrancar el motor al subir"), tr("Con sí, como viene, el motor arranca solo al subir. Con no, subes con el motor apagado y lo arrancas tú con Mayúsculas E; un coche forzado, sin llave, tarda un momento en arrancar porque hay que hacerle el puente. Un vehículo que dejaste apagado sigue apagado al volver, con sí o con no, y uno que le quitas a su conductor sigue en marcha.")),
            si_no("sonar", tr("Sensor de proximidad al volante"), tr("Al volante, pita cuando tienes un obstáculo cerca: más agudo cuanto más cerca, y por el lado en que está. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["sonar"] and app.mez.sonar("sonar", cat="interfaz", vol=0.6)),
            lista_p("volante_carril", tr("Conducción libre: el carril de oído"),
                    {"no": tr("no"), "motor": tr("el motor se va hacia el borde"), "tono": tr("un toque desde el borde")},
                    tr("Solo en conducción libre, yendo por una calle. Con el motor se va hacia el borde, el sonido de tu motor se desplaza hacia el lado del carril al que te acercas: "
                       "a la derecha, el bordillo; a la izquierda, la línea del centro; y del todo a la izquierda si invades el carril contrario. En el centro del carril suena en medio. "
                       "Con un toque desde el borde, el motor no se mueve y suena un toque corto desde ese lado, más seguido cuanto más te desvías. Con no, que es lo de serie, nada de esto. "
                       "En los cruces y en diagonal no suena. Cámbialo con las flechas izquierda y derecha; los números, en el editor de mods."),
                    muestra=lambda: cfg["volante_carril"] == "tono" and app.mez.sonar("tono_carril", cat="interfaz", pan=0.8, vol=0.6), depende=LIBRE),
            si_no("volante_cuenta", tr("Conducción libre: cuenta atrás antes de cada giro del GPS"),
                  tr("Con sí, que es lo de serie, en conducción libre y con un destino en el GPS, antes de cada giro suenan tres pitidos por el lado hacia el que hay que girar, "
                     "el último más agudo: gira justo después del último. La primera vez el juego lo explica. Con no, solo te guían la voz del GPS y la baliza. "
                     "Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["volante_cuenta"] and app.mez.sonar("tono_cuenta_giro", cat="interfaz", pan=0.7, vol=0.6, tono=1.5), depende=LIBRE),
            si_no("volante_frenada", tr("Conducción libre: tono de frenada"),
                  tr("Con sí, que es lo de serie, en conducción libre suena un tono cuando hay que frenar para tomar la próxima curva del GPS o para parar en el semáforo en rojo de delante: "
                     "cuanto más hay que frenar, más agudo y más seguido. Si no suena, vas bien. Con no, no suena. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["volante_frenada"] and app.mez.sonar("tono_frenada", cat="interfaz", vol=0.5, tono=1.6), depende=LIBRE),
            lista_p("copiloto", tr("Copiloto en las carreras y las persecuciones"),
                    {"no": tr("no"), "poco": tr("poco, solo las curvas cerradas y los peligros"), "normal": tr("normal, las curvas y los peligros"),
                     "mucho": tr("mucho, también las curvas suaves, las que van seguidas y los semáforos en rojo")},
                    tr("En una carrera, cuando te busca la policía o cuando persigues a alguien que huye, y conduciendo tú, alguien te canta lo que viene por la ruta del GPS: "
                       "«derecha cerrada en cincuenta», «izquierda en cien, y luego derecha». También los peligros: un control o unos pinchos de la policía, un coche parado delante, "
                       "el final de la calle si no llevas destino. Si va contigo tu pareja o quien te acompaña, lo dice con su nombre; si no, alguien de tu banda que vaya en el vehículo, "
                       "y si no, un copiloto sin nombre. Con el piloto del GPS al volante calla. Vale en conducción asistida y libre, y también en un servidor en línea. "
                       "Lo de serie es normal. Cámbialo con las flechas izquierda y derecha; las frases, en el editor de mods.")),
            si_no("puertas_pasajeros", tr("Puertas de los pasajeros"),
                  tr("Con sí, que es lo de serie, cuando alguien sube o baja de tu vehículo se oye su puerta, desde su asiento y un momento después de la tuya, uno detrás de otro: los de tu banda, "
                     "tus guardaespaldas, tu perro, el chófer cuando se baja y te deja el coche, los clientes del taxi, los heridos de la ambulancia, los viajeros del autobús, "
                     "y tus amigos o los jugadores que suben contigo en línea. En una moto, una bici o un quad no hay puerta: suena el subir y el bajar. "
                     "Con no, solo suenan tu puerta y la de quien te acompaña de la vida social, como antes.")),
            si_no("combustible", tr("Combustible: los vehículos gastan y hay que repostar"),
                  tr("Cada coche, moto o camión tiene su depósito y gasta al rodar, más cuanto más deprisa. Avisa al entrar en reserva; con el depósito vacío, el motor se para. "
                  "Se reposta en las gasolineras sin bajarte del vehículo, con un bidón comprado en ellas o llamando a la asistencia en carretera desde el móvil, en Servicios. "
                  "La tecla V te dice cuánto queda. No cuenta en los barcos, en lo que vuela, en las bicicletas ni en los vehículos de las misiones.")),
            si_no("averias", tr("Averías: pinchazos y revisiones"),
                  tr("Cada vehículo cuenta los kilómetros que rueda. De tarde en tarde pincha una rueda: se oye, y el coche no pasa de media velocidad hasta que la cambias, "
                  "con una de repuesto desde el móvil, en un taller o llamando a la asistencia. Cada cierto número de kilómetros toca revisión en un taller; si no la pasas, los frenos van a peor. "
                  "La tecla V, al volante, dice los kilómetros y lo que le pasa.")),
            lista_p("robo_vehiculos", tr("Te pueden robar el vehículo aparcado en la calle"),
                    {"moderado": tr("sí, con riesgo moderado"), "bajo": tr("sí, con riesgo bajo"), "alto": tr("sí, con riesgo alto"), "no": tr("no")},
                    tr("Un vehículo tuyo aparcado en la calle, fuera de un garaje o de un aparcamiento vigilado, puede desaparecer. El riesgo depende del barrio, de la hora "
                       "(de noche, más), de lo que vale, de tu fama en la calle y de tus enemigos: una banda que va a por ti puede llevárselo por represalia. Los aparcamientos "
                       "vigilados son los de los hoteles, el aeropuerto, los hospitales, la estación, el casino, los concesionarios y las comisarías: allí no lo toca nadie, "
                       "a cambio de una cuota cada medianoche. En el taller se montan la alarma, el inmovilizador y el localizador GPS. Si te lo roban, te enteras por la alarma, "
                       "por el localizador o al volver, y eliges: denunciarlo, y la policía lo busca unos días (si no aparece, el seguro paga una parte), o buscarlo por tu cuenta "
                       "en una misión. Si no haces nada, a los pocos días lo despiezan. Con riesgo moderado, que es lo de serie, pasa de vez en cuando; con bajo, menos de la mitad; "
                       "con alto, más del doble; con no, nunca, como antes, y el taller no ofrece la seguridad. El primer día de la partida no pasa. No en un servidor en línea "
                       "ni en New Calder, en 1929.")),
            lista_p("robo_vehiculos_recuperar", tr("Recuperar tu vehículo robado"),
                    {"mixto": tr("unas veces a las buenas y otras a las malas"), "pacifico": tr("siempre a las buenas"), "duro": tr("siempre a las malas, y más difícil")},
                    tr("Qué te encuentras cuando vas a por tu vehículo robado. Con unas veces a las buenas y otras a las malas, que es lo de serie, a veces lo han dejado "
                       "tirado; otras te espera quien se lo llevó, con navaja o pistola, o su banda, y si era una represalia, unos cuantos de los que van a por ti. "
                       "Con siempre a las buenas, basta con ir a por él. Con siempre a las malas, siempre hay pelea, con uno más."),
                    depende=D("robo_vehiculos", cuando=lambda c: c["robo_vehiculos"] != "no")),
            si_no("normas_trafico", tr("Normas de tráfico: multas y carné por puntos"),
                  tr("Saltarte un semáforo en rojo o ir muy por encima del límite cuesta una multa y puntos del carné, pero solo si te ve la policía. "
                  "Sin puntos te retiran el carné, y conducir delante de un agente pasa a ser un delito. Los puntos se recuperan con un curso en una academia. "
                  "Con la sirena puesta, o cuando ya te buscan, no hay multas. Los semáforos cuentan en conducción asistida. La tecla V dice los puntos que te quedan."),
                  depende=CON_POLICIA),
            si_no("piloto_gps", tr("Piloto del GPS, el coche va solo hasta el destino"),
                  tr("Con un destino marcado en el GPS y en conducción asistida, el coche conduce solo: acelera, frena, gira, espera en los semáforos y se detiene al llegar. "
                  "Con cualquier flecha o el espacio mandas tú. Se activa también con la tecla Y al volante."), depende=ASISTIDA),
            estilo_piloto(),
            si_no("piloto_trabajos", tr("En los trabajos, el piloto sigue solo al destino siguiente"),
                  tr("Con sí, que es lo de serie, trabajando de taxista, en la ambulancia, en el autobús, en la grúa o de reparto, cuando el piloto del GPS llega y el trabajo marca el destino siguiente, "
                  "por ejemplo adonde quiere ir el cliente que acaba de subir, el piloto sigue solo hasta allí, y al llegar cobras. Con no, se para y espera a que pulses la Y, como al acabar un paso de una misión. "
                  "En las carreras el piloto nunca se para en los puntos de control."), depende="piloto_gps"),
            si_no("ambulancia_camilla", tr("En la ambulancia, la camilla con la X"),
                  tr("Con sí, que es lo de serie, trabajando en la ambulancia, al llegar junto al herido paras y despliegas la camilla con la X; los sanitarios lo suben y, "
                  "con otra X, recoges la camilla con él dentro. En urgencias, lo mismo para bajarlo. Cada paso suena y se dice. Con no, el herido sube y baja solo al pararte, como antes.")),
            lista_p("margen_x", tr("Margen de las acciones con la X en un vehículo"),
                    {"amplio": tr("amplio"), "normal": tr("normal"), "estricto": tr("estricto, como antes")},
                    tr("Cuánto hay que afinar al pulsar la X al volante: enganchar un coche con la grúa, sacar la camilla de la ambulancia o abrir la manguera de los bomberos. "
                       "Con amplio, que es lo de serie, la grúa engancha un coche parado a unos {ga} metros a la redonda, delante, detrás o al lado; la camilla sale a unos {ca} metros "
                       "del herido o de urgencias, la manguera llega a {ma} metros, y vale sin parar del todo el vehículo. Con normal, algo menos: {gn}, {cn} y {mn} metros. "
                       "Con estricto, como antes: el coche tiene que estar justo delante o detrás de la grúa, a menos de {ge} metros, la camilla a {ce} metros y la manguera a {me}, "
                       "y hay que parar del todo. Con amplio o normal, si hay varios coches al alcance de la grúa, la X abre una lista corta para elegir, con la distancia y el lado "
                       "de cada uno. La grúa engancha coches aparcados, abandonados y parados en el tráfico; si va alguien dentro, se baja y protesta, y si no es tuyo es un delito. "
                       "Los metros se cambian en el editor de mods.").format(
                        ga=_m_x("amplio", "grua_alcance"), ca=_m_x("amplio", "camilla_radio"), ma=_m_x("amplio", "manguera_alcance"),
                        gn=_m_x("normal", "grua_alcance"), cn=_m_x("normal", "camilla_radio"), mn=_m_x("normal", "manguera_alcance"),
                        ge=_m_x("estricto", "grua_alcance"), ce=_m_x("estricto", "camilla_radio"), me=_m_x("estricto", "manguera_alcance"))),
            si_no("guia_x", tr("Con la X en un vehículo, decir dónde está lo que buscas"),
                  tr("Con sí, que es lo de serie, si pulsas la X al volante y lo que buscas queda fuera de tu alcance, se dice a cuántos metros está y hacia dónde, "
                     "mirando hacia donde va el vehículo: delante, detrás, a la izquierda o a la derecha, y suena un toque hacia allí. Vale para el coche más cercano que "
                     "puede enganchar la grúa, el herido o urgencias con la ambulancia, el fuego más cercano con la manguera y, de servicio con la grúa, el coche que hay que "
                     "recoger o el destino. Con no, solo se dice que no hay nada al alcance, como antes.")),
            si_no("piloto_carreras_sin_parar", tr("En las carreras, el piloto no para en los semáforos"),
                  tr("Con sí, que es lo de serie, cuando corres una carrera, de una misión o en el sitio de carreras, el piloto del GPS va a toda velocidad y no espera en rojo, "
                  "como los rivales, aunque lo tengas en modo normal; lo dice al empezar. Con no, en las carreras también manda el modo que elijas con Mayúsculas Y, "
                  "y en normal o con prisa para en los semáforos, aunque así es más fácil perder. Fuera de las carreras manda siempre tu modo, también en las misiones contra el reloj."),
                  depende="piloto_gps"),
            piloto_vehiculos.opcion_huida(lista_p, depende="piloto_gps"),      # con la policía detrás, pasar en rojo (foro)
            *ventanillas.opciones(lista_p, D),      # las ventanillas (1.8.5, foro 976)
            lista_p("detector_aviso", tr("El detector de radares avisa"),
                    {"todo": tr("con pitido y voz"), "pitido": tr("solo con el pitido"), "voz": tr("solo con la voz"), "no": tr("no, apagado")},
                    tr("El detector de radares es una mejora del taller: con el vehículo en marcha, si hay policía cerca, pita más rápido y más agudo cuanto más cerca está, "
                       "por el lado en que está, y de vez en cuando la voz dice dónde. Con pitido y voz, que es lo de serie, avisa de las dos formas; solo con el pitido "
                       "o solo con la voz, de una; con no, el detector se queda apagado en todos tus vehículos, sin quitarlo del taller.")),
            lista_p("atascos_salida", tr("Salir de los atascos"),
                    {"normal": tr("sí, a los {s} segundos").format(s=VCA.AJ.entero("atasco_normal")),
                     "rapido": tr("enseguida, a los {s} segundos").format(s=VCA.AJ.entero("atasco_rapido")),
                     "paciente": tr("con paciencia, a los {s} segundos").format(s=VCA.AJ.entero("atasco_paciente")), "no": tr("no, como antes")},
                    tr("Cuando el coche en el que vas lo lleva otro (tu pareja, tu chófer o el piloto del GPS) y se queda parado sin un semáforo en rojo delante, "
                       "primero pita; si sigue igual, el coche que estorba se aparta, y si no se puede apartar, como uno tuyo o una patrulla, quien conduce lo rodea. "
                       "Los coches del tráfico atascados dan media vuelta, y los que están lejos se van. Con sí, que es lo de serie, a los {n} segundos parado; "
                       "enseguida, a los {r}; con paciencia, a los {pa}. Con no, se espera como antes: el tráfico atascado solo se va pasado un buen rato. "
                       "Los segundos se cambian en el editor de mods.").format(n=VCA.AJ.entero("atasco_normal"), r=VCA.AJ.entero("atasco_rapido"), pa=VCA.AJ.entero("atasco_paciente"))),
            si_no("motos_calle", tr("Las motos nuevas también por la calle"),
                  tr("Con sí, que es lo de serie, las motos que llegan en la 1.8.3 (la deportiva Rayo Negro, la custom Bisonte, la trail Lince, el ciclomotor Hormiga de reparto y la eléctrica Voltio) "
                     "circulan en el tráfico y aparecen aparcadas por los barrios. Con no, solo se compran en las tiendas de motos y no salen por la calle.")),
            lista_p("caidas_moto", tr("Caerse de la moto al chocar"),
                    {"normal": tr("normal"), "leve": tr("leve, menos daño y sin lesiones"), "realista": tr("realista, más daño y más lesiones"), "sin": tr("sin caída, como en un coche")},
                    tr("Al chocar en moto, bici, quad o scooter a cierta velocidad, contra un vehículo o una pared, sales despedid[o|a] y caes al suelo fuera del vehículo; pierdes salud según lo rápido que fueras "
                       "y, con los atropellos realistas puestos, puedes romperte algo o hacerte una herida. Se oye la caída y el vehículo se queda en el suelo, de lado: acércate y pulsa F para levantarlo y subir. "
                       "Con el casco, que se compra en las tiendas de motos y te pones solo al subir, el golpe hace mucho menos daño. Pasa igual si conduce el piloto del GPS. "
                       "Con leve hace falta ir más rápido para caerte, el golpe duele la mitad y no te lesionas; con realista basta con menos velocidad, duele más y te lesionas más a menudo. "
                       "Con sin caída, un choque en moto es como en un coche, como antes.")),
            si_no("astillero", tr("El astillero: mejoras para tu barco"),
                  tr("Con sí, que es lo de serie, en las náuticas de Puerto Bravo, San Lucero y Cala Brava hay astillero: a tu barco, amarrado en esa localidad, le montas casco "
                  "reforzado (aguanta más golpes), motor (más velocidad y aceleración), hélice (acelera mucho mejor), depósito mayor, sonar (pescando desde tu barco, pican antes "
                  "y salen peces mejores), luces (de noche, las balizas del mar se oyen desde más lejos) y bodega con nevera (el pescado vale más). Cada mejora tiene su precio y su "
                  "sonido, va con el barco y sale en su ficha técnica. Si además juegas con combustible, tu barco gasta gasóleo en el mar: se llena en el astillero, se reposta en "
                  "los muelles y, si te quedas seco, Salvamento te remolca desde el móvil, en Servicios, la asistencia. Con no, los barcos van de serie, como antes, y no gastan. "
                  "En un servidor en línea no hay astillero.")),
            si_no("viajes_trayecto", tr("Viajes en taxi y en autobús con trayecto"),
                  tr("Con sí, al coger un taxi o un autobús se oye el viaje durante un rato: el motor, la calzada y la radio. Dura entre doce segundos y un minuto según la distancia, y con Intro llegas ya. Con no, llegas al momento.")),
            si_no("vuelo_real", tr("Vuelo real: altura, y travesías de verdad entre localidades"),
                  tr("Con sí, un helicóptero o una avioneta despegan, tienen altura, que se sube con la D y se baja con la A, y aterrizan con la F; y al salir volando de una localidad, o con Intro en un helipuerto o un aeropuerto, "
                  "se hace una travesía de verdad hasta otra, con rumbo, altitud, viento, torre y aproximación. Hay piloto automático y se puede acelerar. Con no, es como antes: se vuela siempre a la misma altura y "
                  "se cambia de localidad de un salto desde un helipuerto. La explicación entera está en cualquier helipuerto o aeropuerto, en Cómo funciona volar.")),
            si_no("vuelo_asistido", tr("Aterrizaje asistido en las travesías"),
                  tr("Con sí, al acercarte al campo de destino el aparato baja y se encara solo, aunque pilotes a mano. Con no, lo haces tú: bajas a la altitud que dice la torre y mantienes en el centro los chasquidos de alineación; "
                  "si entras alto o torcido, la torre te manda dar otra vuelta, y a la segunda te guía ella. Se cambia también durante el vuelo, en el menú de vuelo."), depende="vuelo_real"),
            si_no("vuelo_combustible", tr("Las aeronaves gastan combustible"),
                  tr("Con el vuelo real. Con sí, cada aparato tiene su depósito; el juego avisa en la reserva, y si se acaba, el motor se para y planeas. Se reposta aterrizado en un helipuerto, un aeropuerto o un aeródromo, con Intro, "
                  "en Repostar; en tu hangar; o desde el móvil, en Mis vehículos, donde te lo traen. Las gasolineras no sirven para lo que vuela. "
                  "Con no, el depósito no se gasta nunca, y sigues pilotando igual: despegue, altura, aterrizaje y travesías. Lo único que quita el pilotaje es el vuelo real."), depende="vuelo_real"),
            *torre.opciones(lista_p),      # la H en las aeronaves: la radio con la torre de control
            *vehiculos_mas.opciones(si_no),      # marchas, carga, firme, suciedad, localizador, maletero y ancla (1.8.6, issue 143)
            *carretera.opciones(si_no, lista_p, D), *piloto_vehiculos.opciones(si_no), *parque_rampas.opciones(si_no), *palmares.opciones(si_no, D),      # issues 156 y 158
            *vehiculos_electricos.opciones(si_no),      # los eléctricos por la calle, su carga en casa y la puerta del autobús (issue 169)
        ], tr("Cómo caminas y cómo conduces.")),
        seccion(tr("Orientación y avisos"), [
            *novatos.opciones(lista_p, si_no),      # preguntar antes de robar y pregúntale al juego (1.8.5, foro 1023)
            *avisos_juego.opciones(lista_p, si_no),      # a tiro, el sonido antes que la voz, el parte de la noche y los retos (1.8.5)
            lista("direcciones", tr("Formato de las direcciones"), tr("Cómo se dicen las direcciones del radar y del GPS.")),
            si_no("gps_voz", tr("Indicaciones habladas del GPS"),
                  tr("Con sí, mientras sigues un destino marcado en el GPS, el juego te dice cuándo y hacia dónde girar. Con no, no dice nada por el camino y solo te guía la baliza, si la tienes activada.")),
            si_no("baliza", tr("Baliza sonora del GPS"), tr("Un toque que suena desde la dirección que tienes que seguir. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza"] and app.mez.sonar("baliza", cat="interfaz", vol=0.8)),
            si_no("baliza_frente", tr("La baliza del GPS se afina al quedar de frente"),
                  tr("Con sí, que es lo de serie, cuando el punto al que te lleva la baliza queda delante de ti, justo después del toque de la baliza suena un segundo tono, limpio y agudo: "
                     "basta con girar hasta oírlo y seguir recto. Delante es hacia donde caminas o te has girado a pie, y hacia donde va el morro al volante. "
                     "El ángulo que cuenta como de frente está en el editor de mods. Con no, la baliza suena como siempre. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_frente"] and app.mez.sonar("baliza_frente", cat="interfaz", vol=0.7), depende="baliza"),
            lista_p("cuatro_lados", tr("Lo que tienes a los cuatro lados, con Mayúsculas K"),
                    {"uno_a_uno": tr("uno a uno, cada uno desde su lado"), "de_golpe": tr("todo en una frase, más deprisa")},
                    tr("Mayúsculas K, o en el mando el menú de acciones, dice lo más importante que tienes delante, a la derecha, detrás y a la izquierda, con su distancia: "
                       "un enemigo antes que un portal, tu destino, tu vehículo, los tuyos, un objeto, un lugar o tu marcador. Delante es hacia donde caminas o conduces. "
                       "Con uno a uno, que es lo de serie, cada lado se dice por separado y suena un toque desde ese lado; con todo en una frase, se dice de corrido y los toques van seguidos. "
                       "No es el escáner de W, A, S y D, que mira la calle en una dirección, ni el Tabulador, que es una lista. Lo que pesa cada cosa está en el editor de mods.")),
            lista_p("exploracion", tr("Cuánto has explorado de cada barrio"),
                    {"premio": tr("contarlo, con premio al recorrer un barrio entero"), "premio_toque": tr("con premio, y un toque suave en cada calle nueva"),
                     "contar": tr("solo contarlo, sin premio"), "no": tr("no")},
                    tr("El juego recuerda los tramos de calle que pisas, a pie o al volante. En el móvil, en Exploración, se oye el porcentaje de cada barrio y el tramo sin visitar más cercano, "
                       "que se marca en el GPS con Intro. Con premio, que es lo de serie, al recorrer entero un barrio suena una fanfarria y te llevas un dinero; hay también dos logros. "
                       "Con un toque suave, además suena un toque cada vez que pisas una calle nueva. Con solo contarlo, no hay premio. Con no, no se cuenta nada. "
                       "En un servidor en línea se cuenta, pero no hay premio en dinero.")),
            lista_p("protector_bordes", tr("Protector de bordes: el muelle, la orilla, la vía y el andén"),
                    {"impedir": tr("avisar e impedir caer"), "avisar": tr("solo avisar"), "no": tr("no")},
                    tr("A pie, al acercarte al borde del muelle o a la orilla, donde empieza el agua, suena un aviso desde el borde, el mando vibra y se dice a cuántos metros está. "
                       "También al acercarte a la vía del tren, al borde del andén y a la vía del tranvía cuando viene uno. Con avisar e impedir, que es lo de serie, no te deja caer al agua "
                       "ni meterte en la vía con el tren o el tranvía encima: si de verdad quieres, empuja hacia allí varias veces seguidas, soltando y volviendo a pulsar la flecha. "
                       "Con solo avisar, avisa, pero si sigues andando te caes. Con no, no avisa y te puedes caer. Caer al agua te deja en el mar, nadando, cerca del muelle: nada hasta él para salir. "
                       "Caminando solo, con la U, el personaje ya espera por su cuenta. Las distancias y las veces, en el editor de mods.")),
            lista_p("botin_suena", tr("El botín suena desde el suelo"),
                    {"todo": tr("todo, cada cosa con su sonido"), "dinero": tr("solo el dinero y los objetos de valor"), "armas": tr("solo las armas y la munición"), "no": tr("no suena")},
                    tr("Lo que sueltan los enemigos al caer suena en bucle desde donde está, con un sonido para cada tipo: el dinero y los objetos de valor, las armas y la munición. "
                       "Con todo, que es lo de serie, suena todo; con solo el dinero o solo las armas, lo demás calla; con no suena, el botín no suena, aunque sigue en el radar. "
                       "Se recoge al pasar por encima o con Intro, según la opción de recoger al pasar. Al cambiarlo se oye una muestra."),
                    muestra=lambda: cfg["botin_suena"] != "no" and app.mez.sonar({"armas": "loc_botin_arma"}.get(cfg["botin_suena"], "loc_botin_dinero"), cat="interfaz", vol=0.6)),
            si_no("balizas_varias", tr("Varias balizas a la vez"),
                  tr("El GPS tiene un solo destino, a propósito, y así sigue. Con sí, además suenan otras balizas, cada una con su timbre: tu casa de esta localidad, el marcador que elijas "
                     "como baliza en Marcadores personales y quien va contigo, que es tu acompañante, los de tu banda o un amigo en línea. Cada una se quita aparte justo debajo. "
                     "Suenan más despacio que la del GPS y callan cuando estás encima. Con no, que es lo de serie, solo suena la del GPS. Al activarla se oyen sus timbres."),
                  al_cambiar=lambda: cfg["balizas_varias"] and [app.mez.sonar(s, cat="interfaz", vol=0.6) for s in ("baliza_casa", "baliza_marcador", "baliza_companero")]),
            si_no("baliza_casa", tr("Baliza de tu casa"), tr("Con varias balizas, suena tu casa de esta localidad, la más cercana si tienes varias. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_casa"] and app.mez.sonar("baliza_casa", cat="interfaz", vol=0.6), depende="balizas_varias"),
            si_no("baliza_marcador", tr("Baliza de tu marcador elegido"),
                  tr("Con varias balizas, suena el marcador que elijas como baliza en el móvil, Marcadores personales, si está en esta localidad. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_marcador"] and app.mez.sonar("baliza_marcador", cat="interfaz", vol=0.6), depende="balizas_varias"),
            si_no("baliza_companero", tr("Baliza de quien va contigo"),
                  tr("Con varias balizas, suena quien va contigo: tu acompañante de la vida social, los de tu banda (primero los que te esperan) o, si no, un amigo en línea. "
                     "Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_companero"] and app.mez.sonar("baliza_companero", cat="interfaz", vol=0.6), depende="balizas_varias"),
            lista_p("agenda_avisos", tr("Recordatorios de la agenda"),
                    {"normal": tr("un rato antes y a la hora"), "pronto": tr("con más antelación y a la hora"), "solo_tuyos": tr("solo tus recordatorios"), "nada": tr("ninguno")},
                    tr("La agenda está en el móvil y junta lo que tiene día y hora: tus recordatorios y lo que pone el juego, como quedadas, misas, partidos, funciones, juicios, libros que devolver o cobros. "
                       "Con un rato antes y a la hora, avisa con su sonido media hora antes y al llegar la hora; con más antelación, hora y media antes. Lo que solo tiene día se avisa por la mañana. "
                       "Solo tus recordatorios calla lo del juego, y ninguno no avisa de nada: la agenda sigue en el móvil. Cámbialo con las flechas izquierda y derecha."),
                    muestra=lambda: cfg["agenda_avisos"] != "nada" and app.mez.sonar("agenda_aviso", cat="interfaz")),
            si_no("agenda_al_cargar", tr("Decir lo pendiente al cargar la partida"),
                  tr("Con sí, al cargar una partida, después de dónde estás, la hora y el objetivo, se dice cuántas cosas te quedan hoy en la agenda y cuál es la primera.")),
            si_no("anunciar_lugares", tr("Anunciar los lugares al llegar a su puerta"),
                  tr("Con sí, al llegar a la puerta de un lugar se dice cuál es y, si allí empieza una misión, que puedes empezarla con Intro. Con no, no se dice nada al llegar.")),
            si_no("anunciar_cruces", tr("Anunciar los cruces"),
                  tr("Con sí, a pie suena un toque al llegar a un cruce y se dice dónde estás; al volante se avisa del cruce que viene y de con qué calle es. Con no, los cruces no se anuncian.")),
            piloto_vehiculos.opcion_avisos(lista_p, depende="piloto_gps"),      # callar cruces, calles y barrios con el piloto (foro)
            si_no("anunciar_barrios", tr("Anunciar los cambios de barrio"),
                  tr("Con sí, cada vez que pasas a otro barrio se dice su nombre. Con no, no se dice, y la tecla N te dice dónde estás cuando quieras.")),
            si_no("describir_zonas", tr("Describir cada barrio la primera vez que entras"),
                  tr("La primera vez que pisas un barrio, además de su nombre, el juego dice cómo es. Las demás veces solo dice el nombre. La tecla N lo repite cuando quieras."), depende="anunciar_barrios"),
            si_no("anunciar_superficie", tr("Anunciar los cambios de suelo"), tr("Dice acera, calzada, césped o arena cada vez que cambia el suelo que pisas.")),
            si_no("localizador", tr("Sonido propio de cada lugar cercano"), tr("Cada tipo de lugar suena de una manera cuando pasas cerca. Al activarlo se oye una muestra, la de un bar. En el menú principal, Aprender los sonidos los tiene todos."),
                  al_cambiar=lambda: cfg["localizador"] and app.mez.sonar("lugar_bar", cat="interfaz", vol=0.8)),
            si_no("semaforos", tr("Semáforos acústicos en los cruces"), tr("A pie, en los cruces con semáforo se oye si puedes cruzar. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["semaforos"] and app.mez.sonar("semaforo_pio", cat="interfaz", vol=0.8)),
            si_no("semaforos_coche", tr("Semáforos al conducir"),
                  tr("Con sí, cuando conduces tú, sin el piloto del GPS, se dice si el semáforo del próximo cruce está en rojo o en verde, con un sonido para cada uno, "
                     "y si cambia mientras te acercas o esperas. Vale en conducción asistida y en la libre, yendo recto por una calle. Al activarlo se oye una muestra, la del rojo."),
                  al_cambiar=lambda: cfg["semaforos_coche"] and app.mez.sonar("semaforo_rojo", cat="interfaz", vol=0.8)),
            lista("orden_lugares", tr("Orden de la lista de lugares"),
                  tr("Cómo se ordenan los lugares en la lista del móvil, la L: en orden alfabético, que es como viene, o de más cerca a más lejos, para encontrar enseguida "
                     "la gasolinera, el taller o el hospital más próximos. Dentro de la lista, el Tabulador, o el botón Vista, Crear o Share del mando, cambia de uno a otro.")),
            si_no("cuenta_lugares", tr("Decir cuántos lugares hay en cada grupo de la lista de lugares"),
                  tr("Con sí, en la lista de lugares, la L, cada grupo dice detrás cuántos lugares tiene: Tiendas y comida, 12. Con no, que es como viene, solo su nombre.")),
            lista("dia_semana", tr("Cómo se dicen los días"),
                  tr("Con la T y en los avisos del día. Con su nombre y su número, que es como viene; solo con el número, como antes; o solo con el nombre. "
                  "La partida empieza en lunes, y los locales que cierran algún día, con los horarios activados, cierran según el día de la semana.")),
        ], tr("GPS, baliza, anuncios y sonidos de orientación.")),
        seccion(tr("Combate y dificultad"), [
            lista("dificultad", tr("Dificultad"), tr("Cambia el daño que recibes.")),
            lista("punteria", tr("Ayuda de puntería"),
                  tr("Completa: al disparar se apunta sola al enemigo más cercano que esté a tu alcance. Manual: tienes que estar encarado hacia el enemigo para darle. "
                     "A mano, para quien quiera reto: sin fijado; con un arma de fuego en la mano y a pie, la A y la D, o la palanca derecha a los lados, giran la mira poco a poco, "
                     "y un clic suena más deprisa y más agudo cuanto más cerca está la mira del enemigo; en el blanco suena un doble toque, y entonces disparas. "
                     "Si no hay nadie delante de la mira, la bala se pierde. Mientras apuntas a mano, la A y la D no hacen de escáner. Al caminar, la mira vuelve hacia donde caminas. "
                     "Al volante sigue el fijado con la Q. Lo de serie es completa.")),
            lista_p("avisos_amenaza", tr("Aviso del golpe que viene y de que te apuntan"),
                    {"todo": tr("los golpes y quien te apunta"), "todo_voz": tr("los golpes y quien te apunta, diciendo desde dónde"), "golpes": tr("solo los golpes"), "no": tr("no")},
                    tr("Justo antes de que un enemigo te dé un golpe cuerpo a cuerpo suena un silbido desde donde está y el mando vibra: agáchate en ese momento, con la X o el botón de agacharte, "
                       "y lo esquivas. Cuando un enemigo te encañona, antes de disparar, suena un aviso desde donde está el tirador. Con los golpes y quien te apunta, que es lo de serie, suenan los dos; "
                       "diciendo desde dónde, además se dice hacia dónde está quien te apunta, como mucho cada pocos segundos; con solo los golpes, solo el silbido; con no, nada y no se puede esquivar. "
                       "Los segundos, en el editor de mods. Al cambiarlo se oye una muestra."),
                    muestra=lambda: cfg["avisos_amenaza"] != "no" and app.mez.sonar("tono_golpe", cat="interfaz", vol=0.7)),
            si_no("invulnerable", tr("Asistencia: no recibir daño"), tr("Para explorar sin preocuparte de nada.")),
            si_no("sin_policia", tr("Asistencia: sin policía"), tr("Los delitos no cuentan y nadie te persigue.")),
            si_no("aviso_acierto", tr("Aviso al dar en el blanco"), tr("Cada vez que aciertas a un enemigo o a un vehículo suena un toque agudo y el mando da un golpe corto. Al fijar un objetivo con la Q, el mando también avisa."),
                  al_cambiar=lambda: cfg["aviso_acierto"] and app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=2.0)),
            si_no("acierto_segun_vida", tr("El acierto suena según la vida que le queda"),
                  tr("Con el aviso al dar en el blanco puesto, el toque suena más agudo cuanto menos vida le queda a quien le das: grave si está entero y muy agudo si está a punto de caer. Al activarlo se oyen los dos extremos."),
                  al_cambiar=lambda: cfg["acierto_segun_vida"] and (app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=1.5), app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=3.2))),
            lista_p("fijado_estado", tr("Decir cómo va el enemigo fijado"),
                    {"normal": tr("al fijarlo y cada vez que cambia"), "poco": tr("solo al fijarlo"), "nada": tr("solo con la tecla Inicio")},
                    tr("Si está entero, tocado, malherido, a punto de caer o huyendo. Al fijarlo con la Q se dice; con la opción de serie, también cada vez que cambia. "
                       "La tecla Inicio lo dice siempre, con los metros a los que está. Cámbialo con las flechas izquierda y derecha.")),
            si_no("disparo_alterno", tr("Disparo automático con una pulsación"),
                  tr("Con un arma automática, una pulsación de Espacio, o de Control al volante, empieza a disparar en ráfaga sin mantenerla, y otra pulsación para. "
                     "También para al cambiar de arma, al subir o bajar del vehículo y al quedarte sin munición. Con no, se mantiene pulsada, como siempre.")),
            si_no("fuego_amigo", tr("Fuego amigo: puedes herir a tu perro, a tus guardaespaldas y a tu banda"),
                  tr("Con sí, que es lo realista, tus balas y tus explosivos les hacen daño: el perro te coge miedo hasta que hagáis las paces, y tu gente aguanta dos avisos antes de volverse contra ti. "
                  "Con no, no se les puede apuntar ni herir, ni por accidente.")),
            *banda_heridos.opciones(lista_p, si_no),     # los tuyos también reciben en los tiroteos (1.8.5, foro 1047)
            lista_p("aliados_policia", tr("Tus aliados y la policía"),
                    {"defensa": tr("solo se defienden si la policía os dispara"), "nunca": tr("nunca disparan a la policía si no se lo ordenas"),
                     "siempre": tr("disparan a la policía como a cualquier enemigo, como antes")},
                    tr("Cámbialo con las flechas. Qué hacen tu banda y tus guardaespaldas cuando te busca la policía. Con «solo se defienden», que es lo de serie, no disparan a los agentes "
                       "salvo que la policía os esté disparando, y la búsqueda que te cae es solo una parte. Con «nunca», no lo hacen por su cuenta. Con «siempre», disparan a cualquier "
                       "agente que te busque y la búsqueda te cae entera. En cualquier caso, si en el vehículo les ordenas con Mayúsculas J que disparen también a la policía, lo hacen, "
                       "y te cuenta como si lo hicieras tú. Cada vez que disparan a un agente, el juego lo dice.")),
            lista("escolta_misiones", tr("Las misiones se ajustan a tu escolta"),
                  tr("Con toda tu banda y dos guardaespaldas, las misiones se hacían solas. Con esta opción, cuando llegas a una misión con gente a tu lado, te esperan algunos enemigos más, "
                  "que aguantan más y apuntan mejor, según cuántos lleves. El primero de los tuyos no cuenta, y hay un tope para que ninguna misión se vuelva imposible. "
                  "Moderado, que es lo de serie: como mucho la mitad más de enemigos. Fuerte: como mucho el doble. No: te esperan siempre los mismos. "
                  "No cuenta en los tutoriales ni en un servidor en línea. El juego te avisa cuando la oposición sube por tu escolta.")),
            si_no("ayuda_persecucion", tr("Ayuda en las persecuciones"),
                  tr("Para las misiones en las que hay que perseguir un vehículo o seguir a alguien a pie. Con sí, que es lo de serie, el juego te dice más a menudo por dónde va, "
                  "con la calle y hacia dónde tira, y te canta cada giro; quien huye afloja antes si te quedas atrás, tienes algo más de tiempo cuando hay un límite, "
                  "y a pie se tarda un poco más en perder de vista a quien sigues. Es una ayuda suave: la persecución sigue habiendo que hacerla. "
                  "Con no, todo va como siempre: menos avisos y sin esas ventajas. No cuenta en un servidor en línea.")),
            lista_p("mision_fallida_margen", tr("Al fallar una misión, el Espacio espera un momento"),
                    {"no": tr("no, elige al momento, como antes"), "corto": tr("un momento corto"), "normal": tr("un momento"), "largo": tr("un momento largo")},
                    tr("Si fallas una misión en pleno tiroteo, el menú de la misión fallida sale mientras sigues pulsando Espacio para disparar. Con esta opción, el Espacio no elige nada "
                       "durante un momento después de abrirse ese menú, para que no elijas sin querer; Intro y las flechas funcionan siempre. Con un momento, que es lo de serie, "
                       "son {n} segundos; con un momento corto, {c}; con uno largo, {l}; con no, el Espacio elige al momento, como antes. "
                       "Además, saltarte una misión siempre pide confirmarlo y nunca es la primera opción. Las cifras se cambian en el editor de mods.").format(
                        **accesibilidad.margenes_txt())),
            *mision_al_entrar.opciones(lista_p),      # preguntar si haces la misión o solo entras (1.8.4, foro)
            *accesibilidad.opciones(app, Opcion),     # la velocidad del juego, el tiempo de más y los reflejos (1.8.3)
            si_no("guardias_robo", tr("Los guardias reaccionan al robo"),
                  tr("Para las misiones de sigilo en las que llegas sin que te oigan hasta algo que vigilan y lo coges. Con no, que es lo de serie, al cogerlo el paso queda hecho "
                  "y los vigilantes siguen con su ronda, como siempre: estas misiones están pensadas para no pelear, y la historia de algunas lo cuenta así. "
                  "Con sí, al cogerlo suena la alarma y los vigilantes que quedan van a por ti, armados: el paso no se da por hecho hasta que les das esquinazo, "
                  "alejándote de todos, o no queda ninguno en pie. Tabulador te dice cuántos te persiguen y a qué distancia.")),
            si_no("mod_enemigos", tr("Modificador: enemigos más duros"), tr("Los enemigos de las misiones aguantan la mitad más. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa.")),
            si_no("mod_policia", tr("Modificador: policía más severa"), tr("Cada delito cuenta la mitad más, así que la búsqueda sube antes. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa."), depende=CON_POLICIA),
            si_no("mod_dinero", tr("Modificador: misiones peor pagadas"), tr("Las misiones pagan la mitad. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa.")),
            si_no("vida_realista", tr("Vida realista: hambre, sed, sueño e higiene"), tr("Hay que comer, beber, dormir y lavarse. Con hambre, con sed o con sueño vas más despacio y apuntas peor, y si los ignoras pierdes salud. "
                  "Se bebe en bares, tiendas y en tu cocina; la ducha, en tu casa o en un hotel. Ir sucio baja el ánimo. La tecla V te dice cómo estás, y Mayúsculas V, solo eso. "
                  "Además de comer fuera o pedir a domicilio, puedes hacer la compra en las tiendas de comida, guardarla en la cocina de tu casa y cocinar: es lo que más alimenta y lo más barato.")),
            lista_p("ritmo_necesidades", tr("Ritmo del hambre, la sed y el sueño"),
                    {"suave": tr("suave"), "muy_suave": tr("muy suave"), "realista": tr("realista, al reloj del juego")},
                    tr("Lo deprisa que suben el hambre, la sed, el sueño, la suciedad y las ganas de ir al baño. Con suave, que es lo de serie, más despacio, y con un día "
                       "del juego más corto de lo normal no suben más deprisa en tiempo real: realista, pero sin agobiar. Con muy suave, más despacio todavía. Con "
                       "realista, al ritmo del reloj del juego, como antes: con un día corto, se nota mucho. Dormir repara igual con cualquiera: siete horas."),
                    depende=D("vida_realista")),
            *bano.opciones(lista_p, D),      # ir al baño (1.8.5, issue 114)
            *cafeina.opciones(lista_p, D),      # el café y las bebidas energéticas contra el sueño (1.8.4, foro)
            *caos.opciones(lista_p, si_no, D),      # atacar a la gente y destrozar vehículos, con consecuencias (1.8.4, issue 92)
            *desarme.opciones(lista_p, D),      # desarmar con los puños (1.8.5, foro 976)
            *noqueo.opciones(lista_p, si_no, D),      # noquear con los puños y reducir a quien te ataca
            *combate_mas.opciones(si_no),      # rehenes y remates (1.8.6, issue 143)
            *heridas.opciones(si_no, lista_p),      # dónde te dan, hemorragias, munición, rebotes, supresión... (1.8.6, issue 143)
        ], tr("Dificultad, puntería y asistencias.")),
        seccion(tr("La calle: gente, policía y bandas"), [
            si_no("sucesos", tr("Sucesos callejeros al azar"), tr("Atracos, pandilleros y maletines perdidos que aparecen de vez en cuando por la calle.")),
            *robo_casas.opciones(si_no),                 # robar en casas con sigilo y de oído (issue 143)
            *bajos_fondos.opciones(si_no),               # cara nueva, condena por otro, recursos, cárcel e infiltrados (issue 143)
            *contrabando_pesado.opciones(si_no, lista_p, D),      # la mercancía escondida en los tráileres, los retenes, el avión y las trastiendas
            *tratos_hampa.opciones(lista_p, si_no),      # el infiltrado en la comisaría, el abogado de la banda, el casino y los golpes a la policía
            serie.contiene(dep.marcar(Opcion(tr("Qué sucesos callejeros salen"), lambda: menu_sucesos(app),
                              ayuda=tr("Cada suceso, del juego y de tus mods, con sí o no: por ejemplo, los maletines sí y los atracos no. Algunas localidades solo admiten unos cuantos.")),
                       None, tr("Qué sucesos callejeros salen"), "sucesos"), ("sucesos_apagados",)),
            *sucesos_entorno.opciones(si_no, lista_p, D),      # cada suceso en su sitio, y los del campo y el mar (foro 1293)
            *defensa.opciones(lista_p, D),      # de noche, armas pesadas (1.8.5, foro 976)
            tragaperras.opcion(None, lista_p=lista_p),      # cada sitio con sus máquinas (1.8.6, issue 135)
            si_no("defensa_propia", tr("Defensa propia: defenderte de quien te ataca primero no es delito"),
                  tr("Con sí, si un atracador, un pandillero o cualquiera te ataca sin que tú le hayas tocado antes, dispararle o tumbarle no cuenta como delito, ni tampoco parar a los de un suceso callejero. "
                  "Además, si hay agentes cerca o llega una patrulla, van también a por él y no solo a por ti. No vale para los enemigos de las misiones ni para quien has atacado tú primero, "
                  "y los explosivos siguen siendo delito. Con no, todo es como antes: cualquier disparo y cualquier baja cuentan.")),
            si_no("frases_reacciones", tr("Decir cuándo la gente huye o se aparta"),
                  tr("Los gritos y las quejas de la gente, con voz de hombre o de mujer, se oyen siempre. Con sí, además el juego dice con palabras quién sale corriendo o se aparta y hacia dónde, "
                  "como mucho una vez cada pocos segundos; si son varios, lo dice de una vez. Con no, solo se oyen.")),
            lista("charla_peatones", tr("Gente que habla al pasar"),
                  tr("Al pasar a pie o despacio junto a dos personas, a veces se oye lo que van diciendo: una frase suelta y, a veces, la respuesta. Nunca en mitad de una persecución, de una pelea o de una escena. "
                  "Elige cuánto: nunca, pocas veces, que es una cada dos o tres minutos como mucho, de vez en cuando, o a menudo.")),
            si_no("gente_actua", tr("La gente con la que hablas también actúa"),
                  tr("Con sí, después de hablar contigo una persona puede hacer algo por su cuenta, según su carácter y la confianza que te tenga: acompañarte un rato si le has caído bien, "
                  "darte un puñetazo si insistes después de haberla ofendido, o denunciarte si la insultas. Lo decide el juego, sin inteligencia artificial. "
                  "Con no, la gente solo habla, como antes. Pedir un favor y proponer a alguien que se una a tu banda están siempre en la conversación, porque eso lo eliges tú.")),
            si_no("soltar_municion", tr("Los enemigos caídos sueltan munición"),
                  tr("Con sí, un enemigo que llevaba un arma de fuego igual que una de las tuyas deja a veces en el suelo munición de esa arma. Se recoge sola al pasar a pie por encima, como el dinero, "
                  "y se oye un cargador. Con no, solo sueltan dinero, como antes.")),
            si_no("recoger_al_pasar", tr("Recoger al pasar por encima lo que hay en el suelo"),
                  tr("Con sí, que es como viene, el dinero, la munición, las armas y los objetos de valor que sueltan los enemigos se recogen solos al pasar a pie por encima. "
                  "Con no, se recogen con Intro al lado, y nada se te mete en la mochila sin querer. Lo que suelta alguien que te ha atacado cuenta como robado: "
                  "en la casa de empeños dan menos por ello, y si te detienen, te lo quitan; al recogerlo, el juego lo dice.")),
            si_no("soltar_armas", tr("Dificultad: los enemigos caídos sueltan a veces su arma"),
                  tr("Con sí, un enemigo caído deja a veces en el suelo el arma que llevaba, si tú no la tienes: te la quedas al pasar por encima. Hace el juego más fácil y la armería menos necesaria, "
                  "por eso viene apagada. En un servidor en línea no cuenta.")),
            si_no("atropellos_realistas", tr("Atropellos realistas: según la masa y la velocidad del vehículo"),
                  tr("Con sí, que es lo de serie, cuenta qué te arrolla y a qué velocidad. Un tren, un tranvía, un camión o un autobús lanzados te matan casi siempre; un coche rápido puede matarte; "
                  "una moto o una bicicleta te dejan malherido. Puedes quedarte con una pierna rota, que te hace cojear y no te deja correr, un brazo roto, que te hace apuntar peor, "
                  "costillas rotas o una herida que sangra hasta que la taponas con un botiquín. Todo se cura solo con los días, o en un hospital pagando. La tecla V dice lo que tienes. "
                  "Con no, un atropello solo quita algo de salud, como antes. Los números, las clases de vehículo y las lesiones están en los datos y en el editor de mods.")),
            *vehiculos_calle.opciones(si_no),                     # el atropello con escena (PR 226)
            si_no("coches_obstaculo", tr("A pie, los vehículos parados no se atraviesan"),
                  tr("Con sí, que es lo de serie, un coche aparcado o parado es un obstáculo, como una pared: si andas contra él suena el golpe contra la chapa y no pasas; rodéalo. "
                  "Antes de llegar suena un aviso corto desde el coche, y el escáner, con W, A, S y D, también lo avisa. Los que circulan te atropellan, como siempre. Caminando solo, con la U, el personaje los rodea por su cuenta. "
                  "Con no, se pasa a través de los coches, como antes.")),
            si_no("bomberos_acuden", tr("Bomberos que acuden a los incendios"),
                  tr("Con sí, que es lo de serie, cuando un vehículo revienta sus restos se quedan ardiendo un rato, y un local que arde también: se oye el fuego y quema si te acercas. "
                  "Al poco llega un camión de bomberos con su sirena, apaga el fuego con la manguera y se va. Si conduces un camión de bomberos, la X abre la manguera, "
                  "y puedes apagarlo tú, o salvar un coche en llamas antes de que explote. Con no, los restos desaparecen como antes. Solo jugando en solitario.")),
            si_no("bomberos_manguera", tr("De bombero, el fuego lo apagas tú con la manguera"),
                  tr("Con sí, que es lo de serie, en el trabajo de bombero el fuego al que acudes no se apaga solo al llegar: sigue hasta que abres la manguera con la X y lo apagas. "
                  "Y si vas al volante de un camión de bomberos, los fuegos de la calle son tuyos: te llega el aviso, no se apagan solos y el camión de la calle no sale. "
                  "Con no, como antes: basta con pararte junto al incendio unos segundos. Solo jugando en solitario.")),
            si_no("ambulancias", tr("Ambulancias que acuden cuando hay heridos"),
                  tr("Con sí, un rato después de un tiroteo o de un atropello llega una ambulancia con la sirena, se arrima a la acera, los sanitarios atienden y se va. Es ambiente: no te persigue, no te atropella y no cambia nada. "
                  "Solo jugando en solitario.")),
            si_no("patrullas_calle", tr("Patrullas de policía circulando por la calle"),
                  tr("Con sí, algún coche patrulla hace su ronda por las calles aunque nadie te busque, como en los servidores en línea. Ven los delitos que cometas cerca, y con las normas de tráfico activadas "
                  "son quienes ponen las multas. Si te atacan y hay una cerca, acude. Con no, la policía solo aparece cuando te busca. En un servidor con policía común las lleva el servidor."), depende=CON_POLICIA),
            si_no("multas", tr("Multa o soborno cuando te cogen por poco"),
                  tr("Con uno o dos niveles de búsqueda y dinero suficiente, cuando un agente te coge puedes pagar la multa en el acto, intentar sobornarle o dejarte detener. Con no, te detienen siempre, como antes."), depende=CON_POLICIA),
            lista_p("busqueda_laboratorio", tr("Si arde un laboratorio tuyo sin ti"),
                    {"relacionan": tr("te buscan solo si te relacionan con él"), "nunca": tr("nunca te buscan por eso"), "siempre": tr("te buscan siempre, como antes")},
                    tr("Cámbialo con las flechas. Cuando uno de los tuyos cocina en un laboratorio y se le quema estando tú en otra parte, el juego cuenta lo que ha pasado y que la policía investiga. "
                       "Con «si te relacionan», que es lo de serie, la búsqueda solo te cae a veces, más si el cocinero no te es leal. Con «nunca», no te cae. Con «siempre», te cae siempre, como antes. "
                       "Si estás allí mismo, te pueden ver como en cualquier delito.")),
            si_no("controles_pinchos", tr("Controles de carretera y bandas de pinchos"),
                  tr("Con sí, que es lo de serie, cuando te buscan mucho y vas en un vehículo la policía se adelanta mirando hacia dónde vas: corta la calle por delante con patrullas cruzadas, "
                  "y lo avisa el juego con los metros y el nombre de la calle; el control suena desde donde está. Puedes desviarte antes de llegar o romperlo a toda velocidad, "
                  "pero te hace daño y sube la búsqueda. Otras veces una patrulla tira una banda de pinchos en tu carril: cámbiate de carril o gira; si la pisas, revienta una rueda, "
                  "el coche frena peor y no pasa de media velocidad. Los neumáticos reforzados del taller aguantan mejor. Con no, nada de esto. En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("perros_policia", tr("Perros policía"),
                  tr("Con sí, que es lo de serie, si vas a pie y te buscan mucho, la policía suelta un perro: se le oye ladrar y acercarse. Si te alcanza te muerde, vas más despacio un rato "
                  "y a veces te tira al suelo. Se le despista subiendo a un vehículo, entrando en un edificio, metiéndote en el agua o corriendo lejos hasta que se cansa; "
                  "si llevas pienso, a veces se para a comérselo. Herirle es delito. En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("unidades_especiales", tr("Unidades especiales con el nivel de búsqueda más alto"),
                  tr("Con sí, que es lo de serie, al nivel más alto llegan furgones blindados con agentes muy armados, en el mar te persiguen lanchas de la policía, "
                  "y la policía corta con controles las carreteras que salen de la localidad: para salir hay que romperlos o despistarlos antes. Con no, el nivel más alto es como antes. "
                  "En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("radio_policia", tr("Radio de la policía, con un escáner o en una patrulla robada"),
                  tr("Con sí, que es lo de serie, cuando te buscan oyes la radio de la policía, pero solo si llevas un escáner de frecuencias, que se compra en algunas tiendas y bazares, "
                  "o si vas en un vehículo de la policía robado, un coche patrulla o un furgón de sus unidades: en ese caso no hace falta el escáner. Sin ninguna de las dos cosas no se oye. "
                  "Suena un chasquido de la emisora y el lector dice lo que hablan. Describen tu vehículo y su color o tu ropa, hacia dónde vas y por qué calle, y avisan de los controles, los pinchos, los refuerzos "
                  "y de cuando te pierden. En una localidad sin policía la radio no cuenta ninguna persecución: dice una vez que allí no hay unidades y calla. "
                  "Al cruzar a otra localidad con la policía detrás, si allí te siguen buscando, dice que el último avistamiento fue en la que dejas. "
                  "Funciona también en un servidor en línea, salvo lo que lleva allí el servidor."), depende=CON_POLICIA),
            si_no("policia_jurisdiccion", tr("La búsqueda se pierde donde no hay policía"),
                  tr("Con sí, que es lo de serie, si te buscan en una localidad sin policía, o en el mar sin que te persigan lanchas, al cabo de unos segundos el juego dice que te has ido de su jurisdicción "
                  "y la búsqueda se acaba: allí no hay nadie que te persiga. Así una misión que espera a que despistes a la policía, como el atraco a un banco, siempre termina. "
                  "Con no, la búsqueda se pierde como en cualquier otro sitio, despistando, aunque nadie te persiga. Cada localidad dice en sus datos si tiene policía y cómo es. "
                  "En un servidor con policía común lo lleva el servidor."), depende=CON_POLICIA),
            si_no("helicoptero_policia", tr("Helicóptero de la policía con el nivel de búsqueda más alto"),
                  tr("Con sí, al llegar al nivel 5 acude un helicóptero: se le oye llegar y dar vueltas por encima de ti, y te habla por el altavoz. Mientras te tenga localizado no puedes despistar a la policía. "
                  "Te pierde si te pegas a una fachada unos segundos o entras en un edificio, y no te reconoce si cambias de vehículo sin que te vea. Se le puede derribar con un rifle o un explosivo, "
                  "pero entonces la policía tarda el doble en olvidarte y el helicóptero se paga al ser detenido. Hace el nivel 5 bastante más difícil: por eso viene apagado. "
                  "En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("ventaja_mision", tr("Ventaja al volver a una misión tras ser detenido o caer"),
                  tr("Con sí, que es lo de serie, si te detienen o caes en una misión y al reintentarla vuelves al tramo de despistar a la policía, tienes unos segundos de ventaja antes de que te busquen, "
                  "y el juego te lo dice. Al volver a un punto de control por otro motivo no hay ventaja. Con no, la policía te busca en cuanto empieza ese tramo. Los segundos se cambian en el editor de mods."), depende=CON_POLICIA),
            *policia_golpes.opciones(lista_p, si_no, D, depende=CON_POLICIA), *policia_dureza.opciones(lista_p, CON_POLICIA),      # la policía en los golpes (issue 90) y lo dura que es cuando te dispara
            *contratos.opciones(lista_p, depende=CON_POLICIA),                     # redadas sorpresa en agencias clandestinas
            *calle_ausencia.opciones(lista_p),      # al pasar horas dentro, quien te atacaba se va (1.8.6, foro)
            *suplantacion.opciones(lista_p, si_no, D, depende=CON_POLICIA),      # el disfraz de policía y la placa de un agente muerto (1.8.4, foro)
            si_no("oficio_policia", tr("Modo: poder trabajar de policía"),
                  tr("Con sí, en las comisarías puedes ingresar en la policía y, ya de agente, empezar un turno: te dan un coche patrulla y la emisora te pasa avisos de robos, peleas, "
                  "conductores temerarios y persecuciones. Los resuelves dando el alto, reduciendo, deteniendo o multando, cobras por cada uno y asciendes. De servicio, la fuerza contra los sospechosos no es delito; "
                  "cualquier otro delito te cuesta un apercibimiento o la placa. Con no, que es lo de siempre, nada de esto aparece. Solo jugando en solitario.")),
            si_no("policia_guia", tr("De servicio, guía para parar a un conductor"),
                  tr("Con sí, que es lo de serie, mientras sigues a un conductor temerario el juego te dice a cuántos metros va, cuándo ya le llevas detrás con la sirena, que se está dando cuenta, "
                  "si se te aleja y, cuando para, dónde te espera y cuándo estás a su lado para pulsar Intro; y un pitido sale de su coche, más rápido cuanto más cerca. "
                  "Con no, solo te lo dice la O cuando la pulsas. Con el oficio de policía apagado no hace nada. "
                  "Vale también cuando alguien de un aviso huye a pie: el pitido sale de él mientras le sigues."), depende="oficio_policia"),
            lista_p("policia_tope", tr("De agente, al llegar al tope de apercibimientos"),
                    {"expulsion": tr("expulsión, pierdes la placa"), "suspension": tr("suspensión de empleo y sueldo unos días"),
                     "curso": tr("suspensión más corta y un curso de reciclaje")},
                    tr("Qué pasa cuando, de agente, llegas al tope de apercibimientos por faltas estando de servicio. Con expulsión, lo de antes: te quitan la placa, "
                       "no puedes volver a ingresar en unos días y empiezas desde agente en prácticas. Con suspensión de empleo y sueldo, que es lo de serie, no puedes entrar de servicio "
                       "los días que elijas debajo; luego vuelves con tu rango y tu historial, y sin apercibimientos. Con suspensión más corta y un curso, la suspensión dura la mitad, "
                       "pero para volver tienes que hacer un curso de reciclaje de unas horas en cualquier comisaría. Un delito muy grave de servicio te quita la placa sin más, según «De agente, el rigor de asuntos internos». "
                       "Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_suspension_dias", tr("Días de suspensión"),
                    {1: tr("1 día"), 2: tr("2 días"), 3: tr("3 días"), 5: tr("5 días"), 7: tr("7 días"), 14: tr("14 días")},
                    tr("Cuántos días dura la suspensión de empleo y sueldo al llegar al tope de apercibimientos: 1, 2, 3, 5, 7 o 14. De serie, 3. Con el curso de reciclaje, "
                       "la mitad, redondeando hacia arriba. Solo se ve si al llegar al tope no te expulsan."),
                    depende=D("policia_tope", "oficio_policia", cuando=lambda c: c["oficio_policia"] and c["policia_tope"] != "expulsion")),
            lista_p("policia_caducan", tr("De agente, los apercibimientos caducan"),
                    {"nunca": tr("nunca, se quedan para siempre"), "lento": tr("despacio"), "normal": tr("normal"), "rapido": tr("deprisa")},
                    tr("Si los apercibimientos se borran con el tiempo. Con nunca, lo de antes: se acumulan hasta el tope. Con despacio, se borra uno cada {sl} avisos resueltos sin faltas "
                       "o cada {dl} días sin ninguna falta; con normal, que es lo de serie, cada {sn} avisos o cada {dn} días; con deprisa, cada {sr} avisos o cada {dr} días. "
                       "Lo que pase antes. Las cifras se cambian en el editor de mods.").format(
                        sl=POL.entero("caduca_servicios_lento"), dl=POL.entero("caduca_dias_lento"), sn=POL.entero("caduca_servicios_normal"),
                        dn=POL.entero("caduca_dias_normal"), sr=POL.entero("caduca_servicios_rapido"), dr=POL.entero("caduca_dias_rapido")), depende="oficio_policia"),
            lista_p("policia_rigor", tr("De agente, el rigor de asuntos internos"),
                    {"normal": tr("normal"), "estricto": tr("estricto"), "tolerante": tr("tolerante")},
                    tr("Cómo se toma asuntos internos lo que haces estando de servicio. Defenderte de quien te ataca, aunque no sea del aviso, y parar a los sospechosos nunca es falta. "
                       "Con normal, que es lo de serie, un mismo lance cuenta como una sola falta, aunque dispares varias veces; solo te quitan la placa sin más por algo muy grave, "
                       "como matar a alguien de la calle o agredir a otro agente. Con estricto, como antes: cada falta cuenta aparte y cualquier delito serio te quita la placa. "
                       "Con tolerante, nada te quita la placa de golpe, todo se queda en apercibimientos, y de los excesos en un aviso solo cuenta abatir a quien se había rendido o no se resistía; "
                       "parar a golpes a un conductor que no huía o detenerle cuando paró te lo dicen, pero no te lo apuntan. "
                       "Al cerrar un aviso con un exceso, el juego te dice siempre qué hiciste de más. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("avisos_suben", tr("De agente, los avisos suben de dificultad y de paga"),
                    {"normal": tr("sí, poco a poco"), "suave": tr("sí, pero más despacio"), "no": tr("no, todos iguales")},
                    tr("Cada pocos avisos resueltos sube tu nivel: los avisos pagan más, dan menos tiempo para llegar y, en los robos, hay más atracadores. Al subir, la emisora te lo dice. "
                       "Con sí, poco a poco, que es lo de serie, como está en los datos; con más despacio, la mitad de rápido; con no, todos los avisos son iguales, como antes. "
                       "Las cifras se cambian en el editor de mods."), depende="oficio_policia"),
            *agente_servicio.opciones(lista_p, si_no),          # refuerzos, traslado de los detenidos y la taquilla
            *policia_pruebas.opciones(lista_p), *patrulla_operacion.opciones(si_no),      # lo de los caídos, como pruebas; la patrulla de las operaciones (foro)
            *policia_equipo.opciones(lista_p, si_no), *patrulla_ordenes.opciones(lista_p, si_no), *academia_policia.opciones(lista_p, si_no),      # el compañero de patrulla y sus órdenes, el rango, la cámara y la academia
            si_no("policia_bandas", tr("De agente, operaciones contra las bandas"),
                  tr("Con sí, que es lo de serie, en cualquier comisaría tienes la unidad contra las bandas: con rango, te infiltras en una banda para sacar información, "
                     "entras en uno de sus puntos en una redada, que la debilita en su territorio, y, sabiendo bastante de ellos, detienes a su cabecilla: la banda queda "
                     "desarticulada unos días, sus barrios están más tranquilos y no va a por ti ni a por los tuyos. Cada operación es una misión, se paga, cuenta para "
                     "ascender y solo hay una al día. En ellas, disparar a los de la banda no es delito. Con no, no hay unidad. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_sobornos", tr("De agente, sobornos y compañeros corruptos"),
                    {"normal": tr("normal"), "pocos": tr("pocos"), "muchos": tr("muchos"), "nunca": tr("nunca")},
                    tr("Con rango, de vez en cuando una banda te ofrece dinero por mirar hacia otro lado: arriba del móvil lo aceptas, y asuntos internos se puede enterar, "
                       "o lo denuncias, y te gratifican. Más arriba en el escalafón puedes descubrir a un compañero corrupto que avisa a una banda antes de tus redadas: "
                       "en la unidad contra las bandas le denuncias, le sigues para reunir pruebas o te callas y cobras tu parte. Con normal, que es lo de serie, pasa de vez en cuando; "
                       "con pocos, menos; con muchos, más; con nunca, no pasa. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_represalias", tr("De agente, represalias contra ti y los tuyos"),
                    {"normal": tr("normal"), "pocas": tr("pocas"), "muchas": tr("muchas"), "nunca": tr("nunca")},
                    tr("Al subir de rango, al golpear a una banda en una operación o al denunciar a quien te soborna, la banda puede devolvértela: te avisan y, al rato, "
                       "una emboscada en la calle; o se llevan tu coche aparcado; o van a por tu pareja o tus hijos, con la amenaza de «Tu familia en peligro», si la tienes "
                       "activada; o el compañero corrupto que sabe que le vigilas te denuncia con pruebas falsas. Una banda desarticulada no puede. "
                       "Con normal, que es lo de serie, a veces; con pocas, menos; con muchas, casi siempre tras un golpe fuerte; con nunca, no hay represalias. Solo jugando en solitario."),
                    depende="oficio_policia"),
            si_no("agente_especial", tr("Agente especial de reserva"),
                  tr("Con sí, que es lo de serie, si eres agente con rango suficiente, o vives honradamente y te llevas bien con la policía, en la comisaría puedes pasar a la reserva "
                     "como agente especial. De vez en cuando te llega al móvil un encargo especial: seguir a alguien, vigilar un sitio, detener a un fugitivo o proteger a un testigo. "
                     "Arriba del móvil lo aceptas o lo rechazas; caduca a las pocas horas. Cada encargo cumplido se paga y te acerca a la placa siguiente, que paga más. "
                     "Con no, no hay reserva. En un servidor en línea no hay.")),
            lista_p("encargos_especiales", tr("Cuántos encargos especiales"),
                    {"normal": tr("normal"), "pocos": tr("pocos"), "muchos": tr("muchos")},
                    tr("Cada cuánto te llega un encargo de la reserva: normal, que es lo de serie, pocos o muchos. Solo de día."),
                    depende="agente_especial"),
            *reserva_policia.opciones(si_no),      # en un encargo especial, la comisaría te cubre (1.8.6, foro 1145)
            si_no("caza_pistas", tr("Cazarrecompensas: pistas de los vecinos y rastro"),
                  tr("Con sí, que es lo de serie, cuando buscas a alguien del tablón de recompensas, mientras recorres la zona que marca el GPS los vecinos te dan pistas cada poco y la zona se estrecha "
                  "hasta dar con él; y cerca de su escondite oyes su rastro y te avisan. Con no, tienes que buscarle por la zona tú solo, y preguntar a la gente con la J. Vale también en un servidor en línea.")),
            si_no("guerra_calle", tr("Modo: guerra de barrios en la calle"),
                  tr("Con no, que es lo de siempre, los barrios se conquistan y se defienden desde el móvil, en Territorios. Con sí, cada barrio de las ciudades es de una banda y los suyos andan por sus calles. "
                  "Un barrio se conquista yendo allí: al tumbar a dos de los suyos, o plantándoles cara desde el móvil cuando ya estás dentro, la banda viene a por ti en tres oleadas. Tu propia banda acude a ayudarte. "
                  "No hay que salir del barrio hasta acabar. Y cuando ataquen un barrio tuyo, lo defiendes entrando en él. En un servidor en línea no cuenta: allí los barrios son de las bandas de los jugadores.")),
            lista("reconquista", tr("Las bandas intentan reconquistar tus barrios"),
                  tr('Jugando sin conexión, conquistar no es el final: cuando tienes todos los barrios de una ciudad, o muchos sin tenerlos todos, las bandas vencidas se rehacen y, pasados unos días de calma, intentan recuperarlos. Te avisan del asalto y tienes unas horas para ir a defender el barrio en persona o para enviar a tu gente desde el móvil; si no haces nada, lo pierdes. Te preparas en el móvil, en Territorios, Defensa de tus barrios: guardias, refuerzos, informantes, treguas y golpes a sus escondites. Elige cuánto aprietan: apagado, y nadie te los disputa de esta manera; tranquilo, con pocos asaltos y {entero} horas para responder; normal, que es lo de serie, con {entero2} horas; o duro, con asaltos más seguidos, más fuertes y {entero3} horas. Nunca hay dos asaltos a la vez. En un servidor en línea y jugando con amigos no ocurre.').format(entero=(REC.entero('plazo_tranquilo')), entero2=(REC.entero('plazo_normal')), entero3=(REC.entero('plazo_duro')))),
            lista_p("testigos", tr("Los testigos"),
                    {"momento": tr("denuncian al momento"), "corren": tr("corren a denunciar"), "no": tr("no denuncian")},
                    tr("Qué hace la gente de la calle que te ve cometer un delito. Con denuncian al momento, que es lo de serie, todo como siempre: la búsqueda sube en el "
                       "acto. Con corren a denunciar, quien lo ha visto grita «¡Policía!» y sale "
                       "corriendo: se oyen sus pasos alejarse, el juego dice hacia qué calle ha salido y el Tabulador lo encuentra. Tienes unos segundos para alcanzarlo; a su "
                       "lado se para, y con Intro (o el menú de acciones, con mando) eliges asustarlo, pagarle o dejarlo ir. Si llega a una patrulla o pasan los segundos, te "
                       "denuncia y la búsqueda sube como siempre. Si en el barrio te tienen respeto, por tu fama, porque es tuyo o porque los grupos de la ciudad te aprecian, "
                       "alguno ni corre. Con un agente, una patrulla o un coche camuflado cerca no hay carrera: te ven ellos. Con no denuncian, solo cuenta lo que ve la policía. En un servidor en línea es siempre al momento."), depende=CON_POLICIA),
            lista_p("rivales", tr("Rivales que te recuerdan"),
                    {"normal": tr("normal"), "muchos": tr("muchos"), "pocos": tr("pocos"), "nunca": tr("nunca")},
                    tr("Un pandillero, un sicario o un policía corrupto al que hieres y que sale vivo del encuentro puede volverse tu rival: con su nombre, su voz y un apodo "
                       "que nace de cómo acabó, como el Cojo si le atropellaste. Vuelve más tarde, en un tiroteo de barrio, en un golpe, de noche por la calle o en el patio "
                       "de la cárcel: suena su sintonía y te dice una frase sobre lo que pasó. Si lo vences de verdad, se acaba; si se te vuelve a escapar, su fama crece. En "
                       "el móvil, La calle y la policía, Quién te la tiene jurada, está lo que se sabe de cada uno. Con normal, que es lo de serie, se te queda casi la mitad de "
                       "los que escapan, y como mucho cuatro a la vez; con muchos, más y hasta siete; con pocos, menos y hasta dos; con nunca, no hay rivales. En un servidor "
                       "en línea no hay rivales.")),
            lista_p("pruebas_crimen", tr("Pruebas del crimen"),
                    {"grandes": tr("solo los golpes grandes"), "todo": tr("todo"), "no": tr("no")},
                    tr("Con solo los golpes grandes, que es lo de serie, los homicidios, los atracos a bancos y los golpes preparados dejan pruebas: tus huellas si no llevas "
                       "guantes (se compran en la ferretería), los casquillos si has disparado, la grabación de la cámara si el local la tiene y el vehículo que llevabas. Con "
                       "todo, también los atracos a locales y por la calle, los disparos, los atropellos y los robos de coches. Al rato la policía las encuentra, y su radio lo "
                       "cuenta si la oyes. Antes puedes limpiar: recoger los casquillos con Intro, y desde el móvil, en La calle y la policía, quemar el coche o sobornar al "
                       "dueño del local. Con el juicio y la cárcel, lo que encuentra la policía va a tu causa y pesa como un testigo; sin pruebas ni testigos, el juicio sale "
                       "mucho mejor. Sin el juicio, sube la vigilancia de fondo. Con no, nada de esto, como antes. En un servidor en línea no hay pruebas.")),
            lista_p("rumores_calle", tr("Rumores de la calle"),
                    {"normal": tr("normal"), "muchos": tr("muchos"), "pocos": tr("pocos"), "nunca": tr("nunca")},
                    tr("Lo que haces se cuenta por la calle, y cada barrio lo cuenta a su manera: unos exageran, otros lo suavizan. Se oye en la charla de la gente al pasar, "
                       "cuando preguntas qué se cuenta, en la peluquería, en el taxi y en El Muelle; cuanta más gente conoces, más te enteras, y se olvida con los días. "
                       "También corren chismes de las bandas, que puedes vender a otra banda, y lo que se dice de ti se puede desmentir, en el móvil, en La calle y la policía. "
                       "Y si hieres o matas a alguien con familia, días después puede aparecer un familiar buscándote, o negarse a atenderte donde trabaja. Con normal, que es "
                       "lo de serie, se habla de casi todo lo que haces; con muchos, de todo y se olvida más despacio; con pocos, de menos y se olvida antes; con nunca, no hay "
                       "rumores ni familiares. En un servidor en línea no hay rumores.")),
            lista_p("conspiraciones", tr("Conspiraciones de las bandas"),
                    {"normal": tr("normal"), "muchas": tr("muchas"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Si tienes barrios, locales tomados o negocios, una banda puede pasar unos días preparando un golpe contra uno. Con informantes, o con el barrio de tu "
                       "parte, te llegan pistas, y en el móvil, en La calle y la policía, Lo que traman las bandas, puedes adelantarte asaltando su escondite, sobornar a uno o "
                       "poner una trampa. Si no haces nada, el golpe llega: atacan tu barrio, van a por tu local o destrozan tu negocio. Y si cae el jefe de una banda, su "
                       "barrio entra en guerra de sucesión unos días: tiros a lo lejos, los receptadores de allí pagan menos y al final manda alguien que te recuerda. Con "
                       "normal, que es lo de serie, pasa de vez en cuando; con muchas, más; con pocas, menos; con nunca, no hay. Nunca a la vez que un asalto de la reconquista; "
                       "con la reconquista en marcha, el golpe es contra tus locales o tus negocios. Va con los sucesos callejeros: si los quitas, no hay conspiraciones. "
                       "En un servidor en línea no hay conspiraciones."), depende="sucesos"),
            lista_p("familia_peligro", tr("Tu familia en peligro"),
                    {"normal": tr("normal"), "a_menudo": tr("a menudo"), "pocas": tr("pocas veces"), "nunca": tr("nunca")},
                    tr("Tu vida en la calle pone en peligro a los tuyos: a tu pareja, viva contigo o no, y, con la opción de abajo, a tus hijos. El riesgo crece con tu fama, "
                       "con las bandas a las que has quitado barrios o con las que estás enfrentad[o|a], con las conspiraciones, los rivales que te la tienen jurada, "
                       "las venganzas de los poderosos y tu búsqueda; lo bajan una tregua, dejar la calle unos días, vivir en otra localidad o poner a alguien de tu gente a "
                       "proteger la casa. Primero llegan avisos, cada vez más claros: una llamada en silencio, un coche que sigue a tu pareja, un sobre bajo la puerta, alguien "
                       "rondando la casa; con informantes te enteras antes. En el móvil, La calle y la policía, Los tuyos en peligro, ves quién os amenaza y por qué, y puedes "
                       "proteger la casa, mandar a tu familia fuera unos días, hablar con ellos o pedir una tregua, adelantarte asaltando su escondite o denunciar. Si no lo "
                       "paras, se llevan a alguien y te llaman, con su voz por la línea: piden un rescate con un plazo en horas. Puedes pagar en mano, de noche, en el sitio que "
                       "te digan y con el dinero encima; negociar una vez; rescatarle en una misión, encontrándole por su voz y desatándole con Intro; o llamar a la policía. "
                       "Si se acaba el plazo, le sueltan asustado pero sin daño, y tu pareja puede dejarte. Nunca hay nada violento ni morboso. Con normal, que es lo de "
                       "serie, pasa si das motivos; con a menudo, más; con pocas veces, menos; con nunca, no pasa. Necesita relaciones: el contenido para adultos o la vida "
                       "sentimental apta para todos. Nunca en New Calder, durante una misión o en la cárcel. En un servidor en línea no pasa."), depende=SENTIMENTAL),
            si_no("secuestro_hijos", tr("Tu familia en peligro: también tus hijos"),
                  tr("Con sí, cuando alguien va a por los tuyos puede ir también a por tus hijos que viven contigo, si son niños o adolescentes; nunca a por un bebé. "
                     "A la salida del colegio, y un hijo está siempre bien tratado y, en el rescate, en un cuarto aparte, lejos de los tiros. Con no, que es lo de serie, "
                     "solo tu pareja corre peligro, aunque los servicios sociales sigan atentos a lo que pasa en tu casa. Necesita Tener hijos y Tu familia en peligro. "
                     "En un servidor en línea no pasa."),
                  depende=D("tener_hijos", "familia_peligro", cuando=lambda c: c["tener_hijos"] and c["familia_peligro"] != "nunca" and (c["adultos"] or c["pareja_familiar"]),
                            cadena=False)),
            lista_p("vigilancia_fondo", tr("Vigilancia de fondo"),
                    {"normal": tr("normal"), "fuerte": tr("fuerte"), "suave": tr("suave"), "no": tr("no")},
                    tr("Cuánto se fija en ti la policía aunque no te busque, distinto del nivel de búsqueda. Sube si mueves mucha mercancía, con los delitos que nadie ve y con "
                       "los sucesos graves. Con ella alta se oyen sirenas a lo lejos, porque pasan más patrullas por tu zona, y aparece un coche camuflado aparcado cerca, con "
                       "el motor al ralentí, que sale en el Tabulador: lo que hagas delante lo ve la policía. Baja cada día, más si no haces nada, o sobornando desde el móvil. "
                       "La V la dice con palabras cuando se fijan en ti. Con normal, que es lo de serie, sube a su ritmo; con fuerte, más deprisa; con suave, a la mitad; con no, "
                       "no hay vigilancia de fondo. En un servidor en línea no la hay."), depende=CON_POLICIA),
            si_no("grupos_ciudad", tr("Grupos de la ciudad"),
                  tr("Con sí, que es lo de serie, los pescadores, los moteros, los estudiantes, los feligreses, los comerciantes y los taxistas tienen cada uno sus barrios y "
                     "su opinión de ti, según lo que haces, sobre todo en su barrio. Al entrar en su zona te dicen lo que piensan; si te aprecian te saludan, te cobran menos "
                     "en sus comercios, te fían, no corren a denunciarte y te avisan de la policía cuando te buscan; si no, te dan la espalda y te cobran más. En el móvil, "
                     "en La calle y la policía, puedes hacerle un favor a un grupo, aunque a su rival no le guste. Con no, nada de esto. En un servidor en línea no hay grupos.")),
            si_no("secretos_favores", tr("Secretos y favores de los poderosos"),
                  tr("Con sí, que es lo de serie, la alcaldesa, los concejales, el comisario, la jueza, el inspector de sanidad y la jefa del puerto tienen cada uno su precio, "
                     "su miedo, su carácter y sus secretos. En el móvil, Lo que sé de la gente, los descubres siguiéndoles a pie, grabándoles con el móvil (dos misiones cortas de "
                     "oído) o pagando a un informante; y con un secreto eliges: chantajear, y te deben un favor que gastas cuando quieras (que dejen de buscarte, cerrar una "
                     "inspección de tus negocios, hacer desaparecer las pruebas, ayuda en el juicio, las licencias en regla o votos en el pleno); venderlo a la prensa, y cae o "
                     "queda tocado; o callar para siempre. Según su carácter, a quien chantajeas puede denunciarte en el acto o vengarse días después. También se compra un "
                     "favor con un soborno. Y al revés: alguien que te vio cometer un delito, o que tiene una prueba que la policía no ha encontrado, puede llamarte para "
                     "pedirte dinero o un recado. Con no, nada de esto. En un servidor en línea no hay secretos ni favores.")),
            lista_p("politica_municipal", tr("Política municipal: elecciones y pleno"),
                    {"efectos": tr("con efectos, y puedes intervenir"), "noticias": tr("solo noticias"), "no": tr("no")},
                    tr("Cada cierto tiempo hay elecciones a la alcaldía, con dos o tres candidatos y su programa: la mano dura, el turismo, el puerto o la continuidad. Quien gana "
                       "cambia la ciudad de verdad: más o menos patrullas, impuestos y facturas, la hora de cierre de los bares, cámaras en el puerto, el precio de las "
                       "licencias y el de las tiendas; y algunos cargos cambian de persona. Entre elecciones, el pleno vota ordenanzas con su efecto. La radio de noticias, "
                       "El Muelle y el periódico lo cuentan, y el recuento se oye a medianoche. Con efectos, que es lo de serie, además puedes intervenir desde el móvil, en "
                       "Política municipal: financiar a un candidato, comprar votos, destapar un escándalo con un secreto, hacer de interventor en el recuento y presionar o "
                       "sobornar a los concejales en el pleno. Con solo noticias, la ciudad cambia igual pero no puedes intervenir. Con no, no hay elecciones ni efectos. "
                       "Presionar con favores y destapar escándalos va con la opción Secretos y favores. En un servidor en línea no hay política municipal.")),
            *votar.opciones(lista_p, D),      # votar y ser miembro de mesa (1.8.5, issue 114)
            si_no("detenidos_banda", tr("Sacar a los tuyos cuando los detienen"),
                  tr("Con sí, que es lo de serie, cuando detienen a uno de tu banda te llega un aviso al móvil con la comisaría, la fianza y el día del traslado a Monteferro. "
                  "En Tu banda, en los tuyos detenidos, decides: pagar la fianza en persona en el mostrador de esa comisaría, mandarle un abogado (el de pago le saca al día "
                  "siguiente; el de oficio, gratis, acorta la espera), esperar a que salga solo, o ir a por él: el día del traslado, cortarle el paso al furgón; antes, entrar en "
                  "la comisaría. Son misiones jugadas, con agentes armados y la policía detrás. Sacarle sube su lealtad y la de toda la banda, más a tiros; dejarle tirado las "
                  "baja, y quien sale muy quemado se va. Con no, una detención es unos días fuera y vuelve solo, como antes. En un servidor en línea, la banda la lleva el servidor.")),
            si_no("funerales_banda", tr("Despedir a los tuyos que caen"),
                  tr("Con sí, que es lo de serie, cuando cae uno de tu banda (defendiendo un barrio, en una pelea o en un asalto), en el cementerio la funeraria le organiza el "
                  "entierro: el coche fúnebre, las campanas, los tuyos, unas palabras que eliges, las flores y la tierra, por partes y con sonido. Despedirle sube tu ánimo y la "
                  "lealtad de la banda; si pasan los días y nadie le despide, la banda lo nota. Con no, quien cae se va sin más, como antes. En un servidor en línea no hay.")),
            si_no("precio_proteccion", tr("Poner el precio de la protección en tus barrios"),
                  tr("Con sí, que es lo de serie, en el móvil, en Territorios, eliges cuánto cobras de protección en tus barrios: bajo, normal, alto, abusivo o una cantidad exacta, "
                     "en cada barrio o en todos a la vez. Cobrar poco sube la lealtad del barrio y de tu banda; cobrar mucho da más dinero, pero llegan las quejas, cierran negocios, "
                     "alguno te denuncia, otra banda se puede aliar con el barrio y, si aprietas demasiado, el barrio se rebela. Cada día te cuenta lo que ha pasado. "
                     "Con no, se cobra lo de siempre, sin elegir. En un servidor en línea los barrios los lleva el servidor y no se elige.")),
            lista_p("proteccion_consecuencias", tr("Consecuencias del precio de la protección"),
                    {"normales": tr("normales"), "suaves": tr("suaves, se nota poco"), "duras": tr("duras, el barrio lo nota mucho"), "ninguna": tr("ninguna, solo cambia lo que cobras")},
                    tr("Cuánto pesa en el barrio lo que cobras de protección: quejas, negocios que cierran, denuncias, alianzas con otra banda y lealtad. Con normales, que es lo de serie, "
                       "como está en los datos; con suaves, la mitad; con duras, bastante más; con ninguna, solo cambia el dinero. Las cifras se cambian en el editor de mods."), depende="precio_proteccion"),
            si_no("proteccion_revueltas", tr("Revueltas en los barrios"),
                  tr("Con sí, que es lo de serie, si cobras un precio abusivo y la lealtad del barrio cae muy baja, el barrio se rebela: no paga ese día, tu fama baja y el barrio puede "
                     "acabar en manos de quien lo quiera. Con no, no hay revueltas, aunque sigue habiendo quejas y cierres."),
                  depende=D("proteccion_consecuencias", "precio_proteccion", cuando=lambda c: c["precio_proteccion"] and c["proteccion_consecuencias"] != "ninguna")),
            *proteccion_vecinos.opciones(si_no, D),      # la prensa y la ayuda de los barrios según lo que cobras
            si_no("prestar_vehiculos", tr("Prestar un vehículo a los tuyos para llevar mercancía"),
                  tr("Con sí, que es lo de serie, en Tu banda puedes prestar a uno de los tuyos un coche, una lancha, un helicóptero o una avioneta tuyos para que lleve mercancía de tus armarios "
                     "a otra localidad y la venda allí. Te dice antes lo que cabe, lo que puedes ganar y el riesgo; vuelve al día siguiente con el dinero, o no: puede caer en un control "
                     "de policía, tener un accidente o, si es poco leal, escaparse con todo. Necesita el modo adulto y la banda con capo. Con no, no se puede. En un servidor en línea no hay.")),
            lista_p("prestamo_riesgo", tr("Riesgo del viaje con mercancía"),
                    {"normal": tr("normal"), "bajo": tr("bajo, menos controles y accidentes"), "alto": tr("alto, más controles y accidentes")},
                    tr("Cuántos controles de policía y accidentes hay en los viajes con mercancía de los tuyos. Con normal, que es lo de serie, lo que dicen los datos; con bajo, la mitad; "
                       "con alto, bastante más."), depende="prestar_vehiculos"),
            si_no("prestamo_fugas", tr("El poco leal se puede escapar con el vehículo"),
                  tr("Con sí, que es lo de serie, si prestas un vehículo a alguien de tu banda con poca lealtad, puede no volver: se queda con el vehículo y la mercancía y deja la banda. "
                     "Con no, nadie se escapa."), depende="prestar_vehiculos"),
            si_no("tareas_en_grupo", tr("Dar tareas a varios de tu banda a la vez"),
                  tr("Con sí, que es lo de serie, en Tu banda aparece Tareas a varios a la vez: eliges la tarea y luego una lista de casillas con los tuyos; con Espacio o Intro marcas "
                     "y desmarcas, y el lector dice si cada casilla está marcada. Arriba hay filtros: todos, sin tarea, con tarea, con esa tarea o con otra; y marcar o desmarcar a todos. "
                     "También sirve para quitar la tarea a varios. Con no, se cambia de uno en uno, como antes.")),
            lista_p("tareas_grupo_orden", tr("Orden de la lista de casillas"),
                    {"rango": tr("por rango"), "nombre": tr("por nombre"), "lealtad": tr("por lealtad"), "tarea": tr("por tarea")},
                    tr("Cómo se ordenan los tuyos en la lista de casillas: por rango, que es lo de serie, por nombre, por lealtad o por la tarea que tienen."),
                    depende="tareas_en_grupo"),
            si_no("tareas_grupo_confirmar", tr("Confirmar antes de cambiar la tarea a varios"),
                  tr("Con sí, que es lo de serie, antes de cambiar la tarea a los marcados te pregunta si estás seguro y te dice cuántos son. Con no, se hace al momento."), depende="tareas_en_grupo"),
            si_no("antiguo_dueno", tr("Tener a raya al antiguo dueño de un local tomado"),
                  tr("Con sí, que es lo de serie, en cada local que has tomado, desde el móvil en Propiedades o en el propio local, puedes ocuparte de su antiguo dueño: hacerle una visita "
                     "y amenazarle, pagarle por su silencio, darle un susto, ofrecerle trabajo o una parte del negocio, o ir a por sus pandilleros en una misión. Cada dueño tiene su carácter "
                     "y reacciona a su manera, y el rencor que te guarda baja o sube. Con no, el dueño solo guarda rencor, como antes. En un servidor en línea no hay.")),
            lista_p("antiguo_dueno_denuncias", tr("El antiguo dueño te denuncia"),
                    {"normal": tr("normal"), "pocas": tr("pocas veces"), "muchas": tr("a menudo"), "nunca": tr("nunca")},
                    tr("Cuántas veces denuncia a la policía el antiguo dueño cuando le amenazas o le asustas: normal, que es lo de serie, pocas veces, a menudo o nunca. "
                       "Una denuncia es una multa y búsqueda."), depende="antiguo_dueno"),
            si_no("limpieza_agua", tr("El agua limpia: la basura que pescas, la limpieza y el agua que mejora o empeora"),
                  tr("Con sí, que es lo de serie, lo que sacas con la caña y no es un pez, como una bota vieja o un neumático, va a una bolsa de basura que se deja en un contenedor del puerto o de la lonja: "
                  "la cooperativa paga un poco o, si no cobras, sube tu prestigio. En el puerto, en la lonja, en los muelles y en los puntos de pesca hay trabajo de limpieza, pagado o de voluntario. "
                  "Cada zona de agua tiene lo limpia que está: cuanto más limpia, menos basura y más peces buenos; si nadie limpia, empeora un poco cada día. La radio lo cuenta. "
                  "Con no, todo es como antes: la basura no vale nada y desaparece. En un servidor en línea la basura y la limpieza no se pagan: se hacen de voluntario.")),
            si_no("contaminadores", tr("Gente que tira basura al agua"),
                  tr("Con sí, que es lo de serie, a veces un barco o un camión tira basura cerca del agua donde estás: lo puedes denunciar a la policía, por una recompensa, o encargarte tú. "
                  "Va con los sucesos callejeros y con el agua limpia: si quitas uno de los dos, no sale. Solo jugando en solitario: en un servidor en línea y con amigos no ocurre."),
                  depende=("sucesos", "limpieza_agua")),
        ], tr("Cómo reacciona la gente, qué hace la policía cuando no te busca, cómo se pelea por los barrios y el oficio de policía.")),
        seccion(tr("Vida, reputación y consecuencias"), [
            lista_c("consecuencias", tr("Nivel de consecuencias"),
                    tr('Cuánto pesa en el mundo cómo te ven los vecinos y la calle. Apagado: todo como en versiones anteriores; el prestigio solo cuenta en la paga, el banco y la policía. Suave, que es lo de serie: en las tiendas te rebajan si te aprecian, hasta un {entero} por ciento, y te fían; donde te evitan te cobran algo más; los vecinos a veces encubren una falta pequeña; un negocio atendido rinde más y uno abandonado, algo menos; sin fama ni escolta, alguna banda puede pedir dinero a tu negocio; y si llevas doble vida, lo que se va sabiendo puede acabar en el periódico. Normal: lo mismo con toda su fuerza, y con mala fama o antecedentes la policía te para de vez en cuando. Exigente: todo pesa la mitad más y, donde te evitan, hay comercios que no te atienden. Lo que eliges tú, como un contrato fijo, un título, un crédito o mejorar un negocio, está siempre, con cualquier nivel. En un servidor en línea no cuenta.').format(entero=(HON.entero('rebaja_ejemplar')))),
            si_no("impuestos_facturas", tr("Impuestos y facturas"),
                  tr('Con sí, cada {entero} días te cobran la luz y el agua de tus casas, su contribución y un impuesto sobre lo que han dado tus negocios, y de vez en cuando pasa una inspección por alguno. Son cantidades pequeñas, se avisan {entero2} días antes, se cobran solas y se pueden consultar en el móvil. Si no llega el dinero, queda a deber con recargo; a los {entero3} impagos te embargan parte de lo que ganes hasta saldarlo, pero nunca te quitan nada de golpe. Una partida ya empezada tiene {entero4} días de gracia. Con no, no hay facturas, impuestos ni inspecciones, como antes.').format(entero=(HON.entero('cobro_dias')), entero2=(HON.entero('aviso_dias')), entero3=(HON.entero('impagos_embargo')), entero4=(HON.entero('gracia_dias')))),
            si_no("antecedentes", tr("Antecedentes penales"),
                  tr('Con sí, cada detención y cada multa que pagas a un agente queda en tu ficha, más grave cuanto más te buscaban. Los antecedentes cierran los empleos de confianza, el ingreso en la policía y, si son graves, los créditos; y cada delito cuenta algo más mientras estés fichado. Caducan solos: a los {entero} días los leves, a los {entero2} los medios y a los {entero3} los graves, y se atenúan con servicios a la comunidad o con un abogado. Lo que hiciste antes de esta versión no cuenta. Con no, no se apunta nada, como antes.').format(entero=(HON.entero('caduca_leve')), entero2=(HON.entero('caduca_media')), entero3=(HON.entero('caduca_grave')))),
            *prestigio_vivo.opciones(lista_p),      # el prestigio pasa de 100 y se olvida si dejas de hacer el bien
            *banco_intereses.opciones(lista_p, si_no),      # los intereses del banco, con tope (1.8.5)
            *seguridad_privada.opciones(si_no),      # seguridad contratada y almacenes más grandes (1.8.5)
            *negocios_vida.opciones(si_no),      # plantilla, especialidad, barrio y cómo te ven (1.8.5)
            *vida_honrada.opciones(lista_p, si_no, D),      # la Oficina de Empleo, las licitaciones, lo que se oye trabajando y el puesto del mercado
            negocios_mas.opcion(si_no),         # los negocios nuevos (1.8.6, issue 135)
            *clientela.opciones(lista_p, depende=D("clientela_negocios", cuando=lambda c: c["clientela_negocios"] != "no")),      # clientes, repartidores y llamadas (1.8.6, issue 134)
            *gestion_locales.opciones(si_no, D),         # gestión de stock y almacenes, tu mensajería, limpieza automática y producción
            *afluencia.opciones(lista_p, si_no, D),      # cuánta gente entra en tus negocios y los eventos
            *dependiente.opciones(lista_p),              # la paciencia de los clientes cuando atiendes tú detrás del mostrador
            *llamar_encargado.opciones(si_no),           # llamar a tus encargados desde el móvil
            *funeraria_comun.opciones(si_no, lista_p),   # el coche fúnebre, el sepulturero, el taller de ataúdes y tu funeraria
            *historia_mas.opciones(si_no),               # origen, relaciones, heredero, casos e historias (1.8.6, issue 145)
            *mundo_vida.opciones(si_no),                 # viajes, granja, salidas, sociedad y catástrofes (1.8.6, issue 144)
            *vida_mas.opciones(si_no, lista_p),                 # sueño, crédito, seguros, directo, crónicas, casa y aficiones (1.8.6, issue 144)
            *ciudad_mas.opciones(si_no),                 # cruceros, ferias, barrio de moda, mercadillo, aire e internet (1.8.6, issue 144)
            *suenos_noche.opciones(lista_p, si_no, D),   # los sueños al dormir
            *marli.opciones(lista_p, si_no, D),          # Marli, sus protecciones y su historia
            *pesca_mas.opciones(si_no),                  # mareas, vedas, subasta, vivero y turistas (1.8.6, issue 144)
            *cruces.opciones(si_no),                     # los sistemas se cruzan (1.8.6, issues 147 y 148)
            *negocios_vivos.opciones(si_no),             # reseñas, limpieza, críticos, plantilla, traspaso y premios (1.8.6, issue 144)
            *mercado_vivo.opciones(lista_p, si_no),      # el mercado nota lo que vendes y la bolsa (1.8.5)
            *mercado_precios.opciones(lista_p),          # el mercado de casas, negocios, armas y vehículos (issue 171)
            *mascotas_mas.opciones(si_no, lista_p, D),      # tu perro, tu gato, dónde vive cada uno, varios perros que guardan y rastrean, y el vecino
            *desgaste.opciones(lista_p, si_no),      # armas que se ensucian y averías de tus locales (1.8.5)
            *habilidades_mas.opciones(lista_p),      # el ritmo de la experiencia y los talentos (1.8.5)
            *venta_casa.opciones(lista_p),      # vender tus casas (1.8.4, foro)
            *inquilinos_trato.opciones(lista_p),      # el trato con quien vive en tus casas alquiladas (1.8.4, foro)
            si_no("justicia_carcel", tr("El juicio y la cárcel"),
                  tr("Con sí, una detención grave, con nivel de búsqueda tres o más, no acaba en una noche de calabozo: el juez de guardia, un abogado que eliges (y el que ya tengas contratado), "
                  "la fianza para esperar fuera o la prisión provisional, y un juicio que se vive por partes, con la acusación, las pruebas de lo que de verdad hiciste, los testigos "
                  "(a los que puedes comprar o asustar, si te arriesgas), declararte culpable o inocente y la sentencia. Si no vas al juicio, te buscan. La condena se cumple en la "
                  "Prisión de Monteferro, donde el tiempo corre más deprisa y se vive: el patio, el comedor, el taller que paga, presos con nombre, bandas, peleas, visitas, "
                  "redención por buena conducta y la fuga. Al salir, los contactos de la cárcel y lo que pesa en las entrevistas de trabajo. Con no, que es lo de serie, la detención "
                  "es la de siempre. Para que te detengan en vez de dispararte, a cualquier nivel de búsqueda: para, sin moverte, pulsa Mayúsculas H con un agente "
                  "cerca, y dejan de disparar y vienen a esposarte. En un servidor en línea no hay juicio ni cárcel: allí la detención la lleva el servidor.")),
            si_no("contactos_carcel", tr("Llamar a tus contactos de la cárcel"),
                  tr("Con sí, que es lo de serie, a los presos que te dejaron su contacto, además de pedirles un encargo o que entren en tu banda, les puedes llamar para charlar "
                     "(te cuentan su vida fuera, una vez al día; a veces te pillan de mal humor y la confianza baja) y quedar con ellos en la taberna o el bar más cercano: "
                     "si llegas en unas horas, pasáis un rato y sube mucho la confianza; si no, plantón. Al hablar, alguno te pide dinero prestado, que te devuelve con algo más "
                     "o no, o te da un soplo: una bolsa sin vigilar en un sitio de la ciudad, si llegas antes que otros. Si pasas muchos días sin dar señales, la confianza se enfría. "
                     "Se hace en el móvil, en Vida, reputación y consecuencias, El juicio y la cárcel, Tus contactos. Con no, solo encargos y banda, como antes. "
                     "En un servidor en línea no hay juicio ni cárcel."),
                  depende=D("justicia_carcel", cuando=lambda c: c["justicia_carcel"])),
            lista_p("contactos_carcel_favores", tr("Favores y soplos de tus contactos de la cárcel"),
                    {"normal": tr("de vez en cuando"), "pocas": tr("pocas veces"), "a_menudo": tr("a menudo"), "nunca": tr("nunca")},
                    tr("Cada cuánto, al llamarles o al quedar, te piden un favor (dinero prestado) o te dan un soplo. Con de vez en cuando, que es lo de serie, una de cada cuatro "
                       "veces más o menos cada cosa; con pocas veces, menos de la mitad de eso; con a menudo, el doble; con nunca, solo charláis. Los números están en los datos."),
                    depende=D("contactos_carcel", cuando=lambda c: c["contactos_carcel"])),
            dep.marcar(Opcion(lambda: tr("Horarios") + ": " + {"apagado": tr("no, todo abre siempre y cada persona está siempre en su sitio, como antes"),
                                           "gente": tr("la gente: cada persona de tu vida social está en su sitio en sus horas, y libra un día a la semana"),
                                           "todo": tr("la gente y los locales: además, cada local abre y cierra a sus horas y cierra algún día")}[cfg["horarios"]],
                   ajuste=lambda d: cfg.__setitem__("horarios", OPCIONES["horarios"][(OPCIONES["horarios"].index(cfg["horarios"]) + d) % 3]),
                   ayuda=tr("Cámbialo con las flechas. Con horarios, la ficha de cada persona dice cuándo está en su sitio y qué día libra; fuera de esas horas, llámale o proponle quedar. "
                         "Con los locales, al llegar a uno cerrado el juego dice cuándo abre. Lo que pide una misión o un trabajo en curso está siempre abierto, y tus casas y negocios también. "
                         "El primer día de la partida es lunes.")), "horarios", tr("Horarios")),
            si_no("cuerpo_cambia", tr("Un cuerpo que cambia: peso y forma física"),
                  tr("Con sí, comer mucho y moverte poco te hace ganar peso, más lento a pie y más cansado en el agua; andar, nadar y el gimnasio te ponen en forma, más rápido y "
                     "con más pegada en los golpes. La ropa te aprieta o te queda holgada, la gente lo comenta y en casa te pesas en la báscula. Con no, que es lo de serie, "
                     "el cuerpo no cambia. En un servidor en línea el cuerpo cambia, pero no la velocidad ni los golpes, para que sea justo.")),
            si_no("aspecto_personal", tr("Tu aspecto: peluquería, barbería, estética y tatuajes"),
                  tr("Con sí, que es lo de serie, en las tiendas de ropa te cortan el pelo y te arreglan la barba, en los bazares de la playa y oriental te tatúas (por zonas, "
                     "con su dolor, y para siempre salvo con el láser de la Clínica La Colina), y el pelo y la barba crecen con los días. La estética es para todos: "
                     "depilación, uñas y maquillaje en el salón de belleza de Las Torres, en la peluquería de Modas Carmela y en la clínica, o gratis en casa; el vello vuelve "
                     "con los días como la barba crece (en las protagonistas, como la barba en los protagonistas), las uñas se estropean y el maquillaje dura el día. La gente lo nota: los peatones, tu "
                     "pareja, tu banda y quien te entrevista para un contrato fijo lo comentan; según el estilo, impones más en la calle o das mejor o peor impresión en la "
                     "entrevista. En el baño de casa te afeitas, te depilas, te arreglas las uñas, te maquillas y te miras al espejo. Con no, nada de esto. En un servidor en línea se hace igual, y los demás oyen tu aspecto con Mayúsculas J.")),
            si_no("varios_protagonistas", tr("Varios protagonistas en la misma partida"),
                  tr("Con sí, que es lo de serie, desde el móvil, en Protagonistas, puedes empezar hasta dos vidas más en la misma partida, cada una con su dinero, sus casas, sus "
                     "vehículos y su historia, y cambiar de una a otra. El reloj, el día y la ciudad son los mismos: a las que no llevas te las encuentras por la calle, les hablas con la J, "
                     "os pasáis dinero y hacéis algún trabajo juntos. Cada vida nueva se hace a tu gusto con el creador del principio o es un personaje de la lista; "
                     "a una hecha a tu gusto le cambias después el nombre y la voz, y una vida que no es la primera se puede quitar de la partida. "
                     "Con no, solo llevas una y las demás quedan guardadas. En un servidor en línea no se cambia de protagonista.")),
            lista_p("barrios_otras_vidas", tr("Los barrios de la banda de tu otra vida"),
                    {"respetar": tr("se respetan: no se conquistan"), "rivales": tr("se pelean como los de cualquier otra banda")},
                    tr("Cámbialo con las flechas. Con varios protagonistas, cada uno puede tener su banda. Un barrio de la banda de tu otra vida se dice suyo en la N, el mapa y el móvil. "
                       "Con «se respetan», que es lo de serie, no lo puedes conquistar ni comprar: el juego te dice que es de tu otra vida. Con «se pelean», es un barrio más: "
                       "con la guerra en la calle andan los suyos por él, se conquista como cualquiera, y tu otra vida lo pierde y se entera al volver a ella.")),
            si_no("preguntar_cambio_protagonista", tr("Preguntar antes de cambiar de protagonista"),
                  tr("Cambiar de protagonista o empezar otra vida nunca guarda tu partida por su cuenta. Con sí, que es lo de serie, antes de cambiar el juego te dice "
                     "cuándo guardaste por última vez y te pregunta si cambias sin guardar, si guardas antes en la ranura de la partida, con lo que había quedando como copia "
                     "anterior que se recupera en Cargar partida, o si lo dejas. Con no, cambias al momento sin guardar, y el juego te dice igualmente lo que queda sin guardar. "
                     "Al quitar una vida de la partida, que siempre se confirma, con sí también puedes elegir guardar ya sin ella; con no, se quita sin guardar. "
                     "En un servidor en línea no se cambia de protagonista."), depende="varios_protagonistas"),
            si_no("pareja_familiar", tr("Vida sentimental apta para todos"),
                  tr("Con sí, aunque el contenido para adultos esté desactivado, en el móvil aparece Vida sentimental: personas a las que conocer, citas, regalos, ser pareja, prometeros, "
                  "vivir juntos y una boda sencilla. Sin nada de contenido para adultos. Con no, las relaciones solo existen con el contenido para adultos activado, como antes."),
                  depende=D("adultos", cuando=lambda c: not c["adultos"])),
            si_no("vida_en_persona", tr("La vida social se vive en persona"),
                  tr("Con sí, las personas de tu vida social se tratan cara a cara: una cita, un regalo en mano, un beso, la noche o pedir salir, donde está esa persona, "
                  "en vuestra casa si vivís juntos, o mientras va contigo. Desde el móvil se llama, se escribe, se queda en un sitio a una hora, se manda un regalo a domicilio, "
                  "se da dinero y se rompe. Una cita se vive yendo juntos al sitio. Con no, todo se hace desde el móvil, como antes."), depende=SENTIMENTAL),
            si_no("citas_interactivas", tr("Citas interactivas"),
                  tr("Con sí, al llegar a una cita eliges cómo pasar el rato y, si el plan cuesta algo, si pagas tú o a medias. Hasta que pagas no pasa nada: "
                  "con Escape te vas sin gastar y el plan sigue en pie. Con no, que es lo de serie, la cita se cuenta sola, como antes. Solo jugando en solitario."), depende=SENTIMENTAL),
            si_no("separacion_divorcio", tr("Separación y divorcio realistas"),
                  tr("Con sí, que es lo de serie, si estáis casados y rompéis (tu pareja descubre que la engañas, lo dejas tú o la relación se apaga), no se borra la boda: "
                  "os separáis y seguís casados. Podéis reconciliaros, o pedir el divorcio con un abogado, de mutuo acuerdo o contencioso, y firmarlo en los juzgados, "
                  "con su coste, el reparto según vuestro régimen económico (gananciales de serie) y, a veces, una pensión. Hasta el divorcio no puedes volver a casarte. "
                  "Con no, una ruptura es como antes, como si no os hubierais casado. En un servidor en línea, como antes."), depende=SENTIMENTAL),
            lista_p("contrato_boda", tr("Contrato prematrimonial"), {"azar": tr("al azar"), "siempre": tr("siempre"), "no": tr("no")},
                    tr("Con al azar, que es lo de serie, a veces al prometeros tu pareja (o su familia) pide firmar un contrato antes de la boda: el régimen económico, "
                       "una cantidad que le pagarías si os divorciáis, si habría pensión y una cláusula por si la separación es por una infidelidad tuya. "
                       "Lo firmas, lo negocias (mejor si lo revisa un abogado) o te niegas, y entonces, al azar, acepta casarse sin él, no hay boda sin él o rompe el compromiso. "
                       "También puedes proponerlo tú, y puede aceptarlo, pedirte el suyo o tomárselo mal. Si os divorciáis, el reparto sale según lo firmado. "
                       "Con siempre, cada boda tiene su contrato que decidir. Con no, nada de esto. Hace falta la separación y el divorcio realistas."),
                    depende=D("adultos", "pareja_familiar", "separacion_divorcio", cuando=lambda c: (c["adultos"] or c["pareja_familiar"]) and c["separacion_divorcio"], cadena=False)),
            si_no("juicio_divorcio", tr("Juicio en el divorcio contencioso"),
                  tr("Con sí, que es lo de serie, un divorcio contencioso sin contrato prematrimonial, o con uno que tu pareja impugna, va a juicio en los juzgados antes de firmarse. "
                     "Te defiendes por partes: tu declaración, las pruebas y la oferta de última hora de la otra parte, y según lo que elijas y la suerte, tu pareja se lleva más o menos. "
                     "Si no vas, se dicta sin ti. Con no, se firma sin juicio, como antes. Hace falta la separación y el divorcio realistas."),
                  depende=D("adultos", "pareja_familiar", "separacion_divorcio", cuando=lambda c: (c["adultos"] or c["pareja_familiar"]) and c["separacion_divorcio"], cadena=False)),
            *salud.opciones(lista_p),                    # enfermedades comunes, médico, farmacia y seguro (issue 141)
            *movil_vivo.opciones(lista_p),               # las llamadas de desconocidos y la batería del móvil (issue 141)
            *carnes.opciones(lista_p),                   # el carné de moto, el de coche y la licencia de armas (issue 141)
            *oficios_jugados.opciones(si_no),            # enfermero, médico, abogado, periodista... jugados (issue 141)
            *vida_civica.opciones(lista_p, si_no, D),    # rescates graves, juicios orales e informante del periódico
            *estilos.opciones(lista_p, si_no, D),        # los estilos de juego: tu banda, la vida honrada y la policía
            *deportes.opciones(si_no),                   # fútbol, surf y caballo (issue 141)
            *naturaleza.opciones(lista_p, si_no, D),     # pasear, observar animales y escuchar (issue 203)
            *metas.opciones(lista_p),                    # metas de vida y resumen (issue 141)
            *alquileres.opciones(si_no),                 # coche, bici, scooter y moto de agua de alquiler (issue 141)
            taxi_alquilado.opcion(si_no),                # el taxi alquilado, con sus llaves, para trabajar y devolverlo (foro)
            taxi_alquilado.opcion_grua(si_no),           # la grúa alquilada, con sus llaves, en el negocio de grúas (issue 224)
            *familia_prota.opciones(si_no),              # tu madre, tus hermanos y tus primos (issue 141)
            *reglas.opciones(si_no),                     # las reglas del mundo de los datos y los mods (issues 146 a 148)
            *pareja_se_entera.opciones(lista_p, D),      # cómo se entera tu pareja (1.8.4, foro)
            *adicciones_pareja.opciones(lista_p, SENTIMENTAL), *pareja_complice.opciones(lista_p, SENTIMENTAL),     # adicciones y el lado malo (foro)
            *pareja_altibajos.opciones(lista_p, SENTIMENTAL), *pareja_banda.opciones(lista_p, SENTIMENTAL),     # altibajos, infidelidad, tu banda y tu oficio (foro)
            *conocidos_mas.opciones(si_no), *padrinos.opciones(si_no, SENTIMENTAL),      # tus conocidos y los padrinos de tus ceremonias (foro)
            lista_p("noche_casa_pareja", tr("Pasar la noche con otra persona en la casa que compartes con tu pareja"),
                    {"nunca": tr("nunca"), "riesgo": tr("arriesgarse")},
                    tr("Con nunca, que es lo de serie, si tienes pareja y vives en su casa o ella en la tuya, la noche con otra persona no puede ser allí: "
                       "os vais a otra casa tuya o a un hotel. Con arriesgarse, sí puede ser allí, y si tu pareja está en casa, os encuentra. "
                       "Sin pasar por casa de un salto: si no estáis en la puerta del sitio, el juego os lo marca y vais juntos.")),
            lista_p("mudanza_pareja", tr("Mudarte a casa de tu pareja"),
                    {"ambos": tr("también te lo pide tu pareja"), "tu": tr("solo si se lo pides tú"), "no": tr("no")},
                    tr("Cada persona con la que puedes tener pareja tiene su casa: un piso o una casa, suya o de alquiler, en su barrio; y hay quien no tiene casa que ofrecer, "
                       "porque vive con sus padres o comparte piso. Con también te lo pide tu pareja, que es lo de serie, a veces te pide ella que te mudes a su casa, según su "
                       "carácter, cómo os va, las citas y si ya vivís juntos o no; y tú se lo puedes pedir desde su ficha en Vida social o desde su menú en casa: Mudarme a tu casa. "
                       "Contestas que sí, pides unos días para pensarlo o dices que no. Si ya vive contigo en una casa tuya, os vais los dos a la suya. "
                       "Su casa sale entonces en tus listas de sitios y en el GPS, en Mis casas y negocios: allí te recibe, cocináis, dormís y se guarda la partida, y vuestros hijos viven allí. "
                       "No es tuya: no se vende ni se alquila, no tienes armario ni garaje, no te escondes de la policía y no la amueblas a tu gusto, aunque le puedes regalar un mueble. "
                       "Tus casas siguen siendo tuyas, y las puedes alquilar mientras vives con ella. Cada semana pagas tu parte de los gastos y hay sus normas de la casa. "
                       "Si os separáis, lo dejáis o te echa, eres tú quien se va: vuelves a una casa tuya, o a ninguna, y vuestros hijos se quedan en su casa. "
                       "Con solo si se lo pides tú, tu pareja no lo saca nunca. Con no, nadie se muda a casa de nadie; si ya vivías allí, sigues hasta que te vayas, sin gastos ni normas. "
                       "Hace falta poder vivir en pareja: la opción Vida en pareja del contenido para adultos, o estar prometidos o casados. "
                       "En un servidor en línea no existe, y en una localidad de otra época tampoco."), depende=SENTIMENTAL),
            lista_p("mudanza_normas", tr("Las normas de la casa de tu pareja"),
                    {"normales": tr("normales"), "suaves": tr("suaves"), "estrictas": tr("estrictas"), "ninguna": tr("ninguna")},
                    tr("Si vives en casa de tu pareja, tiene sus normas según su carácter: nada de armas a la vista, nada de sustancias en casa, que la policía no venga a buscarte, "
                       "nada de traer a nadie sin avisar, avisar si no vienes a dormir o no llegar de madrugada. Si incumples una, se enfada y la relación baja; "
                       "si se repite, te avisa, y a la siguiente te pide que te vayas. Con los días sin incumplir ninguna, se le pasa. "
                       "Con normales, que es lo de serie, dos normas y te echa a la tercera falta; con suaves, una norma y a la quinta; con estrictas, tres normas y a la segunda. "
                       "Con ninguna, no hay normas. Los números están en los datos. Solo jugando en solitario."),
                    depende=D("mudanza_pareja", cuando=lambda c: c["mudanza_pareja"] != "no")),
            lista_p("mudanza_gastos", tr("Tu parte de los gastos de la casa de tu pareja"),
                    {"mitad": tr("la mitad"), "poco": tr("una parte pequeña"), "nada": tr("nada")},
                    tr("Si vives en casa de tu pareja, cada semana pagas tu parte de su alquiler o su hipoteca y de las facturas, de lo que llevas y, si no llega, del banco. "
                       "Si no te llega, lo paga tu pareja, pero se nota en la relación. Con la mitad, que es lo de serie, pagas la mitad; con una parte pequeña, una cuarta parte; "
                       "con nada, no pagas. Cuánto cuesta cada vivienda está en los datos. Solo jugando en solitario."),
                    depende=D("mudanza_pareja", cuando=lambda c: c["mudanza_pareja"] != "no")),
            si_no("tener_hijos", tr("Tener hijos"),
                  tr("Con sí, una pareja que vive junta puede tener hijos, igual si eres protagonista hombre o mujer y sea cual sea el sexo de tu pareja. Se decide entre los dos, "
                     "en la ficha de tu pareja: cada persona tiene su opinión según su carácter y cómo os va, y a veces lo saca ella. Por embarazo, con sus visitas al hospital y el "
                     "parto vivido allí por partes, o por adopción, que sirve a cualquier pareja: la solicitud en los servicios sociales del Ayuntamiento, la visita a casa, la espera "
                     "y conocer al niño o a la niña. El nombre lo eliges tú. Tu hijo crece de bebé a niño, adolescente y adulto; en casa le cuidas, le das de comer, juegas, le lees un "
                     "cuento, le llevas al colegio y le recoges, le llevas al médico y celebras su cumpleaños, y criar cuesta dinero cada semana. Si no le haces caso, lo nota, y tu pareja "
                     "también. Si os separáis, la custodia y la pensión de alimentos. Si en tu casa hay peligro por tu vida delictiva, intervienen los servicios sociales. Con no, que es "
                     "lo de serie, no hay hijos; si ya los tienes, quedan en pausa. En un servidor en línea no hay hijos.")),
            lista_p("familia_ritmo", tr("Ritmo de la familia"),
                    {"normal": tr("normal"), "rapido": tr("rápido, la mitad de días"), "lento": tr("lento, el doble de días")},
                    tr("Cuántos días del juego duran el embarazo, la espera de la adopción y cada etapa de tus hijos. Con normal, que es lo de serie, el embarazo dura unos nueve días, "
                       "un bebé lo es unos cuatro, la niñez unos diez y la adolescencia unos seis; luego es adulto. Con rápido, la mitad; con lento, el doble. Los días exactos están en los datos."),
                    depende=D("tener_hijos")),
            lista_p("familia_cuidados", tr("Cuánto te necesitan tus hijos"),
                    {"normal": tr("normal"), "poco": tr("poco, se apañan con menos"), "mucho": tr("mucho, te necesitan a menudo"), "nada": tr("nada, sin descuidos ni servicios sociales")},
                    tr("Cada día que vive contigo, tu hijo necesita que le cuides; si no, está triste, te quiere menos y tu pareja te lo reprocha. Con normal, que es lo de serie, basta con "
                       "estar a su lado cada día o dos; con poco, se apaña con menos; con mucho, te necesita más a menudo. Con nada, nunca le falta nada y los servicios sociales no "
                       "intervienen: los momentos con él siguen ahí, y criar sigue costando."),
                    depende=D("tener_hijos")),
            *ninera.opciones(lista_p, depende=D("tener_hijos")),      # la niñera y la guardería (1.8.5, issue 114)
            *instituto.opciones(lista_p, depende=D("tener_hijos")),   # el instituto y el permiso para salir de los adolescentes (issue 224)
            *ropa_hijos.opciones(si_no, depende=D("tener_hijos")),      # la ropa de tus hijos (1.8.5, issue 114)
            lista_p("hijos_noches", tr("Buscar un hijo en la noche con tu pareja"),
                    {"noches": tr("se decide en cada noche"), "aparte": tr("llega solo con los días")},
                    tr("Con el contenido para adultos y tener hijos activados. Con se decide en cada noche, que es lo de serie, al pasar la noche con tu pareja elegís antes de "
                       "empezar si intentáis tener un hijo o si usáis protección, que gasta un preservativo; si aún no lo habíais hablado, se lo puedes proponer allí mismo, y "
                       "tu pareja puede decir que no. El embarazo solo puede llegar tras una noche en la que lo intentasteis, y la noticia llega a medianoche. "
                       "Con llega solo con los días, como antes: basta con decidir buscar un bebé en la ficha de tu pareja, y cada medianoche hay una posibilidad. "
                       "Sin contenido para adultos, siempre es como llega solo con los días."),
                    depende=D("adultos", "tener_hijos", cuando=lambda c: c["adultos"] and c["tener_hijos"])),
            lista_p("salidas_hijos", tr("Salidas en familia"),
                    {"normal": tr("normal"), "tranquilas": tr("tranquilas, sin nada por el camino"), "movidas": tr("movidas, casi siempre pasa algo"), "no": tr("no")},
                    tr("Con tus hijos se sale como con la pareja: dar un paseo, ir al parque, al cine, comer fuera, a la feria, a un museo, a la bolera o a unas pistas, "
                       "cada plan para las edades que le van, y nunca de copas. Se sale con un hijo, desde su ficha, o con todos los que están hoy contigo, desde Tu familia; "
                       "tu pareja, si vive con vosotros, puede venir. Por el camino puede pasar algo en lo que decides tú. Cuesta lo suyo, lleva su tiempo y os acerca: "
                       "el cariño de tus hijos, la afinidad con tu pareja y cómo crecen. Con normal, que es lo de serie, a veces pasa algo por el camino; con tranquilas, "
                       "nunca; con movidas, casi siempre; con no, no hay salidas."),
                    depende=D("tener_hijos")),
            lista_p("hijos_adultos", tr("La vida de tus hijos adultos"),
                    {"normal": tr("normal"), "tranquila": tr("tranquila, menos problemas"), "agitada": tr("agitada, más problemas y cambios"), "no": tr("no, solo hablar")},
                    tr("Con un hijo o una hija ya mayor, además de hablar, sabes de su vida (estudios o trabajo, pareja y problemas), le aconsejas, pasáis un rato juntos y le "
                       "ayudas con dinero, con tus contactos o con un puesto en uno de tus negocios. Su vida avanza con los días, y el camino que coge depende de cómo le "
                       "criaste, de lo que te quiere y del azar. Con normal, que es lo de serie, cambia cada pocos días y a veces tiene problemas; con tranquila, menos "
                       "problemas y menos mal camino; con agitada, más, y cambia más deprisa; con no, solo se habla con él o con ella, como antes."),
                    depende=D("tener_hijos")),
            *aspecto_gente.opciones(lista_p),                     # cómo es la gente (issue 213)
            lista_p("social_por_ciudad", tr("Vida social: gente por conocer"),
                    {"localidad": tr("la de tu localidad"), "todas": tr("la de todas las localidades")},
                    tr("En la lista de Vida social del móvil, a quién aún no conoces. Con la de tu localidad, que es lo de serie, sale la gente "
                       "de la ciudad o el pueblo donde estás, y la primera opción de la lista, Ciudad y barrio, te deja mirar otra localidad o un "
                       "barrio. Con la de todas las localidades, sale toda la gente por conocer, como antes. Tus contactos, tu pareja y quien vive "
                       "contigo salen siempre, estés donde estés.")),   # PR 223
            si_no("red_social_movil", tr("La red social y la aplicación de citas del móvil"),
                  tr("Con sí, que es lo de serie, en el móvil está El Muelle, la red social de la ciudad: cotilleos, pistas de lo que pasa de verdad y lo que se dice de lo que has hecho; "
                     "publicas, ganas seguidores, fama o prestigio, y presumir de un delito lo lee también la policía. Y Brava Cita, para conocer gente: perfiles, coincidencias, "
                     "chat y quedar, que acaba en tu vida social (solo si hay relaciones, y lo atrevido solo con el contenido para adultos). Con no, nada de esto. En un servidor "
                     "en línea El Muelle solo se lee y no hay aplicación de citas.")),
            *muelle_gente.opciones(si_no, D),                     # lo que publican los tuyos (1.8.5, foro 979)
            lista_p("citas_vuelven", tr("Brava Cita: cuándo vuelven los perfiles que pasaste"),
                    {"normal": tr("a los pocos días"), "pronto": tr("al día siguiente"), "tarde": tr("al cabo de una semana"), "nunca": tr("nunca")},
                    tr("Los perfiles a los que dijiste No me interesa, o con los que no hubo coincidencia, vuelven a salir pasado un tiempo, por si cambias de idea o "
                       "la próxima vez sale bien. Con a los pocos días, que es lo de serie, a los tres días (el número está en los datos); con al día siguiente, al día "
                       "siguiente; con al cabo de una semana, a los siete días; con nunca, no vuelven. Los perfiles que te enseña cada día siguen siendo los que te atraen "
                       "y a los que puedes atraer."),
                    depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            lista_p("mascotas_perdidas", tr("Mascotas perdidas"),
                    {"normal": tr("de vez en cuando"), "a_menudo": tr("a menudo"), "poco": tr("pocas veces"), "nunca": tr("nunca")},
                    tr("Algunas mañanas alguien pide ayuda en El Muelle: se le ha perdido el gato o el perro por un barrio de la ciudad. En El Muelle, Se busca, aceptas "
                       "buscarlo: el GPS te lleva a donde lo vieron, y a partir de ahí se le encuentra por el oído, porque maúlla o ladra de vez en cuando en su sitio, o con "
                       "el Tabulador. Con Intro, a su lado, lo coges; a veces se asusta y se escapa unos metros. Si llevas a tu perro, avisa cuando lo huele. Luego se lo "
                       "llevas a quien lo perdió y te da la recompensa, y sube un poco tu prestigio. Si tardas más de un día, lo encuentra por su cuenta. Con de vez en "
                       "cuando, que es lo de serie, pasa algunos días; con a menudo, más; con pocas veces, menos; con nunca, no pasa. Necesita la red social del móvil. "
                       "En un servidor en línea no hay mascotas perdidas."),
                    depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            lista_p("perro_defensa", tr("Tu perro te defiende"),
                    {"guardianes": tr("solo los perros guardianes"), "todos": tr("todos los perros"), "no": tr("no")},
                    tr("En el menú de tu perro, con Mayúsculas Y, está la orden Ataca a quien me está agrediendo: se lanza contra quien te ataca cerca de ti, le muerde según "
                       "la fuerza de su raza, corre según su velocidad y le entorpece al disparar. A alguien de la calle solo lo derriba y lo espanta, y nunca va contra la policía. "
                       "Hace falta que lo hayas adiestrado y que se fíe de ti; cuanto más leal es su raza, menos confianza necesita. Con solo los perros guardianes, que es lo de "
                       "serie, lo hacen las razas de protección alta, como el pastor alemán, el rottweiler, el dóberman o el mastín; con todos los perros, cualquiera; con no, "
                       "ninguno, y la orden no sale.")),
            lista_p("perro_adiestramiento", tr("Adiestrar a tu perro"),
                    {"normal": tr("normal"), "rapido": tr("aprende deprisa"), "lento": tr("aprende despacio"), "sin": tr("no hace falta: ya sabe todas las órdenes")},
                    tr("En el menú de tu perro, Adiestrar es una sesión de una hora, unas pocas al día; en la protectora, el adiestrador da clases que enseñan más. Cada raza "
                       "aprende según su inteligencia, y con el adiestramiento aprende órdenes nuevas, como atacar a quien te agrede. Con normal, que es lo de serie, hacen falta "
                       "unas cuantas sesiones; con aprende deprisa, la mitad; con aprende despacio, el doble; con no hace falta, tu perro ya sabe todo desde que lo adoptas.")),
            lista_p("llevar_conocidos", tr("Quién te puede llevar en coche"),
                    {"amigos": tr("tu pareja y tus amistades"), "pareja": tr("solo tu pareja"), "conocidos": tr("cualquier conocido de tu vida social"), "no": tr("nadie")},
                    tr("En la ficha de una persona de Vida social le pides que te lleve a donde elijas, o al destino de tu GPS: en su coche (si estáis juntos, lo tiene aparcado "
                       "al lado; si no, viene a buscarte y toca el claxon) o en el tuyo (le das las llaves; tu coche tiene que estar cerca). Subes de pasajero con la F, "
                       "conduce el piloto del GPS y te da conversación por el camino. En el móvil o en su ficha le pides que pare o que te lleve a otro sitio; al bajarte se "
                       "despide. Puede decirte que no, según vuestra relación, la hora (de madrugada, cuesta más) y si te busca la policía. A quien no conoces no se le pide. "
                       "Con tu pareja y tus amistades, que es lo de serie, se lo puedes pedir a tu pareja y a quien tenga bastante confianza contigo; con solo tu pareja, "
                       "solo a ella; con cualquier conocido, también a quien tenga poca; con nadie, no se puede. Hace falta la vida sentimental. En un servidor en línea no existe."),
                    depende=SENTIMENTAL),
            lista_p("llevar_confianza", tr("La confianza que hace falta para que te lleven"),
                    {"normal": tr("normal"), "baja": tr("baja, te llevan antes"), "alta": tr("alta, cuesta más")},
                    tr("La relación que hace falta con alguien que no es tu pareja para pedirle que te lleve. Con normal, que es lo de serie, la que dicen los datos; con baja, "
                       "algo más de la mitad; con alta, la mitad más. Tu pareja siempre puede."),
                    depende=D("llevar_conocidos", cuando=lambda c: c["llevar_conocidos"] not in ("no", "pareja"))),
            lista_p("llevar_charla", tr("La charla cuando te llevan en coche"),
                    {"normal": tr("de vez en cuando"), "poca": tr("poca"), "mucha": tr("mucha"), "no": tr("en silencio")},
                    tr("Cada cuánto te da conversación quien te lleva: cómo le ha ido el día, la música, el tráfico, la ciudad de noche o la lluvia; tu pareja, además, sus "
                       "cosas. Con de vez en cuando, que es lo de serie, cada medio minuto o así; con poca, cada minuto y pico; con mucha, cada veinte segundos; en silencio, nada."),
                    depende=D("llevar_conocidos", cuando=lambda c: c["llevar_conocidos"] != "no")),
            *agresion_social.opciones(lista_p, SENTIMENTAL),      # si atacas a alguien de tu vida social (foro)
            si_no("prestar_coche", tr("Tu pareja te presta su coche"),
                  tr("Con sí, que es lo de serie, cuando la relación va muy en serio (mucha confianza y unas cuantas citas), en la ficha de tu pareja, en persona, le pides su "
                     "coche. Puede decir que sí o que no: según lo que os queréis, la hora y si la última vez se lo devolviste mal. Si dice que sí, te da las llaves y su coche "
                     "está aparcado al lado. No es tuyo: se lo devuelves en su ficha, con el coche cerca, antes del plazo. Si tiene golpes, está sin gasolina, llegas tarde o "
                     "con la policía detrás, se enfada y la relación baja; si está como lo dejó, os acerca. Si te lo roban o lo destrozas, se enfada mucho y le pagas buena "
                     "parte de lo que vale. Al revés, a veces te pide uno de los coches de tus garajes unos días. Hace falta la vida sentimental. En un servidor en línea no existe."),
                  depende=SENTIMENTAL),
            lista_p("prestar_coche_plazo", tr("Cuánto tiempo te deja su coche"),
                    {"normal": tr("medio día"), "corto": tr("unas horas"), "largo": tr("un día entero")},
                    tr("El plazo para devolverle el coche a tu pareja. Con medio día, que es lo de serie, diez horas del juego; con unas horas, cuatro; con un día entero, "
                       "veinticuatro. Dos horas antes te lo recuerda. Los números están en los datos."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            lista_p("prestar_coche_enfado", tr("Cuánto se enfada si le devuelves mal el coche"),
                    {"normal": tr("normal"), "suave": tr("poco"), "fuerte": tr("mucho")},
                    tr("Lo que baja la relación por cada cosa que no le gusta al devolverle el coche: golpes, sin gasolina, tarde o con la policía detrás, y si lo pierdes. "
                       "Con normal, que es lo de serie, lo de los datos; con poco, la mitad; con mucho, casi el doble."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            lista_p("prestar_coche_pide", tr("Tu pareja te pide tu coche"),
                    {"normal": tr("de vez en cuando"), "pocas": tr("pocas veces"), "a_menudo": tr("a menudo"), "nunca": tr("nunca")},
                    tr("A veces, a medianoche, tu pareja te escribe para pedirte uno de los coches de tus garajes unos días. Se lo dejas o no en su ficha, ese mismo día. "
                       "Dejárselo os acerca y te lo devuelve al garaje, casi siempre bien; decirle que no le sienta algo mal. Con de vez en cuando, que es lo de serie, alguna "
                       "vez al mes del juego; con pocas veces, menos; con a menudo, el doble; con nunca, no te lo pide."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            si_no("suenos_gente", tr("Los sueños de la gente"),
                  tr("Con sí, que es lo de serie, cada persona de tu vida social tiene sus sueños (tener su propio bar, una moto para ir a trabajar, estudiar, un viaje, quitarse "
                     "las deudas...). Cuando hay algo de confianza te lo cuenta, en su ficha, con lo que lleva ahorrado. Ahorra cada día y con el tiempo lo consigue sola; "
                     "pero la puedes ayudar: con dinero (una parte o todo lo que falta, o pagándole los estudios o el viaje), regalándole un negocio tuyo del tipo que pide "
                     "(como al cederlo: hace falta la opción de ceder negocios) o un vehículo de tus garajes. Decide ella si lo acepta, según su orgullo, lo que os queréis y lo "
                     "mucho que le das. Al cumplirse os acerca mucho, te sube el ánimo y el prestigio, su ficha lo cuenta y, si le diste un negocio, al entrar te saluda y te "
                     "invita. Luego tiene otro sueño. Hace falta la vida sentimental. En un servidor en línea no existe."),
                  depende=SENTIMENTAL),
            lista_p("suenos_orgullo", tr("Lo que les cuesta aceptar tu ayuda"),
                    {"normal": tr("normal"), "facil": tr("poco, la aceptan casi siempre"), "dificil": tr("mucho, son muy orgullosos")},
                    tr("Cuánto pesa el orgullo de cada cual al ofrecerle ayuda para su sueño. Siempre cuesta menos cuanto más os queréis y si es tu pareja, y más cuanto más le "
                       "das. Con normal, que es lo de serie, lo de los datos; con poco, menos de la mitad; con mucho, la mitad más."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            lista_p("suenos_plazo", tr("Cuánto tarda en cumplirse un sueño pagado"),
                    {"unos_dias": tr("unos días"), "al_momento": tr("al momento"), "una_semana": tr("una semana")},
                    tr("Cuando le das todo el dinero que le falta para su sueño, lo que tarda en hacerse realidad. Con unos días, que es lo de serie, de dos a cuatro días del juego "
                       "de papeleo y preparativos, y luego te escribe para contártelo; con una semana, siete; con al momento, se cumple en el acto, como antes. "
                       "Si se lo das sin estar con esa persona, es una transferencia, y lo que te dice llega por el móvil. Los días exactos están en los datos."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            lista_p("suenos_nuevos", tr("Cada cuánto tienen un sueño nuevo"),
                    {"normal": tr("a los pocos días"), "rapido": tr("enseguida"), "lento": tr("al cabo de un mes"), "nunca": tr("nunca, un sueño por persona")},
                    tr("Cuando alguien cumple su sueño, al cabo de un tiempo tiene otro, a corto o a largo plazo. Con a los pocos días, que es lo de serie, doce días del juego; "
                       "con enseguida, cuatro; con al cabo de un mes, treinta; con nunca, no tiene más."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            si_no("dormir_calle", tr("Dormir en la calle"),
                  tr("Con sí, que es lo de serie, en el móvil, Dormir aquí, cuando no tienes casa o no llegas: pasas la noche o echas una cabezada donde estés. El sitio sale "
                     "de lo que tienes cerca: el asiento de atrás de tu coche (parado), el cajero de un banco, un portal, los escalones de una iglesia, la arena de la playa o un "
                     "banco de la calle; cada uno abriga y deja descansar a su manera, y nunca como una cama. Al despertar, según el sitio, el barrio (los de una banda, más), "
                     "la hora, el tiempo y el riesgo de la opción, te pueden vaciar los bolsillos, despertar la policía (una multa o que circules; si te buscan, te detienen) "
                     "o calar la lluvia o el frío del invierno, que bajan la salud y el ánimo; y a veces alguien te deja una manta. Con no, solo se duerme en casa, en un hotel "
                     "o en la cárcel. En un servidor en línea no se puede: el reloj es de todos.")),
            lista_p("dormir_calle_riesgo", tr("El riesgo de dormir en la calle"),
                    {"normal": tr("normal"), "bajo": tr("bajo"), "alto": tr("alto")},
                    tr("Cuánto más o menos fácil es que te roben o te despierte la policía al dormir en la calle. Con normal, que es lo de serie, lo de los datos; con bajo, "
                       "la mitad; con alto, casi el doble. La lluvia, el frío y la manta no cambian."),
                    depende=D("dormir_calle", cuando=lambda c: c["dormir_calle"])),
            lista_p("dormir_calle_donde", tr("Dónde se puede dormir fuera de casa"),
                    {"todo": tr("en la calle y en tu coche"), "calle": tr("solo en la calle"), "coche": tr("solo en tu coche")},
                    tr("Con en la calle y en tu coche, que es lo de serie, donde estés: si estás dentro de un coche tuyo parado, en el asiento de atrás; si no, en la calle. "
                       "Con solo en la calle, en el coche no. Con solo en tu coche, hay que estar dentro de un coche tuyo parado."),
                    depende=D("dormir_calle", cuando=lambda c: c["dormir_calle"])),
            lista_p("voces_interiores", tr("Voces interiores"),
                    {"clave": tr("en momentos clave"), "siempre": tr("siempre"), "no": tr("no")},
                    tr("Voces de tu cabeza, cada una ligada a una habilidad o a un rasgo tuyo: la de la calle (tu fama), la del miedo (tu estrés), la del corazón (tus hijos "
                       "y tu pareja), la de la conciencia (tu prestigio) y la del pulso (tu puntería). Se anuncian con su sonido suave y su nombre. Al hablar con alguien de la "
                       "calle, a veces esconde algo (miente, lleva algo en el bolsillo, está triste, en un apuro o nerviosa): la voz que lo nota lo susurra y, si es fuerte en ti, "
                       "aparece en la conversación una respuesta más con efecto de verdad. También hablan con la policía detrás, en un tiroteo, en una cita, con tus hijos y en una "
                       "crisis. Y las ideas que surgen de lo vivido se hacen tuyas en el móvil, en Pensamientos: tardan unos días y dejan una ventaja y un lastre. Con en momentos "
                       "clave, que es lo de serie, hablan de vez en cuando; con siempre, más a menudo; con no, ni voces ni pensamientos. En un servidor en línea no hay voces.")),
            lista_p("estres", tr("Estrés"),
                    {"suave": tr("suave"), "fuerte": tr("fuerte"), "no": tr("no")},
                    tr("El estrés sube con lo duro (tiros, persecuciones, detenciones, la cárcel, una ruptura, un funeral, las facturas) y baja con el tiempo, la familia y los "
                       "desahogos: una copa, el gimnasio, la iglesia, una cita. No se dice con números: se oye en un latido y una respiración sutiles y en frases. Si pasa de "
                       "cierto punto, llega una crisis y eliges cómo afrontarla: una copa, el gimnasio, la iglesia, llamar a alguien, salir al mar o pedir hora en terapia, en "
                       "la Clínica La Colina. Lo que eliges a menudo se queda como hábito, con su ventaja y su lastre. Una crisis puede dejarte las manos temblando (apuntas peor "
                       "unos días), insomnio o, a veces, sangre fría. Con suave, que es lo de serie, sube despacio; con fuerte, más deprisa; con no, no hay estrés. En un servidor "
                       "en línea no hay estrés.")),
            si_no("diario_personal", tr("Diario personal"),
                  tr("Con sí, que es lo de serie, cada noche se escribe solo una entrada en tu diario, con lo que piensas de tu día: cambia de tono con tu estrés, tu fama, "
                     "tu pareja, tus hijos y lo que ha pasado. Se lee en el móvil, por días. Con no, no se escribe. En un servidor en línea no hay diario.")),
            si_no("gustos_cumples", tr("Gustos y cumpleaños"),
                  tr("Con sí, que es lo de serie, cada amistad y cada persona de tu vida social tiene gustos y disgustos que descubres hablando, y su cumpleaños, que se avisa "
                     "la víspera. En el móvil, Gustos y cumpleaños de tu gente. Regalar lo que le gusta vale el doble, y en su cumpleaños, mucho más; lo que no soporta, resta. "
                     "En su ficha, Hablarle de algo: una chispa si le encanta, un frenazo si no. Con no, nada de esto. En un servidor en línea no hay gustos ni cumpleaños.")),
            lista_p("ropa_olor", tr("Ropa sucia y olor"),
                    {"suave": tr("suave"), "realista": tr("realista"), "no": tr("no")},
                    tr("La ropa que llevas se mancha (barro al andar por el campo con lluvia, grasa en el taller, sangre de cerca, comida) y se gasta con los días. La gente "
                       "lo comenta y te coge menos confianza, y, en realista, una mancha de sangre puede delatarte ante un policía cercano. Se lava en casa, con Poner la lavadora, o en la "
                       "Lavandería Burbuja, pagando. Con la vida realista y oliendo mal, en un paso de sigilo los vigilantes te huelen antes de descubrirte, salvo con perfume, "
                       "que venden en la droguería del súper y sube el trato unas horas. Con suave, que es lo de serie, se mancha y se gasta la mitad; con realista, del todo; "
                       "con no, la ropa no se mancha. En un servidor en línea no cuenta.")),
            *VSG.opciones(lista_p, D),      # la sangre de tu ropa ante la policía: la tuya o la de servicio se explica (foro)
            *joyas_puestas.opciones(lista_p),      # las joyas que llevas y tu elegancia (1.8.5, foro 1012)
            lista_p("envejecer", tr("Envejecer"),
                    {"despacio": tr("despacio"), "normal": tr("normal"), "no": tr("no")},
                    tr("Tu protagonista cumple años con los días: despacio, que es lo de serie, uno cada {a} días; normal, uno cada {b}; con no, no envejece. Con la edad "
                       "llegan frases y efectos suaves (a partir de los {m}, algo más despacio a pie), que nunca impiden jugar. Tu edad se oye en el móvil, en Cómo estás. "
                       "En un servidor en línea no se envejece.").format(a=VSG.AJV.entero("despacio_dias"), b=VSG.AJV.entero("normal_dias"), m=VSG.AJV.entero("mayor"))),
            si_no("muerte_permanente", tr("Muerte permanente"),
                  tr("Con no, que es lo de serie, al morir despiertas en el hospital, como siempre. Con sí, la muerte es para siempre: se lee tu testamento, que se hace en "
                     "la notaría, junto al Ayuntamiento, y sigues jugando como tu hija o tu hijo adulto, o como quien elegiste para seguir tu historia, con el apellido, lo "
                     "que te dejó, las deudas y los enemigos. Quien hereda es otra persona: empieza con su propia salud, su edad y su aspecto, sin las heridas, las "
                     "adicciones ni los antecedentes de quien murió, y deja de estar por la ciudad como alguien aparte; quien murió queda como recuerdo y se vive el duelo "
                     "unos días. Si no hay nadie, la partida acaba con el resumen de tu vida. En un servidor en línea no hay muerte permanente."),
                  al_cambiar=lambda: app.decir(tr("Atención: muerte permanente activada. Si mueres, no despiertas en el hospital: sigue tu heredero o, si no hay "
                                                   "nadie, la partida termina para siempre.") if cfg["muerte_permanente"] else
                                               tr("Muerte permanente desactivada: al morir, despiertas en el hospital."), True)),
            lista_p("muerte_permanente_relevo", tr("Al morir con muerte permanente"),
                    {"preguntar": tr("preguntar"), "heredero": tr("seguir con el heredero")},
                    tr("Qué pasa al morir con la muerte permanente. Con preguntar, que es lo de serie, tras la lectura del testamento eliges en un menú quién sigue tu historia: cada hija o hijo mayor de edad, tu pareja o, si no hay hijos mayores, tus hermanos adultos, cada uno con su nombre, lo que es de ti, si es hombre o mujer y su edad; "
                       "o empezar una partida nueva o terminar aquí con el resumen de tu vida. Escape sigue con el primero de la lista: quien dice tu testamento o, si no, el mayor. Los demás hijos pasan a ser hermanos de quien sigue, no sus hijos. Con seguir con el heredero, la historia sigue "
                       "directamente con ese primero, sin preguntar, como antes; si no hay nadie, la partida termina con el resumen de tu vida."),
                    depende=D("muerte_permanente", cuando=lambda c: c["muerte_permanente"])),
            si_no("fans_prensa", tr("Fans y prensa del corazón"),
                  tr("Con sí, que es lo de serie, cuando tienes muchos seguidores en El Muelle hay gente que te para por la calle para hacerse una foto o pedirte un "
                     "autógrafo, y la prensa del corazón publica en El Muelle titulares de tus citas. Con no, nada de esto. Necesita la red social del móvil. En un servidor "
                     "en línea no hay fans."),
                  depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            si_no("trabajos_mundo", tr("Trabajos de la mina, el campo y el ferry"),
                  tr("Con sí, que es lo de serie, se trabaja donde el mundo ya lo cuenta. En la Mina La Esperanza de Monteferro, turnos de mañana, tarde y noche: la jaula, las galerías de oído, "
                  "los barrenos, la pega, el pico y las vagonetas, con el entibado que cruje, el grisú, el cansancio y los accidentes; es el trabajo mejor pagado, y mejora cuando la mina pasa a la cooperativa de los mineros. "
                  "En la cooperativa de Villaseca, los jornales del tío Anselmo según la estación y el tiempo (arar y cosechar con el tractor, varear la aceituna, vendimiar y cargar sacos) "
                  "y una parcela alquilada para sembrar, cuidar y vender tu cosecha. Y el ferry a Isla Tortuga: billete y travesía de pasajero, de marinero o, con la licencia, de patrón. "
                  "Cada sitio tiene su contrato fijo. Con no, la mina, la cooperativa y la terminal del ferry son lo que eran. En un servidor en línea solo se viaja en el ferry de pasajero.")),
            si_no("vida_talleres", tr("El oficio de mecánico y tu taller"),
                  tr("Con sí, que es lo de serie, en los talleres se trabaja de mecánico jugando el turno: los coches llegan de uno en uno, el cliente cuenta la avería con sus palabras "
                  "y la encuentras tú, de oído (arrancando, en una prueba por la calle), con la máquina de diagnosis o mirando; la reparación se hace paso a paso, con el elevador "
                  "y la herramienta y la pieza buenas, elegidas de oído; entre coches hay teléfono, pedidos y compañeros; y clientes con prisa, tacaños, desconfiados, mayores o "
                  "pandilleros. Paga base y prima, un contrato fijo de los talleres, y tu mano con la mecánica sube y abarata tus reparaciones. La grúa trae coches averiados "
                  "de la carretera. En tu propio taller, el dinero es tuyo: mecánicos, máquinas, piezas, precios y fama, tus mejoras de tuneo montadas por ti, coches restaurados "
                  "y, de noche, el desguace clandestino con su riesgo de redada. El turno rápido de ayudante sigue estando. Con no, los talleres son lo que eran. En un servidor "
                  "en línea se trabaja de mecánico con su nómina, pero tu propio taller es solo sin conexión.")),
            si_no("taller_avisos", tr("Avisos de avería de otros jugadores, de mecánico"),
                  tr("Solo en un servidor en línea de la versión 1.8.1 o posterior. Con sí, que es lo de serie, mientras estás de turno en un taller o trabajando con la grúa te "
                  "llegan, con su sonido, los avisos de los jugadores que piden un mecánico desde el móvil con el coche averiado: aceptas uno con la A en el taller o desde el móvil, "
                  "en Servicios, el GPS te lleva hasta el coche y allí lo arreglas o lo remolcas a un taller, y el servidor te paga. Con no, no te llegan; los coches de otros "
                  "jugadores que llegan a tu taller y trabajar junto a otro mecánico siguen igual.")),
            lista_p("taller_formas", tr("Más formas de trabajar de mecánico"),
                    {"todas": tr("todas"), "de_dia": tr("todas menos la noche"), "solo_turno": tr("solo el turno de siempre")},
                    tr("Con todas, que es lo de serie, en un taller ajeno, además del turno de siempre, hay medio turno (pocos coches y media paga), horas extra con la O al "
                       "acabar los coches (uno más, pagado aparte, si no estás muy cansad[o|a]), turno de noche en los talleres que abren de noche (menos coches, mejor paga y "
                       "averías urgentes, y la grúa de guardia, que de noche paga más) y trabajos sueltos sin turno, cobrados por trabajo. Con tu propia caja de herramientas, "
                       "las llamadas al móvil para ir a domicilio y las chapuzas de los vecinos. Con todas menos la noche, igual pero sin turno de noche ni guardias. Con solo "
                       "el turno de siempre, nada de esto, como en versiones anteriores. En un servidor en línea funciona igual y el servidor comprueba la paga."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"])),
            lista_p("taller_domicilio", tr("Llamadas de mecánico a domicilio"),
                    {"normal": tr("normales"), "a_menudo": tr("a menudo"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Con tu caja de herramientas comprada, te llaman al móvil para ir a domicilio: un coche que no arranca en un aparcamiento, una batería en la carretera "
                       "de la playa, un tractor atascado en el barro. Vas con una furgoneta y solo trabajas con lo que llevas en tu caja. Con normales, que es lo de serie, "
                       "de vez en cuando; con a menudo, el doble; con pocas, alguna; con nunca, no te llaman."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            lista_p("taller_chapuzas", tr("Chapuzas de los vecinos"),
                    {"normal": tr("normales"), "a_menudo": tr("a menudo"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Con tu caja de herramientas, los vecinos te piden arreglos pequeños, más baratos que en un taller y cobrados en mano. Bien hechos te dan prestigio en "
                       "el barrio; si los fastidias, se sabe. Con normales, que es lo de serie, de vez en cuando; con a menudo, el doble; con pocas, alguna; con nunca, ninguna."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            lista_p("taller_orden", tr("Orden de las herramientas en el taller"),
                    {"normal": tr("normal"), "estricto": tr("estricto"), "relajado": tr("relajado"), "no": tr("no cuenta")},
                    tr("Al acabar el turno el jefe revisa el banco: lo que queda fuera de su sitio, o una herramienta olvidada dentro del motor, baja la nota, una herramienta "
                       "perdida se descuenta de la paga y tenerlo todo en orden da un plus. Con la G devuelves la herramienta de la mano a su sitio y con la B la dejas o la "
                       "coges del banco. Con normal, que es lo de serie, así; con estricto, lo de fuera pesa más; con relajado, menos; con no cuenta, el jefe no revisa nada "
                       "y las herramientas no se quedan en el banco."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"])),
            lista_p("taller_desgaste", tr("Desgaste de las herramientas de tu caja"),
                    {"normal": tr("normal"), "rapido": tr("rápido"), "lento": tr("lento"), "no": tr("no se gastan")},
                    tr("Las herramientas que compras para tu caja se gastan con el uso y acaban rompiéndose; las de gama mejor aguantan más y ahorran tiempo. Avisa cuando a "
                       "una le queda poco. Con normal, que es lo de serie, así; con rápido, duran la mitad; con lento, el doble; con no se gastan, duran siempre."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            lista_p("taller_pista", tr("En el taller, decir la herramienta de cada paso"),
                    {"aprendiz": tr("mientras aprendes"), "siempre": tr("siempre"), "nunca": tr("nunca")},
                    tr("Al reparar un coche, el juego dice con qué herramienta se hace el trabajo: al empezar, en cada paso (también con Tab), al equivocarte de herramienta, "
                       "y en la estantería marca la que necesitas ahora. Con mientras aprendes, que es lo de serie, te lo dice entero mientras tu mano con la mecánica es poca; "
                       "con más práctica solo te da una pista, para qué sirve la herramienta; y de oficial ya no te dice nada, como a quien se sabe el oficio. Con siempre, "
                       "te lo dice entero siempre; con nunca, como antes: lo averiguas tú."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"])),
            *taller_restaurar.opciones(si_no, D),        # el encargado de tu concesionario vende los coches restaurados
            si_no("mercado_negro", tr("Mercado negro: encargos de suministro, receptadores y reventa por barrio"),
                  tr("Con sí, que es lo de serie, en el móvil hay una sección Mercado negro. Cada día, unos contactos piden una cantidad de una mercancía con un plazo: tú decides si asaltas "
                     "el local que la guarda, si la compras o si la produces en un sitio tuyo, y la entregas en persona. Tras unos cuantos coches robados te llaman los receptadores: "
                     "cada desguace busca hoy unos modelos y paga una prima por ellos. Y lo que se paga por la mercancía cambia cada día y en cada barrio, también lo de las sustancias "
                     "con el contenido para adultos. Con no, nada de esto aparece y los precios son los de siempre. En un servidor en línea no hay mercado negro: el dinero lo arbitra el servidor.")),
            lista_p("precios_receptador", tr("Precios del receptador"),
                    {"semana": tr("con su semana"), "fijos": tr("fijos")},
                    tr("Con su semana, que es lo de serie, cada receptador (cada desguace y lo que se paga por la mercancía en cada barrio) sigue un patrón semanal que no se "
                       "dice: unas semanas paga al azar, otras va bajando y otras tiene un pico, pequeño o grande. El de la semana que viene depende del de esta, así que se "
                       "aprende; y por los rumores de la calle, la peluquería, el taxi o El Muelle te enteras de qué días paga más. Lo que has oído sale en el móvil, en Mercado "
                       "negro. Con fijos, los precios cambian cada día como antes, sin forma. Necesita el mercado negro. En un servidor en línea no hay mercado negro."),
                    depende="mercado_negro"),
            si_no("localizador_receptadores", tr("Localizador de los coches que buscan los receptadores"),
                  tr("Con sí, que es lo de serie, en el móvil, en Mercado negro, Receptadores, Intro sobre un modelo por el que pagan una prima marca en el GPS el más "
                     "cercano que esté aparcado y libre en tu localidad. Si solo lo hay en otra, el GPS te lleva a la estación de tren, o a la de autobuses si no hay tren, y "
                     "te dice la localidad; si allí se llega por mar o por aire, solo te la dice. No se puede durante una misión. Con no, la lista solo informa y tienes que "
                     "buscarlos tú por la calle. Necesita el mercado negro. En un servidor en línea no hay mercado negro."),
                  depende="mercado_negro"),
            si_no("ceder_negocios", tr("Poder ceder tus negocios y devolverlos a como estaban"),
                  tr("Con sí, que es lo de serie, en el menú de cada negocio tuyo (comprado, tomado o del crimen) aparece Ceder el negocio: renuncias a él sin desmantelarlo, "
                  "con su gente en sus puestos y tus mejoras, y vuelve a su dueño de antes, a la banda de antes o a quienes lo llevan. Dejas de cobrarlo y de pagar impuestos por él; "
                  "a cambio ganas prestigio y fama en la calle, la gente lo recuerda y, si lo llevaste el tiempo suficiente, te pagan por la marca que dejaste. "
                  "En un servidor en línea vuelve a estar en venta, sin dinero, y el prestigio sale de cuánto tiempo fue tuyo allí. Con no, no aparece.")),
            si_no("coches_a_la_vista", tr("Coches aparcados con algo dentro"),
                  tr("Con sí, que es lo de serie, en algunos coches aparcados se ve algo de valor desde la ventanilla, como un portátil o una cámara, que te llevas si robas el coche "
                     "o rompiendo la ventanilla; alguno tiene la puerta sin el seguro echado, y otros algún golpe. Cada plaza cambia cada día. Mirar por la ventanilla, con Mayúsculas I, "
                     "dice además el modelo, el color, cómo está y si tiene alarma, con esta opción o sin ella. Con no, los coches aparcados son como antes. En un servidor en línea "
                     "no hay nada que coger dentro.")),
            si_no("espectaculos", tr("Teatro y conciertos"),
                  tr("Con sí, que es lo de serie, en el Teatro Principal de San Lucero, el Cine Avenida, el Cine de verano, el Cine Minero y la Taberna La Sirena hay cartelera: "
                  "comedia, drama y musical; conciertos de pop, rock, flamenco, música clásica y ópera, cada uno sus días y a su hora. En la taquilla compras la entrada para ti o también para tu "
                  "pareja, quien va contigo o un amigo, y la función se vive por partes y con sonido: el público, el telón o la orquesta que afina, cada parte con su música, las "
                  "risas o los aplausos, el intermedio y el final, con la ovación y a veces un bis. Intro adelanta, N repite, Tabulador dice el momento y Escape sale. Sube el ánimo "
                  "y acerca a quien va contigo. Ir al teatro y a un concierto son además planes de Vida social: se queda para una función de la cartelera y cuenta como una cita. "
                  "Con no, los cines ponen su película como siempre. En un servidor en línea la entrada es gratis.")),
            si_no("vida_estadio", tr("El estadio y el Atlético Bravo"),
                  tr("Con sí, que es lo de serie, el Atlético Bravo juega su liga: una jornada cada pocos días, con su clasificación, y al final de la temporada los primeros "
                     "suben de categoría y los últimos bajan. Los partidos de casa se viven en el Estadio Municipal, por partes y con su sonido (el público, los cánticos, "
                     "el silbato y los goles), solo o con tu pareja o un amigo; los de fuera se oyen por la radio en una casa de apuestas. Se apuesta al resultado en la "
                     "taquilla o en una casa de apuestas, y la radio y el periódico cuentan cómo va el equipo. Con no, el estadio es un monumento, como antes. "
                     "En un servidor en línea de la versión 1.8.1 o posterior la temporada la lleva el servidor, la misma para todos, y las apuestas las cobra y "
                     "las paga él; en uno anterior la entrada es gratis y no se apuesta.")),
            *grada.opciones(si_no, lista_p, D),      # la grada: los sonidos de cada lado, la ropa del equipo, la vuvuzela y las broncas
            si_no("vida_universidad", tr("La universidad"),
                  tr("Con sí, que es lo de serie, en la Universidad de San Lucero te matriculas en una carrera (empresa, ingeniería, enfermería, derecho o turismo), vas a "
                     "clase, estudias y te examinas, con compañeros, becas y alguna fiesta. El grado cuenta como los títulos de academia a los que equivale, paga más en su "
                     "contrato fijo, acerca los ascensos y abre trabajos de titulado en la Oficina de empleo. Con no, la universidad es un monumento, como antes, y los "
                     "grados que tengas no cuentan. En un servidor en línea de la versión 1.8.1 o posterior se estudia igual y tu progreso va con tu personaje; "
                     "en uno anterior no hay matrícula ni clases.")),
            lista_p("lecciones_clase", tr("Lecciones por clase en la universidad"),
                    {2: tr("dos"), 3: tr("tres"), 4: tr("cuatro")},
                    tr("Cuántas lecciones explica el profesor en cada clase de la universidad. Cada asignatura tiene sus propios temas y no se repite ninguno hasta "
                       "haberlos oído todos. Con tres, que es lo de serie, la clase dura lo de siempre; con cuatro, se escucha más; con dos, va más deprisa."),
                    depende=D("vida_universidad")),
            lista_p("combates_gimnasio", tr("Lo que dan los combates del gimnasio"),
                    {"deporte": tr("deporte: prestigio y forma física"), "calle": tr("fama en la calle, como antes")},
                    tr("El boxeo y las artes marciales mixtas del gimnasio son deporte reglado: con guantes, árbitro y médico, en el ring del club. Con deporte, que es lo de "
                       "serie, ganar da reconocimiento entre los vecinos y forma física, no fama en la calle, que es de las peleas sin reglas de las misiones y los mods. "
                       "Con fama en la calle, como antes de la versión 1.8.4. El premio en dinero es igual con las dos.")),
            si_no("vida_biblioteca", tr("La biblioteca"),
                  tr("Con sí, que es lo de serie, en la Biblioteca Municipal se escuchan audiolibros por capítulos, leídos por el lector de pantalla, que pasan el rato y suben "
                     "el ánimo; y se estudian libros que se notan en el juego: mecánica, cocina, primeros auxilios, idiomas, pesca y conducción. Con el carné, gratis, te "
                     "llevas libros en préstamo y los escuchas desde el móvil; si los devuelves tarde, multa. Con no, la biblioteca es un monumento, como antes, y lo "
                     "aprendido en los libros no cuenta. En un servidor en línea de la versión 1.8.1 o posterior hay carné, préstamos y multas como sin conexión; "
                     "en uno anterior solo se escucha y se estudia en la sala.")),
            si_no("vida_museos", tr("Los museos y el cementerio"),
                  tr("Con sí, que es lo de serie, el Museo del Mar y el Museo de la Ciencia se visitan sala por sala con su audioguía, con el planetario y con quien vaya "
                  "contigo, como una cita; en la sala del pirata Tuerto hay pistas de su tesoro; se puede trabajar de conservador, con visitas guiadas, conservación, "
                  "guardias de noche, exposiciones, tasaciones y ascensos; lo que encuentras buceando se dona o se vende al museo; y en el Cementerio de la Alameda "
                  "está la tumba de tu padre, con sus flores y sus recuerdos, que llegan según avanza la historia. Para quien va por el lado oscuro, un golpe al museo "
                  "con ayuda desde dentro. Con no, son monumentos, como antes. En un servidor en línea se visitan sin pagar; en uno de la versión 1.8.1 o posterior "
                  "se trabaja de conservador y se vende al museo, pero el golpe es solo sin conexión.")),
            si_no("vida_iglesias", tr("La vida en las iglesias"),
                  tr("Con sí, que es lo de serie, en las iglesias se entra: la misa a sus horas, más los domingos, vivida por partes y con su sonido (las campanas, el órgano, "
                  "las lecturas, la homilía, la colecta, la paz, la comunión y la bendición); la confesión, que cuenta lo que de verdad has hecho y nunca te denuncia; "
                  "velas, rezos y donativos; las fiestas del patrón con su procesión por las calles; el coro; los bautizos y funerales de los vecinos; y la boda por la iglesia "
                  "si estáis prometidos. Para quien va por el lado oscuro, forzar el cepillo y una congregación de puerta abierta que blanquea donativos. "
                  "Con no, las iglesias son monumentos con su campana, como antes. En un servidor en línea no hay colecta, donativos, boda, cepillo ni congregación.")),
            si_no("boda_iglesia_casados", tr("Boda por la iglesia también para quien ya está casado por lo civil"),
                  tr("Con sí, que es lo de serie, si os casasteis con la boda sencilla podéis celebrar después vuestra boda religiosa: se habla con el sacerdote de cualquier iglesia, "
                  "se fija el día y se vive con su ceremonia aparte, la entrada, la homilía, los votos y los anillos. Seguís casados como estabais; sube el ánimo y la relación. "
                  "Con no, quien ya está casado no puede, como antes.")),
            lista_p("confesion_misa", tr("Confesarte cuando está a punto de empezar la misa"),
                    {"esperar": tr("el sacerdote te pide que vuelvas al terminar"), "libre": tr("te confiesa igual")},
                    tr("La confesión lleva su rato. Con el sacerdote te pide que vuelvas al terminar, que es lo de serie, si la misa está a punto de empezar o ya ha "
                       "empezado, el sacerdote te dice que ahora no puede y que vuelvas después: así no te quedas sin misa. Cuánto antes, está en los datos. Con te "
                       "confiesa igual, como antes: te confiesas y, si al salir ya ha empezado, te has perdido la misa."),
                    depende=D("vida_iglesias", cuando=lambda c: c["vida_iglesias"])),
        ], tr("Ser buena persona, delincuente o las dos cosas: cuánto pesan el prestigio y la fama, los impuestos, los antecedentes y las relaciones.")),
        seccion(tr("Tu banda, tu armero y tu taller de armas"), [
            *arsenal_banda.opciones(lista_p, D),
            *taller_modelos.opciones(lista_p),
            *arsenal_red.opciones(si_no),                 # en un servidor: el taller de la banda de jugadores y los golpes grandes (issue 171)
            *golpes_red.opciones(lista_p),
            *ascensos.opciones(lista_p),
            *sedes_banda.opciones(lista_p, D),
            *coaliciones.opciones(lista_p, si_no, D),       # las bandas que se alían contra ti cuantos más barrios tienes
            *asociacion_bandas.opciones(lista_p, si_no, D),  # la asociación de bandas: cuota, congresos, acuerdos y el fondo para la policía
            *banda_negocios.opciones(lista_p),
            *banda_viva.opciones(lista_p, si_no),         # una banda viva y sus tareas nuevas (issue 139)
            *banda_encargos.opciones(lista_p, si_no),     # mandar a los tuyos a un encargo por su cuenta
            *banda_chofer.opciones(si_no),
            *banda_romance.opciones(si_no),
        ], tr("El armero de tu banda y el arma de cada uno, el taller de armas por modelos, los que esperan un ascenso que no cabe y las sedes de la banda en el mapa.")),
        seccion(tr("Golpes, oficios y encargos"), golpes_oficios.opciones(lista_p, si_no, D),
                tr("Preparar el golpe escuchando, disfraces y uniformes, duelos a navaja, el detective privado, los sitios abandonados, el fraude al seguro, "
                   "los recados de los vecinos, los rituales del oficio, las asignaturas sueltas y las carreras ilegales.")),
        seccion(tr("La alcaldía: ser alcalde o alcaldesa"), alcaldia.opciones(lista_p, si_no, D) + [decisiones_pendientes.opcion_confirmar(si_no, D)],
                tr("Presentarte a las elecciones de cualquier localidad y gobernarla: la campaña, el despacho, el presupuesto, el pleno, las obras, las crisis, "
                   "la corrupción y tomar el ayuntamiento sin elecciones. Cuánto cuesta la campaña, cada cuánto hay crisis y asuntos, y el riesgo de la corrupción.")),
        seccion(tr("Las épocas: viajar en el tiempo"), epocas.opciones(lista_p, si_no, D),
                tr("Para las localidades de otra época, como New Calder en 1929: lo que llevas encima al cruzar, lo que dice la gente de lo que no es de su época, "
                   "lo que pagan los coleccionistas en el presente y lo que te cuenta el diario al llegar.")),
        seccion(tr("Modo constructor: construir lo tuyo"), constructor.opciones(lista_p, si_no, D) + casa_encargo.opciones(si_no, D),
                tr("Comprar o alquilar una parcela, dibujar el plano de oído, el permiso de obra y el inspector, construir con una constructora, con obreros o con tus manos, "
                   "y usar lo construido: vivir, alquilar pisos, abrir un negocio o esconder a tu banda. Cuánto viene el inspector, lo que tardan las obras y los precios.")),
        seccion(tr("El móvil y el portátil"), portatil.opciones(lista_p, si_no, D) + [decisiones_pendientes.opcion_movil(si_no)],
                tr("Qué aplicaciones van en el móvil y cuáles en el ordenador portátil al empezar, la batería del portátil y si te lo pueden robar.")),
        seccion(tr("Juegos de mesa, karaoke y torneos"), [
            si_no("mesa_brisca", tr("Brisca"),
                  tr("Con sí, que es lo de serie, en los bares, las tabernas y los casinos se juega a la brisca, a dos o a cuatro por parejas, y en casa con tu familia. "
                     "Es de baraja española: tres cartas, la muestra que dice el triunfo y gana quien pasa de sesenta puntos. Con no, la brisca no sale.")),
            si_no("mesa_tute", tr("Tute"),
                  tr("Con sí, que es lo de serie, se juega al tute a dos en los bares, las tabernas, los casinos y en casa, con sus cantes de veinte y de cuarenta y el arrastre al acabarse el mazo. "
                     "Con no, el tute no sale.")),
            si_no("mesa_mus", tr("Mus"),
                  tr("Con sí, que es lo de serie, se juega al mus a cuatro, por parejas, en los bares, las tabernas y los casinos: el mus, la grande, la chica, los pares, el juego, "
                     "los envites y el órdago. Con no, el mus no sale.")),
            si_no("mesa_parchis", tr("Parchís"),
                  tr("Con sí, que es lo de serie, se juega al parchís, de dos a cuatro, en los bares, los casinos y en casa: el dado, comer, las barreras y la meta. Con no, el parchís no sale.")),
            si_no("mesa_ajedrez", tr("Ajedrez"),
                  tr("Con sí, que es lo de serie, se juega al ajedrez en los casinos, las tabernas y en casa, con el tablero recorrido de oído con las flechas y cada jugada dicha, "
                     "como caballo de g1 a f3. Con no, el ajedrez no sale.")),
            *casino_juegos.opciones(lista_p, si_no, D),
            lista_p("mesa_dificultad", tr("Nivel de los rivales de mesa"),
                    {"rival": tr("el de cada rival"), "facil": tr("todos fáciles"), "normal": tr("todos normales"), "dificil": tr("todos difíciles")},
                    tr("Cada rival de los juegos de mesa tiene su nivel: fácil se equivoca a menudo, normal de vez en cuando y difícil casi nunca, y en el ajedrez piensa más jugadas. "
                       "Con el de cada rival, que es lo de serie, juega cada uno con el suyo: lo dice al retarle. Con los otros valores, todos juegan con ese nivel, "
                       "también tu pareja, tus hijos y tus amigos en casa y los rivales de los torneos."),
                    depende=D(*casino_juegos.MESA, cuando=casino_juegos.alguna_mesa, cadena=False)),
            si_no("mesa_apuestas", tr("Apostar dinero en los juegos de mesa"),
                  tr("Con sí, que es lo de serie, en los bares, las tabernas y los casinos se puede apostar antes de cada partida: cada uno pone lo mismo y quien gana se lo lleva; "
                     "en un empate cada uno recupera lo suyo, y si la dejas a medias lo pierdes. En casa y en los torneos nunca se apuesta. Con no, se juega siempre sin dinero."),
                  depende=D(*casino_juegos.MESA, cuando=casino_juegos.alguna_mesa, cadena=False)),
            si_no("mus_senas", tr("Mus: tu compañero te dice sus señas"),
                  tr("En el mus, los compañeros se avisan por señas de lo mejor que llevan: dos reyes, duples, la treinta y una. Con sí, que es lo de serie, al empezar los lances "
                     "el juego te dice la seña que te hace tu compañero, y está en el menú de la partida. Con no, juegas sin saber lo que lleva."),
                  depende=D("mesa_mus", cuando=lambda c: c["mesa_mus"])),
            si_no("karaoke", tr("Karaoke en los bares"),
                  tr("Con sí, que es lo de serie, en los bares que tienen karaoke se canta: suena la base de una canción inventada y, a cada nota que suena a la izquierda, en el centro o a la derecha, "
                     "pulsas a tiempo la flecha de ese lado, arriba para el centro. Al final, aplausos o abucheos; sube el ánimo y la relación con quien va contigo. Con los minijuegos de reflejos "
                     "resueltos solos, se canta sola con un resultado medio; con la velocidad del juego más baja, la base va más despacio. Con no, no hay karaoke.")),
            lista_p("torneos", tr("Torneos"),
                    {"normal": tr("de vez en cuando"), "pocos": tr("pocos"), "muchos": tr("muchos"), "no": tr("no")},
                    tr("Torneos de mus, tute, brisca, parchís, ajedrez, billar, dardos y pesca, cada uno en su sitio, a su hora y cada cierto número de días. La radio los anuncia por la mañana "
                       "del día que toca y el tablón de los bares, las tabernas y los casinos dice los próximos, los campeones y tus récords; te inscribes allí, y el día y a la hora, "
                       "en el sitio, juegas las rondas a eliminatoria contra rivales cada vez más fuertes. El campeón y el finalista se llevan su premio. Con de vez en cuando, que es lo de serie, "
                       "cada torneo se celebra cada semana o cada dos; con pocos, la mitad de veces; con muchos, el doble; con no, no hay torneos. En un servidor en línea no hay torneos.")),
        ], tr("Brisca, tute, mus, parchís, ajedrez, truco, chinchón, escoba y la guerra, el bingo, las tragaperras con historia y los caballos del casino, "
              "el karaoke de los bares y los torneos con calendario.")),
        seccion(tr("El tiempo, las noticias y las fiestas"), [
            *apagones.opciones(si_no),      # tus negocios notan el mundo, y los apagones (1.8.5)
            lista_p("narrador_sucesos", tr("Cómo vienen los sucesos"),
                    {"como_hoy": tr("como siempre"), "tranquilo": tr("tranquilo"), "escalada": tr("en escalada"), "loco": tr("loco, azar puro")},
                    tr("El ritmo de los sucesos callejeros: atracos, peleas, maletines perdidos y los demás. Con como siempre, que es lo de serie, salen como hasta ahora. "
                       "Con tranquilo, salen pocos y muy espaciados, y menos de los violentos. Con en escalada, la tensión sube y baja en una curva de unas horas del reloj del juego: "
                       "en lo alto salen más seguidos y más atracos y peleas, en lo bajo más objetos perdidos, y al final de cada curva hay un respiro sin sucesos. "
                       "Con loco, azar puro: a veces dos seguidos y a veces nada en mucho rato. En un servidor en línea funciona igual."),
                    depende=D("sucesos", cuando=lambda c: c["sucesos"])),
            si_no("narrador_buenos_dias", tr("Buenos días del narrador"),
                  tr("Con sí, que es lo de serie, cada narrador menos el de como siempre te da los buenos días por la mañana, a las ocho, con su frase y su sonido. Con no, se calla."),
                  depende=D("narrador_sucesos", cuando=lambda c: c["narrador_sucesos"] != "como_hoy")),
            lista_p("calma_peligro", tr("Calma después del peligro"),
                    {"corta": tr("corta"), "larga": tr("larga"), "no": tr("no")},
                    tr("Después de una persecución larga o de un tiroteo, durante un rato no sale ningún suceso callejero nuevo, para que el oído descanse: suena un respiro y se dice. "
                       "Con corta, que es lo de serie, media hora del reloj del juego, más o menos un minuto de verdad; con larga, algo más de una hora; con no, como antes. "
                       "Los minutos, y cuánto tiene que durar la persecución o cuántos enemigos tienen que caer, están en los datos. En un servidor en línea funciona igual.")),
            si_no("periodico_manana", tr("El periódico de la mañana"),
                  tr("Con sí, que es lo de serie, cada medianoche sale el Diario de Puerto Bravo con lo que pasó ayer: tus delitos que alguien vio, con tu descripción y nunca tu nombre, "
                     "los tiroteos, los atracos, las carreras, las bodas y los nacimientos, el fútbol, el día de los comercios, el tiempo, las fiestas y lo que se dice en la calle. "
                     "A veces exagera o se equivoca de barrio. Se compra en el quiosco del periódico o en el móvil y se lee por secciones. Las noticias tienen efecto: si dice que la policía "
                     "vigilará un barrio, allí hay más patrullas unos días; unas rebajas llevan más gente a ese barrio. En la redacción pagas para tapar lo tuyo de mañana o airear algo contra otro, "
                     "y hasta puedes comprar el periódico. Con no, el quiosco es como antes. En un servidor en línea no hay periódico de la mañana.")),
            si_no("tertulia_radio", tr("Tertulia de la radio"),
                  tr("Con sí, que es lo de serie, de noche, de las diez a las dos, la emisora de noticias emite una tertulia: llaman oyentes de la ciudad y opinan de lo que ha pasado, "
                     "de tu fama, del tiempo y de las fiestas. Desde el móvil, a esas horas, puedes llamar tú y elegir qué decir, una vez por noche; lo que dices cambia un poco tu fama o tu prestigio. "
                     "Con no, de noche se oyen las noticias de siempre. En un servidor en línea no hay tertulia.")),
            si_no("cronica_ciudad", tr("La crónica de Puerto Bravo"),
                  tr("Con sí, que es lo de serie, se escribe sola una crónica con lo importante de la partida: las misiones que cierras, lo que llegas a ser, los temporales, las fiestas y las portadas. "
                     "Se lee año a año en la biblioteca, en los museos y en el móvil, con el título que mejor describe tu vida, que también queda escrito al cambiar de protagonista. "
                     "Con no, no se escribe. En un servidor en línea no hay crónica.")),
            lista_p("duracion_dia", tr("Duración del día"),
                    {"normal": tr("normal, {n} minutos").format(n=DIA.entero("normal")), "corto": tr("corto, {n} minutos").format(n=DIA.entero("corto")),
                     "largo": tr("largo, {n} minutos").format(n=DIA.entero("largo")), "muy_largo": tr("muy largo, {n} minutos").format(n=DIA.entero("muy_largo")),
                     "a_tu_gusto": tr("a tu gusto"), "tiempo_real": tr("tiempo real, un día de verdad")},
                    tr("Cuántos minutos reales dura un día entero del juego. Normal, que es lo de serie, {n} minutos; corto, {c}; largo, {l}; muy largo, {m}; o a tu gusto, con los minutos que ").format(
                        n=DIA.entero("normal"), c=DIA.entero("corto"), l=DIA.entero("largo"), m=DIA.entero("muy_largo")) + tr(
                       "elijas debajo. Con el día más largo las horas pasan más despacio: tienes más tiempo para todo, pero el hambre, el sueño, las tiendas y los encargos siguen las horas "
                       "del juego. En un servidor en línea manda el reloj del servidor, igual para todos, y esta opción no cuenta.") + tiempo_real.ayuda_duracion()),
            numero("duracion_dia_minutos", tr("Minutos que dura el día a tu gusto"), 20, 240, 4,
                   tr("Con la duración del día a tu gusto, cuántos minutos reales dura un día del juego: de 20 a 240, de 4 en 4. De serie, 60. Cámbialo con las flechas izquierda y derecha. "
                      "En un servidor en línea manda el reloj del servidor."),
                   depende=D("duracion_dia", cuando=lambda c: c["duracion_dia"] == "a_tu_gusto")),
            *tiempo_real.opciones(si_no, D),      # la hora del ordenador y los viajes reales, con el día de tiempo real
            lista_p("tiempo_variado", tr("Tiempo variado"),
                    {"como_hoy": tr("como siempre, solo lluvia"), "variado": tr("variado"), "muy_variado": tr("muy variado")},
                    tr("Con como siempre, que es lo de serie, solo llueve o no, como hasta ahora. Con variado, cada hora puede cambiar el tiempo según la estación: lluvia; niebla, en la que "
                       "la policía y los testigos ven menos y el ferry hace sonar la sirena; levante, viento fuerte que nota la pesca, el golf, el paracaídas y el vuelo; y calor, con más sed "
                       "con la vida realista y la gente a la sombra a mediodía. Con muy variado, cambia más a menudo y dura menos. Cada tiempo tiene su sonido y su anuncio, y la T lo dice. "
                       "En un servidor en línea el tiempo es el de siempre.")),
            si_no("temporales", tr("Temporales y gota fría"),
                  tr("Con sí, que es lo de serie, el tiempo variado trae también temporal en la costa, con olas contra el espigón, el ferry cerrado y el mar que golpea tu barco, "
                     "y gota fría, con las calles inundadas unas horas: el coche se cala en los charcos, tu garaje puede coger agua y el seguro lo paga, o lo hinchas a tu riesgo, "
                     "y el agua arrastra género de las tiendas, que se puede coger. Con no, nada de esto."),
                  depende=D("tiempo_variado", cuando=lambda c: c["tiempo_variado"] != "como_hoy")),
            si_no("niebla_radar", tr("La niebla acorta el radar y el escáner"),
                  tr("Con sí, con niebla el radar del Tabulador y el escáner de las letras encuentran a la gente, los vehículos y los objetos más cerca, como si de verdad se viera menos. "
                     "Los lugares se siguen encontrando igual. Con no, que es lo de serie, no cambian."),
                  depende=D("tiempo_variado", cuando=lambda c: c["tiempo_variado"] != "como_hoy")),
            si_no("estaciones_ciudad", tr("Estaciones del año"),
                  tr("Con sí, que es lo de serie, toda la ciudad sigue el calendario de las estaciones del campo y la caza: en verano hay turistas, más gente, más carteristas entre el gentío, "
                     "más policía, la playa llena y la comida algo más cara; en invierno la costa se queda vacía. Al cambiar de estación se anuncia, y la T la dice. Cuántos días dura cada "
                     "estación está en los datos. Con no, la ciudad es igual todo el año. En un servidor en línea no hay estaciones en la ciudad.")),
            si_no("fiestas_calendario", tr("Fiestas del calendario"),
                  tr("Con sí, que es lo de serie, cada localidad tiene sus fiestas con fecha: San Juan con hogueras en la playa, la Virgen del Carmen con la procesión de barcos, el Carnaval, "
                     "la Nochevieja con las campanadas, los Reyes, la feria y la fiesta mayor de cada pueblo, que coincide con la de su iglesia. Se anuncian días antes por la radio o con una carta, "
                     "están en la agenda del móvil, y durante sus horas suenan alrededor de su sitio, hay más gente, más controles y carteristas, y en algunas puedes montar un puesto desde el móvil, "
                     "en El tiempo, las estaciones y las fiestas. Con no, no hay fiestas del calendario. En un servidor en línea tampoco.")),
            *nochevieja.opciones(lista_p, D),     # la Nochevieja vivida en la plaza con los tuyos (1.8.4, foro)
            *fiestas_mas.opciones(si_no),         # Navidad, enamorados, Todos los Santos... (1.8.6, issue 141)
        ], tr("El narrador de los sucesos, la calma después del peligro, el periódico, la tertulia, la crónica, el tiempo, las estaciones y las fiestas.")),
        serie.contiene(Opcion(tr("Personas e inteligencia artificial"), lambda: menus_charla.opciones_ia(app),
               ayuda=tr("Cómo contestan las personas de la calle cuando les escribes lo que quieres: con el motor del juego o con una inteligencia artificial.")), serie.EN_IA),
        seccion(tr("Partidas guardadas"), [
            *mundo_abierto.opciones(lista_p, si_no),      # el mundo que se abre, guardar cada poco y mientras no estabas (1.8.5)
            si_no("guardado_por_ranura", tr("Cada partida en su ranura, con su guardado automático y el rápido"),
                  tr("Con sí, que es como viene, cada partida es la de su ranura: el guardado automático, el rápido y el de un cierre inesperado van a la ranura de la partida que juegas, "
                  "y nunca pisan la de otro personaje. Una partida nueva toma la primera ranura libre al guardarse. Antes de escribir encima, lo que había queda como copia anterior, "
                  "y en Cargar partida puedes volver a ella. Con no, como antes de la versión 1.7.4: el guardado automático y el rápido van a dos archivos que comparten todas las partidas.")),
            si_no("guardado_emergencia_aparte", tr("Tras un cierre inesperado o al actualizar, guardar aparte sin pisar tu ranura"),
                  tr("Con sí, que es lo de serie, si el juego se cierra por un fallo o para actualizarse mientras juegas, lo que llevabas sin guardar se guarda aparte, "
                  "como Recuperado tras un cierre, y tu ranura queda como estaba. Al volver al menú principal el juego te pregunta si lo recuperas, que lo pone en su ranura "
                  "con lo que había como copia anterior, si lo dejas para más tarde, que también está en Cargar partida, o si lo descartas, por ejemplo si estabas probando "
                  "trucos que no querías guardar. Con no, como antes: va directo a la ranura de la partida, con su copia anterior.")),
            lista_p("modo_guardar", tr("Guardar la partida"),
                    {"libre": tr("libre, cuando quieras"),
                     "casa": tr("solo durmiendo en una casa tuya. Atención: sin guardar desde la pausa, rápido ni automático"),
                     "casa_sitios": tr("solo durmiendo en casa, en un hotel o en tu tienda. Atención: sin guardar desde la pausa, rápido ni automático")},
                    tr("Un modo exigente, para quien quiera que cada riesgo cuente. Con libre, que es lo de serie, guardas cuando quieras: desde la pausa, con F5, en tus casas, "
                       "y se guarda sola al acabar las misiones. Con solo durmiendo en una casa tuya, la partida solo se guarda al dormir en una casa tuya: al despertar se guarda sola "
                       "en la ranura de la partida; no hay guardado desde la pausa, ni rápido con F5, ni automático tras las misiones, así que si te pasa algo vuelves a lo último que guardaste. "
                       "Con solo durmiendo en casa, en un hotel o en tu tienda, también cuenta dormir en los hoteles, los hostales y las pensiones (los sitios de los datos) y en la tienda de campaña. "
                       "Nunca se quita la recuperación tras un cierre inesperado del juego o al actualizar: eso sigue funcionando con cualquier valor. "
                       "En un servidor en línea tu personaje lo guarda el servidor y esta opción no cuenta.")),
            *opciones_propias.opciones(app, si_no, D),
            lista_p("opciones_partida", tr("Al cargar una partida, sus opciones de juego"),
                    {"avisar": tr("avisar si son otras que las de ahora"), "recuperar": tr("ponerlas, para jugarla como la dejaste"), "no": tr("no decir nada")},
                    tr("Las opciones son tuyas y valen para todas tus partidas, pero cada partida guarda además las opciones de juego que tenías al guardarla: "
                       "la dificultad, la vida realista con el hambre y la sed, la policía, el combustible y las demás de Combate y dificultad, Movimiento y conducción, "
                       "La calle y Vida, reputación y consecuencias. Las de voz, sonido y orientación no. Con avisar, que es lo de serie, al cargarla el juego te dice cuáles "
                       "son distintas de las de ahora, y las pones cuando quieras con la opción de debajo. Con ponerlas, se ponen solas al cargarla y te dice cuáles ha cambiado. "
                       "Con no decir nada, juegas con las de ahora sin aviso. Una partida guardada antes de la versión 1.8.3 no tiene las suyas."),
                    depende=D("opciones_propias", cuando=lambda c: not c["opciones_propias"])),
            dep.marcar(Opcion(lambda: tr("Usar las opciones de juego de esta partida: {n} distintas").format(n=len(dep.pendientes(app))),
                              lambda: dep.usar_las_de_la_partida(app),
                              ayuda=tr("Pone las opciones de juego que tenía la partida que juegas cuando la guardaste, y dice cuáles cambia. Solo se ve con una partida cargada "
                                       "cuyas opciones de juego son distintas de las de ahora.")),
                       None, tr("Usar las opciones de juego de esta partida"),
                       D("opciones_propias", cuando=lambda c: not c["opciones_propias"] and bool(dep.pendientes(app)))),
        ], tr("Dónde se guarda cada partida.")),
        seccion(tr("Contenido para adultos"), [
            dep.marcar(Opcion(lambda: tr('Contenido para mayores de 18 años: {v}').format(v=(tr('activado') if cfg['adultos'] else tr('desactivado'))), ajuste=adultos,
                   ayuda=tr("Añade relaciones sentimentales y sexuales, ligar con cualquiera, aventuras, compañía de pago, drogas y trapicheo, contado de forma sensual pero sin escenas explícitas. Todo tiene consecuencias en el ánimo, la salud, la reputación y las relaciones. Desactivado, nada de eso aparece en el juego.")),
                       "adultos", tr("Contenido para mayores de 18 años")),
            *adultos_ciudad.opciones(si_no, D("adultos", cuando=lambda c: c["adultos"])),      # despedidas, noches y oficios de la noche (1.8.6, issue 141)
            *suenos_noche.opciones_adultos(lista_p, si_no, D), *voluntad.opciones(lista_p, D),      # sueños eróticos y sustancias que quitan la voluntad
            lista("atraccion", tr("Me atraen"), tr("Con quién puedes coquetear, sea cual sea tu protagonista: no depende de si juegas con un hombre o con una mujer. "
                                                   "Con «hombres», en Vida social, en Brava Cita, en la calle y en la pista del club te salen hombres para ligar, tantos como mujeres con «mujeres»; "
                                                   "con «todos», unos y otras. A quien no te atrae se le trata como amistad: podéis quedar, tomar algo o salir, pero sin coqueteo. "
                                                   "Si con una protagonista quieres ligar con hombres, pon aquí «hombres» o «todos»."), depende=SENTIMENTAL),
            si_no("social_solo_atrae", tr("En Vida social, solo quien me atrae"),
                  tr("Con no, que es lo de serie, en Vida social sale todo el mundo y quien no te atrae es una amistad, para tomar algo o salir. "
                  "Con sí, solo sale quien te atrae según Me atraen: a quien no, ni se le ve, ni te llama ni te invita, aunque ya os conocierais. Tu pareja y quien vive contigo salen siempre. "
                  "A quien no te interese también lo puedes quitar de tu móvil, sea quien sea."), depende=SENTIMENTAL),
            *esquiva.opciones(lista_p, D, SENTIMENTAL),          # la persona que no se deja conquistar (1.8.5, foro 999 a 1001)
            lista("mi_genero", tr("Soy"), tr("Sirve para saber a quién le puedes gustar: a la gente de la calle y de la pista del club le gustan unos los hombres, otros las mujeres y otros los dos, "
                                             "y en Brava Cita cada perfil dice a quién busca. Si prefieres no decirlo, en la calle le puedes gustar a cualquiera, y en Brava Cita cuenta "
                                             "el de tu protagonista. No cambia quién te atrae a ti: eso es Me atraen."), depende=SENTIMENTAL),
            si_no("pareja_convive", tr("Vida en pareja: poder pedirle a tu pareja que se venga a vivir contigo"),
                  tr("Con sí, en la ficha de tu pareja aparece la opción de pedirle que se mude a una de tus casas. Cada persona decide: unas aceptan cuando la relación va bien, y otras no dejan su casa por nadie. "
                  "Si acepta, te la encuentras en casa, cocina para los dos o te pide que cocines tú, te pide cosas de vez en cuando y nota si no apareces. Puedes pedirle que se vaya. "
                  "Con no, que es como viene, cada uno sigue en su casa. Los planes nuevos en pareja no dependen de esta opción. Solo jugando en solitario."), depende="adultos"),
            si_no("noche_por_pasos", tr("La noche con alguien, paso a paso"),
                  tr("Con sí, cuando pasas la noche con alguien decides tú qué haces en cada momento y la otra persona responde. Fijarte en lo que quiere, y parar si te lo pide, es lo que hace que salga bien. "
                  "Se sigue contando de forma sensual, sin escenas explícitas. Con no, la noche se cuenta en un par de frases, como antes."), depende="adultos"),
            si_no("escenas_directas", tr("Escenas privadas con lenguaje directo"),
                  tr("Con sí, antes de la noche la otra persona te propone pasarla juntos y tú dices que sí o que no; luego hay un momento a solas, que con cada persona de tu vida social puede ser uno de sus relatos, "
                  "y se cuenta con un lenguaje más directo, siempre consentido y sin descripciones gráficas. Puedes pedir una pausa o terminar cuando quieras, y si te pide preservativo y no llevas, lo dejáis para otro día. "
                  "Con la noche paso a paso, también se juega. Con no, que es como viene, la noche se cuenta como siempre. Solo jugando en solitario."), depende="adultos"),
            si_no("minijuego_laboratorio", tr("El laboratorio, con su minijuego"),
                  tr("Con sí, cada tanda del laboratorio clandestino se juega: un minijuego de oído en el que mantienes un tono igualado a otro, y cuanto mejor lo haces, más unidades sacas. "
                  "Con no, la tanda sale al momento, normal, y sin peligro de que arda. El material, el olor que pueden notar los vecinos y lo demás siguen igual."), depende="adultos"),
        ], tr("Activa o desactiva los temas para mayores de 18 años.")),
        menus_trucos.seccion_opciones(seccion, si_no),
        Opcion(tr("Mods: activar o desactivar"), lambda: gestor_mods.menu(app),
               ayuda=tr("La lista de mods instalados, cada uno con si está activado o no. Intro lo cambia. Los cambios se notan al volver a abrir el juego. "
                        "Los mods nuevos se instalan en Actualizaciones, Componentes, o se hacen con el editor de mods.")),
        seccion(tr("Jugar en línea"), [
            si_no("reconectar", tr("En un servidor, esperar y volver a entrar solo si se corta o se reinicia"),
                  tr("Con sí, cuando el servidor en el que juegas se reinicia para actualizarse, o se corta la conexión, el juego no te devuelve al menú: se queda esperando, "
                  "con tu partida tal cual, prueba a entrar cada pocos segundos y, cuando el servidor vuelve, sigues donde estabas: mismo sitio, mismo vehículo, "
                  "misma salud, mismas armas y misma misión. Entra con tu identidad de siempre, sin pedirte nada. Escape deja de esperar. "
                  "Con no, como antes: vuelves al menú principal y entras tú a mano.")),
            numero("reconectar_minutos", tr("Minutos que se espera como mucho a que vuelva el servidor"), 1, 120, 1,
                   tr("De 1 a 120. Pasado ese tiempo sin que el servidor vuelva, el juego deja de intentarlo, lo dice y sale al menú principal. De serie, 10."), depende="reconectar"),
            lista_p("notas_jugadores", tr("En un servidor, notas de otros jugadores"),
                    {"todas": tr("oír todas"), "valoradas": tr("solo las valoradas como útiles"), "nunca": tr("no oírlas")},
                    tr("En un servidor que las tiene, los jugadores dejan notas habladas donde están, hechas con frases de una lista, como Cuidado: policía o Buen escondite. "
                       "Al pasar cerca de una suena un papel y se oye. Se dejan, se escuchan y se valoran como útiles o no en el menú En línea, La calle. "
                       "Con oír todas, que es lo de serie, se oyen al pasar; con solo las valoradas, solo las que otros jugadores han valorado como útiles; con no oírlas, "
                       "no suena ninguna al pasar, aunque las puedes repasar en el menú. Sin conexión no hay notas.")),
            si_no("ecos_caidas", tr("En un servidor, ecos de los que caen"),
                  tr("Con sí, que es lo de serie, al pasar por donde ha caído otro jugador hace poco suena un eco y se oye qué le pasó: si le tumbó otro jugador, la policía, el agua "
                  "o un accidente. Duran unos minutos. Con no, no suenan al pasar, aunque se pueden repasar en el menú En línea, La calle. Depende de que el servidor tenga los ecos.")),
            lista_p("radio_pirata", tr("En un servidor, la radio pirata"),
                    {"completa": tr("completa"), "corta": tr("corta"), "nunca": tr("callada")},
                    tr("La radio pirata del servidor lee cada lunes del juego el boletín económico, con cómo cambian los precios del mercado negro, y anuncia los sucesos de temporada "
                       "que lanza quien lleva el servidor, y cómo acaban. Con completa, que es lo de serie, se oye entera, con su sintonía; con corta, solo lo que cambia, en una frase; "
                       "con callada, no se oye, aunque el boletín y el suceso en marcha se pueden repasar en el menú En línea, La calle. Los sucesos tienen efecto igual.")),
            lista_p("contenido_en_linea", tr("En un servidor, lo de sin conexión que juegas"),
                    {"todo": tr("todo lo que tenga el servidor"), "basico": tr("lo básico, como siempre"), "a_medida": tr("a tu medida")},
                    tr("Un servidor puede dejar jugar en línea lo que el juego tiene sin conexión: tus negocios, la vida diaria, los oficios, los robos, las historias, "
                       "las fiestas y más, cada cosa con el dinero que justifica él. Con todo, que es lo de serie, juegas todo lo que tenga encendido el servidor; con "
                       "lo básico, en cualquier servidor juegas como siempre; con a tu medida, eliges cada cosa en la opción de debajo. Sin conexión no cambia nada.")),
            serie.contiene(Opcion(tr("Lo que juegas en línea, a tu medida"), lambda: menus_contenido.menu(app),
                   ayuda=tr("Un sí o no para cada cosa de lo que hay sin conexión que se puede jugar en un servidor. Solo cuenta con la opción de arriba en a tu medida.")), menus_contenido.CLAVES),
            *clasificaciones.opciones(si_no, lista_p),      # la clasificación local, el Salón de la Fama y cómo apareces en las de un servidor (issue 165)
            *alcaldia_red.opciones(lista_p),                # las noticias de la alcaldía de un servidor (issue 171)
        ], tr("Qué hace el juego cuando el servidor en el que juegas se reinicia o se corta la conexión, lo que se oye de la calle entre jugadores, lo que juegas en un servidor de lo que hay sin conexión y las clasificaciones.")),
        serie.contiene(Opcion(tr("Actualizaciones"), lambda: menus_actualizar.opciones(app),
               ayuda=tr("Buscar una versión nueva del juego e instalarla, y elegir de dónde se actualiza: el servidor del juego, GitHub, los dos o una dirección tuya.")), serie.EN_ACTUALIZACIONES),
        serie.contiene(Opcion(tr("Registro para informar de fallos"), lambda: menus_registro.opciones(app),
               ayuda=tr("El juego anota lo que pasa en cada sesión para poder encontrar los fallos. Aquí ves dónde está, qué contiene y cómo enviarlo.")), serie.EN_REGISTRO),
    ]
    if construir:
        return secciones

    def restablecer():
        def si():
            cfg.restablecer()
            cfg.guardar()
            app.aplicar_volumenes()
            try:
                app.recargar_sonidos()
            except Exception:
                pass
            app.cerrar(c)
            principal_.refrescar(False)
            app.son("guardado")
            app.decir(tr("Opciones restablecidas como vienen de serie. Se conservan tu idioma, tus servidores y tu nombre en la red. Algún cambio, como el motor de sonido, se nota al volver a abrir el juego."), True)
        c = Menu(app, tr("¿Restablecer todas las opciones como vienen de serie?"),
                 [Opcion(tr("No, dejarlas como están"), lambda: app.cerrar(c), ayuda=tr("No cambia nada.")),
                  Opcion(tr("Sí, restablecerlas"), si, ayuda=tr("Todas las opciones vuelven a como vienen de serie, también las teclas y los volúmenes de cada sonido. "
                                                             "Se conservan tu idioma, tus servidores guardados, tu nombre en la red y tus datos de la inteligencia artificial. Tus partidas no se tocan."))])
        app.abrir(c)
    principal_ = Menu(app, lambda: opciones_propias.titulo(app), secciones + [Opcion(tr("Restablecer todas las opciones de serie"), restablecer,
                                                              ayuda=tr("Deja todas las opciones como vienen con el juego, después de preguntarte. Se conservan tu idioma, tus servidores y tu nombre en la red.")),
                                                       Opcion(tr("Volver"), lambda: app.cerrar(principal_), ayuda=tr("Cierra las opciones. También sirve Escape."))],
                      al_cerrar=cfg.guardar, intro=tr("Las opciones están agrupadas por secciones. Pulsa Intro para entrar en una"))
    reg.preparar(secciones)
    opciones_propias.marcar_ayudas(app, reg)              # F1 dice si cada opción es de esta partida o general
    if abrir:                                             # dice si es nueva, cambiada o de serie (sin abrir, se leen tal cual)
        serie.marcar_registro(app, reg)
    principal_.registro = reg
    if abrir:
        app.abrir(principal_)
    return principal_
