# A7M3 4.03 R1 — Windows 实机只读预检

当前 status: RTOS 静态二进制一致性与候选回滚 PASS；运行时测试 NOT_RUN。不能执行 R0 候选补丁。
目标：验证 Linux/RTOS 映射、模块环境及可用 RAM 挂载点。以下不加载模块，不读任意物理地址，不写 Flash。

1. 相机电池充足；正常启动，确认 ILCE-7M3 4.03，USB MSC；停止拍摄及写卡。
2. Windows PowerShell 在 C:\A7M3 运行：
   ` .\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell `（省略两侧空格）。
3. 在平台提示符 `>` 中输入 `shell`。
4. 在 Linux 的 `#` 提示符逐条执行，保留命令输出。个别命令不存在则继续下一条。

```sh
uname -a
cat /proc/self/status
cat /proc/cpuinfo
cat /proc/iomem
cat /proc/modules
cat /proc/mounts
ls -l /dev/mem /dev/kmem /proc/kallsyms /tmp_network /tmp_bt /sbin/insmod /sbin/rmmod
/bin/busybox df -k /tmp_network
/bin/busybox grep -E ' (stop_machine|on_each_cpu|probe_kernel_read|kallsyms_lookup_name|__ksymtab_stop_machine|__ksymtab_on_each_cpu|__ksymtab_probe_kernel_read|__ksymtab_kallsyms_lookup_name|module_layout)$' /proc/kallsyms
```

若 /tmp_bt 尚未挂载，不自行挂载、创建目录或写入。特别注意 /tmp 和 /etc 实际是 Flash。
5. 退出 Linux Shell 可能直接结束 PMCA 会话（本机已发生），不需强制重启；确认没有任何写卡或传输活动，按正常方式恢复连接。
6. 将输出发回；仅根据结果决定后续无写入探针、RAM-only staging 和正常拍摄交接的可行性。

不执行 insmod、push、devmem、dd、tweak、bk w、强制加载、刷机或任何写入。不要使用 A7R3 原模块或 --force。
