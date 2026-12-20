package org.puertobravo.ley;

import android.app.Activity;
import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.Log;
import java.util.Locale;

/**
 * Transporte Android mínimo para juego/voz_android.py.
 *
 * La cola, la interrupción y el ciclo de vida se deciden en Python. Esta clase
 * sólo configura TextToSpeech y reenvía callbacks con su utteranceId. No guarda
 * texto en los diagnósticos.
 */
@SuppressWarnings("deprecation")
public final class PuertoBravoTTS implements TextToSpeech.OnInitListener,
        AudioManager.OnAudioFocusChangeListener {
    private static final String TAG = "PuertoBravoTTS";

    /** Interfaz proxy de PyJNIus; no es UtteranceProgressListener. */
    public interface Receptor {
        void onInit(int estado);
        void onIdioma(String idioma, int resultado);
        void onProgreso(String tipo, String identificador, int codigo);
        void onFoco(int cambio);
        void onError(String etapa, String detalle);
    }

    private final Activity activity;
    private final Receptor receptor;
    private final AudioManager audioManager;
    private volatile TextToSpeech tts;
    private volatile boolean cerrado;
    private volatile boolean listo;
    private volatile boolean foco;
    private float rate = 1.0f;
    private float pitch = 1.0f;
    private float volume = 1.0f;
    private String idioma = "es";
    private int intentosInit = 0;
    private static final int MAX_INTENTOS_INIT = 3;

    public PuertoBravoTTS(Activity activity, Receptor receptor) {
        if (activity == null || receptor == null) {
            throw new IllegalArgumentException("Activity y Receptor son obligatorios");
        }
        this.activity = activity;
        this.receptor = receptor;
        this.audioManager = (AudioManager) activity.getSystemService(Context.AUDIO_SERVICE);
    }

    /** Debe llamarse en el hilo UI. La inicialización de TTS es asíncrona. */
    public void inicializar(String idioma) {
        if (cerrado) {
            return;
        }
        this.idioma = idioma == null || idioma.length() == 0 ? "es" : idioma;
        intentosInit = 0;
        crearMotor();
    }

    private void crearMotor() {
        intentosInit++;
        Log.i(TAG, "PUERTOBRAVO_TTS_INIT intento=" + intentosInit + " idioma=" + idioma);
        try {
            // Sin paquete de motor: Android usa el motor TTS por defecto.
            tts = new TextToSpeech(activity.getApplicationContext(), this);
        } catch (Throwable error) {
            Log.e(TAG, "PUERTOBRAVO_TTS_ERROR etapa=crear_motor", error);
            reintentarInit("crear_motor");
        }
    }

    private void reintentarInit(String motivo) {
        if (cerrado) {
            return;
        }
        TextToSpeech viejo = tts;
        tts = null;
        listo = false;
        if (viejo != null) {
            try { viejo.shutdown(); } catch (Throwable ignorado) { }
        }
        if (intentosInit >= MAX_INTENTOS_INIT) {
            Log.e(TAG, "PUERTOBRAVO_TTS_ERROR etapa=init motivo=" + motivo
                    + " intentos=" + intentosInit);
            receptor.onInit(TextToSpeech.ERROR);
            return;
        }
        Log.w(TAG, "PUERTOBRAVO_TTS_REINTENTO motivo=" + motivo
                + " intento=" + (intentosInit + 1));
        new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
            @Override public void run() { if (!cerrado) { crearMotor(); } }
        }, 1000);
    }

    @Override
    public void onInit(int estado) {
        if (cerrado) {
            if (estado == TextToSpeech.SUCCESS && tts != null) {
                tts.shutdown();
            }
            return;
        }
        if (estado != TextToSpeech.SUCCESS) {
            Log.e(TAG, "PUERTOBRAVO_TTS_ERROR etapa=init estado=" + estado);
            reintentarInit("estado_" + estado);
            return;
        }
        try {
            TextToSpeech motor = tts;
            if (motor == null) {
                receptor.onError("init", "motor_ausente");
                return;
            }
            motor.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            motor.setSpeechRate(rate);
            motor.setPitch(pitch);
            motor.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override
                public void onStart(String identificador) {
                    progreso("start", identificador, 0);
                }

                @Override
                public void onDone(String identificador) {
                    progreso("done", identificador, 0);
                }

                @Override
                public void onError(String identificador) {
                    progreso("error", identificador, TextToSpeech.ERROR);
                }

                @Override
                public void onError(String identificador, int codigo) {
                    progreso("error", identificador, codigo);
                }

                @Override
                public void onStop(String identificador, boolean interrumpida) {
                    progreso("stop", identificador, interrumpida ? 1 : 0);
                }
            });
            Log.i(TAG, "PUERTOBRAVO_TTS_LISTO motor=" + motor.getDefaultEngine());
            Locale locale = "auto".equals(idioma)
                    ? Locale.getDefault() : Locale.forLanguageTag(idioma.replace('_', '-'));
            int resultadoIdioma = motor.setLanguage(locale);
            if (resultadoIdioma == TextToSpeech.LANG_MISSING_DATA
                    || resultadoIdioma == TextToSpeech.LANG_NOT_SUPPORTED) {
                // Español genérico y, si tampoco, el idioma del teléfono:
                // hablar en otro idioma es mejor que no hablar.
                resultadoIdioma = motor.setLanguage(new Locale("es"));
                if (resultadoIdioma == TextToSpeech.LANG_MISSING_DATA
                        || resultadoIdioma == TextToSpeech.LANG_NOT_SUPPORTED) {
                    resultadoIdioma = motor.setLanguage(Locale.getDefault());
                }
            }
            Log.i(TAG, "PUERTOBRAVO_TTS_IDIOMA pedido=" + idioma
                    + " resultado=" + resultadoIdioma);
            receptor.onIdioma(idioma, resultadoIdioma);
            listo = true;
            receptor.onInit(estado);
        } catch (Throwable error) {
            error("init", error);
        }
    }

    /** Debe llamarse en el hilo UI. */
    public void hablar(String identificador, String texto, boolean interrumpir) {
        if (cerrado) {
            return;
        }
        TextToSpeech motor = tts;
        if (!listo || motor == null) {
            receptor.onError("hablar", "no_inicializado");
            return;
        }
        // El foco de audio se pide pero nunca bloquea: si otro proceso lo
        // tiene (TalkBack, música), se habla igual.
        pedirFoco();
        try {
            Bundle parametros = new Bundle();
            parametros.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, volume);
            int modo = interrumpir ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD;
            int resultado = motor.speak(texto, modo, parametros, identificador);
            if (resultado == TextToSpeech.ERROR) {
                progreso("error", identificador, resultado);
            }
        } catch (Throwable error) {
            progreso("error", identificador, TextToSpeech.ERROR);
            error("hablar", error);
        }
    }

    /** Debe llamarse en el hilo UI. */
    public void parar() {
        TextToSpeech motor = tts;
        if (cerrado || motor == null || !listo) {
            return;
        }
        try {
            int resultado = motor.stop();
            if (resultado == TextToSpeech.ERROR) {
                receptor.onError("stop", "codigo_" + resultado);
            }
        } catch (Throwable error) {
            error("stop", error);
        }
    }

    /** Debe llamarse en el hilo UI. */
    public void liberarFoco() {
        foco = false;
        if (audioManager == null) {
            return;
        }
        try {
            audioManager.abandonAudioFocus(this);
        } catch (Throwable error) {
            if (!cerrado) {
                error("foco", error);
            } else {
                Log.w(TAG, "No se pudo liberar el foco al cerrar", error);
            }
        }
    }

    public void setRate(float valor) {
        rate = limitar(valor, 0.5f, 2.0f);
        TextToSpeech motor = tts;
        if (!cerrado && listo && motor != null) {
            motor.setSpeechRate(rate);
        }
    }

    public void setPitch(float valor) {
        pitch = limitar(valor, 0.5f, 2.0f);
        TextToSpeech motor = tts;
        if (!cerrado && listo && motor != null) {
            motor.setPitch(pitch);
        }
    }

    public void setVolume(float valor) {
        volume = limitar(valor, 0.0f, 1.0f);
    }

    /** Debe llamarse en el hilo UI. Es idempotente. */
    public void cerrar() {
        if (cerrado) {
            return;
        }
        cerrado = true;
        listo = false;
        TextToSpeech motor = tts;
        tts = null;
        if (motor != null) {
            try {
                motor.stop();
                motor.shutdown();
            } catch (Throwable error) {
                Log.w(TAG, "No se pudo cerrar TextToSpeech", error);
            }
        }
        liberarFoco();
    }

    @Override
    public void onAudioFocusChange(int cambio) {
        if (cerrado) {
            return;
        }
        foco = cambio > 0;
        receptor.onFoco(cambio);
    }

    private boolean pedirFoco() {
        if (foco) {
            return true;
        }
        if (audioManager == null) {
            return false;
        }
        try {
            int resultado = audioManager.requestAudioFocus(this, AudioManager.STREAM_MUSIC,
                    AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK);
            if (resultado == AudioManager.AUDIOFOCUS_REQUEST_GRANTED) {
                foco = true;
                return true;
            }
        } catch (Throwable error) {
            Log.w(TAG, "PUERTOBRAVO_TTS_FOCO no concedido; se habla igual", error);
            return false;
        }
        Log.w(TAG, "PUERTOBRAVO_TTS_FOCO no concedido; se habla igual");
        return false;
    }

    private void progreso(String tipo, String identificador, int codigo) {
        if (!cerrado) {
            receptor.onProgreso(tipo, identificador == null ? "" : identificador, codigo);
        }
    }

    private void error(String etapa, Throwable error) {
        if (!cerrado) {
            receptor.onError(etapa, error.getClass().getSimpleName());
        } else {
            Log.w(TAG, "Error al cerrar: " + etapa, error);
        }
    }

    private static float limitar(float valor, float minimo, float maximo) {
        return Math.max(minimo, Math.min(maximo, valor));
    }
}
