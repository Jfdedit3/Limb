from pathlib import Path
import sys

root=Path(sys.argv[1])
lib=root/'limbo-android-lib'
arm=root/'limbo-android-arm'
def edit(p, old, new):
    s=p.read_text()
    if old not in s: raise RuntimeError(f"Missing patch anchor: {p}: {old[:90]}")
    p.write_text(s.replace(old,new,1))
p=lib/'src/main/java/com/max2idea/android/limbo/jni/VMExecutor.java'
edit(p,'        addAccelerationOptions(paramsList);\n        return paramsList.toArray(new String[0]);','''        addAccelerationOptions(paramsList);
        if (LimboApplication.arch == Config.Arch.arm64) {
            configureLimbArm64(context, paramsList);
        }
        return paramsList.toArray(new String[0]);''')
edit(p,'    private void addStateOptions(ArrayList<String> paramsList) {','''    // Normalize the generated arguments for the ARM64 virt board.
    private void configureLimbArm64(Context context, ArrayList<String> args) throws Exception {
        java.io.File firmware = new java.io.File(context.getFilesDir(), "AAVMF_CODE_v1.fd");
        String machineId = java.util.UUID.nameUUIDFromBytes(
            MachineController.getInstance().getMachineSaveDir().getBytes(java.nio.charset.StandardCharsets.UTF_8)).toString();
        java.io.File vars = new java.io.File(context.getFilesDir(), "AAVMF_VARS_" + machineId + ".fd");
        installLimbFlash(context, "AAVMF_CODE.fd", firmware);
        installLimbFlash(context, "AAVMF_VARS.fd", vars);
        ArrayList<String> out = new ArrayList<>();
        out.add(args.get(0));
        boolean cd = false;
        int disk = 0;
        for (int i = 1; i < args.size(); i++) {
            String flag = args.get(i);
            if (flag.equals("-enable-kvm") || flag.equals("-no-acpi") ||
                flag.equals("-no-hpet") || flag.equals("-nographic") || flag.equals("-usb")) continue;
            if (flag.equals("-M") || flag.equals("-machine") || flag.equals("-cpu") ||
                flag.equals("-accel") || flag.equals("-bios") || flag.equals("-vga") ||
                flag.equals("-boot")) { i++; continue; }
            if (flag.equals("-device") && i+1 < args.size() &&
                (args.get(i+1).startsWith("virtio-gpu") || args.get(i+1).startsWith("usb-") || args.get(i+1).startsWith("qemu-xhci"))) { i++; continue; }
            if (flag.equals("-drive") && i+1 < args.size()) {
                String spec = args.get(++i);
                if (spec.contains("media=cdrom")) {
                    if (cd) throw new java.io.IOException("Only one ARM64 ISO is supported");
                    cd = true;
                    spec = spec.replaceAll("(^|,)index=[^,]*", "")
                        .replaceAll("(^|,)if=[^,]*", "")
                        .replaceAll("^,", "");
                    // Ubuntu hybrid ISO: expose as read-only VirtIO block, as in Canonical's ARM64 guide.
                    spec = spec.replace("media=cdrom", "media=disk");
                    out.add("-drive"); out.add("if=none,id=limbcd,readonly=on,format=raw," + spec);
                    out.add("-device"); out.add("virtio-blk-pci,id=limbcddev,drive=limbcd,bootindex=1");
                } else if (spec.contains("media=disk") && !spec.contains("file=fat:")) {
                    spec = spec.replaceAll("(^|,)index=[^,]*", "")
                        .replaceAll("(^|,)if=[^,]*", "")
                        .replaceAll("^,", "");
                    String id = "limbdisk" + disk;
                    out.add("-drive"); out.add("if=none,id=" + id + "," + spec);
                    out.add("-device"); out.add("virtio-blk-pci,drive=" + id + ",bootindex=" + (2+disk++));
                } else { out.add(flag); out.add(spec); }
                continue;
            }
            out.add(flag);
        }
        out.add("-M"); out.add("virt,gic-version=3");
        out.add("-cpu"); out.add("max");
        out.add("-accel"); out.add("tcg,thread=multi");
        out.add("-drive"); out.add("if=pflash,format=raw,unit=0,readonly=on,file=" + firmware.getAbsolutePath());
        out.add("-drive"); out.add("if=pflash,format=raw,unit=1,file=" + vars.getAbsolutePath());
        out.add("-device"); out.add("virtio-gpu-pci");
        out.add("-device"); out.add("qemu-xhci,id=limbinput");
        out.add("-device"); out.add("usb-kbd,bus=limbinput.0");
        out.add("-device"); out.add("usb-tablet,bus=limbinput.0");
        args.clear(); args.addAll(out);
    }

    private static void installLimbFlash(Context context, String asset, java.io.File file) throws Exception {
        final long size = 67108864L;
        if (file.isFile() && file.length() == size) return;
        java.io.File tmp = new java.io.File(file.getAbsolutePath() + ".tmp");
        try (java.io.InputStream in = context.getAssets().open("limb/" + asset);
             java.io.FileOutputStream out = new java.io.FileOutputStream(tmp)) {
            byte[] b = new byte[65536]; int n;
            while ((n = in.read(b)) != -1) out.write(b, 0, n);
            out.getFD().sync();
        }
        if (tmp.length() != size || !tmp.renameTo(file)) {
            tmp.delete(); throw new java.io.IOException("Invalid ARM64 UEFI flash: " + asset);
        }
    }

    private void addStateOptions(ArrayList<String> paramsList) {''')
# Hide KVM and default to ARM64; retain official file picker and emulator UI.
p=arm/'src/main/java/com/limbo/emu/main/arm/LimboEmuActivity.java'
edit(p,'Config.enableKVM = true;', 'Config.enableKVM = false;')
p=arm/'build.gradle'
edit(p,'applicationId "com.limbo.emu.main.arm"', 'applicationId "com.jfdedit3.limb"')
edit(p,'ndk { abiFilters "armeabi-v7a","arm64-v8a", "x86", "x86_64" }','ndk { abiFilters "arm64-v8a" }')
p=arm/'src/main/AndroidManifest.xml'
edit(p,'Limbo ARM Emulator','Limb ARM64')
edit(p,'android:label="Limbo ARM"','android:label="Limb ARM64"')
edit(p,'android:name="LimboEmuActivity"','android:name="com.limbo.emu.main.arm.LimboEmuActivity"')
# Avoid retired JCenter, keep AndroidX and Google's Maven.
p=root/'build.gradle'
p.write_text(p.read_text().replace('jcenter()', 'mavenCentral()'))
# The native renderer uses VNC/SDL; disable Android HWUI to avoid the observed mutex abort.
p=lib/'src/main/AndroidManifest.xml'
edit(p,'android:hardwareAccelerated="true"','android:hardwareAccelerated="false"')
(root/'settings.gradle').write_text("include ':limbo-android-lib', ':limbo-android-arm'\n")
print("Applied ARM64 fixes")

# Install the in-app updater and its private APK-sharing provider.
import shutil
import os
shutil.copyfile(Path(__file__).with_name('LimbUpdater.java'),
    lib/'src/main/java/com/max2idea/android/limbo/main/LimbUpdater.java')
p=lib/'src/main/java/com/max2idea/android/limbo/main/LimboSettingsManager.java'
edit(p,'    public void addPrefs() {','''    private LimbUpdater limbUpdater;

    public void addPrefs() {''')
edit(p,'        if(Config.enableSoftwareUpdates)\n            addPreferencesFromResource(R.xml.software_updates);','''        limbUpdater = new LimbUpdater(this);
        android.preference.PreferenceScreen updates = getPreferenceManager().createPreferenceScreen(this);
        updates.setTitle("Mises à jour");
        updates.setSummary("Version installée : " + limbUpdater.version());
        getPreferenceScreen().addPreference(updates);
        android.preference.Preference check = new android.preference.Preference(this);
        check.setTitle("Rechercher une mise à jour");
        check.setSummary("GitHub Releases · Limb ARM64");
        check.setOnPreferenceClickListener(pref -> { limbUpdater.check(false); return true; });
        updates.addPreference(check);
        android.preference.CheckBoxPreference auto = new android.preference.CheckBoxPreference(this);
        auto.setKey("limb_auto_update");
        auto.setTitle("Téléchargement automatique");
        auto.setSummary("Vérifier et télécharger à l'ouverture des paramètres");
        auto.setDefaultValue(false);
        updates.addPreference(auto);
        android.preference.Preference install = new android.preference.Preference(this);
        install.setTitle("Installer l’APK téléchargé");
        install.setOnPreferenceClickListener(pref -> { limbUpdater.install(); return true; });
        updates.addPreference(install);
        if (auto.isChecked()) limbUpdater.check(true);''')
# Java 8 lambdas for the legacy Android Gradle plugin.
for module in (lib, arm):
    p=module/'build.gradle'
    edit(p,'android {','''android {
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_1_8
        targetCompatibility JavaVersion.VERSION_1_8
    }''')
p=arm/'src/main/AndroidManifest.xml'
edit(p,'    <application','    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n    <application')
edit(p,'        <activity','''        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="\${applicationId}.updates"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/limb_update_paths" />
        </provider>
        <activity'''.replace(r'\$', '$'))
paths=arm/'src/main/res/xml/limb_update_paths.xml'
paths.parent.mkdir(parents=True, exist_ok=True)
paths.write_text('<paths xmlns:android="http://schemas.android.com/apk/res/android"><cache-path name="updates" path="limb-updates/" /></paths>\n')
# A monotonically increasing version for each GitHub Actions run.
version=60001+int(os.environ.get('GITHUB_RUN_NUMBER','1'))
p=arm/'build.gradle'
edit(p,'        applicationId "com.jfdedit3.limb"',f'        applicationId "com.jfdedit3.limb"\n        versionCode {version}\n        versionName "1.0.{version-60001}"')
print("Applied Limb updater")

# SDL-only keyboard bar; existing display and native SDL input pipeline are retained.
shutil.copyfile(Path(__file__).with_name('LimbKeyboard.java'),
    lib/'src/main/java/com/max2idea/android/limbo/main/LimbKeyboard.java')
p=lib/'src/main/java/com/max2idea/android/limbo/main/LimboSDLActivity.java'
edit(p,'    private ViewListener viewListener;','    private ViewListener viewListener;\n    private LimbKeyboard limbKeyboard;')
edit(p,'        setupToolBar();\n        showHints();','''        setupToolBar();
        limbKeyboard = new LimbKeyboard(this,
            (android.widget.LinearLayout) findViewById(R.id.main_layout),
            (code, down) -> sendKeyEvent(null, code, down));
        getWindow().setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        showHints();''')
edit(p,'    public void onDestroy() {\n        mNextNativeState','    public void onDestroy() {\n        if (limbKeyboard != null) limbKeyboard.close();\n        mNextNativeState')
p=lib/'src/main/res/layout/limbo_sdl.xml'
edit(p,'        android:id="@+id/top_layout"\n        android:layout_width="match_parent"\n        android:layout_height="match_parent"','        android:id="@+id/top_layout"\n        android:layout_width="match_parent"\n        android:layout_height="0dp"\n        android:layout_weight="1"')
print("Applied SDL keyboard and ARM64 USB input fixes")

# Java class namespace remains upstream, but Android application ID is Limb.
p=lib/'src/main/java/com/max2idea/android/limbo/main/LimboApplication.java'
s=p.read_text()
old='context.getClass().getPackage().getName()'
assert s.count(old)==2, "Unexpected package lookup count"
p.write_text(s.replace(old,'context.getPackageName()'))
p=lib/'src/main/java/com/max2idea/android/limbo/files/FileUtils.java'
edit(p,'LimboApplication.getInstance().getClass().getPackage().getName() + ":raw/"','context.getPackageName() + ":raw/"')
print("Fixed runtime package ID lookups for Limb")
