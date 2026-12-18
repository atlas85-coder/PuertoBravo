# dr_flac fijado para Puerto Bravo

- Biblioteca: **dr_flac 0.12.38**, de David Reid y contribuidores.
- Fuente: `SDL_mixer` **2.6.3**, etiqueta `release-2.6.3`, archivo
  `src/codecs/dr_libs/dr_flac.h`.
- Origen legible: https://github.com/libsdl-org/SDL_mixer/blob/release-2.6.3/src/codecs/dr_libs/dr_flac.h
- SHA-256 de la copia: `78318d26d7036258c7278c2fa0730bba3f4019328a699b8428cf507e1b320086`.
- Licencia elegida: **MIT No Attribution** (la cabecera también ofrece dominio
  público/Unlicense). Texto en `LICENCIA_dr_flac.txt` y en la propia cabecera.

La copia se incluye para que la receta y las pruebas del host compilen exactamente
la misma versión, sin descargar una cabecera mutable ni depender de la disposición
interna de otra receta. `pb_flac.c` es el puente propio de Puerto Bravo; oculta
los símbolos de dr_flac y exporta únicamente la ABI `pb_flac_*`.
