# A7M3 4.03 B 门主机事务契约

Python 3.9 标准库测试。所有写入都发生在进程内的两个固定长度字节缓冲区。跳板使用测试用的 4 字节对齐 ARM 入口（bit0 清零）。检查函数和续点使用 Sony Thumb 指针（bit0 置位）。旧版误置入口 bit0 的签名会被拒绝。

在仓库根目录执行以下命令。第二条额外校验本地 4.03 镜像的 SHA-256、两处原厂签名、恢复指令和 G/G2 槽初值。

```sh
python3 -B -m unittest discover -s tools/bulb14_host_contract -v
BULB14_STOCK_IMAGE=../work/a7m3-403/extracted/nflasha3/av-cam.bin \
  python3 -B -m unittest discover -s tools/bulb14_host_contract -v
```

两段签名均需完整匹配。接受的快照是 `ORIG12 + stock`、`ORIG12 + R4 patch` 和 `当前跳板 + stock`。跨段混装、部分改写、不同入口的跳板，以及沿用 A7R3 BL 位移的 96 字节均拒绝。ON 和 OFF 都可清理精确识别的旧 R4，按历史 ON 的反序 `0,12,22,94,88,90` 还原半字。清理与安装共用一个事务。

锁属于缓冲区。占用期间的请求返回 `BUSY`，不读写也不报告快照状态。重复请求以本次完整读回为准。每笔写入检查对应字节，提交和回滚都要求两段完整读回。失败时回放本次尝试过的写入，含报告失败前可能部分写入的那一步。恢复到初始签名后返回 `ROLLED_BACK`。无法确认时返回 `UNCONFIRMED/UNKNOWN`，下一次请求重新识别两段。测试覆盖全部 64 个 R4 半字组合、两种并发方向、读写失败、静默丢写和部分写入。

模型只验证主机上的字节与请求契约。设备取指、缓存同步、拍摄静止窗口、模块驻留和 RAW 结果需要独立证据。

`frame_model.py` 另对照原厂、R4 和上游 Scheme A 的常规四组 ID 路径。
它记录 Q 的输入 ID 和该分支是否置位 `+0x9ac`，将特殊模式支路与实际
Q 数值留给固件证据。测试枚举独立字段，包括 B 组分类非零、全局 override、
末端守卫与 R4 替代字段。提供镜像时另解码原厂 TBH，核对两个模式组。
