# Stage 2 完成总结

日期：2026-05-26

## 1. 当前结论

Stage 2 已完成。

当前项目已经从 Stage 1 的命令行 RAG Demo，升级为一个可本地运行的 Web RAG 学习工作台。

现在可以完成完整流程：

```text
上传文档
-> 覆盖重建知识库
-> 提问
-> 生成答案
-> 查看来源
-> 查看 retrieved chunks、score、rerank score
```

这说明项目已经具备最小可用的 Web RAG 应用形态。

但它仍然是学习型工作台，不是生产级产品。不要看到网页能跑就开始脑补“平台化”。平台化是后面的事，现在的关键是：你已经看懂了 Web RAG 的主链路。

## 2. Stage 2 新增能力

Stage 2 新增了以下能力：

- FastAPI Web 后端。
- 单页 Web 学习工作台。
- 文档上传接口。
- 覆盖式知识库重建接口。
- RAG 问答接口。
- 来源展示。
- retrieved chunks 展示。
- query rewrite 展示。
- keyword rerank 分数展示。
- Web API 测试。
- Web service 测试。
- 中文学习总结文档。
- 手动评估文档。
- 手动评估结果记录。
- 针对事实型问题的 prompt 优化。

对应核心文件：

```text
src/rag_app/web/app.py
src/rag_app/web/services.py
src/rag_app/web/schemas.py
src/rag_app/web/static/index.html
src/rag_app/web/static/styles.css
src/rag_app/web/static/app.js
scripts/serve_web.py
prompts/rag_qa.md
tests/test_web_app.py
tests/test_web_services.py
```

## 3. 当前 Web RAG 架构

Stage 2 使用四层结构：

```text
前端页面
  -> FastAPI 接口层
  -> Service 服务层
  -> RAG Core 核心层
```

### 前端页面

负责用户操作和结果展示：

- 选择文件。
- 上传文件。
- 点击重建知识库。
- 输入问题。
- 展示答案。
- 展示来源。
- 展示教学调试信息。

### FastAPI 接口层

负责接收浏览器请求：

```text
GET  /api/health
POST /api/documents/upload
POST /api/ingest
POST /api/chat
```

接口层不处理 RAG 细节，只负责 HTTP 请求和响应。

### Service 服务层

负责组织业务流程：

- 保存上传文件。
- 检查是否存在可入库文档。
- 调用 ingest 流程。
- 创建 retriever。
- 创建 chat model。
- 调用 answer_question。
- 序列化 retrieved chunks。

### RAG Core 核心层

继续复用 Stage 1 已经完成的模块：

```text
loaders.py
splitters.py
embeddings.py
vectorstore.py
retriever.py
reranker.py
rewriter.py
qa.py
generator.py
```

这一层是真正的 RAG 能力，不因为增加 Web 页面而重写。

## 4. 三个核心接口

### upload

接口：

```text
POST /api/documents/upload
```

作用：

```text
把浏览器上传的文件保存到 data/raw
```

upload 只代表文件落地，不代表知识库更新。

### ingest

接口：

```text
POST /api/ingest
```

作用：

```text
读取 data/raw
-> 切 chunk
-> 调 embedding
-> 写入 Chroma
```

当前采用覆盖式重建：

```text
清空旧 Chroma collection
-> 用当前 data/raw 文档重新入库
```

### chat

接口：

```text
POST /api/chat
```

作用：

```text
接收问题
-> query rewrite
-> 向量检索
-> keyword rerank
-> 组装 prompt
-> 调用大模型
-> 返回答案、来源和检索证据
```

RAG 的 chat 不是直接问大模型，而是先找证据，再生成答案。

## 5. 当前验证结果

### 自动化测试

最新测试结果：

```text
python -m pytest
83 passed
```

测试覆盖：

- 配置读取。
- 文档加载。
- 文档切块。
- embedding。
- Chroma vector store。
- retriever。
- query rewrite。
- keyword rerank。
- prompt 组装。
- QA 链路。
- retrieval evaluation。
- answer evaluation。
- Web service。
- FastAPI Web API。

### 页面真实验证

用户已经在浏览器中完成验证：

```text
上传 AI双证书10周学习方案.docx
重建知识库
提问
查看答案
查看来源
查看 retrieved chunks
```

页面显示：

```text
服务正常
文档数量：1
chunk 数量：30
chunk_size：800
chunk_overlap：100
embedding：real
Chroma：data\chroma
```

### 手动评估

第二次精细检查结果：

```text
PASS：9
PARTIAL：1
FAIL：0
```

结论：

```text
检索链路稳定。
来源显示正常。
retrieved chunks 基本命中正确证据。
没有发现硬性错误。
```

唯一 PARTIAL 主要来自生成阶段的轻微过度发挥，不是检索失败。

## 6. Prompt 优化

手动评估发现：

```text
推荐的职业路线有哪些？
```

系统能正确列出职业路线，但会额外补充“优先选择某路线”的建议。

这类问题属于事实型问题，用户问的是“有哪些”，不是“你建议我选哪个”。

因此对 prompt 增加约束：

```text
Do not add recommendations, next steps, preferences, or career advice unless the user explicitly asks for advice or a recommendation.
For fact-list questions such as "有哪些", answer only the items directly supported by the context.
```

新增测试：

```text
tests/test_generator.py::test_default_prompt_limits_unsolicited_advice_for_fact_questions
```

复测结果：

```text
答案列出 5 条职业路线。
没有再主动补充“优先选择某路线”的建议。
retrieved top chunk 仍然是 chunk=29。
```

## 7. 已知限制

当前 Stage 2 仍有这些限制：

- 只有单页 Web 工作台。
- 没有聊天历史。
- 没有问答记录保存。
- 没有多文档列表管理。
- 没有文档删除功能。
- 没有多知识库。
- 没有用户登录。
- 没有部署到服务器。
- 手动评估结果还没有结构化保存。
- query rewrite 仍然是规则型，覆盖范围很窄。
- keyword rerank 是轻量规则重排，不是语义 reranker 模型。
- 页面调试区可读性还比较基础。

这些限制是正常的。

Stage 2 的目标不是一次性做成完整产品，而是让 Web RAG 主链路跑通，并让你看懂每一步。

## 8. 学到的关键知识

你现在应该已经理解：

- Web RAG 不是换个页面壳子，而是把 RAG 能力通过 API 暴露出来。
- upload 只是保存文件，不等于知识库更新。
- ingest 才是文档变成可检索知识的过程。
- chat 是检索加生成，不是直接问大模型。
- query rewrite 是检索前改问题。
- keyword rerank 是检索后重排 chunks。
- 教学调试区比回答区更适合排查问题。
- 答案错了要先看 retrieved chunks，而不是直接怪大模型。
- 检索没坏时，不要乱改 embedding、top_k 或 rerank。
- 生成过度发挥时，优先改 prompt。

## 9. 下一阶段建议

Stage 2 可以收尾。

下一阶段建议进入 Stage 3。

推荐 Stage 3 方向：

```text
对话历史与问答记录
```

原因：

```text
当前系统已经能问答，但每次问完就消失。
没有问答记录，就很难积累评估样本。
没有历史记录，也很难复盘哪些问题答得好、哪些问题答得差。
```

Stage 3 可以优先做：

- 保存每次问题。
- 保存答案。
- 保存来源。
- 保存 retrieved chunks。
- 保存 score 和 rerank score。
- 在页面展示历史问答。
- 支持把某次问答标记为 PASS / PARTIAL / FAIL。

这会把 Stage 2 的“能问答”，推进到“能积累和复盘问答”。

不要急着做多知识库或复杂 UI。现在最该补的是学习闭环，而不是功能噪音。
