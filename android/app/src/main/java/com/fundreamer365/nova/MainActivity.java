package com.fundreamer365.nova;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.Toast;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Locale;

/**
 * Приложение-пульт для Новы: оболочка вокруг страницы пульта, которую раздаёт Нова на компьютере.
 * Добавляет то, чего нет у браузера: свой значок, запоминание адреса, экран не гаснет, голосовой ввод.
 */
public class MainActivity extends Activity {
    private static final int REQ_AUDIO = 1;

    private WebView web;
    private SharedPreferences prefs;
    private SpeechRecognizer recognizer;
    private boolean pendingListen = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences("nova", MODE_PRIVATE);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0b0d1a"));
        setContentView(web);

        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);

        web.addJavascriptInterface(new Bridge(), "NovaApp");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    view.loadDataWithBaseURL(null, errorPage(), "text/html", "utf-8", null);
                }
            }
        });

        String server = prefs.getString("server", "");
        if (server.isEmpty()) {
            askServer();
        } else {
            web.loadUrl(server);
        }
    }

    private String errorPage() {
        return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='background:#0b0d1a;color:#eceeff;font-family:sans-serif;padding:24px'>"
                + "<h2>Не получилось связаться с компьютером</h2>"
                + "<p>Проверь, что Нова запущена на ПК, пульт включён в её настройках, а телефон в той же сети Wi-Fi.</p>"
                + "<button style='font-size:18px;padding:14px 22px;margin:6px 0' onclick='NovaApp.reload()'>Повторить</button><br>"
                + "<button style='font-size:18px;padding:14px 22px;margin:6px 0' onclick='NovaApp.changeServer()'>Сменить адрес</button>"
                + "</body></html>";
    }

    /** Спрашивает адрес Новы на компьютере (его показывает окно «Показать код подключения»). */
    private void askServer() {
        final EditText input = new EditText(this);
        input.setHint("http://192.168.0.10:8765");
        input.setSingleLine(true);
        String saved = prefs.getString("server", "");
        input.setText(saved.isEmpty() ? "http://" : saved);

        final boolean hasServer = !saved.isEmpty();
        new AlertDialog.Builder(this)
                .setTitle("Адрес Новы на компьютере")
                .setMessage("Возьми адрес в настройках Новы: «Показать код подключения». Телефон и компьютер должны быть в одной сети Wi-Fi.")
                .setView(input)
                .setCancelable(false)
                .setPositiveButton("Открыть", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        String url = input.getText().toString().trim();
                        if (url.isEmpty() || url.equals("http://")) {
                            Toast.makeText(MainActivity.this, "Введи адрес", Toast.LENGTH_SHORT).show();
                            askServer();
                            return;
                        }
                        if (!url.startsWith("http://") && !url.startsWith("https://")) {
                            url = "http://" + url;
                        }
                        prefs.edit().putString("server", url).apply();
                        web.loadUrl(url);
                    }
                })
                .setNegativeButton(hasServer ? "Отмена" : "Закрыть", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        if (!hasServer) {
                            finish();
                        }
                    }
                })
                .show();
    }

    /** Голосовой ввод: распознаёт речь и отдаёт текст странице пульта. */
    private void startVoice() {
        if (Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            pendingListen = true;
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_AUDIO);
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(this, "На телефоне нет службы распознавания речи", Toast.LENGTH_LONG).show();
            return;
        }
        if (recognizer != null) {
            recognizer.destroy();
        }
        recognizer = SpeechRecognizer.createSpeechRecognizer(this);
        recognizer.setRecognitionListener(new RecognitionListener() {
            @Override public void onReadyForSpeech(Bundle params) { }
            @Override public void onBeginningOfSpeech() { }
            @Override public void onRmsChanged(float rmsdB) { }
            @Override public void onBufferReceived(byte[] buffer) { }
            @Override public void onEndOfSpeech() { }
            @Override public void onPartialResults(Bundle partialResults) { }
            @Override public void onEvent(int eventType, Bundle params) { }

            @Override
            public void onError(int error) {
                Toast.makeText(MainActivity.this, "Не расслышала, попробуй ещё раз", Toast.LENGTH_SHORT).show();
            }

            @Override
            public void onResults(Bundle results) {
                ArrayList<String> list = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                if (list != null && !list.isEmpty()) {
                    web.evaluateJavascript("window.novaVoice && window.novaVoice(" + JSONObject.quote(list.get(0)) + ")", null);
                }
            }
        });

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault().toLanguageTag());
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        recognizer.startListening(intent);
        Toast.makeText(this, "Говори…", Toast.LENGTH_SHORT).show();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_AUDIO) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED && pendingListen) {
                pendingListen = false;
                startVoice();
            } else {
                pendingListen = false;
                Toast.makeText(this, "Без доступа к микрофону голосовой ввод не работает", Toast.LENGTH_LONG).show();
            }
        }
    }

    /** Методы, которые страница пульта вызывает через NovaApp.*. */
    private class Bridge {
        @JavascriptInterface
        public void listen() {
            runOnUiThread(new Runnable() {
                @Override public void run() { startVoice(); }
            });
        }

        @JavascriptInterface
        public void changeServer() {
            runOnUiThread(new Runnable() {
                @Override public void run() { askServer(); }
            });
        }

        @JavascriptInterface
        public void reload() {
            runOnUiThread(new Runnable() {
                @Override public void run() { web.loadUrl(prefs.getString("server", "")); }
            });
        }
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (recognizer != null) {
            recognizer.destroy();
        }
        web.destroy();
        super.onDestroy();
    }
}
