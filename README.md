# RAGScope

RAGScope 是一个面向学习的本地 RAG 项目。它的目标不是把所有逻辑藏进一个黑盒 demo，而是一步一步搭出完整、可观察、可复盘的 RAG 工作流。

核心链路：

```text
源文档 -> 文档加载 -> 文本切块 -> embedding -> Chroma 向量库
-> query rewrite -> 检索 -> keyword rerank -> prompt 组装
-> 大模型生成 -> 来源引用 -> 历史记录 -> 人工评估
```

## 当前阶段

项目目前已经完成到 Stage 3：

- Stage 1：命令行 RAG 基线
- Stage 2：本地 Web 学习工作台
- Stage 3：对话历史与 PASS / PARTIAL / FAIL 人工评估标记

当前项目包含：

- `.env` 配置模板
- Markdown、TXT、PDF、DOCX 文档加载
- 文本切块
- OpenAI-compatible embedding 调用
- Chroma 本地向量库
- query rewrite
- keyword rerank
- prompt 组装
- OpenAI-compatible chat model 调用
- 检索评估
- 答案评估
- FastAPI Web API
- 单页 Web 学习工作台
- 对话历史 JSONL 保存
- 历史记录 API
- PASS / PARTIAL / FAIL 人工标记

## 安装与配置

从模板创建本地 `.env`：

```powershell
copy .env.example .env
```

填写真实 API Key。阿里云百炼 OpenAI-compatible 配置示例：

```env
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=your_api_key_here
CHAT_MODEL=qwen-flash
EMBEDDING_MODEL=text-embedding-v4
CHROMA_DIR=data/chroma
CHUNK_SIZE=800
CHUNK_OVERLAP=100
TOP_K=4
```

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

运行自动化测试：

```powershell
python -m pytest
```

## 命令行流程

检查文档切块：

```powershell
python scripts\inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100
```

重建 Chroma 向量库：

```powershell
python scripts\ingest.py --path data/raw --reset --save-chunks --embedding real
```

评估检索质量：

```powershell
python scripts\evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

评估答案质量：

```powershell
python scripts\evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

单次问答调试：

```powershell
python scripts\chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

重要提醒：`ingest`、`search`、`preview_prompt`、`chat` 必须使用相同 embedding 模式。用 `real` 入库，就要用 `real` 检索和问答。

## Web 工作台

启动本地 Web 应用：

```powershell
python scripts\serve_web.py
```

浏览器打开：

```text
http://127.0.0.1:8000
```

推荐操作流程：

1. 上传 `.docx`、`.pdf`、`.txt` 或 `.md` 文档。
2. 点击“重建知识库”。
3. 输入问题。
4. 查看答案、来源、原始问题、改写后问题、retrieved chunks 和 rerank 分数。
5. 在历史记录区展开问答记录。
6. 标记 PASS / PARTIAL / FAIL。

## Stage 3 历史记录

历史记录默认保存在：

```text
data/examples/chat_history.jsonl
```

每一行是一条问答记录，包含问题、答案、来源、retrieved chunks、score、rerank score 和人工评估标记。

相关 API：

```text
GET /api/history
PATCH /api/history/{record_id}
```

## 当前推荐基准参数

针对当前学习资料，推荐使用：

```text
embedding: real
top_k: 8
rerank: keyword
rewrite: rule
```

这组参数不是宇宙真理，只是当前文档和当前评估集下验证过的稳定基准线。换资料后要重新评估，别偷懒。

## 重要目录

```text
data/raw/          原始文档
data/processed/    可选的切块检查输出
data/chroma/       本地 Chroma 向量库
data/examples/     评估样例和历史记录
docs/learning/     学习文档
docs/superpowers/  设计文档和实现计划
prompts/           prompt 模板
scripts/           命令行入口
src/rag_app/       RAG 核心模块
tests/             自动化测试
```

## 学习文档

Stage 1：

```text
docs/learning/stage-1-runbook.zh.md
docs/learning/stage-1-summary.zh.md
```

Stage 2：

```text
docs/learning/stage-2-web-rag-basics.zh.md
docs/learning/stage-2-manual-evaluation.zh.md
docs/learning/stage-2-completion-summary.zh.md
```

Stage 3：

```text
docs/learning/stage-3-chat-history.zh.md
```
