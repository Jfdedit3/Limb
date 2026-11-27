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
        java.io.File firmware = new java.io.File(context.getFilesDir(), "QEMU_EFI.fd");
        if (!firmware.exists() || firmware.length() == 0) {
            java.io.File tmp = new java.io.File(context.getFilesDir(), "QEMU_EFI.tmp");
            try (java.io.InputStream in = context.getAssets().open("limb/QEMU_EFI.fd");
                 java.io.FileOutputStream out = new java.io.FileOutputStream(tmp)) {
                byte[] b = new byte[65536]; int n;
                while ((n = in.read(b)) != -1) out.write(b, 0, n);
            }
            if (!tmp.renameTo(firmware)) throw new java.io.IOException("Cannot install UEFI");
        }
        ArrayList<String> out = new ArrayList<>();
        out.add(args.get(0));
        boolean cd = false;
        int disk = 0;
        for (int i = 1; i < args.size(); i++) {
            String flag = args.get(i);
            if (flag.equals("-enable-kvm") || flag.equals("-no-acpi") ||
                flag.equals("-no-hpet") || flag.equals("-nographic")) continue;
            if (flag.equals("-M") || flag.equals("-machine") || flag.equals("-cpu") ||
                flag.equals("-accel") || flag.equals("-bios") || flag.equals("-vga") ||
                flag.equals("-boot")) { i++; continue; }
            if (flag.equals("-device") && i+1 < args.size() &&
                args.get(i+1).startsWith("virtio-gpu")) { i++; continue; }
            if (flag.equals("-drive") && i+1 < args.size()) {
                String spec = args.get(++i);
                if (spec.contains("media=cdrom")) {
                    if (cd) throw new java.io.IOException("Only one ARM64 ISO is supported");
                    cd = true;
                    spec = spec.replaceAll("(^|,)index=[^,]*", "")
                        .replaceAll("(^|,)if=[^,]*", "")
                        .replaceAll("^,", "");
                    out.add("-device"); out.add("virtio-scsi-pci,id=limbscsi");
                    out.add("-drive"); out.add("if=none,id=limbcd,readonly=on," + spec);
                    out.add("-device"); out.add("scsi-cd,id=limbcddev,bus=limbscsi.0,drive=limbcd,bootindex=1");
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
        out.add("-M"); out.add("virt");
        out.add("-cpu"); out.add("cortex-a72");
        out.add("-accel"); out.add("tcg,thread=multi");
        out.add("-bios"); out.add(firmware.getAbsolutePath());
        out.add("-device"); out.add("virtio-gpu-pci");
        args.clear(); args.addAll(out);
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
