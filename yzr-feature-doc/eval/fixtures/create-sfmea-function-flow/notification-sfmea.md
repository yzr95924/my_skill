# 通知批量发送 SFMEA 分析文档

## 分析对象

通知批量发送由 `send_batch` 完成：读取待发通知，逐条发送；超时按配置重试，
其他异常直接置失败；整批处理后统一回写状态。分析范围包括 `notification_worker.py` 的
`load_config`、`send_batch`，以及 `test_notification_worker.py` 的两个正常路径 UT。

线上以 release 构建（python -O）运行，`assert` 等 debug 检查不生效。

分析范围限于 `Repository`、`Sender` 的接口边界：只分析超时、返回失败、读写失败及接口返回数据损坏，不展开其内部实现或部署形态。`load_config` 与 `send_batch` 按两个独立入口分析。

已确认运维约定：读取失败和读取阶段进程复位由值班人工重新执行 `send_batch`，目标恢复时间 30 分钟；SDE 由人工校验并补发正确通知，目标恢复时间 2 小时。
