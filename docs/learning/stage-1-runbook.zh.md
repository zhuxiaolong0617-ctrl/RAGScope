# Stage 1 运行手册

这份运行手册是当前命令行 RAG 项目的实际操作指南。

当你忘记先跑哪个命令时，就看它。忘记很正常；靠猜命令然后怪大模型，这才不正常。

如果你想看 Stage 1 完成了什么，请读：

```text
docs/learning/stage-1-summary.zh.md
```

## 当前基准线

针对当前这份学习方案文档，推荐使用下面这组基准命令：

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

当前已验证结果：

```text
检索评估：16/16 命中
答案评估：8/8 通过
```

## 正常运行流程

### 1. 放入源文档

把你要让 RAG 读取的资料放到：

```text
data/raw
```

当前支持的格式：

```text
.txt
.md
.pdf
.docx
```

### 2. 先检查 chunks，再入库

运行：

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100 --preview 260
```

你要重点看：

- 文本有没有乱码；
- 段落有没有被切得很碎；
- 章节标题有没有保留下来；
- 答案和它所属的标题有没有被拆开。

这一步很重要。RAG 不是把文档扔进去就万事大吉。切块切坏了，后面检索和回答都会跟着坏。

### 3. 重建 Chroma 向量库

当文档、切块逻辑、embedding 配置发生变化后，运行：

```bash
python scripts/ingest.py --path data/raw --reset --save-chunks --embedding real
```

这一步会做：

```text
读取文档 -> 切块 -> 调用真实 embedding API -> 写入 Chroma
```

如果你改了源文档、切块方式、embedding 模型或 embedding 模式，就应该重新入库。

继续用旧向量库，就像拿昨天的地图找今天新修的路。找错了别怪模型。

### 4. 评估检索质量

运行：

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

这一步检查的是：

```text
系统有没有把包含正确证据的 chunk 找出来
```

如果检索评估失败，先不要去调大模型。

原因很简单：证据都没找出来，大模型再会说也只能瞎编或者猜。

### 5. 评估答案质量

运行：

```bash
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

这一步会调用 chat model，所以会产生真实 API 调用。

它检查的是：

```text
答案是否包含关键事实
答案是否带有 [1] 这种引用
答案是否出现禁用的无依据说法
```

评估集要小而准，不要一上来搞几十上百题。那不是认真，是烧钱。

### 6. 单次提问

运行：

```bash
python scripts/chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

学习阶段建议加上 `--debug`。

它会显示模型看到了哪些 retrieved chunks。这样你就能知道答案是基于什么证据生成的。

## 每一步证明什么

`inspect_chunks.py` 证明：源文档被读取了，而且切块看起来基本合理。

`ingest.py` 证明：chunks 可以被 embedding，并且能写入 Chroma。

`evaluate_retrieval.py` 证明：系统能找到预期证据。

`evaluate_answers.py` 证明：最终答案包含关键事实和引用。

`chat_once.py` 证明：用户实际提问链路可以跑通。

## 推荐参数

当前推荐参数：

```text
embedding: real
top_k: 8
rerank: keyword
rewrite: rule
```

为什么这样选：

- `real`：使用真实的 embedding API；
- `top_k=8`：给当前文档足够的候选 chunks；
- `keyword`：用关键词 rerank 把更像问题的 chunk 排到前面；
- `rule`：修复当前学习方案中一个已知的弱查询模式。

这组参数不是宇宙真理。它只是当前文档和当前评估集下验证过的稳定基准线。

## 失败排查指南

### 如果检查 chunks 时显示 `documents: 0`

检查：

- 文件是否真的放在 `data/raw`；
- 文件格式是否受支持；
- 当前支持 TXT、Markdown、PDF、DOCX。

### 如果 chunks 看起来乱码或很奇怪

可能原因：

- loader 对该文档内容支持不好；
- 文档本身格式复杂；
- PDF 可能是扫描件，不是真文本。

可以尝试：

- 把文档另存为 TXT；
- 把文档另存为 PDF；
- 换一个更干净的测试文档。

### 如果检索没有找到预期证据

先检查：

- 增大 `--top-k`；
- 对比 `--rerank none` 和 `--rerank keyword`；
- 如果问题符合已知弱模式，再试 `--rewrite rule`；
- 用 `search_chunks.py` 手动看检索结果。

不要第一反应就调 prompt。证据没找到，prompt 写得再优雅也没用。

### 如果检索通过，但答案评估失败

检查：

- 答案是否缺少引用；
- prompt 是否约束不够清楚；
- `expected_answer_terms` 是否太死板；
- 是否出现了 forbidden terms；
- 用 `chat_once.py --debug` 查看模型到底看到了哪些 chunks。

### 如果 API 调用失败

检查：

- 项目根目录是否有 `.env`；
- `.env` 里是否有 `LLM_API_KEY`；
- `LLM_BASE_URL` 是否是 OpenAI-compatible endpoint；
- 阿里云百炼当前使用：

```text
https://dashscope.aliyuncs.com/compatible-mode/v1
```

## 便宜的本地测试模式

如果你只是想检查本地管线，不想调用服务商 API，可以使用 deterministic embedding：

```bash
python scripts/ingest.py --path data/raw --reset --embedding deterministic
python scripts/search_chunks.py "你的问题" --top-k 8 --embedding deterministic
```

注意：deterministic embedding 只是接线测试，不代表真实语义检索能力。

别拿它的检索效果判断 RAG 质量。那就像拿玩具尺子量房子，还嫌房子不准。

## 什么时候需要重新入库

下面情况需要用 `--reset` 重建 Chroma：

- 换了源文档；
- 改了切块逻辑；
- 改了 `CHUNK_SIZE`；
- 改了 `CHUNK_OVERLAP`；
- 改了 embedding model；
- 在 `deterministic` 和 `real` embedding 之间切换。

下面情况不需要重新入库：

- 改 prompt；
- 改 `top_k`；
- 改 rerank 模式；
- 改 query rewrite 模式；
- 改 answer evaluation cases。

## 当前学习规则

记住这个顺序：

```text
先 inspect
再 ingest
再 evaluate retrieval
再 evaluate answers
最后 chat
```

如果你跳过前面步骤，直接 chat，然后发现答案不好，那你不是在调试 RAG。你只是在让一个很会说话的模型掩盖你的管线问题。
