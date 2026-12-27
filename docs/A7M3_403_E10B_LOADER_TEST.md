# E10B — 旧版 ARM loader 内部跳转修订验证
旧 E10 实机 PC=0、首个内部 PLT resolver 崩溃；用户报告异常重启后需重新拔电池才能进入 shell。停止使用旧 E10。E10B 独立进程，不访问 im.elf 内存，不操作 Flash/MMIO。采用 -Bsymbolic-functions/-z now，ELF 无 JMPREL/JUMP_SLOT/PLTGOT，内部调用直接 BL；仅 RELATIVE 重定位。支持 3 次载入/符号解析/模型测试/卸载。Mac ASan/UBSan 主机测试通过，ARM 实机尚未验证。既往异常可能触发重启，执行一次即可。
将 tests/e10b_menu_runtime 的 e10b_loader.elf、e10b_model.so、e10b_run.sh 复制至 C:\A7M3，核对 SHA256.txt。冷启动 4.03，确认不拍摄不写卡。
若已在 BusyBox #，Ctrl+C 返回平台 >，不要退出服务模式。
```text
push e10b_loader.elf /tmp_network/e10b_loader.elf
push e10b_model.so /tmp_network/e10b_model.so
push e10b_run.sh /tmp_network/e10b_run.sh
shell
```
BusyBox #:
```sh
/bin/busybox sh /tmp_network/e10b_run.sh >/tmp_network/e10b.log 2>&1
cat /tmp_network/e10b.log
```
预期三轮 E10B_DLOPEN_OK / SYMBOLS_OK / SETTINGS_OK / TREE_BEGIN / TREE_OK / LOAD_MODEL_CLOSE_OK；最后 E10B_PASS_ISOLATED_ONLY、E10B_PROCESS_EXIT=0、E10B_RUN_END。没有新增菜单是正常的。出现异常断线或 STOP 不重新执行。
Ctrl+C 返回 >:
```text
pull /tmp_network/e10b.log e10b.log
exit
```

## 实机结果（2026-12-27）
三轮全部 PASS，进程退出 0，im.elf 启动 epoch 始终 101；uptime 220.05 → 220.10。未显示新菜单符合预期。本阶段关闭，旧 E10 不再执行。日志 SHA256 919a9e51d5be045a09ab284aabfe27cbf692dd12750a174aab0b21146f5865a1。
