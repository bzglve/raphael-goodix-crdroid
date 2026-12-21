# Why calibration passed while fingerprint unlock still failed

[Installation and calibration guide](README.md) · [Test results](#unlock-results) · [Reading the logs](#reading-the-logs)

**The most useful finding was the difference between finishing calibration and testing unlock.** On the second run, all 13 factory tests passed. The next six unlock attempts failed before matching began. I restarted the fingerprint service once, without rebooting or repeating calibration. The next six attempts succeeded.

This is a case study of one Xiaomi Mi 9T Pro. It documents what changed, what stayed the same and which experiments failed. The evidence supports testing a service restart after a successful calibration. It does not establish a universal fix.

## Test environment

| Component | Configuration |
|---|---|
| Phone | Xiaomi Mi 9T Pro (`raphael`), optical Goodix reader |
| Display | Replacement panel of unknown origin, screen protector removed |
| ROM | Android 16, crDroid 12.11, build `v12.11-20260831` |
| Kernel | `4.14.357-openela-perf-g8a36a9539952` |
| Kernel display profile | `qcom,mdss_dsi_ss_fhd_ea8076_global_cmd` |
| Sensor region reported by Android | x = 445, y = 1931, width = 190, height = 190 |
| Root environment | KernelSU Next 3.3.0, built-in driver 33415, meta-overlayfs 1.3.1 |
| Calibration client | [Raphael Fingerprint Calibration v0.1.0](https://github.com/amrbashir/raphael-fingerprint-calibration/releases/tag/v0.1.0) |

The phone had previously been fitted with an LCD. Its fingerprint performance before the display repairs was unknown. The kernel profile describes the software configuration. The actual replacement panel could not be identified.

### Calibration targets

The client expects **FLESH FLAT** and **BLACK FLAT** reference surfaces. For this test, the light target was the white side of the original phone box. The dark target was a matte black side. I did not measure reflectance or compare these surfaces against a calibrated service tool. The exact target position during the automatic chart stages was not recorded.

Both runs reported the same exposure values. That alone cannot establish that the box is equivalent to a reference target.

## 1. Getting the factory interface to register

Android could light the fingerprint area, and enrollment sometimes progressed through several touches before failing. The standard Android fingerprint service was present. The interface required by the calibration app was missing.

| Interface | Role | Normal boot | Temporary boot |
|---|---|---|---|
| AIDL `IFingerprint/default` | Android enrollment and unlock | Present | Present |
| Goodix HIDL 2.1 `IGoodixFingerprintDaemon/default` | Factory client connection | Absent | Present |

The first module placed a replacement library and an extra manifest fragment under a conventional module overlay. On this setup the fingerprint process still saw the original library. The factory interface failed to register.

The working [boot script](module/post-fs-data.sh) bind-mounts the interface library and a combined VINTF manifest before the service starts. [The builder](build.py) retains the original AIDL entry and adds the HIDL declaration. The underlying vendor files stay in place.

The script writes `attempted` before mounting anything. On the next boot it exits early. A stale `result.log` can therefore show a previous success. I checked the registered services on every boot. After module removal the phone used the stock library again.

## 2. What failed after the first calibration

After the first successful calibration, I enrolled a second finger and recorded ten successful unlocks. The next full reboot brought back `GF_ERROR_ACQUIRED_IMAGER_DIRTY` (1014). Both enrollments were still present. The first failing frames had zero image quality and zero usable area.

I tried the following changes separately before repeating calibration. These were diagnostic experiments. **Do not remove or rename calibration files as part of the guide.**

| Experiment | Observation |
|---|---|
| Re-enable the temporary Goodix interface | Both services registered. Error 1014 persisted. |
| Let the service regenerate only `caliParamsInfo.so` | New file, same size, different hash. No successful unlocks. |
| Let it regenerate only `BMatrix.so` | New matrix, same error. |
| Let it regenerate both files together | Six unusable frames. The original files were restored after the test. |
| Change screen brightness and briefly enable manual high brightness mode (HBM) | All five frames had zero quality. |

The tests ruled out these individual changes as sufficient fixes in that session. They did not isolate the underlying hardware or firmware fault.

### Exposure and illumination

The calibration client ran three automatic exposure profiles. Both completed runs returned the same values within the reported range of 10–110.

| Profile | Display setting requested by the client | Returned exposure |
|---|---|---:|
| 300 nit | Raw level 1680 | 35 |
| 400 nit | Raw level 2047 | 28 |
| HBM | Fingerprint high brightness command | 19 |

These are profile names and device-specific values. I did not measure panel luminance or establish the exposure time unit. The vendor service reported `persist.vendor.sys.fp.expolevel=0xe0` and `persist.vendor.sys.fp.mulexposupport=1` both before and after the successful restart. The first value describes supported profiles. I found no verified way to restore the three exposure values through those properties.

During the failed brightness trial, the same finger was used for one capture per setting.

| Driver brightness | Manual HBM | Raw capture time | Image quality |
|---:|:---:|---:|---:|
| 2047 | Off | 98 ms | 0 |
| 512 | Off | 92 ms | 0 |
| 1680 | Off | 95 ms | 0 |
| 2047 | Off | 95 ms | 0 |
| 2047 | On | 97 ms | 0 |

Manual HBM was active about 1.2 seconds before the final ready signal. Normal fingerprint illumination uses a separate path. The [kernel connector](https://github.com/crdroidandroid/android_kernel_xiaomi_sm8150/blob/8a36a953995212a06d0c353fe986f0f2b408762a/drivers/gpu/drm/msm/sde/sde_connector.c#L606-L622) requests fingerprint illumination and updates `fod_ui` without checking the panel command’s return value. The [crDroid handler](https://github.com/crdroidandroid/android_device_xiaomi_sm8150-common/blob/16.0-raphael/udfps/UdfpsHandler.cpp) uses that flag to notify Goodix. The [manual HBM control](https://github.com/crdroidandroid/android_kernel_xiaomi_sm8150/blob/8a36a953995212a06d0c353fe986f0f2b408762a/drivers/gpu/drm/msm/dsi-staging/dsi_display.c#L5147-L5188) reports a different state. A ready signal alone cannot confirm the brightness reaching the sensor.

## 3. What changed after the second calibration

I monitored file events in `/mnt/vendor/persist/goodix`, compared SHA-256 digests and checked that the fingerprint process ID changed while system uptime continued increasing. I left both enrolled fingers in place.

| Checkpoint | `chartbase.so` | `caliParamsInfo.so` | `BMatrix.so` |
|---|---|---|---|
| Factory tests completed | Rewritten | Removed | Removed |
| Six unsuccessful attempts later | Unchanged | Absent | Absent |
| Service restarted, before first touch | Unchanged | Created first | Created second |
| Six successful attempts later | Unchanged | Unchanged | Rewritten |
| Second service restart, before first touch | Unchanged | Read, same hash | Read, same hash |
| Next six successful attempts | Unchanged | Unchanged | Rewritten |
| Full reboot | Same as working backup | Same as working backup | Same as working backup |

The service startup sequence correlated with recovery. File events cannot tell us which parameters the sensor used internally. In particular, the first successful match preceded the later matrix update. Regenerating the same two filenames had already failed in an earlier test.

## Unlock results

| Checkpoint | Successful unlocks | Notes |
|---|---:|---|
| First calibration, after enrolling another finger | 10/10 | Five attempts per finger. The next reboot brought back the failure. |
| Second calibration, before restarting the service | 0/6 | All six frames returned 1014. |
| After one service restart | 6/6 | Same enrolled fingers, no reboot. |
| After a second service restart | 6/6 | Included unlock from AOD. |
| Full reboot with the stock interface library | 4/4 | AOD worked. The split between fingers was not recorded. |
| Another full reboot | Owner confirmed unlock | Later Android counters included rejected attempts. |
| Module removed, then rebooted | 2/2 | One attempt per finger. The calibration app remained installed. |

### Goodix metrics

Each column summarizes six consecutive attempts during the second calibration experiment. Quality and score are vendor units. Processing time covers the Goodix operation only.

| Mean metric | Before restart | First restart | Second restart |
|---|---:|---:|---:|
| Image quality | 0 | 23.7 | 31.5 |
| Valid area | 0 | 100 | 100 |
| Match score | 0 | 37.8 | 42.2 |
| Processing time | No match attempted | 211 ms | 213.5 ms |

These samples are too small to establish everyday reliability or a change in biometric security. I did not measure false acceptance rates. The successful reboots showed that this phone could unlock without a permanent module or a startup script.

## Reading the logs

Run these PowerShell commands immediately after a test. Compare Android counters before and after each series. Obtain a fresh process ID after every restart.

```powershell
adb -d shell dumpsys fingerprint | Select-String 'accept'
$halPid = (adb -d shell "su -c 'getprop init.svc_debug_pid.vendor.fingerprint-default'").Trim()
if ($halPid -match '^[0-9]+$') {
    adb -d shell logcat -d -b all --pid=$halPid -v time | Select-String 'image_quality=|valid_area=|match_score=|IMAGER_DIRTY'
}
```

- **`accept`** counts successful matches. The counters reset on reboot.
- **`reject`** can stay at zero when the algorithm discards an unusable image before matching.
- **`acquire`** counts acquisition events. A single touch can produce several events.
- **1014 with zero quality and area** means the observed frames were unusable. It does not diagnose dirt, a defective panel or a calibration fault by itself.

Keep full device logs, identifiers, fingerprint files and backup archives private.
