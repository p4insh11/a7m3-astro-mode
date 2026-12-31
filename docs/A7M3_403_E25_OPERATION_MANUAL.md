# A7M3 4.03 · E25 操作手册

适用于 ILCE-7M3 4.03 的离线构建 `tests/e25_menu/e25_preview.elf`，55,700 B，SHA-256 `59239d88d8e5fe5c87004df9be88cbb43fd01b743bd2d2c34e812b56605a62d3`（2026-12-31 清理：历史 E25 ELF 备份已移除，当前只保留本文件与 `SHA256.txt`）。启动时选择默认模式（无参数）。

第七类使用原厂星标。第一行 **14-bit Bulb**，第二行 **Disable Star Eater**（关闭吃星，采用英文以避开尚未核对的中文编码和字形）。两行每轮初始均为原厂 **OFF**，选项均为原厂 **OFF / ON**。

## 准备

以下步骤用于后续经批准的实机验收。本构建仅完成离线验证。先单独做阶段 A。阶段 B 需要机主确认 R4 实验，阶段 C 需要先完成 S4/S5 的只读运行期窗口与写回风险复核并另行批准。

每阶段独立冷启动。电量充足、关闭休眠、点亮 LCD，整轮保持相机空闲。禁止触碰快门、拍摄、曝光、自定时器、间隔拍摄或写卡。菜单关闭和两秒静置门控只验证菜单交接，采集空闲目前靠操作者确认。不要与其他实验模块叠加。当前设计使用临时 RAM，Lim28 的 CamShadow 写回风险仍待排除。[R4 说明](A7M3_403_R4_EXPERIMENT.md) · [S5 说明](../research/a7m3-403/star_eater/S5_LIM28_KMOD.md)

Windows 上将当前 ELF 复制到 `C:\A7M3`，保留原文件名。在 PowerShell 核对完整 SHA-256，再进入已有服务环境。

```powershell
cd C:\A7M3
certutil -hashfile e25_preview.elf SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

在平台提示符 `>` 输入 `shell`。在 BusyBox 下用 `cat /proc/mounts` 确认 `/tmp_network` 为 tmpfs，用 `ls -l /tmp_network/e25.state` 确认状态文件尚不存在。发现状态文件或挂载不明即停止本轮。按 Ctrl+C 回到平台，上传经核对的 ELF 后重新进 shell。

```text
push e25_preview.elf /tmp_network/e25_preview.elf
shell
```

在 BusyBox 中后台启动并开始计时。若需先单独做只读发现，可在该轮使用 `--discover` 并另存日志。

```sh
(trap '' HUP; /tmp_network/e25_preview.elf) </dev/null >/tmp_network/e25.log 2>&1 &
```

## 固定按键和等待

1. 启动后 **15 秒**按 MENU。首次及每次重开 MENU 后，留在原厂页面 **5 秒**。先按 **上**，直到焦点确实位于顶部分类栏，再用左右键移到原厂第 6 类或第 1 类。从第 6 类按 **右**一次，或从第 1 类按 **左**一次回绕。确认实际进入星标第七类后查看两行。页内左右键是原厂翻页操作。
2. 每次在第七类按 **MENU 一次**退出。保持取景空闲 **12 秒**，再按 MENU 重开并重复第 1 步。若顶栏仍只有六类或无法进入第七类，退出到取景并保留本轮日志。
3. **阶段 A**只观察正常与选中星标、两行标题、初始 OFF 和上下导航。在第七类直按 MENU 退出。等 12 秒重开，按第 1 步再次进入，核对两行仍为 OFF，再直退。
4. **阶段 B**保持第二行 OFF。选中第一行，用原厂中央确认键进入选项、选 ON 并确认，再按 MENU 退出。等待 12 秒，按第 1 步重开并验证第一行 ON。选回 OFF 并确认，按 MENU 退出。再等 12 秒，重开验证两行 OFF，随后直退。确认后的变更在关闭交接完成后提交。
5. **阶段 C**保持第一行 OFF。按阶段 B 的同一顺序切换第二行为 ON 再 OFF。每次退出等 12 秒、重开等 5 秒，先上到顶栏再用左右进入第七类。只验证菜单及模块回执。
6. 启动后 **150 秒之前**完成最终退出。在取景空闲保持到 **160 秒**再回服务环境，从平台拉回 `pull /tmp_network/e25.log e25.log`。每轮用不同的本地日志文件名保存。冻结时若服务环境仍响应，立即取当前日志。

遇到画面异常、停止或恢复未确认，暂停后续阶段，保留日志。相机仍响应且保持空闲时正常关机，冷启动后核对原厂六类与按键。临界或未知状态不强载、不重复写。完整恢复、RTOS 采纳和星场效果待实机证据。

模块由 ELF 解包到 `/tmp_network/`。worker 内部使用 `/sbin/insmod` 加载 `a7m3_bulb14_on.ko` / `a7m3_bulb14_off.ko` 或 `a7m3_lim28_on.ko` / `a7m3_lim28_off.ko`，按本次新 dmesg 回执判定。模块的 `Operation canceled` 是自拒绝不驻留的预期表现。回执及验收条件见 [设备验收文档](A7M3_403_E25_DEVICE_TEST.md)。
