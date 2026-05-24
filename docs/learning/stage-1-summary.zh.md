# Stage 1 阶段总结

日期：2026-05-24

Stage 1 已经完成了一套本地命令行版本的 RAG 基础系统。它可以读取真实文档，构建向量索引，检索证据，生成带引用的答案，并且可以分别评估“检索质量”和“答案质量”。

这已经不只是项目骨架。它现在是一个可以用于学习和测试 RAG 工作流的完整 CLI demo。

## 已完成能力

Stage 1 现在支持：

- 通过 `.env` 管理环境配置；
- 加载 TXT、Markdown、PDF、DOCX 文档；
- 固定长度切块和段落感知切块；
- 调用真实的 OpenAI-compatible Embedding API；
- 使用 Chroma 存储向量；
- 将文档切块写入 Chroma；
- 从向量库中检索相关 chunk；
- 根据检索到的上下文组装 prompt；
- 调用真实的 OpenAI-compatible Chat Model；
- 在答案中生成类似 `[1]` 的引用；
- 使用 keyword rerank 对候选 chunk 重新排序；
- 针对一个已观察到的弱查询模式做 rule-based query rewrite；
- 评估检索质量；
- 评估答案质量；
- 提供一份实际运行项目的 runbook 操作手册。

当前完整工作流是：

```text
源文档
-> 加载文档
-> 切分成 chunks
-> 对 chunks 做 embedding
-> 存入 Chroma
-> 必要时改写检索问题
-> 检索候选 chunks
-> 对候选 chunks 做 keyword rerank
-> 组装 prompt
-> 调用 chat model
-> 返回带引用的答案
```

## 当前基准线

针对当前的学习方案文档，推荐使用：

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

当前已验证结果：

```text
检索评估：16/16 命中
答案评估：8/8 通过
自动测试：72 个通过
```

推荐的单次提问命令：

```bash
python scripts/chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

## 每种评估是什么意思

检索评估检查的是：系统能不能把包含正确证据的 chunk 找出来。

答案评估检查的是：最终答案是否包含关键事实，是否带有 `[1]` 这样的引用，以及是否避免了无依据的错误说法。

两个评估都通过，说明当前 demo 在已覆盖的问题上可以稳定工作。但这不代表这个 RAG 系统对所有问题都永远正确。它代表的是：项目现在有了可测量的基准线，而不是只靠感觉说“好像能用”。

## 重要学习点

这个项目在实践中展示了这些 RAG 经验：

- 在怪大模型之前，先检查 chunk。
- 如果正确证据没有被检索出来，答案生成阶段很难可靠补救。
- chunk 边界很重要，因为标题和细节需要尽量留在一起。
- 真实 Embedding API 会有服务商限制，比如单次 batch size。
- `top_k` 是召回率和噪声之间的取舍：太低会漏证据，太高会带来更多干扰。
- reranking 可以改善候选 chunks 的排序。
- reranking 不能救回一开始就没有被检索到的证据。
- query rewrite 可以把自然语言问题改写成更适合检索的问题。
- query rewrite 应该范围窄、可评估，不能因为听起来高级就乱加。
- 评估集应该随着系统一起成长。

## 当前限制

Stage 1 是学习级 CLI demo，不是生产系统。

已知限制：

- query rewrite 只是针对当前学习方案中一个失败案例的窄规则；
- keyword reranker 透明、容易理解，但很简单，不是语义级 reranker；
- 评估集覆盖的是当前文档，不代表任意文档都能通过；
- Chroma 重建需要手动执行；
- 没有 Web UI；
- 没有多用户状态；
- 没有对话记忆；
- 没有文档删除或增量更新索引流程；
- 当前引用主要展示源文件和页码类 metadata，还不是精细文档锚点；
- 答案评估使用确定性的关键词检查，不是模型裁判。

这些限制在 Stage 1 是可以接受的。不要把“还没做生产级功能”误认为“项目失败”。Stage 1 的目标是学习并完成本地 RAG 基础管线。

## 关键文件

项目入口：

```text
README.md
```

运行手册：

```text
docs/learning/stage-1-runbook.md
```

学习笔记：

```text
docs/learning/stage-1-rag-basics.md
```

评估用例：

```text
data/examples/retrieval_eval.jsonl
data/examples/answer_eval.jsonl
```

主要命令行工具：

```text
scripts/inspect_chunks.py
scripts/ingest.py
scripts/search_chunks.py
scripts/preview_prompt.py
scripts/chat_once.py
scripts/evaluate_retrieval.py
scripts/evaluate_answers.py
```

## 推荐的 Stage 1 操作流程

按这个顺序执行：

```text
检查 chunks
-> ingest 入库
-> 评估检索
-> 评估答案
-> 单次提问
```

简化版命令：

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100 --preview 260
python scripts/ingest.py --path data/raw --reset --save-chunks --embedding real
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

如果你跳过检查和评估，直接问模型，那你不是在调试 RAG。你只是让一个很会说话的模型帮你掩盖管线问题。

## Stage 2 可选方向

Stage 2 有三个合理方向。

### 方向 A：Web UI

构建一个简单界面，用来上传文档、提问、查看引用。

适合目标：项目展示和真实交互体验。

### 方向 B：RAG 质量增强

继续提升 query rewrite、reranking、评估报告和失败分析能力。

适合目标：深入学习 RAG 工程质量。

### 方向 C：知识库管理

支持多个 collection、文档删除、增量索引、索引状态查看。

适合目标：把项目推进成更实用的知识库工具。

## 推荐方向

下一步最推荐方向 A：Web UI。

原因：Stage 1 已经有可工作的 CLI 管线。Web UI 会让项目更容易使用、更容易展示，也更容易暴露真实交互中的问题。

但是 Web UI 不应该替代现有管线纪律。它应该调用同一套已经测试过的后端模块，并保留现有评估命令。

## 完成标准

当满足下面条件时，可以认为 Stage 1 完成：

- 当前基准命令可以通过；
- runbook 是准确的；
- summary 已经写好；
- 你理解 README、runbook、learning docs 分别是干什么的；
- Stage 2 方向是经过思考后选择的，而不是拍脑袋继续加功能。

到这里，Stage 1 已经可以进入最终复盘。
