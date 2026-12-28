# ==============================================================================
# VolCall v3.2.3 — Universal Hardware & Sensor Call Controller
# Developer: Rey Buenaventura
# GitHub Repo: https://github.com/buenaventurarey260-oss/volcall
# Output: /content/VolCall_v3.2.3.apk (versionCode=44, versionName="3.2.3")
# ==============================================================================
import os, subprocess, shlex, shutil, glob, zipfile

PROJECT_DIR = "/content/volcall_src"
SDK_ROOT = "/content/android_sdk"
DRIVE_KEYSTORE = "/content/drive/MyDrive/VolCall_Keys/volcall_release.jks"
DRIVE_MOUNTED = os.path.isdir("/content/drive/MyDrive")
if DRIVE_MOUNTED:
    os.makedirs(os.path.dirname(DRIVE_KEYSTORE), exist_ok=True)
    KEYSTORE_PATH = DRIVE_KEYSTORE
else:
    print("WARNING: Google Drive is NOT mounted! Using temporary /content/volcall_release.jks (will NOT match your permanent Drive keystore).")
    KEYSTORE_PATH = "/content/volcall_release.jks"
APK_OUT = "/content/VolCall_v3.2.3.apk"
CMDLINE_URL = "https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip"

def run(cmd, check=True):
    print(f">>> {cmd}")
    res = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print(res.stderr)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {cmd}")
    return res

# 1. Ensure JDK 17 + zip/unzip/wget (supports both amd64 & arm64 Colab runtimes)
def find_jdk17():
    for cand in ["/usr/lib/jvm/java-17-openjdk-amd64", "/usr/lib/jvm/java-17-openjdk-arm64"] + sorted(glob.glob("/usr/lib/jvm/java-17-openjdk-*")):
        if os.path.exists(f"{cand}/bin/javac"):
            return cand
    return None

JDK17_HOME = find_jdk17()
if not JDK17_HOME or not all(shutil.which(x) for x in ["zip", "unzip", "wget"]):
    run("apt-get update -qq && apt-get install -y -qq openjdk-17-jdk-headless unzip zip wget > /dev/null")
    JDK17_HOME = find_jdk17()

if JDK17_HOME:
    os.environ["JAVA_HOME"] = JDK17_HOME
    os.environ["PATH"] = f"{JDK17_HOME}/bin:" + os.environ["PATH"]

os.environ["ANDROID_SDK_ROOT"] = SDK_ROOT
os.environ["ANDROID_HOME"] = SDK_ROOT
os.environ["PATH"] = f"{SDK_ROOT}/cmdline-tools/latest/bin:{SDK_ROOT}/build-tools/35.0.0:" + os.environ["PATH"]

if not os.path.exists(f"{SDK_ROOT}/platforms/android-35/android.jar") or not os.path.exists(f"{SDK_ROOT}/build-tools/35.0.0/aapt2"):
    os.makedirs(f"{SDK_ROOT}/cmdline-tools", exist_ok=True)
    zip_path = "/content/cmdline-tools.zip"
    if not os.path.exists(zip_path) or not zipfile.is_zipfile(zip_path):
        if os.path.exists(zip_path):
            os.remove(zip_path)
        run(f"wget -q --tries=3 -O {zip_path} {CMDLINE_URL}")
    run(f"rm -rf {SDK_ROOT}/cmdline-tools/latest {SDK_ROOT}/cmdline-tools/cmdline-tools")
    run(f"unzip -q -o {zip_path} -d {SDK_ROOT}/cmdline-tools")
    run(f"mv {SDK_ROOT}/cmdline-tools/cmdline-tools {SDK_ROOT}/cmdline-tools/latest")
    run(f"chmod +x {SDK_ROOT}/cmdline-tools/latest/bin/sdkmanager")
    run(f"yes | {SDK_ROOT}/cmdline-tools/latest/bin/sdkmanager --sdk_root={SDK_ROOT} --licenses > /dev/null 2>&1 || true")
    run(f"yes | {SDK_ROOT}/cmdline-tools/latest/bin/sdkmanager --sdk_root={SDK_ROOT} 'platforms;android-35' 'build-tools;35.0.0'")

# 2. Prepare clean project directories
if os.path.exists(PROJECT_DIR):
    shutil.rmtree(PROJECT_DIR)

PKG_PATH = f"{PROJECT_DIR}/src/com/reybuenaventura/volcall"
os.makedirs(PKG_PATH, exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/res/xml", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/res/drawable", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/res/values", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/res/raw", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/build/gen", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/build/classes", exist_ok=True)
os.makedirs(f"{PROJECT_DIR}/build/dex", exist_ok=True)

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))

# 3. AndroidManifest.xml
write_file(f"{PROJECT_DIR}/AndroidManifest.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.reybuenaventura.volcall"
    android:versionCode="44"
    android:versionName="3.2.3">

    <uses-sdk android:minSdkVersion="29" android:targetSdkVersion="35" />

    <uses-permission android:name="android.permission.READ_PHONE_STATE" />
    <uses-permission android:name="android.permission.ANSWER_PHONE_CALLS" />
    <uses-permission android:name="android.permission.READ_CONTACTS" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />

    <queries>
        <intent>
            <action android:name="android.intent.action.TTS_SERVICE" />
        </intent>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="tg" />
        </intent>
    </queries>

    <application
        android:allowBackup="true"
        android:enableOnBackInvokedCallback="true"
        android:icon="@drawable/ic_volcall"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.DeviceDefault.NoActionBar">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTask"
            android:resizeableActivity="true"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".VolCallAccessibilityService"
            android:exported="false"
            android:label="@string/app_name"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>

        <service
            android:name=".VolCallNotificationListener"
            android:exported="false"
            android:label="@string/app_name"
            android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE">
            <intent-filter>
                <action android:name="android.service.notification.NotificationListenerService" />
            </intent-filter>
        </service>

        <service
            android:name=".VolCallTileService"
            android:exported="true"
            android:icon="@drawable/ic_volcall"
            android:label="@string/app_name"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
        </service>

        <receiver
            android:name=".BootRebindReceiver"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.LOCKED_BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>

        <provider
            android:name=".VolCallApkProvider"
            android:authorities="com.reybuenaventura.volcall.apkprovider"
            android:exported="false"
            android:grantUriPermissions="true" />

    </application>

    <queries>
        <package android:name="com.facebook.orca" />
        <package android:name="com.facebook.mlite" />
        <package android:name="com.whatsapp" />
        <package android:name="com.whatsapp.w4b" />
        <package android:name="org.telegram.messenger" />
        <package android:name="org.thunderdog.challegram" />
        <package android:name="com.viber.voip" />
        <package android:name="com.zhiliaoapp.musically" />
        <package android:name="com.ss.android.ugc.trill" />
    </queries>
</manifest>
''')

# 3b. Built-in Polyphonic Per-App Ringtones (res/raw/ring_*.wav)
import math as _math, struct as _struct, wave as _wave

def _write_poly_ringtone(path, notes, total_sec=2.4, sr=22050):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    n_samples = int(total_sec * sr)
    mix = [0.0] * n_samples
    for start_s, dur_s, freqs, amp, timbre in notes:
        i0 = int(start_s * sr)
        n = int(dur_s * sr)
        for k in range(n):
            idx = i0 + k
            if idx >= n_samples:
                break
            t = k / float(sr)
            # Smooth attack + exponential musical decay
            att = min(1.0, t / 0.012)
            rel = min(1.0, (dur_s - t) / 0.025) if (dur_s - t) < 0.025 else 1.0
            dec = _math.exp(-t * (2.6 if timbre == "bell" else (4.2 if timbre == "marimba" else 1.6)))
            env = att * rel * dec
            val = 0.0
            for f in freqs:
                if timbre == "bell":
                    val += 0.65 * _math.sin(2.0 * _math.pi * f * t) + 0.25 * _math.sin(4.0 * _math.pi * f * t) + 0.10 * _math.sin(6.0 * _math.pi * f * t)
                elif timbre == "marimba":
                    val += 0.80 * _math.sin(2.0 * _math.pi * f * t) + 0.20 * _math.sin(8.0 * _math.pi * f * t)
                elif timbre == "synth":
                    val += 0.60 * _math.sin(2.0 * _math.pi * f * t) + 0.28 * _math.sin(4.0 * _math.pi * f * t) + 0.12 * _math.sin(6.0 * _math.pi * f * t)
                else:
                    # Classic dual-tone phone bell
                    val += 0.75 * _math.sin(2.0 * _math.pi * f * t) + 0.25 * _math.sin(2.0 * _math.pi * (f + 16.0) * t)
            mix[idx] += (val / max(1, len(freqs))) * env * amp
    peak = max((abs(x) for x in mix), default=1.0)
    scale = 26000.0 / max(peak, 0.001)
    pcm = _struct.pack("<" + "h" * n_samples, *(max(-32767, min(32767, int(x * scale))) for x in mix))
    with _wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm)

# SIM: Classic warm dual-tone telephone ring
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_sim.wav", [
    (0.00, 0.42, [440.0, 480.0], 0.9, "phone"),
    (0.50, 0.42, [440.0, 480.0], 0.9, "phone"),
    (1.25, 0.42, [440.0, 480.0], 0.9, "phone"),
], total_sec=2.3)

# Messenger: Bright bouncy ascending chime chord
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_messenger.wav", [
    (0.00, 0.22, [523.25, 659.25], 0.9, "bell"),
    (0.18, 0.22, [659.25, 783.99], 0.9, "bell"),
    (0.36, 0.24, [783.99, 1046.50], 0.95, "bell"),
    (0.56, 0.40, [1046.50, 1318.51], 1.0, "bell"),
    (1.05, 0.20, [783.99, 1046.50], 0.85, "bell"),
    (1.24, 0.42, [1046.50, 1567.98], 0.95, "bell"),
], total_sec=2.3)

# WhatsApp: Warm rhythmic marimba melody
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_whatsapp.wav", [
    (0.00, 0.22, [659.25], 0.9, "marimba"),
    (0.20, 0.22, [783.99], 0.9, "marimba"),
    (0.40, 0.28, [987.77, 659.25], 1.0, "marimba"),
    (0.72, 0.22, [783.99], 0.9, "marimba"),
    (0.94, 0.34, [659.25, 493.88], 0.95, "marimba"),
    (1.36, 0.28, [987.77, 1318.51], 0.9, "marimba"),
], total_sec=2.3)

# Telegram: Airy crystal sparkling arpeggio
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_telegram.wav", [
    (0.00, 0.28, [587.33, 880.00], 0.85, "bell"),
    (0.16, 0.28, [739.99, 1174.66], 0.9, "bell"),
    (0.32, 0.28, [880.00, 1479.98], 0.95, "bell"),
    (0.48, 0.46, [1174.66, 1760.00], 1.0, "bell"),
    (1.04, 0.36, [880.00, 1174.66], 0.85, "bell"),
], total_sec=2.2)

# Viber: Energetic crisp double-trill bell
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_viber.wav", [
    (0.00, 0.12, [880.00, 1318.51], 0.95, "bell"),
    (0.13, 0.12, [1108.73, 1661.22], 0.95, "bell"),
    (0.26, 0.12, [880.00, 1318.51], 0.95, "bell"),
    (0.39, 0.26, [1108.73, 1661.22], 1.0, "bell"),
    (0.86, 0.12, [880.00, 1318.51], 0.95, "bell"),
    (0.99, 0.12, [1108.73, 1661.22], 0.95, "bell"),
    (1.12, 0.28, [1318.51, 1760.00], 1.0, "bell"),
], total_sec=2.2)

# TikTok: Modern upbeat pop-synth pulse
_write_poly_ringtone(f"{PROJECT_DIR}/res/raw/ring_tiktok.wav", [
    (0.00, 0.18, [698.46, 1046.50], 0.95, "synth"),
    (0.18, 0.18, [880.00, 1318.51], 0.95, "synth"),
    (0.36, 0.24, [1046.50, 1567.98], 1.0, "synth"),
    (0.64, 0.16, [880.00], 0.9, "synth"),
    (0.82, 0.18, [783.99, 1174.66], 0.95, "synth"),
    (1.02, 0.36, [1046.50, 1396.91, 1760.00], 1.0, "synth"),
], total_sec=2.2)

# Battery & Charger tones (50 selectable chimes) are synthesized in-memory by BatteryToneSynth.java

# 4. XML Resources
write_file(f"{PROJECT_DIR}/res/values/strings.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">VolCall</string>
    <string name="accessibility_desc">VolCall hardware-button and Raise-to-Ear call controller for SIM and VoIP calls.</string>
</resources>
''')

write_file(f"{PROJECT_DIR}/res/xml/accessibility_service_config.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:accessibilityFlags="flagRequestFilterKeyEvents|flagRetrieveInteractiveWindows|flagReportViewIds"
    android:canPerformGestures="true"
    android:canRequestFilterKeyEvents="true"
    android:canRetrieveWindowContent="true"
    android:description="@string/accessibility_desc"
    android:notificationTimeout="60" />
''')

write_file(f"{PROJECT_DIR}/res/drawable/ic_volcall.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#1565C0"
        android:pathData="M24,0 L84,0 Q108,0 108,24 L108,84 Q108,108 84,108 L24,108 Q0,108 0,84 L0,24 Q0,0 24,0 Z" />
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M37,30 C35,30 33,32 33,34 C33,57 51,75 74,75 C76,75 78,73 78,71 L78,63 C78,61 76,59 74,59 C70,59 66,58 62,57 C61,56.7 59.5,57 58.6,58 L54,62.6 C48.2,59.5 43.5,54.8 40.4,49 L45,44.4 C46,43.5 46.3,42 46,41 C45,37 44,33 44,29 C44,27 42,25 40,25 L37,30 Z" />
    <path
        android:fillColor="#90CAF9"
        android:pathData="M62,30 L74,30 L74,36 L62,36 Z M66,26 L70,26 L70,40 L66,40 Z" />
</vector>
''')

# 5. Java Source: Prefs.java
write_file(f"{PKG_PATH}/Prefs.java", r'''
package com.reybuenaventura.volcall;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.Calendar;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

public class Prefs {
    private static final String NAME = "volcall_prefs_v2";
    private final SharedPreferences sp;

    public Prefs(Context ctx) {
        this.sp = ctx.getApplicationContext().getSharedPreferences(NAME, Context.MODE_PRIVATE);
    }

    public boolean isSetupDone() { return sp.getBoolean("setupDone", false); }
    public void setSetupDone(boolean v) { sp.edit().putBoolean("setupDone", v).apply(); }

    public boolean isRaiseToEarEnabled() { return sp.getBoolean("raiseToEarEnabled", true); }
    public void setRaiseToEarEnabled(boolean v) { sp.edit().putBoolean("raiseToEarEnabled", v).apply(); }

    public boolean isVolUpEnabled() { return sp.getBoolean("volUpEnabled", true); }
    public void setVolUpEnabled(boolean v) { sp.edit().putBoolean("volUpEnabled", v).apply(); }

    public boolean isVolDownEnabled() { return sp.getBoolean("volDownEnabled", true); }
    public void setVolDownEnabled(boolean v) { sp.edit().putBoolean("volDownEnabled", v).apply(); }

    public boolean isPowerVoipEndEnabled() { return sp.getBoolean("powerVoipEndEnabled", true); }
    public void setPowerVoipEndEnabled(boolean v) { sp.edit().putBoolean("powerVoipEndEnabled", v).apply(); }

    public boolean isComboDeclineEnabled() { return sp.getBoolean("comboDeclineEnabled", true); }
    public void setComboDeclineEnabled(boolean v) { sp.edit().putBoolean("comboDeclineEnabled", v).apply(); }

    public boolean isAnnouncerEnabled() { return sp.getBoolean("announcerEnabled", true); }
    public void setAnnouncerEnabled(boolean v) { sp.edit().putBoolean("announcerEnabled", v).apply(); }

    public boolean isVoiceFeedbackEnabled() { return sp.getBoolean("voiceFeedbackEnabled", true); }
    public void setVoiceFeedbackEnabled(boolean v) { sp.edit().putBoolean("voiceFeedbackEnabled", v).apply(); }

    public boolean isHapticEnabled() { return sp.getBoolean("hapticEnabled", true); }
    public void setHapticEnabled(boolean v) { sp.edit().putBoolean("hapticEnabled", v).apply(); }

    public int getThemeMode() { return sp.getInt("themeMode", 0); } // 0=System, 1=Light, 2=Dark
    public void setThemeMode(int v) { sp.edit().putInt("themeMode", v).apply(); }

    public boolean isDynamicColorEnabled() { return sp.getBoolean("dynamicColorEnabled", true); }
    public void setDynamicColorEnabled(boolean v) { sp.edit().putBoolean("dynamicColorEnabled", v).apply(); }

    public static final String[] LANG_CODES = new String[]{"en", "en-GB", "en-AU", "en-CA", "en-NZ", "en-IE", "en-ZA", "en-IN", "en-SG", "fil"};
    public static final String[] LANG_LABELS = new String[]{
        "English (United States)",
        "English (United Kingdom)",
        "English (Australia)",
        "English (Canada)",
        "English (New Zealand)",
        "English (Ireland)",
        "English (South Africa)",
        "English (India)",
        "English (Singapore)",
        "Filipino (Tagalog)"
    };
    private static String normalizeLang(String v) {
        if (v == null) return "en";
        for (String c : LANG_CODES) {
            if (c.equalsIgnoreCase(v.trim())) return c;
        }
        return "en";
    }
    public static int getLangIndex(String code) {
        for (int i = 0; i < LANG_CODES.length; i++) {
            if (LANG_CODES[i].equalsIgnoreCase(code)) return i;
        }
        return 0;
    }
    public static String getLangDisplayName(String code) {
        return LANG_LABELS[getLangIndex(code)];
    }
    public String getLanguage() { return normalizeLang(sp.getString("language", "en")); }
    public void setLanguage(String v) { sp.edit().putString("language", normalizeLang(v)).apply(); }
    public boolean isFil() { return "fil".equals(getLanguage()); }

    public String getTtsEngine() { return sp.getString("ttsEngine", ""); }
    public void setTtsEngine(String v) { sp.edit().putString("ttsEngine", v == null ? "" : v).apply(); }

    // 0.0f = System Default, otherwise 0.25f..5.0f
    public float getTtsSpeed() { return sp.getFloat("ttsSpeed", 0.0f); }
    public void setTtsSpeed(float v) {
        float val = (v <= 0.01f) ? 0.0f : Math.max(0.25f, Math.min(5.0f, v));
        sp.edit().putFloat("ttsSpeed", val).apply();
    }

    // 0.0f = System Default, otherwise 0.5f..2.0f
    public float getTtsPitch() { return sp.getFloat("ttsPitch", 0.0f); }
    public void setTtsPitch(float v) {
        float val = (v <= 0.01f) ? 0.0f : Math.max(0.5f, Math.min(2.0f, v));
        sp.edit().putFloat("ttsPitch", val).apply();
    }

    public String getTtsVoiceName() { return sp.getString("ttsVoiceName", ""); }
    public void setTtsVoiceName(String v) { sp.edit().putString("ttsVoiceName", v == null ? "" : v).apply(); }

    // 0.1f..1.0f independent TTS volume
    public float getTtsVolume() { return sp.getFloat("ttsVolume", 1.0f); }
    public void setTtsVolume(float v) {
        float val = Math.max(0.1f, Math.min(1.0f, v));
        sp.edit().putFloat("ttsVolume", val).apply();
    }

    // 1, 2, 3, or 0 (continuous while ringing)
    public int getAnnouncerRepeatCount() { return sp.getInt("announcerRepeatCount", 3); }
    public void setAnnouncerRepeatCount(int v) {
        int val = (v == 0 || v == 1 || v == 2 || v == 3) ? v : 3;
        sp.edit().putInt("announcerRepeatCount", val).apply();
    }

    // 1000, 2000, or 3000 ms
    public int getAnnouncerRepeatDelayMs() { return sp.getInt("announcerRepeatDelayMs", 2000); }
    public void setAnnouncerRepeatDelayMs(int v) {
        int val = Math.max(1000, Math.min(3000, v));
        sp.edit().putInt("announcerRepeatDelayMs", val).apply();
    }

    public boolean isUnknownNumberDigits() { return sp.getBoolean("unknownNumberDigits", true); }
    public void setUnknownNumberDigits(boolean v) { sp.edit().putBoolean("unknownNumberDigits", v).apply(); }

    public boolean isHeadsetOnlyAnnouncer() { return sp.getBoolean("headsetOnlyAnnouncer", false); }
    public void setHeadsetOnlyAnnouncer(boolean v) { sp.edit().putBoolean("headsetOnlyAnnouncer", v).apply(); }

    public boolean isRespectSilentDnd() { return sp.getBoolean("respectSilentDnd", true); }
    public void setRespectSilentDnd(boolean v) { sp.edit().putBoolean("respectSilentDnd", v).apply(); }

    // Smart Call Features
    public boolean isAutoSpeakerEnabled() { return sp.getBoolean("autoSpeakerEnabled", false); }
    public void setAutoSpeakerEnabled(boolean v) { sp.edit().putBoolean("autoSpeakerEnabled", v).apply(); }

    public boolean isAutoAnswerHeadsetEnabled() { return sp.getBoolean("autoAnswerHeadsetEnabled", false); }
    public void setAutoAnswerHeadsetEnabled(boolean v) { sp.edit().putBoolean("autoAnswerHeadsetEnabled", v).apply(); }

    public int getAutoAnswerDelaySec() { return sp.getInt("autoAnswerDelaySec", 3); }
    public void setAutoAnswerDelaySec(int v) {
        int val = (v == 2 || v == 3 || v == 5 || v == 8) ? v : 3;
        sp.edit().putInt("autoAnswerDelaySec", val).apply();
    }

    public boolean isAutoAnswerContactsOnly() { return sp.getBoolean("autoAnswerContactsOnly", true); }
    public void setAutoAnswerContactsOnly(boolean v) { sp.edit().putBoolean("autoAnswerContactsOnly", v).apply(); }

    public boolean isHeadsetButtonEnabled() { return sp.getBoolean("headsetButtonEnabled", true); }
    public void setHeadsetButtonEnabled(boolean v) { sp.edit().putBoolean("headsetButtonEnabled", v).apply(); }

    public boolean isVolcallPaused() { return sp.getBoolean("volcallPaused", false); }
    public void setVolcallPaused(boolean v) { sp.edit().putBoolean("volcallPaused", v).apply(); }

    public boolean isQuietHoursEnabled() { return sp.getBoolean("quietHoursEnabled", false); }
    public void setQuietHoursEnabled(boolean v) { sp.edit().putBoolean("quietHoursEnabled", v).apply(); }

    public int getQuietStartHour() { return sp.getInt("quietStartHour", 22); }
    public void setQuietStartHour(int h) { sp.edit().putInt("quietStartHour", Math.max(0, Math.min(23, h))).apply(); }

    public int getQuietEndHour() { return sp.getInt("quietEndHour", 6); }
    public void setQuietEndHour(int h) { sp.edit().putInt("quietEndHour", Math.max(0, Math.min(23, h))).apply(); }

    public boolean isInQuietHoursNow() {
        if (!isQuietHoursEnabled()) return false;
        int start = getQuietStartHour();
        int end = getQuietEndHour();
        if (start == end) return false;
        int cur = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        if (start < end) {
            return cur >= start && cur < end;
        }
        return cur >= start || cur < end;
    }

    public boolean isCallStateCueEnabled() { return sp.getBoolean("callStateCueEnabled", true); }
    public void setCallStateCueEnabled(boolean v) { sp.edit().putBoolean("callStateCueEnabled", v).apply(); }

    // Per-App VoIP Filters
    public boolean isVoipMessengerEnabled() { return sp.getBoolean("voipMessenger", true); }
    public void setVoipMessengerEnabled(boolean v) { sp.edit().putBoolean("voipMessenger", v).apply(); }

    public boolean isVoipWhatsappEnabled() { return sp.getBoolean("voipWhatsapp", true); }
    public void setVoipWhatsappEnabled(boolean v) { sp.edit().putBoolean("voipWhatsapp", v).apply(); }

    public boolean isVoipViberEnabled() { return sp.getBoolean("voipViber", true); }
    public void setVoipViberEnabled(boolean v) { sp.edit().putBoolean("voipViber", v).apply(); }

    public boolean isVoipTelegramEnabled() { return sp.getBoolean("voipTelegram", true); }
    public void setVoipTelegramEnabled(boolean v) { sp.edit().putBoolean("voipTelegram", v).apply(); }

    public boolean isVoipTiktokEnabled() { return sp.getBoolean("voipTiktok", true); }
    public void setVoipTiktokEnabled(boolean v) { sp.edit().putBoolean("voipTiktok", v).apply(); }

    public boolean isVoipPackageEnabled(String pkg) {
        if (pkg == null) return false;
        if ("com.facebook.orca".equals(pkg) || "com.facebook.mlite".equals(pkg)) return isVoipMessengerEnabled();
        if ("com.whatsapp".equals(pkg) || "com.whatsapp.w4b".equals(pkg)) return isVoipWhatsappEnabled();
        if ("com.viber.voip".equals(pkg)) return isVoipViberEnabled();
        if ("org.telegram.messenger".equals(pkg) || "org.thunderdog.challegram".equals(pkg)) return isVoipTelegramEnabled();
        if ("com.zhiliaoapp.musically".equals(pkg) || "com.ss.android.ugc.trill".equals(pkg)) return isVoipTiktokEnabled();
        return true;
    }

    public String getVipContacts() { return sp.getString("vipContacts", ""); }
    public void setVipContacts(String v) { sp.edit().putString("vipContacts", v == null ? "" : v.trim()).apply(); }

    public String getCustomAnnouncePrefix() { return sp.getString("customAnnouncePrefix", ""); }
    public void setCustomAnnouncePrefix(String v) { sp.edit().putString("customAnnouncePrefix", v == null ? "" : v.trim()).apply(); }


    public boolean isAutoCheckUpdatesEnabled() { return sp.getBoolean("autoCheckUpdatesEnabled", true); }
    public void setAutoCheckUpdatesEnabled(boolean v) { sp.edit().putBoolean("autoCheckUpdatesEnabled", v).apply(); }

    public String getLastError() { return sp.getString("lastError", ""); }
    public void setLastError(String v) { sp.edit().putString("lastError", v == null ? "" : v.trim()).apply(); }

    public boolean isAutoSpeakerOnAnswerEnabled() { return sp.getBoolean("autoSpeakerOnAnswerEnabled", false); }
    public void setAutoSpeakerOnAnswerEnabled(boolean v) { sp.edit().putBoolean("autoSpeakerOnAnswerEnabled", v).apply(); }

    public boolean isCallDurationSummaryEnabled() { return sp.getBoolean("callDurationSummaryEnabled", false); }
    public void setCallDurationSummaryEnabled(boolean v) { sp.edit().putBoolean("callDurationSummaryEnabled", v).apply(); }

    public boolean isMissedCallAlertEnabled() { return sp.getBoolean("missedCallAlertEnabled", false); }
    public void setMissedCallAlertEnabled(boolean v) { sp.edit().putBoolean("missedCallAlertEnabled", v).apply(); }

    public String getMutedContacts() { return sp.getString("mutedContacts", ""); }
    public void setMutedContacts(String v) { sp.edit().putString("mutedContacts", v == null ? "" : v.trim()).apply(); }

    public int getAnnouncerStartDelayMs() { return sp.getInt("announcerStartDelayMs", 0); }
    public void setAnnouncerStartDelayMs(int v) {
        int clamped = Math.max(0, Math.min(5000, v));
        sp.edit().putInt("announcerStartDelayMs", clamped).apply();
    }

    public String getCustomContactAliases() { return sp.getString("customContactAliases", ""); }
    public void setCustomContactAliases(String v) { sp.edit().putString("customContactAliases", v == null ? "" : v.trim()).apply(); }

    public boolean isChargerVoiceAlertEnabled() { return sp.getBoolean("chargerVoiceAlertEnabled", false) || sp.getBoolean("lowBatteryWarnEnabled", false); }
    public void setChargerVoiceAlertEnabled(boolean v) { sp.edit().putBoolean("chargerVoiceAlertEnabled", v).remove("lowBatteryWarnEnabled").apply(); }

    public int getBatteryToneConnected() { return sp.getInt("batteryToneConnected", 1); }
    public void setBatteryToneConnected(int v) { sp.edit().putInt("batteryToneConnected", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, v))).apply(); }

    public int getBatteryToneDisconnected() { return sp.getInt("batteryToneDisconnected", 2); }
    public void setBatteryToneDisconnected(int v) { sp.edit().putInt("batteryToneDisconnected", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, v))).apply(); }

    public int getBatteryToneFull() { return sp.getInt("batteryToneFull", 3); }
    public void setBatteryToneFull(int v) { sp.edit().putInt("batteryToneFull", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, v))).apply(); }

    public int getBatteryToneLow() { return sp.getInt("batteryToneLow", 4); }
    public void setBatteryToneLow(int v) { sp.edit().putInt("batteryToneLow", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, v))).apply(); }

    public int getTalkingClockIntervalMin() { return sp.getInt("talkingClockIntervalMin", 0); }
    public void setTalkingClockIntervalMin(int v) {
        int val = 0;
        for (int opt : TalkingClock.INTERVAL_OPTIONS) {
            if (opt == v) { val = opt; break; }
        }
        sp.edit().putInt("talkingClockIntervalMin", val).apply();
    }

    public int getTalkingClockVoiceId() { return sp.getInt("talkingClockVoiceId", 0); }
    public void setTalkingClockVoiceId(int v) { sp.edit().putInt("talkingClockVoiceId", Math.max(0, Math.min(TalkingClock.VOICE_COUNT, v))).apply(); }

    public int getTalkingClockChimeId() { return sp.getInt("talkingClockChimeId", 1); }
    public void setTalkingClockChimeId(int v) { sp.edit().putInt("talkingClockChimeId", Math.max(0, Math.min(ClockChimeSynth.CHIME_COUNT, v))).apply(); }

    public boolean isTalkingClock24h() { return sp.getBoolean("talkingClock24h", false); }
    public void setTalkingClock24h(boolean v) { sp.edit().putBoolean("talkingClock24h", v).apply(); }

    public boolean isHeadsetPlugAlertEnabled() { return sp.getBoolean("headsetPlugAlertEnabled", true); }
    public void setHeadsetPlugAlertEnabled(boolean v) { sp.edit().putBoolean("headsetPlugAlertEnabled", v).apply(); }

    public int getCallTimeReminderMin() { return sp.getInt("callTimeReminderMin", 0); }
    public void setCallTimeReminderMin(int v) {
        int clamped = (v == 5 || v == 10 || v == 15) ? v : 0;
        sp.edit().putInt("callTimeReminderMin", clamped).apply();
    }

    public boolean isAutoMuteOnAnswerEnabled() { return sp.getBoolean("autoMuteOnAnswerEnabled", false); }
    public void setAutoMuteOnAnswerEnabled(boolean v) { sp.edit().putBoolean("autoMuteOnAnswerEnabled", v).apply(); }

    public boolean isSilenceGroupCallsEnabled() { return sp.getBoolean("silenceGroupCallsEnabled", false); }
    public void setSilenceGroupCallsEnabled(boolean v) { sp.edit().putBoolean("silenceGroupCallsEnabled", v).apply(); }

    public String getAutoDeclineContacts() { return sp.getString("autoDeclineContacts", ""); }
    public void setAutoDeclineContacts(String v) { sp.edit().putString("autoDeclineContacts", v == null ? "" : v.trim()).apply(); }

    public String getRecentCallsJson() { return sp.getString("recentCallsJson", "[]"); }
    public void clearRecentCalls() { sp.edit().putString("recentCallsJson", "[]").apply(); }

    public synchronized void addRecentCall(String name, String appLabel, String callType, String status, long durationSec) {
        try {
            JSONArray oldArr = new JSONArray(getRecentCallsJson());
            long now = System.currentTimeMillis();
            String safeName = (name == null || name.trim().isEmpty()) ? "Unknown" : name.trim();
            String safeApp = (appLabel == null || appLabel.trim().isEmpty()) ? "Call" : appLabel.trim();
            String safeType = (callType == null || callType.trim().isEmpty()) ? "Voice" : callType.trim();
            String safeStatus = (status == null || status.trim().isEmpty()) ? "Answered" : status.trim();

            if (oldArr.length() > 0) {
                JSONObject prev = oldArr.optJSONObject(0);
                if (prev != null
                        && Math.abs(now - prev.optLong("t", 0L)) < 4000L
                        && safeName.equalsIgnoreCase(prev.optString("name", ""))
                        && safeApp.equalsIgnoreCase(prev.optString("app", ""))
                        && safeStatus.equalsIgnoreCase(prev.optString("status", ""))) {
                    return;
                }
            }

            JSONObject entry = new JSONObject();
            entry.put("t", now);
            entry.put("name", safeName);
            entry.put("app", safeApp);
            entry.put("type", safeType);
            entry.put("status", safeStatus);
            entry.put("dur", Math.max(0L, durationSec));

            JSONArray next = new JSONArray();
            next.put(entry);
            int maxKeep = Math.min(oldArr.length(), 29);
            for (int i = 0; i < maxKeep; i++) {
                next.put(oldArr.get(i));
            }
            sp.edit().putString("recentCallsJson", next.toString()).apply();
        } catch (Throwable ignored) {}
    }

    public String getCustomTestRingtone(String appKey) {
        if (appKey == null || appKey.trim().isEmpty()) return "";
        return sp.getString("customRing_" + appKey.trim().toLowerCase(Locale.ROOT), "");
    }
    public void setCustomTestRingtone(String appKey, String uriStr) {
        if (appKey == null || appKey.trim().isEmpty()) return;
        String k = "customRing_" + appKey.trim().toLowerCase(Locale.ROOT);
        if (uriStr == null || uriStr.trim().isEmpty()) {
            sp.edit().remove(k).apply();
        } else {
            sp.edit().putString(k, uriStr.trim()).apply();
        }
    }

    public String getLastSeenVersion() { return sp.getString("lastSeenVersion", ""); }
    public void setLastSeenVersion(String v) { sp.edit().putString("lastSeenVersion", v == null ? "" : v.trim()).apply(); }

    public String getDismissedUpdateTag() { return sp.getString("dismissedUpdateTag", ""); }
    public long getDismissedUpdateMs() { return sp.getLong("dismissedUpdateMs", 0L); }
    public void setDismissedUpdate(String tag, long whenMs) {
        sp.edit().putString("dismissedUpdateTag", tag == null ? "" : tag.trim())
                .putLong("dismissedUpdateMs", whenMs).apply();
    }

    public String exportJson() throws Exception {
        JSONObject o = new JSONObject();
        o.put("version", "3.2.3");
        o.put("vipContacts", getVipContacts());
        o.put("customAnnouncePrefix", getCustomAnnouncePrefix());
        o.put("autoCheckUpdatesEnabled", isAutoCheckUpdatesEnabled());
        o.put("autoSpeakerOnAnswerEnabled", isAutoSpeakerOnAnswerEnabled());
        o.put("callDurationSummaryEnabled", isCallDurationSummaryEnabled());
        o.put("missedCallAlertEnabled", isMissedCallAlertEnabled());
        o.put("mutedContacts", getMutedContacts());
        o.put("announcerStartDelayMs", getAnnouncerStartDelayMs());
        o.put("customContactAliases", getCustomContactAliases());
        o.put("chargerVoiceAlertEnabled", isChargerVoiceAlertEnabled());
        o.put("batteryToneConnected", getBatteryToneConnected());
        o.put("batteryToneDisconnected", getBatteryToneDisconnected());
        o.put("batteryToneFull", getBatteryToneFull());
        o.put("batteryToneLow", getBatteryToneLow());
        o.put("talkingClockIntervalMin", getTalkingClockIntervalMin());
        o.put("talkingClockVoiceId", getTalkingClockVoiceId());
        o.put("talkingClockChimeId", getTalkingClockChimeId());
        o.put("talkingClock24h", isTalkingClock24h());
        o.put("headsetPlugAlertEnabled", isHeadsetPlugAlertEnabled());
        o.put("callTimeReminderMin", getCallTimeReminderMin());
        o.put("autoMuteOnAnswerEnabled", isAutoMuteOnAnswerEnabled());
        o.put("silenceGroupCallsEnabled", isSilenceGroupCallsEnabled());
        o.put("autoDeclineContacts", getAutoDeclineContacts());
        o.put("raiseToEarEnabled", isRaiseToEarEnabled());
        o.put("volUpEnabled", isVolUpEnabled());
        o.put("volDownEnabled", isVolDownEnabled());
        o.put("powerVoipEndEnabled", isPowerVoipEndEnabled());
        o.put("comboDeclineEnabled", isComboDeclineEnabled());
        o.put("announcerEnabled", isAnnouncerEnabled());
        o.put("voiceFeedbackEnabled", isVoiceFeedbackEnabled());
        o.put("hapticEnabled", isHapticEnabled());
        o.put("themeMode", getThemeMode());
        o.put("dynamicColorEnabled", isDynamicColorEnabled());
        o.put("language", getLanguage());
        o.put("ttsEngine", getTtsEngine());
        o.put("ttsVoiceName", getTtsVoiceName());
        o.put("ttsSpeed", (double) getTtsSpeed());
        o.put("ttsPitch", (double) getTtsPitch());
        o.put("ttsVolume", (double) getTtsVolume());
        o.put("announcerRepeatCount", getAnnouncerRepeatCount());
        o.put("announcerRepeatDelayMs", getAnnouncerRepeatDelayMs());
        o.put("unknownNumberDigits", isUnknownNumberDigits());
        o.put("headsetOnlyAnnouncer", isHeadsetOnlyAnnouncer());
        o.put("respectSilentDnd", isRespectSilentDnd());
        o.put("autoSpeakerEnabled", isAutoSpeakerEnabled());
        o.put("autoAnswerHeadsetEnabled", isAutoAnswerHeadsetEnabled());
        o.put("autoAnswerDelaySec", getAutoAnswerDelaySec());
        o.put("autoAnswerContactsOnly", isAutoAnswerContactsOnly());
        o.put("headsetButtonEnabled", isHeadsetButtonEnabled());
        o.put("volcallPaused", isVolcallPaused());
        o.put("quietHoursEnabled", isQuietHoursEnabled());
        o.put("quietStartHour", getQuietStartHour());
        o.put("quietEndHour", getQuietEndHour());
        o.put("callStateCueEnabled", isCallStateCueEnabled());
        o.put("voipMessenger", isVoipMessengerEnabled());
        o.put("voipWhatsapp", isVoipWhatsappEnabled());
        o.put("voipViber", isVoipViberEnabled());
        o.put("voipTelegram", isVoipTelegramEnabled());
        o.put("voipTiktok", isVoipTiktokEnabled());
        return o.toString(2);
    }

    public void importJson(String raw) throws Exception {
        JSONObject o = new JSONObject(raw);
        SharedPreferences.Editor e = sp.edit();
        if (o.has("vipContacts")) e.putString("vipContacts", o.getString("vipContacts"));
        if (o.has("customAnnouncePrefix")) e.putString("customAnnouncePrefix", o.getString("customAnnouncePrefix"));
        if (o.has("lowBatteryWarnEnabled") && o.getBoolean("lowBatteryWarnEnabled") && !o.has("chargerVoiceAlertEnabled")) e.putBoolean("chargerVoiceAlertEnabled", true);
        if (o.has("autoCheckUpdatesEnabled")) e.putBoolean("autoCheckUpdatesEnabled", o.getBoolean("autoCheckUpdatesEnabled"));
        if (o.has("autoSpeakerOnAnswerEnabled")) e.putBoolean("autoSpeakerOnAnswerEnabled", o.getBoolean("autoSpeakerOnAnswerEnabled"));
        if (o.has("callDurationSummaryEnabled")) e.putBoolean("callDurationSummaryEnabled", o.getBoolean("callDurationSummaryEnabled"));
        if (o.has("missedCallAlertEnabled")) e.putBoolean("missedCallAlertEnabled", o.getBoolean("missedCallAlertEnabled"));
        if (o.has("mutedContacts")) e.putString("mutedContacts", o.getString("mutedContacts"));
        if (o.has("announcerStartDelayMs")) e.putInt("announcerStartDelayMs", Math.max(0, Math.min(5000, o.getInt("announcerStartDelayMs"))));
        if (o.has("customContactAliases")) e.putString("customContactAliases", o.getString("customContactAliases"));
        if (o.has("chargerVoiceAlertEnabled")) e.putBoolean("chargerVoiceAlertEnabled", o.getBoolean("chargerVoiceAlertEnabled"));
        if (o.has("batteryToneConnected")) e.putInt("batteryToneConnected", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, o.getInt("batteryToneConnected"))));
        if (o.has("batteryToneDisconnected")) e.putInt("batteryToneDisconnected", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, o.getInt("batteryToneDisconnected"))));
        if (o.has("batteryToneFull")) e.putInt("batteryToneFull", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, o.getInt("batteryToneFull"))));
        if (o.has("batteryToneLow")) e.putInt("batteryToneLow", Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, o.getInt("batteryToneLow"))));
        if (o.has("talkingClockIntervalMin")) setTalkingClockIntervalMin(o.getInt("talkingClockIntervalMin"));
        if (o.has("talkingClockVoiceId")) e.putInt("talkingClockVoiceId", Math.max(0, Math.min(TalkingClock.VOICE_COUNT, o.getInt("talkingClockVoiceId"))));
        if (o.has("talkingClockChimeId")) e.putInt("talkingClockChimeId", Math.max(0, Math.min(ClockChimeSynth.CHIME_COUNT, o.getInt("talkingClockChimeId"))));
        if (o.has("talkingClock24h")) e.putBoolean("talkingClock24h", o.getBoolean("talkingClock24h"));
        if (o.has("headsetPlugAlertEnabled")) e.putBoolean("headsetPlugAlertEnabled", o.getBoolean("headsetPlugAlertEnabled"));
        if (o.has("callTimeReminderMin")) {
            int rem = o.getInt("callTimeReminderMin");
            e.putInt("callTimeReminderMin", (rem == 5 || rem == 10 || rem == 15) ? rem : 0);
        }
        if (o.has("autoMuteOnAnswerEnabled")) e.putBoolean("autoMuteOnAnswerEnabled", o.getBoolean("autoMuteOnAnswerEnabled"));
        if (o.has("silenceGroupCallsEnabled")) e.putBoolean("silenceGroupCallsEnabled", o.getBoolean("silenceGroupCallsEnabled"));
        if (o.has("autoDeclineContacts")) e.putString("autoDeclineContacts", o.getString("autoDeclineContacts"));
        if (o.has("raiseToEarEnabled")) e.putBoolean("raiseToEarEnabled", o.getBoolean("raiseToEarEnabled"));
        if (o.has("volUpEnabled")) e.putBoolean("volUpEnabled", o.getBoolean("volUpEnabled"));
        if (o.has("volDownEnabled")) e.putBoolean("volDownEnabled", o.getBoolean("volDownEnabled"));
        if (o.has("powerVoipEndEnabled")) e.putBoolean("powerVoipEndEnabled", o.getBoolean("powerVoipEndEnabled"));
        if (o.has("comboDeclineEnabled")) e.putBoolean("comboDeclineEnabled", o.getBoolean("comboDeclineEnabled"));
        if (o.has("announcerEnabled")) e.putBoolean("announcerEnabled", o.getBoolean("announcerEnabled"));
        if (o.has("voiceFeedbackEnabled")) e.putBoolean("voiceFeedbackEnabled", o.getBoolean("voiceFeedbackEnabled"));
        if (o.has("hapticEnabled")) e.putBoolean("hapticEnabled", o.getBoolean("hapticEnabled"));
        if (o.has("themeMode")) e.putInt("themeMode", Math.max(0, Math.min(2, o.getInt("themeMode"))));
        if (o.has("dynamicColorEnabled")) e.putBoolean("dynamicColorEnabled", o.getBoolean("dynamicColorEnabled"));
        if (o.has("language")) e.putString("language", normalizeLang(o.getString("language")));
        if (o.has("ttsEngine")) e.putString("ttsEngine", o.optString("ttsEngine", ""));
        if (o.has("ttsVoiceName")) e.putString("ttsVoiceName", o.optString("ttsVoiceName", ""));
        if (o.has("ttsSpeed")) {
            float spd = (float) o.getDouble("ttsSpeed");
            e.putFloat("ttsSpeed", spd <= 0.01f ? 0.0f : Math.max(0.25f, Math.min(5.0f, spd)));
        }
        if (o.has("ttsPitch")) {
            float pit = (float) o.getDouble("ttsPitch");
            e.putFloat("ttsPitch", pit <= 0.01f ? 0.0f : Math.max(0.5f, Math.min(2.0f, pit)));
        }
        if (o.has("ttsVolume")) {
            float vol = (float) o.getDouble("ttsVolume");
            e.putFloat("ttsVolume", Math.max(0.1f, Math.min(1.0f, vol)));
        }
        if (o.has("announcerRepeatCount")) {
            int rc = o.getInt("announcerRepeatCount");
            e.putInt("announcerRepeatCount", (rc == 0 || rc == 1 || rc == 2 || rc == 3) ? rc : 3);
        }
        if (o.has("announcerRepeatDelayMs")) e.putInt("announcerRepeatDelayMs", Math.max(1000, Math.min(3000, o.getInt("announcerRepeatDelayMs"))));
        if (o.has("unknownNumberDigits")) e.putBoolean("unknownNumberDigits", o.getBoolean("unknownNumberDigits"));
        if (o.has("headsetOnlyAnnouncer")) e.putBoolean("headsetOnlyAnnouncer", o.getBoolean("headsetOnlyAnnouncer"));
        if (o.has("respectSilentDnd")) e.putBoolean("respectSilentDnd", o.getBoolean("respectSilentDnd"));
        if (o.has("autoSpeakerEnabled")) e.putBoolean("autoSpeakerEnabled", o.getBoolean("autoSpeakerEnabled"));
        if (o.has("autoAnswerHeadsetEnabled")) e.putBoolean("autoAnswerHeadsetEnabled", o.getBoolean("autoAnswerHeadsetEnabled"));
        if (o.has("autoAnswerDelaySec")) {
            int d = o.getInt("autoAnswerDelaySec");
            e.putInt("autoAnswerDelaySec", (d == 2 || d == 3 || d == 5 || d == 8) ? d : 3);
        }
        if (o.has("autoAnswerContactsOnly")) e.putBoolean("autoAnswerContactsOnly", o.getBoolean("autoAnswerContactsOnly"));
        if (o.has("headsetButtonEnabled")) e.putBoolean("headsetButtonEnabled", o.getBoolean("headsetButtonEnabled"));
        if (o.has("volcallPaused")) e.putBoolean("volcallPaused", o.getBoolean("volcallPaused"));
        if (o.has("quietHoursEnabled")) e.putBoolean("quietHoursEnabled", o.getBoolean("quietHoursEnabled"));
        if (o.has("quietStartHour")) e.putInt("quietStartHour", Math.max(0, Math.min(23, o.getInt("quietStartHour"))));
        if (o.has("quietEndHour")) e.putInt("quietEndHour", Math.max(0, Math.min(23, o.getInt("quietEndHour"))));
        if (o.has("callStateCueEnabled")) e.putBoolean("callStateCueEnabled", o.getBoolean("callStateCueEnabled"));
        if (o.has("voipMessenger")) e.putBoolean("voipMessenger", o.getBoolean("voipMessenger"));
        if (o.has("voipWhatsapp")) e.putBoolean("voipWhatsapp", o.getBoolean("voipWhatsapp"));
        if (o.has("voipViber")) e.putBoolean("voipViber", o.getBoolean("voipViber"));
        if (o.has("voipTelegram")) e.putBoolean("voipTelegram", o.getBoolean("voipTelegram"));
        if (o.has("voipTiktok")) e.putBoolean("voipTiktok", o.getBoolean("voipTiktok"));
        e.apply();
    }

    public void resetVoiceDefaults() {
        sp.edit()
                .remove("ttsEngine")
                .remove("ttsVoiceName")
                .remove("ttsSpeed")
                .remove("ttsPitch")
                .remove("ttsVolume")
                .remove("announcerRepeatCount")
                .remove("announcerRepeatDelayMs")
                .remove("unknownNumberDigits")
                .remove("headsetOnlyAnnouncer")
                .remove("respectSilentDnd")
                .remove("quietHoursEnabled")
                .remove("quietStartHour")
                .remove("quietEndHour")
                .remove("vipContacts")
                .remove("customAnnouncePrefix")
                .remove("lowBatteryWarnEnabled")
                .remove("announcerStartDelayMs")
                .remove("mutedContacts")
                .remove("customContactAliases")
                .apply();
    }

    public void resetDefaults() {
        boolean setup = isSetupDone();
        String seenVer = getLastSeenVersion();
        sp.edit().clear().putBoolean("setupDone", setup).putString("lastSeenVersion", seenVer).apply();
    }
}
''')

# 5b. Java Source: BatteryToneSynth.java (50 selectable pure-Java polyphonic battery & charger tones)
write_file(f"{PKG_PATH}/BatteryToneSynth.java", r"""package com.reybuenaventura.volcall;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.os.Handler;
import android.os.Looper;
import java.util.concurrent.atomic.AtomicInteger;

public class BatteryToneSynth {
    public static final int TONE_COUNT = 50;
    private static final int SR = 22050;

    // Timbre IDs
    private static final int T_BELL = 0;
    private static final int T_MARIMBA = 1;
    private static final int T_EPIANO = 2;
    private static final int T_HARP = 3;
    private static final int T_MUSICBOX = 4;
    private static final int T_SYNTH = 5;
    private static final int T_CHIME = 6;
    private static final int T_BRASS = 7;
    private static final int T_RETRO = 8;
    private static final int T_ZEN = 9;

    private static final String[] NAMES = new String[]{
        "None (Voice Only)",
        "1. Crystal Rise",
        "2. Soft Marimba Drop",
        "3. Victory Fanfare",
        "4. Urgent Double Pulse",
        "5. Morning Bell",
        "6. Glass Chime",
        "7. Silver Drop",
        "8. Diamond Sparkle",
        "9. Wind Chime",
        "10. Temple Bell",
        "11. Warm Marimba Up",
        "12. Woodblock Tap",
        "13. Bamboo Pluck",
        "14. Kalimba Glow",
        "15. Cozy Harp",
        "16. Acoustic Strum",
        "17. Music Box Lullaby",
        "18. Toy Piano",
        "19. Soft Xylophone",
        "20. Sunset Chords",
        "21. Electric Spark",
        "22. Power Surge",
        "23. Neo Ping",
        "24. Smooth Rhodes",
        "25. Aqua Droplet",
        "26. Bubble Pop",
        "27. Aero Glide",
        "28. Prism Cascade",
        "29. Horizon Lift",
        "30. Velvet Hum",
        "31. Royal Trumpet",
        "32. Golden Arpeggio",
        "33. Level Up",
        "34. Starlight Flourish",
        "35. Joyful Triad",
        "36. Sunrise Bloom",
        "37. Champion Chord",
        "38. Confetti Pop",
        "39. Angelic Choir",
        "40. Grand Finale",
        "41. Radar Beep",
        "42. Soft Heartbeat",
        "43. Retro Coin",
        "44. Arcade Power",
        "45. Pixel Alert",
        "46. Sci-Fi Warp",
        "47. Cyber Ping",
        "48. Gentle Warning",
        "49. Deep Gong",
        "50. Zen Bowl"
    };

    // Each tone spec: { timbre, totalMs, start0, dur0, freq0, start1, dur1, freq1, ... }
    private static final int[][] SPECS = new int[][]{
        {T_BELL, 550, 0, 200, 523, 0, 200, 659, 160, 340, 784, 160, 340, 1047},                    // 1. Crystal Rise
        {T_MARIMBA, 550, 0, 200, 784, 170, 340, 587, 170, 340, 494},                               // 2. Soft Marimba Drop
        {T_BELL, 920, 0, 160, 523, 140, 160, 659, 280, 180, 784, 440, 440, 1047, 440, 440, 1319},  // 3. Victory Fanfare
        {T_SYNTH, 860, 0, 140, 659, 0, 140, 988, 160, 160, 523, 420, 140, 659, 420, 140, 988, 580, 220, 494}, // 4. Urgent Double Pulse
        {T_BELL, 680, 0, 240, 587, 180, 420, 880, 180, 420, 1175},                                 // 5. Morning Bell
        {T_CHIME, 620, 0, 180, 1047, 150, 180, 1319, 300, 280, 1568},                              // 6. Glass Chime
        {T_CHIME, 540, 0, 170, 1319, 160, 320, 988},                                               // 7. Silver Drop
        {T_BELL, 760, 0, 140, 880, 110, 140, 1109, 220, 150, 1319, 340, 360, 1760},                // 8. Diamond Sparkle
        {T_CHIME, 820, 0, 220, 1175, 130, 220, 1397, 260, 240, 1568, 410, 360, 2093},              // 9. Wind Chime
        {T_ZEN, 900, 0, 850, 440, 0, 850, 659, 120, 700, 880},                                     // 10. Temple Bell
        {T_MARIMBA, 580, 0, 160, 440, 140, 160, 554, 280, 260, 659},                               // 11. Warm Marimba Up
        {T_MARIMBA, 420, 0, 110, 698, 150, 110, 932},                                              // 12. Woodblock Tap
        {T_MARIMBA, 600, 0, 140, 523, 120, 140, 659, 250, 140, 784, 380, 180, 659},                // 13. Bamboo Pluck
        {T_HARP, 720, 0, 200, 523, 150, 200, 587, 300, 200, 659, 450, 250, 784},                   // 14. Kalimba Glow
        {T_HARP, 820, 0, 260, 392, 110, 260, 494, 220, 260, 587, 330, 420, 784},                   // 15. Cozy Harp
        {T_HARP, 780, 0, 320, 330, 60, 320, 415, 120, 320, 494, 180, 520, 659},                    // 16. Acoustic Strum
        {T_MUSICBOX, 840, 0, 200, 1047, 190, 200, 988, 380, 200, 880, 570, 250, 784},              // 17. Music Box Lullaby
        {T_MUSICBOX, 640, 0, 150, 784, 150, 150, 880, 300, 280, 1047},                             // 18. Toy Piano
        {T_MARIMBA, 660, 0, 130, 880, 120, 130, 988, 240, 130, 1175, 360, 260, 1319},              // 19. Soft Xylophone
        {T_EPIANO, 860, 0, 360, 440, 0, 360, 554, 0, 360, 659, 340, 480, 392, 340, 480, 494, 340, 480, 587}, // 20. Sunset Chords
        {T_SYNTH, 520, 0, 130, 659, 110, 130, 988, 220, 260, 1319},                                // 21. Electric Spark
        {T_SYNTH, 740, 0, 140, 330, 100, 140, 440, 200, 150, 659, 320, 380, 880},                  // 22. Power Surge
        {T_CHIME, 480, 0, 160, 880, 140, 280, 1319},                                               // 23. Neo Ping
        {T_EPIANO, 760, 0, 300, 523, 0, 300, 659, 260, 460, 587, 260, 460, 784},                   // 24. Smooth Rhodes
        {T_CHIME, 500, 0, 130, 659, 110, 130, 880, 220, 220, 1175},                                // 25. Aqua Droplet
        {T_MARIMBA, 460, 0, 100, 587, 110, 100, 784, 220, 180, 1047},                              // 26. Bubble Pop
        {T_EPIANO, 700, 0, 200, 587, 170, 200, 740, 340, 320, 880},                                // 27. Aero Glide
        {T_BELL, 780, 0, 150, 1568, 120, 150, 1319, 240, 150, 1047, 360, 360, 784},                // 28. Prism Cascade
        {T_EPIANO, 820, 0, 260, 392, 180, 260, 523, 360, 420, 659, 360, 420, 784},                 // 29. Horizon Lift
        {T_ZEN, 760, 0, 340, 330, 0, 340, 494, 300, 420, 294, 300, 420, 440},                      // 30. Velvet Hum
        {T_BRASS, 880, 0, 170, 523, 170, 170, 523, 340, 170, 659, 510, 340, 784},                  // 31. Royal Trumpet
        {T_HARP, 860, 0, 160, 523, 110, 160, 659, 220, 160, 784, 330, 160, 1047, 450, 380, 1319},  // 32. Golden Arpeggio
        {T_RETRO, 780, 0, 120, 523, 110, 120, 659, 220, 120, 784, 330, 120, 1047, 450, 280, 1319}, // 33. Level Up
        {T_MUSICBOX, 840, 0, 140, 1047, 110, 140, 1175, 220, 140, 1319, 340, 440, 1568, 340, 440, 2093}, // 34. Starlight Flourish
        {T_BELL, 680, 0, 220, 587, 140, 220, 740, 280, 360, 880, 280, 360, 1175},                  // 35. Joyful Triad
        {T_EPIANO, 880, 0, 220, 440, 160, 220, 554, 320, 220, 659, 480, 380, 880, 480, 380, 1109}, // 36. Sunrise Bloom
        {T_BRASS, 840, 0, 200, 440, 0, 200, 554, 210, 200, 587, 0, 200, 659, 420, 380, 659, 420, 380, 880}, // 37. Champion Chord
        {T_CHIME, 660, 0, 110, 784, 100, 110, 1047, 200, 110, 1319, 300, 110, 1568, 410, 220, 2093}, // 38. Confetti Pop
        {T_ZEN, 940, 0, 440, 523, 0, 440, 659, 320, 580, 784, 320, 580, 1047},                     // 39. Angelic Choir
        {T_BRASS, 960, 0, 160, 523, 150, 160, 659, 300, 160, 784, 460, 460, 1047, 460, 460, 1319, 460, 460, 1568}, // 40. Grand Finale
        {T_SYNTH, 760, 0, 120, 1047, 220, 120, 1047, 440, 160, 1047},                              // 41. Radar Beep
        {T_ZEN, 740, 0, 160, 294, 180, 180, 247, 460, 220, 220},                                   // 42. Soft Heartbeat
        {T_RETRO, 520, 0, 110, 988, 105, 360, 1319},                                               // 43. Retro Coin
        {T_RETRO, 680, 0, 110, 440, 100, 110, 554, 200, 110, 659, 300, 320, 880},                  // 44. Arcade Power
        {T_RETRO, 720, 0, 120, 880, 140, 120, 659, 340, 120, 880, 480, 180, 587},                  // 45. Pixel Alert
        {T_SYNTH, 680, 0, 150, 440, 110, 150, 659, 220, 150, 988, 330, 300, 1480},                 // 46. Sci-Fi Warp
        {T_SYNTH, 540, 0, 120, 1175, 140, 120, 880, 280, 220, 1175},                               // 47. Cyber Ping
        {T_EPIANO, 760, 0, 220, 587, 240, 220, 494, 480, 250, 440},                                // 48. Gentle Warning
        {T_ZEN, 960, 0, 900, 196, 0, 900, 294, 80, 800, 392},                                      // 49. Deep Gong
        {T_ZEN, 960, 0, 920, 528, 0, 920, 792}                                                     // 50. Zen Bowl
    };

    private static final Handler mainHandler = new Handler(Looper.getMainLooper());
    private static final AtomicInteger playGen = new AtomicInteger(0);
    private static AudioTrack activeTrack = null;

    public static String getToneName(int id, boolean fil) {
        if (id <= 0 || id > TONE_COUNT) {
            return fil ? "Wala (Boses Lang)" : "None (Voice Only)";
        }
        return NAMES[id];
    }

    public static String[] getAllToneLabels(boolean fil) {
        String[] out = new String[TONE_COUNT + 1];
        out[0] = fil ? "Wala (Boses Lang)" : "None (Voice Only)";
        for (int i = 1; i <= TONE_COUNT; i++) {
            out[i] = NAMES[i];
        }
        return out;
    }

    public static synchronized void stop() {
        playGen.incrementAndGet();
        if (activeTrack != null) {
            try { activeTrack.stop(); } catch (Throwable ignored) {}
            try { activeTrack.release(); } catch (Throwable ignored) {}
            activeTrack = null;
        }
    }

    public static void playTone(final int toneId, final int stream) {
        if (toneId <= 0 || toneId > TONE_COUNT) return;
        final int gen = playGen.incrementAndGet();
        new Thread(() -> {
            try {
                int[] spec = SPECS[toneId - 1];
                int timbre = spec[0];
                int totalMs = spec[1];
                byte[] pcm = synthesize(spec, timbre, totalMs);
                if (playGen.get() != gen) return;

                int usage = (stream == AudioManager.STREAM_VOICE_CALL)
                        ? AudioAttributes.USAGE_VOICE_COMMUNICATION
                        : (stream == AudioManager.STREAM_NOTIFICATION
                            ? AudioAttributes.USAGE_NOTIFICATION
                            : AudioAttributes.USAGE_MEDIA);

                int minBuf = AudioTrack.getMinBufferSize(SR, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
                int bufBytes = Math.max(pcm.length, minBuf > 0 ? minBuf : pcm.length);
                AudioTrack track = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(usage)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(SR)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setBufferSizeInBytes(bufBytes)
                        .setTransferMode(AudioTrack.MODE_STATIC)
                        .build();

                if (track.getState() != AudioTrack.STATE_INITIALIZED) {
                    try { track.release(); } catch (Throwable ignored) {}
                    return;
                }
                track.write(pcm, 0, pcm.length);
                track.setVolume(0.95f);

                synchronized (BatteryToneSynth.class) {
                    if (playGen.get() != gen) {
                        try { track.release(); } catch (Throwable ignored) {}
                        return;
                    }
                    if (activeTrack != null) {
                        try { activeTrack.stop(); } catch (Throwable ignored) {}
                        try { activeTrack.release(); } catch (Throwable ignored) {}
                        activeTrack = null;
                    }
                    activeTrack = track;
                    track.play();
                }

                mainHandler.postDelayed(() -> {
                    synchronized (BatteryToneSynth.class) {
                        if (playGen.get() == gen && activeTrack == track) {
                            try { activeTrack.stop(); } catch (Throwable ignored) {}
                            try { activeTrack.release(); } catch (Throwable ignored) {}
                            activeTrack = null;
                        }
                    }
                }, totalMs + 320L);
            } catch (Throwable ignored) {}
        }).start();
    }

    private static byte[] synthesize(int[] spec, int timbre, int totalMs) {
        int nSamples = (SR * totalMs) / 1000;
        double[] mix = new double[nSamples];
        double twoPi = 2.0 * Math.PI;

        for (int p = 2; p + 2 < spec.length; p += 3) {
            int startSample = (SR * spec[p]) / 1000;
            int durSamples = (SR * spec[p + 1]) / 1000;
            double freq = spec[p + 2];
            double durSec = spec[p + 1] / 1000.0;

            for (int k = 0; k < durSamples; k++) {
                int idx = startSample + k;
                if (idx >= nSamples) break;
                double t = k / (double) SR;
                double att = Math.min(1.0, t / 0.010);
                double rem = durSec - t;
                double rel = rem < 0.025 ? Math.max(0.0, rem / 0.025) : 1.0;
                double env = att * rel;
                double s;
                switch (timbre) {
                    case T_BELL:
                        env *= Math.exp(-3.4 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.36 * Math.sin(twoPi * freq * 2.0 * t)
                                + 0.14 * Math.sin(twoPi * freq * 3.0 * t);
                        break;
                    case T_MARIMBA:
                        env *= Math.exp(-6.0 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.22 * Math.sin(twoPi * freq * 4.0 * t) * Math.exp(-12.0 * t);
                        break;
                    case T_EPIANO:
                        env *= Math.exp(-2.8 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.30 * Math.sin(twoPi * freq * 2.0 * t) * Math.exp(-4.0 * t)
                                + 0.12 * Math.sin(twoPi * freq * 3.0 * t) * Math.exp(-6.0 * t);
                        break;
                    case T_HARP:
                        env *= Math.exp(-4.2 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.40 * Math.sin(twoPi * freq * 2.0 * t) * Math.exp(-5.0 * t)
                                + 0.16 * Math.sin(twoPi * freq * 3.0 * t) * Math.exp(-8.0 * t);
                        break;
                    case T_MUSICBOX:
                        env *= Math.exp(-4.6 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.28 * Math.sin(twoPi * freq * 2.0 * t)
                                + 0.18 * Math.sin(twoPi * freq * 4.0 * t) * Math.exp(-7.0 * t);
                        break;
                    case T_SYNTH:
                        env *= Math.exp(-2.2 * t);
                        s = 0.72 * Math.sin(twoPi * freq * t)
                                + 0.28 * Math.sin(twoPi * freq * 2.0 * t)
                                + 0.15 * Math.sin(twoPi * freq * 3.0 * t);
                        break;
                    case T_CHIME:
                        env *= Math.exp(-3.8 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.25 * Math.sin(twoPi * freq * 2.756 * t) * Math.exp(-5.0 * t);
                        break;
                    case T_BRASS:
                        env *= Math.exp(-1.8 * t);
                        s = 0.65 * Math.sin(twoPi * freq * t)
                                + 0.35 * Math.sin(twoPi * freq * 2.0 * t)
                                + 0.22 * Math.sin(twoPi * freq * 3.0 * t)
                                + 0.12 * Math.sin(twoPi * freq * 4.0 * t);
                        break;
                    case T_RETRO:
                        env *= Math.exp(-2.0 * t);
                        double ph = Math.sin(twoPi * freq * t);
                        s = (ph >= 0.0 ? 0.55 : -0.55) + 0.25 * Math.sin(twoPi * freq * 2.0 * t);
                        break;
                    default: // T_ZEN
                        env *= Math.exp(-2.1 * t);
                        s = Math.sin(twoPi * freq * t)
                                + 0.30 * Math.sin(twoPi * freq * 1.5 * t) * Math.exp(-2.8 * t)
                                + 0.12 * Math.sin(twoPi * freq * 2.0 * t);
                        break;
                }
                mix[idx] += s * env;
            }
        }

        double peak = 0.001;
        for (int i = 0; i < nSamples; i++) {
            double a = Math.abs(mix[i]);
            if (a > peak) peak = a;
        }
        double scale = 28500.0 / peak;
        byte[] out = new byte[nSamples * 2];
        for (int i = 0; i < nSamples; i++) {
            int v = (int) Math.max(-32767.0, Math.min(32767.0, mix[i] * scale));
            out[i * 2] = (byte) (v & 0xFF);
            out[i * 2 + 1] = (byte) ((v >> 8) & 0xFF);
        }
        return out;
    }
}
""")

# 5c. Java Source: TalkingClock.java (20 named built-in voices + 5-60 min intervals)
write_file(f"{PKG_PATH}/TalkingClock.java", r"""package com.reybuenaventura.volcall;

import java.util.Calendar;
import java.util.Locale;

public class TalkingClock {
    public static final int VOICE_COUNT = 20;
    public static final int[] INTERVAL_OPTIONS = new int[]{0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60};

    private static final String[] NAMES = new String[]{
        "Default (System Voice)",
        "Tala (Filipino, Babae)",
        "Luningning (Filipino, Bata Babae)",
        "Pilar (Filipino, Matandang Babae)",
        "Marisol (Filipino, Tagapagbalita)",
        "Liwayway (Filipino, Kalmado)",
        "Mateo (Filipino, Lalaki)",
        "Jun-Jun (Filipino, Bata Lalaki)",
        "Ernesto (Filipino, Matandang Lalaki)",
        "Tomas (Filipino, Radio Host)",
        "Dante (Filipino, Masigla)",
        "Clara (English, Female)",
        "Maya (English, Young Girl)",
        "Eleanor (English, Mature Woman)",
        "Sophia (English, News Anchor)",
        "Grace (English, Calm Night)",
        "Oliver (English, Male)",
        "Leo (English, Young Boy)",
        "Arthur (English, Mature Man)",
        "Daniel (English, Radio Host)",
        "Liam (English, Bright Morning)"
    };

    // { isFil (1/0), pitchX100, rateX100 }
    private static final int[][] PROFILES = new int[][]{
        {0, 100, 100}, // 0 default
        {1, 112, 100}, // 1 Tala
        {1, 148, 108}, // 2 Luningning
        {1, 90, 84},   // 3 Pilar
        {1, 104, 110}, // 4 Marisol
        {1, 106, 86},  // 5 Liwayway
        {1, 88, 98},   // 6 Mateo
        {1, 132, 110}, // 7 Jun-Jun
        {1, 68, 82},   // 8 Ernesto
        {1, 78, 96},   // 9 Tomas
        {1, 96, 108},  // 10 Dante
        {0, 114, 100}, // 11 Clara
        {0, 150, 108}, // 12 Maya
        {0, 92, 84},   // 13 Eleanor
        {0, 106, 112}, // 14 Sophia
        {0, 104, 86},  // 15 Grace
        {0, 88, 98},   // 16 Oliver
        {0, 134, 110}, // 17 Leo
        {0, 68, 82},   // 18 Arthur
        {0, 78, 96},   // 19 Daniel
        {0, 98, 108}   // 20 Liam
    };

    public static String getVoiceName(int id, boolean fil) {
        if (id <= 0 || id > VOICE_COUNT) {
            return fil ? "Default (Boses ng Telepono)" : "Default (System Voice)";
        }
        return NAMES[id];
    }

    public static String[] getAllVoiceLabels(boolean fil) {
        String[] out = new String[VOICE_COUNT + 1];
        out[0] = fil ? "Default (Boses ng Telepono)" : "Default (System Voice)";
        for (int i = 1; i <= VOICE_COUNT; i++) {
            out[i] = i + ". " + NAMES[i];
        }
        return out;
    }

    public static boolean isVoiceFil(int id, boolean fallbackFil) {
        if (id <= 0 || id > VOICE_COUNT) return fallbackFil;
        return PROFILES[id][0] == 1;
    }

    public static float getVoicePitch(int id) {
        if (id <= 0 || id > VOICE_COUNT) return 1.0f;
        return PROFILES[id][1] / 100.0f;
    }

    public static float getVoiceRate(int id) {
        if (id <= 0 || id > VOICE_COUNT) return 1.0f;
        return PROFILES[id][2] / 100.0f;
    }

    public static String getVoiceFolder(int id) {
        if (id < 1 || id > VOICE_COUNT) return "";
        return (id < 10 ? "v0" : "v") + id;
    }

    public static boolean isVoiceMale(int id) {
        return (id >= 6 && id <= 10) || (id >= 16 && id <= 20);
    }

    public static String[] buildTimeClipKeys(int voiceId, boolean fallbackFil, boolean use24h) {
        boolean fil = isVoiceFil(voiceId, fallbackFil);
        Calendar cal = Calendar.getInstance();
        int h24 = cal.get(Calendar.HOUR_OF_DAY);
        int min = cal.get(Calendar.MINUTE);
        if (use24h) {
            if (fil) {
                if (min == 0) return new String[]{"prefix", "n_" + h24, "eksakto"};
                return new String[]{"prefix", "n_" + h24, "at", "n_" + min, "minuto"};
            } else {
                if (min == 0) return new String[]{"prefix", "n_" + h24, "hundred"};
                if (min < 10) return new String[]{"prefix", "n_" + h24, "oh", "n_" + min};
                return new String[]{"prefix", "n_" + h24, "n_" + min};
            }
        }
        int h12 = h24 % 12;
        if (h12 == 0) h12 = 12;
        if (fil) {
            String period;
            if (h24 < 5) period = "p_madaling";
            else if (h24 < 12) period = "p_umaga";
            else if (h24 == 12) period = "p_tanghali";
            else if (h24 < 18) period = "p_hapon";
            else period = "p_gabi";
            if (min == 0) return new String[]{"prefix", "n_" + h12, "eksakto", period};
            if (min == 30) return new String[]{"prefix", "n_" + h12, "kalahati", period};
            return new String[]{"prefix", "n_" + h12, "at", "n_" + min, "minuto", period};
        } else {
            String period = (h24 < 12) ? "am" : "pm";
            if (min == 0) return new String[]{"prefix", "n_" + h12, "oclock", period};
            if (min < 10) return new String[]{"prefix", "n_" + h12, "oh", "n_" + min, period};
            return new String[]{"prefix", "n_" + h12, "n_" + min, period};
        }
    }

    public static String formatIntervalLabel(int min, boolean fil) {
        if (min <= 0) return fil ? "Nakapatay" : "Off";
        if (min == 60) return fil ? "Tuwing 1 oras" : "Every 1 hour";
        return fil ? ("Tuwing " + min + " minuto") : ("Every " + min + " min");
    }

    public static String buildTimePhrase(int voiceId, boolean fallbackFil, boolean use24h) {
        boolean fil = isVoiceFil(voiceId, fallbackFil);
        Calendar cal = Calendar.getInstance();
        int h24 = cal.get(Calendar.HOUR_OF_DAY);
        int min = cal.get(Calendar.MINUTE);
        if (use24h) {
            String mm = (min == 0) ? (fil ? "eksakto" : "hundred hours") : String.format(Locale.US, "%02d", min);
            if (fil) {
                return (min == 0)
                        ? ("Ang oras ay " + h24 + " eksakto")
                        : ("Ang oras ay " + h24 + " at " + min + " minuto");
            }
            return "The time is " + h24 + " " + mm;
        }
        int h12 = h24 % 12;
        if (h12 == 0) h12 = 12;
        if (fil) {
            String period;
            if (h24 < 5) period = "ng madaling araw";
            else if (h24 < 12) period = "ng umaga";
            else if (h24 == 12) period = "ng tanghali";
            else if (h24 < 18) period = "ng hapon";
            else period = "ng gabi";
            String base = "Ang oras ay " + h12;
            if (min == 0) return base + " eksakto " + period;
            if (min == 30) return base + " at kalahati " + period;
            return base + " at " + min + " minuto " + period;
        } else {
            String period = (h24 < 12) ? "AM" : "PM";
            if (min == 0) return "It is " + h12 + " o'clock " + period;
            if (min < 10) return "It is " + h12 + " oh " + min + " " + period;
            return "It is " + h12 + " " + min + " " + period;
        }
    }
}
""")

# 5d. Java Source: ClockChimeSynth.java (20 dedicated Talking Clock chimes, separate from BatteryToneSynth)
write_file(f"{PKG_PATH}/ClockChimeSynth.java", r"""package com.reybuenaventura.volcall;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.os.Handler;
import android.os.Looper;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Pure-Java synthesizer for 20 dedicated Talking Clock chimes (0 = None / Voice Only).
 * Completely separate from BatteryToneSynth (50 Battery & Charger tones).
 */
public class ClockChimeSynth {
    public static final int CHIME_COUNT = 20;
    private static final int SR = 22050;

    private static final int T_GRANDFATHER = 0;
    private static final int T_CUCKOO      = 1;
    private static final int T_TOWER       = 2;
    private static final int T_DIGITAL     = 3;
    private static final int T_DESKBELL    = 4;
    private static final int T_WOOD        = 5;
    private static final int T_BOWL        = 6;
    private static final int T_CARILLON    = 7;
    private static final int T_GONG        = 8;
    private static final int T_GLOCK       = 9;

    private static final String[] NAMES_EN = {
        "None (Voice Only)",
        "1. Westminster Quarter",
        "2. Grandfather Bell",
        "3. Classic Cuckoo",
        "4. Cathedral Tower",
        "5. Digital Wristwatch",
        "6. Double Digital Beep",
        "7. Brass Desk Bell",
        "8. Clocktower Strike",
        "9. Bamboo Pendulum",
        "10. Soft Tick-Tock",
        "11. Tibetan Singing Bowl",
        "12. Dawn Carillon",
        "13. Noon Chime",
        "14. Evening Vesper",
        "15. Midnight Gong",
        "16. Glockenspiel Hour",
        "17. Pocket Watch Ding",
        "18. Swiss Chalet Chime",
        "19. Soft Pulse Watch",
        "20. Harbor Lighthouse Bell"
    };

    private static final String[] NAMES_FIL = {
        "Wala (Boses Lang)",
        "1. Batingaw ng Westminster",
        "2. Kampana ng Lumang Orasan",
        "3. Klasikong Kukoo",
        "4. Kampana ng Katedral",
        "5. Digital na Relo",
        "6. Dalawang Digital Beep",
        "7. Tansong Desk Bell",
        "8. Tunog ng Tore ng Orasan",
        "9. Kawayang Pendulum",
        "10. Mahinang Tik-Tak",
        "11. Singing Bowl",
        "12. Karilyon ng Umaga",
        "13. Tunog ng Tanghali",
        "14. Kampana ng Takipsilim",
        "15. Gong ng Hatinggabi",
        "16. Glockenspiel ng Oras",
        "17. Relong Pambulsa",
        "18. Swiss Chalet Chime",
        "19. Mahinang Pulso ng Relo",
        "20. Kampana ng Parola"
    };

    // Each spec: { timbre, totalMs, startMs, durMs, freqHz, ... }
    private static final int[][] SPECS = {
        null,
        // 1. Westminster Quarter (E4 - C4 - D4 - G3)
        { T_GRANDFATHER, 1450,  0, 420, 659,  320, 420, 523,  640, 420, 587,  960, 480, 392 },
        // 2. Grandfather Bell (rich warm G3 + harmonic D4)
        { T_GRANDFATHER, 1250,  0, 1200, 392,  0, 900, 784,  20, 600, 587 },
        // 3. Classic Cuckoo (G5 -> E5)
        { T_CUCKOO,       820,  0, 260, 784,  340, 420, 659 },
        // 4. Cathedral Tower (deep double bell toll)
        { T_TOWER,       1400,  0, 900, 262,  480, 900, 262 },
        // 5. Digital Wristwatch (single classic wristwatch beep-beep)
        { T_DIGITAL,      420,  0, 70, 2048,  130, 70, 2048 },
        // 6. Double Digital Beep (crisp Casio-style dual pair)
        { T_DIGITAL,      680,  0, 60, 2349,  110, 60, 2349,  340, 60, 2349,  450, 60, 2349 },
        // 7. Brass Desk Bell (bright single ding)
        { T_DESKBELL,    1050,  0, 1000, 1568,  0, 650, 3136 },
        // 8. Clocktower Strike (resonant triple chime)
        { T_TOWER,       1480,  0, 520, 330,  460, 520, 330,  920, 540, 294 },
        // 9. Bamboo Pendulum (hollow rhythmic double knock)
        { T_WOOD,         620,  0, 140, 520,  280, 160, 440 },
        // 10. Soft Tick-Tock (gentle alternate clock tick-tock)
        { T_WOOD,         760,  0, 80, 980,  210, 80, 740,  420, 80, 980,  620, 80, 740 },
        // 11. Tibetan Singing Bowl (long warm harmonic swell)
        { T_BOWL,        1550,  0, 1500, 432,  0, 1200, 864 },
        // 12. Dawn Carillon (ascending C5 - E5 - G5 - C6)
        { T_CARILLON,    1250,  0, 420, 523,  200, 420, 659,  400, 420, 784,  620, 600, 1047 },
        // 13. Noon Chime (clear triad bell)
        { T_CARILLON,    1100,  0, 900, 587,  140, 860, 880,  280, 780, 1175 },
        // 14. Evening Vesper (gentle descending G5 - E5 - C5)
        { T_GRANDFATHER, 1300,  0, 520, 784,  340, 520, 659,  680, 600, 523 },
        // 15. Midnight Gong (low majestic shimmer)
        { T_GONG,        1550,  0, 1500, 196,  0, 1200, 294 },
        // 16. Glockenspiel Hour (sparkling E5 - G5 - B5 - E6)
        { T_GLOCK,       1050,  0, 320, 659,  160, 320, 784,  320, 320, 988,  480, 520, 1319 },
        // 17. Pocket Watch Ding (tiny delicate high chime)
        { T_DESKBELL,     850,  0, 800, 2093,  0, 500, 4186 },
        // 18. Swiss Chalet Chime (cheerful A5 - F#5 - D5)
        { T_GLOCK,       1150,  0, 360, 880,  240, 360, 740,  480, 600, 587 },
        // 19. Soft Pulse Watch (mellow low-mid digital pulse)
        { T_DIGITAL,      600,  0, 110, 1047,  240, 140, 1319 },
        // 20. Harbor Lighthouse Bell (slow nautical bell ring)
        { T_TOWER,       1450,  0, 760, 440,  580, 840, 440 }
    };

    private static final AtomicInteger playGen = new AtomicInteger(0);
    private static AudioTrack activeTrack = null;
    private static final Handler mainHandler = new Handler(Looper.getMainLooper());

    public static String getChimeName(int id, boolean fil) {
        if (id < 0 || id > CHIME_COUNT) id = 0;
        return fil ? NAMES_FIL[id] : NAMES_EN[id];
    }

    public static String[] getAllChimeLabels(boolean fil) {
        String[] out = new String[CHIME_COUNT + 1];
        for (int i = 0; i <= CHIME_COUNT; i++) {
            out[i] = fil ? NAMES_FIL[i] : NAMES_EN[i];
        }
        return out;
    }

    public static synchronized void stop() {
        playGen.incrementAndGet();
        if (activeTrack != null) {
            try { activeTrack.stop(); } catch (Throwable ignored) {}
            try { activeTrack.release(); } catch (Throwable ignored) {}
            activeTrack = null;
        }
    }

    public static void playChime(final int chimeId, final int streamType) {
        if (chimeId <= 0 || chimeId > CHIME_COUNT) return;
        final int[] spec = SPECS[chimeId];
        if (spec == null || spec.length < 5) return;

        final int gen = playGen.incrementAndGet();
        new Thread(() -> {
            try {
                int timbre = spec[0];
                int totalMs = spec[1];
                byte[] pcm = synthesize(spec, timbre, totalMs);
                if (playGen.get() != gen) return;

                int usage = (streamType == AudioManager.STREAM_NOTIFICATION)
                        ? AudioAttributes.USAGE_NOTIFICATION
                        : AudioAttributes.USAGE_MEDIA;

                int minBuf = AudioTrack.getMinBufferSize(
                        SR, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
                int bufBytes = Math.max(pcm.length, minBuf > 0 ? minBuf : pcm.length);

                AudioTrack track = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(usage)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(SR)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setBufferSizeInBytes(bufBytes)
                        .setTransferMode(AudioTrack.MODE_STATIC)
                        .build();

                if (track.getState() != AudioTrack.STATE_INITIALIZED) {
                    try { track.release(); } catch (Throwable ignored) {}
                    return;
                }
                track.write(pcm, 0, pcm.length);
                track.setVolume(0.95f);

                synchronized (ClockChimeSynth.class) {
                    if (playGen.get() != gen) {
                        try { track.release(); } catch (Throwable ignored) {}
                        return;
                    }
                    if (activeTrack != null) {
                        try { activeTrack.stop(); } catch (Throwable ignored) {}
                        try { activeTrack.release(); } catch (Throwable ignored) {}
                        activeTrack = null;
                    }
                    activeTrack = track;
                    track.play();
                }

                mainHandler.postDelayed(() -> {
                    synchronized (ClockChimeSynth.class) {
                        if (playGen.get() == gen && activeTrack == track) {
                            try { activeTrack.stop(); } catch (Throwable ignored) {}
                            try { activeTrack.release(); } catch (Throwable ignored) {}
                            activeTrack = null;
                        }
                    }
                }, totalMs + 350L);
            } catch (Throwable ignored) {}
        }).start();
    }

    private static byte[] synthesize(int[] spec, int timbre, int totalMs) {
        int nSamples = (SR * totalMs) / 1000;
        double[] mix = new double[nSamples];
        double twoPi = 2.0 * Math.PI;

        for (int p = 2; p + 2 < spec.length; p += 3) {
            int startSample = (SR * spec[p]) / 1000;
            int durSamples = (SR * spec[p + 1]) / 1000;
            double freq = spec[p + 2];
            double durSec = spec[p + 1] / 1000.0;

            for (int k = 0; k < durSamples; k++) {
                int idx = startSample + k;
                if (idx >= nSamples) break;
                double t = k / (double) SR;
                double att = Math.min(1.0, t / 0.008);
                double rem = durSec - t;
                double rel = rem < 0.025 ? Math.max(0.0, rem / 0.025) : 1.0;
                double env = att * rel;
                double s;
                switch (timbre) {
                    case T_GRANDFATHER:
                        env *= Math.exp(-2.8 * t);
                        s = 0.62 * Math.sin(twoPi * freq * t)
                          + 0.24 * Math.sin(twoPi * freq * 2.0 * t)
                          + 0.14 * Math.sin(twoPi * freq * 3.0 * t) * Math.exp(-3.5 * t);
                        break;
                    case T_CUCKOO:
                        att = Math.min(1.0, t / 0.022);
                        env = att * rel * Math.exp(-1.9 * t);
                        s = 0.85 * Math.sin(twoPi * freq * t)
                          + 0.15 * Math.sin(twoPi * freq * 2.0 * t);
                        break;
                    case T_TOWER:
                        env *= Math.exp(-2.2 * t);
                        s = 0.55 * Math.sin(twoPi * freq * t)
                          + 0.25 * Math.sin(twoPi * freq * 2.4 * t) * Math.exp(-3.2 * t)
                          + 0.20 * Math.sin(twoPi * freq * 1.5 * t) * Math.exp(-2.4 * t);
                        break;
                    case T_DIGITAL:
                        env = Math.min(1.0, t / 0.003) * (rem < 0.008 ? Math.max(0.0, rem / 0.008) : 1.0);
                        double sq = Math.sin(twoPi * freq * t) >= 0 ? 1.0 : -1.0;
                        s = 0.45 * sq + 0.55 * Math.sin(twoPi * freq * t);
                        break;
                    case T_DESKBELL:
                        env *= Math.exp(-4.2 * t);
                        s = 0.60 * Math.sin(twoPi * freq * t)
                          + 0.25 * Math.sin(twoPi * freq * 2.756 * t) * Math.exp(-6.0 * t)
                          + 0.15 * Math.sin(twoPi * freq * 4.07 * t) * Math.exp(-9.0 * t);
                        break;
                    case T_WOOD:
                        env *= Math.exp(-16.0 * t);
                        s = 0.72 * Math.sin(twoPi * freq * t)
                          + 0.28 * Math.sin(twoPi * freq * 1.58 * t) * Math.exp(-18.0 * t);
                        break;
                    case T_BOWL:
                        att = Math.min(1.0, t / 0.055);
                        env = att * rel * Math.exp(-1.5 * t);
                        s = 0.62 * Math.sin(twoPi * freq * t)
                          + 0.22 * Math.sin(twoPi * (freq + 1.8) * t)
                          + 0.16 * Math.sin(twoPi * freq * 2.71 * t) * Math.exp(-2.5 * t);
                        break;
                    case T_CARILLON:
                        env *= Math.exp(-3.6 * t);
                        s = 0.58 * Math.sin(twoPi * freq * t)
                          + 0.28 * Math.sin(twoPi * freq * 2.0 * t) * Math.exp(-4.5 * t)
                          + 0.14 * Math.sin(twoPi * freq * 3.98 * t) * Math.exp(-7.0 * t);
                        break;
                    case T_GONG:
                        att = Math.min(1.0, t / 0.035);
                        env = att * rel * Math.exp(-1.6 * t);
                        s = 0.50 * Math.sin(twoPi * freq * t)
                          + 0.26 * Math.sin(twoPi * freq * 1.41 * t) * Math.exp(-1.9 * t)
                          + 0.14 * Math.sin(twoPi * freq * 2.13 * t) * Math.exp(-2.8 * t)
                          + 0.10 * Math.sin(twoPi * freq * 3.05 * t) * Math.exp(-3.6 * t);
                        break;
                    case T_GLOCK:
                    default:
                        env *= Math.exp(-5.0 * t);
                        s = 0.72 * Math.sin(twoPi * freq * t)
                          + 0.28 * Math.sin(twoPi * freq * 3.0 * t) * Math.exp(-9.0 * t);
                        break;
                }
                mix[idx] += s * env * 0.75;
            }
        }

        double maxAbs = 0.001;
        for (double v : mix) {
            double a = Math.abs(v);
            if (a > maxAbs) maxAbs = a;
        }
        double gain = maxAbs > 0.92 ? (0.92 / maxAbs) : 1.0;

        byte[] out = new byte[nSamples * 2];
        for (int i = 0; i < nSamples; i++) {
            int val = (int) Math.round(mix[i] * gain * 32767.0);
            if (val > 32767) val = 32767;
            if (val < -32768) val = -32768;
            out[i * 2] = (byte) (val & 0xFF);
            out[i * 2 + 1] = (byte) ((val >> 8) & 0xFF);
        }
        return out;
    }
}
""")

# 6. Java Source: FeedbackManager.java
write_file(f"{PKG_PATH}/FeedbackManager.java", r'''
package com.reybuenaventura.volcall;

import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.res.AssetFileDescriptor;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.media.MediaPlayer;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.Ringtone;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class FeedbackManager {
    private static FeedbackManager instance;
    private final Context appCtx;
    private final Prefs prefs;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private TextToSpeech tts;
    private boolean ttsReady = false;
    private String loadedEngine = null;
    private String cachedLang = null;
    private String cachedVoiceName = null;
    private float cachedSpeed = -1f;
    private float cachedPitch = -1f;

    private String pendingAnnouncement = null;
    private int announceRemaining = 0;
    private int announceGen = 0;
    private Runnable safetyTimeoutRunnable = null;
    private String pendingSpeechText = null;
    private String pendingSpeechUid = null;
    private MediaPlayer clockVoicePlayer = null;
    private volatile int clockVoiceSeq = 0;
    private int pendingSpeechStream = AudioManager.STREAM_MUSIC;
    private AudioFocusRequest activeDuckFocusRequest = null;
    private Ringtone simTestRingtone = null;
    private volatile boolean simSynthCancelled = false;
    private Thread simSynthThread = null;
    private volatile AudioTrack simSynthTrack = null;
    private MediaPlayer simTestPlayer = null;
    private boolean batteryMonitorRegistered = false;
    private boolean fullBatteryAnnouncedThisCharge = false;
    private boolean lowBatteryAnnouncedThisCycle = false;
    private int lastPluggedState = -1;
    private int lastPluggedType = 0;
    private long lastChargerEventMs = 0L;
    private int lastBatteryPct = -1;
    private boolean headsetStickySeen = false;
    private int lastHeadsetState = -1;
    private Runnable talkingClockRunnable = null;

    private Runnable simTestStopRunnable = null;
    private Runnable simTestSpeakRunnable = null;
    private String lastMissedCallSig = "";
    private long lastMissedCallMs = 0L;

    private FeedbackManager(Context ctx) {
        this.appCtx = ctx.getApplicationContext();
        this.prefs = new Prefs(appCtx);
        initTts(prefs.getTtsEngine());
        ensureBatteryMonitorRegistered();
        rescheduleTalkingClock();
    }

    public static synchronized FeedbackManager get(Context ctx) {
        if (instance == null) {
            instance = new FeedbackManager(ctx);
        }
        return instance;
    }

    public synchronized void reinitIfEngineChanged() {
        String wanted = prefs.getTtsEngine();
        if (wanted == null) wanted = "";
        float spd = prefs.getTtsSpeed();
        float pit = prefs.getTtsPitch();
        String wantedVoice = prefs.getTtsVoiceName();
        boolean voiceCleared = (cachedVoiceName != null && !cachedVoiceName.isEmpty() && (wantedVoice == null || wantedVoice.isEmpty()));
        boolean resetToDefault = (cachedSpeed > 0.01f && spd <= 0.01f) || (cachedPitch > 0.01f && pit <= 0.01f) || voiceCleared;
        if (tts == null || !wanted.equals(loadedEngine) || resetToDefault) {
            initTts(wanted);
        } else {
            applyCachedVoiceParams();
        }
    }

    private synchronized void initTts(String enginePkg) {
        if (tts != null) {
            try { tts.stop(); tts.shutdown(); } catch (Throwable ignored) {}
            tts = null;
        }
        ttsReady = false;
        cachedLang = null;
        cachedVoiceName = null;
        cachedSpeed = -1f;
        cachedPitch = -1f;
        loadedEngine = enginePkg == null ? "" : enginePkg;

        TextToSpeech.OnInitListener listener = status -> {
            synchronized (FeedbackManager.this) {
                if (status == TextToSpeech.SUCCESS && tts != null) {
                    ttsReady = true;
                    applyCachedVoiceParams();
                    tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String utteranceId) {}
                        @Override public void onError(String utteranceId) {
                            handleUtteranceDone(utteranceId);
                        }
                        @Override public void onDone(String utteranceId) {
                            handleUtteranceDone(utteranceId);
                        }
                    });
                    if (pendingSpeechText != null) {
                        String t = pendingSpeechText;
                        String u = pendingSpeechUid;
                        int st = pendingSpeechStream;
                        pendingSpeechText = null;
                        pendingSpeechUid = null;
                        speakNow(t, u, st);
                    }
                } else {
                    ttsReady = false;
                }
            }
        };

        try {
            if (!loadedEngine.isEmpty()) {
                tts = new TextToSpeech(appCtx, listener, loadedEngine);
            } else {
                tts = new TextToSpeech(appCtx, listener);
            }
        } catch (Throwable t) {
            try {
                loadedEngine = "";
                tts = new TextToSpeech(appCtx, listener);
            } catch (Throwable ignored) {}
        }
    }

    private synchronized void applyCachedVoiceParams() {
        if (!ttsReady || tts == null) return;
        String lang = prefs.getLanguage();
        String voiceName = prefs.getTtsVoiceName();
        float speed = prefs.getTtsSpeed();
        float pitch = prefs.getTtsPitch();

        if (voiceName != null && !voiceName.isEmpty()) {
            if (!voiceName.equals(cachedVoiceName)) {
                cachedVoiceName = voiceName;
                try {
                    Set<Voice> voices = tts.getVoices();
                    if (voices != null) {
                        for (Voice v : voices) {
                            if (v != null && voiceName.equals(v.getName())) {
                                tts.setVoice(v);
                                break;
                            }
                        }
                    }
                } catch (Throwable ignored) {}
            }
        } else if (!lang.equals(cachedLang)) {
            cachedLang = lang;
            cachedVoiceName = "";
            try {
                Locale loc = resolveTtsLocale(lang);
                int res = tts.setLanguage(loc);
                if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                    tts.setLanguage(Locale.US);
                }
            } catch (Throwable ignored) {}
        }
        cachedSpeed = speed;
        cachedPitch = pitch;
        try {
            tts.setSpeechRate(speed > 0.01f ? speed : 1.0f);
        } catch (Throwable ignored) {}
        try {
            tts.setPitch(pitch > 0.01f ? pitch : 1.0f);
        } catch (Throwable ignored) {}
    }

    public synchronized List<TextToSpeech.EngineInfo> getAvailableEngines() {
        if (tts != null) {
            try {
                List<TextToSpeech.EngineInfo> list = tts.getEngines();
                if (list != null) return list;
            } catch (Throwable ignored) {}
        }
        return new ArrayList<>();
    }

    public synchronized List<Voice> getAvailableVoices() {
        List<Voice> out = new ArrayList<>();
        if (tts != null && ttsReady) {
            try {
                Set<Voice> set = tts.getVoices();
                if (set != null) {
                    for (Voice v : set) {
                        if (v == null || v.isNetworkConnectionRequired()) continue;
                        Set<String> feats = v.getFeatures();
                        if (feats != null && feats.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                        out.add(v);
                    }
                }
            } catch (Throwable ignored) {}
        }
        Collections.sort(out, (a, b) -> {
            String la = a.getLocale() != null ? a.getLocale().getDisplayName() : "";
            String lb = b.getLocale() != null ? b.getLocale().getDisplayName() : "";
            int c = la.compareToIgnoreCase(lb);
            return c != 0 ? c : a.getName().compareToIgnoreCase(b.getName());
        });
        return out;
    }

    public static boolean isHeadsetConnected(Context ctx) {
        if (ctx == null) return false;
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return false;
            AudioDeviceInfo[] devices = am.getDevices(AudioManager.GET_DEVICES_OUTPUTS);
            if (devices != null) {
                for (AudioDeviceInfo d : devices) {
                    if (d == null) continue;
                    int t = d.getType();
                    if (t == AudioDeviceInfo.TYPE_WIRED_HEADSET
                            || t == AudioDeviceInfo.TYPE_WIRED_HEADPHONES
                            || t == AudioDeviceInfo.TYPE_USB_HEADSET
                            || t == AudioDeviceInfo.TYPE_BLUETOOTH_SCO
                            || t == AudioDeviceInfo.TYPE_BLUETOOTH_A2DP) {
                        return true;
                    }
                    // API 31+ Bluetooth LE Audio (TYPE_BLE_HEADSET=26, TYPE_BLE_SPEAKER=27)
                    if (Build.VERSION.SDK_INT >= 31 && (t == 26 || t == 27)) {
                        return true;
                    }
                }
            }
        } catch (Throwable ignored) {}
        return false;
    }

    public void announceCallDurationSummary(long durationMs) {
        if (!prefs.isCallDurationSummaryEnabled() || prefs.isVolcallPaused() || durationMs < 1000L) return;
        long totalSec = durationMs / 1000L;
        long hrs = totalSec / 3600L;
        long mins = (totalSec % 3600L) / 60L;
        long secs = totalSec % 60L;
        String en;
        String fil;
        if (hrs > 0) {
            en = "Call ended. " + hrs + (hrs == 1 ? " hour, " : " hours, ") + mins + (mins == 1 ? " minute" : " minutes");
            fil = "Tapos na ang tawag. " + hrs + " oras at " + mins + " minuto";
        } else if (mins > 0) {
            en = "Call ended. " + mins + (mins == 1 ? " minute, " : " minutes, ") + secs + (secs == 1 ? " second" : " seconds");
            fil = "Tapos na ang tawag. " + mins + " minuto at " + secs + " segundo";
        } else {
            en = "Call ended. " + secs + (secs == 1 ? " second" : " seconds");
            fil = "Tapos na ang tawag. " + secs + " segundo";
        }
        speakNow(prefs.isFil() ? fil : en, "vc_dur_" + System.currentTimeMillis(), AudioManager.STREAM_MUSIC);
    }

    public synchronized void announceMissedCall(String sourceLabel, String rawCaller) {
        if (!prefs.isMissedCallAlertEnabled() || prefs.isVolcallPaused()) return;
        if (isMutedCaller(rawCaller)) return;
        boolean isVip = isVipCaller(rawCaller);
        if (prefs.isInQuietHoursNow() && !isVip) return;
        if (prefs.isHeadsetOnlyAnnouncer() && !isHeadsetConnected(appCtx)) return;
        if (prefs.isRespectSilentDnd()) {
            try {
                NotificationManager nm = (NotificationManager) appCtx.getSystemService(Context.NOTIFICATION_SERVICE);
                if (nm != null && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL
                        && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_UNKNOWN) {
                    return;
                }
            } catch (Throwable ignored) {}
        }
        String src = (sourceLabel == null || sourceLabel.trim().isEmpty()) ? "Phone" : sourceLabel.trim();
        String cleanCaller = sanitizeCallerForSpeech(resolveContactAlias(rawCaller), prefs.isUnknownNumberDigits(), prefs.isFil());
        String sig = (src + "|" + cleanCaller).toLowerCase(Locale.ROOT);
        long now = System.currentTimeMillis();
        if (sig.equals(lastMissedCallSig) && (now - lastMissedCallMs) < 5000L) return;
        lastMissedCallSig = sig;
        lastMissedCallMs = now;
        String vipPrefix = isVip ? (prefs.isFil() ? "Mahalagang tawag. " : "VIP. ") : "";
        String msg = vipPrefix + (prefs.isFil()
                ? (cleanCaller.isEmpty() ? "May hindi nasagot na tawag sa " + src : "May hindi nasagot na tawag mula kay " + cleanCaller + ", sa " + src)
                : (cleanCaller.isEmpty() ? "Missed call on " + src : "Missed call from " + cleanCaller + " on " + src));
        speakNow(msg, "vc_missed_" + now, AudioManager.STREAM_MUSIC);
    }

    public void announceCallStateCue(boolean connected) {
        if (!prefs.isCallStateCueEnabled()) return;
        hapticPulse();
        if (connected) {
            speakAction("Call connected", "Nakakonekta na ang tawag");
        } else {
            speakAction("Call ended", "Tapos na ang tawag");
        }
    }

    public static Locale resolveTtsLocale(String langCode) {
        if ("fil".equalsIgnoreCase(langCode)) return new Locale("fil", "PH");
        if (langCode != null && langCode.contains("-")) {
            String[] p = langCode.split("-");
            if (p.length >= 2) return new Locale(p[0], p[1]);
        }
        return Locale.US;
    }

    public void hapticPulse() {
        if (!prefs.isHapticEnabled()) return;
        try {
            Vibrator v = (Vibrator) appCtx.getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) {
                v.vibrate(VibrationEffect.createOneShot(25, VibrationEffect.DEFAULT_AMPLITUDE));
            }
        } catch (Throwable ignored) {}
    }

    public void hapticPattern(long[] timings) {
        if (!prefs.isHapticEnabled() || timings == null || timings.length == 0) return;
        try {
            Vibrator v = (Vibrator) appCtx.getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) {
                v.vibrate(VibrationEffect.createWaveform(timings, -1));
            }
        } catch (Throwable ignored) {}
    }

    public void speakAction(String enText, String filText) {
        if (!prefs.isVoiceFeedbackEnabled()) return;
        String msg = prefs.isFil() ? filText : enText;
        int stream = CallStateHub.get().isAnyOngoing() ? AudioManager.STREAM_VOICE_CALL : AudioManager.STREAM_MUSIC;
        speakNow(msg, "vc_act_" + System.currentTimeMillis(), stream);
    }

    public void speakPreview(String msg) {
        speakNow(msg, "vc_act_prev_" + System.currentTimeMillis(), AudioManager.STREAM_MUSIC);
    }

    public String getEngineDisplayName(String enginePkg) {
        if (enginePkg == null || enginePkg.isEmpty()) return "";
        for (TextToSpeech.EngineInfo e : getAvailableEngines()) {
            if (e != null && enginePkg.equals(e.name)) {
                return (e.label != null && !e.label.trim().isEmpty()) ? e.label.trim() : enginePkg;
            }
        }
        return enginePkg;
    }

    public String getVoiceDisplayName(String voiceName) {
        if (voiceName == null || voiceName.isEmpty()) return "";
        for (Voice v : getAvailableVoices()) {
            if (v != null && voiceName.equals(v.getName())) {
                String loc = v.getLocale() != null ? v.getLocale().getDisplayName() : "";
                return !loc.isEmpty() ? loc : voiceName;
            }
        }
        return voiceName;
    }

    public void speakTestVoice() {
        String ver = UpdateChecker.getInstalledVersion(appCtx);
        String msg = prefs.isFil()
                ? "VolCall bersyon " + ver + ". Handa na ang boses."
                : "VolCall version " + ver + ". Voice feedback is ready.";
        speakNow(msg, "vc_act_test_" + System.currentTimeMillis(), AudioManager.STREAM_MUSIC);
    }

    public void speakTestAnnouncement() {
        final String sample = prefs.isFil()
                ? "May papasok na tawag mula kay Juan, sa Messenger"
                : "Incoming call from Juan on Messenger";
        int rep = prefs.getAnnouncerRepeatCount();
        final int total = (rep == 0) ? 2 : Math.min(3, Math.max(1, rep));
        final long delayMs = prefs.getAnnouncerRepeatDelayMs();
        final long baseUid = System.currentTimeMillis();
        speakNow(sample, "vc_test_ann_" + baseUid + "_0", AudioManager.STREAM_MUSIC);
        if (total > 1) {
            float effSpeed = prefs.getTtsSpeed() > 0.01f ? prefs.getTtsSpeed() : 1.0f;
            long estDur = Math.max(1800L, Math.min(5000L, (long) (sample.length() * 85L / Math.max(0.25f, effSpeed))));
            for (int i = 1; i < total; i++) {
                final int idx = i;
                mainHandler.postDelayed(() ->
                        speakNow(sample, "vc_test_ann_" + baseUid + "_" + idx, AudioManager.STREAM_MUSIC),
                        (estDur + delayMs) * idx);
            }
        }
    }

    public boolean isVipCaller(String rawCaller) {
        String list = prefs.getVipContacts();
        if (list == null || list.trim().isEmpty() || rawCaller == null || rawCaller.trim().isEmpty()) return false;
        String target = rawCaller.toLowerCase(Locale.ROOT);
        for (String token : list.split(",")) {
            String k = token.trim().toLowerCase(Locale.ROOT);
            if (!k.isEmpty() && target.contains(k)) return true;
        }
        return false;
    }

    public boolean isAutoDeclineCaller(String rawCaller, String groupName) {
        String list = prefs.getAutoDeclineContacts();
        if (list == null || list.trim().isEmpty()) return false;
        String c = rawCaller == null ? "" : rawCaller.toLowerCase(Locale.ROOT).trim();
        String g = groupName == null ? "" : groupName.toLowerCase(Locale.ROOT).trim();
        if (c.isEmpty() && g.isEmpty()) return false;
        String[] parts = list.split(",");
        for (String p : parts) {
            String token = p.trim().toLowerCase(Locale.ROOT);
            if (!token.isEmpty() && ((!c.isEmpty() && c.contains(token)) || (!g.isEmpty() && g.contains(token)))) {
                return true;
            }
        }
        return false;
    }

    public boolean isMutedCaller(String rawCaller) {
        String list = prefs.getMutedContacts();
        if (list == null || list.trim().isEmpty() || rawCaller == null || rawCaller.trim().isEmpty()) return false;
        String target = rawCaller.toLowerCase(Locale.ROOT);
        for (String token : list.split(",")) {
            String k = token.trim().toLowerCase(Locale.ROOT);
            if (!k.isEmpty() && target.contains(k)) return true;
        }
        return false;
    }

    public String resolveContactAlias(String rawCaller) {
        if (rawCaller == null || rawCaller.trim().isEmpty()) return rawCaller;
        String aliases = prefs.getCustomContactAliases();
        if (aliases == null || aliases.trim().isEmpty()) return rawCaller;
        String target = rawCaller.toLowerCase(Locale.ROOT);
        for (String entry : aliases.split("[,\n]+")) {
            int eq = entry.indexOf('=');
            if (eq <= 0 || eq >= entry.length() - 1) continue;
            String key = entry.substring(0, eq).trim().toLowerCase(Locale.ROOT);
            String val = entry.substring(eq + 1).trim();
            if (!key.isEmpty() && !val.isEmpty() && target.contains(key)) {
                return val;
            }
        }
        return rawCaller;
    }

    public synchronized void ensureBatteryMonitorRegistered() {
        if (batteryMonitorRegistered) return;
        try {
            BroadcastReceiver br = new BroadcastReceiver() {
                @Override
                public void onReceive(Context context, Intent intent) {
                    if (intent == null || intent.getAction() == null) return;
                    String act = intent.getAction();
                    if (Intent.ACTION_POWER_CONNECTED.equals(act)) {
                        long now = System.currentTimeMillis();
                        fullBatteryAnnouncedThisCharge = false;
                        lowBatteryAnnouncedThisCycle = false;
                        lastPluggedState = 1;
                        if (now - lastChargerEventMs > 1800L) {
                            lastChargerEventMs = now;
                            announceBatteryEvent("connected", lastBatteryPct);
                        }
                    } else if (Intent.ACTION_POWER_DISCONNECTED.equals(act)) {
                        long now = System.currentTimeMillis();
                        fullBatteryAnnouncedThisCharge = false;
                        lastPluggedState = 0;
                        if (now - lastChargerEventMs > 1800L) {
                            lastChargerEventMs = now;
                            announceBatteryEvent("disconnected", lastBatteryPct);
                        }
                    } else if (Intent.ACTION_HEADSET_PLUG.equals(act)) {
                        int hsState = intent.getIntExtra("state", -1);
                        if (!headsetStickySeen) {
                            headsetStickySeen = true;
                            lastHeadsetState = hsState;
                            return;
                        }
                        if (hsState != lastHeadsetState && prefs.isHeadsetPlugAlertEnabled() && !prefs.isVolcallPaused() && !prefs.isInQuietHoursNow()) {
                            lastHeadsetState = hsState;
                            if (hsState == 1) {
                                hapticPulse();
                                speakAction("Headset connected", "Nakakabit na ang pantenga");
                            } else if (hsState == 0) {
                                hapticPattern(new long[]{0, 25, 55, 25});
                                speakAction("Headset disconnected", "Natanggal ang pantenga");
                            }
                        } else {
                            lastHeadsetState = hsState;
                        }
                    } else if (Intent.ACTION_BATTERY_CHANGED.equals(act)) {
                        int lvl = intent.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
                        int scale = intent.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
                        int pct = (lvl >= 0 && scale > 0) ? (lvl * 100 / scale) : -1;
                        if (pct >= 0) lastBatteryPct = pct;
                        int st = intent.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
                        int plugged = intent.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0);
                        lastPluggedType = plugged;
                        int curPlugged = plugged != 0 ? 1 : 0;
                        long now = System.currentTimeMillis();
                        if (lastPluggedState != -1 && curPlugged != lastPluggedState && (now - lastChargerEventMs) > 1800L) {
                            lastChargerEventMs = now;
                            fullBatteryAnnouncedThisCharge = false;
                            if (curPlugged == 1) {
                                lowBatteryAnnouncedThisCycle = false;
                                announceBatteryEvent("connected", pct);
                            } else {
                                announceBatteryEvent("disconnected", pct);
                            }
                        }
                        lastPluggedState = curPlugged;
                        boolean isFull = (st == BatteryManager.BATTERY_STATUS_FULL || pct >= 100);
                        if (isFull && plugged != 0 && !fullBatteryAnnouncedThisCharge) {
                            fullBatteryAnnouncedThisCharge = true;
                            announceBatteryEvent("full", 100);
                        } else if (pct >= 0 && pct < 98) {
                            fullBatteryAnnouncedThisCharge = false;
                        }
                        if (pct >= 0 && pct <= 15 && plugged == 0 && !lowBatteryAnnouncedThisCycle) {
                            lowBatteryAnnouncedThisCycle = true;
                            announceBatteryEvent("low", pct);
                        } else if (pct >= 20 || plugged != 0) {
                            lowBatteryAnnouncedThisCycle = false;
                        }
                    }
                }
            };
            IntentFilter f = new IntentFilter();
            f.addAction(Intent.ACTION_POWER_CONNECTED);
            f.addAction(Intent.ACTION_POWER_DISCONNECTED);
            f.addAction(Intent.ACTION_BATTERY_CHANGED);
            f.addAction(Intent.ACTION_HEADSET_PLUG);
            Intent sticky;
            if (Build.VERSION.SDK_INT >= 33) {
                sticky = appCtx.registerReceiver(br, f, Context.RECEIVER_EXPORTED);
            } else {
                sticky = appCtx.registerReceiver(br, f);
            }
            if (sticky != null) {
                int lvl = sticky.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
                int scale = sticky.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
                if (lvl >= 0 && scale > 0) lastBatteryPct = (lvl * 100 / scale);
                int st = sticky.getIntExtra(BatteryManager.EXTRA_STATUS, -1);
                int plugged = sticky.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0);
                lastPluggedState = plugged != 0 ? 1 : 0;
                if ((st == BatteryManager.BATTERY_STATUS_FULL || lastBatteryPct >= 100) && plugged != 0) {
                    fullBatteryAnnouncedThisCharge = true;
                }
                if (lastBatteryPct >= 0 && lastBatteryPct <= 15 && plugged == 0) {
                    lowBatteryAnnouncedThisCycle = true;
                }
            }
            batteryMonitorRegistered = true;
        } catch (Throwable t) {
            prefs.setLastError("BatReg: " + t.getClass().getSimpleName());
        }
    }

    public int getLiveBatteryPercent() {
        try {
            BatteryManager bm = (BatteryManager) appCtx.getSystemService(Context.BATTERY_SERVICE);
            if (bm != null) {
                int cap = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
                if (cap >= 0 && cap <= 100) return cap;
            }
        } catch (Throwable ignored) {}
        return lastBatteryPct;
    }

    public void announceBatteryEvent(String kind, int pct) {
        if (!"test".equals(kind)) {
            if (!prefs.isChargerVoiceAlertEnabled() || prefs.isVolcallPaused() || prefs.isInQuietHoursNow()) return;
            if (prefs.isRespectSilentDnd()) {
                try {
                    NotificationManager nm = (NotificationManager) appCtx.getSystemService(Context.NOTIFICATION_SERVICE);
                    if (nm != null && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL
                            && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_UNKNOWN) {
                        return;
                    }
                    AudioManager amCheck = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                    if (amCheck != null && amCheck.getRingerMode() == AudioManager.RINGER_MODE_SILENT) {
                        return;
                    }
                } catch (Throwable ignored) {}
            }
        }
        int curPct = pct >= 0 ? pct : getLiveBatteryPercent();
        String msg;
        if ("test".equals(kind)) {
            msg = prefs.isFil()
                    ? (curPct >= 0 ? "Bukas na ang paalala sa baterya. " + curPct + " porsyento na ang baterya" : "Bukas na ang paalala sa baterya")
                    : (curPct >= 0 ? "Battery alerts enabled. Battery is at " + curPct + " percent" : "Battery alerts enabled");
        } else if ("connected".equals(kind)) {
            String srcFil = "";
            String srcEn = "";
            if (lastPluggedType == BatteryManager.BATTERY_PLUGGED_AC) {
                srcFil = " sa saksakan";
                srcEn = " via wall adapter";
            } else if (lastPluggedType == BatteryManager.BATTERY_PLUGGED_USB) {
                srcFil = " sa USB, mabagal na karga";
                srcEn = " via USB, slow charging";
            } else if (lastPluggedType == BatteryManager.BATTERY_PLUGGED_WIRELESS) {
                srcFil = " nang wireless";
                srcEn = " wirelessly";
            }
            msg = prefs.isFil()
                    ? (curPct >= 0 ? "Nagkakarga na" + srcFil + ", " + curPct + " porsyento na ang baterya" : "Nagkakarga na" + srcFil)
                    : (curPct >= 0 ? "Charging" + srcEn + ", battery at " + curPct + " percent" : "Charging" + srcEn);
        } else if ("disconnected".equals(kind)) {
            msg = prefs.isFil()
                    ? (curPct >= 0 ? "Natanggal na sa karga, " + curPct + " porsyento ang baterya" : "Natanggal na sa karga")
                    : (curPct >= 0 ? "Charger disconnected, battery at " + curPct + " percent" : "Charger disconnected");
        } else if ("low".equals(kind)) {
            msg = prefs.isFil()
                    ? (curPct >= 0 ? "Mahina na ang baterya, " + curPct + " porsyento na lang" : "Mahina na ang baterya")
                    : (curPct >= 0 ? "Low battery, " + curPct + " percent remaining" : "Low battery");
        } else {
            msg = prefs.isFil()
                    ? "Puno na ang baterya, isandaang porsyento na"
                    : "Battery fully charged at 100 percent";
        }
        int stream = CallStateHub.get().isAnyOngoing()
                ? AudioManager.STREAM_VOICE_CALL
                : AudioManager.STREAM_MUSIC;
        if (stream == AudioManager.STREAM_MUSIC) {
            try {
                AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                if (am != null && am.getStreamVolume(AudioManager.STREAM_MUSIC) == 0
                        && am.getStreamVolume(AudioManager.STREAM_NOTIFICATION) > 0) {
                    stream = AudioManager.STREAM_NOTIFICATION;
                }
            } catch (Throwable ignored) {}
        }
        int toneId = getSelectedBatteryToneId(kind);
        if (toneId > 0) {
            BatteryToneSynth.playTone(toneId, stream);
        }
        final String finalMsg = msg;
        final int finalStream = stream;
        long delayMs = (toneId > 0) ? 320L : 0L;
        if (delayMs > 0L) {
            mainHandler.postDelayed(() -> speakNow(finalMsg, "vc_bat_" + System.currentTimeMillis(), finalStream), delayMs);
        } else {
            speakNow(finalMsg, "vc_bat_" + System.currentTimeMillis(), finalStream);
        }
    }

    private int getSelectedBatteryToneId(String kind) {
        if ("disconnected".equals(kind)) return prefs.getBatteryToneDisconnected();
        if ("low".equals(kind)) return prefs.getBatteryToneLow();
        if ("full".equals(kind)) return prefs.getBatteryToneFull();
        return prefs.getBatteryToneConnected();
    }

    public void previewBatteryTone(int toneId) {
        if (toneId <= 0) {
            BatteryToneSynth.stop();
            return;
        }
        BatteryToneSynth.playTone(toneId, AudioManager.STREAM_MUSIC);
    }

    public void stopBatteryTone() {
        BatteryToneSynth.stop();
    }

    public void previewClockChime(int chimeId) {
        if (chimeId <= 0) {
            ClockChimeSynth.stop();
            return;
        }
        ClockChimeSynth.playChime(chimeId, AudioManager.STREAM_MUSIC);
    }

    public void stopClockChime() {
        ClockChimeSynth.stop();
        stopClockVoice();
    }

    public synchronized void stopClockVoice() {
        clockVoiceSeq++;
        if (clockVoicePlayer != null) {
            try { clockVoicePlayer.stop(); } catch (Throwable ignored) {}
            try { clockVoicePlayer.release(); } catch (Throwable ignored) {}
            clockVoicePlayer = null;
        }
    }

    public boolean hasEmbeddedVoicePack(int voiceId) {
        if (voiceId < 1 || voiceId > TalkingClock.VOICE_COUNT) return false;
        String folder = TalkingClock.getVoiceFolder(voiceId);
        if (folder.isEmpty()) return false;
        try (AssetFileDescriptor afd = appCtx.getAssets().openFd("voices/" + folder + "/prefix.mp3")) {
            return afd != null && afd.getLength() > 0;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private void playClockVoiceClipSeq(final String folder, final String[] keys, final int idx, final int seq) {
        if (seq != clockVoiceSeq || keys == null || idx >= keys.length) return;
        AssetFileDescriptor afd = null;
        MediaPlayer mp = null;
        try {
            afd = appCtx.getAssets().openFd("voices/" + folder + "/" + keys[idx] + ".mp3");
            mp = new MediaPlayer();
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
            try { afd.close(); } catch (Throwable ignored) {}
            afd = null;
            float vol = Math.max(0.1f, Math.min(1.0f, prefs.getTtsVolume()));
            mp.setVolume(vol, vol);
            final MediaPlayer refMp = mp;
            mp.setOnCompletionListener(p -> {
                synchronized (FeedbackManager.this) {
                    if (clockVoicePlayer == refMp) clockVoicePlayer = null;
                }
                try { refMp.release(); } catch (Throwable ignored) {}
                mainHandler.post(() -> playClockVoiceClipSeq(folder, keys, idx + 1, seq));
            });
            mp.setOnErrorListener((p, what, extra) -> {
                synchronized (FeedbackManager.this) {
                    if (clockVoicePlayer == refMp) clockVoicePlayer = null;
                }
                try { refMp.release(); } catch (Throwable ignored) {}
                mainHandler.post(() -> playClockVoiceClipSeq(folder, keys, idx + 1, seq));
                return true;
            });
            synchronized (FeedbackManager.this) {
                if (seq != clockVoiceSeq) {
                    mp.release();
                    return;
                }
                clockVoicePlayer = mp;
            }
            mp.prepare();
            mp.start();
        } catch (Throwable ignored) {
            if (afd != null) { try { afd.close(); } catch (Throwable ignored2) {} }
            if (mp != null) { try { mp.release(); } catch (Throwable ignored2) {} }
            mainHandler.post(() -> playClockVoiceClipSeq(folder, keys, idx + 1, seq));
        }
    }

    private Voice pickDistinctTtsVoice(int voiceId, Locale targetLoc) {
        if (tts == null || voiceId <= 0) return null;
        try {
            Set<Voice> all = tts.getVoices();
            if (all == null || all.isEmpty()) return null;
            String wantLang = targetLoc.getLanguage().toLowerCase(Locale.US);
            List<Voice> matching = new ArrayList<>();
            for (Voice v : all) {
                if (v == null || v.getLocale() == null) continue;
                String vl = v.getLocale().getLanguage().toLowerCase(Locale.US);
                if (vl.equals(wantLang) || (wantLang.equals("fil") && (vl.equals("tl") || vl.equals("fil")))) {
                    matching.add(v);
                }
            }
            if (matching.isEmpty()) return null;
            Collections.sort(matching, (a, b) -> {
                boolean aOff = !a.isNetworkConnectionRequired();
                boolean bOff = !b.isNetworkConnectionRequired();
                if (aOff != bOff) return aOff ? -1 : 1;
                return a.getName().compareToIgnoreCase(b.getName());
            });
            boolean wantMale = TalkingClock.isVoiceMale(voiceId);
            List<Voice> genderPool = new ArrayList<>();
            for (Voice v : matching) {
                String n = v.getName().toLowerCase(Locale.US);
                boolean looksMale = n.contains("male") || n.contains("#male") || n.contains("tpd") || n.contains("sfg") || n.contains("iom") || n.contains("iol") || n.contains("rjs");
                boolean looksFemale = n.contains("female") || n.contains("#female") || n.contains("tpf") || n.contains("iob") || n.contains("iof");
                if (wantMale && looksMale) genderPool.add(v);
                else if (!wantMale && looksFemale) genderPool.add(v);
            }
            List<Voice> pool = genderPool.isEmpty() ? matching : genderPool;
            return pool.get((voiceId - 1) % pool.size());
        } catch (Throwable ignored) {
            return null;
        }
    }

    public synchronized void rescheduleTalkingClock() {
        if (talkingClockRunnable != null) {
            mainHandler.removeCallbacks(talkingClockRunnable);
            talkingClockRunnable = null;
        }
        final int intervalMin = prefs.getTalkingClockIntervalMin();
        if (intervalMin <= 0) return;
        java.util.Calendar cal = java.util.Calendar.getInstance();
        int curMin = cal.get(java.util.Calendar.MINUTE);
        int curSec = cal.get(java.util.Calendar.SECOND);
        int curMs = cal.get(java.util.Calendar.MILLISECOND);
        int nextMin = ((curMin / intervalMin) + 1) * intervalMin;
        long delayMs = ((long)(nextMin - curMin) * 60L - curSec) * 1000L - curMs;
        if (delayMs < 2000L) delayMs += intervalMin * 60000L;
        talkingClockRunnable = new Runnable() {
            @Override
            public void run() {
                if (prefs.getTalkingClockIntervalMin() > 0
                        && !prefs.isVolcallPaused()
                        && !prefs.isInQuietHoursNow()
                        && !CallStateHub.get().isAnyOngoing()) {
                    speakTalkingClock(prefs.getTalkingClockVoiceId(), false);
                }
                rescheduleTalkingClock();
            }
        };
        mainHandler.postDelayed(talkingClockRunnable, delayMs);
    }

    public void speakTalkingClock(final int voiceId, final boolean isPreview) {
        if (!isPreview && prefs.isRespectSilentDnd()) {
            try {
                NotificationManager nm = (NotificationManager) appCtx.getSystemService(Context.NOTIFICATION_SERVICE);
                if (nm != null && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL
                        && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_UNKNOWN) {
                    return;
                }
                AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                if (am != null && am.getRingerMode() == AudioManager.RINGER_MODE_SILENT) return;
            } catch (Throwable ignored) {}
        }
        stopClockVoice();
        final int chimeId = prefs.getTalkingClockChimeId();
        if (chimeId > 0) {
            ClockChimeSynth.playChime(chimeId, AudioManager.STREAM_MUSIC);
        }
        final boolean hasRealPack = hasEmbeddedVoicePack(voiceId);
        final String phrase = TalkingClock.buildTimePhrase(voiceId, prefs.isFil(), prefs.isTalkingClock24h());
        long delay = chimeId > 0 ? 480L : 0L;
        if (hasRealPack) {
            final int seq;
            synchronized (FeedbackManager.this) {
                seq = clockVoiceSeq;
            }
            final String folder = TalkingClock.getVoiceFolder(voiceId);
            final String[] keys = TalkingClock.buildTimeClipKeys(voiceId, prefs.isFil(), prefs.isTalkingClock24h());
            mainHandler.postDelayed(() -> playClockVoiceClipSeq(folder, keys, 0, seq), delay);
            return;
        }
        mainHandler.postDelayed(() -> {
            synchronized (FeedbackManager.this) {
                reinitIfEngineChanged();
                if (tts == null) initTts(prefs.getTtsEngine());
                if (tts == null || !ttsReady) return;
                try {
                    if (voiceId > 0) {
                        Locale vLoc = TalkingClock.isVoiceFil(voiceId, prefs.isFil())
                                ? new Locale("fil", "PH")
                                : resolveTtsLocale(prefs.getLanguage());
                        int r = tts.setLanguage(vLoc);
                        if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED) {
                            vLoc = Locale.US;
                            tts.setLanguage(vLoc);
                        }
                        Voice matched = pickDistinctTtsVoice(voiceId, vLoc);
                        if (matched != null) {
                            try { tts.setVoice(matched); } catch (Throwable ignored) {}
                        }
                        tts.setPitch(TalkingClock.getVoicePitch(voiceId));
                        tts.setSpeechRate(TalkingClock.getVoiceRate(voiceId));
                        cachedLang = "";
                        cachedPitch = -1f;
                        cachedSpeed = -1f;
                        cachedVoiceName = "";
                        tts.setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_MEDIA)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                                .build());
                        Bundle params = new Bundle();
                        params.putInt(TextToSpeech.Engine.KEY_PARAM_STREAM, AudioManager.STREAM_MUSIC);
                        params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, prefs.getTtsVolume());
                        tts.speak(phrase, TextToSpeech.QUEUE_FLUSH, params, "vc_clk_" + System.currentTimeMillis());
                    } else {
                        speakNow(phrase, "vc_clk_" + System.currentTimeMillis(), AudioManager.STREAM_MUSIC);
                    }
                } catch (Throwable ignored) {}
            }
        }, delay);
    }

    public void announceCallElapsedMinutes(int mins) {
        if (mins <= 0 || prefs.isVolcallPaused()) return;
        String msg = prefs.isFil()
                ? mins + " minuto na ang tawag"
                : mins + (mins == 1 ? " minute on call" : " minutes on call");
        speakNow(msg, "vc_rem_" + System.currentTimeMillis(), AudioManager.STREAM_VOICE_CALL);
    }

    private String getLowBatterySuffix() {
        if (!prefs.isChargerVoiceAlertEnabled()) return "";
        try {
            BatteryManager bm = (BatteryManager) appCtx.getSystemService(Context.BATTERY_SERVICE);
            if (bm != null) {
                int pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
                if (pct > 0 && pct <= 15) {
                    return prefs.isFil()
                            ? ". Babala, mahina na ang baterya, " + pct + " porsyento na lang"
                            : ". Warning, low battery, " + pct + " percent";
                }
            }
        } catch (Throwable ignored) {}
        return "";
    }


    private boolean tryPlayRingtoneUri(Uri uri) {
        if (uri == null || Uri.EMPTY.equals(uri)) return false;
        try {
            Ringtone rt = RingtoneManager.getRingtone(appCtx, uri);
            if (rt != null) {
                rt.setAudioAttributes(new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build());
                rt.play();
                simTestRingtone = rt;
                return true;
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private void startPerAppSynthRingtone(String src) {
        final String key = src == null ? "" : src.toLowerCase(Locale.ROOT);
        // Distinct melodic patterns (Hz, durationMs, pauseMs) per VoIP app when real app audio is private/uninstalled
        final double[][] pattern;
        if (key.contains("messenger")) {
            pattern = new double[][]{
                    {523.25, 130, 35}, {659.25, 130, 35}, {783.99, 130, 35}, {1046.50, 220, 140},
                    {783.99, 120, 35}, {1046.50, 260, 700}
            };
        } else if (key.contains("whatsapp")) {
            pattern = new double[][]{
                    {659.25, 160, 40}, {783.99, 160, 40}, {987.77, 220, 80},
                    {783.99, 160, 40}, {659.25, 280, 750}
            };
        } else if (key.contains("telegram")) {
            pattern = new double[][]{
                    {587.33, 140, 30}, {739.99, 140, 30}, {880.00, 140, 30}, {1174.66, 240, 80},
                    {880.00, 220, 720}
            };
        } else if (key.contains("viber")) {
            pattern = new double[][]{
                    {880.00, 95, 35}, {1108.73, 95, 35}, {880.00, 95, 35}, {1108.73, 180, 160},
                    {880.00, 95, 35}, {1108.73, 180, 750}
            };
        } else {
            // TikTok modern upbeat synth motif
            pattern = new double[][]{
                    {698.46, 120, 30}, {880.00, 120, 30}, {1046.50, 150, 50},
                    {880.00, 110, 30}, {783.99, 110, 30}, {1046.50, 260, 680}
            };
        }
        simSynthCancelled = false;
        simSynthThread = new Thread(() -> {
            final int sr = 22050;
            AudioTrack track = null;
            try {
                int minBuf = AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
                track = new AudioTrack.Builder()
                        .setAudioAttributes(new AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_NOTIFICATION_RINGTONE)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(sr)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setBufferSizeInBytes(Math.max(minBuf, sr / 2))
                        .setTransferMode(AudioTrack.MODE_STREAM)
                        .build();
                simSynthTrack = track;
                track.play();
                long deadline = System.currentTimeMillis() + 9200L;
                while (!simSynthCancelled && System.currentTimeMillis() < deadline) {
                    for (double[] note : pattern) {
                        if (simSynthCancelled || System.currentTimeMillis() >= deadline) break;
                        double freq = note[0];
                        int toneSamples = (int) (sr * (note[1] / 1000.0));
                        int pauseSamples = (int) (sr * (note[2] / 1000.0));
                        short[] buf = new short[toneSamples + pauseSamples];
                        int fade = Math.max(1, Math.min(toneSamples / 6, 300));
                        for (int i = 0; i < toneSamples; i++) {
                            double env = 1.0;
                            if (i < fade) env = (double) i / fade;
                            else if (i > toneSamples - fade) env = (double) (toneSamples - i) / fade;
                            double w = Math.sin(2.0 * Math.PI * freq * i / sr) * 0.72
                                    + Math.sin(4.0 * Math.PI * freq * i / sr) * 0.22;
                            buf[i] = (short) (w * env * 13500.0);
                        }
                        if (!simSynthCancelled) {
                            track.write(buf, 0, buf.length);
                        }
                    }
                }
            } catch (Throwable ignored) {
            } finally {
                if (track != null) {
                    try { track.stop(); } catch (Throwable ignored) {}
                    try { track.release(); } catch (Throwable ignored) {}
                }
                if (simSynthTrack == track) simSynthTrack = null;
            }
        }, "VolCall-SimRing");
        simSynthThread.start();
    }

    private String getAppKeyForSource(String src) {
        String s = src == null ? "" : src.toLowerCase(Locale.ROOT);
        if (s.contains("messenger")) return "messenger";
        if (s.contains("whatsapp")) return "whatsapp";
        if (s.contains("telegram")) return "telegram";
        if (s.contains("viber")) return "viber";
        if (s.contains("tiktok")) return "tiktok";
        return "sim";
    }

    private int getBuiltInRingtoneResId(String src) {
        String k = getAppKeyForSource(src);
        if ("messenger".equals(k)) return R.raw.ring_messenger;
        if ("whatsapp".equals(k)) return R.raw.ring_whatsapp;
        if ("telegram".equals(k)) return R.raw.ring_telegram;
        if ("viber".equals(k)) return R.raw.ring_viber;
        if ("tiktok".equals(k)) return R.raw.ring_tiktok;
        return R.raw.ring_sim;
    }

    private boolean playCustomUriRingtone(String uriStr) {
        if (uriStr == null || uriStr.trim().isEmpty()) return false;
        try {
            MediaPlayer mp = new MediaPlayer();
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build());
            mp.setDataSource(appCtx, Uri.parse(uriStr));
            mp.setLooping(true);
            mp.setVolume(0.95f, 0.95f);
            mp.prepare();
            mp.start();
            simTestPlayer = mp;
            return true;
        } catch (Throwable t) {
            prefs.setLastError("CustomRing: " + t.getClass().getSimpleName());
            return false;
        }
    }

    private boolean playBuiltInRingtone(int resId) {
        try {
            MediaPlayer mp = new MediaPlayer();
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build());
            android.content.res.AssetFileDescriptor afd = appCtx.getResources().openRawResourceFd(resId);
            if (afd == null) {
                mp.release();
                return false;
            }
            mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
            afd.close();
            mp.setLooping(true);
            mp.setVolume(0.95f, 0.95f);
            mp.prepare();
            mp.start();
            simTestPlayer = mp;
            return true;
        } catch (Throwable t) {
            prefs.setLastError("SimMp: " + t.getClass().getSimpleName());
            return false;
        }
    }

    public synchronized void startSimulatedIncomingCall(String sourceLabel) {
        stopSimulatedIncomingCall();
        final String src = (sourceLabel == null || sourceLabel.trim().isEmpty()) ? "SIM" : sourceLabel.trim();
        try {
            String appKey = getAppKeyForSource(src);
            String customUri = prefs.getCustomTestRingtone(appKey);
            int rawResId = getBuiltInRingtoneResId(src);
            if (!customUri.isEmpty() && playCustomUriRingtone(customUri)) {
                // Playing user-selected custom audio file for this app
            } else if (rawResId == R.raw.ring_sim) {
                AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                boolean ringAudible = am == null || am.getStreamVolume(AudioManager.STREAM_RING) > 0;
                Uri defaultRing = RingtoneManager.getActualDefaultRingtoneUri(appCtx, RingtoneManager.TYPE_RINGTONE);
                if (defaultRing == null) defaultRing = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE);
                boolean playedRealSim = ringAudible && tryPlayRingtoneUri(defaultRing);
                if (!playedRealSim) {
                    playBuiltInRingtone(R.raw.ring_sim);
                }
            } else {
                // Guaranteed distinct studio ringtone for Messenger, WhatsApp, Telegram, Viber, TikTok
                if (!playBuiltInRingtone(rawResId)) {
                    startPerAppSynthRingtone(src);
                }
            }
        } catch (Throwable t) {
            prefs.setLastError("SimRing: " + t.getClass().getSimpleName());
        }
        String sampleCaller = prefs.isFil() ? "Juan Dela Cruz" : "Sample Caller";
        String customIntro = prefs.getCustomAnnouncePrefix();
        String msg;
        if (!customIntro.isEmpty()) {
            msg = customIntro + " " + sampleCaller + ", " + src + getLowBatterySuffix();
        } else {
            msg = prefs.isFil()
                    ? "May papasok na tawag mula kay " + sampleCaller + ", sa " + src + getLowBatterySuffix()
                    : "Incoming call from " + sampleCaller + " on " + src + getLowBatterySuffix();
        }
        simTestSpeakRunnable = () -> {
            synchronized (FeedbackManager.this) {
                if (simTestSpeakRunnable == null) return;
                if (simTestPlayer != null) {
                    try { simTestPlayer.setVolume(0.22f, 0.22f); } catch (Throwable ignored) {}
                }
                requestDuckingFocus();
                speakNow(msg, "vc_cw_simtest_" + System.currentTimeMillis(), AudioManager.STREAM_MUSIC);
            }
        };
        mainHandler.postDelayed(simTestSpeakRunnable, 900L);
        simTestStopRunnable = this::stopSimulatedIncomingCall;
        mainHandler.postDelayed(simTestStopRunnable, 9500L);
    }

    public synchronized void stopSimulatedIncomingCall() {
        if (simTestSpeakRunnable != null) {
            mainHandler.removeCallbacks(simTestSpeakRunnable);
            simTestSpeakRunnable = null;
        }
        if (simTestStopRunnable != null) {
            mainHandler.removeCallbacks(simTestStopRunnable);
            simTestStopRunnable = null;
        }
        if (simTestPlayer != null) {
            try { if (simTestPlayer.isPlaying()) simTestPlayer.stop(); } catch (Throwable ignored) {}
            try { simTestPlayer.release(); } catch (Throwable ignored) {}
            simTestPlayer = null;
        }
        if (simTestRingtone != null) {
            try { if (simTestRingtone.isPlaying()) simTestRingtone.stop(); } catch (Throwable ignored) {}
            simTestRingtone = null;
        }
        simSynthCancelled = true;
        AudioTrack tr = simSynthTrack;
        if (tr != null) {
            try { tr.pause(); tr.flush(); tr.stop(); } catch (Throwable ignored) {}
        }
        if (simSynthThread != null) {
            try { simSynthThread.interrupt(); } catch (Throwable ignored) {}
            simSynthThread = null;
        }
        abandonDuckingFocus();
    }

    public void startCallerAnnouncement(String sourceLabel, String rawCaller) {
        startCallerAnnouncement(sourceLabel, rawCaller, false, false, "");
    }

    public void startCallerAnnouncement(String sourceLabel, String rawCaller, boolean isVideoCall, boolean isGroupCall, String rawGroupName) {
        String safeGroup = rawGroupName == null ? "" : rawGroupName.trim();
        if (isMutedCaller(rawCaller) || (!safeGroup.isEmpty() && isMutedCaller(safeGroup))) return;
        boolean isVip = isVipCaller(rawCaller) || (!safeGroup.isEmpty() && isVipCaller(safeGroup));
        if (!prefs.isAnnouncerEnabled() || prefs.isVolcallPaused()) return;
        if (prefs.isInQuietHoursNow() && !isVip) return;
        if (prefs.isHeadsetOnlyAnnouncer() && !isHeadsetConnected(appCtx)) {
            return;
        }
        if (prefs.isRespectSilentDnd()) {
            try {
                AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                if (am != null && am.getRingerMode() != AudioManager.RINGER_MODE_NORMAL) {
                    return;
                }
                NotificationManager nm = (NotificationManager) appCtx.getSystemService(Context.NOTIFICATION_SERVICE);
                if (nm != null && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL
                        && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_UNKNOWN) {
                    return;
                }
            } catch (Throwable ignored) {}
        }

        String cleanCaller = sanitizeCallerForSpeech(resolveContactAlias(rawCaller), prefs.isUnknownNumberDigits(), prefs.isFil());
        String cleanGroup = rawGroupName == null ? "" : sanitizeCallerForSpeech(rawGroupName.trim(), false, prefs.isFil());
        boolean callerDistinctFromGroup = !cleanCaller.isEmpty() && !cleanCaller.equalsIgnoreCase(cleanGroup);
        String customPre = prefs.getCustomAnnouncePrefix();
        String vipTag = isVip ? (prefs.isFil() ? "Mahalagang tawag. " : "VIP. ") : "";
        String msg;

        if (isGroupCall) {
            if (prefs.isFil()) {
                String callKindFil = isVideoCall ? "pangkatang bidyo tawag" : "pangkatang tawag";
                if (!cleanGroup.isEmpty()) {
                    msg = vipTag + "May papasok na " + callKindFil + " sa " + sourceLabel
                            + (callerDistinctFromGroup ? (" mula kay " + cleanCaller) : "")
                            + ", sa grupong " + cleanGroup + getLowBatterySuffix();
                } else {
                    msg = vipTag + "May papasok na " + callKindFil + " sa " + sourceLabel
                            + (!cleanCaller.isEmpty() ? (" mula kay " + cleanCaller) : "") + getLowBatterySuffix();
                }
            } else {
                String callKindEn = isVideoCall ? "group video call" : "group call";
                if (!cleanGroup.isEmpty()) {
                    msg = vipTag + "Incoming " + sourceLabel + " " + callKindEn
                            + (callerDistinctFromGroup ? (" from " + cleanCaller) : "")
                            + " in " + cleanGroup + getLowBatterySuffix();
                } else {
                    msg = vipTag + "Incoming " + sourceLabel + " " + callKindEn
                            + (!cleanCaller.isEmpty() ? (" from " + cleanCaller) : "") + getLowBatterySuffix();
                }
            }
        } else if (customPre != null && !customPre.isEmpty()) {
            String vidTag = isVideoCall ? " video call," : "";
            msg = vipTag + customPre + vidTag + " " + (cleanCaller.isEmpty() ? sourceLabel : (cleanCaller + ", " + sourceLabel)) + getLowBatterySuffix();
        } else if (prefs.isFil()) {
            String callWord = isVideoCall ? "bidyo tawag" : "tawag";
            msg = vipTag + (cleanCaller.isEmpty()
                    ? "May papasok na " + callWord + " mula sa " + sourceLabel
                    : "May papasok na " + callWord + " mula kay " + cleanCaller + ", sa " + sourceLabel) + getLowBatterySuffix();
        } else {
            String callWord = isVideoCall ? "video call" : "call";
            msg = vipTag + (cleanCaller.isEmpty()
                    ? "Incoming " + callWord + " on " + sourceLabel
                    : "Incoming " + callWord + " from " + cleanCaller + " on " + sourceLabel) + getLowBatterySuffix();
        }

        int repeatCfg = prefs.getAnnouncerRepeatCount();
        synchronized (this) {
            stopAnnouncementLocked();
            pendingAnnouncement = msg;
            announceRemaining = (repeatCfg == 0) ? 999 : repeatCfg;
            announceGen++;
            final int startGen = announceGen;
            int startDelayMs = prefs.getAnnouncerStartDelayMs();
            if (startDelayMs > 0) {
                mainHandler.postDelayed(() -> {
                    synchronized (FeedbackManager.this) {
                        if (startGen == announceGen && CallStateHub.get().isAnyRinging()) {
                            speakAnnouncementStepLocked(startGen);
                        }
                    }
                }, startDelayMs);
            } else {
                speakAnnouncementStepLocked(startGen);
            }
        }
    }

    private void requestDuckingFocus() {
        try {
            AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            if (activeDuckFocusRequest == null) {
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build();
                activeDuckFocusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                        .setAudioAttributes(attrs)
                        .setAcceptsDelayedFocusGain(false)
                        .setOnAudioFocusChangeListener(focusChange -> {})
                        .build();
            }
            am.requestAudioFocus(activeDuckFocusRequest);
        } catch (Throwable ignored) {}
    }

    private void abandonDuckingFocus() {
        try {
            if (activeDuckFocusRequest != null) {
                AudioManager am = (AudioManager) appCtx.getSystemService(Context.AUDIO_SERVICE);
                if (am != null) am.abandonAudioFocusRequest(activeDuckFocusRequest);
            }
        } catch (Throwable ignored) {}
    }

    public void announceCallWaiting(String sourceLabel, String rawCaller) {
        if (isMutedCaller(rawCaller)) return;
        boolean isVip = isVipCaller(rawCaller);
        if (!prefs.isAnnouncerEnabled() || prefs.isVolcallPaused()) return;
        if (prefs.isInQuietHoursNow() && !isVip) return;
        if (prefs.isHeadsetOnlyAnnouncer() && !isHeadsetConnected(appCtx)) return;
        if (prefs.isRespectSilentDnd()) {
            try {
                NotificationManager nm = (NotificationManager) appCtx.getSystemService(Context.NOTIFICATION_SERVICE);
                if (nm != null && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL
                        && nm.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_UNKNOWN) {
                    return;
                }
            } catch (Throwable ignored) {}
        }
        String cleanCaller = sanitizeCallerForSpeech(resolveContactAlias(rawCaller), prefs.isUnknownNumberDigits(), prefs.isFil());
        String src = (sourceLabel == null || sourceLabel.trim().isEmpty()) ? "Call" : sourceLabel.trim();
        String msg;
        if (prefs.isFil()) {
            msg = cleanCaller.isEmpty()
                    ? "May naghihintay na tawag mula sa " + src
                    : "May naghihintay na tawag mula kay " + cleanCaller + ", sa " + src;
        } else {
            msg = cleanCaller.isEmpty()
                    ? "Call waiting on " + src
                    : "Call waiting from " + cleanCaller + " on " + src;
        }
        if (isVip) msg = (prefs.isFil() ? "Mahalagang tawag. " : "VIP. ") + msg;
        requestDuckingFocus();
        speakNow(msg, "vc_cw_" + System.currentTimeMillis(), AudioManager.STREAM_VOICE_CALL);
    }

    private void speakAnnouncementStepLocked(int gen) {
        if (gen != announceGen || announceRemaining <= 0 || pendingAnnouncement == null) return;
        announceRemaining--;
        requestDuckingFocus();
        String uid = "vc_ann_" + gen + "_" + announceRemaining;
        speakNow(pendingAnnouncement, uid, AudioManager.STREAM_RING);

        float effSpeed = prefs.getTtsSpeed() > 0.01f ? prefs.getTtsSpeed() : 1.0f;
        long dynamicTimeoutMs = Math.max(4000L, Math.min(14000L, (long) (pendingAnnouncement.length() * 95L / Math.max(0.25f, effSpeed)) + 2500L));
        if (safetyTimeoutRunnable != null) mainHandler.removeCallbacks(safetyTimeoutRunnable);
        safetyTimeoutRunnable = () -> {
            synchronized (FeedbackManager.this) {
                if (gen == announceGen && announceRemaining > 0 && CallStateHub.get().isAnyRinging()) {
                    speakAnnouncementStepLocked(gen);
                }
            }
        };
        mainHandler.postDelayed(safetyTimeoutRunnable, dynamicTimeoutMs);
    }

    private void handleUtteranceDone(String utteranceId) {
        if (utteranceId == null) return;
        if (utteranceId.startsWith("vc_cw_")) {
            if (utteranceId.startsWith("vc_cw_simtest_") && simTestPlayer != null) {
                try { simTestPlayer.setVolume(0.95f, 0.95f); } catch (Throwable ignored) {}
            }
            abandonDuckingFocus();
            return;
        }
        if (!utteranceId.startsWith("vc_ann_")) return;
        synchronized (this) {
            String prefix = "vc_ann_" + announceGen + "_";
            if (!utteranceId.startsWith(prefix)) return;
            if (safetyTimeoutRunnable != null) {
                mainHandler.removeCallbacks(safetyTimeoutRunnable);
                safetyTimeoutRunnable = null;
            }
            if (announceRemaining > 0 && CallStateHub.get().isAnyRinging()) {
                int gen = announceGen;
                long delayMs = prefs.getAnnouncerRepeatDelayMs();
                mainHandler.postDelayed(() -> {
                    synchronized (FeedbackManager.this) {
                        if (gen == announceGen && CallStateHub.get().isAnyRinging()) {
                            speakAnnouncementStepLocked(gen);
                        }
                    }
                }, delayMs);
            } else {
                abandonDuckingFocus();
            }
        }
    }

    public synchronized void stopAnnouncement() {
        boolean hadActive = (announceRemaining > 0 || pendingAnnouncement != null || safetyTimeoutRunnable != null);
        stopAnnouncementLocked();
        if (hadActive && ttsReady && tts != null) {
            try { tts.stop(); } catch (Throwable ignored) {}
        }
    }

    private void stopAnnouncementLocked() {
        announceGen++;
        announceRemaining = 0;
        pendingAnnouncement = null;
        if (safetyTimeoutRunnable != null) {
            mainHandler.removeCallbacks(safetyTimeoutRunnable);
            safetyTimeoutRunnable = null;
        }
        stopSimulatedIncomingCall();
        abandonDuckingFocus();
    }

    private synchronized void speakNow(String text, String utteranceId, int streamType) {
        if (text == null || text.trim().isEmpty()) return;
        reinitIfEngineChanged();
        if (!ttsReady || tts == null) {
            pendingSpeechText = text;
            pendingSpeechUid = utteranceId;
            pendingSpeechStream = streamType;
            return;
        }
        applyCachedVoiceParams();
        try {
            int usage;
            if (streamType == AudioManager.STREAM_VOICE_CALL) {
                usage = AudioAttributes.USAGE_VOICE_COMMUNICATION;
            } else if (streamType == AudioManager.STREAM_RING) {
                usage = AudioAttributes.USAGE_NOTIFICATION_RINGTONE;
            } else if (streamType == AudioManager.STREAM_NOTIFICATION) {
                usage = AudioAttributes.USAGE_NOTIFICATION;
            } else {
                usage = AudioAttributes.USAGE_MEDIA;
            }
            tts.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(usage)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            Bundle params = new Bundle();
            params.putInt(TextToSpeech.Engine.KEY_PARAM_STREAM, streamType);
            params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, prefs.getTtsVolume());
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, params, utteranceId);
        } catch (Throwable ignored) {}
    }

    public static String sanitizeCallerForSpeech(String raw) {
        return sanitizeCallerForSpeech(raw, true, false);
    }

    public static String sanitizeCallerForSpeech(String raw, boolean readDigits, boolean isFil) {
        if (raw == null) return "";
        String s = raw.trim();
        if (s.isEmpty()) return "";
        String low = s.toLowerCase(Locale.ROOT);
        if (low.contains("sensitive notification")
                || low.contains("content hidden")
                || low.contains("contents hidden")
                || low.contains("new message")
                || low.equals("incoming call")
                || low.equals("voice call")
                || low.equals("audio call")
                || low.equals("video call")
                || low.equals("unknown")) {
            return "";
        }
        String stripped = s.replaceAll("[\\s\\-()\\.]", "");
        if (stripped.matches("^\\+?\\d{5,16}$")) {
            if (!readDigits) {
                return isFil ? "hindi kilalang numero" : "an unknown number";
            }
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < stripped.length(); i++) {
                char c = stripped.charAt(i);
                if (c == '+') sb.append("plus ");
                else sb.append(c).append(' ');
            }
            return sb.toString().trim();
        }
        return s;
    }

    public synchronized void shutdown() {
        stopAnnouncementLocked();
        if (talkingClockRunnable != null) {
            mainHandler.removeCallbacks(talkingClockRunnable);
            talkingClockRunnable = null;
        }
        BatteryToneSynth.stop();
        ClockChimeSynth.stop();
        stopClockVoice();
        if (tts != null) {
            try { tts.stop(); tts.shutdown(); } catch (Throwable ignored) {}
            tts = null;
        }
        ttsReady = false;
    }
}
''')

# 7. Java Source: CallStateHub.java
write_file(f"{PKG_PATH}/CallStateHub.java", r'''
package com.reybuenaventura.volcall;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import java.util.Set;

public class CallStateHub {
    private static final CallStateHub INSTANCE = new CallStateHub();
    public static final String STATUS_CHANNEL_ID = "volcall_call_status_quiet";
    private volatile String lastNotifSignature = "";
    public static final int STATUS_NOTIF_ID = 2026;

    public volatile boolean simRinging = false;
    public volatile boolean simOngoing = false;
    public volatile boolean simCallWaiting = false;

    public volatile boolean voipRinging = false;
    public volatile boolean voipOngoing = false;
    public volatile boolean voipCallWaiting = false;

    public volatile String activeSimLabel = "SIM";
    public volatile String activeVoipApp = "";
    public volatile String activeVoipPkg = "";
    public volatile String activeCallerName = "";
    public volatile boolean voipIsVideoCall = false;
    public volatile boolean voipIsGroupCall = false;
    public volatile String voipGroupName = "";

    public volatile String activeVoipNotifKey = null;
    public volatile String voipCallWaitingNotifKey = null;
    public volatile String activeSimNotifKey = null;

    public volatile PendingIntent simAnswerIntent = null;
    public volatile PendingIntent simDeclineIntent = null;
    public volatile PendingIntent simMuteIntent = null;
    public volatile PendingIntent simSpeakerIntent = null;

    public volatile PendingIntent voipAnswerIntent = null;
    public volatile PendingIntent voipDeclineIntent = null;
    public volatile PendingIntent voipMuteIntent = null;
    public volatile PendingIntent voipSpeakerIntent = null;
    public volatile PendingIntent voipCwAnswerIntent = null;
    public volatile PendingIntent voipCwDeclineIntent = null;

    public volatile long ringStartMs = 0L;
    public volatile long ongoingStartMs = 0L;

    public synchronized void markOngoingStarted() {
        if (ongoingStartMs == 0L) ongoingStartMs = System.currentTimeMillis();
    }

    public synchronized long consumeOngoingDurationMs() {
        if (ongoingStartMs == 0L) return 0L;
        long dur = Math.max(0L, System.currentTimeMillis() - ongoingStartMs);
        ongoingStartMs = 0L;
        return dur;
    }
    public volatile boolean liveTestMode = false;
    public volatile String liveTestStatus = "";

    private Runnable liveTestUiRefreshCallback = null;
    private Runnable stateChangeListener = null;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private CallStateHub() {}

    public static CallStateHub get() { return INSTANCE; }

    public void setLiveTestUiRefreshCallback(Runnable r) { this.liveTestUiRefreshCallback = r; }
    public void setStateChangeListener(Runnable r) { this.stateChangeListener = r; }

    public void setLiveTestMode(Context ctx, boolean enabled) {
        this.liveTestMode = enabled;
        if (!enabled) this.liveTestStatus = "";
        Runnable sc = stateChangeListener;
        if (sc != null) mainHandler.post(sc);
        Runnable ui = liveTestUiRefreshCallback;
        if (ui != null) mainHandler.post(ui);
    }

    public void notifyStateChanged(Context ctx) {
        updateStatusNotification(ctx);
        Runnable sc = stateChangeListener;
        if (sc != null) mainHandler.post(sc);
        Runnable ui = liveTestUiRefreshCallback;
        if (ui != null) mainHandler.post(ui);
    }

    public void postLiveTestMessage(String msg) {
        this.liveTestStatus = msg;
        Runnable ui = liveTestUiRefreshCallback;
        if (ui != null) mainHandler.post(ui);
    }

    public boolean isAnyRinging() {
        return simRinging || voipRinging || simCallWaiting || voipCallWaiting;
    }

    public boolean isAnyOngoing() {
        return simOngoing || voipOngoing;
    }

    public boolean isCallWaiting() {
        return simCallWaiting || voipCallWaiting;
    }

    public boolean isAnyActive() {
        return isAnyRinging() || isAnyOngoing();
    }

    public synchronized void clearVoipState(Context ctx) {
        voipRinging = false;
        voipOngoing = false;
        voipCallWaiting = false;
        activeVoipApp = "";
        activeVoipPkg = "";
        voipIsVideoCall = false;
        voipIsGroupCall = false;
        voipGroupName = "";
        activeVoipNotifKey = null;
        voipCallWaitingNotifKey = null;
        voipAnswerIntent = null;
        voipDeclineIntent = null;
        voipMuteIntent = null;
        voipSpeakerIntent = null;
        voipCwAnswerIntent = null;
        voipCwDeclineIntent = null;
        if (!simRinging && !simCallWaiting) {
            FeedbackManager.get(ctx).stopAnnouncement();
        }
        notifyStateChanged(ctx);
    }

    public synchronized void clearSimState(Context ctx) {
        simRinging = false;
        simOngoing = false;
        simCallWaiting = false;
        activeCallerName = "";
        activeSimNotifKey = null;
        simAnswerIntent = null;
        simDeclineIntent = null;
        simMuteIntent = null;
        simSpeakerIntent = null;
        if (!voipRinging && !voipCallWaiting) {
            FeedbackManager.get(ctx).stopAnnouncement();
        }
        notifyStateChanged(ctx);
    }

    public synchronized void reconcileVoipIfOrphaned(Context ctx, Set<String> activeKeys) {
        if (voipCallWaiting && voipCallWaitingNotifKey != null) {
            if (activeKeys == null || !activeKeys.contains(voipCallWaitingNotifKey)) {
                voipCallWaiting = false;
                voipCallWaitingNotifKey = null;
                voipCwAnswerIntent = null;
                voipCwDeclineIntent = null;
                notifyStateChanged(ctx);
            }
        }
        if ((voipRinging || voipOngoing || voipCallWaiting) && activeVoipNotifKey != null) {
            if (activeKeys == null || !activeKeys.contains(activeVoipNotifKey)) {
                clearVoipState(ctx);
            }
        }
    }

    public void updateStatusNotification(Context ctx) {
        if (ctx == null) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            if (!isAnyActive()) {
                lastNotifSignature = "";
                nm.cancel(STATUS_NOTIF_ID);
                return;
            }

            if (Build.VERSION.SDK_INT >= 33) {
                if (ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                    return;
                }
            }

            Prefs p = new Prefs(ctx);
            NotificationChannel ch = nm.getNotificationChannel(STATUS_CHANNEL_ID);
            if (ch == null) {
                ch = new NotificationChannel(
                        STATUS_CHANNEL_ID,
                        p.isFil() ? "VolCall Status ng Tawag" : "VolCall Call Status",
                        NotificationManager.IMPORTANCE_MIN
                );
                ch.setSound(null, null);
                ch.enableVibration(false);
                ch.setShowBadge(false);
                nm.createNotificationChannel(ch);
            }

            String source = (voipOngoing || voipRinging || voipCallWaiting)
                    ? (activeVoipApp.isEmpty() ? "VoIP" : activeVoipApp)
                    : (activeSimLabel.isEmpty() ? "SIM" : activeSimLabel);

            String title;
            String body;
            if (isCallWaiting()) {
                title = "VolCall • Call Waiting (" + source + ")";
                body = p.isFil()
                        ? "Vol+ 1x: Sagutin • Power: Tanggihan"
                        : "Vol+ 1x: Answer • Power: Decline";
            } else if (isAnyOngoing()) {
                title = "VolCall • Ongoing Call (" + source + ")";
                body = p.isFil()
                        ? "Vol+ 2x: Mute • Vol- 2x: Loudspeaker"
                        : "Vol+ 2x: Mute • Vol- 2x: Loudspeaker";
            } else {
                title = "VolCall • Incoming Call (" + source + ")";
                body = (voipRinging && !simRinging)
                        ? (p.isFil() ? "Vol+ 1x: Sagutin • Power: Tanggihan"
                                     : "Vol+ 1x: Answer • Power: Decline")
                        : (p.isFil() ? "Idikit sa Tenga: Sagutin • Vol- 1x: Tahimik"
                                     : "Raise to Ear: Answer • Vol- 1x: Silence");
            }

            Intent openIntent = new Intent(ctx, MainActivity.class);
            PendingIntent pi = PendingIntent.getActivity(ctx, 2026, openIntent,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

            String sig = title + "|" + body;
            if (sig.equals(lastNotifSignature)) {
                return;
            }
            lastNotifSignature = sig;
            Notification notif = new Notification.Builder(ctx, STATUS_CHANNEL_ID)
                    .setSmallIcon(R.drawable.ic_volcall)
                    .setContentTitle(title)
                    .setContentText(body)
                    .setTicker(null)
                    .setOngoing(true)
                    .setOnlyAlertOnce(true)
                    .setContentIntent(pi)
                    .build();

            nm.notify(STATUS_NOTIF_ID, notif);
        } catch (Throwable ignored) {}
    }
}
''')

# 8. Java Source: VolCallNotificationListener.java
write_file(f"{PKG_PATH}/VolCallNotificationListener.java", r'''
package com.reybuenaventura.volcall;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.PendingIntent;
import android.net.Uri;
import android.os.Process;
import java.util.List;
import android.app.Person;
import android.content.ComponentName;
import android.content.Context;
import android.os.Build;
import android.os.Bundle;
import android.telecom.TelecomManager;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

public class VolCallNotificationListener extends NotificationListenerService {
    private static volatile VolCallNotificationListener activeInstance = null;

    public static Uri findAppCallRingtoneUri(String[] candidatePkgs, Uri defaultRingtone) {
        VolCallNotificationListener inst = activeInstance;
        if (inst == null || candidatePkgs == null) return null;
        Uri fallbackChannelSound = null;
        for (String pkg : candidatePkgs) {
            if (pkg == null || pkg.isEmpty()) continue;
            try {
                List<NotificationChannel> chs = inst.getNotificationChannels(pkg, Process.myUserHandle());
                if (chs == null) continue;
                for (NotificationChannel ch : chs) {
                    if (ch == null) continue;
                    Uri snd = ch.getSound();
                    if (snd == null || Uri.EMPTY.equals(snd)) continue;
                    String id = ch.getId() != null ? ch.getId().toLowerCase(Locale.ROOT) : "";
                    String name = ch.getName() != null ? ch.getName().toString().toLowerCase(Locale.ROOT) : "";
                    String combo = id + " " + name;
                    if (combo.contains("call") || combo.contains("ring") || combo.contains("voip")
                            || combo.contains("incoming") || combo.contains("av_")) {
                        if (defaultRingtone == null || !snd.equals(defaultRingtone)) {
                            return snd;
                        }
                        if (fallbackChannelSound == null) fallbackChannelSound = snd;
                    }
                }
            } catch (Throwable ignored) {}
        }
        return fallbackChannelSound;
    }

    public static final Map<String, String> VOIP_PACKAGES = new HashMap<>();
    static {
        VOIP_PACKAGES.put("com.facebook.orca", "Messenger");
        VOIP_PACKAGES.put("com.facebook.mlite", "Messenger Lite");
        VOIP_PACKAGES.put("org.telegram.messenger", "Telegram");
        VOIP_PACKAGES.put("org.thunderdog.challegram", "Telegram X");
        VOIP_PACKAGES.put("com.zhiliaoapp.musically", "TikTok");
        VOIP_PACKAGES.put("com.ss.android.ugc.trill", "TikTok");
        VOIP_PACKAGES.put("com.viber.voip", "Viber");
        VOIP_PACKAGES.put("com.whatsapp", "WhatsApp");
        VOIP_PACKAGES.put("com.whatsapp.w4b", "WhatsApp Business");
    }

    public static final Set<String> SIM_DIALER_PACKAGES = new HashSet<>();
    static {
        SIM_DIALER_PACKAGES.add("com.google.android.dialer");
        SIM_DIALER_PACKAGES.add("com.samsung.android.incallui");
        SIM_DIALER_PACKAGES.add("com.samsung.android.dialer");
        SIM_DIALER_PACKAGES.add("com.android.incallui");
        SIM_DIALER_PACKAGES.add("com.android.dialer");
        SIM_DIALER_PACKAGES.add("com.android.telecom");
        SIM_DIALER_PACKAGES.add("com.android.phone");
        SIM_DIALER_PACKAGES.add("com.oplus.dialer");
        SIM_DIALER_PACKAGES.add("com.coloros.incallui");
        SIM_DIALER_PACKAGES.add("com.oppo.incallui");
        SIM_DIALER_PACKAGES.add("com.oneplus.dialer");
        SIM_DIALER_PACKAGES.add("com.vivo.dialer");
        SIM_DIALER_PACKAGES.add("com.huawei.contacts");
        SIM_DIALER_PACKAGES.add("com.hihonor.contacts");
        SIM_DIALER_PACKAGES.add("com.asus.dialer");
        SIM_DIALER_PACKAGES.add("com.sh.smart.caller");
        SIM_DIALER_PACKAGES.add("com.transsion.dialer");
        SIM_DIALER_PACKAGES.add("com.truecaller");
    }

    public static boolean isDialerPackage(Context ctx, String pkg) {
        if (pkg == null || pkg.isEmpty()) return false;
        if (SIM_DIALER_PACKAGES.contains(pkg)) return true;
        try {
            TelecomManager tm = (TelecomManager) ctx.getSystemService(Context.TELECOM_SERVICE);
            if (tm != null) {
                String defPkg = tm.getDefaultDialerPackage();
                if (pkg.equals(defPkg)) return true;
            }
        } catch (Throwable ignored) {}
        String low = pkg.toLowerCase(Locale.ROOT);
        return low.contains("incallui") || low.contains(".dialer") || low.equals("com.android.server.telecom");
    }

    @Override
    public void onListenerConnected() {
        super.onListenerConnected();
        activeInstance = this;
        FeedbackManager.get(this).ensureBatteryMonitorRegistered();
        reconcileActiveNotifications();
    }

    public static boolean isListenerBound() {
        return activeInstance != null;
    }

    @Override
    public void onListenerDisconnected() {
        super.onListenerDisconnected();
        if (activeInstance == this) activeInstance = null;
        try {
            requestRebind(new ComponentName(this, VolCallNotificationListener.class));
        } catch (Throwable ignored) {}
    }

    public static void reconcileActiveNotifications() {
        VolCallNotificationListener inst = activeInstance;
        if (inst == null) return;
        try {
            StatusBarNotification[] list = inst.getActiveNotifications();
            Set<String> keys = new HashSet<>();
            if (list != null) {
                for (StatusBarNotification s : list) {
                    if (s == null || s.getKey() == null) continue;
                    Notification notif = s.getNotification();
                    if (notif == null) continue;
                    boolean ongoing = (notif.flags & Notification.FLAG_ONGOING_EVENT) != 0;
                    boolean callCat = Notification.CATEGORY_CALL.equals(notif.category);
                    if (ongoing || callCat) {
                        keys.add(s.getKey());
                    }
                }
            }
            CallStateHub.get().reconcileVoipIfOrphaned(inst, keys);
        } catch (Throwable ignored) {}
    }

    @Override
    public void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null) return;
        String pkg = sbn.getPackageName();
        if (pkg == null || pkg.equals(getPackageName())) return;

        Notification n = sbn.getNotification();
        if (n == null) return;

        Bundle extras = n.extras != null ? n.extras : new Bundle();
        String title = charSeq(extras.getCharSequence(Notification.EXTRA_TITLE));
        String text = charSeq(extras.getCharSequence(Notification.EXTRA_TEXT));
        String subText = charSeq(extras.getCharSequence(Notification.EXTRA_SUB_TEXT));
        String combined = (title + " " + text + " " + subText).toLowerCase(Locale.ROOT);

        boolean isMissedNotif = containsAny(combined, "missed call", "missed voice", "missed video", "hindi nasagot", "unanswered");
        if (isMissedNotif || containsAny(combined, "call ended", "declined", "natapos ang tawag", "ended the call", "call lasted")) {
            if (isMissedNotif && (VOIP_PACKAGES.containsKey(pkg) || isDialerPackage(this, pkg))) {
                String srcLabel = VOIP_PACKAGES.containsKey(pkg) ? VOIP_PACKAGES.get(pkg) : "Phone";
                String caller = !title.isEmpty() && !containsAny(title.toLowerCase(Locale.ROOT), "missed call", "hindi nasagot")
                        ? title : text;
                new Prefs(this).addRecentCall(caller, srcLabel, "Voice", "Missed", 0L);
                FeedbackManager.get(this).announceMissedCall(srcLabel, caller);
            }
            CallStateHub h = CallStateHub.get();
            if (sbn.getKey() != null && sbn.getKey().equals(h.voipCallWaitingNotifKey)) {
                h.voipCallWaiting = false;
                h.voipCallWaitingNotifKey = null;
                h.voipCwAnswerIntent = null;
                h.voipCwDeclineIntent = null;
                h.notifyStateChanged(this);
            } else if (sbn.getKey() != null && sbn.getKey().equals(h.activeVoipNotifKey)) {
                h.clearVoipState(this);
            } else if (pkg.equals(h.activeVoipPkg) && (h.voipOngoing || h.voipRinging)) {
                reconcileActiveNotifications();
            }
            return;
        }

        boolean isOngoingFlag = (n.flags & Notification.FLAG_ONGOING_EVENT) != 0;
        boolean isCallCategory = Notification.CATEGORY_CALL.equals(n.category);

        if (VOIP_PACKAGES.containsKey(pkg)) {
            if (new Prefs(this).isVoipPackageEnabled(pkg)) {
                handleVoipNotification(sbn, pkg, n, extras, title, text, combined, isOngoingFlag, isCallCategory);
            }
        } else if (isDialerPackage(this, pkg)) {
            handleSimNotification(sbn, n, extras, title, text, subText, combined, isOngoingFlag, isCallCategory);
        }
    }

    private void handleVoipNotification(StatusBarNotification sbn, String pkg, Notification n,
                                        Bundle extras, String title, String text, String combined,
                                        boolean isOngoingFlag, boolean isCallCategory) {
        Notification.Action[] actions = n.actions;
        boolean hasAnswer = false, hasDecline = false, hasEnd = false, hasMute = false, hasSpeaker = false;
        PendingIntent foundAnswer = null, foundDecline = null, foundEnd = null, foundMute = null, foundSpeaker = null;
        CallStateHub hub = CallStateHub.get();

        // Android 12+ Notification.CallStyle direct PendingIntents & caller Person
        String callPersonName = "";
        if (Build.VERSION.SDK_INT >= 31 && extras != null) {
            PendingIntent csAns = getParcelableSafe(extras, Notification.EXTRA_ANSWER_INTENT, PendingIntent.class);
            PendingIntent csDec = getParcelableSafe(extras, Notification.EXTRA_DECLINE_INTENT, PendingIntent.class);
            PendingIntent csHang = getParcelableSafe(extras, Notification.EXTRA_HANG_UP_INTENT, PendingIntent.class);
            Person csPerson = getParcelableSafe(extras, Notification.EXTRA_CALL_PERSON, Person.class);
            if (csAns != null) { hasAnswer = true; foundAnswer = csAns; }
            if (csDec != null) { hasDecline = true; foundDecline = csDec; }
            if (csHang != null) { hasEnd = true; foundEnd = csHang; }
            if (csPerson != null && csPerson.getName() != null) {
                callPersonName = csPerson.getName().toString().trim();
            }
        }

        if (actions != null) {
            for (Notification.Action a : actions) {
                if (a == null || a.title == null) continue;
                String t = a.title.toString().toLowerCase(Locale.ROOT).trim();
                if (containsAny(t, "answer", "accept", "sagutin", "tanggapin", "switch")) {
                    hasAnswer = true;
                    if (foundAnswer == null) foundAnswer = a.actionIntent;
                } else if (containsAny(t, "decline", "reject", "dismiss", "tanggihan")) {
                    hasDecline = true;
                    if (foundDecline == null) foundDecline = a.actionIntent;
                } else if (containsAny(t, "hang up", "end call", "disconnect", "leave", "tapusin", "ibaba")) {
                    hasEnd = true;
                    if (foundEnd == null) foundEnd = a.actionIntent;
                } else if (containsAny(t, "mute", "unmute", "i-mute", "mic", "mikropono")) {
                    hasMute = true;
                    foundMute = a.actionIntent;
                } else if (containsAny(t, "speaker", "loudspeaker", "ispiker")) {
                    hasSpeaker = true;
                    foundSpeaker = a.actionIntent;
                }
            }
        }

        boolean hasCallActions = hasAnswer || hasDecline || hasEnd || hasMute || hasSpeaker;
        boolean hasCallText = containsAny(combined, "incoming call", "incoming voice", "incoming video",
                "ongoing call", "voice call", "audio call", "video call", "ringing", "is calling",
                "papasok na tawag", "kasalukuyang tawag", "tap to return to call");

        // Strict filter: never treat non-call ongoing notifications (backups, downloads, chat heads) as calls
        if ((!hasCallActions && !isCallCategory && !hasCallText)
                || (!isOngoingFlag && !hasCallActions && !isCallCategory)) {
            if (sbn.getKey() != null && sbn.getKey().equals(hub.activeVoipNotifKey) && (hub.voipOngoing || hub.voipRinging)) {
                hub.clearVoipState(this);
            }
            return;
        }

        String appName = VOIP_PACKAGES.get(pkg);
        String notifKey = sbn.getKey();

        boolean looksRinging = hasAnswer || containsAny(combined, "incoming", "ringing", "is calling", "tumatawag", "papasok na tawag", "call waiting");
        boolean looksOngoing = !looksRinging && (hasEnd || hasMute || hasSpeaker
                || (isOngoingFlag && (isCallCategory || hasCallText))
                || containsAny(combined, "ongoing", "voice call", "audio call", "video call", "tap to return"));

        String convTitle = (extras != null && extras.getCharSequence(Notification.EXTRA_CONVERSATION_TITLE) != null)
                ? extras.getCharSequence(Notification.EXTRA_CONVERSATION_TITLE).toString().trim() : "";
        String rawBestCaller = !callPersonName.isEmpty() ? callPersonName : title;
        boolean hasGroupKeyword = containsAny(combined,
                "group call", "group audio", "group voice", "group video",
                "started a call", "started a group", "video chat", "voice chat", "nag-group call");
        boolean convDiffersFromCaller = !convTitle.isEmpty()
                && !convTitle.equalsIgnoreCase(rawBestCaller == null ? "" : rawBestCaller.trim())
                && !isGenericGroupLabel(convTitle, appName);
        boolean isVideoCall = containsAny(combined, "video call", "video chat", "incoming video", "group video");
        boolean isGroupCall = hasGroupKeyword || convDiffersFromCaller;
        String groupName = isGroupCall ? extractGroupName(convTitle, title, text, rawBestCaller, appName) : "";
        String bestCaller = isGroupCall ? extractGroupCaller(rawBestCaller, text, groupName) : rawBestCaller;

        if (looksRinging) {
            boolean wasAlreadyOngoing = hub.simOngoing || hub.voipOngoing;
            if (wasAlreadyOngoing) {
                boolean wasCw = hub.voipCallWaiting;
                hub.voipCallWaiting = true;
                hub.voipCallWaitingNotifKey = notifKey;
                if (foundAnswer != null) hub.voipCwAnswerIntent = foundAnswer;
                if (foundDecline != null) hub.voipCwDeclineIntent = foundDecline;
                else if (foundEnd != null) hub.voipCwDeclineIntent = foundEnd;
                if (hub.activeVoipApp == null || hub.activeVoipApp.isEmpty()) {
                    hub.activeVoipApp = appName != null ? appName : "VoIP";
                    hub.activeVoipPkg = pkg;
                }
                if (!wasCw) {
                    String srcLabel = appName != null ? appName : "VoIP";
                    String cwLabel = (isGroupCall && !groupName.isEmpty()) ? groupName : bestCaller;
                    FeedbackManager.get(this).announceCallWaiting(srcLabel, cwLabel);
                }
            } else {
                hub.activeVoipApp = appName != null ? appName : "VoIP";
                hub.activeVoipPkg = pkg;
                hub.voipIsVideoCall = isVideoCall;
                hub.voipIsGroupCall = isGroupCall;
                hub.voipGroupName = groupName;
                hub.activeVoipNotifKey = notifKey;
                if (foundAnswer != null) hub.voipAnswerIntent = foundAnswer;
                if (foundDecline != null) hub.voipDeclineIntent = foundDecline;
                else if (foundEnd != null) hub.voipDeclineIntent = foundEnd;
                if (foundMute != null) hub.voipMuteIntent = foundMute;
                if (foundSpeaker != null) hub.voipSpeakerIntent = foundSpeaker;
                boolean wasRinging = hub.voipRinging;
                hub.voipRinging = true;
                hub.voipOngoing = false;
                if (!wasRinging) {
                    hub.ringStartMs = System.currentTimeMillis();
                    hub.activeCallerName = bestCaller;
                    Prefs p = new Prefs(this);
                    FeedbackManager fm = FeedbackManager.get(this);
                    if (!p.isVolcallPaused() && fm.isAutoDeclineCaller(bestCaller, groupName)) {
                        VolCallAccessibilityService.triggerAutoDeclineVoip();
                    } else if (!p.isVolcallPaused() && isGroupCall && p.isSilenceGroupCallsEnabled()) {
                        VolCallAccessibilityService.triggerSilenceRinger();
                    } else {
                        fm.startCallerAnnouncement(hub.activeVoipApp, bestCaller, isVideoCall, isGroupCall, groupName);
                    }
                }
            }
            hub.notifyStateChanged(this);
        } else if (looksOngoing) {
            hub.activeVoipApp = appName != null ? appName : "VoIP";
            hub.activeVoipPkg = pkg;
            hub.activeVoipNotifKey = notifKey;
            if (foundMute != null) hub.voipMuteIntent = foundMute;
            if (foundSpeaker != null) hub.voipSpeakerIntent = foundSpeaker;
            boolean wasRinging = hub.voipRinging;
            boolean wasOngoing = hub.voipOngoing;
            hub.voipRinging = false;
            // Only clear Call Waiting if this SAME notification key transitioned from Call Waiting -> Ongoing
            if (hub.voipCallWaiting && notifKey != null && notifKey.equals(hub.voipCallWaitingNotifKey)) {
                hub.voipCallWaiting = false;
                hub.voipCallWaitingNotifKey = null;
                hub.voipCwAnswerIntent = null;
                hub.voipCwDeclineIntent = null;
            }
            hub.voipOngoing = true;
            hub.voipAnswerIntent = null;
            hub.markOngoingStarted();
            if (!wasOngoing) {
                FeedbackManager.get(this).announceCallStateCue(true);
            }
            if (foundEnd != null) {
                hub.voipDeclineIntent = foundEnd;
            } else if (wasRinging) {
                // Clear stale ringing Decline intent so Power button clicks real End Call button
                hub.voipDeclineIntent = null;
            }
            if (!hub.simRinging && !hub.simCallWaiting && !hub.voipCallWaiting) {
                FeedbackManager.get(this).stopAnnouncement();
            }
            hub.notifyStateChanged(this);
        }
    }

    private void handleSimNotification(StatusBarNotification sbn, Notification n, Bundle extras,
                                       String title, String text, String subText, String combined,
                                       boolean isOngoingFlag, boolean isCallCategory) {
        if (!isOngoingFlag && !isCallCategory) return;
        CallStateHub hub = CallStateHub.get();

        // Detect exact SIM 1 / SIM 2 from Dialer notification metadata
        String simMeta = (subText + " " + text).toLowerCase(Locale.ROOT);
        if (simMeta.contains("sim 2") || simMeta.contains("sim2")) {
            hub.activeSimLabel = "SIM 2";
        } else if (simMeta.contains("sim 1") || simMeta.contains("sim1")) {
            hub.activeSimLabel = "SIM 1";
        }

        // Android 12+ Notification.CallStyle direct PendingIntents & caller Person
        boolean matched = false;
        boolean hasAnswerAction = false;
        String callPersonName = "";
        if (Build.VERSION.SDK_INT >= 31 && extras != null) {
            PendingIntent csAns = getParcelableSafe(extras, Notification.EXTRA_ANSWER_INTENT, PendingIntent.class);
            PendingIntent csDec = getParcelableSafe(extras, Notification.EXTRA_DECLINE_INTENT, PendingIntent.class);
            Person csPerson = getParcelableSafe(extras, Notification.EXTRA_CALL_PERSON, Person.class);
            if (csAns != null) { hub.simAnswerIntent = csAns; hasAnswerAction = true; matched = true; }
            if (csDec != null) { hub.simDeclineIntent = csDec; matched = true; }
            if (csPerson != null && csPerson.getName() != null) {
                callPersonName = csPerson.getName().toString().trim();
            }
        }

        // Capture caller name on Android 12+ where TelephonyCallback omits incomingNumber
        String bestCaller = !callPersonName.isEmpty() ? callPersonName : title;
        if ((hub.simRinging || hub.simCallWaiting) && !bestCaller.isEmpty()) {
            String clean = FeedbackManager.sanitizeCallerForSpeech(bestCaller);
            if (!clean.isEmpty() && (hub.activeCallerName == null || hub.activeCallerName.isEmpty())) {
                hub.activeCallerName = bestCaller;
                FeedbackManager.get(this).startCallerAnnouncement(hub.activeSimLabel, bestCaller);
                hub.notifyStateChanged(this);
            }
        }

        Notification.Action[] actions = n.actions;
        if (actions != null && actions.length > 0) {
            for (Notification.Action a : actions) {
                if (a == null || a.title == null) continue;
                String t = a.title.toString().toLowerCase(Locale.ROOT).trim();
                if (containsAny(t, "answer", "accept", "sagutin", "hold & accept", "hold and accept", "hold & answer", "end & answer")) {
                    hub.simAnswerIntent = a.actionIntent;
                    hasAnswerAction = true;
                    matched = true;
                } else if (containsAny(t, "decline", "reject", "dismiss", "tanggihan")) {
                    hub.simDeclineIntent = a.actionIntent;
                    matched = true;
                } else if (containsAny(t, "mute", "unmute", "i-mute", "mic", "mikropono")) {
                    hub.simMuteIntent = a.actionIntent;
                    matched = true;
                } else if (containsAny(t, "speaker", "loudspeaker", "ispiker")) {
                    hub.simSpeakerIntent = a.actionIntent;
                    matched = true;
                }
            }
        }
        if (matched) {
            hub.activeSimNotifKey = sbn.getKey();
        }

        // Detect SIM Call Waiting on Android 12-14 where TelephonyCallback stays OFFHOOK
        boolean looksIncomingSim = hasAnswerAction
                || containsAny(combined, "incoming", "call waiting", "papasok na tawag");
        if ((hub.simOngoing || hub.voipOngoing) && looksIncomingSim) {
            if (!hub.simCallWaiting) {
                hub.simCallWaiting = true;
                String cwCaller = !bestCaller.isEmpty() ? bestCaller : hub.activeCallerName;
                FeedbackManager.get(this).announceCallWaiting(hub.activeSimLabel, cwCaller);
                hub.notifyStateChanged(this);
            }
        } else if (hub.simCallWaiting && !looksIncomingSim) {
            hub.simCallWaiting = false;
            hub.simAnswerIntent = null;
            hub.notifyStateChanged(this);
        }
    }

    @Override
    public void onNotificationRemoved(StatusBarNotification sbn) {
        if (sbn == null || sbn.getKey() == null) return;
        CallStateHub hub = CallStateHub.get();
        if (sbn.getKey().equals(hub.voipCallWaitingNotifKey)) {
            hub.voipCallWaiting = false;
            hub.voipCallWaitingNotifKey = null;
            hub.voipCwAnswerIntent = null;
            hub.voipCwDeclineIntent = null;
            if (!hub.simRinging && !hub.simCallWaiting && !hub.voipRinging) {
                FeedbackManager.get(this).stopAnnouncement();
            }
            hub.notifyStateChanged(this);
            return;
        }
        if (sbn.getKey().equals(hub.activeVoipNotifKey)) {
            boolean wasOngoing = hub.voipOngoing;
            String endedName = (hub.voipIsGroupCall && hub.voipGroupName != null && !hub.voipGroupName.isEmpty())
                    ? hub.voipGroupName : hub.activeCallerName;
            String endedApp = hub.activeVoipApp;
            String endedType = hub.voipIsGroupCall ? (hub.voipIsVideoCall ? "Group Video" : "Group")
                    : (hub.voipIsVideoCall ? "Video" : "Voice");
            hub.clearVoipState(this);
            if (wasOngoing) {
                long dur = hub.consumeOngoingDurationMs();
                Prefs p = new Prefs(this);
                p.addRecentCall(endedName, endedApp, endedType, "Answered", dur / 1000L);
                if (p.isCallDurationSummaryEnabled() && dur >= 1000L) {
                    FeedbackManager.get(this).announceCallDurationSummary(dur);
                } else {
                    FeedbackManager.get(this).announceCallStateCue(false);
                }
            }
        } else if (sbn.getKey().equals(hub.activeSimNotifKey)) {
            hub.activeSimNotifKey = null;
            hub.simAnswerIntent = null;
            hub.simDeclineIntent = null;
            hub.simMuteIntent = null;
            hub.simSpeakerIntent = null;
            if (hub.simCallWaiting) {
                hub.simCallWaiting = false;
                hub.notifyStateChanged(this);
            }
        }
    }

    @SuppressWarnings("deprecation")
    private static <T> T getParcelableSafe(Bundle extras, String key, Class<T> clazz) {
        if (extras == null) return null;
        try {
            if (Build.VERSION.SDK_INT >= 33) {
                return extras.getParcelable(key, clazz);
            }
            Object o = extras.getParcelable(key);
            return clazz.isInstance(o) ? clazz.cast(o) : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static String charSeq(CharSequence cs) {
        return cs == null ? "" : cs.toString().trim();
    }

    private static String extractGroupName(String convTitle, String title, String text, String caller, String appName) {
        if (convTitle != null && !convTitle.trim().isEmpty() && !isGenericGroupLabel(convTitle, appName)) {
            return convTitle.trim();
        }
        String[] sources = { title, text };
        for (String src : sources) {
            if (src == null) continue;
            String s = src.trim();
            if (s.isEmpty()) continue;
            String low = s.toLowerCase(Locale.ROOT);
            int inIdx = low.indexOf(" started a call in ");
            if (inIdx > 0) {
                String g = s.substring(inIdx + " started a call in ".length()).trim();
                if (!g.isEmpty() && !isGenericGroupLabel(g, appName)) return g;
            }
            int inIdx2 = low.indexOf(" in ");
            if (inIdx2 > 0 && (low.contains("call") || low.contains("chat"))) {
                String g = s.substring(inIdx2 + 4).trim();
                if (!g.isEmpty() && !isGenericGroupLabel(g, appName)) return g;
            }
            int lp = s.lastIndexOf('(');
            int rp = s.lastIndexOf(')');
            if (lp > 0 && rp > lp + 1) {
                String g = s.substring(lp + 1, rp).trim();
                if (!g.isEmpty() && !isGenericGroupLabel(g, appName)) return g;
            }
            int colon = s.indexOf(": ");
            if (colon > 1 && colon < 48) {
                String g = s.substring(0, colon).trim();
                if (!g.isEmpty() && !isGenericGroupLabel(g, appName)) return g;
            }
        }
        if (title != null && !title.trim().isEmpty() && !isGenericGroupLabel(title, appName)) {
            return title.trim();
        }
        return "";
    }

    private static String extractGroupCaller(String rawCaller, String text, String groupName) {
        String s = rawCaller == null ? "" : rawCaller.trim();
        if (!s.isEmpty()) {
            String low = s.toLowerCase(Locale.ROOT);
            int startedIdx = low.indexOf(" started a ");
            if (startedIdx > 0) return s.substring(0, startedIdx).trim();
            int lp = s.lastIndexOf(" (");
            if (lp > 0 && s.endsWith(")")) return s.substring(0, lp).trim();
            int colon = s.indexOf(": ");
            if (colon > 0 && groupName != null && s.substring(0, colon).trim().equalsIgnoreCase(groupName.trim())) {
                return s.substring(colon + 2).trim();
            }
            if (groupName != null && !groupName.isEmpty() && s.equalsIgnoreCase(groupName.trim())) {
                // Check text for "<Caller> is calling" or "<Caller> started a call"
                if (text != null) {
                    String t = text.trim();
                    String tl = t.toLowerCase(Locale.ROOT);
                    int isCalling = tl.indexOf(" is calling");
                    if (isCalling > 0) return t.substring(0, isCalling).trim();
                    int started2 = tl.indexOf(" started a ");
                    if (started2 > 0) return t.substring(0, started2).trim();
                }
            }
        }
        return s;
    }

    private static boolean isGenericGroupLabel(String s, String appName) {
        if (s == null) return true;
        String low = s.trim().toLowerCase(Locale.ROOT);
        if (low.isEmpty()) return true;
        if (appName != null && low.equals(appName.trim().toLowerCase(Locale.ROOT))) return true;
        return low.equals("group call") || low.equals("incoming call") || low.equals("incoming group call")
                || low.equals("group voice call") || low.equals("group video call")
                || low.equals("video call") || low.equals("voice call") || low.equals("audio call")
                || low.equals("ongoing call") || low.equals("video chat") || low.equals("voice chat");
    }

    private static boolean containsAny(String haystack, String... needles) {
        for (String n : needles) {
            if (haystack.contains(n)) return true;
        }
        return false;
    }
}
''')

# 9. Java Source: VolCallAccessibilityService.java
write_file(f"{PKG_PATH}/VolCallAccessibilityService.java", r'''
package com.reybuenaventura.volcall;

import android.Manifest;
import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.GestureDescription;
import android.app.ActivityOptions;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Path;
import android.graphics.Rect;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.ContactsContract;
import android.telecom.TelecomManager;
import android.telephony.PhoneStateListener;
import android.telephony.SubscriptionInfo;
import android.telephony.SubscriptionManager;
import android.telephony.TelephonyCallback;
import android.telephony.TelephonyManager;
import android.util.DisplayMetrics;
import android.view.KeyEvent;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class VolCallAccessibilityService extends AccessibilityService implements SensorEventListener {
    private static volatile VolCallAccessibilityService runningInstance = null;

    private Prefs prefs;
    private CallStateHub hub;
    private FeedbackManager feedback;
    private AudioManager audioManager;
    private SensorManager sensorManager;
    private Sensor proxSensor;
    private Sensor accelSensor;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean telephonyRegistered = false;
    private boolean sensorsRegistered = false;
    private boolean nearEar = false;
    private long nearEarSinceMs = 0L;
    private boolean tiltValidForEar = false;
    private boolean raiseTriggeredForCurrentRing = false;
    private long lastLiveTestEarMs = 0L;
    private long lastPowerHandledMs = 0L;

    private static final long DOUBLE_TAP_WINDOW_MS = 400L;
    private static final long HOLD_DELAY_MS = 380L;
    private boolean speakerOverrideApplied = false;
    private boolean micOverrideApplied = false;
    private boolean voipUiMuted = false;
    private boolean wasOngoingForAutoSpeaker = false;
    private Runnable pendingAutoSpeakerRunnable = null;
    private Runnable pendingAutoMuteRunnable = null;
    private Runnable callTimeReminderRunnable = null;
    private int callTimeReminderStep = 0;
    private Runnable voipWatchdogRunnable = null;
    private boolean ringerMutedByVolCall = false;
    private static final long HOLD_REPEAT_MS = 160L;
    private static final long LIVE_TEST_TIMEOUT_MS = 60000L;

    private boolean volUpDown = false;
    private boolean volDownDown = false;
    private boolean comboFired = false;

    private long lastVolUpDownMs = 0L;
    private long lastVolDownDownMs = 0L;
    private Runnable pendingVolUpSingle = null;
    private Runnable pendingVolDownSingle = null;
    private Runnable volUpHoldLoop = null;
    private Runnable volDownHoldLoop = null;
    private boolean volUpHeld = false;
    private boolean volDownHeld = false;

    private Runnable liveTestAutoOffRunnable = null;
    private long liveTestLastVolUpMs = 0L;
    private long liveTestLastVolDownMs = 0L;
    private Runnable autoSpeakerRunnable = null;
    private Runnable autoAnswerRunnable = null;
    private long autoAnswerScheduledRingMs = 0L;

    private MediaSession headsetMediaSession = null;
    private long lastHeadsetClickMs = 0L;
    private long lastHeadsetRawEventMs = 0L;
    private Runnable pendingHeadsetSingle = null;
    private static final long HEADSET_DOUBLE_WINDOW_MS = 420L;

    private Object telephonyCallbackObj = null;
    @SuppressWarnings("deprecation")
    private PhoneStateListener legacyPhoneListener = null;
    private BroadcastReceiver screenReceiver = null;

    private static final Set<String> DIALER_PACKAGES = new HashSet<>(Arrays.asList(
            "com.samsung.android.incallui",
            "com.google.android.dialer",
            "com.android.incallui",
            "com.android.telecom",
            "com.android.phone",
            "com.oplus.dialer",
            "com.coloros.phonemanager"
    ));

    private static final String[] CALL_WAITING_ANSWER_TEXTS = {
            "end & accept", "end and accept", "hold & accept", "hold and accept",
            "hold & answer", "hold and answer", "end & answer", "end and answer",
            "tapusin at tanggapin", "i-hold at tanggapin", "accept", "answer", "sagutin", "tanggapin"
    };
    private static final String[] ANSWER_TEXTS = {
            "end & accept", "end and accept", "hold & accept", "hold and accept",
            "hold & answer", "hold and answer", "end & answer", "end and answer",
            "answer", "accept", "sagutin", "tanggapin"
    };
    private static final String[] DECLINE_TEXTS = {
            "decline", "reject", "dismiss", "ignore", "tanggihan"
    };
    private static final String[] END_TEXTS = {
            "end call", "end voice call", "end video call", "hang up", "disconnect",
            "leave call", "leave", "end", "tapusin ang tawag", "tapusin", "ibaba ang tawag"
    };
    private static final String[] MUTE_TEXTS = {
            "unmute microphone", "mute microphone", "unmute mic", "mute mic",
            "turn off microphone", "turn on microphone", "turn off mic", "turn on mic",
            "mic off", "mic on", "unmute", "mute", "microphone", "i-unmute", "i-mute", "mikropono"
    };
    private static final String[] SPEAKER_TEXTS = {
            "speaker", "loudspeaker", "ispiker"
    };
    private static final String[] AUDIO_ROUTE_TEXTS = {
            "audio", "sound", "tunog"
    };

    public static boolean isRunning() {
        return runningInstance != null;
    }

    public static void ensureTelephonyRegistered() {
        VolCallAccessibilityService inst = runningInstance;
        if (inst != null) {
            inst.registerTelephonyWatcher();
        }
    }

    public static void triggerAutoDeclineVoip() {
        VolCallAccessibilityService inst = runningInstance;
        if (inst != null) {
            inst.handler.post(() -> {
                if (inst.hub != null && inst.hub.voipRinging) {
                    inst.endOrDeclineVoipCall(true);
                }
            });
        }
    }

    public static void triggerSilenceRinger() {
        VolCallAccessibilityService inst = runningInstance;
        if (inst != null) {
            inst.handler.post(inst::silenceRinger);
        }
    }

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        runningInstance = this;
        prefs = new Prefs(this);
        hub = CallStateHub.get();
        feedback = FeedbackManager.get(this);
        audioManager = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        sensorManager = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
        if (sensorManager != null) {
            proxSensor = sensorManager.getDefaultSensor(Sensor.TYPE_PROXIMITY);
            accelSensor = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        }

        hub.setStateChangeListener(this::syncSensorsAndTimers);
        registerTelephonyWatcher();
        registerScreenReceiver();
        syncSensorsAndTimers();
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (runningInstance == this) runningInstance = null;
        if (hub != null) hub.setStateChangeListener(null);
        unregisterSensors();
        unregisterTelephonyWatcher();
        releaseHeadsetMediaSession();
        if (speakerOverrideApplied) {
            cleanupSpeakerAfterCall();
        }
        if (micOverrideApplied) {
            micOverrideApplied = false;
            try {
                if (audioManager != null) audioManager.setMicrophoneMute(false);
            } catch (Throwable ignored) {}
        }
        if (ringerMutedByVolCall) {
            restoreRingerIfMuted();
        }
        if (screenReceiver != null) {
            try { unregisterReceiver(screenReceiver); } catch (Throwable ignored) {}
            screenReceiver = null;
        }
        if (pendingAutoSpeakerRunnable != null) {
            handler.removeCallbacks(pendingAutoSpeakerRunnable);
            pendingAutoSpeakerRunnable = null;
        }
        if (pendingAutoMuteRunnable != null) {
            handler.removeCallbacks(pendingAutoMuteRunnable);
            pendingAutoMuteRunnable = null;
        }
        if (callTimeReminderRunnable != null) {
            handler.removeCallbacks(callTimeReminderRunnable);
            callTimeReminderRunnable = null;
        }
        if (voipWatchdogRunnable != null) {
            handler.removeCallbacks(voipWatchdogRunnable);
            voipWatchdogRunnable = null;
        }
        handler.removeCallbacksAndMessages(null);
    }

    private void registerScreenReceiver() {
        screenReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                if (intent == null || intent.getAction() == null) return;
                String act = intent.getAction();
                if (Intent.ACTION_SCREEN_OFF.equals(act)) {
                    if (hub.liveTestMode) {
                        hub.setLiveTestMode(VolCallAccessibilityService.this, false);
                    }
                    handlePowerButtonSignal(false);
                } else if (Intent.ACTION_SCREEN_ON.equals(act)) {
                    VolCallNotificationListener.reconcileActiveNotifications();
                    if (hub.ringStartMs > 0L && System.currentTimeMillis() - hub.ringStartMs > 1800L) {
                        handlePowerButtonSignal(true);
                    }
                }
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_SCREEN_OFF);
        f.addAction(Intent.ACTION_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(screenReceiver, f, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(screenReceiver, f);
        }
    }

    private synchronized void registerTelephonyWatcher() {
        if (telephonyRegistered) return;
        try {
            TelephonyManager tm = (TelephonyManager) getSystemService(Context.TELEPHONY_SERVICE);
            if (tm == null) return;
            if (checkSelfPermission(Manifest.permission.READ_PHONE_STATE) != PackageManager.PERMISSION_GRANTED) return;

            if (Build.VERSION.SDK_INT >= 31) {
                TelephonyCallback cb = new CallStateCb();
                telephonyCallbackObj = cb;
                tm.registerTelephonyCallback(getMainExecutor(), cb);
            } else {
                registerLegacyPhoneListener(tm);
            }
            telephonyRegistered = true;
        } catch (Throwable ignored) {}
    }

    @SuppressWarnings("deprecation")
    private void registerLegacyPhoneListener(TelephonyManager tm) {
        legacyPhoneListener = new PhoneStateListener() {
            @Override
            public void onCallStateChanged(int state, String incomingNumber) {
                onSimCallStateChanged(state, incomingNumber);
            }
        };
        tm.listen(legacyPhoneListener, PhoneStateListener.LISTEN_CALL_STATE);
    }

    private class CallStateCb extends TelephonyCallback implements TelephonyCallback.CallStateListener {
        @Override
        public void onCallStateChanged(int state) {
            onSimCallStateChanged(state, null);
        }
    }

    private synchronized void unregisterTelephonyWatcher() {
        if (!telephonyRegistered) return;
        try {
            TelephonyManager tm = (TelephonyManager) getSystemService(Context.TELEPHONY_SERVICE);
            if (tm == null) return;
            if (Build.VERSION.SDK_INT >= 31 && telephonyCallbackObj instanceof TelephonyCallback) {
                tm.unregisterTelephonyCallback((TelephonyCallback) telephonyCallbackObj);
            } else if (legacyPhoneListener != null) {
                unregisterLegacy(tm);
            }
        } catch (Throwable ignored) {}
        telephonyRegistered = false;
    }

    @SuppressWarnings("deprecation")
    private void unregisterLegacy(TelephonyManager tm) {
        tm.listen(legacyPhoneListener, PhoneStateListener.LISTEN_NONE);
    }

    private void onSimCallStateChanged(int state, String incomingNumber) {
        if (state == TelephonyManager.CALL_STATE_RINGING) {
            boolean alreadyOngoing = hub.simOngoing || hub.voipOngoing;
            hub.activeSimLabel = resolveSimLabel();
            String caller = resolveContactName(incomingNumber);
            hub.activeCallerName = caller;
            if (alreadyOngoing) {
                boolean wasCw = hub.simCallWaiting;
                hub.simCallWaiting = true;
                if (!wasCw) {
                    FeedbackManager.get(this).announceCallWaiting(hub.activeSimLabel, caller);
                }
            } else {
                hub.simRinging = true;
                hub.simOngoing = false;
                hub.ringStartMs = System.currentTimeMillis();
                raiseTriggeredForCurrentRing = false;
                // On Android 12+, caller may arrive via Dialer notification ~150ms later
                if (!caller.isEmpty()) {
                    feedback.startCallerAnnouncement(hub.activeSimLabel, caller);
                } else {
                    handler.postDelayed(() -> {
                        if (hub.simRinging && (hub.activeCallerName == null || hub.activeCallerName.isEmpty())) {
                            feedback.startCallerAnnouncement(hub.activeSimLabel, "");
                        }
                    }, 350L);
                }
            }
            hub.notifyStateChanged(this);
        } else if (state == TelephonyManager.CALL_STATE_OFFHOOK) {
            boolean wasOngoing = hub.simOngoing;
            hub.simRinging = false;
            hub.simCallWaiting = false;
            hub.simOngoing = true;
            hub.markOngoingStarted();
            raiseTriggeredForCurrentRing = false;
            if (!hub.voipRinging && !hub.voipCallWaiting) {
                feedback.stopAnnouncement();
            }
            if (!wasOngoing) {
                feedback.announceCallStateCue(true);
            }
            hub.notifyStateChanged(this);
        } else if (state == TelephonyManager.CALL_STATE_IDLE) {
            boolean wasOngoing = hub.simOngoing;
            raiseTriggeredForCurrentRing = false;
            String simCaller = hub.activeCallerName;
            String simLabel = hub.activeSimLabel;
            hub.clearSimState(this);
            if (wasOngoing) {
                long dur = hub.consumeOngoingDurationMs();
                prefs.addRecentCall(simCaller, simLabel, "Voice", "Answered", dur / 1000L);
                if (prefs.isCallDurationSummaryEnabled() && dur >= 1000L) {
                    feedback.announceCallDurationSummary(dur);
                } else {
                    feedback.announceCallStateCue(false);
                }
            }
        }
    }

    private String resolveSimLabel() {
        try {
            if (checkSelfPermission(Manifest.permission.READ_PHONE_STATE) != PackageManager.PERMISSION_GRANTED) {
                return "SIM";
            }
            SubscriptionManager sm = (SubscriptionManager) getSystemService(Context.TELEPHONY_SUBSCRIPTION_SERVICE);
            if (sm == null) return "SIM";
            List<SubscriptionInfo> list = sm.getActiveSubscriptionInfoList();
            if (list == null || list.size() <= 1) return "SIM 1";
            int defVoice = SubscriptionManager.getDefaultVoiceSubscriptionId();
            for (SubscriptionInfo info : list) {
                if (info.getSubscriptionId() == defVoice) {
                    return "SIM " + (info.getSimSlotIndex() + 1);
                }
            }
            return "SIM 1";
        } catch (Throwable ignored) {
            return "SIM";
        }
    }

    private String resolveContactName(String number) {
        if (number == null || number.trim().isEmpty()) return "";
        try {
            if (checkSelfPermission(Manifest.permission.READ_CONTACTS) == PackageManager.PERMISSION_GRANTED) {
                Uri uri = Uri.withAppendedPath(ContactsContract.PhoneLookup.CONTENT_FILTER_URI, Uri.encode(number));
                try (Cursor c = getContentResolver().query(uri, new String[]{ContactsContract.PhoneLookup.DISPLAY_NAME}, null, null, null)) {
                    if (c != null && c.moveToFirst()) {
                        String name = c.getString(0);
                        if (name != null && !name.trim().isEmpty()) return name.trim();
                    }
                }
            }
        } catch (Throwable ignored) {}
        return number;
    }

    // ==================== On-Demand Sensors & Live Test Timer ====================

    private void syncSensorsAndTimers() {
        boolean needSensors = (hub.simRinging && prefs.isRaiseToEarEnabled())
                || (hub.voipOngoing && prefs.isPowerVoipEndEnabled())
                || (hub.isAnyOngoing() && (prefs.isAutoSpeakerEnabled() || prefs.isAutoSpeakerOnAnswerEnabled()))
                || hub.liveTestMode;
        if (needSensors && !sensorsRegistered) {
            registerSensors();
        } else if (!needSensors && sensorsRegistered) {
            unregisterSensors();
        }

        syncHeadsetMediaSession();

        // Smart Auto-Speaker on Answer (skips when wired/Bluetooth headset is connected)
        boolean nowOngoing = hub.isAnyOngoing();
        if (nowOngoing && !wasOngoingForAutoSpeaker) {
            wasOngoingForAutoSpeaker = true;
            hub.markOngoingStarted();
            if (prefs.isAutoSpeakerOnAnswerEnabled() && !prefs.isVolcallPaused()
                    && !FeedbackManager.isHeadsetConnected(this)) {
                if (pendingAutoSpeakerRunnable != null) handler.removeCallbacks(pendingAutoSpeakerRunnable);
                pendingAutoSpeakerRunnable = () -> {
                    if (isActuallyInLiveCall() && prefs.isAutoSpeakerOnAnswerEnabled()
                            && !nearEar
                            && !FeedbackManager.isHeadsetConnected(VolCallAccessibilityService.this)
                            && !isSpeakerCurrentlyOn()) {
                        toggleSpeakerForActiveCall();
                    }
                };
                handler.postDelayed(pendingAutoSpeakerRunnable, 550L);
            }
            if (hub.voipOngoing && !hub.simOngoing && prefs.isAutoMuteOnAnswerEnabled() && !prefs.isVolcallPaused()) {
                if (pendingAutoMuteRunnable != null) handler.removeCallbacks(pendingAutoMuteRunnable);
                pendingAutoMuteRunnable = () -> {
                    if (isActuallyInLiveCall() && hub.voipOngoing && !hub.simOngoing
                            && prefs.isAutoMuteOnAnswerEnabled()
                            && (audioManager == null || !audioManager.isMicrophoneMute())) {
                        toggleMuteForActiveCall();
                    }
                };
                handler.postDelayed(pendingAutoMuteRunnable, 700L);
            }
            int remIntervalMin = prefs.getCallTimeReminderMin();
            if (callTimeReminderRunnable != null) {
                handler.removeCallbacks(callTimeReminderRunnable);
                callTimeReminderRunnable = null;
            }
            if (remIntervalMin > 0 && !prefs.isVolcallPaused()) {
                callTimeReminderStep = 0;
                final int intervalMin = remIntervalMin;
                callTimeReminderRunnable = new Runnable() {
                    @Override
                    public void run() {
                        if (!isActuallyInLiveCall() || prefs.getCallTimeReminderMin() <= 0) {
                            callTimeReminderRunnable = null;
                            callTimeReminderStep = 0;
                            return;
                        }
                        callTimeReminderStep += intervalMin;
                        if (feedback != null) feedback.announceCallElapsedMinutes(callTimeReminderStep);
                        handler.postDelayed(this, intervalMin * 60L * 1000L);
                    }
                };
                handler.postDelayed(callTimeReminderRunnable, intervalMin * 60L * 1000L);
            }
        } else if (!nowOngoing && wasOngoingForAutoSpeaker) {
            wasOngoingForAutoSpeaker = false;
            if (pendingAutoSpeakerRunnable != null) {
                handler.removeCallbacks(pendingAutoSpeakerRunnable);
                pendingAutoSpeakerRunnable = null;
            }
            if (pendingAutoMuteRunnable != null) {
                handler.removeCallbacks(pendingAutoMuteRunnable);
                pendingAutoMuteRunnable = null;
            }
            if (callTimeReminderRunnable != null) {
                handler.removeCallbacks(callTimeReminderRunnable);
                callTimeReminderRunnable = null;
                callTimeReminderStep = 0;
            }
        }

        // Lightweight 30s watchdog ONLY while VoIP call is marked ongoing (auto-clears stale/phantom calls)
        if (hub.voipOngoing) {
            if (voipWatchdogRunnable == null) {
                voipWatchdogRunnable = new Runnable() {
                    @Override
                    public void run() {
                        if (!hub.voipOngoing) {
                            voipWatchdogRunnable = null;
                            return;
                        }
                        if (isActuallyInLiveCall() && hub.voipOngoing) {
                            handler.postDelayed(this, 30000L);
                        } else {
                            voipWatchdogRunnable = null;
                        }
                    }
                };
                handler.postDelayed(voipWatchdogRunnable, 30000L);
            }
        } else if (voipWatchdogRunnable != null) {
            handler.removeCallbacks(voipWatchdogRunnable);
            voipWatchdogRunnable = null;
        }

        // Auto-Answer when Headset/Bluetooth is connected (VIP bypasses Quiet Hours)
        boolean vipBypassAa = feedback != null && feedback.isVipCaller(hub.activeCallerName);
        boolean blockGroupAa = hub.voipRinging && hub.voipIsGroupCall && prefs.isSilenceGroupCallsEnabled();
        if (hub.isAnyRinging() && !hub.isCallWaiting() && !blockGroupAa && prefs.isAutoAnswerHeadsetEnabled()
                && !prefs.isVolcallPaused() && (!prefs.isInQuietHoursNow() || vipBypassAa)
                && FeedbackManager.isHeadsetConnected(this)) {
            if (autoAnswerScheduledRingMs != hub.ringStartMs && hub.ringStartMs > 0L) {
                cancelAutoAnswer();
                autoAnswerScheduledRingMs = hub.ringStartMs;
                long delayMs = prefs.getAutoAnswerDelaySec() * 1000L;
                autoAnswerRunnable = () -> {
                    if (!hub.isAnyRinging() || hub.isCallWaiting()) return;
                    boolean vipNow = feedback != null && feedback.isVipCaller(hub.activeCallerName);
                    if (prefs.isVolcallPaused() || (prefs.isInQuietHoursNow() && !vipNow)) return;
                    if (!prefs.isAutoAnswerHeadsetEnabled() || !FeedbackManager.isHeadsetConnected(VolCallAccessibilityService.this)) return;
                    if (prefs.isAutoAnswerContactsOnly() && !isSavedContactCaller(hub.activeCallerName)) return;
                    if (hub.simRinging && !hub.simOngoing) {
                        answerSimCallWithFallback();
                    } else if (hub.voipRinging && !hub.voipOngoing) {
                        answerVoipCall();
                    }
                };
                handler.postDelayed(autoAnswerRunnable, delayMs);
            }
        } else {
            cancelAutoAnswer();
            if (!hub.isAnyRinging()) autoAnswerScheduledRingMs = 0L;
        }

        if (!hub.isAnyOngoing() && autoSpeakerRunnable != null) {
            handler.removeCallbacks(autoSpeakerRunnable);
            autoSpeakerRunnable = null;
        }

        if (!hub.isAnyRinging() && ringerMutedByVolCall) {
            restoreRingerIfMuted();
        }
        if (!hub.isAnyActive()) {
            volUpDown = false;
            volDownDown = false;
            comboFired = false;
            cancelPendingVolumeRunnables();
            if (speakerOverrideApplied) {
                cleanupSpeakerAfterCall();
            }
            voipUiMuted = false;
            if (micOverrideApplied) {
                micOverrideApplied = false;
                try {
                    if (audioManager != null) audioManager.setMicrophoneMute(false);
                } catch (Throwable ignored) {}
            }
        }

        if (hub.liveTestMode) {
            if (liveTestAutoOffRunnable == null) {
                liveTestAutoOffRunnable = () -> {
                    if (hub.liveTestMode) {
                        hub.setLiveTestMode(VolCallAccessibilityService.this, false);
                        feedback.speakAction("Live Test ended", "Natapos na ang pagsubok");
                    }
                };
                handler.postDelayed(liveTestAutoOffRunnable, LIVE_TEST_TIMEOUT_MS);
            }
        } else if (liveTestAutoOffRunnable != null) {
            handler.removeCallbacks(liveTestAutoOffRunnable);
            liveTestAutoOffRunnable = null;
        }
    }

    private void registerSensors() {
        if (sensorManager == null) return;
        nearEar = false;
        nearEarSinceMs = 0L;
        tiltValidForEar = (accelSensor == null);
        if (proxSensor != null) sensorManager.registerListener(this, proxSensor, SensorManager.SENSOR_DELAY_GAME);
        if (accelSensor != null) sensorManager.registerListener(this, accelSensor, SensorManager.SENSOR_DELAY_GAME);
        sensorsRegistered = true;
    }

    @SuppressWarnings("deprecation")
    private boolean isActuallyInLiveCall() {
        VolCallNotificationListener.reconcileActiveNotifications();
        if (hub.simOngoing) {
            try {
                if (checkSelfPermission(Manifest.permission.READ_PHONE_STATE) == PackageManager.PERMISSION_GRANTED) {
                    TelephonyManager tm = (TelephonyManager) getSystemService(Context.TELEPHONY_SERVICE);
                    if (tm != null && tm.getCallState() == TelephonyManager.CALL_STATE_IDLE) {
                        hub.clearSimState(this);
                    }
                }
            } catch (Throwable ignored) {}
        }
        if (hub.voipOngoing && !hub.simOngoing) {
            try {
                if (audioManager != null) {
                    int mode = audioManager.getMode();
                    // Any active VoIP call holds MODE_IN_COMMUNICATION or MODE_IN_CALL; MODE_NORMAL means no live call audio
                    if (mode == AudioManager.MODE_NORMAL && (System.currentTimeMillis() - hub.ongoingStartMs) > 6000L) {
                        hub.clearVoipState(this);
                    }
                }
            } catch (Throwable ignored) {}
        }
        return hub.isAnyOngoing();
    }

    private void cancelAutoAnswer() {
        if (autoAnswerRunnable != null) {
            handler.removeCallbacks(autoAnswerRunnable);
            autoAnswerRunnable = null;
        }
    }

    private boolean isSavedContactCaller(String raw) {
        if (raw == null) return false;
        String s = raw.trim();
        if (s.isEmpty()) return false;
        String stripped = s.replaceAll("[\\s\\-()\\.]", "");
        if (stripped.matches("^\\+?\\d{5,16}$")) return false;
        String low = s.toLowerCase(Locale.ROOT);
        return !low.equals("unknown") && !low.contains("private number") && !low.contains("hidden");
    }

    private void unregisterSensors() {
        if (sensorManager != null && sensorsRegistered) {
            try { sensorManager.unregisterListener(this); } catch (Throwable ignored) {}
        }
        if (autoSpeakerRunnable != null) {
            handler.removeCallbacks(autoSpeakerRunnable);
            autoSpeakerRunnable = null;
        }
        sensorsRegistered = false;
        nearEar = false;
        nearEarSinceMs = 0L;
        tiltValidForEar = false;
    }

    @Override
    public void onSensorChanged(SensorEvent event) {
        if (event == null || event.sensor == null) return;
        int type = event.sensor.getType();
        if (type == Sensor.TYPE_PROXIMITY) {
            float maxRange = event.sensor.getMaximumRange();
            boolean isNowNear = event.values[0] < Math.min(maxRange, 4.0f);
            if (isNowNear && !nearEar) {
                nearEar = true;
                nearEarSinceMs = System.currentTimeMillis();
                handler.postDelayed(this::checkRaiseToEarTrigger, 200L);
                scheduleAutoSpeakerUpdate(true);
            } else if (!isNowNear) {
                nearEar = false;
                nearEarSinceMs = 0L;
                scheduleAutoSpeakerUpdate(false);
            }
        } else if (type == Sensor.TYPE_ACCELEROMETER) {
            float x = event.values[0];
            float y = event.values[1];
            float z = event.values[2];
            tiltValidForEar = Math.hypot(x, y) > 4.0 && z > -7.5f;
            if (nearEar && tiltValidForEar && (System.currentTimeMillis() - nearEarSinceMs >= 180L)) {
                checkRaiseToEarTrigger();
            }
        }
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {}

    private void scheduleAutoSpeakerUpdate(final boolean isNear) {
        if (!hub.isAnyOngoing() || !prefs.isAutoSpeakerEnabled()) return;
        if (FeedbackManager.isHeadsetConnected(this)) return;
        if (autoSpeakerRunnable != null) {
            handler.removeCallbacks(autoSpeakerRunnable);
        }
        final boolean wantSpeaker = !isNear;
        autoSpeakerRunnable = () -> {
            if (!isActuallyInLiveCall() || !prefs.isAutoSpeakerEnabled()) return;
            if (FeedbackManager.isHeadsetConnected(VolCallAccessibilityService.this)) return;
            if (isSpeakerCurrentlyOn() != wantSpeaker) {
                applySpeakerRoute(wantSpeaker);
                handler.postDelayed(() -> {
                    if (!isActuallyInLiveCall() || !prefs.isAutoSpeakerEnabled()) return;
                    if (FeedbackManager.isHeadsetConnected(VolCallAccessibilityService.this)) return;
                    if (isSpeakerCurrentlyOn() != wantSpeaker) {
                        boolean isVoip = hub.voipOngoing && !hub.simOngoing;
                        clickCallUiButton(SPEAKER_TEXTS, !isVoip, isVoip);
                    }
                }, 180L);
            }
        };
        handler.postDelayed(autoSpeakerRunnable, wantSpeaker ? 450L : 250L);
    }

    private void checkRaiseToEarTrigger() {
        if (!nearEar || !tiltValidForEar) return;
        if (System.currentTimeMillis() - nearEarSinceMs < 180L) return;

        if (hub.liveTestMode) {
            long now = System.currentTimeMillis();
            if (now - lastLiveTestEarMs > 1500L) {
                lastLiveTestEarMs = now;
                feedback.hapticPulse();
                hub.postLiveTestMessage(prefs.isFil()
                        ? "Raise to Ear: Gumagana!"
                        : "Raise to Ear: Detected!");
                feedback.speakAction("Raise to Ear detected", "Gumagana ang pagdikit sa tenga");
            }
            return;
        }

        if (!prefs.isRaiseToEarEnabled() || raiseTriggeredForCurrentRing) return;

        if (hub.simRinging && !hub.simOngoing) {
            raiseTriggeredForCurrentRing = true;
            answerSimCallWithFallback();
        }
    }

    // ==================== Accessibility Events & Auto-Reconcile ====================

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null) return;
        if (event.getEventType() == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            CharSequence pkg = event.getPackageName();
            if (pkg != null) {
                String p = pkg.toString().toLowerCase(Locale.ROOT);
                if (p.contains("launcher") || p.contains("trebuchet") || p.contains("quickstep")) {
                    VolCallNotificationListener.reconcileActiveNotifications();
                }
            }
        }
    }

    @Override
    public void onInterrupt() {}

    // ==================== Hardware Key Interception ====================

    @Override
    protected boolean onKeyEvent(KeyEvent event) {
        if (event == null) return false;
        int code = event.getKeyCode();
        int action = event.getAction();
        int repeat = event.getRepeatCount();

        if (hub.liveTestMode) {
            return handleLiveTestKey(code, action, repeat);
        }

        if (!hub.isAnyActive()) {
            return false;
        }

        if (code == KeyEvent.KEYCODE_POWER && action == KeyEvent.ACTION_DOWN && repeat == 0) {
            handlePowerButtonSignal(false);
            return false;
        }

        if (isHeadsetMediaKey(code) && prefs.isHeadsetButtonEnabled()
                && (hub.voipRinging || hub.voipOngoing || hub.voipCallWaiting)) {
            if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
                handleHeadsetButtonPress();
            }
            return true;
        }

        if (code != KeyEvent.KEYCODE_VOLUME_UP && code != KeyEvent.KEYCODE_VOLUME_DOWN) {
            return false;
        }

        if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
            if (code == KeyEvent.KEYCODE_VOLUME_UP) volUpDown = true;
            if (code == KeyEvent.KEYCODE_VOLUME_DOWN) volDownDown = true;

            if (prefs.isComboDeclineEnabled() && volUpDown && volDownDown && !comboFired) {
                comboFired = true;
                cancelPendingVolumeRunnables();
                handleComboDecline();
                return true;
            }
        } else if (action == KeyEvent.ACTION_UP) {
            if (code == KeyEvent.KEYCODE_VOLUME_UP) {
                volUpDown = false;
                stopVolUpHold();
            }
            if (code == KeyEvent.KEYCODE_VOLUME_DOWN) {
                volDownDown = false;
                stopVolDownHold();
            }
            if (!volUpDown && !volDownDown && comboFired) {
                comboFired = false;
                return true;
            }
        }

        if (comboFired) return true;

        if (code == KeyEvent.KEYCODE_VOLUME_UP) {
            if (!prefs.isVolUpEnabled()) return false;
            return handleVolumeUp(action, repeat);
        }

        if (code == KeyEvent.KEYCODE_VOLUME_DOWN) {
            if (!prefs.isVolDownEnabled()) return false;
            return handleVolumeDown(action, repeat);
        }

        return false;
    }

    private boolean handleLiveTestKey(int code, int action, int repeat) {
        if (code == KeyEvent.KEYCODE_POWER && action == KeyEvent.ACTION_DOWN && repeat == 0) {
            feedback.hapticPulse();
            hub.postLiveTestMessage(prefs.isFil() ? "Power Button: Gumagana!" : "Power Button: Detected!");
            feedback.speakAction("Power button detected", "Gumagana ang pindutan ng kuryente");
            return false;
        }
        if (isHeadsetMediaKey(code)) {
            if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
                feedback.hapticPulse();
                hub.postLiveTestMessage(prefs.isFil() ? "Headset Button: Gumagana!" : "Headset Button: Detected!");
                feedback.speakAction("Headset button detected", "Gumagana ang pindutan ng pantenga");
            }
            return true;
        }
        if (code != KeyEvent.KEYCODE_VOLUME_UP && code != KeyEvent.KEYCODE_VOLUME_DOWN) return false;

        if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
            if (code == KeyEvent.KEYCODE_VOLUME_UP) volUpDown = true;
            if (code == KeyEvent.KEYCODE_VOLUME_DOWN) volDownDown = true;

            if (volUpDown && volDownDown) {
                comboFired = true;
                liveTestLastVolUpMs = 0L;
                liveTestLastVolDownMs = 0L;
                feedback.hapticPulse();
                hub.postLiveTestMessage(prefs.isFil() ? "Volume Combo: Gumagana!" : "Volume Combo: Detected!");
                feedback.speakAction("Volume combo detected", "Gumagana ang sabay na pindot ng lakas ng tunog");
                return true;
            }

            long now = System.currentTimeMillis();
            if (code == KeyEvent.KEYCODE_VOLUME_UP) {
                feedback.hapticPulse();
                if (now - liveTestLastVolUpMs <= DOUBLE_TAP_WINDOW_MS) {
                    liveTestLastVolUpMs = 0L;
                    hub.postLiveTestMessage(prefs.isFil() ? "Volume Up 2x (Mute): Gumagana!" : "Volume Up 2x (Mute): Detected!");
                    feedback.speakAction("Volume Up double press", "Pataas ng tunog, dalawang pindot");
                } else {
                    liveTestLastVolUpMs = now;
                    hub.postLiveTestMessage(prefs.isFil() ? "Volume Up 1x: Gumagana!" : "Volume Up 1x: Detected!");
                    feedback.speakAction("Volume Up", "Pataas ng tunog");
                }
            } else {
                feedback.hapticPulse();
                if (now - liveTestLastVolDownMs <= DOUBLE_TAP_WINDOW_MS) {
                    liveTestLastVolDownMs = 0L;
                    hub.postLiveTestMessage(prefs.isFil() ? "Volume Down 2x (Speaker): Gumagana!" : "Volume Down 2x (Speaker): Detected!");
                    feedback.speakAction("Volume Down double press", "Pababa ng tunog, dalawang pindot");
                } else {
                    liveTestLastVolDownMs = now;
                    hub.postLiveTestMessage(prefs.isFil() ? "Volume Down 1x: Gumagana!" : "Volume Down 1x: Detected!");
                    feedback.speakAction("Volume Down", "Pababa ng tunog");
                }
            }
            return true;
        } else if (action == KeyEvent.ACTION_UP) {
            if (code == KeyEvent.KEYCODE_VOLUME_UP) volUpDown = false;
            if (code == KeyEvent.KEYCODE_VOLUME_DOWN) volDownDown = false;
            if (!volUpDown && !volDownDown) comboFired = false;
            return true;
        }
        return true;
    }

    private boolean handleVolumeUp(int action, int repeat) {
        if (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton())) {
            if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
                cancelAutoAnswer();
                cancelPendingVolUpSingle();
                if (prefs.isComboDeclineEnabled()) {
                    pendingVolUpSingle = () -> {
                        if (!comboFired && (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton()))) {
                            answerCallWaiting();
                        }
                    };
                    handler.postDelayed(pendingVolUpSingle, 80L);
                } else {
                    answerCallWaiting();
                }
                return true;
            }
            return true;
        }

        if (hub.isAnyRinging() && !hub.isAnyOngoing()) {
            if (hub.voipRinging && !hub.simRinging) {
                if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
                    cancelAutoAnswer();
                    cancelPendingVolUpSingle();
                    pendingVolUpSingle = () -> {
                        if (!comboFired && hub.voipRinging) {
                            answerVoipCall();
                        }
                    };
                    handler.postDelayed(pendingVolUpSingle, 80L);
                    return true;
                }
                return true;
            }
            return false;
        }

        if (hub.isAnyOngoing()) {
            if (repeat > 0) return true;
            if (action == KeyEvent.ACTION_DOWN) {
                long now = System.currentTimeMillis();
                volUpHeld = false;
                startVolUpHold();

                if (now - lastVolUpDownMs <= DOUBLE_TAP_WINDOW_MS) {
                    lastVolUpDownMs = 0L;
                    cancelPendingVolUpSingle();
                    stopVolUpHold();
                    toggleMuteForActiveCall();
                } else {
                    lastVolUpDownMs = now;
                    cancelPendingVolUpSingle();
                    pendingVolUpSingle = () -> {
                        if (!volUpHeld) {
                            adjustCallVolume(AudioManager.ADJUST_RAISE);
                        }
                    };
                    handler.postDelayed(pendingVolUpSingle, DOUBLE_TAP_WINDOW_MS);
                }
                return true;
            } else if (action == KeyEvent.ACTION_UP) {
                stopVolUpHold();
                return true;
            }
        }
        return false;
    }

    private boolean handleVolumeDown(int action, int repeat) {
        if (hub.isAnyRinging() && !hub.isAnyOngoing()) {
            if (action == KeyEvent.ACTION_DOWN && repeat == 0) {
                cancelAutoAnswer();
                silenceRinger();
                return true;
            }
            return true;
        }

        if (hub.isAnyOngoing()) {
            if (repeat > 0) return true;
            if (action == KeyEvent.ACTION_DOWN) {
                if (hub.isCallWaiting() || hasVisibleCallWaitingButton()) {
                    feedback.stopAnnouncement();
                }
                long now = System.currentTimeMillis();
                volDownHeld = false;
                startVolDownHold();

                if (now - lastVolDownDownMs <= DOUBLE_TAP_WINDOW_MS) {
                    lastVolDownDownMs = 0L;
                    cancelPendingVolDownSingle();
                    stopVolDownHold();
                    toggleSpeakerForActiveCall();
                } else {
                    lastVolDownDownMs = now;
                    cancelPendingVolDownSingle();
                    pendingVolDownSingle = () -> {
                        if (!volDownHeld) {
                            adjustCallVolume(AudioManager.ADJUST_LOWER);
                        }
                    };
                    handler.postDelayed(pendingVolDownSingle, DOUBLE_TAP_WINDOW_MS);
                }
                return true;
            } else if (action == KeyEvent.ACTION_UP) {
                stopVolDownHold();
                return true;
            }
        }
        return false;
    }

    private void startVolUpHold() {
        stopVolUpHold();
        volUpHoldLoop = new Runnable() {
            @Override
            public void run() {
                if (volUpDown && hub.isAnyOngoing()) {
                    volUpHeld = true;
                    cancelPendingVolUpSingle();
                    lastVolUpDownMs = 0L;
                    adjustCallVolume(AudioManager.ADJUST_RAISE);
                    handler.postDelayed(this, HOLD_REPEAT_MS);
                }
            }
        };
        handler.postDelayed(volUpHoldLoop, HOLD_DELAY_MS);
    }

    private void stopVolUpHold() {
        if (volUpHoldLoop != null) {
            handler.removeCallbacks(volUpHoldLoop);
            volUpHoldLoop = null;
        }
    }

    private void startVolDownHold() {
        stopVolDownHold();
        volDownHoldLoop = new Runnable() {
            @Override
            public void run() {
                if (volDownDown && hub.isAnyOngoing()) {
                    volDownHeld = true;
                    cancelPendingVolDownSingle();
                    lastVolDownDownMs = 0L;
                    adjustCallVolume(AudioManager.ADJUST_LOWER);
                    handler.postDelayed(this, HOLD_REPEAT_MS);
                }
            }
        };
        handler.postDelayed(volDownHoldLoop, HOLD_DELAY_MS);
    }

    private void stopVolDownHold() {
        if (volDownHoldLoop != null) {
            handler.removeCallbacks(volDownHoldLoop);
            volDownHoldLoop = null;
        }
    }

    private void cancelPendingVolUpSingle() {
        if (pendingVolUpSingle != null) {
            handler.removeCallbacks(pendingVolUpSingle);
            pendingVolUpSingle = null;
        }
    }

    private void cancelPendingVolDownSingle() {
        if (pendingVolDownSingle != null) {
            handler.removeCallbacks(pendingVolDownSingle);
            pendingVolDownSingle = null;
        }
    }

    private void cancelPendingVolumeRunnables() {
        cancelPendingVolUpSingle();
        cancelPendingVolDownSingle();
        stopVolUpHold();
        stopVolDownHold();
        lastVolUpDownMs = 0L;
        lastVolDownDownMs = 0L;
    }

    private void adjustCallVolume(int dir) {
        if (audioManager == null) return;
        try {
            audioManager.adjustStreamVolume(AudioManager.STREAM_VOICE_CALL, dir, AudioManager.FLAG_SHOW_UI);
        } catch (Throwable ignored) {}
    }

    // ==================== Call Actions & Fallbacks ====================

    private void answerSimCallWithFallback() {
        try {
            if (checkSelfPermission(Manifest.permission.ANSWER_PHONE_CALLS) == PackageManager.PERMISSION_GRANTED) {
                TelecomManager tm = (TelecomManager) getSystemService(Context.TELECOM_SERVICE);
                if (tm != null) tm.acceptRingingCall();
            }
        } catch (Throwable ignored) {}

        feedback.stopAnnouncement();
        feedback.hapticPulse();
        feedback.speakAction("Answering call", "Sinasagot ang tawag");

        handler.postDelayed(() -> {
            if (hub.simRinging && !hub.simOngoing) {
                if (firePendingIntent(hub.simAnswerIntent)) return;
                if (clickCallUiButton(ANSWER_TEXTS, true, false)) return;
                performLockScreenSwipeUp();
            }
        }, 120L);
    }

    private void answerVoipCall() {
        cancelAutoAnswer();
        boolean fired = firePendingIntent(hub.voipAnswerIntent);
        if (!fired) {
            fired = clickCallUiButton(ANSWER_TEXTS, false, true);
        }
        if (!fired && isVoipForegroundWindow()) {
            fired = clickInRootNode(getRootInActiveWindow(), ANSWER_TEXTS);
        }
        if (!fired) {
            performLockScreenSwipeUp();
        }
        feedback.stopAnnouncement();
        feedback.hapticPulse();
        String appLabel = (hub.activeVoipApp != null && !hub.activeVoipApp.trim().isEmpty())
                ? hub.activeVoipApp.trim() : "call";
        feedback.speakAction("Answering " + appLabel, "Sinasagot ang " + appLabel);

        handler.postDelayed(() -> {
            if (hub.voipRinging && !hub.voipOngoing) {
                if (!clickCallUiButton(ANSWER_TEXTS, false, true) && isVoipForegroundWindow()) {
                    clickInRootNode(getRootInActiveWindow(), ANSWER_TEXTS);
                }
            }
        }, 160L);
    }

    private boolean hasVisibleCallWaitingButton() {
        try {
            List<AccessibilityWindowInfo> windows = getWindows();
            if (windows != null) {
                for (AccessibilityWindowInfo w : windows) {
                    if (w == null) continue;
                    AccessibilityNodeInfo root = w.getRoot();
                    if (root == null) continue;
                    String pkg = root.getPackageName() != null ? root.getPackageName().toString() : "";
                    if (pkg.equals(getPackageName())) continue;
                    boolean isCallApp = DIALER_PACKAGES.contains(pkg)
                            || VolCallNotificationListener.isDialerPackage(this, pkg)
                            || VolCallNotificationListener.VOIP_PACKAGES.containsKey(pkg);
                    if (!isCallApp) continue;
                    if (findMatchingNode(root, CALL_WAITING_ANSWER_TEXTS, 0) != null) {
                        return true;
                    }
                }
            }
            AccessibilityNodeInfo activeRoot = getRootInActiveWindow();
            if (activeRoot != null && activeRoot.getPackageName() != null) {
                String pkg = activeRoot.getPackageName().toString();
                if (!pkg.equals(getPackageName())
                        && (DIALER_PACKAGES.contains(pkg)
                        || VolCallNotificationListener.isDialerPackage(this, pkg)
                        || VolCallNotificationListener.VOIP_PACKAGES.containsKey(pkg))) {
                    return findMatchingNode(activeRoot, CALL_WAITING_ANSWER_TEXTS, 0) != null;
                }
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private void answerCallWaiting() {
        if (hub.voipCallWaiting || (!hub.simCallWaiting && hub.voipOngoing)) {
            PendingIntent cwPi = hub.voipCwAnswerIntent != null ? hub.voipCwAnswerIntent : hub.voipAnswerIntent;
            hub.voipCallWaiting = false;
            hub.voipCallWaitingNotifKey = null;
            hub.voipCwAnswerIntent = null;
            hub.voipCwDeclineIntent = null;

            boolean uiClicked = clickCallUiButton(CALL_WAITING_ANSWER_TEXTS, false, true);
            if (!uiClicked && isVoipForegroundWindow()) {
                uiClicked = clickInRootNode(getRootInActiveWindow(), CALL_WAITING_ANSWER_TEXTS);
            }
            if (!uiClicked) {
                firePendingIntent(cwPi);
            }
            // Fast 160ms safety check in case notification PendingIntent or first click didn't dismiss the overlay
            handler.postDelayed(() -> {
                if (hasVisibleCallWaitingButton()) {
                    if (!clickCallUiButton(CALL_WAITING_ANSWER_TEXTS, false, true) && isVoipForegroundWindow()) {
                        clickInRootNode(getRootInActiveWindow(), CALL_WAITING_ANSWER_TEXTS);
                    }
                }
            }, 160L);

            feedback.stopAnnouncement();
            feedback.hapticPulse();
            feedback.speakAction("Answering call waiting", "Sinasagot ang naghihintay na tawag");
            hub.notifyStateChanged(this);
            return;
        }

        if (hub.simCallWaiting || hub.simOngoing) {
            hub.simCallWaiting = false;
            boolean handled = firePendingIntent(hub.simAnswerIntent);
            if (!handled) {
                handled = clickCallUiButton(CALL_WAITING_ANSWER_TEXTS, true, false);
            }
            try {
                if (checkSelfPermission(Manifest.permission.ANSWER_PHONE_CALLS) == PackageManager.PERMISSION_GRANTED) {
                    TelecomManager tm = (TelecomManager) getSystemService(Context.TELECOM_SERVICE);
                    if (tm != null) tm.acceptRingingCall();
                }
            } catch (Throwable ignored) {}
            if (!handled) {
                handler.postDelayed(() -> {
                    if (!firePendingIntent(hub.simAnswerIntent)) {
                        clickCallUiButton(CALL_WAITING_ANSWER_TEXTS, true, false);
                    }
                }, 140L);
            }
            feedback.stopAnnouncement();
            feedback.hapticPulse();
            feedback.speakAction("Answering call waiting", "Sinasagot ang naghihintay na tawag");
            hub.notifyStateChanged(this);
        }
    }

    private void silenceRinger() {
        feedback.stopAnnouncement();
        feedback.hapticPulse();
        try {
            TelecomManager tm = (TelecomManager) getSystemService(Context.TELECOM_SERVICE);
            if (tm != null && checkSelfPermission(Manifest.permission.MODIFY_AUDIO_SETTINGS) == PackageManager.PERMISSION_GRANTED) {
                tm.silenceRinger();
            }
        } catch (Throwable ignored) {}
        try {
            if (audioManager != null && audioManager.getRingerMode() == AudioManager.RINGER_MODE_NORMAL) {
                audioManager.adjustStreamVolume(AudioManager.STREAM_RING, AudioManager.ADJUST_MUTE, 0);
                ringerMutedByVolCall = true;
            }
        } catch (Throwable ignored) {}
    }

    private void restoreRingerIfMuted() {
        ringerMutedByVolCall = false;
        try {
            if (audioManager != null) {
                audioManager.adjustStreamVolume(AudioManager.STREAM_RING, AudioManager.ADJUST_UNMUTE, 0);
            }
        } catch (Throwable ignored) {}
    }

    private void handlePowerButtonSignal(boolean fromScreenOn) {
        if (!prefs.isPowerVoipEndEnabled()) return;
        long now = System.currentTimeMillis();
        if (now - lastPowerHandledMs < 800L) return;

        if (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton())) {
            lastPowerHandledMs = now;
            declineCallWaitingOnly();
            return;
        }

        if (hub.voipRinging && !hub.simRinging) {
            lastPowerHandledMs = now;
            endOrDeclineVoipCall(true);
        } else if (hub.voipOngoing && !hub.simOngoing) {
            if (nearEar || fromScreenOn) return;
            if (!isActuallyInLiveCall()) return;
            lastPowerHandledMs = now;
            endOrDeclineVoipCall(false);
        }
    }

    private void handleComboDecline() {
        if (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton())) {
            declineCallWaitingOnly();
        } else if (hub.voipRinging || hub.voipOngoing) {
            if (hub.voipOngoing && !hub.voipRinging && !isActuallyInLiveCall()) return;
            endOrDeclineVoipCall(hub.voipRinging);
        } else if (hub.simRinging) {
            feedback.stopAnnouncement();
            feedback.hapticPulse();
            feedback.speakAction("Declining call", "Tinatanggihan ang tawag");
            boolean declined = firePendingIntent(hub.simDeclineIntent);
            if (!declined) {
                try {
                    TelecomManager tm = (TelecomManager) getSystemService(Context.TELECOM_SERVICE);
                    if (tm != null && checkSelfPermission(Manifest.permission.ANSWER_PHONE_CALLS) == PackageManager.PERMISSION_GRANTED) {
                        declined = tm.endCall();
                    }
                } catch (Throwable ignored) {}
            }
            if (!declined) {
                clickCallUiButton(DECLINE_TEXTS, true, false);
            }
        }
    }

    private void declineCallWaitingOnly() {
        feedback.stopAnnouncement();
        feedback.hapticPulse();
        feedback.speakAction("Call waiting declined", "Tinanggihan ang naghihintay na tawag");

        if (hub.voipCallWaiting || (!hub.simCallWaiting && hub.voipOngoing)) {
            final PendingIntent cwDec = hub.voipCwDeclineIntent != null ? hub.voipCwDeclineIntent : hub.voipDeclineIntent;
            hub.voipCallWaiting = false;
            hub.voipCallWaitingNotifKey = null;
            hub.voipCwAnswerIntent = null;
            hub.voipCwDeclineIntent = null;

            boolean clicked = clickCallUiButton(DECLINE_TEXTS, false, true);
            if (!clicked && isVoipForegroundWindow()) {
                clicked = clickInRootNode(getRootInActiveWindow(), DECLINE_TEXTS);
            }
            if (!clicked) {
                firePendingIntent(cwDec);
            }
            handler.postDelayed(() -> {
                if (hasVisibleCallWaitingButton()) {
                    if (!clickCallUiButton(DECLINE_TEXTS, false, true) && isVoipForegroundWindow()) {
                        clickInRootNode(getRootInActiveWindow(), DECLINE_TEXTS);
                    }
                }
            }, 150L);
        } else if (hub.simCallWaiting) {
            hub.simCallWaiting = false;
            if (!firePendingIntent(hub.simDeclineIntent)) {
                clickCallUiButton(DECLINE_TEXTS, true, false);
            }
        }
        hub.notifyStateChanged(this);
    }

    private void endOrDeclineVoipCall(boolean isRinging) {
        if (isRinging && prefs != null) {
            String recName = (hub.voipIsGroupCall && hub.voipGroupName != null && !hub.voipGroupName.isEmpty())
                    ? hub.voipGroupName : hub.activeCallerName;
            String recType = hub.voipIsGroupCall ? (hub.voipIsVideoCall ? "Group Video" : "Group")
                    : (hub.voipIsVideoCall ? "Video" : "Voice");
            prefs.addRecentCall(recName, hub.activeVoipApp, recType, "Declined", 0L);
        }
        final String[] targets = isRinging ? DECLINE_TEXTS : END_TEXTS;
        boolean fired = firePendingIntent(hub.voipDeclineIntent);
        if (!fired) {
            fired = clickCallUiButton(targets, false, true);
        }
        if (!fired && isVoipForegroundWindow()) {
            clickInRootNode(getRootInActiveWindow(), targets);
        }

        feedback.stopAnnouncement();
        feedback.hapticPulse();
        feedback.speakAction(isRinging ? "Declining call" : "Ending call",
                isRinging ? "Tinatanggihan ang tawag" : "Tinatapos ang tawag");

        // Fast 120ms safety-net retry in case PendingIntent did not end the VoIP call
        handler.postDelayed(() -> {
            if (hub.voipRinging || hub.voipOngoing) {
                if (!clickCallUiButton(targets, false, true) && isVoipForegroundWindow()) {
                    clickInRootNode(getRootInActiveWindow(), targets);
                }
            }
        }, 120L);
    }

    private String readMuteButtonSignature(boolean preferDialer, boolean preferVoip) {
        try {
            AccessibilityNodeInfo n = findCallUiNode(MUTE_TEXTS, preferDialer, preferVoip);
            if (n == null && preferVoip && isVoipForegroundWindow()) {
                n = findMatchingNode(getRootInActiveWindow(), MUTE_TEXTS, 0);
            }
            if (n == null) return null;
            String t = n.getText() != null ? n.getText().toString().toLowerCase(Locale.ROOT).trim() : "";
            String d = n.getContentDescription() != null ? n.getContentDescription().toString().toLowerCase(Locale.ROOT).trim() : "";
            return t + "|" + d + "|" + n.isSelected() + "|" + n.isChecked();
        } catch (Throwable ignored) {
            return null;
        }
    }

    private Boolean inferMutedFromSignature(String sig) {
        if (sig == null) return null;
        if (sig.contains("unmute") || sig.contains("turn on mic") || sig.contains("mic off")) {
            return Boolean.TRUE;
        }
        if (sig.contains("turn off mic") || sig.contains("mic on") || sig.contains("mute")) {
            return Boolean.FALSE;
        }
        return null;
    }

    private void applyHardwareMicMute(boolean targetMute) {
        if (audioManager == null) return;
        try {
            audioManager.setMicrophoneMute(targetMute);
            micOverrideApplied = targetMute;
        } catch (Throwable ignored) {}
    }

    private void toggleMuteForActiveCall() {
        feedback.hapticPulse();
        final boolean beforeHwMuted = audioManager != null && audioManager.isMicrophoneMute();
        final boolean isVoip = hub.voipOngoing && !hub.simOngoing;

        // If hardware mic override is currently active, always toggle hardware mic cleanly so UI and hardware never fight
        if (micOverrideApplied) {
            final boolean targetHwMute = !beforeHwMuted;
            applyHardwareMicMute(targetHwMute);
            voipUiMuted = targetHwMute;
            handler.postDelayed(() -> {
                boolean nowMuted = audioManager != null ? audioManager.isMicrophoneMute() : targetHwMute;
                feedback.speakAction(nowMuted ? "Microphone muted" : "Microphone unmuted",
                        nowMuted ? "Nakapatay ang mikropono" : "Nakabukas ang mikropono");
            }, 140L);
            return;
        }

        final String beforeSig = readMuteButtonSignature(!isVoip, isVoip);
        final Boolean beforeUiMuted = inferMutedFromSignature(beforeSig);

        boolean uiTried = clickCallUiButton(MUTE_TEXTS, !isVoip, isVoip);
        if (!uiTried && isVoip && isVoipForegroundWindow()) {
            uiTried = clickInRootNode(getRootInActiveWindow(), MUTE_TEXTS);
        }
        if (!uiTried) {
            uiTried = firePendingIntent(isVoip ? hub.voipMuteIntent : hub.simMuteIntent);
        }

        if (uiTried) {
            handler.postDelayed(() -> {
                boolean nowHwMuted = audioManager != null && audioManager.isMicrophoneMute();
                String afterSig = readMuteButtonSignature(!isVoip, isVoip);
                Boolean afterUiMuted = inferMutedFromSignature(afterSig);

                boolean uiActuallyChanged = (beforeSig != null && afterSig != null && !beforeSig.equals(afterSig));
                boolean hwActuallyChanged = (nowHwMuted != beforeHwMuted);

                if (uiActuallyChanged || hwActuallyChanged) {
                    boolean finalMuted;
                    if (hwActuallyChanged) {
                        finalMuted = nowHwMuted;
                    } else if (afterUiMuted != null) {
                        finalMuted = afterUiMuted;
                    } else {
                        voipUiMuted = !voipUiMuted;
                        finalMuted = voipUiMuted;
                    }
                    voipUiMuted = finalMuted;
                    feedback.speakAction(finalMuted ? "Microphone muted" : "Microphone unmuted",
                            finalMuted ? "Nakapatay ang mikropono" : "Nakabukas ang mikropono");
                } else {
                    // App UI button did NOT actually toggle mute (e.g., Messenger toolbar auto-hid or ignored click)
                    // Fall back immediately to Android hardware mic mute so the caller truly cannot hear you!
                    boolean targetHwMute = (beforeUiMuted != null) ? !beforeUiMuted : !beforeHwMuted;
                    applyHardwareMicMute(targetHwMute);
                    voipUiMuted = targetHwMute;
                    handler.postDelayed(() -> {
                        boolean verifiedHw = audioManager != null ? audioManager.isMicrophoneMute() : targetHwMute;
                        feedback.speakAction(verifiedHw ? "Microphone muted" : "Microphone unmuted",
                                verifiedHw ? "Nakapatay ang mikropono" : "Nakabukas ang mikropono");
                    }, 120L);
                }
            }, 200L);
            return;
        }

        // No reachable UI or notification mute button: mute Android hardware mic directly
        final boolean targetHwMute = !beforeHwMuted;
        applyHardwareMicMute(targetHwMute);
        voipUiMuted = targetHwMute;
        handler.postDelayed(() -> {
            boolean nowMuted = audioManager != null ? audioManager.isMicrophoneMute() : targetHwMute;
            feedback.speakAction(nowMuted ? "Microphone muted" : "Microphone unmuted",
                    nowMuted ? "Nakapatay ang mikropono" : "Nakabukas ang mikropono");
        }, 160L);
    }

    private void toggleSpeakerForActiveCall() {
        feedback.hapticPulse();
        final boolean beforeSpeaker = isSpeakerCurrentlyOn();
        final boolean targetSpeaker = !beforeSpeaker;
        final boolean isVoip = hub.voipOngoing && !hub.simOngoing;

        boolean handled = clickCallUiButton(SPEAKER_TEXTS, !isVoip, isVoip);
        if (!handled && isVoip && isVoipForegroundWindow()) {
            handled = clickInRootNode(getRootInActiveWindow(), SPEAKER_TEXTS);
        }
        if (!handled) {
            handled = firePendingIntent(isVoip ? hub.voipSpeakerIntent : hub.simSpeakerIntent);
        }
        boolean openedAudioMenu = false;
        if (!handled) {
            if (clickCallUiButton(AUDIO_ROUTE_TEXTS, !isVoip, isVoip)) {
                openedAudioMenu = true;
                handled = true;
                handler.postDelayed(() -> {
                    clickCallUiButton(SPEAKER_TEXTS, true, true);
                    handler.postDelayed(() -> {
                        if (isSpeakerCurrentlyOn() == beforeSpeaker && audioManager != null) {
                            applySpeakerRoute(targetSpeaker);
                        }
                        boolean nowSp = isSpeakerCurrentlyOn();
                        feedback.speakAction(nowSp ? "Loudspeaker on" : "Loudspeaker off",
                                nowSp ? "Nakabukas ang malakas na ispiker" : "Nakapatay ang malakas na ispiker");
                    }, 180L);
                }, 260L);
            }
        }
        if (openedAudioMenu) return;

        if (!handled && audioManager != null) {
            applySpeakerRoute(targetSpeaker);
        }

        handler.postDelayed(() -> {
            boolean nowSpeaker = isSpeakerCurrentlyOn();
            if (nowSpeaker == beforeSpeaker && audioManager != null) {
                // UI/notification click didn't actually change audio route -> enforce via AudioManager
                applySpeakerRoute(targetSpeaker);
                handler.postDelayed(() -> {
                    boolean verified = isSpeakerCurrentlyOn();
                    feedback.speakAction(verified ? "Loudspeaker on" : "Loudspeaker off",
                            verified ? "Nakabukas ang malakas na ispiker" : "Nakapatay ang malakas na ispiker");
                }, 120L);
                return;
            }
            feedback.speakAction(nowSpeaker ? "Loudspeaker on" : "Loudspeaker off",
                    nowSpeaker ? "Nakabukas ang malakas na ispiker" : "Nakapatay ang malakas na ispiker");
        }, 200L);
    }

    private boolean isSpeakerCurrentlyOn() {
        if (audioManager == null) return false;
        if (Build.VERSION.SDK_INT >= 31) {
            try {
                AudioDeviceInfo dev = audioManager.getCommunicationDevice();
                if (dev != null) return dev.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER;
            } catch (Throwable ignored) {}
        }
        return isLegacySpeakerOn();
    }

    @SuppressWarnings("deprecation")
    private boolean isLegacySpeakerOn() {
        return audioManager != null && audioManager.isSpeakerphoneOn();
    }

    private void applySpeakerRoute(boolean turnOn) {
        if (audioManager == null) return;
        if (Build.VERSION.SDK_INT >= 31) {
            try {
                if (turnOn) {
                    List<AudioDeviceInfo> devices = audioManager.getAvailableCommunicationDevices();
                    for (AudioDeviceInfo d : devices) {
                        if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) {
                            audioManager.setCommunicationDevice(d);
                            speakerOverrideApplied = true;
                            return;
                        }
                    }
                } else {
                    audioManager.clearCommunicationDevice();
                    speakerOverrideApplied = false;
                    if (isSpeakerCurrentlyOn()) {
                        List<AudioDeviceInfo> devices = audioManager.getAvailableCommunicationDevices();
                        for (AudioDeviceInfo d : devices) {
                            if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_EARPIECE) {
                                audioManager.setCommunicationDevice(d);
                                break;
                            }
                        }
                        if (isSpeakerCurrentlyOn()) {
                            setLegacySpeaker(false);
                        }
                    }
                    return;
                }
            } catch (Throwable ignored) {}
        }
        setLegacySpeaker(turnOn);
        speakerOverrideApplied = turnOn;
    }

    private void cleanupSpeakerAfterCall() {
        speakerOverrideApplied = false;
        if (audioManager == null) return;
        if (Build.VERSION.SDK_INT >= 31) {
            try {
                audioManager.clearCommunicationDevice();
                return;
            } catch (Throwable ignored) {}
        }
        setLegacySpeaker(false);
    }

    @SuppressWarnings("deprecation")
    private void setLegacySpeaker(boolean turnOn) {
        try {
            audioManager.setSpeakerphoneOn(turnOn);
        } catch (Throwable ignored) {}
    }

    // ==================== Window & UI Node Scanning ====================

    private boolean isVoipForegroundWindow() {
        try {
            AccessibilityNodeInfo root = getRootInActiveWindow();
            if (root != null && root.getPackageName() != null) {
                return VolCallNotificationListener.VOIP_PACKAGES.containsKey(root.getPackageName().toString());
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private AccessibilityNodeInfo findCallUiNode(String[] keywords, boolean preferDialer, boolean preferVoip) {
        List<AccessibilityWindowInfo> windows = getWindows();
        if (windows == null || windows.isEmpty()) {
            return findMatchingNode(getRootInActiveWindow(), keywords, 0);
        }

        List<AccessibilityNodeInfo> prioritized = new ArrayList<>();
        List<AccessibilityNodeInfo> others = new ArrayList<>();

        for (AccessibilityWindowInfo w : windows) {
            if (w == null) continue;
            AccessibilityNodeInfo root = w.getRoot();
            if (root == null) continue;
            String pkg = root.getPackageName() != null ? root.getPackageName().toString() : "";
            if (pkg.equals(getPackageName())) continue;

            boolean isDialer = DIALER_PACKAGES.contains(pkg) || VolCallNotificationListener.isDialerPackage(this, pkg);
            boolean isVoip = VolCallNotificationListener.VOIP_PACKAGES.containsKey(pkg);
            if ((preferDialer && isDialer) || (preferVoip && isVoip)) {
                prioritized.add(root);
            } else if (isDialer || isVoip) {
                others.add(root);
            }
        }

        for (AccessibilityNodeInfo r : prioritized) {
            AccessibilityNodeInfo found = findMatchingNode(r, keywords, 0);
            if (found != null) return found;
        }
        for (AccessibilityNodeInfo r : others) {
            AccessibilityNodeInfo found = findMatchingNode(r, keywords, 0);
            if (found != null) return found;
        }
        return null;
    }

    private boolean clickCallUiButton(String[] keywords, boolean preferDialer, boolean preferVoip) {
        List<AccessibilityWindowInfo> windows = getWindows();
        if (windows == null || windows.isEmpty()) {
            return clickInRootNode(getRootInActiveWindow(), keywords);
        }

        List<AccessibilityNodeInfo> prioritized = new ArrayList<>();
        List<AccessibilityNodeInfo> others = new ArrayList<>();

        for (AccessibilityWindowInfo w : windows) {
            if (w == null) continue;
            AccessibilityNodeInfo root = w.getRoot();
            if (root == null) continue;
            String pkg = root.getPackageName() != null ? root.getPackageName().toString() : "";
            if (pkg.equals(getPackageName())) continue;

            boolean isDialer = DIALER_PACKAGES.contains(pkg) || VolCallNotificationListener.isDialerPackage(this, pkg);
            boolean isVoip = VolCallNotificationListener.VOIP_PACKAGES.containsKey(pkg);
            if ((preferDialer && isDialer) || (preferVoip && isVoip)) {
                prioritized.add(root);
            } else if (isDialer || isVoip) {
                others.add(root);
            }
        }

        for (AccessibilityNodeInfo r : prioritized) {
            if (clickInRootNode(r, keywords)) return true;
        }
        for (AccessibilityNodeInfo r : others) {
            if (clickInRootNode(r, keywords)) return true;
        }
        return false;
    }

    private boolean isGiantBackgroundContainer(AccessibilityNodeInfo node) {
        if (node == null) return true;
        try {
            Rect r = new Rect();
            node.getBoundsInScreen(r);
            DisplayMetrics dm = getResources().getDisplayMetrics();
            if (dm != null && dm.widthPixels > 0 && dm.heightPixels > 0) {
                if (r.width() > dm.widthPixels * 0.75f && r.height() > dm.heightPixels * 0.35f) {
                    return true;
                }
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private boolean clickInRootNode(AccessibilityNodeInfo root, String[] keywords) {
        if (root == null) return false;
        AccessibilityNodeInfo match = findMatchingNode(root, keywords, 0);
        if (match == null) return false;

        AccessibilityNodeInfo clickable = match;
        int hops = 0;
        while (clickable != null && !clickable.isClickable() && hops < 3) {
            clickable = clickable.getParent();
            hops++;
        }
        if (clickable != null && clickable.isClickable() && !isGiantBackgroundContainer(clickable)) {
            if (clickable.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                return true;
            }
        }
        Rect r = new Rect();
        match.getBoundsInScreen(r);
        if (!r.isEmpty() && !isGiantBackgroundContainer(match)) {
            return tapAt(r.centerX(), r.centerY());
        }
        return false;
    }

    private boolean isValidKeywordNode(AccessibilityNodeInfo node, String[] keywords, String text, String desc) {
        if (!node.isVisibleToUser() || !node.isEnabled()) return false;
        String combo = (text + " " + desc).trim();
        if (combo.isEmpty()) return false;
        if (keywords == MUTE_TEXTS) {
            if (combo.contains("notification") || combo.contains("muted their")
                    || combo.contains("is muted") || combo.contains("has muted")
                    || combo.contains("are muted") || combo.contains("muted you")) {
                return false;
            }
        }
        if (keywords == CALL_WAITING_ANSWER_TEXTS || keywords == ANSWER_TEXTS) {
            if (combo.contains("decline") || combo.contains("reject") || combo.contains("ignore")) {
                return false;
            }
        }
        return true;
    }

    private AccessibilityNodeInfo findMatchingNode(AccessibilityNodeInfo node, String[] keywords, int depth) {
        if (node == null || depth > 14) return null;
        String text = node.getText() != null ? node.getText().toString().toLowerCase(Locale.ROOT).trim() : "";
        String desc = node.getContentDescription() != null ? node.getContentDescription().toString().toLowerCase(Locale.ROOT).trim() : "";

        if (isValidKeywordNode(node, keywords, text, desc)) {
            if (keywords == MUTE_TEXTS && (text.equals("mic") || desc.equals("mic"))) {
                return node;
            }
            for (String kw : keywords) {
                if ((!text.isEmpty() && (text.equals(kw) || text.contains(kw)))
                        || (!desc.isEmpty() && (desc.equals(kw) || desc.contains(kw)))) {
                    return node;
                }
            }
        }
        int count = node.getChildCount();
        for (int i = 0; i < count; i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            AccessibilityNodeInfo found = findMatchingNode(child, keywords, depth + 1);
            if (found != null) return found;
        }
        return null;
    }

    private boolean tapAt(float x, float y) {
        try {
            Path p = new Path();
            p.moveTo(x, y);
            GestureDescription.StrokeDescription stroke = new GestureDescription.StrokeDescription(p, 0, 60);
            GestureDescription gd = new GestureDescription.Builder().addStroke(stroke).build();
            return dispatchGesture(gd, null, null);
        } catch (Throwable ignored) {
            return false;
        }
    }

    private void performLockScreenSwipeUp() {
        try {
            DisplayMetrics dm = getResources().getDisplayMetrics();
            float cx = dm.widthPixels * 0.5f;
            float startY = dm.heightPixels * 0.80f;
            float endY = dm.heightPixels * 0.35f;
            Path p = new Path();
            p.moveTo(cx, startY);
            p.lineTo(cx, endY);
            GestureDescription.StrokeDescription stroke = new GestureDescription.StrokeDescription(p, 0, 260);
            GestureDescription gd = new GestureDescription.Builder().addStroke(stroke).build();
            dispatchGesture(gd, null, null);
        } catch (Throwable ignored) {}
    }

    private boolean isHeadsetMediaKey(int code) {
        return code == KeyEvent.KEYCODE_HEADSETHOOK
                || code == KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
                || code == KeyEvent.KEYCODE_MEDIA_PLAY
                || code == KeyEvent.KEYCODE_MEDIA_PAUSE
                || code == KeyEvent.KEYCODE_CALL
                || code == KeyEvent.KEYCODE_ENDCALL;
    }

    private void syncHeadsetMediaSession() {
        boolean needSession = (prefs != null && prefs.isHeadsetButtonEnabled()
                && (hub.voipRinging || hub.voipOngoing || hub.voipCallWaiting))
                || hub.liveTestMode;
        if (needSession) {
            if (headsetMediaSession == null) {
                try {
                    headsetMediaSession = new MediaSession(this, "VolCallHeadsetControl");
                    headsetMediaSession.setCallback(new MediaSession.Callback() {
                        @Override
                        public boolean onMediaButtonEvent(Intent mediaButtonIntent) {
                            if (mediaButtonIntent == null) return false;
                            KeyEvent ke = mediaButtonIntent.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
                            if (ke != null && isHeadsetMediaKey(ke.getKeyCode())) {
                                if (ke.getAction() == KeyEvent.ACTION_DOWN && ke.getRepeatCount() == 0) {
                                    handler.post(VolCallAccessibilityService.this::handleHeadsetButtonPress);
                                }
                                return true;
                            }
                            return super.onMediaButtonEvent(mediaButtonIntent);
                        }
                    }, handler);
                    PlaybackState state = new PlaybackState.Builder()
                            .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE)
                            .setState(PlaybackState.STATE_PLAYING, 0L, 1.0f)
                            .build();
                    headsetMediaSession.setPlaybackState(state);
                    headsetMediaSession.setActive(true);
                } catch (Throwable ignored) {
                    releaseHeadsetMediaSession();
                }
            }
        } else {
            releaseHeadsetMediaSession();
        }
    }

    private void releaseHeadsetMediaSession() {
        if (pendingHeadsetSingle != null) {
            handler.removeCallbacks(pendingHeadsetSingle);
            pendingHeadsetSingle = null;
        }
        if (headsetMediaSession != null) {
            try {
                headsetMediaSession.setActive(false);
                headsetMediaSession.release();
            } catch (Throwable ignored) {}
            headsetMediaSession = null;
        }
    }

    private void handleHeadsetButtonPress() {
        if (hub.liveTestMode) {
            feedback.hapticPulse();
            hub.postLiveTestMessage(prefs.isFil() ? "Headset Button: Gumagana!" : "Headset Button: Detected!");
            feedback.speakAction("Headset button detected", "Gumagana ang pindutan ng pantenga");
            return;
        }
        if (!prefs.isHeadsetButtonEnabled()) return;
        if (!hub.voipRinging && !hub.voipOngoing && !hub.voipCallWaiting) return;
        long now = System.currentTimeMillis();
        if (now - lastHeadsetRawEventMs < 90L) return;
        lastHeadsetRawEventMs = now;
        if (now - lastHeadsetClickMs <= HEADSET_DOUBLE_WINDOW_MS) {
            lastHeadsetClickMs = 0L;
            if (pendingHeadsetSingle != null) {
                handler.removeCallbacks(pendingHeadsetSingle);
                pendingHeadsetSingle = null;
            }
            cancelAutoAnswer();
            if (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton())) {
                declineCallWaitingOnly();
            } else if (hub.voipRinging) {
                endOrDeclineVoipCall(true);
            } else if (hub.voipOngoing && isActuallyInLiveCall()) {
                endOrDeclineVoipCall(false);
            }
        } else {
            lastHeadsetClickMs = now;
            if (pendingHeadsetSingle != null) handler.removeCallbacks(pendingHeadsetSingle);
            pendingHeadsetSingle = () -> {
                pendingHeadsetSingle = null;
                if (hub.isCallWaiting() || (hub.isAnyOngoing() && hasVisibleCallWaitingButton())) {
                    cancelAutoAnswer();
                    answerCallWaiting();
                } else if (hub.voipRinging) {
                    cancelAutoAnswer();
                    answerVoipCall();
                }
            };
            handler.postDelayed(pendingHeadsetSingle, HEADSET_DOUBLE_WINDOW_MS);
        }
    }

    private boolean firePendingIntent(PendingIntent pi) {
        if (pi == null) return false;
        try {
            if (Build.VERSION.SDK_INT >= 34) {
                ActivityOptions opts = ActivityOptions.makeBasic();
                int mode = ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED;
                if (Build.VERSION.SDK_INT >= 36) {
                    try {
                        mode = ActivityOptions.class.getField("MODE_BACKGROUND_ACTIVITY_START_ALLOW_IF_VISIBLE").getInt(null);
                    } catch (Throwable ignored) {}
                }
                opts.setPendingIntentBackgroundActivityStartMode(mode);
                pi.send(this, 0, null, null, null, null, opts.toBundle());
            } else {
                pi.send();
            }
            return true;
        } catch (Throwable ignored) {
            try {
                if (Build.VERSION.SDK_INT >= 34) {
                    ActivityOptions fallbackOpts = ActivityOptions.makeBasic();
                    fallbackOpts.setPendingIntentBackgroundActivityStartMode(
                            ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED);
                    pi.send(this, 0, null, null, null, null, fallbackOpts.toBundle());
                } else {
                    pi.send();
                }
                return true;
            } catch (Throwable ignored2) {
                try {
                    pi.send();
                    return true;
                } catch (Throwable ignored3) {
                    return false;
                }
            }
        }
    }
}
''')

# 9b. Java Source: VolCallTileService.java
write_file(f"{PKG_PATH}/VolCallTileService.java", r'''
package com.reybuenaventura.volcall;

import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

public class VolCallTileService extends TileService {
    @Override
    public void onStartListening() {
        super.onStartListening();
        updateTileState();
    }

    @Override
    public void onClick() {
        super.onClick();
        Prefs prefs = new Prefs(this);
        boolean nextPaused = !prefs.isVolcallPaused();
        prefs.setVolcallPaused(nextPaused);
        FeedbackManager fb = FeedbackManager.get(this);
        fb.hapticPulse();
        fb.speakPreview(nextPaused
                ? (prefs.isFil() ? "Nakapahinga na ang VolCall" : "VolCall paused")
                : (prefs.isFil() ? "Aktibo na ulit ang VolCall" : "VolCall active"));
        updateTileState();
    }

    private void updateTileState() {
        Tile tile = getQsTile();
        if (tile == null) return;
        Prefs prefs = new Prefs(this);
        boolean paused = prefs.isVolcallPaused();
        tile.setState(paused ? Tile.STATE_INACTIVE : Tile.STATE_ACTIVE);
        tile.setLabel("VolCall");
        if (Build.VERSION.SDK_INT >= 29) {
            tile.setSubtitle(paused
                    ? (prefs.isFil() ? "Naka-pause" : "Paused")
                    : (prefs.isFil() ? "Aktibo" : "Active"));
        }
        tile.updateTile();
    }
}
''')

# 9b. Java Source: BootRebindReceiver.java
write_file(f"{PKG_PATH}/BootRebindReceiver.java", r'''
package com.reybuenaventura.volcall;

import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.provider.Settings;
import android.service.notification.NotificationListenerService;

public class BootRebindReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null) return;
        String action = intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(action)
                && !Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(action)
                && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)) {
            return;
        }
        try {
            String flat = Settings.Secure.getString(context.getContentResolver(), "enabled_notification_listeners");
            if (flat == null || !flat.contains(context.getPackageName())) {
                return;
            }
            ComponentName cn = new ComponentName(context, VolCallNotificationListener.class);
            NotificationListenerService.requestRebind(cn);
            if (!VolCallNotificationListener.isListenerBound()) {
                PackageManager pm = context.getPackageManager();
                pm.setComponentEnabledSetting(cn, PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
                pm.setComponentEnabledSetting(cn, PackageManager.COMPONENT_ENABLED_STATE_ENABLED, PackageManager.DONT_KILL_APP);
                NotificationListenerService.requestRebind(cn);
            }
        } catch (Throwable ignored) {}
    }
}
''')

# 9c. Java Source: VolCallApkProvider.java
write_file(f"{PKG_PATH}/VolCallApkProvider.java", r'''
package com.reybuenaventura.volcall;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;

public class VolCallApkProvider extends ContentProvider {
    public static final String AUTHORITY = "com.reybuenaventura.volcall.apkprovider";
    public static final String APK_FILENAME = "volcall_update.apk";

    public static Uri getUpdateApkUri() {
        return Uri.parse("content://" + AUTHORITY + "/" + APK_FILENAME);
    }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri uri) { return "application/vnd.android.package-archive"; }
    @Override public Uri insert(Uri uri, ContentValues values) { return null; }
    @Override public int delete(Uri uri, String selection, String[] selectionArgs) { return 0; }
    @Override public int update(Uri uri, ContentValues values, String selection, String[] selectionArgs) { return 0; }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] selectionArgs, String sortOrder) {
        if (getContext() == null) return null;
        File f = new File(getContext().getCacheDir(), APK_FILENAME);
        String[] cols = (projection != null && projection.length > 0)
                ? projection
                : new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        MatrixCursor mc = new MatrixCursor(cols);
        Object[] row = new Object[cols.length];
        for (int i = 0; i < cols.length; i++) {
            if (OpenableColumns.DISPLAY_NAME.equals(cols[i])) {
                row[i] = APK_FILENAME;
            } else if (OpenableColumns.SIZE.equals(cols[i])) {
                row[i] = f.exists() ? f.length() : 0L;
            } else {
                row[i] = null;
            }
        }
        mc.addRow(row);
        return mc;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (getContext() == null) throw new FileNotFoundException("Provider context unavailable");
        File f = new File(getContext().getCacheDir(), APK_FILENAME);
        if (!f.exists()) throw new FileNotFoundException("Update APK not found");
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
    }
}
''')

# 9d. Java Source: UpdateChecker.java
write_file(f"{PKG_PATH}/UpdateChecker.java", r'''
package com.reybuenaventura.volcall;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;

public class UpdateChecker {
    public static final String GITHUB_OWNER = "buenaventurarey260-oss";
    public static final String GITHUB_REPO = "volcall";
    public static final String FALLBACK_VERSION = "3.2.3";

    public static String getInstalledVersion(Context ctx) {
        try {
            PackageInfo pi = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
            if (pi != null && pi.versionName != null && !pi.versionName.trim().isEmpty()) {
                return pi.versionName.trim();
            }
        } catch (Throwable ignored) {}
        return FALLBACK_VERSION;
    }

    public static long getInstalledBuild(Context ctx) {
        try {
            PackageInfo pi = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
            if (pi != null) {
                if (Build.VERSION.SDK_INT >= 28) return pi.getLongVersionCode();
                return pi.versionCode;
            }
        } catch (Throwable ignored) {}
        return 24L;
    }
    public static final String RELEASES_WEB_URL = "https://github.com/" + GITHUB_OWNER + "/" + GITHUB_REPO + "/releases/latest";
    private static final String API_URL = "https://api.github.com/repos/" + GITHUB_OWNER + "/" + GITHUB_REPO + "/releases/latest";
    private static final long AUTO_CHECK_COOLDOWN_MS = 3L * 1000L;
    private static final long DISMISS_COOLDOWN_MS = 24L * 60L * 60L * 1000L;
    private static volatile long lastAutoCheckMs = 0L;
    private static volatile boolean isChecking = false;
    private static volatile boolean isDialogShowing = false;
    private static volatile boolean isDownloading = false;
    public static volatile String latestFoundTag = "";

    public static void checkForUpdate(final Activity act, final boolean manual) {
        if (act == null || act.isFinishing() || act.isDestroyed()) return;
        if (isChecking || isDialogShowing || isDownloading) return;
        long now = System.currentTimeMillis();
        if (!manual) {
            if (now - lastAutoCheckMs < AUTO_CHECK_COOLDOWN_MS) return;
            lastAutoCheckMs = now;
        }
        isChecking = true;
        final Prefs prefs = new Prefs(act);
        final boolean fil = prefs.isFil();
        if (manual) {
            Toast.makeText(act, fil ? "Tinitingnan ang bagong update..." : "Checking for updates...", Toast.LENGTH_SHORT).show();
        }
        new Thread(() -> {
            HttpURLConnection conn = null;
            try {
                URL url = new URL(API_URL);
                conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("GET");
                conn.setConnectTimeout(8000);
                conn.setReadTimeout(8000);
                final String curVer = getInstalledVersion(act);
                conn.setRequestProperty("Accept", "application/vnd.github+json");
                conn.setRequestProperty("User-Agent", "VolCall/" + curVer);
                int code = conn.getResponseCode();
                if (code != 200) {
                    if (manual) {
                        act.runOnUiThread(() -> Toast.makeText(act,
                                fil ? "Walang nakitang bagong release sa ngayon." : "No release found yet.",
                                Toast.LENGTH_LONG).show());
                    }
                    return;
                }
                BufferedReader br = new BufferedReader(new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = br.readLine()) != null) sb.append(line);
                br.close();

                JSONObject json = new JSONObject(sb.toString());
                final String tag = json.optString("tag_name", "").trim();
                final String notes = json.optString("body", "").trim();
                String foundApkUrl = "";
                long foundApkSize = -1L;
                JSONArray assets = json.optJSONArray("assets");
                if (assets != null) {
                    for (int i = 0; i < assets.length(); i++) {
                        JSONObject a = assets.optJSONObject(i);
                        if (a != null && a.optString("name", "").toLowerCase(Locale.US).endsWith(".apk")) {
                            foundApkUrl = a.optString("browser_download_url", "");
                            foundApkSize = a.optLong("size", -1L);
                            break;
                        }
                    }
                }
                final String apkUrl = foundApkUrl;
                final long apkSizeBytes = foundApkSize;
                if (compareVersions(tag, curVer) > 0) {
                    latestFoundTag = tag;
                    boolean suppressed = !manual
                            && tag.equalsIgnoreCase(prefs.getDismissedUpdateTag())
                            && (System.currentTimeMillis() - prefs.getDismissedUpdateMs()) < DISMISS_COOLDOWN_MS;
                    if (!suppressed) {
                        act.runOnUiThread(() -> showUpdateDialog(act, fil, curVer, tag, notes, apkUrl, apkSizeBytes));
                    }
                } else {
                    latestFoundTag = "";
                    if (manual) {
                        act.runOnUiThread(() -> Toast.makeText(act,
                                fil ? "Pinakabago na ang VolCall (v" + curVer + ")." : "VolCall is up to date (v" + curVer + ").",
                                Toast.LENGTH_LONG).show());
                    }
                }

            } catch (Throwable t) {
                prefs.setLastError("UpdateCheck: " + t.getClass().getSimpleName());
                if (manual) {
                    act.runOnUiThread(() -> Toast.makeText(act,
                            fil ? "Hindi makakonekta sa update server. I-check ang internet connection." : "Could not connect to the update server. Check your internet connection.",
                            Toast.LENGTH_LONG).show());
                }
            } finally {
                isChecking = false;
                if (conn != null) conn.disconnect();
            }
        }).start();
    }

    private static String formatFileSize(long bytes) {
        if (bytes < 1024L) return bytes + " B";
        double kb = bytes / 1024.0;
        if (kb < 1024.0) {
            return (kb >= 100.0)
                    ? String.format(Locale.US, "%.0f KB", kb)
                    : String.format(Locale.US, "%.1f KB", kb);
        }
        double mb = kb / 1024.0;
        return String.format(Locale.US, "%.2f MB", mb);
    }

    private static void showUpdateDialog(final Activity act, final boolean fil, final String curVer, final String newTag, final String notes, final String apkUrl, final long apkSizeBytes) {
        if (act == null || act.isFinishing() || act.isDestroyed() || isDialogShowing) return;
        isDialogShowing = true;
        String cleanNotes = (notes == null || notes.isEmpty())
                ? (fil ? "May mga bagong improvement at bug fixes." : "Includes new improvements and bug fixes.")
                : notes;
        String sizeStr = apkSizeBytes > 0L ? formatFileSize(apkSizeBytes) : "";
        String sizeLine = sizeStr.isEmpty()
                ? ""
                : ((fil ? "Laki ng Update: " : "Update Size: ") + sizeStr + "\n");
        String msg = (fil ? "Naka-install na Version: v" : "Installed Version: v") + curVer + "\n"
                + (fil ? "Bagong Version: " : "New Version: ") + newTag + "\n"
                + sizeLine + "\n"
                + (fil ? "Mga Bagong Naidagdag:\n" : "What's New:\n") + cleanNotes;
        AlertDialog.Builder b = new AlertDialog.Builder(act)
                .setTitle(fil ? "May Bagong Update!" : "New Update Available!")
                .setMessage(msg)
                .setNegativeButton(fil ? "Mamaya na" : "Later", (d, w) -> new Prefs(act).setDismissedUpdate(newTag, System.currentTimeMillis()));
        if (apkUrl != null && !apkUrl.isEmpty()) {
            b.setPositiveButton(fil ? "I-download at I-install" : "Download & Install", (d, w) -> downloadAndInstall(act, fil, apkUrl, apkSizeBytes, sizeStr));
        } else {
            b.setPositiveButton(fil ? "Buksan ang Download Page" : "Open Download Page", (d, w) -> {
                try { act.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(RELEASES_WEB_URL))); } catch (Throwable ignored) {}
            });
        }
        AlertDialog dlg = b.create();
        dlg.setOnDismissListener(d -> isDialogShowing = false);
        dlg.show();
    }

    private static void downloadAndInstall(final Activity act, final boolean fil, final String apkUrl, final long knownSizeBytes, final String sizeStr) {
        if (isDownloading) return;
        if (Build.VERSION.SDK_INT >= 26 && !act.getPackageManager().canRequestPackageInstalls()) {
            Toast.makeText(act,
                    fil ? "I-allow muna ang Install unknown apps para sa VolCall, tapos subukan ulit." : "Allow Install unknown apps for VolCall first, then try again.",
                    Toast.LENGTH_LONG).show();
            try {
                act.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + act.getPackageName())));
            } catch (Throwable ignored) {}
            return;
        }

        isDownloading = true;
        final AtomicBoolean cancelled = new AtomicBoolean(false);
        float density = act.getResources().getDisplayMetrics().density;
        int padH = Math.round(24 * density);
        int padV = Math.round(16 * density);

        LinearLayout box = new LinearLayout(act);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(padH, padV, padH, padV);

        final TextView tvStatus = new TextView(act);
        String initSize = (sizeStr != null && !sizeStr.isEmpty()) ? (" (0 KB / " + sizeStr + ")") : "";
        String initText = (fil ? "Nagda-download 0%" : "Downloading 0%") + initSize;
        tvStatus.setText(initText);
        tvStatus.setTextSize(15f);
        tvStatus.setPadding(0, 0, 0, Math.round(12 * density));
        tvStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
        box.addView(tvStatus);

        final ProgressBar pb = new ProgressBar(act, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(100);
        pb.setProgress(0);
        pb.setIndeterminate(false);
        box.addView(pb);

        final AlertDialog progDlg = new AlertDialog.Builder(act)
                .setTitle(fil ? "Dina-download ang Update" : "Downloading Update")
                .setView(box)
                .setCancelable(false)
                .setNegativeButton(fil ? "Kanselahin" : "Cancel", (d, w) -> cancelled.set(true))
                .create();
        try {
            if (!act.isFinishing() && !act.isDestroyed()) {
                progDlg.show();
                tvStatus.announceForAccessibility(fil ? "Kinukuha ang bagong bersyon, sero porsyento" : "Downloading 0%");
            }
        } catch (Throwable ignored) {}

        new Thread(() -> {
            HttpURLConnection conn = null;
            File tmpFile = new File(act.getCacheDir(), VolCallApkProvider.APK_FILENAME + ".tmp");
            try {
                URL url = new URL(apkUrl);
                conn = (HttpURLConnection) url.openConnection();
                conn.setInstanceFollowRedirects(true);
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(30000);
                conn.setRequestProperty("User-Agent", "VolCall/" + getInstalledVersion(act));
                int dlCode = conn.getResponseCode();
                if (dlCode != 200) {
                    throw new RuntimeException("HTTP " + dlCode);
                }
                long headerLen = conn.getContentLengthLong();
                final long totalBytes = (headerLen > 0L) ? headerLen : knownSizeBytes;
                final String totalLabel = totalBytes > 0L ? formatFileSize(totalBytes) : "";

                File outFile = new File(act.getCacheDir(), VolCallApkProvider.APK_FILENAME);
                long downloaded = 0L;
                int lastPct = 0;
                int lastAnnouncedPct = 0;
                long lastAnnounceMs = System.currentTimeMillis();

                try (InputStream is = conn.getInputStream(); FileOutputStream fos = new FileOutputStream(tmpFile)) {
                    byte[] buf = new byte[8192];
                    int n;
                    while ((n = is.read(buf)) != -1) {
                        if (cancelled.get()) {
                            break;
                        }
                        fos.write(buf, 0, n);
                        downloaded += n;
                        if (totalBytes > 0L) {
                            int pct = (int) Math.min(99L, (downloaded * 100L) / totalBytes);
                            if (pct > lastPct) {
                                lastPct = pct;
                                long now = System.currentTimeMillis();
                                boolean milestone = (pct >= lastAnnouncedPct + 25)
                                        || ((now - lastAnnounceMs) >= 1500L && pct >= lastAnnouncedPct + 10);
                                if (milestone) {
                                    lastAnnouncedPct = pct;
                                    lastAnnounceMs = now;
                                }
                                final int fPct = pct;
                                final long fDown = downloaded;
                                final boolean fSpeak = milestone;
                                act.runOnUiThread(() -> {
                                    if (act.isFinishing() || act.isDestroyed()) return;
                                    pb.setProgress(fPct);
                                    String txt = (fil ? "Nagda-download " : "Downloading ") + fPct + "% (" + formatFileSize(fDown) + " / " + totalLabel + ")";
                                    tvStatus.setText(txt);
                                    if (fSpeak) {
                                        tvStatus.announceForAccessibility((fil ? "Kinukuha ang bagong bersyon, " : "Downloading ") + fPct + (fil ? " porsyento" : "%"));
                                    }
                                });
                            }
                        } else {
                            long now = System.currentTimeMillis();
                            if ((now - lastAnnounceMs) >= 1200L) {
                                lastAnnounceMs = now;
                                final long fDown = downloaded;
                                act.runOnUiThread(() -> {
                                    if (act.isFinishing() || act.isDestroyed()) return;
                                    pb.setIndeterminate(true);
                                    tvStatus.setText((fil ? "Nagda-download... " : "Downloading... ") + formatFileSize(fDown));
                                });
                            }
                        }
                    }
                }

                if (cancelled.get()) {
                    try { tmpFile.delete(); } catch (Throwable ignored) {}
                    act.runOnUiThread(() -> {
                        try { if (progDlg.isShowing()) progDlg.dismiss(); } catch (Throwable ignored) {}
                        Toast.makeText(act, fil ? "Kinansela ang pag-download." : "Download cancelled.", Toast.LENGTH_SHORT).show();
                    });
                    return;
                }

                if (tmpFile.length() < 30000L) {
                    tmpFile.delete();
                    throw new RuntimeException("Incomplete APK (" + tmpFile.length() + " bytes)");
                }
                if (outFile.exists()) outFile.delete();
                if (!tmpFile.renameTo(outFile)) {
                    throw new RuntimeException("Failed to finalize APK file");
                }

                final long finalLen = outFile.length();
                act.runOnUiThread(() -> {
                    if (act.isFinishing() || act.isDestroyed()) return;
                    pb.setIndeterminate(false);
                    pb.setProgress(100);
                    String doneTxt = (fil ? "Nagda-download 100% (" : "Downloading 100% (") + formatFileSize(finalLen) + ")";
                    tvStatus.setText(doneTxt);
                    tvStatus.announceForAccessibility(fil ? "Tapos na, isandaang porsyento. Binubuksan na ang taga-lagay." : "Downloading 100%. Opening installer.");
                    try { if (progDlg.isShowing()) progDlg.dismiss(); } catch (Throwable ignored) {}
                    try {
                        Intent install = new Intent(Intent.ACTION_VIEW);
                        install.setDataAndType(VolCallApkProvider.getUpdateApkUri(), "application/vnd.android.package-archive");
                        install.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                        act.startActivity(install);
                    } catch (Throwable e) {
                        new Prefs(act).setLastError("InstallLaunch: " + e.getClass().getSimpleName());
                        Toast.makeText(act, fil ? "Hindi mabuksan ang installer." : "Could not open installer.", Toast.LENGTH_LONG).show();
                    }
                });
            } catch (Throwable t) {
                try { if (tmpFile.exists()) tmpFile.delete(); } catch (Throwable ignored) {}
                new Prefs(act).setLastError("ApkDownload: " + t.getClass().getSimpleName());
                act.runOnUiThread(() -> {
                    try { if (progDlg.isShowing()) progDlg.dismiss(); } catch (Throwable ignored) {}
                    Toast.makeText(act,
                            fil ? "Nabigo ang pag-download ng update." : "Failed to download update.",
                            Toast.LENGTH_LONG).show();
                });
            } finally {
                isDownloading = false;
                if (conn != null) conn.disconnect();
            }
        }).start();
    }

    public static int compareVersions(String remote, String local) {
        if (remote == null || remote.isEmpty()) return 0;
        try {
            String[] rParts = remote.replaceAll("^[^0-9]+", "").split("[^0-9.]");
            String[] lParts = (local == null ? "0" : local).replaceAll("^[^0-9]+", "").split("[^0-9.]");
            String r = rParts.length > 0 ? rParts[0] : "0";
            String l = lParts.length > 0 ? lParts[0] : "0";
            String[] rp = r.split("\\.");
            String[] lp = l.split("\\.");
            int len = Math.max(rp.length, lp.length);
            for (int i = 0; i < len; i++) {
                int rv = i < rp.length && !rp[i].isEmpty() ? Integer.parseInt(rp[i]) : 0;
                int lv = i < lp.length && !lp[i].isEmpty() ? Integer.parseInt(lp[i]) : 0;
                if (rv != lv) return Integer.compare(rv, lv);
            }
            return 0;
        } catch (Throwable ignored) {
            return 0;
        }
    }
}
''')

# 10. Java Source: MainActivity.java
write_file(f"{PKG_PATH}/MainActivity.java", r'''
package com.reybuenaventura.volcall;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.Settings;
import android.service.notification.NotificationListenerService;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.window.OnBackInvokedDispatcher;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final int REQ_RUNTIME_PERMS = 101;
    private static final int REQ_EXPORT_JSON = 201;
    private static final int REQ_IMPORT_JSON = 202;
    private static final int REQ_PICK_TEST_RINGTONE = 203;
    private String pendingRingtoneAppKey = "";

    private static final int SCREEN_WELCOME = 0;
    private static final int SCREEN_SETUP = 1;
    private static final int SCREEN_HOME = 2;
    private static final int SCREEN_SETTINGS = 3;
    private static final int SCREEN_VOICE = 4;
    private static final int SCREEN_SMART_CALLS = 5;
    private static final int SCREEN_HOW_TO = 6;
    private static final int SCREEN_FAQ = 7;

    private Prefs prefs;
    private FeedbackManager feedback;
    private CallStateHub hub;
    private int currentScreen = SCREEN_HOME;
    private int setupReturnScreen = SCREEN_HOME;

    private TextView liveTestLabelView = null;
    private Switch liveTestSwitchView = null;
    private ScrollView currentScrollView = null;
    private int lastRenderedScreen = -1;
    private boolean darkTheme = false;
    private boolean guidedPermFlow = false;
    private int guidedPromptedMask = 0; // bit 1=battery, 2=acc, 4=notif
    private int cBg, cCard, cText, cSub, cAccent, cOnAccent, cAccentBg, cGreen, cGreenBg, cWarn, cWarnBg, cStroke;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = new Prefs(this);
        feedback = FeedbackManager.get(this);
        hub = CallStateHub.get();

        currentScreen = prefs.isSetupDone() ? SCREEN_HOME : SCREEN_WELCOME;
        if (Build.VERSION.SDK_INT >= 33) {
            try {
                getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                        OnBackInvokedDispatcher.PRIORITY_DEFAULT,
                        this::handleBackNavigation
                );
            } catch (Throwable ignored) {}
        }
        hub.setLiveTestUiRefreshCallback(() -> {
            if (liveTestLabelView != null) {
                if (hub.liveTestMode) {
                    liveTestLabelView.setVisibility(View.VISIBLE);
                    if (!hub.liveTestStatus.isEmpty()) {
                        liveTestLabelView.setText(hub.liveTestStatus);
                    }
                } else {
                    liveTestLabelView.setVisibility(View.GONE);
                }
            }
            if (liveTestSwitchView != null && liveTestSwitchView.isChecked() != hub.liveTestMode) {
                liveTestSwitchView.setChecked(hub.liveTestMode);
            }
        });
        renderScreen(false);
    }

    @Override
    protected void onResume() {
        super.onResume();
        tryRequestListenerRebind();
        VolCallAccessibilityService.ensureTelephonyRegistered();
        if (guidedPermFlow) {
            if (advanceGuidedSpecialPermissions()) {
                return;
            }
            guidedPermFlow = false;
            if (!prefs.isSetupDone()) {
                prefs.setSetupDone(true); prefs.setLastSeenVersion(UpdateChecker.getInstalledVersion(this));
                currentScreen = SCREEN_HOME;
            }
        }
        renderScreen(false);
        if (prefs.isSetupDone()) {
            String curVer = UpdateChecker.getInstalledVersion(this);
            String seenVer = prefs.getLastSeenVersion();
            if (!curVer.equals(seenVer)) {
                prefs.setLastSeenVersion(curVer);
                if (!isFinishing() && !isDestroyed()) {
                    new AlertDialog.Builder(this)
                            .setTitle(t("VolCall Updated to v" + curVer, "Na-update na ang VolCall sa v" + curVer))
                            .setMessage(t(
                                    "You are now running VolCall v" + curVer + ":\n"
                                    + "• Voice vs. Video Call & Group Call GC Name Announcements\n"
                                    + "• Auto-Mute on Answer (VoIP) & Silence Group Calls\n"
                                    + "• VoIP Auto-Decline List & Local Recent Calls Log\n"
                                    + "• 50 Selectable Battery & Charger Tones (Charge, Full, Unplug & Low)\n"
                                    + "• 10 Languages/Accents + 20-Voice Talking Clock (5-60 min)\n"
                                    + "• Fast/Slow Charger, Headset Alert & TalkBack Status Button",
                                    "Gamit mo na ngayon ang VolCall v" + curVer + ":\n"
                                    + "• 10 Wika/Tono + Orasan na may 20 May Pangalang Boses (5-60 min)\n"
                                    + "• Mabilis/Mabagal na Karga, Babala sa Pantenga at Estado\n"
                                    + "• 50 Mapipiliang Tunog sa Baterya at Karga\n"
                                    + "• Laki ng Update, Live 0%-100% at Purong Filipino na Boses\n"
                                    + "• Mas Pulidong Suporta sa TalkBack at Mga Tawag"))
                            .setPositiveButton(t("OK", "OK"), null)
                            .show();
                }
            }
            if (prefs.isAutoCheckUpdatesEnabled()) {
                UpdateChecker.checkForUpdate(this, false);
            }
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        VolCallAccessibilityService.ensureTelephonyRegistered();
        if (guidedPermFlow) {
            if (advanceGuidedSpecialPermissions()) {
                return;
            }
            guidedPermFlow = false;
            if (!prefs.isSetupDone()) {
                prefs.setSetupDone(true); prefs.setLastSeenVersion(UpdateChecker.getInstalledVersion(this));
                currentScreen = SCREEN_HOME;
            }
        }
        renderScreen(false);
    }

    private void startGuidedPermissionFlow() {
        guidedPermFlow = true;
        guidedPromptedMask = 0;
        List<String> missingRuntime = new ArrayList<>();
        if (!hasPerm(Manifest.permission.READ_PHONE_STATE)) missingRuntime.add(Manifest.permission.READ_PHONE_STATE);
        if (!hasPerm(Manifest.permission.ANSWER_PHONE_CALLS)) missingRuntime.add(Manifest.permission.ANSWER_PHONE_CALLS);
        if (!hasPerm(Manifest.permission.READ_CONTACTS)) missingRuntime.add(Manifest.permission.READ_CONTACTS);
        if (Build.VERSION.SDK_INT >= 33 && !hasPerm(Manifest.permission.POST_NOTIFICATIONS)) {
            missingRuntime.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        if (!missingRuntime.isEmpty()) {
            requestPermissions(missingRuntime.toArray(new String[0]), REQ_RUNTIME_PERMS);
            return;
        }
        if (!advanceGuidedSpecialPermissions()) {
            guidedPermFlow = false;
            prefs.setSetupDone(true); prefs.setLastSeenVersion(UpdateChecker.getInstalledVersion(this));
            switchScreen(SCREEN_HOME);
        }
    }

    private boolean advanceGuidedSpecialPermissions() {
        if (!isBatteryUnrestricted() && (guidedPromptedMask & 1) == 0) {
            guidedPromptedMask |= 1;
            Toast.makeText(this, t("Allow Unrestricted Battery", "I-allow ang Unrestricted Battery"), Toast.LENGTH_SHORT).show();
            openBatteryOptimization();
            return true;
        }
        if (!VolCallAccessibilityService.isRunning() && (guidedPromptedMask & 2) == 0) {
            guidedPromptedMask |= 2;
            Toast.makeText(this, t("Turn on VolCall in Accessibility", "I-on ang VolCall sa Accessibility"), Toast.LENGTH_LONG).show();
            safeStartActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            return true;
        }
        if (!isNotificationAccessEnabled() && (guidedPromptedMask & 4) == 0) {
            guidedPromptedMask |= 4;
            Toast.makeText(this, t("Allow VolCall Notification Access", "I-allow ang Notification Access ng VolCall"), Toast.LENGTH_LONG).show();
            safeStartActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));
            return true;
        }
        return false;
    }

    @Override
    protected void onStop() {
        super.onStop();
        PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
        if (hub.liveTestMode && (pm == null || !pm.isInteractive() || !isChangingConfigurations())) {
            hub.setLiveTestMode(this, false);
        }
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        hub.setLiveTestUiRefreshCallback(null);
    }

    private void switchScreen(int screen) {
        currentScreen = screen;
        renderScreen(true);
    }

    private void openPermissionsFrom(int returnScreen) {
        setupReturnScreen = returnScreen;
        switchScreen(SCREEN_SETUP);
    }

    private void tryRequestListenerRebind() {
        if (isNotificationAccessEnabled()) {
            try {
                NotificationListenerService.requestRebind(new ComponentName(this, VolCallNotificationListener.class));
            } catch (Throwable ignored) {}
        }
    }

    private void resolveThemeColors() {
        int mode = prefs.getThemeMode();
        boolean dark;
        if (mode == 2) dark = true;
        else if (mode == 1) dark = false;
        else {
            int ui = getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
            dark = (ui == Configuration.UI_MODE_NIGHT_YES);
        }

        // Material 3 Expressive palette (4.5:1+ WCAG AA) with Android 12+ Material You Dynamic Color
        boolean useDyn = Build.VERSION.SDK_INT >= 31 && prefs.isDynamicColorEnabled();
        darkTheme = dark;
        if (dark) {
            cBg = Color.parseColor("#0F1217");
            cCard = Color.parseColor("#1A1F29");
            cText = Color.parseColor("#F8FAFC");
            cSub = Color.parseColor("#B0BEC5");
            cAccent = Color.parseColor("#60A5FA");
            cOnAccent = Color.parseColor("#0B192C");
            cAccentBg = Color.parseColor("#1E293B");
            cGreen = Color.parseColor("#4ADE80");
            cGreenBg = Color.parseColor("#132A1E");
            cWarn = Color.parseColor("#FBBF24");
            cWarnBg = Color.parseColor("#2E220D");
            cStroke = Color.parseColor("#2E3748");
            if (useDyn) {
                try {
                    cBg = getColor(android.R.color.system_neutral1_900);
                    cCard = getColor(android.R.color.system_neutral1_800);
                    cText = getColor(android.R.color.system_neutral1_50);
                    cSub = getColor(android.R.color.system_neutral2_200);
                    cAccent = getColor(android.R.color.system_accent1_200);
                    cOnAccent = getColor(android.R.color.system_accent1_900);
                    cAccentBg = getColor(android.R.color.system_accent2_800);
                    cStroke = getColor(android.R.color.system_neutral2_700);
                } catch (Throwable ignored) {}
            }
        } else {
            cBg = Color.parseColor("#F3F6FA");
            cCard = Color.parseColor("#FFFFFF");
            cText = Color.parseColor("#0F172A");
            cSub = Color.parseColor("#334155");
            cAccent = Color.parseColor("#1D4ED8");
            cOnAccent = Color.WHITE;
            cAccentBg = Color.parseColor("#DBEAFE");
            cGreen = Color.parseColor("#15803D");
            cGreenBg = Color.parseColor("#DCFCE7");
            cWarn = Color.parseColor("#B45309");
            cWarnBg = Color.parseColor("#FEF3C7");
            cStroke = Color.parseColor("#D8E1EC");
            if (useDyn) {
                try {
                    cBg = getColor(android.R.color.system_neutral1_50);
                    cCard = getColor(android.R.color.system_neutral1_0);
                    cText = getColor(android.R.color.system_neutral1_900);
                    cSub = getColor(android.R.color.system_neutral2_700);
                    cAccent = getColor(android.R.color.system_accent1_600);
                    cOnAccent = Color.WHITE;
                    cAccentBg = getColor(android.R.color.system_accent1_100);
                    cStroke = getColor(android.R.color.system_neutral2_200);
                } catch (Throwable ignored) {}
            }
        }
        if (Build.VERSION.SDK_INT >= 30 && getWindow() != null) {
            try {
                WindowInsetsController wic = getWindow().getInsetsController();
                if (wic != null) {
                    int flags = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                            | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                    wic.setSystemBarsAppearance(dark ? 0 : flags, flags);
                }
            } catch (Throwable ignored) {}
        }
    }

    private String t(String en, String fil) {
        return prefs.isFil() ? fil : en;
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private String getScreenAnnouncementTitle() {
        if (currentScreen == SCREEN_WELCOME) return t("Welcome to VolCall", "Maligayang pagdating sa VolCall");
        if (currentScreen == SCREEN_SETUP) return t("Permissions", "Mga Permission");
        if (currentScreen == SCREEN_SETTINGS) return t("Settings", "Settings");
        if (currentScreen == SCREEN_VOICE) return t("Voice and Announcer", "Boses at Announcer");
        if (currentScreen == SCREEN_SMART_CALLS) return t("Smart Call Features", "Smart Call Features");
        if (currentScreen == SCREEN_HOW_TO) return t("How to Use", "Paano Gamitin");
        if (currentScreen == SCREEN_FAQ) return t("Frequently Asked Questions", "Mga Madalas Itanong");
        return t("VolCall Home", "VolCall Home");
    }

    private void renderScreen(boolean announce) {
        final int keepScrollY = (!announce && currentScrollView != null && lastRenderedScreen == currentScreen)
                ? currentScrollView.getScrollY() : 0;
        lastRenderedScreen = currentScreen;
        resolveThemeColors();
        liveTestLabelView = null;
        liveTestSwitchView = null;

        final LinearLayout shell = new LinearLayout(this);
        shell.setOrientation(LinearLayout.VERTICAL);
        shell.setBackgroundColor(cBg);

        final LinearLayout topBarWrap = new LinearLayout(this);
        topBarWrap.setOrientation(LinearLayout.VERTICAL);
        topBarWrap.setBackgroundColor(cBg);
        topBarWrap.setGravity(Gravity.CENTER_HORIZONTAL);
        buildStickyTopBar(topBarWrap);

        final ScrollView sv = new ScrollView(this);
        currentScrollView = sv;
        sv.setBackgroundColor(cBg);
        sv.setClipToPadding(false);

        final FrameLayout centerWrap = new FrameLayout(this);
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        final int padH = dp(16), padTopBase = dp(10), padBotBase = dp(28);
        root.setPadding(padH, padTopBase, padH, padBotBase);
        int screenW = getResources().getDisplayMetrics().widthPixels;
        int maxColW = Math.min(screenW, dp(600));
        FrameLayout.LayoutParams colLp = new FrameLayout.LayoutParams(maxColW, ViewGroup.LayoutParams.WRAP_CONTENT);
        colLp.gravity = Gravity.CENTER_HORIZONTAL;
        centerWrap.addView(root, colLp);
        sv.addView(centerWrap, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        if (topBarWrap.getChildCount() > 0) {
            shell.addView(topBarWrap, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            addRowDivider(shell);
        }
        shell.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // Android 15-17 Edge-to-Edge WindowInsets protection (status bar, display cutout, nav bar)
        shell.setOnApplyWindowInsetsListener((v, insets) -> {
            int top = 0, bottom = 0, left = 0, right = 0;
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets sys = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                top = sys.top;
                bottom = sys.bottom;
                left = sys.left;
                right = sys.right;
            } else {
                top = insets.getSystemWindowInsetTop();
                bottom = insets.getSystemWindowInsetBottom();
                left = insets.getSystemWindowInsetLeft();
                right = insets.getSystemWindowInsetRight();
            }
            if (topBarWrap.getChildCount() > 0) {
                topBarWrap.setPadding(left, top, right, 0);
                root.setPadding(padH + left, padTopBase, padH + right, padBotBase + bottom);
            } else {
                root.setPadding(padH + left, dp(20) + top, padH + right, padBotBase + bottom);
            }
            return insets;
        });

        if (currentScreen == SCREEN_WELCOME) buildWelcome(root);
        else if (currentScreen == SCREEN_SETUP) buildSetup(root);
        else if (currentScreen == SCREEN_SETTINGS) buildSettings(root);
        else if (currentScreen == SCREEN_VOICE) buildVoiceSettings(root);
        else if (currentScreen == SCREEN_SMART_CALLS) buildSmartCallSettings(root);
        else if (currentScreen == SCREEN_HOW_TO) buildHowTo(root);
        else if (currentScreen == SCREEN_FAQ) buildFaq(root);
        else buildHome(root);

        setContentView(shell);
        if (keepScrollY > 0) {
            sv.post(() -> sv.scrollTo(0, keepScrollY));
        }
        final String pageTitle = getScreenAnnouncementTitle();
        setTitle(pageTitle);
        if (announce) {
            root.setAlpha(0.92f);
            root.animate().alpha(1f).setDuration(140L).start();
            root.post(() -> root.announceForAccessibility(pageTitle));
        }
    }

    // ==================== Welcome Screen ====================

    private void buildWelcome(LinearLayout root) {
        LinearLayout card = makeCard(root);
        ImageView heroIcon = new ImageView(this);
        try {
            heroIcon.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        } catch (Throwable ignored) {}
        heroIcon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        LinearLayout.LayoutParams lpIcon = new LinearLayout.LayoutParams(dp(56), dp(56));
        lpIcon.bottomMargin = dp(12);
        card.addView(heroIcon, lpIcon);

        TextView title = new TextView(this);
        title.setText("VolCall");
        title.setTextColor(cText);
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setAccessibilityHeading(true);
        card.addView(title);

        addSub(card, t(
                "Control SIM and VoIP calls with Raise to Ear, Volume buttons, and Power button.",
                "Kontrolin ang SIM at VoIP calls gamit ang Pagdikit sa Tenga, Volume buttons, at Power button."
        ));

        addSpacer(card, 18);
        card.addView(makePrimaryButton(t("Get Started", "Simulan"), v -> startGuidedPermissionFlow()));
    }

    // ==================== Home Screen (Ultra-Clean, Title-Only Switches) ====================

    private void buildHome(LinearLayout root) {
        boolean accOk = VolCallAccessibilityService.isRunning();
        boolean notifOk = isNotificationAccessEnabled();
        boolean ready = accOk && notifOk;
        boolean paused = prefs.isVolcallPaused();
        boolean okActive = ready && !paused;
        LinearLayout hero = makeTintedCard(root, okActive ? cGreenBg : cWarnBg, okActive ? cGreen : cWarn);
        String badgeLabel = !ready
                ? t("Service Alert", "Babala sa Serbisyo")
                : (paused ? t("VolCall Paused", "Naka-pause ang VolCall") : t("VolCall Active", "Aktibo ang VolCall"));
        TextView statusBadge = makeStatusPill(badgeLabel, okActive ? cGreen : cWarn, cCard);
        hero.addView(statusBadge);

        String homeVer = UpdateChecker.getInstalledVersion(this);
        String newTag = UpdateChecker.latestFoundTag;
        String verLine = (newTag != null && !newTag.isEmpty())
                ? t("Version " + homeVer + " • New update available (" + newTag + ")", "Bersyon " + homeVer + " • May bagong update (" + newTag + ")")
                : t("Version " + homeVer + " • Tap to check updates", "Bersyon " + homeVer + " • I-tap para mag-check ng update");
        TextView tvHomeVer = new TextView(this);
        tvHomeVer.setText(verLine);
        tvHomeVer.setTextColor((newTag != null && !newTag.isEmpty()) ? cAccent : cSub);
        tvHomeVer.setTextSize(13);
        tvHomeVer.setPadding(0, dp(6), 0, dp(2));
        tvHomeVer.setOnClickListener(v -> UpdateChecker.checkForUpdate(this, true));
        hero.addView(tvHomeVer);

        if (!ready) {
            String missing = (!accOk && !notifOk)
                    ? "Accessibility, Notification Access"
                    : (!accOk ? "Accessibility" : "Notification Access");
            addSub(hero, t("Off: " + missing, "Naka-off: " + missing));
        } else if (paused) {
            addSub(hero, t("Announcer & Auto-Answer paused", "Naka-pause ang Announcer at Auto-Answer"));
        }

        addSpacer(hero, 10);
        LinearLayout heroBtns = new LinearLayout(this);
        heroBtns.setOrientation(LinearLayout.HORIZONTAL);
        Button btnPause = makeSmallButton(
                paused ? t("Resume", "Ituloy") : t("Pause", "I-pause"),
                v -> {
                    prefs.setVolcallPaused(!prefs.isVolcallPaused());
                    feedback.hapticPulse();
                    renderScreen(false);
                });
        Button btnRebind = makeSmallButton(t("Refresh", "I-refresh"), v -> {
            tryRequestListenerRebind();
            VolCallAccessibilityService.ensureTelephonyRegistered();
            VolCallNotificationListener.reconcileActiveNotifications();
            Toast.makeText(this, t("Refreshed", "Na-refresh na"), Toast.LENGTH_SHORT).show();
            renderScreen(false);
        });
        Button btnReadStatus = makeSmallButton(t("Status", "Estado"), v -> speakSetupStatusSummary());
        Button[] hBtns;
        if (countGrantedPermissions() < 7) {
            Button btnSetup = makeSmallButton(t("Permissions", "Permissions"), v -> openPermissionsFrom(SCREEN_HOME));
            hBtns = new Button[]{btnPause, btnSetup, btnReadStatus, btnRebind};
        } else {
            hBtns = new Button[]{btnPause, btnReadStatus, btnRebind};
        }
        for (int i = 0; i < hBtns.length; i++) {
            hBtns[i].setSingleLine(true);
            hBtns[i].setEllipsize(TextUtils.TruncateAt.END);
            hBtns[i].setPadding(dp(8), dp(10), dp(8), dp(10));
            LinearLayout.LayoutParams lpEq = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            if (i < hBtns.length - 1) lpEq.rightMargin = dp(6);
            heroBtns.addView(hBtns[i], lpEq);
        }
        hero.addView(heroBtns);

        LinearLayout ctrlCard = makeCard(root);
        addSectionHeading(ctrlCard, t("Call Controls", "Kontrol sa Tawag"));
        addTitleSwitchRow(ctrlCard, t("Raise to Ear", "Idikit sa Tenga"), prefs.isRaiseToEarEnabled(), v -> prefs.setRaiseToEarEnabled(v), true);
        addTitleSwitchRow(ctrlCard, t("Volume Up", "Volume Up"), prefs.isVolUpEnabled(), v -> prefs.setVolUpEnabled(v), true);
        addTitleSwitchRow(ctrlCard, t("Volume Down", "Volume Down"), prefs.isVolDownEnabled(), v -> prefs.setVolDownEnabled(v), true);
        addTitleSwitchRow(ctrlCard, t("Power Button", "Power Button"), prefs.isPowerVoipEndEnabled(), v -> prefs.setPowerVoipEndEnabled(v), true);
        addTitleSwitchRow(ctrlCard, t("Volume Combo", "Volume Combo"), prefs.isComboDeclineEnabled(), v -> prefs.setComboDeclineEnabled(v), false);

        LinearLayout fbCard = makeCard(root);
        addSectionHeading(fbCard, t("Announcer & Feedback", "Announcer at Feedback"));
        addTitleSwitchRow(fbCard, t("Caller Announcer", "Caller Announcer"), prefs.isAnnouncerEnabled(), v -> prefs.setAnnouncerEnabled(v), true);
        addTitleSwitchRow(fbCard, t("Voice Feedback", "Boses na Feedback"), prefs.isVoiceFeedbackEnabled(), v -> prefs.setVoiceFeedbackEnabled(v), true);
        addTitleSwitchRow(fbCard, t("Haptic Feedback", "Haptic Vibration"), prefs.isHapticEnabled(), v -> prefs.setHapticEnabled(v), false);
    }

    // ==================== Settings Screen (Compact, Material 3 Hierarchy) ====================

    private void buildSettings(LinearLayout root) {
        // 1. Appearance & Language
        LinearLayout genCard = makeCard(root);
        addSectionHeading(genCard, t("Appearance & Language", "Hitsura at Wika"));
        String[] themes = {t("System Default", "System Default"), t("Light", "Light"), t("Dark", "Dark")};
        int curTheme = Math.max(0, Math.min(2, prefs.getThemeMode()));
        addActionRow(genCard, t("Theme", "Tema"), themes[curTheme], v -> {
            new AlertDialog.Builder(this)
                    .setTitle(t("Theme", "Tema"))
                    .setSingleChoiceItems(themes, curTheme, (d, which) -> {
                        prefs.setThemeMode(which);
                        d.dismiss();
                        renderScreen(false);
                    })
                    .setNegativeButton(t("Cancel", "Kanselahin"), null)
                    .show();
        }, true);

        String[] langs = Prefs.LANG_LABELS;
        int curLangIdx = Prefs.getLangIndex(prefs.getLanguage());
        boolean showDyn = Build.VERSION.SDK_INT >= 31;
        addActionRow(genCard, t("Language", "Wika"), Prefs.getLangDisplayName(prefs.getLanguage()), v -> {
            new AlertDialog.Builder(this)
                    .setTitle(t("Language", "Wika"))
                    .setSingleChoiceItems(langs, curLangIdx, (d, which) -> {
                        prefs.setLanguage(Prefs.LANG_CODES[which]);
                        feedback.reinitIfEngineChanged();
                        d.dismiss();
                        renderScreen(false);
                    })
                    .setNegativeButton(t("Cancel", "Kanselahin"), null)
                    .show();
        }, showDyn);

        if (showDyn) {
            addTitleSwitchRow(genCard, t("Dynamic Color", "Dynamic Color"), prefs.isDynamicColorEnabled(), v -> {
                prefs.setDynamicColorEnabled(v);
                renderScreen(false);
            }, false);
        }

        // 2. Call & Voice (Dedicated subscreens keep Settings clean and TalkBack concise)
        LinearLayout cvCard = makeCard(root);
        addSectionHeading(cvCard, t("Call & Voice", "Tawag at Boses"));
        addActionRow(cvCard, t("Smart Call Features", "Smart Call Features"), null, v -> switchScreen(SCREEN_SMART_CALLS), true);
        addActionRow(cvCard, t("Voice & Announcer", "Boses at Announcer"), null, v -> switchScreen(SCREEN_VOICE), false);

        // 3. System & Testing
        LinearLayout sysCard = makeCard(root);
        addSectionHeading(sysCard, t("System & Testing", "System at Pagsubok"));
        addActionRow(sysCard, t("Permissions", "Permissions"),
                null,
                v -> openPermissionsFrom(SCREEN_SETTINGS), true);
        addActionRow(sysCard, t("SIM Power End Call", "SIM Power End Call"), null,
                v -> safeStartActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)), true);
        addActionRow(sysCard, t("App Info", "App Info"), null, v -> openAppInfo(), true);

        // Live Test Mode (in-place toggle so TalkBack focus stays here!)
        liveTestLabelView = new TextView(this);
        liveTestLabelView.setTextColor(cAccent);
        liveTestLabelView.setTextSize(14);
        liveTestLabelView.setTypeface(Typeface.DEFAULT_BOLD);
        liveTestLabelView.setPadding(0, dp(4), 0, dp(6));
        liveTestLabelView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        liveTestLabelView.setText(hub.liveTestStatus.isEmpty()
                ? t("Press Volume, Power, Headset button, or raise to ear", "Pindutin ang Volume, Power, Headset button, o idikit sa tenga")
                : hub.liveTestStatus);
        liveTestLabelView.setVisibility(hub.liveTestMode ? View.VISIBLE : View.GONE);

        liveTestSwitchView = addTitleSwitchRow(sysCard, t("Live Test Mode", "Live Test Mode"), hub.liveTestMode, checked -> {
            hub.setLiveTestMode(this, checked);
            if (checked) {
                String msg = t("Press Volume, Power, Headset button, or raise to ear", "Pindutin ang Volume, Power, Headset button, o idikit sa tenga");
                hub.postLiveTestMessage(msg);
                liveTestLabelView.setText(msg);
                liveTestLabelView.setVisibility(View.VISIBLE);
            } else {
                liveTestLabelView.setVisibility(View.GONE);
            }
        }, false);
        sysCard.addView(liveTestLabelView);
        addRowDivider(sysCard);
        addActionRow(sysCard,
                t("Simulate Incoming Call (All Apps)", "Subukan ang Papasok na Tawag (Lahat ng Apps)"),
                t("Built-in / Custom ringtone + Audio Ducking + Announcer", "Built-in / Custom na ringtone + Audio Ducking + Announcer"),
                v -> showSimulateCallPicker(), true);
        addActionRow(sysCard,
                t("Custom Test Ringtones (Per App)", "Custom na Ringtone sa Test (Bawat App)"),
                t("Pick your own audio file for SIM, Messenger, WhatsApp, Telegram, Viber, TikTok",
                  "Pumili ng sariling audio file para sa SIM, Messenger, WhatsApp, Telegram, Viber, TikTok"),
                v -> showCustomTestRingtonesDialog(), true);
        addActionRow(sysCard,
                t("Stop Simulated Ring", "Ihinto ang Test Ringtone"),
                null,
                v -> {
                    feedback.stopSimulatedIncomingCall();
                    Toast.makeText(this, t("Test ringtone stopped", "Nahinto na ang test ringtone"), Toast.LENGTH_SHORT).show();
                }, false);

        // 3. Help
        LinearLayout helpCard = makeCard(root);
        addSectionHeading(helpCard, t("Help", "Tulong"));
        addActionRow(helpCard, t("How to Use", "Paano Gamitin"), null, v -> switchScreen(SCREEN_HOW_TO), true);
        addActionRow(helpCard, t("FAQ", "FAQ"), null, v -> switchScreen(SCREEN_FAQ), false);

        // 4. Backup & Reset (no .json in labels)
        LinearLayout dataCard = makeCard(root);
        addSectionHeading(dataCard, t("Backup & Reset", "Backup at Reset"));
        addActionRow(dataCard, t("Import Settings", "I-import ang Settings"), null, v -> launchImportJson(), true);
        addActionRow(dataCard, t("Export Settings", "I-export ang Settings"), null, v -> launchExportJson(), true);
        addActionRow(dataCard, t("Reset to Default", "I-reset sa Default"), null, v -> {
            new AlertDialog.Builder(this)
                    .setTitle(t("Reset to Default?", "I-reset sa Default?"))
                    .setMessage(t("Restore all VolCall settings to defaults?", "Ibalik ang lahat ng VolCall settings sa default?"))
                    .setPositiveButton(t("Reset", "I-reset"), (d, w) -> {
                        prefs.resetDefaults();
                        feedback.reinitIfEngineChanged();
                        renderScreen(false);
                    })
                    .setNegativeButton(t("Cancel", "Kanselahin"), null)
                    .show();
        }, false);

        // 5. About & Developer (Style B)
        LinearLayout aboutCard = makeCard(root);
        addSectionHeading(aboutCard, t("About", "Tungkol sa App"));

        LinearLayout devHeader = new LinearLayout(this);
        devHeader.setOrientation(LinearLayout.HORIZONTAL);
        devHeader.setGravity(Gravity.CENTER_VERTICAL);
        devHeader.setPadding(0, dp(4), 0, dp(10));
        devHeader.setFocusable(true);
        final String appVer = UpdateChecker.getInstalledVersion(this);
        devHeader.setContentDescription(t("VolCall, Version " + appVer + ", Developer: Rey Buenaventura", "VolCall, Bersyon " + appVer + ", Developer: Rey Buenaventura"));

        ImageView iconView = new ImageView(this);
        try {
            Drawable appIcon = getApplicationInfo().loadIcon(getPackageManager());
            iconView.setImageDrawable(appIcon);
        } catch (Throwable ignored) {}
        iconView.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        LinearLayout.LayoutParams lpIcon = new LinearLayout.LayoutParams(dp(44), dp(44));
        lpIcon.rightMargin = dp(12);
        devHeader.addView(iconView, lpIcon);

        LinearLayout devInfo = new LinearLayout(this);
        devInfo.setOrientation(LinearLayout.VERTICAL);
        TextView tvApp = new TextView(this);
        tvApp.setText(t("VolCall, Version " + appVer, "VolCall, Bersyon " + appVer));
        tvApp.setTextColor(cText);
        tvApp.setTextSize(16);
        tvApp.setTypeface(Typeface.DEFAULT_BOLD);
        tvApp.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        devInfo.addView(tvApp);

        TextView tvDev = new TextView(this);
        tvDev.setText("Developed by Rey Buenaventura");
        tvDev.setTextColor(cSub);
        tvDev.setTextSize(14);
        tvDev.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        devInfo.addView(tvDev);

        devHeader.setContentDescription(t(
                "VolCall, Version " + appVer + ", Developed by Rey Buenaventura",
                "VolCall, Bersyon " + appVer + ", Developed by Rey Buenaventura"));

        devHeader.addView(devInfo, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        aboutCard.addView(devHeader);

        addRowDivider(aboutCard);
        addActionRow(aboutCard,
                t("Check for Updates", "Tingnan ang mga Update"),
                t("Version " + appVer, "Bersyon " + appVer),
                v -> UpdateChecker.checkForUpdate(this, true), true);
        addTitleSwitchRow(aboutCard,
                t("Auto-Check Updates on Open", "Kusang Mag-check ng Update Pagbukas"),
                prefs.isAutoCheckUpdatesEnabled(),
                v -> prefs.setAutoCheckUpdatesEnabled(v), true);
        addActionRow(aboutCard,
                t("Share App", "I-share ang App"),
                t("Share official download link", "I-share ang opisyal na download link"),
                v -> shareAppLink(), true);
        addActionRow(aboutCard,
                t("For suggestions, comments, and questions", "Para sa mga suhestiyon, komento, at tanong"),
                t("Open in Telegram", "Buksan sa Telegram"),
                v -> openTelegramLink(), true);
        addActionRow(aboutCard,
                t("Copy Support Info", "Kopyahin ang Support Info"),
                t("Device, service status & last error", "Device, status at huling error"),
                v -> copySupportInfo(), false);
    }

    private void shareAppLink() {
        try {
            Intent share = new Intent(Intent.ACTION_SEND);
            share.setType("text/plain");
            share.putExtra(Intent.EXTRA_SUBJECT, "VolCall v" + UpdateChecker.getInstalledVersion(this));
            share.putExtra(Intent.EXTRA_TEXT, t(
                    "Download VolCall (Hardware & Sensor Call Controller for Android): " + UpdateChecker.RELEASES_WEB_URL,
                    "I-download ang VolCall (Hardware at Sensor Call Controller para sa Android): " + UpdateChecker.RELEASES_WEB_URL));
            startActivity(Intent.createChooser(share, t("Share VolCall", "I-share ang VolCall")));
        } catch (Throwable ignored) {}
    }

    private void showCustomTestRingtonesDialog() {
        final String[] labels = {"SIM", "Messenger", "Telegram", "WhatsApp", "Viber", "TikTok"};
        final String[] keys = {"sim", "messenger", "telegram", "whatsapp", "viber", "tiktok"};
        String[] display = new String[labels.length];
        for (int i = 0; i < labels.length; i++) {
            boolean hasCustom = !prefs.getCustomTestRingtone(keys[i]).isEmpty();
            display[i] = labels[i] + " — " + (hasCustom
                    ? t("Custom Audio", "Sariling Ringtone")
                    : t("Built-in", "Default / Built-in"));
        }
        new AlertDialog.Builder(this)
                .setTitle(t("Custom Test Ringtones", "Custom na Ringtone sa Test"))
                .setItems(display, (d, which) -> {
                    final String appLabel = labels[which];
                    final String appKey = keys[which];
                    boolean hasCustom = !prefs.getCustomTestRingtone(appKey).isEmpty();
                    AlertDialog.Builder b = new AlertDialog.Builder(this)
                            .setTitle(appLabel + " " + t("Ringtone", "Ringtone"))
                            .setPositiveButton(t("Choose Audio File", "Pumili ng Audio File"), (d2, w2) -> {
                                pendingRingtoneAppKey = appKey;
                                try {
                                    Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                                    intent.setType("audio/*");
                                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
                                    startActivityForResult(intent, REQ_PICK_TEST_RINGTONE);
                                } catch (Throwable ex) {
                                    Toast.makeText(this, t("Cannot open audio picker", "Hindi mabuksan ang audio picker"), Toast.LENGTH_SHORT).show();
                                }
                            })
                            .setNegativeButton(t("Cancel", "Kanselahin"), null);
                    if (hasCustom) {
                        b.setNeutralButton(t("Reset to Built-in", "Ibalik sa Built-in"), (d2, w2) -> {
                            prefs.setCustomTestRingtone(appKey, "");
                            Toast.makeText(this, appLabel + ": " + t("Reset to built-in ringtone", "Ibinalik sa built-in ringtone"), Toast.LENGTH_SHORT).show();
                        });
                    }
                    b.show();
                })
                .setNegativeButton(t("Close", "Isara"), null)
                .show();
    }

    private void showSimulateCallPicker() {
        final String[] apps = {"SIM", "Messenger", "Telegram", "WhatsApp", "Viber", "TikTok"};
        new AlertDialog.Builder(this)
                .setTitle(t("Simulate Incoming Call", "Subukan ang Papasok na Tawag"))
                .setItems(apps, (d, which) -> {
                    String chosen = apps[which];
                    feedback.startSimulatedIncomingCall(chosen);
                    Toast.makeText(this, t(
                            "Simulating " + chosen + " call with ringtone & Audio Ducking...",
                            "Sinusubukan ang " + chosen + " call na may ringtone at Audio Ducking..."), Toast.LENGTH_LONG).show();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showTextInputDialog(String title, String hint, String currentVal, final java.util.function.Consumer<String> onSave) {
        final EditText et = new EditText(this);
        et.setText(currentVal == null ? "" : currentVal);
        et.setHint(hint);
        et.setSingleLine(true);
        et.setPadding(dp(18), dp(14), dp(18), dp(14));
        new AlertDialog.Builder(this)
                .setTitle(title)
                .setView(et)
                .setPositiveButton(t("Save", "I-save"), (d, w) -> {
                    onSave.accept(et.getText().toString().trim());
                    renderScreen(false);
                })
                .setNeutralButton(t("Clear", "Burahin"), (d, w) -> {
                    onSave.accept("");
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void copySupportInfo() {
        try {
            String lastErr = prefs.getLastError();
            String info = "VolCall v" + UpdateChecker.getInstalledVersion(this) + " (Build " + UpdateChecker.getInstalledBuild(this) + ")\n"
                    + "Device: " + Build.MANUFACTURER + " " + Build.MODEL + "\n"
                    + "Android: " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")\n"
                    + "Accessibility: " + (VolCallAccessibilityService.isRunning() ? "Active" : "Off") + "\n"
                    + "Notification Access: " + (isNotificationAccessEnabled()
                        ? (VolCallNotificationListener.isListenerBound() ? "Connected" : "Enabled (Rebinding)")
                        : "Off") + "\n"
                    + "Battery Unrestricted: " + (isBatteryUnrestricted() ? "Yes" : "No") + "\n"
                    + "Last Error: " + (lastErr.isEmpty() ? "None" : lastErr);
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null) {
                cm.setPrimaryClip(ClipData.newPlainText("VolCall Support Info", info));
                Toast.makeText(this, t(
                        "Support info copied. Ready to paste in Telegram.",
                        "Nakopya na ang Support Info. Puwede nang i-paste sa Telegram."
                ), Toast.LENGTH_LONG).show();
            }
        } catch (Throwable ignored) {}
    }

    // ==================== Voice Settings Subscreen ====================

    private void buildVoiceSettings(LinearLayout root) {
        LinearLayout ttsCard = makeCard(root);
        addSectionHeading(ttsCard, t("Text-to-Speech", "Text-to-Speech"));
        String curEngine = prefs.getTtsEngine().isEmpty()
                ? t("System Default", "System Default")
                : feedback.getEngineDisplayName(prefs.getTtsEngine());
        addActionRow(ttsCard, t("TTS Engine", "TTS Engine"), curEngine, v -> showTtsEnginePicker(), true);
        String curVoice = prefs.getTtsVoiceName().isEmpty()
                ? t("System Default", "System Default")
                : feedback.getVoiceDisplayName(prefs.getTtsVoiceName());
        addActionRow(ttsCard, t("TTS Voice", "Boses ng TTS"), curVoice, v -> showTtsVoicePicker(), true);
        addActionRow(ttsCard, t("TTS Speed", "Bilis ng Boses"), formatSpeedLabel(prefs.getTtsSpeed()), v -> showTtsSpeedDialog(), true);
        addActionRow(ttsCard, t("TTS Pitch", "Tono ng Boses"), formatPitchLabel(prefs.getTtsPitch()), v -> showTtsPitchDialog(), true);
        addActionRow(ttsCard, t("TTS Volume", "Lakas ng Boses"), Math.round(prefs.getTtsVolume() * 100f) + "%", v -> showTtsVolumeDialog(), true);
        addActionRow(ttsCard, t("Test Voice", "Subukan ang Boses"), null, v -> feedback.speakTestVoice(), true);
        addActionRow(ttsCard, t("Test Announcer", "Subukan ang Announcer"), null, v -> feedback.speakTestAnnouncement(), true);
        addActionRow(ttsCard, t("System TTS Settings", "System TTS Settings"), null, v -> safeStartActivity(new Intent("com.android.settings.TTS_SETTINGS")), false);

        LinearLayout annCard = makeCard(root);
        addSectionHeading(annCard, t("Caller Announcer", "Caller Announcer"));
        int rep = prefs.getAnnouncerRepeatCount();
        String repLabel = (rep == 0) ? t("Continuous", "Tuloy-tuloy") : (rep + "x");
        addActionRow(annCard, t("Repeat Count", "Ulit ng Pagbanggit"), repLabel, v -> showRepeatCountDialog(), true);
        addActionRow(annCard, t("Repeat Delay", "Pagitan ng Ulit"), (prefs.getAnnouncerRepeatDelayMs() / 1000) + "s", v -> showRepeatDelayDialog(), true);
        addActionRow(annCard, t("Start Delay", "Delay Bago Magsalita"), (prefs.getAnnouncerStartDelayMs() / 1000) + "s", v -> showStartDelayDialog(), true);
        addTitleSwitchRow(annCard, t("Read Unknown Digits", "Basahin ang Numero"),
                prefs.isUnknownNumberDigits(), v -> prefs.setUnknownNumberDigits(v), true);
        addTitleSwitchRow(annCard, t("Headset-Only Announcer", "Headset Lang"),
                prefs.isHeadsetOnlyAnnouncer(), v -> prefs.setHeadsetOnlyAnnouncer(v), true);
        addTitleSwitchRow(annCard, t("Respect Silent & DND", "Sundin ang Silent at DND"),
                prefs.isRespectSilentDnd(), v -> prefs.setRespectSilentDnd(v), true);
        String qhSummary = prefs.isQuietHoursEnabled()
                ? (formatHour12(prefs.getQuietStartHour()) + " - " + formatHour12(prefs.getQuietEndHour()))
                : t("Off", "Off");
        addActionRow(annCard, t("Quiet Hours", "Oras ng Tahimik"), qhSummary, v -> showQuietHoursDialog(), true);
        String vipSummary = prefs.getVipContacts().isEmpty() ? t("None", "Wala") : prefs.getVipContacts();
        addActionRow(annCard, t("VIP Contacts (Bypass Quiet Hours)", "Mga VIP Contact (Tuloy kahit Quiet Hours)"), vipSummary,
                v -> showTextInputDialog(
                        t("VIP Contacts", "Mga VIP Contact"),
                        t("Comma-separated names, e.g. Mom, Boss", "Paghiwalayin ng kuwit, hal. Nanay, Boss"),
                        prefs.getVipContacts(),
                        val -> prefs.setVipContacts(val)), true);
        String mutedSummary = prefs.getMutedContacts().isEmpty() ? t("None", "Wala") : prefs.getMutedContacts();
        addActionRow(annCard, t("Muted Contacts (Never Announce)", "Mga Naka-mute na Contact (Huwag Banggitin)"), mutedSummary,
                v -> showTextInputDialog(
                        t("Muted Contacts", "Mga Naka-mute na Contact"),
                        t("Comma-separated names to silence, e.g. Office, Delivery", "Paghiwalayin ng kuwit, hal. Office, Delivery"),
                        prefs.getMutedContacts(),
                        val -> prefs.setMutedContacts(val)), true);
        String aliasSummary = prefs.getCustomContactAliases().isEmpty() ? t("None", "Wala") : prefs.getCustomContactAliases();
        addActionRow(annCard, t("Custom Spoken Nicknames", "Custom na Palayaw ng Contact"), aliasSummary,
                v -> showTextInputDialog(
                        t("Custom Spoken Nicknames", "Custom na Palayaw ng Contact"),
                        t("Format: Name=Nickname (comma-separated), e.g. Maria=Mom", "Format: Pangalan=Palayaw (kuwit sa pagitan), hal. Maria=Nanay"),
                        prefs.getCustomContactAliases(),
                        val -> prefs.setCustomContactAliases(val)), true);
        String preSummary = prefs.getCustomAnnouncePrefix().isEmpty() ? t("Default", "Default") : prefs.getCustomAnnouncePrefix();
        addActionRow(annCard, t("Custom Announcement Intro", "Sariling Intro ng Announcer"), preSummary,
                v -> showTextInputDialog(
                        t("Custom Announcement Intro", "Sariling Intro ng Announcer"),
                        t("e.g. Call from", "hal. Tawag mula kay"),
                        prefs.getCustomAnnouncePrefix(),
                        val -> prefs.setCustomAnnouncePrefix(val)), false);

        addSpacer(root, 4);
        root.addView(makeSecondaryButton(t("Reset Voice", "I-reset ang Boses"), v -> {
            new AlertDialog.Builder(this)
                    .setTitle(t("Reset Voice Settings?", "I-reset ang Settings ng Boses?"))
                    .setMessage(t("Restore Voice and Caller Announcer settings to defaults?",
                            "Ibalik sa default ang settings ng Boses at Caller Announcer?"))
                    .setPositiveButton(t("Reset", "I-reset"), (d, w) -> {
                        prefs.resetVoiceDefaults();
                        feedback.reinitIfEngineChanged();
                        renderScreen(false);
                    })
                    .setNegativeButton(t("Cancel", "Kanselahin"), null)
                    .show();
        }));
    }

    // ==================== Smart Call Features Subscreen ====================

    private void buildSmartCallSettings(LinearLayout root) {
        // Group 1: Hands-Free
        LinearLayout autoCard = makeCard(root);
        addSectionHeading(autoCard, t("Hands-Free", "Hands-Free"));
        addTitleSwitchRow(autoCard, t("Headset Button Control", "Button ng Headset"),
                prefs.isHeadsetButtonEnabled(), v -> prefs.setHeadsetButtonEnabled(v), true);
        addTitleSwitchRow(autoCard, t("Proximity Auto-Speaker", "Auto-Speaker Kapag Malayo sa Tenga"),
                prefs.isAutoSpeakerEnabled(), v -> prefs.setAutoSpeakerEnabled(v), true);
        addTitleSwitchRow(autoCard, t("Auto-Speaker on Answer", "Auto-Speaker Pagkasagot ng Tawag"),
                prefs.isAutoSpeakerOnAnswerEnabled(), v -> prefs.setAutoSpeakerOnAnswerEnabled(v), true);
        String aaSummary = prefs.isAutoAnswerHeadsetEnabled()
                ? (prefs.getAutoAnswerDelaySec() + "s, " + (prefs.isAutoAnswerContactsOnly() ? t("Contacts", "Contacts") : t("All", "Lahat")))
                : t("Off", "Off");
        addTitleSwitchRow(autoCard, t("Auto-Mute on Answer (VoIP)", "Auto-Mute Pagkasagot (VoIP)"),
                prefs.isAutoMuteOnAnswerEnabled(), v -> prefs.setAutoMuteOnAnswerEnabled(v), true);
        addTitleSwitchRow(autoCard, t("Silence Group Calls", "Patahimikin ang Group Calls"),
                prefs.isSilenceGroupCallsEnabled(), v -> prefs.setSilenceGroupCallsEnabled(v), true);
        addActionRow(autoCard, t("Auto-Answer on Headset", "Auto-Answer sa Headset"), aaSummary, v -> showAutoAnswerDialog(), false);

        // Group 2: Cues & Apps
        LinearLayout appCard = makeCard(root);
        addSectionHeading(appCard, t("Cues & Apps", "Senyas at Apps"));
        addTitleSwitchRow(appCard, t("Call State Cue", "Senyas ng Tawag"),
                prefs.isCallStateCueEnabled(), v -> prefs.setCallStateCueEnabled(v), true);
        addTitleSwitchRow(appCard, t("Call Duration Summary", "Buod ng Tagal ng Tawag"),
                prefs.isCallDurationSummaryEnabled(), v -> prefs.setCallDurationSummaryEnabled(v), true);
        addTitleSwitchRow(appCard, t("Missed Call Voice Alert", "Boses na Paalala sa Missed Call"),
                prefs.isMissedCallAlertEnabled(), v -> prefs.setMissedCallAlertEnabled(v), true);
        int remMin = prefs.getCallTimeReminderMin();
        String remSummary = remMin == 0 ? t("Off", "Off") : t("Every " + remMin + " min", "Tuwing " + remMin + " min");
        addActionRow(appCard, t("Call-Time Voice Reminder", "Paalala sa Tagal ng Tawag"), remSummary,
                v -> showCallTimeReminderDialog(), true);
        addTitleSwitchRow(appCard, t("Battery & Charger Voice Alerts", "Boses sa Baterya at Charger"),
                prefs.isChargerVoiceAlertEnabled(), v -> {
                    prefs.setChargerVoiceAlertEnabled(v);
                    if (v) {
                        feedback.ensureBatteryMonitorRegistered();
                        feedback.announceBatteryEvent("test", -1);
                    }
                }, true);
        addActionRow(appCard, t("Battery & Charger Tones", "Mga Tone ng Baterya at Charger"),
                t("Choose from 50 tones for Charge, Full, Unplug & Low", "Pumili sa 50 tones para sa Charge, Full, Disconnect at Lowbat"),
                v -> showBatteryTonesHubDialog(), true);
        addTitleSwitchRow(appCard, t("Wired Headset Alert", "Babala sa Pantenga"),
                prefs.isHeadsetPlugAlertEnabled(), v -> prefs.setHeadsetPlugAlertEnabled(v), true);
        String tcSum = TalkingClock.formatIntervalLabel(prefs.getTalkingClockIntervalMin(), prefs.isFil())
                + " • " + TalkingClock.getVoiceName(prefs.getTalkingClockVoiceId(), prefs.isFil());
        addActionRow(appCard, t("Talking Clock", "Nagsasalitang Orasan"), tcSum,
                v -> showTalkingClockHubDialog(), true);
        String adSummary = prefs.getAutoDeclineContacts().isEmpty() ? t("None", "Wala") : prefs.getAutoDeclineContacts();
        addActionRow(appCard, t("VoIP Auto-Decline List", "Awtomatikong Tanggihan (VoIP)"), adSummary,
                v -> showTextInputDialog(
                        t("VoIP Auto-Decline List", "Awtomatikong Tanggihan (VoIP)"),
                        t("Comma-separated caller or group names to auto-decline", "Paghiwalayin ng kuwit ang pangalan o GC na awtomatikong tatanggihan"),
                        prefs.getAutoDeclineContacts(),
                        val -> prefs.setAutoDeclineContacts(val)), true);
        addActionRow(appCard, t("Recent Calls", "Mga Huling Tawag"),
                t("Local call history across all apps", "Lokal na listahan ng mga tawag sa lahat ng apps"),
                v -> showRecentCallsDialog(), true);
        addActionRow(appCard, t("VoIP Apps", "Mga VoIP App"), buildVoipSummary(), v -> showVoipAppsDialog(), false);
    }

    private void speakSetupStatusSummary() {
        boolean accOk = VolCallAccessibilityService.isRunning();
        boolean notifOk = isNotificationAccessEnabled();
        boolean ready = accOk && notifOk;
        boolean paused = prefs.isVolcallPaused();
        int pct = feedback.getLiveBatteryPercent();
        int tcMin = prefs.getTalkingClockIntervalMin();
        String msg;
        if (prefs.isFil()) {
            msg = (!ready ? "Kailangan pang ayusin ang serbisyo ng VolCall. "
                    : (paused ? "Nakapahinga ngayon ang VolCall. " : "Aktibo at handa na ang VolCall. "))
                    + (prefs.isAnnouncerEnabled() ? "Nakabukas ang tagapagbalita ng tawag. " : "Nakapatay ang tagapagbalita ng tawag. ")
                    + (tcMin > 0 ? ("Nakabukas ang orasan " + TalkingClock.formatIntervalLabel(tcMin, true) + ". ") : "")
                    + (pct >= 0 ? ("Ang baterya ay " + pct + " porsyento.") : "");
        } else {
            msg = (!ready ? "VolCall needs service setup. "
                    : (paused ? "VolCall is paused. " : "VolCall is active and ready. "))
                    + (prefs.isAnnouncerEnabled() ? "Caller announcer is on. " : "Caller announcer is off. ")
                    + (tcMin > 0 ? ("Talking clock is " + TalkingClock.formatIntervalLabel(tcMin, false) + ". ") : "")
                    + (pct >= 0 ? ("Battery is at " + pct + " percent.") : "");
        }
        feedback.hapticPulse();
        feedback.speakPreview(msg);
    }

    private void showTalkingClockHubDialog() {
        boolean fil = prefs.isFil();
        String[] items = new String[]{
                t("Interval: ", "Agwat: ") + TalkingClock.formatIntervalLabel(prefs.getTalkingClockIntervalMin(), fil),
                t("Voice: ", "Boses: ") + TalkingClock.getVoiceName(prefs.getTalkingClockVoiceId(), fil),
                t("Chime: ", "Tunog: ") + ClockChimeSynth.getChimeName(prefs.getTalkingClockChimeId(), fil),
                t("Time Format: ", "Anyo ng Oras: ") + (prefs.isTalkingClock24h() ? "24-hour" : "12-hour"),
                t("Preview Time Now", "Pakinggan ang Oras Ngayon")
        };
        new AlertDialog.Builder(this)
                .setTitle(t("Talking Clock", "Nagsasalitang Orasan"))
                .setItems(items, (d, which) -> {
                    if (which == 0) showTalkingClockIntervalDialog();
                    else if (which == 1) showTalkingClockVoiceDialog();
                    else if (which == 2) {
                        showTalkingClockChimeDialog();
                    } else if (which == 3) {
                        prefs.setTalkingClock24h(!prefs.isTalkingClock24h());
                        showTalkingClockHubDialog();
                    } else if (which == 4) {
                        feedback.speakTalkingClock(prefs.getTalkingClockVoiceId(), true);
                    }
                })
                .setNegativeButton(t("Close", "Isara"), (d, w) -> renderScreen(false))
                .show();
    }

    private void showTalkingClockIntervalDialog() {
        boolean fil = prefs.isFil();
        int[] opts = TalkingClock.INTERVAL_OPTIONS;
        String[] labels = new String[opts.length];
        int cur = 0;
        for (int i = 0; i < opts.length; i++) {
            labels[i] = TalkingClock.formatIntervalLabel(opts[i], fil);
            if (opts[i] == prefs.getTalkingClockIntervalMin()) cur = i;
        }
        new AlertDialog.Builder(this)
                .setTitle(t("Talking Clock Interval", "Agwat ng Orasan"))
                .setSingleChoiceItems(labels, cur, (d, which) -> {
                    prefs.setTalkingClockIntervalMin(opts[which]);
                    feedback.rescheduleTalkingClock();
                    d.dismiss();
                    showTalkingClockHubDialog();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), (d, w) -> showTalkingClockHubDialog())
                .show();
    }

    private void showTalkingClockVoiceDialog() {
        boolean fil = prefs.isFil();
        String[] labels = TalkingClock.getAllVoiceLabels(fil);
        for (int i = 1; i <= TalkingClock.VOICE_COUNT; i++) {
            if (feedback.hasEmbeddedVoicePack(i)) {
                labels[i] = labels[i] + (fil ? " [Totoong Boses]" : " [Real Voice]");
            }
        }
        final int[] chosen = new int[]{Math.max(0, Math.min(TalkingClock.VOICE_COUNT, prefs.getTalkingClockVoiceId()))};
        AlertDialog dlg = new AlertDialog.Builder(this)
                .setTitle(t("Talking Clock Voice (20 Named)", "Boses ng Orasan (20 May Pangalan)"))
                .setSingleChoiceItems(labels, chosen[0], (d, which) -> {
                    chosen[0] = which;
                    feedback.speakTalkingClock(which, true);
                })
                .setPositiveButton(t("Save", "I-save"), (d, w) -> {
                    feedback.stopClockChime();
                    prefs.setTalkingClockVoiceId(chosen[0]);
                    Toast.makeText(this, t("Saved: ", "Na-save: ") + TalkingClock.getVoiceName(chosen[0], fil), Toast.LENGTH_SHORT).show();
                    showTalkingClockHubDialog();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), (d, w) -> {
                    feedback.stopClockChime();
                    showTalkingClockHubDialog();
                })
                .create();
        dlg.setOnCancelListener(d -> feedback.stopClockChime());
        dlg.show();
    }

    private void showTalkingClockChimeDialog() {
        boolean fil = prefs.isFil();
        String[] labels = ClockChimeSynth.getAllChimeLabels(fil);
        final int[] chosen = new int[]{Math.max(0, Math.min(ClockChimeSynth.CHIME_COUNT, prefs.getTalkingClockChimeId()))};
        AlertDialog dlg = new AlertDialog.Builder(this)
                .setTitle(t("Talking Clock Chime (20 Dedicated)", "Tunog ng Orasan (20 Hiwalay)"))
                .setSingleChoiceItems(labels, chosen[0], (d, which) -> {
                    chosen[0] = which;
                    feedback.previewClockChime(which);
                })
                .setPositiveButton(t("Save", "I-save"), (d, w) -> {
                    feedback.stopClockChime();
                    prefs.setTalkingClockChimeId(chosen[0]);
                    Toast.makeText(this,
                            t("Saved: ", "Na-save: ") + ClockChimeSynth.getChimeName(chosen[0], fil),
                            Toast.LENGTH_SHORT).show();
                    showTalkingClockHubDialog();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), (d, w) -> {
                    feedback.stopClockChime();
                    showTalkingClockHubDialog();
                })
                .create();
        dlg.setOnCancelListener(d -> feedback.stopClockChime());
        dlg.show();
    }

    private void showBatteryTonesHubDialog() {
        boolean fil = prefs.isFil();
        String[] items = new String[]{
                t("Charger Connected: ", "Nakakabit ang Charger: ") + BatteryToneSynth.getToneName(prefs.getBatteryToneConnected(), fil),
                t("Charger Disconnected: ", "Natanggal ang Charger: ") + BatteryToneSynth.getToneName(prefs.getBatteryToneDisconnected(), fil),
                t("Battery Full (100%): ", "Puno na ang Baterya (100%): ") + BatteryToneSynth.getToneName(prefs.getBatteryToneFull(), fil),
                t("Low Battery (<=15%): ", "Low Battery (<=15%): ") + BatteryToneSynth.getToneName(prefs.getBatteryToneLow(), fil)
        };
        new AlertDialog.Builder(this)
                .setTitle(t("Battery & Charger Tones", "Mga Tone ng Baterya at Charger"))
                .setItems(items, (d, which) -> {
                    if (which == 0) {
                        showBatteryTonePickerDialog(t("Charger Connected Tone", "Tone sa Pagkabit ng Charger"),
                                prefs.getBatteryToneConnected(), id -> prefs.setBatteryToneConnected(id));
                    } else if (which == 1) {
                        showBatteryTonePickerDialog(t("Charger Disconnected Tone", "Tone sa Pagkatanggal ng Charger"),
                                prefs.getBatteryToneDisconnected(), id -> prefs.setBatteryToneDisconnected(id));
                    } else if (which == 2) {
                        showBatteryTonePickerDialog(t("Battery Full Tone", "Tone kapag Puno ang Baterya"),
                                prefs.getBatteryToneFull(), id -> prefs.setBatteryToneFull(id));
                    } else if (which == 3) {
                        showBatteryTonePickerDialog(t("Low Battery Tone", "Tone kapag Low Battery"),
                                prefs.getBatteryToneLow(), id -> prefs.setBatteryToneLow(id));
                    }
                })
                .setNegativeButton(t("Close", "Isara"), null)
                .show();
    }

    private interface OnIntSelected {
        void onSelected(int value);
    }

    private void showBatteryTonePickerDialog(String title, int currentId, OnIntSelected onSave) {
        boolean fil = prefs.isFil();
        String[] labels = BatteryToneSynth.getAllToneLabels(fil);
        final int[] chosen = new int[]{Math.max(0, Math.min(BatteryToneSynth.TONE_COUNT, currentId))};
        AlertDialog dlg = new AlertDialog.Builder(this)
                .setTitle(title)
                .setSingleChoiceItems(labels, chosen[0], (d, which) -> {
                    chosen[0] = which;
                    feedback.previewBatteryTone(which);
                })
                .setPositiveButton(t("Save", "I-save"), (d, w) -> {
                    feedback.stopBatteryTone();
                    onSave.onSelected(chosen[0]);
                    Toast.makeText(this,
                            t("Saved: ", "Na-save: ") + BatteryToneSynth.getToneName(chosen[0], fil),
                            Toast.LENGTH_SHORT).show();
                    showBatteryTonesHubDialog();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), (d, w) -> {
                    feedback.stopBatteryTone();
                    showBatteryTonesHubDialog();
                })
                .create();
        dlg.setOnCancelListener(d -> feedback.stopBatteryTone());
        dlg.show();
    }

    private void showRecentCallsDialog() {
        List<String> rows = new ArrayList<>();
        try {
            JSONArray arr = new JSONArray(prefs.getRecentCallsJson());
            SimpleDateFormat fmt = new SimpleDateFormat("MMM d, h:mm a", Locale.getDefault());
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.optJSONObject(i);
                if (o == null) continue;
                String name = o.optString("name", "Unknown");
                String app = o.optString("app", "Call");
                String type = o.optString("type", "Voice");
                String status = o.optString("status", "Answered");
                long dur = o.optLong("dur", 0L);
                String when = fmt.format(new Date(o.optLong("t", System.currentTimeMillis())));
                String statusLabel = status;
                if (prefs.isFil()) {
                    if ("Answered".equalsIgnoreCase(status)) statusLabel = "Nasagot";
                    else if ("Declined".equalsIgnoreCase(status)) statusLabel = "Tinanggihan";
                    else if ("Missed".equalsIgnoreCase(status)) statusLabel = "Hindi Nasagot";
                }
                String durPart = "";
                if (dur > 0L) {
                    long m = dur / 60L;
                    long s = dur % 60L;
                    durPart = (m > 0 ? (m + "m " + s + "s") : (s + "s")) + " • ";
                }
                rows.add(name + " (" + app + " " + type + ")\n" + statusLabel + " • " + durPart + when);
            }
        } catch (Throwable ignored) {}

        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(t("Recent Calls", "Mga Huling Tawag"))
                .setPositiveButton(t("Close", "Isara"), null);
        if (rows.isEmpty()) {
            b.setMessage(t("No calls logged yet.", "Wala pang nakatalang tawag."));
        } else {
            b.setItems(rows.toArray(new String[0]), null);
            b.setNeutralButton(t("Clear History", "Burahin Lahat"), (d, w) -> {
                prefs.clearRecentCalls();
                Toast.makeText(this, t("Recent calls cleared", "Nabura na ang mga huling tawag"), Toast.LENGTH_SHORT).show();
            });
        }
        b.show();
    }

    // ==================== Permissions Page ====================

    private void buildSetup(LinearLayout root) {
        if (countGrantedPermissions() < 7) {
            root.addView(makePrimaryButton(
                    t("Grant All Permissions", "I-grant Lahat ng Permission"),
                    v -> startGuidedPermissionFlow()));
            addSpacer(root, 12);
        }

        LinearLayout permCard = makeCard(root);
        addPermissionsList(permCard);

        if (countGrantedPermissions() < 7) {
            addSpacer(root, 6);
            root.addView(makeSecondaryButton(
                    t("Allow Restricted Settings", "Allow Restricted Settings"),
                    v -> openAppInfo()));
        }
        if (!prefs.isSetupDone()) {
            addSpacer(root, 10);
            root.addView(makePrimaryButton(t("Continue", "Magpatuloy"), v -> {
                prefs.setSetupDone(true); prefs.setLastSeenVersion(UpdateChecker.getInstalledVersion(this));
                switchScreen(SCREEN_HOME);
            }));
        }
    }

    private int countGrantedPermissions() {
        int c = 1; // Autostart manual row
        if (hasPerm(Manifest.permission.READ_PHONE_STATE) && hasPerm(Manifest.permission.ANSWER_PHONE_CALLS)) c++;
        if (hasPerm(Manifest.permission.READ_CONTACTS)) c++;
        if (Build.VERSION.SDK_INT < 33 || hasPerm(Manifest.permission.POST_NOTIFICATIONS)) c++;
        if (VolCallAccessibilityService.isRunning()) c++;
        if (isNotificationAccessEnabled()) c++;
        if (isBatteryUnrestricted()) c++;
        return c;
    }

    private void addPermissionsList(LinearLayout container) {
        final boolean phoneOk = hasPerm(Manifest.permission.READ_PHONE_STATE) && hasPerm(Manifest.permission.ANSWER_PHONE_CALLS);
        addPermissionRow(container, t("Phone & Calls", "Phone at Tawag"), phoneOk, v -> {
            if (!phoneOk) requestPermissions(new String[]{Manifest.permission.READ_PHONE_STATE, Manifest.permission.ANSWER_PHONE_CALLS}, REQ_RUNTIME_PERMS);
            else openAppInfo();
        }, true);

        final boolean contactsOk = hasPerm(Manifest.permission.READ_CONTACTS);
        addPermissionRow(container, t("Contacts", "Contacts"), contactsOk, v -> {
            if (!contactsOk) requestPermissions(new String[]{Manifest.permission.READ_CONTACTS}, REQ_RUNTIME_PERMS);
            else openAppInfo();
        }, true);

        final boolean notifOk = Build.VERSION.SDK_INT < 33 || hasPerm(Manifest.permission.POST_NOTIFICATIONS);
        addPermissionRow(container, t("Call Status Notification", "Notipikasyon ng Tawag"), notifOk, v -> {
            if (Build.VERSION.SDK_INT >= 33 && !notifOk) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_RUNTIME_PERMS);
            else openNotificationSettings();
        }, true);

        addPermissionRow(container, t("Accessibility Service", "Accessibility Service"), VolCallAccessibilityService.isRunning(),
                v -> safeStartActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)), true);

        addPermissionRow(container, t("Notification Access", "Notification Access"), isNotificationAccessEnabled(),
                v -> safeStartActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)), true);

        addPermissionRow(container, t("Unrestricted Battery", "Unrestricted Battery"), isBatteryUnrestricted(),
                v -> openBatteryOptimization(), true);

        addPermissionRow(container, t("Autostart & Background", "Autostart at Background"), true,
                v -> openOemAutostartSettings(), false);
    }

    private void addPermissionRow(LinearLayout parent, final String title, final boolean granted, View.OnClickListener onOpen, boolean addDivider) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setMinimumHeight(dp(56));
        row.setPadding(dp(4), dp(12), dp(4), dp(12));
        applyRipple(row);
        row.setClickable(true);
        row.setFocusable(true);

        TextView tvTitle = new TextView(this);
        tvTitle.setText(title);
        tvTitle.setTextColor(cText);
        tvTitle.setTextSize(15);
        tvTitle.setTypeface(Typeface.DEFAULT_BOLD);
        tvTitle.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

        final String statusText = granted ? t("Granted", "Naka-allow") : t("Required", "Kailangan");
        TextView tvStatus = makeStatusPill(statusText, granted ? cGreen : cWarn, granted ? cGreenBg : cWarnBg);
        tvStatus.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

        row.addView(tvTitle, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row.addView(tvStatus);
        row.setOnClickListener(onOpen);
        row.setAccessibilityDelegate(new View.AccessibilityDelegate() {
            @Override
            public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                super.onInitializeAccessibilityNodeInfo(host, info);
                info.setClassName(Button.class.getName());
                info.setContentDescription(title + ", " + statusText);
            }
        });
        parent.addView(row);
        if (addDivider) addRowDivider(parent);
    }

    // ==================== How to Use Page (7 Items) ====================

    private void buildHowTo(LinearLayout root) {
        String[][][] sections = prefs.isFil() ? new String[][][]{
                {
                        {"Mga Kontrol sa Phone"},
                        {"Idikit sa Tenga", "Ilapit ang phone sa tenga para sagutin ang regular na SIM calls."},
                        {"Vol+", "1x: Sagutin ang VoIP o Call Waiting • 2x habang may tawag: Mute/Unmute • Hold: Lakasan ang volume."},
                        {"Vol-", "1x: Patahimikin ang ring • 2x habang may tawag: Loudspeaker On/Off • Hold: Hinaan ang volume."},
                        {"Power", "Tapusin o tanggihan ang VoIP call at Call Waiting. Para sa SIM end call, i-on ang Power button ends call sa Accessibility ng phone."},
                        {"Vol+ & Vol-", "Sabay na pindutin para tanggihan o tapusin ang VoIP call o Call Waiting."}
                },
                {
                        {"Headset at Hands-Free"},
                        {"Headset", "1x pindot sa wired o Bluetooth headset button para sagutin ang VoIP call • 2x para tanggihan o ibaba kahit nasa bulsa ang phone."},
                        {"Auto-Answer", "Kusang sumasagot pagkatapos ng 2, 3, 5, o 8 segundo kapag naka-headset (puwedeng i-set sa Smart Call Features)."},
                        {"Auto-Speaker", "Kusang binubuksan ang loudspeaker kapag inilayo ang phone sa tenga habang walang headset."}
                },
                {
                        {"Mabilisang Kontrol"},
                        {"Quick Tile", "Idagdag ang VolCall Quick Settings Tile sa notification shade para sa 1-tap na Pause o Resume."},
                        {"Quiet Hours", "Awtomatikong pinapatahimik ang Caller Announcer at Auto-Answer sa nakatakdang oras ng tulog."},
                        {"Live Test", "I-on ang Live Test Mode sa Settings para subukan ang mga button, headset, at sensor kahit walang tawag."}
                }
        } : new String[][][]{
                {
                        {"Phone Controls"},
                        {"Raise to Ear", "Lift your phone to your ear to answer regular SIM calls."},
                        {"Vol+", "1x: Answer VoIP or Call Waiting • 2x during call: Mute/Unmute • Hold: Raise call volume."},
                        {"Vol-", "1x: Silence ringer • 2x during call: Loudspeaker On/Off • Hold: Lower call volume."},
                        {"Power", "End or decline VoIP calls and Call Waiting. For SIM end call, turn on Power button ends call in phone Accessibility."},
                        {"Vol+ & Vol-", "Press both together to decline or end a VoIP call or Call Waiting."}
                },
                {
                        {"Headset & Hands-Free"},
                        {"Headset", "Press wired or Bluetooth headset button 1x to answer VoIP calls • 2x to decline or end even in your pocket."},
                        {"Auto-Answer", "Automatically answers after 2, 3, 5, or 8 seconds when using a headset (configure in Smart Call Features)."},
                        {"Auto-Speaker", "Turns loudspeaker on automatically when you move the phone away from your ear without a headset."}
                },
                {
                        {"Quick Controls"},
                        {"Quick Tile", "Add the VolCall Quick Settings Tile in your notification shade for 1-tap Pause or Resume."},
                        {"Quiet Hours", "Silences the Caller Announcer and Auto-Answer automatically during your scheduled rest hours."},
                        {"Live Test", "Turn on Live Test Mode in Settings to test buttons, headset, and sensor safely without a live call."}
                }
        };

        for (String[][] sec : sections) {
            LinearLayout card = makeCard(root);
            addSectionHeading(card, sec[0][0]);
            for (int i = 1; i < sec.length; i++) {
                LinearLayout row = new LinearLayout(this);
                row.setOrientation(LinearLayout.VERTICAL);
                row.setPadding(0, dp(6), 0, dp(8));
                row.setFocusable(true);
                row.setContentDescription(sec[i][0] + ". " + sec[i][1]);

                TextView pill = makeStatusPill(sec[i][0], cAccent, cAccentBg);
                pill.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                row.addView(pill);

                TextView desc = new TextView(this);
                desc.setText(sec[i][1]);
                desc.setTextColor(cSub);
                desc.setTextSize(14);
                desc.setPadding(0, dp(6), 0, 0);
                desc.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                row.addView(desc);

                card.addView(row);
                if (i < sec.length - 1) addRowDivider(card);
            }
        }

        LinearLayout footerCard = makeCard(root);
        addSectionHeading(footerCard, t("Quick Actions", "Mabilisang Aksyon"));
        LinearLayout btnRow = new LinearLayout(this);
        btnRow.setOrientation(LinearLayout.HORIZONTAL);
        Button btnFaq = makeSecondaryButton(t("Open FAQ", "Buksan ang FAQ"), v -> switchScreen(SCREEN_FAQ));
        Button btnSmart = makeSecondaryButton(t("Smart Features", "Smart Features"), v -> switchScreen(SCREEN_SMART_CALLS));
        LinearLayout.LayoutParams lp1 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        lp1.rightMargin = dp(8);
        btnRow.addView(btnFaq, lp1);
        btnRow.addView(btnSmart, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        footerCard.addView(btnRow);
    }

    // ==================== Categorized Accordion FAQ Page (6 Items, Focus-Safe) ====================

    private void buildFaq(LinearLayout root) {
        // 1. Live Quick Health Check / Troubleshooter Card
        boolean accOk = VolCallAccessibilityService.isRunning();
        boolean notifEnabled = isNotificationAccessEnabled();
        boolean notifBound = VolCallNotificationListener.isListenerBound();
        boolean battOk = isBatteryUnrestricted();
        boolean allHealthy = accOk && notifEnabled && notifBound && battOk;

        LinearLayout healthCard = makeTintedCard(root, allHealthy ? cGreenBg : cWarnBg, allHealthy ? cGreen : cWarn);
        addSectionHeading(healthCard, t("Quick Health Check", "Mabilisang Health Check"));
        TextView healthPill = makeStatusPill(
                allHealthy ? t("All Systems Ready", "Handa ang Lahat") : t("Action Needed", "May Kailangang Ayusin"),
                allHealthy ? cGreen : cWarn,
                cCard);
        healthCard.addView(healthPill);

        if (allHealthy) {
            addSub(healthCard, t(
                    "Accessibility, Notification Access, and Unrestricted Battery are all active.",
                    "Aktibo lahat ang Accessibility, Notification Access, at Unrestricted Battery."));
        } else {
            StringBuilder issues = new StringBuilder();
            if (!accOk) issues.append(t("• Accessibility Service is off\n", "• Naka-off ang Accessibility Service\n"));
            if (!notifEnabled) issues.append(t("• Notification Access is off\n", "• Naka-off ang Notification Access\n"));
            else if (!notifBound) issues.append(t("• Notification Listener is reconnecting\n", "• Nagre-reconnect ang Notification Listener\n"));
            if (!battOk) issues.append(t("• Battery optimization is restricting VolCall\n", "• Nililimitahan ng Battery optimization ang VolCall\n"));
            addSub(healthCard, issues.toString().trim());

            LinearLayout fixRow = new LinearLayout(this);
            fixRow.setOrientation(LinearLayout.VERTICAL);
            fixRow.setPadding(0, dp(4), 0, 0);
            if (!accOk) {
                Button b = makeSmallButton(t("Open Accessibility", "Buksan ang Accessibility"),
                        v -> safeStartActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
                fixRow.addView(b);
                addSpacer(fixRow, 6);
            }
            if (!notifEnabled || !notifBound) {
                Button b = makeSmallButton(t("Open Notification Access", "Buksan ang Notification Access"),
                        v -> safeStartActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)));
                fixRow.addView(b);
                addSpacer(fixRow, 6);
            }
            if (!battOk) {
                Button b = makeSmallButton(t("Allow Unrestricted Battery", "I-allow ang Unrestricted Battery"),
                        v -> openBatteryOptimization());
                fixRow.addView(b);
                addSpacer(fixRow, 6);
            }
            Button bAuto = makeSmallButton(t("Open Autostart Settings", "Buksan ang Autostart Settings"),
                    v -> openOemAutostartSettings());
            fixRow.addView(bAuto);
            healthCard.addView(fixRow);
        }

        // 2. Categorized Actionable Accordion FAQ
        String[][][] groups = prefs.isFil() ? new String[][][]{
                {
                        {"Setup at Permissions"},
                        {"Bakit naka-block ang Accessibility bilang Restricted?",
                         "Pindutin ang App Info sa ibaba, pindutin ang tatlong tuldok sa itaas sa kanan, at piliin ang Allow restricted settings.",
                         "app_info"},
                        {"Bakit tumitigil ang VolCall sa background?",
                         "Ilagay ang Battery sa Unrestricted, i-on ang Autostart, at i-lock ang VolCall sa Recent Apps. Awtomatiko ring nagre-reconnect ang Notification Access pagkatapos mag-restart.",
                         "autostart"}
                },
                {
                        {"Kontrol sa Tawag at Smart Features"},
                        {"Bakit hindi Volume Up ang pagsagot sa regular SIM call?",
                         "Pagdikit sa tenga ang gamit para gumana nang maaasahan sa lahat ng brand ng phone. Volume Up at Headset Button ang gamit sa VoIP calls at Call Waiting.",
                         ""},
                        {"Paano tapusin ang regular SIM call gamit ang Power button?",
                         "I-on ang built-in na Power button ends call sa Accessibility settings ng phone mo.",
                         "accessibility"},
                        {"Paano gumagana ang Headset Button, Auto-Speakerphone, at Auto-Answer?",
                         "Sa Headset Button: 1 pindot para sagutin ang VoIP call, 2 pindot para tanggihan o ibaba kahit nasa bulsa ang phone. Sa Smart Call Features: kusa mag-o-on ang speakerphone kapag malayo sa tenga, at ang Auto-Answer ay sasagot pagkatapos ng 2, 3, 5, o 8 segundo kapag naka-headset.",
                         "smart"},
                        {"Anong mga call apps ang supported, at puwede bang mag-off ng ilan?",
                         "Dual-SIM calls, Messenger, Messenger Lite, WhatsApp, WhatsApp Business, Viber, Telegram, Telegram X, at TikTok. Puwede mong i-on o i-off nang isa-isa ang VoIP apps sa Smart Call Features.",
                         "smart"},
                        {"Malakas ba ito sa battery?",
                         "Hindi. Naka-off ang sensors kapag walang tawag at awtomatikong bumubukas lang habang may tawag.",
                         ""}
                },
                {
                        {"Boses, Announcer at Privacy"},
                        {"Bakit hindi nagsasalita ang Caller Announcer?",
                         "I-check kung naka-Pause ang VolCall sa Home, kung nasa Quiet Hours, kung naka-on ang Respect Silent & Do Not Disturb, o kung naka-on ang Headset-Only Privacy Mode.",
                         "voice"},
                        {"Puwede ko bang palitan ang boses, bilis, lakas, at Call-Waiting announcement?",
                         "Oo. Sa Boses at Announcer, makakapili ka ng TTS Engine, Boses, Bilis (0.25x hanggang 5.00x), Tono, Lakas, Ulit ng Pagbanggit, at awtomatikong binababaan nito ang ringtone o music habang nagsasalita.",
                         "voice"},
                        {"Kailangan ba ng internet ng VolCall?",
                         "Hindi kailangan ng internet para sa call controls at announcer. Ginagamit lang ang internet kapag nagche-check ng bagong VolCall update online, at walang personal data na kinokolekta.",
                         ""}
                }
        } : new String[][][]{
                {
                        {"Setup & Permissions"},
                        {"Why is Accessibility blocked as Restricted?",
                         "Tap Open App Info below, tap the three dots in the top-right corner, and choose Allow restricted settings.",
                         "app_info"},
                        {"Why does VolCall stop working in the background?",
                         "Set Battery to Unrestricted, enable Autostart, and lock VolCall in Recent Apps. Notification Access also auto-reconnects after a phone reboot.",
                         "autostart"}
                },
                {
                        {"Call Controls & Smart Features"},
                        {"Why doesn't Volume Up answer regular SIM calls?",
                         "Raise to Ear answers regular SIM calls reliably across all phone brands. Volume Up and Headset Button control VoIP calls and Call Waiting.",
                         ""},
                        {"How do I end regular SIM calls with the Power button?",
                         "Turn on your phone's built-in Power button ends call option under Accessibility settings.",
                         "accessibility"},
                        {"How do Headset Button, Auto-Speakerphone, and Auto-Answer work?",
                         "Headset Button: press 1x to answer VoIP calls, 2x to decline or end even in your pocket. Under Smart Call Features: Auto-Speakerphone enables loudspeaker away from your ear, and Auto-Answer picks up after 2, 3, 5, or 8 seconds on a headset.",
                         "smart"},
                        {"Which call apps are supported, and can I disable specific ones?",
                         "Dual-SIM calls, Messenger, Messenger Lite, WhatsApp, WhatsApp Business, Viber, Telegram, Telegram X, and TikTok. Toggle each app individually under Smart Call Features.",
                         "smart"},
                        {"Does VolCall drain my battery?",
                         "No. Sensors only run during an active call and turn off automatically when the call ends.",
                         ""}
                },
                {
                        {"Voice, Announcer & Privacy"},
                        {"Why isn't the Caller Announcer speaking?",
                         "Check if VolCall is Paused on Home, if Quiet Hours is active, or check Voice & Announcer for Respect Silent & Do Not Disturb and Headset-Only Privacy Mode.",
                         "voice"},
                        {"Can I change the voice, speed, loudness, and Call-Waiting cues?",
                         "Yes. Under Voice & Announcer, choose your TTS Engine, Voice, Speed (0.25x to 5.00x), Pitch, Volume, and Repeat settings. VolCall also ducks ringtones and media while speaking.",
                         "voice"},
                        {"Does VolCall require internet or collect data?",
                         "Call controls and the announcer work completely offline. Internet is only used to check online for new VolCall updates, with zero personal data collected.",
                         ""}
                }
        };

        final List<LinearLayout> answerContainers = new ArrayList<>();
        final List<TextView> chevronViews = new ArrayList<>();
        final int[] openIndex = {-1};
        int globalIdx = 0;

        for (String[][] group : groups) {
            LinearLayout card = makeCard(root);
            addSectionHeading(card, group[0][0]);

            for (int i = 1; i < group.length; i++) {
                final int idx = globalIdx++;
                final String q = group[i][0];
                final String a = group[i][1];
                final String actionTag = group[i][2];
                boolean hasMore = (i < group.length - 1);

                final LinearLayout qRow = new LinearLayout(this);
                qRow.setOrientation(LinearLayout.HORIZONTAL);
                qRow.setGravity(Gravity.CENTER_VERTICAL);
                qRow.setMinimumHeight(dp(56));
                qRow.setPadding(dp(2), dp(10), dp(2), dp(10));
                applyRipple(qRow);
                qRow.setClickable(true);
                qRow.setFocusable(true);

                TextView tvQ = new TextView(this);
                tvQ.setText(q);
                tvQ.setTextColor(cText);
                tvQ.setTextSize(15);
                tvQ.setTypeface(Typeface.DEFAULT_BOLD);
                tvQ.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

                final TextView tvChevron = new TextView(this);
                tvChevron.setText("▾");
                tvChevron.setTextColor(cAccent);
                tvChevron.setTextSize(18);
                tvChevron.setPadding(dp(12), 0, dp(4), 0);
                tvChevron.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

                qRow.addView(tvQ, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
                qRow.addView(tvChevron);

                final LinearLayout ansBox = new LinearLayout(this);
                ansBox.setOrientation(LinearLayout.VERTICAL);
                ansBox.setPadding(dp(2), dp(2), dp(2), dp(12));
                ansBox.setVisibility(View.GONE);

                TextView tvA = new TextView(this);
                tvA.setText(a);
                tvA.setTextColor(cSub);
                tvA.setTextSize(14);
                ansBox.addView(tvA);

                Button actionBtn = buildFaqActionButton(actionTag);
                if (actionBtn != null) {
                    LinearLayout.LayoutParams lpBtn = new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    lpBtn.topMargin = dp(8);
                    ansBox.addView(actionBtn, lpBtn);
                }

                qRow.setAccessibilityDelegate(new View.AccessibilityDelegate() {
                    @Override
                    public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                        super.onInitializeAccessibilityNodeInfo(host, info);
                        info.setClassName(Button.class.getName());
                        boolean expanded = (openIndex[0] == idx);
                        String state = expanded ? t("Expanded", "Nakabukas") : t("Collapsed", "Nakasara");
                        info.setContentDescription(q + ", " + state);
                        info.addAction(new AccessibilityNodeInfo.AccessibilityAction(
                                AccessibilityNodeInfo.ACTION_CLICK,
                                expanded ? t("Collapse", "Isara") : t("Expand", "Buksan")
                        ));
                    }
                });

                qRow.setOnClickListener(v -> {
                    boolean wasOpen = (openIndex[0] == idx);
                    if (openIndex[0] >= 0 && openIndex[0] < answerContainers.size()) {
                        answerContainers.get(openIndex[0]).setVisibility(View.GONE);
                        chevronViews.get(openIndex[0]).setText("▾");
                    }
                    if (wasOpen) {
                        openIndex[0] = -1;
                        ansBox.setVisibility(View.GONE);
                        tvChevron.setText("▾");
                        qRow.announceForAccessibility(t("Collapsed", "Nakasara"));
                    } else {
                        openIndex[0] = idx;
                        ansBox.setVisibility(View.VISIBLE);
                        tvChevron.setText("▴");
                        qRow.announceForAccessibility(a);
                    }
                });

                answerContainers.add(ansBox);
                chevronViews.add(tvChevron);
                card.addView(qRow);
                card.addView(ansBox);
                if (hasMore) addRowDivider(card);
            }
        }

        // 3. Compact Quick Actions Footer
        LinearLayout footerCard = makeCard(root);
        addSectionHeading(footerCard, t("Need More Help?", "Kailangan Pa ng Tulong?"));
        LinearLayout btnRow = new LinearLayout(this);
        btnRow.setOrientation(LinearLayout.HORIZONTAL);
        Button btnHow = makeSecondaryButton(t("How to Use", "Paano Gamitin"), v -> switchScreen(SCREEN_HOW_TO));
        Button btnTg = makeSecondaryButton(t("Open Telegram", "Buksan sa Telegram"), v -> openTelegramLink());
        LinearLayout.LayoutParams lp1 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        lp1.rightMargin = dp(8);
        btnRow.addView(btnHow, lp1);
        btnRow.addView(btnTg, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        footerCard.addView(btnRow);
    }

    private Button buildFaqActionButton(String tag) {
        if ("app_info".equals(tag)) {
            return makeSmallButton(t("Open App Info", "Buksan ang App Info"), v -> openAppInfo());
        }
        if ("autostart".equals(tag)) {
            return makeSmallButton(t("Open Autostart", "Buksan ang Autostart"), v -> openOemAutostartSettings());
        }
        if ("accessibility".equals(tag)) {
            return makeSmallButton(t("Open Accessibility", "Buksan ang Accessibility"),
                    v -> safeStartActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        }
        if ("smart".equals(tag)) {
            return makeSmallButton(t("Open Smart Call Features", "Buksan ang Smart Call Features"),
                    v -> switchScreen(SCREEN_SMART_CALLS));
        }
        if ("voice".equals(tag)) {
            return makeSmallButton(t("Open Voice & Announcer", "Buksan ang Boses at Announcer"),
                    v -> switchScreen(SCREEN_VOICE));
        }
        return null;
    }

    // ==================== TTS Speed, Pitch & Engine Dialogs ====================

    private String formatSpeedLabel(float v) {
        if (v <= 0.01f) return t("System Default", "System Default");
        return String.format(Locale.US, "%.2fx", v);
    }

    private String formatPitchLabel(float v) {
        if (v <= 0.01f) return t("System Default", "System Default");
        return String.format(Locale.US, "%.2fx", v);
    }

    private void showTtsSpeedDialog() {
        final float[] speeds = {
                0.0f, 0.25f, 0.50f, 0.75f, 1.00f, 1.25f, 1.50f, 1.75f, 2.00f,
                2.25f, 2.50f, 2.75f, 3.00f, 3.25f, 3.50f, 3.75f, 4.00f, 4.25f, 4.50f, 4.75f, 5.00f
        };
        final String[] labels = new String[speeds.length];
        float cur = prefs.getTtsSpeed();
        int checkedIdx = 0;
        float bestDiff = 999f;
        for (int i = 0; i < speeds.length; i++) {
            labels[i] = formatSpeedLabel(speeds[i]);
            float diff = Math.abs(cur - speeds[i]);
            if (diff < bestDiff) {
                bestDiff = diff;
                checkedIdx = i;
            }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("TTS Speed", "Bilis ng Boses"))
                .setSingleChoiceItems(labels, checkedIdx, (d, which) -> {
                    prefs.setTtsSpeed(speeds[which]);
                    feedback.reinitIfEngineChanged();
                    feedback.speakPreview(t("Speed " + labels[which], "Bilis " + labels[which]));
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showTtsPitchDialog() {
        final float[] pitches = {0.0f, 0.5f, 0.75f, 1.0f, 1.25f, 1.5f, 1.75f, 2.0f};
        final String[] labels = {
                t("System Default", "System Default"),
                "0.50x", "0.75x", "1.00x", "1.25x", "1.50x", "1.75x", "2.00x"
        };
        float cur = prefs.getTtsPitch();
        int checkedIdx = 0;
        float bestDiff = 999f;
        for (int i = 0; i < pitches.length; i++) {
            float diff = Math.abs(cur - pitches[i]);
            if (diff < bestDiff) { bestDiff = diff; checkedIdx = i; }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("TTS Pitch", "Tono ng Boses"))
                .setSingleChoiceItems(labels, checkedIdx, (d, which) -> {
                    prefs.setTtsPitch(pitches[which]);
                    feedback.reinitIfEngineChanged();
                    feedback.speakPreview(t("Pitch " + labels[which], "Tono " + labels[which]));
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showTtsEnginePicker() {
        List<TextToSpeech.EngineInfo> engines = feedback.getAvailableEngines();
        List<String> labels = new ArrayList<>();
        final List<String> pkgs = new ArrayList<>();
        labels.add(t("System Default", "System Default"));
        pkgs.add("");
        String cur = prefs.getTtsEngine();
        int checkedIdx = 0;
        for (TextToSpeech.EngineInfo e : engines) {
            if (e != null && e.name != null) {
                labels.add(e.label != null ? e.label : e.name);
                pkgs.add(e.name);
                if (e.name.equals(cur)) checkedIdx = pkgs.size() - 1;
            }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("TTS Engine", "TTS Engine"))
                .setSingleChoiceItems(labels.toArray(new String[0]), checkedIdx, (d, which) -> {
                    prefs.setTtsEngine(pkgs.get(which));
                    prefs.setTtsVoiceName("");
                    feedback.reinitIfEngineChanged();
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showTtsVoicePicker() {
        List<Voice> voices = feedback.getAvailableVoices();
        if (voices.isEmpty()) {
            Toast.makeText(this, t(
                    "No selectable offline voices for this engine. Use System TTS Settings.",
                    "Walang mapipiling offline na boses sa engine na ito. Gamitin ang System TTS Settings."
            ), Toast.LENGTH_LONG).show();
            return;
        }
        List<String> labels = new ArrayList<>();
        final List<String> names = new ArrayList<>();
        labels.add(t("System Default", "System Default"));
        names.add("");
        String cur = prefs.getTtsVoiceName();
        int checkedIdx = 0;
        for (Voice v : voices) {
            String loc = v.getLocale() != null ? v.getLocale().getDisplayName() : "";
            labels.add(loc.isEmpty() ? v.getName() : (loc + " (" + v.getName() + ")"));
            names.add(v.getName());
            if (v.getName().equals(cur)) checkedIdx = names.size() - 1;
        }
        new AlertDialog.Builder(this)
                .setTitle(t("TTS Voice", "Boses ng TTS"))
                .setSingleChoiceItems(labels.toArray(new String[0]), checkedIdx, (d, which) -> {
                    prefs.setTtsVoiceName(names.get(which));
                    feedback.reinitIfEngineChanged();
                    feedback.speakTestVoice();
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showTtsVolumeDialog() {
        final float[] vols = {0.2f, 0.4f, 0.6f, 0.8f, 1.0f};
        final String[] labels = {"20%", "40%", "60%", "80%", "100%"};
        float cur = prefs.getTtsVolume();
        int checkedIdx = vols.length - 1;
        float bestDiff = 999f;
        for (int i = 0; i < vols.length; i++) {
            float diff = Math.abs(cur - vols[i]);
            if (diff < bestDiff) { bestDiff = diff; checkedIdx = i; }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("TTS Volume", "Lakas ng Boses"))
                .setSingleChoiceItems(labels, checkedIdx, (d, which) -> {
                    prefs.setTtsVolume(vols[which]);
                    feedback.speakPreview(t("Volume " + labels[which], "Lakas " + labels[which]));
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showRepeatCountDialog() {
        final int[] counts = {1, 2, 3, 0};
        final String[] labels = {"1x", "2x", "3x", t("Continuous while ringing", "Tuloy-tuloy habang nagri-ring")};
        int cur = prefs.getAnnouncerRepeatCount();
        int checkedIdx = 1;
        for (int i = 0; i < counts.length; i++) {
            if (counts[i] == cur) { checkedIdx = i; break; }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("Repeat Count", "Ulit ng Pagbanggit"))
                .setSingleChoiceItems(labels, checkedIdx, (d, which) -> {
                    prefs.setAnnouncerRepeatCount(counts[which]);
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showStartDelayDialog() {
        final int[] msVals = {0, 1000, 2000, 3000};
        String[] labels = {t("0s (Instant)", "0s (Agad-agad)"), "1s", "2s", "3s"};
        int cur = prefs.getAnnouncerStartDelayMs();
        int sel = 0;
        for (int i = 0; i < msVals.length; i++) if (msVals[i] == cur) sel = i;
        new AlertDialog.Builder(this)
                .setTitle(t("Announce Start Delay", "Delay Bago Magsalita"))
                .setSingleChoiceItems(labels, sel, (d, which) -> {
                    prefs.setAnnouncerStartDelayMs(msVals[which]);
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showCallTimeReminderDialog() {
        final int[] minVals = {0, 5, 10, 15};
        String[] labels = {
                t("Off", "Off"),
                t("Every 5 minutes", "Tuwing 5 minuto"),
                t("Every 10 minutes", "Tuwing 10 minuto"),
                t("Every 15 minutes", "Tuwing 15 minuto")
        };
        int cur = prefs.getCallTimeReminderMin();
        int sel = 0;
        for (int i = 0; i < minVals.length; i++) if (minVals[i] == cur) sel = i;
        new AlertDialog.Builder(this)
                .setTitle(t("Call-Time Voice Reminder", "Paalala sa Tagal ng Tawag"))
                .setSingleChoiceItems(labels, sel, (d, which) -> {
                    prefs.setCallTimeReminderMin(minVals[which]);
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showRepeatDelayDialog() {
        final int[] delays = {1000, 2000, 3000};
        final String[] labels = {"1s", "2s", "3s"};
        int cur = prefs.getAnnouncerRepeatDelayMs();
        int checkedIdx = 1;
        for (int i = 0; i < delays.length; i++) {
            if (delays[i] == cur) { checkedIdx = i; break; }
        }
        new AlertDialog.Builder(this)
                .setTitle(t("Repeat Delay", "Pagitan ng Ulit"))
                .setSingleChoiceItems(labels, checkedIdx, (d, which) -> {
                    prefs.setAnnouncerRepeatDelayMs(delays[which]);
                    d.dismiss();
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void showAutoAnswerDialog() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(20), dp(12), dp(20), dp(8));

        addTitleSwitchRow(box, t("Enable Auto-Answer", "I-on ang Auto-Answer"),
                prefs.isAutoAnswerHeadsetEnabled(), v -> prefs.setAutoAnswerHeadsetEnabled(v), true);
        addTitleSwitchRow(box, t("Saved Contacts Only", "Saved Contacts Lang"),
                prefs.isAutoAnswerContactsOnly(), v -> prefs.setAutoAnswerContactsOnly(v), true);

        final TextView delayTv = new TextView(this);
        delayTv.setText(t("Answer Delay: ", "Delay bago Sagutin: ") + prefs.getAutoAnswerDelaySec() + "s");
        delayTv.setTextColor(cText);
        delayTv.setTextSize(15);
        delayTv.setTypeface(Typeface.DEFAULT_BOLD);
        delayTv.setPadding(0, dp(10), 0, dp(8));
        delayTv.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        box.addView(delayTv);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        int[] secs = {2, 3, 5, 8};
        for (int s : secs) {
            Button b = makeSmallButton(s + "s", v -> {
                prefs.setAutoAnswerDelaySec(s);
                delayTv.setText(t("Answer Delay: ", "Delay bago Sagutin: ") + s + "s");
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.rightMargin = dp(8);
            row.addView(b, lp);
        }
        box.addView(row);

        new AlertDialog.Builder(this)
                .setTitle(t("Auto-Answer on Headset", "Auto-Answer sa Headset"))
                .setView(box)
                .setPositiveButton(t("Done", "Tapos"), (d, w) -> renderScreen(false))
                .show();
    }

    private String buildVoipSummary() {
        int c = 0;
        if (prefs.isVoipMessengerEnabled()) c++;
        if (prefs.isVoipWhatsappEnabled()) c++;
        if (prefs.isVoipViberEnabled()) c++;
        if (prefs.isVoipTelegramEnabled()) c++;
        if (prefs.isVoipTiktokEnabled()) c++;
        return c + "/5 " + t("Enabled", "Naka-on");
    }

    private void showVoipAppsDialog() {
        final String[] names = {"Messenger", "WhatsApp", "Viber", "Telegram", "TikTok"};
        final boolean[] checked = {
                prefs.isVoipMessengerEnabled(),
                prefs.isVoipWhatsappEnabled(),
                prefs.isVoipViberEnabled(),
                prefs.isVoipTelegramEnabled(),
                prefs.isVoipTiktokEnabled()
        };
        new AlertDialog.Builder(this)
                .setTitle(t("VoIP Apps", "Mga VoIP App"))
                .setMultiChoiceItems(names, checked, (d, which, isChecked) -> checked[which] = isChecked)
                .setPositiveButton(t("Save", "I-save"), (d, w) -> {
                    prefs.setVoipMessengerEnabled(checked[0]);
                    prefs.setVoipWhatsappEnabled(checked[1]);
                    prefs.setVoipViberEnabled(checked[2]);
                    prefs.setVoipTelegramEnabled(checked[3]);
                    prefs.setVoipTiktokEnabled(checked[4]);
                    renderScreen(false);
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    // ==================== SAF Export / Import ====================

    private void launchExportJson() {
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/json");
        i.putExtra(Intent.EXTRA_TITLE, "volcall_backup.json");
        startActivityForResult(i, REQ_EXPORT_JSON);
    }

    private void launchImportJson() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, REQ_IMPORT_JSON);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (resultCode != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        if (requestCode == REQ_EXPORT_JSON) {
            try (OutputStream os = getContentResolver().openOutputStream(uri)) {
                if (os != null) {
                    os.write(prefs.exportJson().getBytes(StandardCharsets.UTF_8));
                    Toast.makeText(this, t("Settings exported", "Na-export na ang settings"), Toast.LENGTH_SHORT).show();
                }
            } catch (Throwable e) {
                Toast.makeText(this, t("Export failed", "Nabigo ang pag-export"), Toast.LENGTH_SHORT).show();
            }
        } else if (requestCode == REQ_IMPORT_JSON) {
            try (InputStream is = getContentResolver().openInputStream(uri)) {
                if (is != null) {
                    BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null) sb.append(line);
                    prefs.importJson(sb.toString());
                    feedback.reinitIfEngineChanged();
                    Toast.makeText(this, t("Settings imported", "Na-import na ang settings"), Toast.LENGTH_SHORT).show();
                    renderScreen(false);
                }
            } catch (Throwable e) {
                Toast.makeText(this, t("Invalid backup file", "Hindi valid ang backup file"), Toast.LENGTH_SHORT).show();
            }
        } else if (requestCode == REQ_PICK_TEST_RINGTONE) {
            if (pendingRingtoneAppKey != null && !pendingRingtoneAppKey.isEmpty()) {
                try {
                    getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
                } catch (Throwable ignored) {}
                prefs.setCustomTestRingtone(pendingRingtoneAppKey, uri.toString());
                Toast.makeText(this, t("Custom test ringtone saved!", "Na-save na ang custom test ringtone!"), Toast.LENGTH_SHORT).show();
            }
        }
    }

    // ==================== Back Press Exit Dialog ====================

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        handleBackNavigation();
    }

    private void handleBackNavigation() {
        if (currentScreen == SCREEN_VOICE || currentScreen == SCREEN_SMART_CALLS || currentScreen == SCREEN_HOW_TO || currentScreen == SCREEN_FAQ) {
            switchScreen(SCREEN_SETTINGS);
            return;
        }
        if (currentScreen == SCREEN_SETUP && prefs.isSetupDone()) {
            switchScreen(setupReturnScreen);
            return;
        }
        if (currentScreen == SCREEN_SETTINGS) {
            switchScreen(SCREEN_HOME);
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle(t("Exit VolCall?", "Isara ang VolCall?"))
                .setMessage(t("VolCall stays active in the background when minimized.",
                        "Mananatiling aktibo ang VolCall sa background kapag naka-minimize."))
                .setNegativeButton(t("No", "Hindi"), null)
                .setNeutralButton(t("Minimize", "I-minimize"), (d, w) -> moveTaskToBack(true))
                .setPositiveButton(t("Yes", "Oo"), (d, w) -> finish())
                .show();
    }

    // ==================== System Helpers ====================

    private boolean hasPerm(String perm) {
        return checkSelfPermission(perm) == PackageManager.PERMISSION_GRANTED;
    }

    private boolean isNotificationAccessEnabled() {
        try {
            String flat = Settings.Secure.getString(getContentResolver(), "enabled_notification_listeners");
            return flat != null && flat.contains(getPackageName());
        } catch (Throwable ignored) {
            return false;
        }
    }

    private boolean isBatteryUnrestricted() {
        try {
            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            return pm != null && pm.isIgnoringBatteryOptimizations(getPackageName());
        } catch (Throwable ignored) {
            return false;
        }
    }

    private void openAppInfo() {
        safeStartActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
    }

    private void openNotificationSettings() {
        Intent i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
        i.putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
        safeStartActivity(i);
    }

    private void openBatteryOptimization() {
        try {
            startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())));
        } catch (Throwable t) {
            safeStartActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
        }
    }

    private String formatHour12(int hour24) {
        int h = hour24 % 12;
        if (h == 0) h = 12;
        return h + ":00 " + (hour24 < 12 ? "AM" : "PM");
    }

    private void showQuietHoursDialog() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(20), dp(12), dp(20), dp(8));

        addTitleSwitchRow(box, t("Enable Quiet Hours", "I-on ang Oras ng Tahimik"),
                prefs.isQuietHoursEnabled(), v -> prefs.setQuietHoursEnabled(v), true);

        final TextView rangeTv = new TextView(this);
        rangeTv.setText(formatHour12(prefs.getQuietStartHour()) + " - " + formatHour12(prefs.getQuietEndHour()));
        rangeTv.setTextColor(cText);
        rangeTv.setTextSize(15);
        rangeTv.setTypeface(Typeface.DEFAULT_BOLD);
        rangeTv.setPadding(0, dp(10), 0, dp(10));
        rangeTv.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        box.addView(rangeTv);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        Button btnStart = makeSmallButton(t("Start Time", "Simula"), v -> showHourPicker(true, rangeTv));
        Button btnEnd = makeSmallButton(t("End Time", "Tapos"), v -> showHourPicker(false, rangeTv));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = dp(8);
        row.addView(btnStart, lp);
        row.addView(btnEnd);
        box.addView(row);

        new AlertDialog.Builder(this)
                .setTitle(t("Quiet Hours", "Oras ng Tahimik"))
                .setView(box)
                .setPositiveButton(t("Done", "Tapos"), (d, w) -> renderScreen(false))
                .show();
    }

    private void showHourPicker(final boolean isStart, final TextView rangeTv) {
        final String[] hours = new String[24];
        for (int i = 0; i < 24; i++) hours[i] = formatHour12(i);
        int cur = isStart ? prefs.getQuietStartHour() : prefs.getQuietEndHour();
        new AlertDialog.Builder(this)
                .setTitle(isStart ? t("Quiet Start Time", "Simula ng Tahimik") : t("Quiet End Time", "Tapos ng Tahimik"))
                .setSingleChoiceItems(hours, cur, (d, which) -> {
                    if (isStart) prefs.setQuietStartHour(which);
                    else prefs.setQuietEndHour(which);
                    rangeTv.setText(formatHour12(prefs.getQuietStartHour()) + " - " + formatHour12(prefs.getQuietEndHour()));
                    d.dismiss();
                })
                .setNegativeButton(t("Cancel", "Kanselahin"), null)
                .show();
    }

    private void openOemAutostartSettings() {
        String mfr = Build.MANUFACTURER != null ? Build.MANUFACTURER.toLowerCase(Locale.ROOT) : "";
        String[][] candidates;
        if (mfr.contains("oppo") || mfr.contains("realme") || mfr.contains("oneplus")) {
            candidates = new String[][]{
                    {"com.coloros.safecenter", "com.coloros.safecenter.permission.startup.StartupAppListActivity"},
                    {"com.oplus.battery", "com.oplus.powermanager.fuelgaue.PowerUsageModelActivity"},
                    {"com.coloros.safecenter", "com.coloros.safecenter.startupapp.StartupAppListActivity"},
                    {"com.oppo.safe", "com.oppo.safe.permission.startup.StartupAppListActivity"}
            };
        } else if (mfr.contains("xiaomi") || mfr.contains("redmi") || mfr.contains("poco")) {
            candidates = new String[][]{
                    {"com.miui.securitycenter", "com.miui.permcenter.autostart.AutoStartManagementActivity"}
            };
        } else if (mfr.contains("vivo") || mfr.contains("iqoo")) {
            candidates = new String[][]{
                    {"com.iqoo.secure", "com.iqoo.secure.ui.phoneoptimize.AddWhiteListActivity"},
                    {"com.vivo.permissionmanager", "com.vivo.permissionmanager.activity.BgStartUpManagerActivity"}
            };
        } else if (mfr.contains("huawei") || mfr.contains("honor")) {
            candidates = new String[][]{
                    {"com.huawei.systemmanager", "com.huawei.systemmanager.startupmgr.ui.StartupNormalAppListActivity"},
                    {"com.huawei.systemmanager", "com.huawei.systemmanager.optimize.process.ProtectActivity"}
            };
        } else if (mfr.contains("samsung")) {
            candidates = new String[][]{
                    {"com.samsung.android.lool", "com.samsung.android.sm.battery.ui.BatteryActivity"},
                    {"com.samsung.android.sm", "com.samsung.android.sm.battery.ui.BatteryActivity"}
            };
        } else if (mfr.contains("infinix") || mfr.contains("tecno") || mfr.contains("itel")) {
            candidates = new String[][]{
                    {"com.transsion.phonemaster", "com.cyin.himgr.autostart.AutoStartActivity"},
                    {"com.transsion.phonemanager", "com.cyin.himgr.autostart.AutoStartActivity"}
            };
        } else {
            candidates = new String[0][0];
        }
        Toast.makeText(this, t(
                "Allow background activity, Auto-launch, and lock VolCall in Recent Apps.",
                "I-allow ang background activity, Auto-launch, at i-lock ang VolCall sa Recent Apps."
        ), Toast.LENGTH_LONG).show();
        for (String[] c : candidates) {
            try {
                Intent i = new Intent();
                i.setComponent(new ComponentName(c[0], c[1]));
                startActivity(i);
                return;
            } catch (Throwable ignored) {}
        }
        openAppInfo();
    }

    private void openTelegramLink() {
        try {
            Intent tg = new Intent(Intent.ACTION_VIEW, Uri.parse("tg://resolve?domain=rey0311"));
            tg.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(tg);
            return;
        } catch (Throwable ignored) {}
        Intent web = new Intent(Intent.ACTION_VIEW, Uri.parse("https://t.me/rey0311"));
        web.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        safeStartActivity(web);
    }

    private void safeStartActivity(Intent i) {
        try {
            startActivity(i);
        } catch (Throwable e) {
            Toast.makeText(this, t("Cannot open screen", "Hindi mabuksan"), Toast.LENGTH_SHORT).show();
        }
    }

    // ==================== TalkBack-First Material UI Builders ====================

    private void applyRipple(View v) {
        try {
            TypedValue out = new TypedValue();
            if (getTheme().resolveAttribute(android.R.attr.selectableItemBackground, out, true)) {
                v.setBackgroundResource(out.resourceId);
            }
        } catch (Throwable ignored) {}
    }

    private void addRowDivider(LinearLayout parent) {
        View div = new View(this);
        div.setBackgroundColor(cStroke);
        div.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, dp(1)));
        parent.addView(div, lp);
    }

    private void buildStickyTopBar(LinearLayout topBarWrap) {
        if (currentScreen == SCREEN_WELCOME) return;
        String title;
        View.OnClickListener leftBack = null;
        String rightText = null;
        View.OnClickListener rightClick = null;

        if (currentScreen == SCREEN_HOME) {
            title = "VolCall";
            rightText = t("Settings", "Settings");
            rightClick = v -> switchScreen(SCREEN_SETTINGS);
        } else if (currentScreen == SCREEN_SETTINGS) {
            title = t("Settings", "Settings");
            leftBack = v -> switchScreen(SCREEN_HOME);
        } else if (currentScreen == SCREEN_VOICE) {
            title = t("Voice & Announcer", "Boses at Announcer");
            leftBack = v -> switchScreen(SCREEN_SETTINGS);
        } else if (currentScreen == SCREEN_SMART_CALLS) {
            title = t("Smart Call Features", "Smart Call Features");
            leftBack = v -> switchScreen(SCREEN_SETTINGS);
        } else if (currentScreen == SCREEN_SETUP) {
            title = t("Permissions", "Mga Permission");
            if (prefs.isSetupDone()) leftBack = v -> switchScreen(setupReturnScreen);
        } else if (currentScreen == SCREEN_HOW_TO) {
            title = t("How to Use", "Paano Gamitin");
            leftBack = v -> switchScreen(SCREEN_SETTINGS);
        } else {
            title = t("FAQ", "FAQ");
            leftBack = v -> switchScreen(SCREEN_SETTINGS);
        }

        int screenW = getResources().getDisplayMetrics().widthPixels;
        int maxColW = Math.min(screenW, dp(600));
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setMinimumHeight(dp(56));
        bar.setPadding(dp(16), dp(8), dp(16), dp(8));

        if (leftBack != null) {
            Button backBtn = makeSmallButton("←", leftBack);
            backBtn.setContentDescription(t("Back", "Balik"));
            backBtn.setMinWidth(dp(48));
            backBtn.setPadding(dp(12), dp(8), dp(12), dp(8));
            LinearLayout.LayoutParams lpBack = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lpBack.rightMargin = dp(12);
            bar.addView(backBtn, lpBack);
        }

        TextView tv = new TextView(this);
        tv.setText(title);
        tv.setTextColor(cText);
        tv.setTextSize(21);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setSingleLine(true);
        tv.setEllipsize(TextUtils.TruncateAt.END);
        tv.setAccessibilityHeading(true);
        bar.addView(tv, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        if (rightText != null && rightClick != null) {
            bar.addView(makeSmallButton(rightText, rightClick));
        }

        topBarWrap.addView(bar, new LinearLayout.LayoutParams(maxColW, ViewGroup.LayoutParams.WRAP_CONTENT));
    }

    private LinearLayout makeCard(LinearLayout parent) {
        return makeTintedCard(parent, cCard, cStroke);
    }

    private LinearLayout makeTintedCard(LinearLayout parent, int fillColor, int strokeColor) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(18), dp(16), dp(18), dp(14));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(fillColor);
        bg.setCornerRadius(dp(20));
        bg.setStroke(dp(1), strokeColor);
        card.setBackground(bg);
        if (!darkTheme) {
            card.setElevation(dp(1));
        }

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = dp(12);
        parent.addView(card, lp);
        return card;
    }

    private TextView makeStatusPill(String text, int fgColor, int bgColor) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTextColor(fgColor);
        tv.setTextSize(13);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setPadding(dp(12), dp(5), dp(12), dp(5));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(bgColor);
        bg.setCornerRadius(dp(999));
        tv.setBackground(bg);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tv.setLayoutParams(lp);
        return tv;
    }

    private void addSectionHeading(LinearLayout parent, String s) {
        TextView tv = new TextView(this);
        tv.setText(s);
        tv.setTextColor(cAccent);
        tv.setTextSize(14);
        tv.setTypeface(Typeface.DEFAULT_BOLD);
        tv.setPadding(0, 0, 0, dp(6));
        tv.setAccessibilityHeading(true);
        parent.addView(tv);
    }


    private void addSub(LinearLayout parent, String s) {
        TextView tv = new TextView(this);
        tv.setText(s);
        tv.setTextColor(cSub);
        tv.setTextSize(14);
        tv.setPadding(0, dp(4), 0, 0);
        parent.addView(tv);
    }

    private void addSpacer(LinearLayout parent, int heightDp) {
        View v = new View(this);
        v.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        parent.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(heightDp)));
    }

    // 1-swipe TalkBack-accurate Title-Only Switch Row (56dp min height + ripple)
    private Switch addTitleSwitchRow(LinearLayout parent, final String title, boolean checked, final OnBoolChanged cb, boolean addDivider) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setMinimumHeight(dp(56));
        row.setPadding(dp(2), dp(10), dp(2), dp(10));
        applyRipple(row);
        row.setClickable(true);
        row.setFocusable(true);

        TextView tvT = new TextView(this);
        tvT.setText(title);
        tvT.setTextColor(cText);
        tvT.setTextSize(16);
        tvT.setTypeface(Typeface.DEFAULT_BOLD);
        tvT.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

        final Switch sw = new Switch(this);
        sw.setChecked(checked);
        sw.setClickable(false);
        sw.setFocusable(false);
        sw.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        try {
            int[][] states = new int[][]{new int[]{android.R.attr.state_checked}, new int[]{}};
            sw.setThumbTintList(new ColorStateList(states, new int[]{cAccent, cSub}));
            sw.setTrackTintList(new ColorStateList(states, new int[]{cAccentBg, cStroke}));
        } catch (Throwable ignored) {}

        row.addView(tvT, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row.addView(sw);

        row.setAccessibilityDelegate(new View.AccessibilityDelegate() {
            @Override
            public void onInitializeAccessibilityEvent(View host, AccessibilityEvent event) {
                super.onInitializeAccessibilityEvent(host, event);
                event.setClassName(Switch.class.getName());
                event.setChecked(sw.isChecked());
            }

            @Override
            public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                super.onInitializeAccessibilityNodeInfo(host, info);
                info.setClassName(Switch.class.getName());
                info.setCheckable(true);
                info.setChecked(sw.isChecked());
                info.setContentDescription(title);
                info.addAction(new AccessibilityNodeInfo.AccessibilityAction(
                        AccessibilityNodeInfo.ACTION_CLICK,
                        sw.isChecked() ? t("Turn off", "I-off") : t("Turn on", "I-on")));
            }
        });

        row.setOnClickListener(v -> {
            boolean next = !sw.isChecked();
            sw.setChecked(next);
            cb.onChanged(next);
            row.sendAccessibilityEvent(AccessibilityEvent.TYPE_VIEW_CLICKED);
        });

        parent.addView(row);
        if (addDivider) addRowDivider(parent);
        return sw;
    }

    private void addActionRow(LinearLayout parent, final String title, final String value, View.OnClickListener click, boolean addDivider) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setMinimumHeight(dp(56));
        row.setPadding(dp(2), dp(10), dp(2), dp(10));
        applyRipple(row);
        row.setClickable(true);
        row.setFocusable(true);
        row.setOnClickListener(click);

        LinearLayout textCol = new LinearLayout(this);
        textCol.setOrientation(LinearLayout.VERTICAL);
        textCol.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);

        TextView tvT = new TextView(this);
        tvT.setText(title);
        tvT.setTextColor(cText);
        tvT.setTextSize(15);
        tvT.setTypeface(Typeface.DEFAULT_BOLD);
        tvT.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        textCol.addView(tvT);

        if (value != null && !value.isEmpty()) {
            TextView tvV = new TextView(this);
            tvV.setText(value);
            tvV.setTextColor(cSub);
            tvV.setTextSize(13);
            tvV.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            textCol.addView(tvV);
        }
        row.addView(textCol, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        TextView tvChev = new TextView(this);
        tvChev.setText("›");
        tvChev.setTextColor(cSub);
        tvChev.setTextSize(20);
        tvChev.setPadding(dp(10), 0, dp(4), 0);
        tvChev.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        row.addView(tvChev);

        row.setAccessibilityDelegate(new View.AccessibilityDelegate() {
            @Override
            public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
                super.onInitializeAccessibilityNodeInfo(host, info);
                info.setClassName(Button.class.getName());
                info.setContentDescription(value != null && !value.isEmpty() ? title + ", " + value : title);
            }
        });

        parent.addView(row);
        if (addDivider) addRowDivider(parent);
    }

    private Button makePrimaryButton(String text, View.OnClickListener click) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(cOnAccent);
        b.setTextSize(15);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setMinimumHeight(dp(48));
        b.setMinHeight(dp(48));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(cAccent);
        bg.setCornerRadius(dp(999));
        b.setBackground(bg);
        b.setPadding(dp(20), dp(12), dp(20), dp(12));
        b.setOnClickListener(click);
        return b;
    }

    private Button makeSecondaryButton(String text, View.OnClickListener click) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(cAccent);
        b.setTextSize(14);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setMinimumHeight(dp(48));
        b.setMinHeight(dp(48));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(cAccentBg);
        bg.setCornerRadius(dp(999));
        bg.setStroke(dp(1), cStroke);
        b.setBackground(bg);
        b.setPadding(dp(18), dp(10), dp(18), dp(10));
        b.setOnClickListener(click);
        return b;
    }

    private Button makeSmallButton(String text, View.OnClickListener click) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(cAccent);
        b.setTextSize(14);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setMinimumHeight(dp(48));
        b.setMinHeight(dp(48));
        b.setMinWidth(dp(64));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(cCard);
        bg.setCornerRadius(dp(999));
        bg.setStroke(dp(1), cStroke);
        b.setBackground(bg);
        b.setPadding(dp(16), dp(10), dp(16), dp(10));
        b.setOnClickListener(click);
        return b;
    }

    private interface OnBoolChanged {
        void onChanged(boolean value);
    }
}
''')

# 11. Compile Resources (aapt2), Java (javac --release 11 -encoding UTF-8), DEX (d8 --min-api 29), Package & Sign
AAPT2 = f"{SDK_ROOT}/build-tools/35.0.0/aapt2"
D8 = f"{SDK_ROOT}/build-tools/35.0.0/d8"
ZIPALIGN = f"{SDK_ROOT}/build-tools/35.0.0/zipalign"
APKSIGNER = f"{SDK_ROOT}/build-tools/35.0.0/apksigner"
ANDROID_JAR = f"{SDK_ROOT}/platforms/android-35/android.jar"

for req_tool in [AAPT2, D8, ZIPALIGN, APKSIGNER, ANDROID_JAR]:
    if not os.path.exists(req_tool):
        raise FileNotFoundError(f"Missing Android SDK tool: {req_tool}. Re-run cell to finish SDK download.")

# Optional: bundle pre-generated ElevenLabs offline voice packs into assets/voices/vXX/*.mp3
ASSETS_DIR = f"{PROJECT_DIR}/assets"
if os.path.exists(ASSETS_DIR):
    shutil.rmtree(ASSETS_DIR)
os.makedirs(ASSETS_DIR, exist_ok=True)
voice_src_candidates = ["/content/drive/MyDrive/VolCall_Voices", "/content/VolCall_Voices"]
bundled_voices = 0
for vroot in voice_src_candidates:
    if os.path.isdir(vroot):
        for name in sorted(os.listdir(vroot)):
            vp = os.path.join(vroot, name)
            if os.path.isdir(vp) and name.startswith("v") and len(name) == 3 and name[1:].isdigit():
                mp3s = [fn for fn in os.listdir(vp) if fn.endswith(".mp3")]
                if mp3s:
                    dst_vp = os.path.join(ASSETS_DIR, "voices", name)
                    os.makedirs(dst_vp, exist_ok=True)
                    for fn in mp3s:
                        shutil.copy2(os.path.join(vp, fn), os.path.join(dst_vp, fn))
                    bundled_voices += 1
        if bundled_voices > 0:
            print(f"Bundled {bundled_voices} offline ElevenLabs voice pack(s) from {vroot}")
            break
if bundled_voices == 0:
    print("No offline ElevenLabs voice packs found yet — using smart tts.setVoice() fallback.")

run(f"{AAPT2} compile --dir {PROJECT_DIR}/res -o {PROJECT_DIR}/build/res.zip")
assets_flag = f"-A {shlex.quote(ASSETS_DIR)} " if bundled_voices > 0 else ""
run(
    f"{AAPT2} link -I {ANDROID_JAR} "
    f"-0 .wav -0 .mp3 "
    f"{assets_flag}"
    f"--manifest {PROJECT_DIR}/AndroidManifest.xml "
    f"-o {PROJECT_DIR}/build/unsigned.apk "
    f"--java {PROJECT_DIR}/build/gen "
    f"{PROJECT_DIR}/build/res.zip"
)

java_files = glob.glob(f"{PROJECT_DIR}/src/**/*.java", recursive=True) + glob.glob(f"{PROJECT_DIR}/build/gen/**/*.java", recursive=True)
quoted_java = " ".join(shlex.quote(f) for f in java_files)
run(f"javac --release 11 -encoding UTF-8 -Xlint:-deprecation -cp {shlex.quote(ANDROID_JAR)} -d {PROJECT_DIR}/build/classes {quoted_java}")

class_files = glob.glob(f"{PROJECT_DIR}/build/classes/**/*.class", recursive=True)
quoted_classes = " ".join(shlex.quote(f) for f in class_files)
run(f"{D8} --min-api 29 --lib {shlex.quote(ANDROID_JAR)} --output {PROJECT_DIR}/build/dex {quoted_classes}")

dex_files = sorted(glob.glob(f"{PROJECT_DIR}/build/dex/classes*.dex"))
if not dex_files:
    raise FileNotFoundError("No classes*.dex generated by d8.")
quoted_dex = " ".join(shlex.quote(f) for f in dex_files)
run(f"zip -0 -j -q {PROJECT_DIR}/build/unsigned.apk {quoted_dex}")
run(f"{ZIPALIGN} -f -p 4 {PROJECT_DIR}/build/unsigned.apk {PROJECT_DIR}/build/aligned.apk")

if os.path.exists(KEYSTORE_PATH):
    print(f"Using permanent signing keystore: {KEYSTORE_PATH}")
else:
    run(
        f"keytool -genkeypair -v -keystore {shlex.quote(KEYSTORE_PATH)} "
        f"-alias volcall -keyalg RSA -keysize 2048 -validity 10000 "
        f"-storepass volcall123 -keypass volcall123 "
        f"-dname 'CN=Rey Buenaventura, OU=VolCall, O=VolCall, L=PH, S=PH, C=PH'"
    )

run(
    f"{APKSIGNER} sign --ks {shlex.quote(KEYSTORE_PATH)} "
    f"--ks-key-alias volcall --ks-pass pass:volcall123 --key-pass pass:volcall123 "
    f"--out {shlex.quote(APK_OUT)} {PROJECT_DIR}/build/aligned.apk"
)
run(f"{APKSIGNER} verify {shlex.quote(APK_OUT)}")

if DRIVE_MOUNTED:
    drive_apk = "/content/drive/MyDrive/" + os.path.basename(APK_OUT)
    shutil.copy2(APK_OUT, drive_apk)
    print(f"Copied signed APK backup to Google Drive: {drive_apk}")

print(f"\n✅ BUILD SUCCESSFUL! Signed APK ready at: {APK_OUT} ({os.path.getsize(APK_OUT):,} bytes)")
