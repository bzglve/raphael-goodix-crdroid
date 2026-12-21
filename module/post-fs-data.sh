#!/system/bin/sh
set -eu
cd "${0%/*}"
[ ! -e attempted ] || exit 0
touch attempted
exec >result.log 2>&1
echo start
lib=/vendor/lib64/vendor.goodix.hardware.biometrics.fingerprint@2.1.so
xml=/vendor/etc/vintf/manifest/android.hardware.biometrics.fingerprint-service.xiaomi.xml
verify() {
    result=$(sha256sum "$1")
    [ "${result%% *}" = "$2" ] || { echo "unexpected file $1"; exit 1; }
}
verify "$lib" b3448cbb67ff45b8ed06270439f924beea8402d1452b9516b8bf65520665a945
verify "$xml" 1c9f11987e70293d8696f14c5a77eab0084f46742c1139b4e956fcdef8400937
verify interface.so a5f006214e25bd16aa6678a1f0952ebdc0d439474a8a4c5b6416f008953cc294
verify combined.xml 0869005eeeaac0c625b838c34b44ba0bd00002a865347c546cb81df599e49ef1
mount -o bind "$PWD/combined.xml" "$xml"
if ! mount -o bind "$PWD/interface.so" "$lib"; then
    umount "$xml"
    exit 1
fi
echo mounted
sha256sum "$lib" "$xml"
