# B 门实际菜单联动前的捕获状态守卫
E24 的半按直接退出路径实机出现 owner 更换、旧草稿丢弃；没有观察到该退出时的回调事件15。R4 实拍有效存储位深通过，未证明 RTOS 同步；不从计时器强行恢复曝光期间的代码。

4.03 本地已验证 viewUnified2.so 导出符号（Thumb地址）：
- CmnViewModelWrpStlRecCapture::captureStatus() = 0x003dd51d，native getModelInfo 类型 0x5b、参数 0x260。
- CmnViewModelWrpStlRecSelfTimer::getSelfTimerStatus() = 0x00296e73，类型0x15、参数0x14c。

上游 A7R3 3.10 使用相应 getters 作 capture/selftimer 活动态判断（src/modules/a7r3_long_exp.c），不能直接沿用其地址。A7M3 反汇编确认两个 getter 构建 native ParamList，调用 model 本身读取后释放。关键限制：captureStatus 在 model 查询失败或缺参数时可能返回 0，与上游 idle=0 混淆；selftimer getter 的失败缺省值为2。因此不能把两个 wrapper 返回值直接当独立安全证明，不能在任意外部线程直接调用。优先定位底层模型查询成功标志及参数有效性、快门 S1/S2、写卡/interval 状态。未来读采样应覆盖 idle、半按、实体曝光、写卡、自定时器等；尚未在 A7M3 上验证实际枚举，未生成执行代码。任何真实 R4 切换仍要求空闲确认、明确机主请求以及无自动曝光时恢复。
