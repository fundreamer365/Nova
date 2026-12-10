package com.fundreamer365.nova;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.WindowManager;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.URL;
import java.util.ArrayList;
import java.util.Locale;

/**
 * Приложение-пульт для Новы: оболочка вокруг страницы пульта, которую раздаёт Нова на компьютере.
 * Добавляет то, чего нет у браузера: свой значок, запоминание адреса, экран не гаснет, голосовой ввод,
 * включение ПК по сети (Wake-on-LAN), скачивание файлов и автообновление самого приложения.
 */
public class MainActivity extends Activity {
    private static final int REQ_AUDIO = 1;
    private static final String RELEASES_API = "https://api.github.com/repos/fundreamer365/Nova/releases?per_page=30";

    private WebView web;
    private SharedPreferences prefs;
    private SpeechRecognizer recognizer;
    private boolean pendingListen = false;
    private long updateId = -1;

    private final BroadcastReceiver onDownloaded = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            long id = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1);
            if (id < 0 || id != updateId) return;
            try {
                DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                Uri uri = dm.getUriForDownloadedFile(id);
                if (uri == null) {
                    toast("Не получилось открыть скачанное обновление");
                    return;
                }
                Intent install = new Intent(Intent.ACTION_VIEW);
                install.setDataAndType(uri, "application/vnd.android.package-archive");
                install.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(install);
            } catch (Exception e) {
                toast("Не получилось запустить установку обновления");
            }
        }
    };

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
        web.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition, String mimeType, long contentLength) {
                downloadFile(url, URLUtil.guessFileName(url, contentDisposition, mimeType));
            }
        });

        IntentFilter filter = new IntentFilter(DownloadManager.ACTION_DOWNLOAD_COMPLETE);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(onDownloaded, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(onDownloaded, filter);
        }

        String server = prefs.getString("server", "");
        if (server.isEmpty()) {
            askServer();
        } else {
            web.loadUrl(server);
        }

        // Раз в 6 часов проверяем, не вышла ли новая версия приложения
        long now = System.currentTimeMillis();
        if (now - prefs.getLong("lastCheck", 0) > 6L * 3600 * 1000) {
            prefs.edit().putLong("lastCheck", now).apply();
            checkUpdate(false);
        }
    }

    private void toast(final String text) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
            }
        });
    }

    /** Страница, которая видна, когда связь с компьютером потеряна. Сама пробует подключиться каждые 6 секунд. */
    private String errorPage() {
        boolean hasMac = !prefs.getString("mac", "").isEmpty();
        return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='background:#0b0d1a;color:#eceeff;font-family:sans-serif;padding:24px'>"
                + "<div style='background:#b3261e;border-radius:12px;padding:14px 16px;margin-bottom:18px'>⚠ Связь с компьютером потеряна</div>"
                + "<p>Проверь, что компьютер включён, Нова запущена, пульт включён в её настройках, а телефон в той же сети Wi-Fi.</p>"
                + "<p style='color:#8d94c6'>Я пробую подключиться снова каждые несколько секунд…</p>"
                + "<button style='font-size:18px;padding:14px 22px;margin:6px 0' onclick='NovaApp.reload()'>Повторить сейчас</button><br>"
                + (hasMac ? "<button style='font-size:18px;padding:14px 22px;margin:6px 0' onclick='NovaApp.wake()'>Включить компьютер</button><br>" : "")
                + "<button style='font-size:18px;padding:14px 22px;margin:6px 0' onclick='NovaApp.changeServer()'>Сменить адрес</button>"
                + "<script>setInterval(function(){NovaApp.reload()},6000)</script>"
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

    /** Скачивание файла, который выбрали на странице пульта. */
    private void downloadFile(String url, String name) {
        try {
            DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
            req.setTitle(name);
            req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            try {
                req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
            } catch (Exception e) {
                req.setDestinationInExternalFilesDir(this, Environment.DIRECTORY_DOWNLOADS, name);
            }
            ((DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE)).enqueue(req);
            toast("Скачиваю: " + name);
        } catch (Exception e) {
            toast("Не получилось скачать файл");
        }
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
            toast("На телефоне нет службы распознавания речи");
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
                toast("Не расслышала, попробуй ещё раз");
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
        toast("Говори…");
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
                toast("Без доступа к микрофону голосовой ввод не работает");
            }
        }
    }

    /** Включение компьютера по сети (Wake-on-LAN): отправляет «магический пакет» на адрес сетевой карты. */
    private void wake() {
        final String mac = prefs.getString("mac", "");
        if (mac.isEmpty()) {
            toast("Адрес компьютера ещё не известен: один раз подключись к нему, пока он включён");
            return;
        }
        final String server = prefs.getString("server", "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    String[] hex = mac.split("[:-]");
                    if (hex.length != 6) throw new IllegalArgumentException("mac");
                    byte[] macBytes = new byte[6];
                    for (int i = 0; i < 6; i++) macBytes[i] = (byte) Integer.parseInt(hex[i], 16);
                    byte[] packet = new byte[6 + 16 * 6];
                    for (int i = 0; i < 6; i++) packet[i] = (byte) 0xff;
                    for (int i = 0; i < 16; i++) System.arraycopy(macBytes, 0, packet, 6 + i * 6, 6);

                    DatagramSocket socket = new DatagramSocket();
                    socket.setBroadcast(true);
                    socket.send(new DatagramPacket(packet, packet.length, InetAddress.getByName("255.255.255.255"), 9));
                    String host = Uri.parse(server).getHost();
                    if (host != null && host.matches("\\d+\\.\\d+\\.\\d+\\.\\d+")) {
                        String bc = host.substring(0, host.lastIndexOf('.')) + ".255";
                        socket.send(new DatagramPacket(packet, packet.length, InetAddress.getByName(bc), 9));
                    }
                    socket.close();
                    toast("Сигнал включения отправлен. Компьютер включится, если в его настройках разрешено включение по сети (обычно работает по кабелю).");
                } catch (Exception e) {
                    toast("Не получилось отправить сигнал включения");
                }
            }
        }).start();
    }

    private String appVersion() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "0";
        }
    }

    private static boolean isNewer(String a, String b) {
        String[] x = a.split("\\.");
        String[] y = b.split("\\.");
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int p = 0;
            int q = 0;
            try { p = i < x.length ? Integer.parseInt(x[i]) : 0; } catch (Exception e) { }
            try { q = i < y.length ? Integer.parseInt(y[i]) : 0; } catch (Exception e) { }
            if (p != q) return p > q;
        }
        return false;
    }

    /** Ищет на GitHub релизы вида app-vX.Y и предлагает обновиться. */
    private void checkUpdate(final boolean manual) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL(RELEASES_API).openConnection();
                    c.setConnectTimeout(8000);
                    c.setReadTimeout(8000);
                    c.setRequestProperty("User-Agent", "NovaRemote/" + appVersion());
                    c.setRequestProperty("Accept", "application/vnd.github+json");
                    BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), "UTF-8"));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = r.readLine()) != null) sb.append(line);
                    r.close();

                    JSONArray arr = new JSONArray(sb.toString());
                    String bestVer = null;
                    String bestUrl = null;
                    for (int i = 0; i < arr.length(); i++) {
                        JSONObject rel = arr.getJSONObject(i);
                        String tag = rel.optString("tag_name", "");
                        if (!tag.startsWith("app-v") || rel.optBoolean("draft", false)) continue;
                        String ver = tag.substring(5);
                        JSONArray assets = rel.optJSONArray("assets");
                        if (assets == null) continue;
                        for (int j = 0; j < assets.length(); j++) {
                            JSONObject a = assets.getJSONObject(j);
                            if ("Nova-Remote.apk".equals(a.optString("name")) && (bestVer == null || isNewer(ver, bestVer))) {
                                bestVer = ver;
                                bestUrl = a.optString("browser_download_url");
                            }
                        }
                    }
                    final String v = bestVer;
                    final String u = bestUrl;
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            if (v != null && isNewer(v, appVersion())) {
                                offerUpdate(v, u);
                            } else if (manual) {
                                Toast.makeText(MainActivity.this, "У тебя последняя версия (" + appVersion() + ")", Toast.LENGTH_LONG).show();
                            }
                        }
                    });
                } catch (Exception e) {
                    if (manual) toast("Не получилось проверить обновления");
                }
            }
        }).start();
    }

    private void offerUpdate(String version, final String url) {
        new AlertDialog.Builder(this)
                .setTitle("Доступна новая версия " + version)
                .setMessage("Сейчас установлена " + appVersion() + ". Скачать и установить обновление?")
                .setPositiveButton("Обновить", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        downloadApk(url);
                    }
                })
                .setNegativeButton("Позже", null)
                .show();
    }

    private void downloadApk(String url) {
        try {
            if (Build.VERSION.SDK_INT >= 26 && !getPackageManager().canRequestPackageInstalls()) {
                toast("Разреши установку из этого источника, вернись и нажми «Обновить» ещё раз");
                startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())));
                return;
            }
            File old = new File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "Nova-Remote-update.apk");
            if (old.exists()) old.delete();
            DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
            req.setTitle("Нова: обновление приложения");
            req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            req.setMimeType("application/vnd.android.package-archive");
            req.setDestinationInExternalFilesDir(this, Environment.DIRECTORY_DOWNLOADS, "Nova-Remote-update.apk");
            updateId = ((DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE)).enqueue(req);
            toast("Скачиваю обновление…");
        } catch (Exception e) {
            // запасной путь: пусть скачает браузер
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (Exception e2) {
                toast("Не получилось скачать обновление");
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

        @JavascriptInterface
        public void setMac(String mac) {
            if (mac != null && mac.matches("([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}")) {
                prefs.edit().putString("mac", mac).apply();
            }
        }

        @JavascriptInterface
        public boolean hasMac() {
            return !prefs.getString("mac", "").isEmpty();
        }

        @JavascriptInterface
        public void wake() {
            MainActivity.this.wake();
        }

        @JavascriptInterface
        public String appVersion() {
            return MainActivity.this.appVersion();
        }

        @JavascriptInterface
        public void checkUpdate() {
            MainActivity.this.checkUpdate(true);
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
        try { unregisterReceiver(onDownloaded); } catch (Exception e) { }
        if (recognizer != null) {
            recognizer.destroy();
        }
        web.destroy();
        super.onDestroy();
    }
}
