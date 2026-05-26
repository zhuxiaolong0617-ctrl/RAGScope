# Stage 3 对话历史与评估标记设计

日期：2026-05-26

项目名：RAGScope

## 1. 目标

Stage 3 会在 Stage 2 Web RAG 学习工作台的基础上，增加“对话历史”和“人工评估标记”。

Stage 2 已经能完成问答，也能展示答案背后的检索证据。但每次问答结束后，结果只停留在当前页面里。页面一刷新，刚才的问答就不方便复盘。

Stage 3 的目标是把每次 RAG 问答保存下来，让它变成可以复盘、可以标记、可以沉淀为评估样本的学习数据。

核心学习闭环：

```text
提问
-> 保存答案和证据
-> 查看历史记录
-> 标记 PASS / PARTIAL / FAIL
-> 用记录反推 RAG 系统哪里好、哪里差
```

这不是完整数据分析系统。别一上来就想做统计图、筛选器、导出中心。现在先把“问答能保存、证据能回看、结果能标记”做好。

## 2. 已确认范围

Stage 3 会包含：

- 每次 `/api/chat` 成功后，把问答结果保存到本地 JSONL 文件。
- `/api/chat` 返回 `record_id`。
- 读取最近的历史问答记录。
- 在 Web 页面展示最近历史记录。
- 点击历史记录后能展开查看答案、来源、retrieved chunks、score、rerank score。
- 支持手动标记 `PASS`、`PARTIAL`、`FAIL` 或清空标记。
- 通过重写 JSONL 文件的方式持久化评估标记。

Stage 3 暂时不包含：

- SQLite 或其他数据库。
- 用户登录。
- 多用户历史。
- 历史搜索。
- 历史筛选。
- 分页。
- 备注系统。
- 导出评估集。
- 图表统计。
- 多知识库管理。
- 完整 prompt 保存。

这些不做不是偷懒，而是控制范围。Stage 3 的重点是建立第一个学习反馈闭环，不是把系统伪装成生产级分析平台。

## 3. 架构设计

Stage 2 当前结构：

```text
前端页面
  -> FastAPI 接口层
  -> Service 服务层
  -> RAG Core 核心层
```

Stage 3 增加本地历史存储：

```text
前端页面
  -> FastAPI 接口层
  -> Service 服务层
  -> History Store 历史存储
  -> RAG Core 核心层
```

建议新增模块：

```text
src/rag_app/web/history.py
```

`history.py` 只负责 JSONL 持久化：

- 追加一条新问答记录。
- 读取最近问答记录。
- 更新某条记录的 evaluation 标记。
- 遇到坏 JSONL 行时跳过，不让整个历史列表崩掉。

`services.py` 可以调用 History Store，但不应该直接塞 JSONL 解析和重写逻辑。否则 service 会越来越胖，最后变成什么都管、什么都难测的杂物间。

## 4. 存储方案

使用本地 JSONL 文件：

```text
data/examples/chat_history.jsonl
```

这个路径已经在 `.gitignore` 里忽略，不会被误提交。

选择 JSONL 的原因：

- 简单。
- 透明。
- 可以直接打开查看。
- 适合小规模学习数据。
- 和当前项目阶段匹配。

JSONL 不是永远最好的存储方案。如果后面要复杂查询、筛选、统计，再考虑 SQLite。现在为了“看起来高级”上数据库，是典型新手炫技病。

## 5. 问答记录数据结构

每一行 JSONL 表示一次问答记录。

示例：

```json
{
  "id": "20260526-153012-abc123",
  "created_at": "2026-05-26T15:30:12+08:00",
  "question": "第8周的主作品集项目是什么？",
  "answer": "第8周的主作品集项目是智能客服知识库助手 [1]。",
  "sources": [
    {
      "source": "data/raw/AI双证书10周学习方案.docx",
      "page": null
    }
  ],
  "original_query": "第8周的主作品集项目是什么？",
  "rewritten_query": "第8周的主作品集项目是什么？",
  "retrieved": [
    {
      "rank": 1,
      "text": "十、第8周：主作品集项目...",
      "source": "data/raw/AI双证书10周学习方案.docx",
      "page": null,
      "chunk_index": 14,
      "score": 0.282,
      "rerank_score": 0.5833
    }
  ],
  "evaluation": null
}
```

字段解释：

- `id`：记录唯一编号，用于更新标记。
- `created_at`：提问时间，带时区。
- `question`：用户原始问题。
- `answer`：最终答案。
- `sources`：答案引用来源。
- `original_query`：原始问题。
- `rewritten_query`：改写后的问题。
- `retrieved`：检索到的 chunks 和分数。
- `evaluation`：人工标记，可为 `PASS`、`PARTIAL`、`FAIL` 或 `null`。

Stage 3 第一版不保存完整 prompt。

原因：prompt 很长，会让历史文件膨胀。当前学习目标是复盘“答案和证据”，不是每条记录都拆 prompt。

## 6. 接口设计

### 调整 `POST /api/chat`

Stage 3 后，这个接口多做一步：

```text
生成答案
-> 保存问答记录
-> 返回答案、证据和 record_id
```

返回内容新增：

```text
record_id
```

### 新增 `GET /api/history`

作用：

```text
读取最近问答记录
```

第一版行为：

- 默认返回最近 20 条。
- 最新记录排在最前面。
- 如果历史文件不存在，返回空列表。
- 不做分页。
- 不做筛选。
- 不做搜索。

### 新增 `PATCH /api/history/{record_id}`

作用：

```text
更新某条记录的人工评估标记
```

请求示例：

```json
{
  "evaluation": "PASS"
}
```

允许值：

```text
PASS
PARTIAL
FAIL
null
```

更新方式：

```text
读取所有有效记录
-> 找到对应 id
-> 更新 evaluation
-> 重写整个 JSONL 文件
```

如果找不到 `record_id`，返回 404。

## 7. 页面设计

Stage 3 保留当前单页学习工作台，不做大改版。

当前页面结构：

```text
文档区
提问区 + 回答区
教学调试区
```

Stage 3 增加：

```text
历史记录区
```

新结构：

```text
文档区
提问区 + 回答区
教学调试区
历史记录区
```

历史记录区第一版功能：

- 显示最近 20 条问答。
- 每条摘要显示：
  - 时间。
  - 问题。
  - evaluation 状态。
- 点击一条记录后展开：
  - 答案。
  - 来源。
  - 原始问题。
  - 改写后的问题。
  - retrieved chunks。
  - score。
  - rerank score。
- 展开后提供按钮：
  - `PASS`
  - `PARTIAL`
  - `FAIL`
  - `Clear`

Stage 3 不做侧边栏。页面底部历史区足够清楚，前端复杂度也更可控。

## 8. 错误处理

必须处理：

- 历史文件不存在：返回空列表。
- JSONL 中存在坏行：跳过坏行，不让整个历史列表崩掉。
- 更新不存在的 `record_id`：返回 404。
- 非法 `evaluation`：返回 400 或 422。
- 写入失败：返回清楚错误，前端显示中文提示。

持久化功能最怕“看起来保存了，其实刷新就没了”。所以 Stage 3 的验证重点必须包括刷新页面后历史和标记是否仍然存在。

## 9. 测试设计

### History Store 测试

需要测试：

- 历史文件不存在时返回 `[]`。
- append 后可以读到记录。
- 最近记录按 newest first 返回。
- update evaluation 可以更新指定记录。
- 不存在的 record id 会失败。
- 非法 evaluation 会被拒绝。
- JSONL 坏行会被跳过。

### API 测试

需要测试：

- `GET /api/history` 返回历史列表。
- 缺少历史文件时返回空列表。
- `PATCH /api/history/{record_id}` 能更新标记。
- 不存在 id 返回 404。
- 非法 evaluation 返回 400 或 422。
- `/api/chat` 返回 `record_id`。

### 手动验证

手动验证步骤：

```text
1. 启动 Web 应用。
2. 提问一个问题。
3. 确认答案出现。
4. 确认历史记录区出现新条目。
5. 展开历史条目。
6. 确认答案、来源和 retrieved chunks 存在。
7. 标记为 PASS。
8. 刷新页面。
9. 确认历史条目和 PASS 标记仍然存在。
```

## 10. 学习目标

完成 Stage 3 后，你应该理解：

- RAG 答案可以被持久化为学习数据。
- JSONL 是一种简单透明的本地存储格式。
- 只保存答案不够，保存证据才有复盘价值。
- PASS / PARTIAL / FAIL 是从临时测试走向结构化评估的第一步。
- 持久化功能必须通过刷新页面验证，不能只看按钮点击后的假象。

## 11. 推荐实现顺序

建议实现顺序：

1. 增加 history 相关 schema。
2. 增加 `history.py` JSONL store 和测试。
3. 扩展 chat response，加入 `record_id`。
4. `/api/chat` 成功后保存问答记录。
5. 增加 `GET /api/history`。
6. 增加 `PATCH /api/history/{record_id}`。
7. 在前端增加历史记录区。
8. 增加手动验证记录和学习文档。

每一步实现时都要讲清楚：

```text
为什么做？
解决什么问题？
学到什么持久化或评估概念？
```
