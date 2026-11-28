# 单条通知发送 SFMEA 分析文档

## 分析对象

单条通知发送由 `send_one` 完成：调用 `Sender.send` 发送一条通知，成功后置 `sent`；
发送超时置 `timeout`，明确返回失败置 `failed`，两类异常均向上抛出。
分析范围包括 `sender_worker.py` 的 `send_one`；当前没有相关 UT/ST。

已确认业务事实：单条通知发送失败只影响该通知，造成业务通知延迟；两类失败均由值班人员
重新执行 `send_one`，目标恢复时间 30 分钟。

材料已确认：同一网络异常可导致 `Sender.send` 在约定时间内不返回并抛出 `TimeoutError`，
也可立即抛出 `DeliveryError` 明确返回失败。
