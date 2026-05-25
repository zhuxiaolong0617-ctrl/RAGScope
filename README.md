# RAG Learning Project

这是一个面向学习的 RAG 项目。目标不是把所有东西藏在一个 Demo 脚本后面，而是一步一步搭出完整的 RAG 工作流。

核心链路：

```text
源文档 -> 文档加载 -> 文本切块 -> embedding -> Chroma 向量库
-> 检索 -> prompt 组装 -> 大模型生成 -> 来源引用 -> 评估
```

Stage 1 是本地命令行 RAG 基线。Stage 2 在这个基础上增加本地 Web 学习工作台。

## 学习文档

Stage 1 操作手册：

```text
docs/learning/stage-1-runbook.md
docs/learning/stage-1-runbook.zh.md
```

Stage 1 总结：

```text
docs/learning/stage-1-summary.md
docs/learning/stage-1-summary.zh.md
```

Stage 2 设计和计划：

```text
docs/superpowers/specs/2026-05-25-stage-2-web-learning-workbench-design.md
docs/superpowers/plans/2026-05-25-stage-2-web-learning-workbench.md
```

## 当前状态

项目目前包含：

- 环境配置模板。
- tested configuration loader。
- RAG 回答 prompt 模板。
- Markdown、TXT、PDF、DOCX 文档加载。
- fixed-size 和 paragraph-aware 切块。
- Chroma 向量存储。
- 本地 ingest 和 retrieval 命令。
- prompt 预览。
- OpenAI-compatible chat model 调用。
- OpenAI-compatible embedding model 调用。
- retrieval evaluation。
- answer evaluation。
- keyword rerank。
- rule-based query rewrite。
- FastAPI Web API。
- 单页 Web 学习工作台。

## 安装和配置

从 `.env.example` 创建本地 `.env`，并填写真实 API Key：

```powershell
copy .env.example .env
```

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

运行测试：

```powershell
python -m pytest
```

## Stage 1: 命令行 RAG

检查文档切块：

```powershell
python scripts\inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100
```

把文档入库到 Chroma：

```powershell
python scripts\ingest.py --path data/raw --reset --save-chunks
```

默认入库使用 `.env` 中配置的真实 embedding API。阿里云百炼使用 OpenAI-compatible endpoint 和 `text-embedding-v4`。

离线学习测试可以使用 deterministic embedding：

```powershell
python scripts\ingest.py --path data/raw --reset --embedding deterministic
```

只检索 chunks，不调用大模型：

```powershell
python scripts\search_chunks.py "What is RAG?" --top-k 4
```

预览完整 prompt：

```powershell
python scripts\preview_prompt.py "What is RAG?" --top-k 4
```

单次问答：

```powershell
python scripts\chat_once.py "What is RAG?" --top-k 4 --debug
```

评估检索质量：

```powershell
python scripts\evaluate_retrieval.py --top-k 4 --embedding real
```

比较多个 `top_k`：

```powershell
python scripts\evaluate_retrieval.py --top-k-values 1,2,4 --embedding real
```

比较 keyword rerank：

```powershell
python scripts\evaluate_retrieval.py --top-k 4 --embedding real --rerank keyword
```

评估最终答案质量：

```powershell
python scripts\evaluate_answers.py --top-k 4 --embedding real
```

当前学习项目推荐基线：

```powershell
python scripts\evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts\evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

推荐单次问题验证：

```powershell
python scripts\chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

重要提醒：ingest、search、prompt preview、chat 必须使用相同的 embedding 模式。如果用 `--embedding real` 入库，也要用 `--embedding real` 检索和问答。换 embedding 模型或模式后，要用 `--reset` 重建 Chroma。

## Stage 2: Web 学习工作台

启动本地 Web 应用：

```powershell
python scripts\serve_web.py
```

打开浏览器：

```text
http://127.0.0.1:8000
```

推荐学习流程：

1. 上传 `.docx`、`.pdf`、`.txt` 或 `.md` 文档。
2. 点击“重建知识库”。
3. 输入问题。
4. 查看答案、来源引用、原始问题、改写后的问题、检索 chunks 和 rerank 分数。

第一版 Web 工作台使用覆盖式重建：每次重建知识库都会清空旧向量集合，再用当前 `data/raw` 文档重新入库。

## 重要目录

```text
data/raw/          原始文档
data/processed/    可选的切块检查输出
data/chroma/       本地 Chroma 向量库
data/examples/     评估样例
docs/learning/     学习文档
docs/superpowers/  设计文档和实现计划
prompts/           prompt 模板
scripts/           命令行入口
src/rag_app/       RAG 核心模块
tests/             自动化测试
```
