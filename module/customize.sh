#!/system/bin/sh
[ "$(getprop ro.product.device)" = raphael ] || abort "Wrong device"
[ "$(getprop ro.crdroid.display.version)" = v12.11-20260831 ] || abort "Wrong build"
set_perm "$MODPATH/post-fs-data.sh" 0 0 0755
set_perm "$MODPATH/combined.xml" 0 0 0644 u:object_r:vendor_configs_file:s0
set_perm "$MODPATH/interface.so" 0 0 0644 u:object_r:vendor_file:s0
