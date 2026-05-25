# Stage 2 Web RAG 学习总结

日期：2026-05-25

## 1. Stage 2 做了什么

Stage 2 在 Stage 1 命令行 RAG 的基础上，加了一个本地 Web 学习工作台。

现在你可以在浏览器里完成完整流程：

```text
上传文档 -> 重建知识库 -> 提问 -> 查看答案 -> 查看检索证据
```

这说明项目已经不只是命令行 Demo，而是具备了一个最小可用的 Web RAG 应用形态。

但要注意：Stage 2 仍然是学习型工作台，不是生产级产品。它现在重点解决的是“看懂 RAG 流程”，不是登录、多知识库、权限、部署、聊天历史这些产品功能。

## 2. Web RAG 的四层结构

Stage 2 使用四层结构：

```text
前端页面
  -> FastAPI 接口层
  -> Service 服务层
  -> RAG Core 核心层
```

### 前端页面

位置：

```text
src/rag_app/web/static/
```

主要文件：

```text
index.html
styles.css
app.js
```

前端页面负责：

- 选择并上传文档。
- 点击重建知识库。
- 输入问题。
- 展示答案。
- 展示来源和 retrieved chunks。

前端不负责：

- 解析文档。
- 切 chunk。
- 调用 embedding。
- 操作 Chroma。
- 调用大模型。

说人话：前端是操作台，不是 RAG 发动机。

### FastAPI 接口层

位置：

```text
src/rag_app/web/app.py
```

接口层负责把浏览器请求变成 Python 调用。

当前核心接口：

```text
GET  /api/health
POST /api/documents/upload
POST /api/ingest
POST /api/chat
```

接口层不应该塞太多业务逻辑。它主要负责：

- 接收请求。
- 调用 service。
- 返回 JSON。
- 把常见错误变成清楚的 HTTP 响应。

### Service 服务层

位置：

```text
src/rag_app/web/services.py
```

Service 层负责组织业务流程：

- 保存上传文件。
- 检查有没有可入库文档。
- 调用 ingest 流程。
- 创建 retriever。
- 创建 chat model。
- 调用 answer_question。
- 把 retrieved chunks 转成页面可展示的数据。

Service 层是调度员。它不发明 RAG 算法，但它知道什么时候调用哪个模块。

### RAG Core 核心层

位置：

```text
src/rag_app/
```

核心模块包括：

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

这一层是真正的 RAG 发动机，负责：

- 读取文档。
- 切分 chunks。
- 生成 embeddings。
- 写入 Chroma。
- 检索 chunks。
- query rewrite。
- keyword rerank。
- 组装 prompt。
- 调用大模型。
- 返回答案和来源。

## 3. upload / ingest / chat 的区别

Stage 2 最核心的三个动作是：

```text
upload -> ingest -> chat
```

不要把它们混在一起。混在一起，你以后排错会像在黑屋里找黑猫，还不一定有猫。

### upload：上传文档

接口：

```text
POST /api/documents/upload
```

作用：

```text
把浏览器里的文件保存到后端 data/raw 目录
```

upload 只表示文件落地。

它不做：

- 文档解析。
- 切 chunk。
- embedding。
- 写 Chroma。
- 问答。

一句话：

```text
upload = 文件进入项目目录
```

### ingest：重建知识库

接口：

```text
POST /api/ingest
```

作用：

```text
把 data/raw 里的文档变成 Chroma 中可检索的知识
```

它内部做：

```text
读取文档 -> 切 chunks -> embedding -> 写入 Chroma
```

当前 Stage 2 使用覆盖式重建：

```text
清空旧向量库 -> 用当前 data/raw 文档重新入库
```

一句话：

```text
ingest = 文件变成可检索知识
```

### chat：提问并生成答案

接口：

```text
POST /api/chat
```

作用：

```text
基于知识库检索证据，并让大模型根据证据回答
```

它内部做：

```text
用户问题
-> query rewrite
-> 向量检索
-> keyword rerank
-> prompt 组装
-> 大模型生成
-> 返回答案、来源、检索证据
```

一句话：

```text
chat = 先找证据，再基于证据回答
```

## 4. query rewrite 是什么

query rewrite 的意思是：问题改写。

它发生在检索之前。

作用是把用户原始问题改得更适合检索。

例如用户问：

```text
周五要交什么？
```

这个问题对人来说可能能懂，但对检索系统来说太模糊。

改写后可能变成：

```text
第2周 数据质量评估 周五 输出 指标解释卡片
```

这样检索系统更容易命中正确 chunk。

在当前项目里，query rewrite 是规则型的，不是大模型自动改写。它的特点是：

- 简单。
- 可控。
- 容易测试。
- 只针对明确观察到的问题模式。

一句话：

```text
query rewrite = 检索前改搜索词
```

## 5. keyword rerank 是什么

keyword rerank 的意思是：关键词重排。

它发生在向量检索之后。

向量检索会先找回一批候选 chunks，但候选排序不一定最适合最终回答。

keyword rerank 会再看这些 chunks 里是否包含更关键的词，例如：

```text
第8周
主作品集
智能客服知识库助手
```

匹配越好，排序越靠前。

页面里你看到的：

```text
score=0.2820
rerank=0.5833
chunk=14
```

可以这样理解：

- `score`：向量检索阶段的分数。
- `rerank`：关键词重排后的分数。
- `chunk=14`：命中的文本块编号。

一句话：

```text
keyword rerank = 检索后重排结果
```

## 6. query rewrite 和 keyword rerank 的区别

两者都是为了提升检索质量，但位置不同：

```text
query rewrite：检索前处理问题
keyword rerank：检索后处理结果
```

更直白：

```text
query rewrite = 改搜索词
keyword rerank = 重排搜索结果
```

当前 RAG 链路不是裸检索，而是：

```text
问题
-> query rewrite
-> 向量检索
-> keyword rerank
-> 生成答案
```

这就是当前项目比最基础 RAG Demo 更进一步的地方。

## 7. 教学调试区怎么看

Stage 2 页面最有学习价值的地方，不是回答区，而是教学调试区。

教学调试区展示：

- 原始问题。
- 改写后的问题。
- retrieved chunks。
- score。
- rerank score。
- source。
- chunk index。

你应该这样看：

### 先看答案

确认回答是否像人话，是否回答了问题。

### 再看来源

确认答案有没有来源，而不是模型自己编。

### 再看 retrieved chunks

确认系统到底找到了哪些证据。

如果答案错了，不要第一反应怪大模型。先看 retrieved chunks。

很多 RAG 错误不是生成错，而是检索一开始就找错了。

## 8. 常见误区

### 误区一：上传成功等于知识库更新

错误。

upload 只是保存文件。

必须 ingest 后，文档才会进入 Chroma。

### 误区二：chat 就是直接问大模型

错误。

RAG 的 chat 是：

```text
先检索证据，再让大模型基于证据回答
```

如果没有检索证据，那就是普通聊天，不是 RAG。

### 误区三：页面能出答案就说明系统可靠

错误。

RAG 要看证据。

一个没有来源和 retrieved chunks 的答案，看起来再顺，也可能是在胡说。

### 误区四：top_k 越大越好

错误。

top_k 太小可能漏证据，top_k 太大可能引入噪声。

当前项目针对当前文档验证过的稳定基线是：

```text
top_k=8
embedding=real
rerank=keyword
rewrite=rule
```

### 误区五：rerank 能救回所有检索问题

错误。

rerank 只能重排已经被召回的 chunks。

如果正确证据一开始就没有被检索出来，rerank 没法凭空变出来。

## 9. 当前验证结果

Stage 2 已经完成真实验证。

验证问题：

```text
第8周的主作品集项目是什么？
```

验证结果：

```text
文档数量：1
chunk 数量：30
chunk_size：800
chunk_overlap：100
embedding：real
答案命中：智能客服知识库助手
retrieved top chunk：chunk_index=14
rerank score：0.5833
```

自动化测试：

```text
82 passed
```

这说明 Stage 2 的 Web RAG 主流程已经跑通。

## 10. 下一阶段建议

下一步不要急着做复杂产品功能。

建议先做这三件事：

1. 手动多问 5 到 10 个问题，观察 retrieved chunks 是否稳定。
2. 总结哪些问题检索得好，哪些问题检索得差。
3. 再决定 Stage 3 做什么。

可能的 Stage 3 方向：

- 多文档管理。
- 聊天历史。
- 更清楚的 chunk 展示。
- 检索失败案例记录。
- 更系统的评估集扩展。
- 更强的 reranker。

但现在最重要的是先把 Stage 2 吃透。

不要急着把功能堆高。地基没看懂，楼越高越吓人。
