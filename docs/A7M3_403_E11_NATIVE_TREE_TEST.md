# E11 原厂菜单节点隔离测试（A7M3 4.03）

E10B 三轮通过。E11 在独立进程中加载只读原厂 CautionConfig.so，用原厂方法创建、初始化、切换及销毁七分类私有模型，重复三轮；不显示真实菜单，不访问 im.elf 内存、不修改 Flash 或 MMIO。由于加载原厂库会运行其全局构造且从未做过此实机验证，仍可能触发异常监控或重启。一次执行即可，不要重复故障测试。正式绑定暂不做。

1. 将 tests/e11_native_tree 下两个文件 e11_native_tree.elf、e11_run.sh 复制到 Windows C:\A7M3，核对 SHA256.txt。相机不拍摄，关闭自动休眠。
2. 若当前在 BusyBox #，Ctrl+C 返回平台 >。若在 PowerShell，先在 C:\A7M3 运行 pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell。

平台 `>`：
```text
push e11_native_tree.elf /tmp_network/e11_native_tree.elf
push e11_run.sh /tmp_network/e11_run.sh
shell
```

BusyBox `#`：
```sh
/bin/busybox sh /tmp_network/e11_run.sh >/tmp_network/e11.log 2>&1
cat /tmp_network/e11.log
```

预期 E11_FILE_ID_OK、E11_DLOPEN_OK、E11_NATIVE_SYMBOLS_OK；三轮 E11_CTOR_OK / E11_TREE_7_NATIVE_OK / E11_PROPERTIES_OK / E11_SELECT_1_7_6_7_OK / E11_NATIVE_DESTROY_OK；最终 E11_PASS_DETACHED_NATIVE_ONLY / E11_PROCESS_EXIT=0 / E11_RUN_END。若 STOP 或异常断线立即停，不重复运行；若相机重启后无法连接，按既有恢复步骤处理。

Ctrl+C 返回平台 `>`：
```text
pull /tmp_network/e11.log e11.log
```

将 e11.log 放到原 A7M3 test 目录即可，无需拍照或切换菜单、EVF。

## 实机结果
E11_FILE_ID_OK，随后 E11_DLOPEN_BEGIN / E11_STOP_UNEXPECTED_BACKUP / E11_PROCESS_EXIT=1 / E11_RUN_STOP；uptime 742.14→743.02，保护 stub 拦截原厂初始化调用。未到节点测试；不重复旧 E11。改用 E11B。
