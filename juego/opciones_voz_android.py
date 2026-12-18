"""Opciones de TextToSpeech Android, separadas del menú de escritorio."""
from .i18n import tr
from .menus import Opcion


def _probar(app):
    return Opcion(
        tr("Probar la voz de Android"),
        lambda: app.decir(tr("Así suena la voz de Android."), True),
        ayuda=tr("Usa TextToSpeech del teléfono para las direcciones, los lugares y los avisos. No usa las voces grabadas de los personajes."),
    )


def entradas(app, numero):
    """Entradas del menú Opciones; ``numero`` conserva registro y persistencia."""
    return [
        _probar(app),
        numero("voz_velocidad", tr("Velocidad de la voz de Android"), -10, 10, 1,
               tr("De menos diez a diez. Se aplica a la voz de Android.")),
        numero("voz_tono", tr("Tono de la voz de Android"), -10, 10, 1,
               tr("De menos diez, más grave, a diez, más agudo. Se aplica a la voz de Android.")),
        numero("voz_volumen", tr("Volumen de la voz de Android"), 0, 100, 10,
               tr("De cero a cien. Se aplica a la voz de Android.")),
    ]


def entradas_asistente(app, ajustar_velocidad, ajustar_detalle):
    """Las tres entradas del paso de voz; el asistente añade Seguir y Salir."""
    cfg = app.cfg
    nombres = {
        "poco": tr("poco, sin recordar las teclas"),
        "normal": tr("normal"),
        "mucho": tr("mucho, con la explicación de cada opción"),
    }
    return [
        _probar(app),
        Opcion(lambda: tr("Velocidad de la voz de Android") + ": " + str(cfg["voz_velocidad"]),
               ajuste=ajustar_velocidad,
               ayuda=tr("De menos diez a diez, con las flechas izquierda y derecha.")),
        Opcion(lambda: tr("Cuánto explica el juego al hablar") + ": " + nombres.get(cfg["detalle_voz"], nombres["normal"]),
               ajuste=ajustar_detalle,
               ayuda=tr("Con mucho, en los menús se lee además la explicación de cada opción. Con poco, se quitan las frases que solo recuerdan qué tecla pulsar.")),
    ]
