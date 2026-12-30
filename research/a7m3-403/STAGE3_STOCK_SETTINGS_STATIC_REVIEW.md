# A7M3 4.03 原厂配置层静态证据（2026-12-29）

本次只读取 `work/a7m3-403/extracted/usr_verified` 已提取的 ELF 文件和既有 4.03/4.04 比较记录。未读写相机、未修改固件。分析限于组件存在性、ELF 动态依赖与字符串类别；不确定机内扩展的持久化入口或写入位置。

## 已确认的组件与依赖

- `libObj.so` 的动态依赖包含 `libBackupManager.so`、`libbackup.so`、`libInfraFsys.so`；`im.elf` 的动态依赖包含 `libbackup.so`。这是静态声明，不是每一种菜单操作的调用轨迹。
- `libInfraExtBackupCommunicator.so`、`libInfraCameraProfile.so`、`backup.ko` 以及 `viewSettingSave.uxc`、`viewSettingReset.uxc` 等也存在。前两个库名与字符串类别表明存在备份通讯/配置档案相关组件，不能据此断言具体功能路径。
- `libbackup.so`、`libInfraExtBackupCommunicator.so`、`backup.ko` 存在同步/恢复/备份相关字符串；`libObj.so` 与 `viewUnified2.so` 存在保存/读取/初始化相关字符串。关键词计数不是执行证据。
- 既有完整文件比较中，`libBackupManager.so`、`libbackup.so`、`libInfraExtBackupCommunicator.so`、`libInfraCameraProfile.so`、`libInfraFsys.so`、`backup.ko`、`im.elf`、`viewUnified2.so` 和 `viewSettingSave.uxc` 均在 4.03/4.04 间逐文件相同；`libObj.so` 和 `libSysDef.so` 有差异。

## 判断与边界

现有静态证据支持原厂将 UI、配置/备份管理与底层服务分层的假设；不能证明菜单确认时立即保存、定时保存还是正常关机时保存，也不能证明所有参数共享一种保存策略。历史两次设置区备份存在 16,112 字节差异（34 个 512 B 扇区），采集期间操作未严格控制，无法归因到具体设置。不能将设置区视为扩展程序存储空间，逻辑备份不等于可刷回。

## 一次正常设备对照建议

保持原厂功能和正常关机方式，选手动 LCD 亮度一个可逆配置。先记录初始设置，然后改变但不确认（仅在该 UI 确实支持草稿时），观察退出取消；再正常确认，记录半按快门、回放、正常休眠唤醒及正常关机重启后的显示值。若有现成受支持的配置导出能力、且能独立归因所选配置，可保存各阶段的设置记录用于离线比较；不能将原厂拍摄预设导出等同于整个配置存储。不要在写卡时断电，不初始化相机，不写固件。此测试能核验用户可见的提交语义；若没有可用的直接观察证据，精确物理提交时点仍保留未知。
