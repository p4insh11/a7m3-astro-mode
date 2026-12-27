# E11B — 原厂节点生命周期验证（4.03）
E11 实机原厂文件校验通过，但 dlopen 尚未返回就遇到 Backup_Read，测试主动退出。E11B 不访问真实 Backup；独立进程中只在 dlopen 阶段允许 912 个经反汇编核查的返回地址，返回原厂非零错误码 1，不写出参。所有 912 调用的非零分支都直接返回；另一个忽略返回值的调用点禁止。验证调用者所属库路径、基址、相对返回地址、调用数，加载完立即禁用 stub。其他外部调用仍停止。对真实相机菜单没有写入，不读或写 Backup/Flash/MMIO，不触碰 im.elf 内存。原厂初始化及节点代码仍可能触发异常监控，首次实机只执行一次。未验证实际 UI 或功能绑定。

## Windows 操作
将 tests/e11b_native_tree 中 e11b_native_tree.elf、e11b_run.sh 复制到 C:\A7M3。核对 SHA256.txt；不需要重启、拍摄或切换菜单。若在 BusyBox #，Ctrl+C 回到平台 >。

平台 >：
```
push e11b_native_tree.elf /tmp_network/e11b_native_tree.elf
push e11b_run.sh /tmp_network/e11b_run.sh
shell
```

BusyBox #：
```sh
/bin/busybox sh /tmp_network/e11b_run.sh >/tmp_network/e11b.log 2>&1
cat /tmp_network/e11b.log
```

预期 E11B_FILE_ID_OK / E11B_DLOPEN_OK / E11B_NATIVE_SYMBOLS_OK，三轮原厂构造、7 分类、属性及切换/销毁测试，最后 E11B_PASS_DETACHED_NATIVE_ONLY / E11B_PROCESS_EXIT=0 / E11B_RUN_END。E11B_BACKUP_ERROR_COUNT_HEX 的数字是本进程模拟失败次数，不是真实 Backup 操作次数。若 STOP、异常断线或重启不要重试旧包。Ctrl+C 返回平台 > 后：
```
pull /tmp_network/e11b.log e11b.log
```
放入 A7M3 test 目录。

## 实机结果
2026-12-27：三轮全 PASS，进程 exit=0，epoch=101 未改变；905 次受限模拟错误返回，真实 Backup 未访问。下一步 E12，不再重复 E11B。
