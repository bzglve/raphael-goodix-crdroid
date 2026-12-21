# Goodix fingerprint calibration for the Xiaomi Mi 9T Pro

This guide documents how I restored fingerprint unlock on my **Mi 9T Pro (`raphael`) running crDroid 12.11** after a display replacement. I used a temporary KernelSU Next module and [amrbashir’s calibration app](https://github.com/amrbashir/raphael-fingerprint-calibration).

Both enrolled fingers still worked after I removed the module and rebooted. I also tested unlock from the always-on display (AOD). [Read the investigation and test results](RESULTS.md).

**Personal experiment, shared for reference only.** These files are provided as-is. I do not offer technical support, repairs, or device recovery. Use them at your own risk.

> [!WARNING]
> Tested on one phone. Calibration writes persistent sensor data. Removing the module does **not** undo calibration. A module failure can interrupt boot or fingerprint unlock. If your scanner works, skip this procedure.

## Before you start

- Check that the replacement display supports an optical fingerprint reader. Clean the sensor area and rule out interference from the screen protector.
- Confirm you can unlock with your PIN. Back up your phone and make sure you know how to disable KernelSU modules if Android fails to boot.
- Have the **FLESH FLAT** and **BLACK FLAT** calibration targets ready. See [what I used and why it matters](RESULTS.md#calibration-targets) if you do not have the service tool.
- Use a Windows PC with PowerShell, Python 3.10+ and [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) on your PATH. Download and extract this repository. Open PowerShell in the folder containing `build.py`.
- Start with **KernelSU Next** already working. I used version 3.3.0 with built-in driver 33415. [meta-overlayfs 1.3.1](https://github.com/KernelSU-Modules-Repo/meta-overlayfs/releases/tag/v1.3.1) was present. I did not test whether it was required. Leave your existing mount setup alone.

## 1. Connect the phone and check your build

1. Enable USB debugging. Connect one phone by USB and approve the computer on the phone.
2. Open **KernelSU Next → Superuser**. Show system apps if needed. Find **Shell** (`com.android.shell`) and grant it root temporarily.
3. Run these commands on the PC.

```powershell
adb -d shell getprop ro.product.device
adb -d shell getprop ro.crdroid.display.version
adb -d shell uname -r
adb -d shell "su -c 'id -u'"
```

| Check | Tested value |
|---|---|
| Device | `raphael` (Mi 9T Pro) |
| Android 16 build | `v12.11-20260831` |
| Kernel | `4.14.357-openela-perf-g8a36a9539952` |
| Shell root | `0` |

**Stop if the device or ROM build differs.** The Mi 9T (`davinci`) is a different device. Other kernels are untested. If the last command fails, check the Shell grant before continuing.

## 2. Back up the calibration files

Keep the scanner idle and run the following command.

```powershell
python backup.py
```

Wait for **Verified**. Keep the TAR file from `private/` somewhere safe. The script checks three files against the phone before and after copying. If a file is missing, stop. Never create blank replacements, share the archive or use another phone’s files. This backup cannot guarantee a full sensor rollback.

## 3. Build the APK and module on your PC

Save [the v0.1.0 release ZIP](https://github.com/amrbashir/raphael-fingerprint-calibration/releases/download/v0.1.0/raphael-fingerprint-calibration-v0.1.0.zip) in a new folder called `inputs` next to `build.py`. Leave the ZIP intact. Run these commands before installing any modules.

```powershell
adb -d pull /vendor/etc/vintf/manifest/android.hardware.biometrics.fingerprint-service.xiaomi.xml inputs/original.xml
python build.py inputs/raphael-fingerprint-calibration-v0.1.0.zip inputs/original.xml
```

The builder verifies the input files and writes two files to `out/`. Stop on any checksum error. Do not install the downloaded ZIP directly.

| File in `out/` | Where it goes |
|---|---|
| `raphael-fingerprint-calibration.apk` | Android app and a second copy for the root process |
| `raphael-goodix-once.zip` | KernelSU Next → Modules |

## 4. Install the app and grant it root

**Already have the app from a previous repair?** [Check both copies](#check-an-existing-installation). If they match, skip the installation commands and grant the app root again.

1. Install the APK and copy it to a temporary location.

```powershell
adb -d install --user 0 out/raphael-fingerprint-calibration.apk
adb -d push out/raphael-fingerprint-calibration.apk /data/local/tmp/raphael-calibration-v010.apk
```

2. Put the second copy where the app’s root process expects it. Run the whole block. If the folder already exists, stop and check the existing installation.

```powershell
$dir = '/data/adb/modules/raphael_fingerprint_calibration'
$apk = 'raphael-fingerprint-calibration.apk'
adb -d shell "su -c 'mkdir -m 700 $dir && cd $dir && touch skip_mount && cp /data/local/tmp/raphael-calibration-v010.apk $apk && chmod 0444 $apk && sha256sum $apk'"
adb -d shell rm /data/local/tmp/raphael-calibration-v010.apk
```

3. Check that the printed SHA-256 matches this value before granting root. If the command printed no hash, stop.

```text
8161546dfa699c341e751d3735b037f5f439b40fd2892dfa581faa6a78c7c7a6
```

4. In **KernelSU Next → Superuser**, grant root to **Raphael Fingerprint Calibration** (`me.amrbashir.raphael.fingerprint.calibration`). This is separate from the Shell grant. The app has no launcher icon. You will open it in step 6.

## 5. Enable the factory interface for one boot

1. Copy the module to the phone. If you have used this module before, remove the old copy and reboot first.

```powershell
adb -d push out/raphael-goodix-once.zip /sdcard/Download/
```

2. In **KernelSU Next → Modules**, install `raphael-goodix-once.zip` from **Downloads**. Reboot once and unlock with your PIN.
3. Check the module and both fingerprint services.

```powershell
adb -d shell "su -c 'cat /data/adb/modules/raphael_goodix_stage2/result.log'"
adb -d shell "su -c 'lshal list -i 2>/dev/null | grep -i goodix'"
adb -d shell service list | Select-String 'fingerprint'
```

Look for **all three** results — `mounted`, `IGoodixFingerprintDaemon/default` and `IFingerprint/default`. An old log can still say `mounted` after the temporary interface is gone.

> [!IMPORTANT]
> If either service is missing, [stop and remove the module](#remove-the-module). Once both services are available, complete calibration before the next reboot.

## 6. Run calibration

1. Turn off adaptive brightness, DC dimming and forced fingerprint illumination if available. Keep the screen on.
2. Open the app from PowerShell.

```powershell
adb -d shell am start -W --user 0 -n me.amrbashir.raphael.fingerprint.calibration/.MainActivity
```

3. Wait for **START** to become active. Press it once when both targets are ready.
4. At **FLESH**, cover the illuminated area with the light target. Tap **NEXT** and hold the target still until the prompt changes.
5. At **DARK**, switch to the black target. Tap **NEXT** and follow the prompts. **SIMPLE_CHART** and **PERFORMANCE_CHART** run automatically in this version.
6. Wait for **Test finished please quit**. Check that all 13 tests show **Succeed**. Exit with **Back**.

If a test fails, record the stage and error. Do not restart the fingerprint service during calibration or repeatedly press START.

## 7. Test unlock before rebooting

Lock the phone, wake the screen and try an enrolled finger several times. If it works, go to step 8. If you have no enrolled fingers, try adding one in Android settings.

**If calibration succeeded but every scan still fails**, unlock with your PIN. Close the app and leave fingerprint enrollment. Check the service status and process ID.

```powershell
adb -d shell "su -c 'getprop init.svc.vendor.fingerprint-default; getprop init.svc_debug_pid.vendor.fingerprint-default'"
```

If the service is `running`, restart it once. Fingerprint unlock will be unavailable for a few seconds.

```powershell
adb -d shell "su -c 'setprop ctl.restart vendor.fingerprint-default'"
Start-Sleep -Seconds 5
adb -d shell "su -c 'getprop init.svc.vendor.fingerprint-default; getprop init.svc_debug_pid.vendor.fingerprint-default'"
```

Expect `running` and a different process ID. Try unlocking again. If it still fails, see [troubleshooting](#troubleshooting). Leave the files in `persist` untouched.

## 8. Verify a normal boot and clean up

1. Once unlock works, run `python backup.py` again. Keep both backups. If any file is missing, wait until after a normal boot and check again.
2. Reboot and enter your PIN. Test each enrolled finger and AOD if you use it.
3. Remove the temporary module as described below. After the final reboot, test unlock again.
4. Revoke root for **Shell** and **Raphael Fingerprint Calibration**. Turn off USB debugging if you no longer need it. You can keep the app and its second APK for a future display repair.

### Remove the module

In **KernelSU Next → Modules**, remove **Raphael Goodix HIDL check** (`raphael_goodix_stage2`) and reboot. Leave `raphael_fingerprint_calibration` alone if you want to keep the client. Other modules may depend on your metamodule.

If the manager is unavailable but ADB and Shell root still work, use the following command and then reboot.

```powershell
adb -d shell "su -c '/data/adb/ksud module uninstall raphael_goodix_stage2'"
```

The temporary mounts expire on reboot. Calibration data persists. If Android cannot boot, use your KernelSU recovery procedure.

## Troubleshooting

| Symptom | Next step |
|---|---|
| START stays disabled | Check both root grants, the second APK, manual brightness and both services. Close and reopen the app before pressing START. |
| Module was installed earlier | Remove the old module and reboot before reinstalling. The one-boot flag also covers failed mount attempts. |
| Checksum mismatch | Check the exact ROM build, original XML and upstream release. Keep the checks in place. |
| Error 1014 or no usable frames | Check the display and sensor installation. [Compare your logs with the test results](RESULTS.md#reading-the-logs). |

### Check an existing installation

```powershell
adb -d shell dumpsys package me.amrbashir.raphael.fingerprint.calibration | Select-String 'versionName='
adb -d shell "su -c 'sha256sum /data/adb/modules/raphael_fingerprint_calibration/raphael-fingerprint-calibration.apk'"
```

Expect version `0.1.0` and the SHA-256 from step 4. If only one copy exists, restore the missing copy before granting root.

## Credits

- **[amrbashir](https://github.com/amrbashir)** — Created the original [Raphael Fingerprint Calibration](https://github.com/amrbashir/raphael-fingerprint-calibration) project.
- **[bzglve](https://github.com/bzglve)** — Initiated the project, performed the physical calibration, tested fingerprint unlock, validated the results and published the guide.
- **OpenAI Codex (GPT-6)** — Led the [technical investigation](RESULTS.md), reverse-engineered Goodix components, designed the experiments, developed the diagnostic tools and one-boot KernelSU module, analyzed the logs and wrote the documentation.

The device owner and the AI coding agent worked together on this project. All reported hardware results came from tests on a physical Xiaomi Mi 9T Pro.

*Special thanks to the original Xiaomi retail box for its unexpected contribution to fingerprint calibration.*
