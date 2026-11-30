# 保障房续租材料对话检索 · 业务规格

街道住房服务坐席提交保障房续租追问。续租多轮追问保留明确主体，先按辖区和生效期筛材料，再做逐段检索与可验证告知。

最终输出为带窗口证据的材料告知或拒答凭据。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `conversation_scope`

只继承租户明确提过的辖区。末轮寻找续租材料、预约或期限，辖区同时出现时追问。

输入字段 `turns`（rows）、`districts`（words）。

可复算核对项 `focus.district`、`focus.topics`。

### `bulletin_access`

在候选检索前裁剪辖区、角色和有效日，并对相同标识选最新可见修订。

输入字段 `focus`（obj）、`roles`（words）、`day`（int）、`bulletins`（rows）。

可复算核对项 `allowed_bulletins.0.id`、`withheld_bulletins`。

### `renewal_evidence`

以主题精确路与问题字符覆盖路联合召回。短问句不要求重复历史主体。

输入字段 `allowed_bulletins`（rows）、`focus`（obj）、`lookup_limit`（int）。

可复算核对项 `evidence_pool.0.notice.id`、`evidence_pool.0.topic`。

### `notice_citation`

只引用带主题前缀的原始条款句子，来源记录以字符切片复查。

输入字段 `evidence_pool`（rows）。

可复算核对项 `citation_fragments.0.quote`、`citation_fragments.0.start`。

### `desk_reply`

各主题必须有唯一一致的正式措辞。主题冲突或证据不足时抑制自动告知。

输入字段 `focus`（obj）、`citation_fragments`（rows）、`minimum_coverage`（int）、`withheld_bulletins`（int）。

可复算核对项 `decision`、`citations.0.source`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
