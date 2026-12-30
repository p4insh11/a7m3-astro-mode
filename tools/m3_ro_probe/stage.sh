# Template rendered by stage.py for an existing authorized shell.
# This subshell keeps a pinned cwd. Every camera-side creation is relative.
(
set -eu
PATH=/bin:/usr/bin:/sbin:/usr/sbin
export PATH
umask 077
stop() { printf 'M3_STAGE_STOP %s\n' "$1" >&2; exit 2; }

# Discover all providers before entering the staging mount.
applets=
for box in /bin/busybox /usr/bin/busybox; do
    [ -x "$box" ] || continue
    listing=$("$box" --list 2>/dev/null) || continue
    for applet in $listing; do
        applets="$applets $box:$applet"
    done
done
provider() {
    if command -v "$1" >/dev/null 2>&1; then
        printf '%s\n' PATH
        return
    fi
    for entry in $applets; do
        case "$entry" in *:"$1") printf '%s\n' "${entry%:*}"; return;; esac
    done
    return 1
}
run() {
    tool=$1
    shift
    path=$(provider "$tool") || stop "missing_$tool"
    if [ "$path" = PATH ]; then command "$tool" "$@"
    else "$path" "$tool" "$@"
    fi
}
for tool in stat df mkdir chmod rm id awk sha256sum base64 timeout; do
    provider "$tool" >/dev/null || stop "missing_$tool"
done
[ "$(printf '%s' YQ== | run base64 -d)" = a ] || stop "base64_incompatible"
hash=$(printf '%s' a | run sha256sum) || stop "sha256sum_incompatible"
[ "${hash%% *}" = ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb ] ||
    stop "sha256sum_incompatible"
run timeout -s KILL 2 /bin/sh -c ':' || stop "timeout_incompatible"

cd -P /tmp_network || stop "staging_missing"
[ "$(pwd -P)" = /tmp_network ] || stop "staging_alias"
mount_row=$(run awk '$2 == "/tmp_network" { if ($3 == "tmpfs") print; count++ }
    END { if (count != 1) exit 1 }' /proc/mounts) || stop "staging_mount_row"
[ -n "$mount_row" ] || stop "staging_mount_row"
owner=$(run id -u) || stop "staging_owner"
[ "$(run stat -f -c %t .)" = 1021994 ] || stop "staging_not_tmpfs"
device=$(run stat -c %d .) || stop "staging_device"
staging_inode=$(run stat -c %d:%i .) || stop "staging_identity"
available=$(run df -Pk . | run awk 'NR == 2 { print $4 }') || stop "staging_capacity"
case "$available" in ''|*[!0-9]*) stop "staging_capacity";; esac
[ "$available" -ge 128 ] || stop "staging_capacity"

name=m3ro.$$-@@TAG@@.d
run mkdir -m 700 "$name" || stop "staging_create"
cd -P "./$name" || stop "staging_enter"
validate() {
    [ "$(run stat -f -c %t .)" = 1021994 ] &&
    [ "$(run stat -c %d .)" = "$device" ] &&
    [ "$(run stat -c %d:%i /tmp_network)" = "$staging_inode" ] &&
    [ "$(run stat -c %a .)" = 700 ] &&
    [ "$(run stat -c %u .)" = "$owner" ]
}
validate || stop "staging_changed"
set -C
: >m3_ro_probe.b64 || stop "staging_base64_create"
trap 'run rm -f ./m3_ro_probe.b64' 0
trap 'exit 2' HUP INT TERM
@@PAYLOAD@@
run base64 -d <m3_ro_probe.b64 >m3_ro_probe.elf || stop "staging_decode"
actual=$(run sha256sum m3_ro_probe.elf) || stop "staging_hash"
[ "${actual%% *}" = '@@HASH@@' ] || stop "staging_hash"
run rm -f ./m3_ro_probe.b64 || stop "staging_base64_cleanup"
trap - 0 HUP INT TERM
run chmod 500 m3_ro_probe.elf || stop "staging_permissions"
validate || stop "log_directory_changed"
printf 'M3_STAGE_PATH /tmp_network/%s\n' "$name"
# GNU/BusyBox timeout is a process separate from the probe. Keep its exit
# status on the trusted control channel and the probe's stdout in pinned cwd.
status=0
run timeout -s KILL 158 ./m3_ro_probe.elf >m3ro.log || status=$?
printf 'M3_STAGE_EXIT %s\n' "$status"
exit "$status"
)
