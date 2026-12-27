# E16 — 活跃菜单所有者及设置行只读核查

仅适用于自有 ILCE-7M3 4.03。E15 的私有七分类导航已经通过；本轮不安装新菜单、不写 Flash、不写相机进程、不加载内核模块。读取结果用于下一版完整七分类测试。

## Windows 一次验证

把 `tests/e16_owner_probe/e16_owner_probe.elf` 复制到 `C:\A7M3`。相机正常开机，关闭自动休眠，保持电量充足。无需拍照、无需镜头盖操作、无需之前任何实验模块。

PowerShell：

```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

在平台提示符 `>`：

```text
push e16_owner_probe.elf /tmp_network/e16_owner_probe.elf
shell
```

在 BusyBox `/usr/share/app #`：

```sh
(trap '' HUP; /bin/busybox sleep 30; /tmp_network/e16_owner_probe.elf; echo E16_RC=$?; echo E16_END) </dev/null >/tmp_network/e16.log 2>&1 &
```

立即 Ctrl+C 返回平台提示符，输入 `exit` 返回 PowerShell。正常拍摄状态下按 MENU，停在第一个原厂分类的第一页。不要切换页面、EVF 或回放。自启动后台命令起等待约 120 秒，再进入 serviceshell。

在平台提示符 `>`（无需进入 shell）：

```text
pull /tmp_network/e16.log e16.log
exit
```

将 `C:\A7M3\e16.log` 放进原有 A7M3 TEST 目录。无需恢复模块；本轮没有注入。若发现重启、无日志或 STOP，一次反馈即可，不要重复尝试。若日志尚未出现 E16_END，可保持菜单再等一会后取回。

## 验收

- SIGNATURES_OK：4.03 文件身份、root 结构符合预期。
- OWNER_COUNT 为 1，E16_OWNER_MATCH_READ_ONLY：唯一候选通过重复校验，不代表七分类已经发布。
- ROW_MATCH_COUNT 与各行属性，或 NODE_*_SKIP：区分 E15 未取得真实行的原因。
- 若 pagemap 不可用、映射变化、扫描上限或身份不匹配则停止。只读也不能保证相机不会异常，尤其旧内核和设备内存压力；若异常不继续重复运行。

本地交叉编译通过，ARM EABI5、软浮点、libc.so.6/GLIBC_2.4。尚未上机。
