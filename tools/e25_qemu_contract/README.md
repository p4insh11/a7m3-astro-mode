# E25 独立 QEMU 合同验收 v0.1

这是独立命令行 ELF 测试工具。它不读写相机固件，不连接、修改或模拟调用原厂进程；显示和 B 门后端均为合成状态。不能据此宣称原厂菜单集成成功。

## 构建和执行

在已有的目标兼容 C 工具链中进入本目录，运行 `make`。交叉编译则为 `make CC=<已有的目标编译器> OUT=e25-contract-arm`；不要仅从 CPU 架构推断 ABI 或 libc/内核最低版本兼容性。必要时使用目标工具链支持的静态链接参数 `LDFLAGS=-static`。复制产物到仿真机，执行：

```sh
./e25-contract-arm --selftest > e25-result.log
./e25-contract-arm --manual
```

默认构建的文件名是 e25-contract，而示例是 OUT=e25-contract-arm 时的文件名。

自检通过标志为退出码 0 和 RESULT 行的 failed=0。请返回 RESULT 和任何 FAIL 行。人工模式可输入 enter、mode 0/1/2、level 0/1、evf 0/1、test 0/1、confirm、close、dispatch、ok、fail、status、quit。每次输入一行（如 mode 2）。这里的 ok/fail 是合成后端回执，不是硬件状态。退出无需恢复原厂配置，因为没有访问原厂配置。

## 验证覆盖

- 四类退出标签共用统一的 close；192 组模式/亮度/EVF/B 门 TEST/退出/确认组合。
- 旧 generation 不能修改、确认或关闭新页面；无确认时取消草稿。
- OFF 下不可编辑从属项，重开恢复已确认的亮度和 EVF 值。
- 快速合成波轮输入不隐式确认，不验证物理输入映射。
- 串行回执、旧已应用状态记录、最新快照合并、重复回执拒绝、不确定状态阻断。
- B 门仅 TEST 模拟，无曝光功能。

2026-12-28 本地主机 GCC x86_64 静态构建：3515 项断言通过，人工模式交互通过。未运行 ARM ELF/QEMU；当前构建机器没有 ARM 工具链。UBSan/ASan 运行关闭 LeakSanitizer（沙箱 ptrace 限制）。

## 菜单外观预览

打开 [menu-preview.html](menu-preview.html)。独立深色菜单预览引用仓库已有原创 [望远镜和星星图标](../../assets/astro_icon/astro-icon-selected.png)，预览用于视觉和状态交互，不属于原厂 UI，也不载入仿真系统的菜单。此预览与 ELF 是不同入口。图标的相机端纹理加载依旧未验收。
