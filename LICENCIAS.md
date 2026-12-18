# Licencias de Puerto Bravo, carpeta por carpeta

El juego se publica con la licencia **Creative Commons Reconocimiento-NoComercial 4.0 Internacional (CC BY-NC 4.0)**, desde la versión 1.8.5. Su texto está en el archivo `LICENSE`. En pocas palabras: se puede usar, copiar, compartir, repartir y cambiar gratis, diciendo siempre de dónde sale (el nombre del juego, su autor, el enlace al repositorio y la licencia, e indicando si se ha cambiado algo), y sin fines comerciales: no se puede vender ni meter en un producto o un servicio de pago.

Este archivo dice qué licencia tiene cada parte, para que quien reparta el juego sepa qué está repartiendo. Lo que no aparece aquí es obra del proyecto y va con la licencia CC BY-NC 4.0.

## Obra del proyecto: CC BY-NC 4.0

| Qué | Dónde |
|---|---|
| El código del juego, del servidor, del panel del servidor y del editor de mods | `juego/`, `servidor/`, `panel_servidor/`, `editor/`, `herramientas/`, `pruebas/` y los archivos de la raíz |
| Los datos: el mundo, los mapas, las misiones, la historia, los textos y las traducciones | `data/datos/`, `data/mapas/`, `data/mods/` (los de serie), `data/idiomas/`, `traduccion/`, `servidor/mundo.json` |
| La documentación | `data/docs/`, `docs/`, los `README` y los `LEEME` |
| Los sonidos por defecto: todos están sintetizados por el propio juego | `data/sonidos/por_defecto/` (los crea `juego/sintesis*.py`) |
| Los packs Genny y Modelado físico, sintetizados para el juego | `componentes_extra/sonidos_genny/`, `componentes_extra/sonidos_modelado_fisico/` |
| La música de ambiente, que crea el propio juego, y la música original de las emisoras | `data/musica/`, `data/radio/` |
| Las voces de las historias y de los personajes | `data/voces/` y las voces de los componentes de `componentes_extra/` |

Las voces están generadas con Phonon 40m, un modelo de voz de Gradium con licencia CC BY-NC 4.0, la misma que el juego: ver más abajo.

## Partes de terceros, con su propia licencia

| Qué | Dónde | Licencia |
|---|---|---|
| El modelo de voz Phonon 40m (`gradium/phonon-40m-multilingual`), con el que se generan en tu equipo las frases que no están grabadas | `data/phonon/` (el archivo del modelo lo pone `herramientas/preparar_phonon.py`) | Creative Commons Reconocimiento-NoComercial 4.0 (CC BY-NC 4.0). Texto en `data/phonon/LICENCIA.txt` |
| Las grabaciones libres de los packs Realista, Alternativo, Retro y Envolvente | `data/sonidos/realista/`, `alternativo/`, `retro/`, `envolvente/` | Dominio público o CC0. El origen de cada grabación está en el `CREDITOS.txt` de cada pack; los sonidos del pack que no salen de una grabación son los sintetizados del juego |
| OpenAL Soft 1.25.2, la biblioteca del sonido envolvente | `terceros/openal_soft/soft_oal.dll` | GNU LGPL 2. Texto en `terceros/openal_soft/LICENCIA_OpenAL_Soft.txt`. Origen y huella en `terceros/LEEME.md` |
| dr_flac 0.12.38, decodificador FLAC de la APK Android | `android/recipes/pb_flac/dr_flac.h` y `pb_flac.c` | MIT No Attribution; la cabecera también ofrece Unlicense. Texto y origen en `android/recipes/pb_flac/LICENCIA_dr_flac.txt` y `ORIGEN.md` |
| La rueda de numpy para procesadores antiguos | `terceros/numpy_antiguo/` | BSD de tres cláusulas. Origen y huella en `terceros/LEEME.md` |
| Las bibliotecas de Python que van en la versión compilada (pygame-ce, numpy, cryptography, wxPython y las demás de `requirements.txt`) | `lib/` de la versión compilada | La de cada una: todas son libres y permiten repartirlas con el juego |
| El lector de pantalla y las voces de Windows | No van con el juego: el juego habla a través de ellos | La de cada programa |

## Las versiones antiguas y las aportaciones

- Las versiones publicadas hasta la 1.8.4, inclusive, salieron con la licencia MIT. Quien tenga una copia de entonces la conserva con esa licencia.
- Lo que otras personas aportaron al proyecto antes de la 1.8.5 llegó con la licencia MIT, que permite incluirlo en una obra con otra licencia. Su aviso se conserva aquí, tal cual:

```
MIT License

Copyright (c) 2026 Héctor J. Benítez Corredera (hxebolax) and contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
- Lo que se aporte desde la 1.8.5 se acepta con la licencia del juego, CC BY-NC 4.0.

## Para repartir el juego

- Repártelo gratis, entero o por partes, con el archivo `LICENSE` y este archivo.
- Di de dónde sale: «Puerto Bravo: Ley del Asfalto, de Héctor J. Benítez Corredera, https://github.com/hxebolax/PuertoBravo, licencia CC BY-NC 4.0», y si lo has cambiado.
- No lo vendas, ni cobres por descargarlo, ni lo metas en nada de pago.
