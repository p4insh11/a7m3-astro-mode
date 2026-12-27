#!/bin/sh
# Single isolated test. Only the test program's own process memory is changed.
set -u
T=/tmp_network
export LC_ALL=C
unset LD_PRELOAD LD_LIBRARY_PATH
ulimit -c 0 2>/dev/null || :
echo E12_RUN_START
cat /proc/uptime
[ -x "$T/e12_child_loader.elf" ] && [ -s "$T/e12_model.so" ] || { echo STOP_MISSING_FILE; exit 1; }
[ -r /lib/ld-linux.so.3 ] && [ -r /lib/libdl.so.2 ] || { echo STOP_MISSING_LD; exit 1; }
[ "$(cat /proc/163/comm 2>/dev/null)" = im.elf ] || { echo STOP_CAMERA_PROCESS; exit 1; }
set -- $(cat /proc/163/stat 2>/dev/null)
[ "$#" -ge 22 ] && [ "$2" = "(im.elf)" ] || { echo STOP_EPOCH; exit 1; }
epoch=${22}
echo "E12_CAMERA_EPOCH_BEFORE=$epoch"
"$T/e12_child_loader.elf"
rc=$?
echo "E12_PROCESS_EXIT=$rc"
cat /proc/uptime
set -- $(cat /proc/163/stat 2>/dev/null)
if [ "$rc" = 0 ] && [ "$#" -ge 22 ] && [ "$2" = "(im.elf)" ] && [ "${22}" = "$epoch" ]; then
    echo "E12_CAMERA_EPOCH_AFTER=${22}"
    echo E12_RUN_END
else
    echo E12_RUN_STOP
    exit 1
fi
exit "$rc"
