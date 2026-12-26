# R4 写入前风险审查（2026-12-25）
R2 96-byte stock MATCH，R3 Linux stop_machine + on_each_cpu mask=f 实机 PASS。USB 交接 RAM 保持 PASS 在先前会话确认。尚未证实独立 RTOS 参与 Linux stop_machine，也未证实目标 RTOS I-cache 与 Linux cache flush 一致。
六半字候选与 R3 上游技术同源，4.03/4.04 影像 RTOS 完全一致，但 4.03 的实际 ADC 与 LENR 回退未验证。

## 中间指令状态
0x6391c2ea 的 32-bit Thumb-2 指令从 f894 37f6 (ldrb.w r3,[r4,#0x7f6]) 到 f8d4 31b8 (ldr.w r3,[r4,#0x1b8])。
目标 VA %4=2，不能直接假设 32-bit store 原子。先改 opcode 半字将造成混合 f8d4 37f6 (ldr.w r3,[r4,#0x7f6])，非对齐读取风险；先改 offset 半字则产生 f894 31b8 (ldrb.w r3,[r4,#0x1b8])，仍有语义与跨核 I-cache 风险。
候选的 0x6391c2a8 CBNZ 变更若先于 0x6391c2f0 分支修改，可能出现回到 stock guard 的循环。不能仅把六个 store 顺序视作足够同步。
需找到明确的 RTOS 静止机制或可验证的拍摄上下文不执行契约、正确的跨核缓存协议，才可宣称受控安全加载；当前无依据保证。完整逻辑 Flash/BootROM 备份不是已验证恢复能力。实验性写入需机主另行知情决定；不自动执行。

机主随后选择实现/实验路线。R4 ON/OFF 已编译，加入精确双向签名门控、有异常表的 STRH、已审查的半字顺序、精确中间状态回退、Linux cache 操作和自动拒绝驻留。详见 docs/A7M3_403_R4_EXPERIMENT.md。两个模块仅离线验证，尚无实际写入证据，跨 RTOS 同步风险仍未解决。

## R4 首次实机启用及恢复（用户提供的 dmesg）
在同一内核日志中：
```
[ 2441.987319] a7m3_bulb14: PATCH_OK changed 96-byte verified; experimental
[ 3729.813040] a7m3_bulb14: RESTORE_OK changed 96-byte verified; experimental
```
OFF insmod 返回 Operation canceled，符合 self-rejecting -125 预期。两次日志间隔 1287.825721 秒（约 21 分 28 秒），证明该会话内启用和恢复模块均成功，恢复后 Linux readback 96 字节为 stock。18 张实拍样本结果见 r4_raw/README.md。恢复后的 ARW 尚待拍摄验证；不等价于完整冷启动/Flash 恢复能力、独立 RTOS 同步或长期稳定性已验证。
