# Limb ARM64 — Galaxy S22+ / Xclipse 920

Experimental Android ARM64 emulator derived from Limbo 6.0.1 (GPL-2.0). It packages the upstream native QEMU 5.1 ARM64 engine and Debian/Ubuntu EDK2 firmware. No root or KVM required.

## APK

Open [Actions](https://github.com/Jfdedit3/Limb/actions), choose a successful Build Limb ARM64 run and download the Limb-ARM64-APK artifact. Extract the APK and install it. Separate package ID `com.jfdedit3.limb` avoids conflicting with the official Limbo installation.

## One-time signing setup

For automatic public releases and in-app updates, configure a private persistent signing key from a trusted terminal with GitHub CLI, Java keytool and OpenSSL installed:

```bash
gh auth login
bash scripts/setup-signing.sh
```

The script creates a private local backup in `~/.limb-signing`, stores the key and password as encrypted GitHub Actions secrets, and dispatches the build. Never commit the key or password. Existing secrets are not replaced by a newly generated key. Install the first APK from Releases; a previous debug-signed APK may require exporting VM settings and reinstalling once because its certificate differs. Subsequent APKs signed by the same key can update in place. Android prompts for installation.

## Usage

Create a machine, choose SDL display, 4 CPU cores and 4096 MiB RAM (reduce if Android runs out of memory), select an ARM64 ISO under CD-ROM and a QCOW2 image under Hard Disk A. Start. The build forces the virt board, max CPU, MTTCG, bundled AAVMF UEFI, VirtIO GPU and VirtIO block storage. Remove the ISO after installing. Do not supply extra QEMU parameters or use legacy drive mode.

## Limitations

The Xclipse 920 can display the Android client; the guest uses a virtual GPU, not physical Vulkan passthrough or hardware 3D acceleration. The upstream QEMU version is old; compatibility with Ubuntu 26.04.1 and Android 16 must be tested on hardware. The debug APK is a test build; signing keys may change across CI runners.

## Source and license

Upstream source (GPL-2.0): https://github.com/limboemu/limbo/tree/v6.0.1-LimboEmulator . Local source changes: `scripts/patch_limb.py`. Build recipe: `.github/workflows/build.yml`. Native libraries are obtained from the matching upstream release. Firmware copyright is bundled with the firmware. This repository is not affiliated with Limbo or Samsung.
