package org.puertobravo.ley;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.text.InputFilter;
import android.text.InputType;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Diálogo nativo de escritura: TalkBack lo lee como cualquier diálogo del sistema. */
public class PuertoBravoTeclado {
    public interface Receptor {
        void onResultado(boolean aceptado, String texto);
    }

    private static final String TAG = "PUERTOBRAVO_TECLADO";

    public static void mostrar(final Activity actividad, final String titulo,
                               final String etiqueta, final String inicial,
                               final String tipo, final int maximo,
                               final Receptor receptor) {
        actividad.runOnUiThread(new Runnable() {
            @Override public void run() {
                try {
                    LinearLayout caja = new LinearLayout(actividad);
                    caja.setOrientation(LinearLayout.VERTICAL);
                    int margen = (int) (16 * actividad.getResources().getDisplayMetrics().density);
                    caja.setPadding(margen, margen, margen, 0);
                    TextView rotulo = new TextView(actividad);
                    rotulo.setText(etiqueta);
                    EditText campo = new EditText(actividad);
                    campo.setId(View.generateViewId());
                    rotulo.setLabelFor(campo.getId());
                    campo.setContentDescription(titulo);
                    campo.setText(inicial == null ? "" : inicial);
                    campo.setSelection(campo.getText().length());
                    campo.setSingleLine(true);
                    if ("contrasena".equals(tipo)) {
                        campo.setInputType(InputType.TYPE_CLASS_TEXT
                                | InputType.TYPE_TEXT_VARIATION_PASSWORD);
                    } else if ("numero".equals(tipo)) {
                        campo.setInputType(InputType.TYPE_CLASS_NUMBER);
                    } else {
                        campo.setInputType(InputType.TYPE_CLASS_TEXT
                                | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
                    }
                    if (maximo > 0) {
                        campo.setFilters(new InputFilter[]{new InputFilter.LengthFilter(maximo)});
                    }
                    caja.addView(rotulo);
                    caja.addView(campo);
                    final boolean[] entregado = {false};
                    AlertDialog dialogo = new AlertDialog.Builder(actividad)
                            .setTitle(titulo)
                            .setView(caja)
                            .setPositiveButton("Aceptar", (d, w) -> {
                                if (!entregado[0]) {
                                    entregado[0] = true;
                                    receptor.onResultado(true, campo.getText().toString());
                                }
                            })
                            .setNegativeButton("Cancelar", (d, w) -> {
                                if (!entregado[0]) {
                                    entregado[0] = true;
                                    receptor.onResultado(false, "");
                                }
                            })
                            .setOnCancelListener(d -> {
                                if (!entregado[0]) {
                                    entregado[0] = true;
                                    receptor.onResultado(false, "");
                                }
                            })
                            .create();
                    if (dialogo.getWindow() != null) {
                        dialogo.getWindow().setSoftInputMode(
                                WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
                    }
                    dialogo.show();
                    campo.requestFocus();
                    InputMethodManager teclado = (InputMethodManager)
                            actividad.getSystemService(Context.INPUT_METHOD_SERVICE);
                    if (teclado != null) {
                        teclado.showSoftInput(campo, InputMethodManager.SHOW_IMPLICIT);
                    }
                    Log.i(TAG, "abierto tipo=" + tipo);
                } catch (Exception e) {
                    Log.e(TAG, "error=" + e.getClass().getSimpleName());
                    receptor.onResultado(false, "");
                }
            }
        });
    }
}
