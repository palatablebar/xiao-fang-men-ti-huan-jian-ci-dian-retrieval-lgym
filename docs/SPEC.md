# 消防门替换件词典检索数据与决策约定

业务回执含 `find-part` 的结果、各阶段来源版本及隔离计数。

## 请求与状态

查询由 `POST /api/find-part` 或 CLI 的 `find-part` 命令接收。请求示例位于 `sample_data/request.json`。`at` 是观察时刻，接受带时区 ISO 8601。省略时采用服务器 UTC 当前时间。

每个来源版本为不可变快照。`replace` 全量替换，`delta` 依据 `expected` 指定的上一版本应用记录级修改。`operation=remove` 仅用于增量发布。`effective` 指定生效时间，多次操作同一时点时按提交顺序。撤销将旧版本重新激活，旧的发布活动和回执仍可查询。

`starts`（含）和 `ends`（不含）在版本内部限制单条记录的可见区间。无效区间、错误类型和重复 ID 会隔离。未明确允许部分发布时，存在隔离行会终止整个发布。

请求在同一个 SQLite 读快照内选取所有生效版本。各阶段回执记录直接上游的指纹，指纹由渠道、发布流水、来源内容、上游和当次阶段结果计算。

## 来源与业务规则

| 来源 | 字段（必填，问号为可选） | 使用方式 |
|---|---|---|
| `door_plate` | `spelling` text, `side` text, `precedence` integer | 提取铭牌原文及位置，按别名优先级识别门扇方向。 |
| `regional_glossary` | `alias` text, `family` text, `region` text, `priority` integer | 同一地区优先使用精确来源映射，最高优先级冲突时停止改写。 |
| `repair_intent` | `family` text, `model` text, `left_ok` flag, `right_ok` flag, `min_width` integer, `max_width` integer | 用实际门宽、门型和现场耐火等级筛选可施工的系列。 |
| `fitting_catalog` | `profile` text, `model` text, `holes` integer, `lead_hours` integer, `quantity` integer | 安装孔距相近的备件按交期和库存排序，缺货不参与匹配。 |
| `frame_certification` | `part` text, `rating` integer, `certificate` text, `status` text | 只保留认证有效且覆盖门扇现有耐火级别的库存件。 |
| `spare_card` | `region` text, `max_lead` integer, `instruction` text | 用已批准件的交期签发寻件回单，超时转维修主管。 |

## 输出

`status=served` 表示已完成裁决。业务空集仍返回一份回执。`result.items` 为按业务顺序选出的对象，`result.reasons` 逐项说明排除或降级。缺失生效版本时返回 `unavailable`，写入遇到过期的 `expected` 返回 HTTP 409。

### 铭牌缺失与推断标记

请求消息中解析不出任何铭牌型号时，`door_plate` 起逐级把 `result.inferred=true` 透传到最终回单，且顶层给出 `certainty=inferred`（有铭牌路径为 `confirmed`）。该路径下：

- 不依赖别名系列，`repair_intent` 按门宽、门向和现场耐火等级在全部有效系列内推断可装型号；
- `fitting_catalog` 仍逐行核对型号、库存与孔距（容差 ±2），同型号不同孔距分开判断，对不上的条目以 `hole_spacing_mismatch` 进 `reasons`，不进候选；
- 两个以上型号同时符合时全部保留在 `items` 中，按孔距偏差、交期、库存排序，不得只留第一个；
- 即使候选交期满足 `spare_card` 策略，回单也只能签发 `action=manual_review`，且不写 `part`/`certificate` 确定字段，推断型号不得以确定型号入单，`reasons.inference=inferred_without_nameplate` 标明依据。

有铭牌的确认路径中，交期达标的合格件同样全部保留在 `items`，首个候选额外写入 `part` 与 `certificate` 作为主签发件。

### 孔距晚到与重启复现

孔距等现场记录晚到时，用更新后的请求重新提交（或调用 `Registry.recheck`）即按新记录对原单重判，不读取、不覆盖任何历史结论；旧回执仍可凭 `receipt` 回查。所有结论、来源版本、上游指纹和待核依据都保存在 SQLite 中，服务重启后回执内容与重判结果保持一致。

样例中混入缺字段、空区间和同 ID 上下游冲突。查询使用干净的有效行，隔离内容可通过来源历史回查。
