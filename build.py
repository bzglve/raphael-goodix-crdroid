"""Build the tested one-boot overlay locally. No network or ADB access."""
import argparse
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
LIB = "vendor.goodix.hardware.biometrics.fingerprint@2.1.so"
APK = "raphael-fingerprint-calibration.apk"
HIDL = b"""<hal format="hidl">
        <name>vendor.goodix.hardware.biometrics.fingerprint</name>
        <transport>hwbinder</transport>
        <fqname>@2.1::IGoodixFingerprintDaemon/default</fqname>
    </hal>
"""


def check(data, expected, label):
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {label}")


def build(release, manifest, output):
    original = manifest.read_bytes()
    check(original, "1c9f11987e70293d8696f14c5a77eab0084f46742c1139b4e956fcdef8400937", manifest)
    check(release.read_bytes(), "aa347bba51a4e6f5b0373d01dcb94ba24f93c4210884542b0c91b07af9160aa9", release)
    with ZipFile(release) as source:
        apk = source.read(APK)
        lib = source.read("system/vendor/lib64/" + LIB)
    check(apk, "8161546dfa699c341e751d3735b037f5f439b40fd2892dfa581faa6a78c7c7a6", APK)
    check(lib, "a5f006214e25bd16aa6678a1f0952ebdc0d439474a8a4c5b6416f008953cc294", LIB)
    xml = original.replace(b"</manifest>", HIDL + b"</manifest>")
    check(xml, "0869005eeeaac0c625b838c34b44ba0bd00002a865347c546cb81df599e49ef1", "combined.xml")
    interfaces = [h.findtext("fqname") for h in ElementTree.fromstring(xml)]
    if interfaces != ["IFingerprint/default", "@2.1::IGoodixFingerprintDaemon/default"]:
        raise ValueError("Unexpected VINTF interfaces")
    parts = {n: (ROOT / "module" / n).read_bytes()
             for n in ("module.prop", "post-fs-data.sh", "customize.sh")}
    parts.update({"skip_mount": b"", "combined.xml": xml, "interface.so": lib})
    output.mkdir(exist_ok=True, parents=True)
    target = output / "raphael-goodix-once.zip"
    with ZipFile(target, "w") as archive:
        for name, data in parts.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    (output / APK).write_bytes(apk)
    for path in (target, output / APK):
        print(sha256(path.read_bytes()).hexdigest(), path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    build(args.release, args.manifest, ROOT / "out")
