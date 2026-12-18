/* Puente mínimo de Puerto Bravo para dr_flac.
 *
 * dr_flac se compila con visibilidad oculta; sólo estas funciones forman la
 * ABI consumida por juego/audio_flac.py mediante ctypes. Las tramas leídas
 * están entrelazadas por canal, igual que en soundfile con always_2d=True.
 */
#if defined(__GNUC__) || defined(__clang__)
#define DRFLAC_API __attribute__((visibility("hidden")))
#define PB_FLAC_API __attribute__((visibility("default")))
#else
#define DRFLAC_API
#define PB_FLAC_API
#endif

#define DR_FLAC_IMPLEMENTATION
#include "dr_flac.h"

static void pb_flac__info(drflac* flac, unsigned int* channels,
                          unsigned int* sample_rate,
                          unsigned long long* frames, unsigned int* bits)
{
    if (channels) *channels = flac->channels;
    if (sample_rate) *sample_rate = flac->sampleRate;
    if (frames) *frames = (unsigned long long)flac->totalPCMFrameCount;
    if (bits) *bits = flac->bitsPerSample;
}

PB_FLAC_API const char* pb_flac_version(void)
{
    return drflac_version_string();
}

PB_FLAC_API void* pb_flac_open_file(
    const char* path, unsigned int* channels, unsigned int* sample_rate,
    unsigned long long* frames, unsigned int* bits)
{
    drflac* flac;
    if (!path) return 0;
    flac = drflac_open_file(path, NULL);
    if (flac) pb_flac__info(flac, channels, sample_rate, frames, bits);
    return (void*)flac;
}

PB_FLAC_API void* pb_flac_open_memory(
    const void* data, size_t data_size, unsigned int* channels,
    unsigned int* sample_rate, unsigned long long* frames, unsigned int* bits)
{
    drflac* flac;
    if (!data || !data_size) return 0;
    flac = drflac_open_memory(data, data_size, NULL);
    if (flac) pb_flac__info(flac, channels, sample_rate, frames, bits);
    return (void*)flac;
}

PB_FLAC_API unsigned long long pb_flac_read_f32(
    void* decoder, unsigned long long frames, float* output)
{
    if (!decoder || !output || !frames) return 0;
    return (unsigned long long)drflac_read_pcm_frames_f32(
        (drflac*)decoder, (drflac_uint64)frames, output);
}

PB_FLAC_API unsigned long long pb_flac_read_s16(
    void* decoder, unsigned long long frames, drflac_int16* output)
{
    if (!decoder || !output || !frames) return 0;
    return (unsigned long long)drflac_read_pcm_frames_s16(
        (drflac*)decoder, (drflac_uint64)frames, output);
}

PB_FLAC_API int pb_flac_seek(void* decoder, unsigned long long frame)
{
    if (!decoder) return 0;
    return drflac_seek_to_pcm_frame(
        (drflac*)decoder, (drflac_uint64)frame) ? 1 : 0;
}

PB_FLAC_API void pb_flac_close(void* decoder)
{
    if (decoder) drflac_close((drflac*)decoder);
}
