# Limb ARM64 — Galaxy S22+ / Xclipse 920

Experimental Android ARM64 emulator derived from Limbo 6.0.1 (GPL-2.0). It packages the upstream native QEMU 5.1 ARM64 engine and Debian/Ubuntu EDK2 firmware. No root or KVM required.

## APK

Open [Actions](https://github.com/Jfdedit3/Limb/actions), choose a successful Build Limb ARM64 run and download the Limb-ARM64-APK artifact. Extract the APK and install it. Separate package ID `com.jfdedit3.limb` avoids conflicting with the official Limbo installation.

## Usage

Create a machine, choose VNC display, 4 CPU cores and 4096 MiB RAM (reduce if Android runs out of memory), select an ARM64 ISO under CD-ROM and a QCOW2 image under Hard Disk A. Start. The build forces the virt board, Cortex-A72, MTTCG, bundled UEFI, VirtIO GPU and correctly connected VirtIO disk and SCSI optical drive. Remove the ISO after installing. Do not supply extra QEMU parameters or use legacy drive mode.

## Limitations

The Xclipse 920 can display the Android client; the guest uses a virtual GPU, not physical Vulkan passthrough or hardware 3D acceleration. The upstream QEMU version is old; compatibility with Ubuntu 26.04.1 and Android 16 must be tested on hardware. The debug APK is a test build; signing keys may change across CI runners.

## Source and license

Upstream source (GPL-2.0): https://github.com/limboemu/limbo/tree/v6.0.1-LimboEmulator . Local source changes: `scripts/patch_limb.py`. Build recipe: `.github/workflows/build.yml`. Native libraries are obtained from the matching upstream release. Firmware copyright is bundled with the firmware. This repository is not affiliated with Limbo or Samsung.
