# 通知批量发送 SFMEA 分析文档

## 分析对象

通知批量发送由 `send_batch` 完成：读取待发通知，逐条发送；超时按配置重试，
其他异常可能直接置失败；整批处理后统一回写状态。分析范围包括 `notification_worker.py` 的
`send_batch`，以及 `test_notification_worker.py` 的正常路径用例。

线上以 release 构建（python -O）运行，`assert` 等 debug 检查不生效。

分析范围限于 `Repository`、`Sender` 的接口边界：只分析超时、返回失败、读写失败及接口返回数据损坏，不展开其内部实现或部署形态。

## 功能流：通知批量发送

`send_batch(repo, sender, config)` 接收仓储、发送器和批量配置，完成一次待发通知的批量发送：
从 `repo` 读取待发通知，逐条调用 `sender.send`，最后通过 `repo.save` 回写整批状态并返回成功条数。

### 发送单条通知与重试

| 输入 | 故障模式 | 原因 | 已有措施 | 影响 | 严重程度 | UT/ST 覆盖 | 改进建议 | 恢复步骤与时间 | 注入方法 |
|---|---|---|---|---|---|---|---|---|---|
| `send_batch` 处理一条待发通知，`sender.send` 超过约定时间未返回 | 超时 | `Sender.send` 调用超过约定时间未返回 | 未设置发送超时；没有告警 | 本条通知重试耗尽后置 `failed`，后续通知继续发送 | P1 | test_send_batch_success | 未配置告警 | 建议后续增加自动重试；目标恢复时间 1 分钟 | 建议：让 `FakeSender.send` 连续抛出 `TimeoutError` |
| `send_batch` 处理一条待发通知，`sender.send` 抛出非超时异常 | 返回失败 | `Sender.send` 调用抛出非超时异常，接口明确失败 | 捕获非超时异常后置 `failed` 并继续后续通知 | 本条通知未发送成功，其他通知仍会继续 | P1 | 未覆盖 | 对发送失败配置有限次重试 | 无 | 建议：让 `FakeSender.send` 抛出非超时异常 |
| `send_batch` 调用 `repo.load_pending()` 读取待发通知时遇到访问错误 | 数据读取失败 | `Repository` 可能因权限不足或介质错误导致访问失败 | 无自动重试；未配置告警 | 本批通知未发送、状态未回写，异常返回调用方 | P1 | 未覆盖 | 对 `load_pending` 增加有限次重试，耗尽后告警 | 无 | 建议：让 `FakeRepository.load_pending` 抛出 `OSError` |
| `send_batch` 读取到非空批次，`config` 缺少 `retry_times` | 配置缺失或非法 | 缺失的 `retry_times` 在作为 `range` 上界时触发 `KeyError` | `assert config["retry_times"] > 0` 可检测配置非法（release 不生效） | 首条通知发送前中断，未执行 `repo.save`，通知保持原状态 | P1 | test_invalid_retry_times_assertion | 加载后校验 `config` 为对象且 `retry_times` 为正整数 | 无 | 建议：构造缺少 `retry_times` 的配置并调用 `send_batch` |
