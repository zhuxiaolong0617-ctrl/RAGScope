# Stage 2 Web RAG 手动评估

日期：2026-05-25

## 1. 目的

这份文档用于手动验证 Stage 2 Web RAG 工作台。

不要只问一个问题就说系统稳定。一个问题能答对，只能证明这一个问题能答对。RAG 系统要看多类问题下是否都能找到正确证据。

手动评估重点看三件事：

```text
答案是否正确
来源是否正确
retrieved chunks 是否命中正确证据
```

如果答案错了，先看教学调试区，不要第一反应怪大模型。

## 2. 测试前准备

启动 Web 应用：

```powershell
cd D:\Backup\Documents\RAG
python scripts\serve_web.py
```

打开浏览器：

```text
http://127.0.0.1:8000
```

操作流程：

1. 上传 `AI双证书10周学习方案.docx`。
2. 点击“重建知识库”。
3. 确认页面显示类似：

```text
文档数量：1
chunk 数量：30
chunk_size：800
chunk_overlap：100
embedding：real
```

4. 按下面的问题逐个提问。

## 3. 评估参数

建议保持当前 Stage 2 基线：

```text
top_k=8
embedding=real
rerank=keyword
rewrite=rule
```

页面里只需要确认 `top_k` 输入框是：

```text
8
```

## 4. PASS / FAIL 判断标准

### PASS

满足以下条件：

- 答案包含关键事实。
- 来源指向当前 DOCX 文档。
- retrieved chunks 中能看到对应证据。
- 答案没有明显编造。

### PARTIAL

满足部分条件：

- 答案方向对，但漏掉关键细节。
- 来源对，但 retrieved chunks 排名不够靠前。
- retrieved chunks 有证据，但回答组织得不够完整。

### FAIL

出现以下情况：

- 答案事实错误。
- retrieved chunks 没有找到正确证据。
- 来源不对。
- 模型编造文档里没有的结论。

## 5. 手动评估问题清单

填写建议：

```text
结果：PASS / PARTIAL / FAIL
命中 chunk：从教学调试区记录 chunk 编号
观察：写一句你看到的问题或结论
```

### 问题 1：整体投入时间

问题：

```text
这个学习方案每天建议投入多长时间？
```

期望要点：

```text
每天可投入学习时间
4-5小时
```

重点观察：

```text
是否命中 chunk 0
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 2：整体推进结构

问题：

```text
整个学习方案采用什么推进结构？
```

期望要点：

```text
7天入门
10周系统推进
```

重点观察：

```text
是否命中 chunk 1
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 3：每日学习模板

问题：

```text
每日固定学习模板包含哪些时间安排？
```

期望要点：

```text
0.5小时
1小时
2小时
复盘
理论学习
实操训练
```

重点观察：

```text
是否命中 chunk 6
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 4：第2周周五产出

问题：

```text
第2周周五要产出什么？
```

期望要点：

```text
第2周
周五
指标解释卡片
```

重点观察：

```text
是否触发 rule-based query rewrite
是否命中第2周相关 chunk
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 5：RAG入门安排

问题：

```text
RAG入门安排在第几周？
```

期望要点：

```text
第5周
RAG入门
```

重点观察：

```text
是否命中 chunk 11
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 6：第6周模拟考试

问题：

```text
第6周双证书模拟考试安排在什么时候？
```

期望要点：

```text
第6周
周六
双证书模拟考试
```

重点观察：

```text
是否命中 chunk 12
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 7：第7周方向选择

问题：

```text
第7周用什么方式选择主方向？
```

期望要点：

```text
方向评分表
职业定位V1
```

重点观察：

```text
是否命中 chunk 13
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 8：第8周主作品集项目

问题：

```text
第8周的主作品集项目是什么？
```

期望要点：

```text
智能客服知识库助手
```

重点观察：

```text
是否命中 chunk 14
rerank 分数是否把正确 chunk 排到前列
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 9：第9周模拟考试目标

问题：

```text
第9周完整模拟考试的目标是什么？
```

期望要点：

```text
完整模拟考试
80分以上
```

重点观察：

```text
是否命中 chunk 15 或 chunk 27
```

记录：

```text
结果：
命中 chunk：
观察：
```

### 问题 10：推荐职业路线

问题：

```text
推荐的职业路线有哪些？
```

期望要点：

```text
AIGC应用工程师
AI训练师
AI产品运营
企业AI应用助理
AI办公提效顾问
```

重点观察：

```text
是否命中 chunk 29
答案是否避免说“纯算法岗最适合”
```

记录：

```text
结果：
命中 chunk：
观察：
```

## 6. 评估汇总表

完成 10 个问题后填写：

```text
PASS 数量：
PARTIAL 数量：
FAIL 数量：

最稳定的问题类型：

最容易出错的问题类型：

retrieved chunks 常见问题：

答案生成常见问题：

下一步最应该优化：
```

## 7. 出错时怎么判断问题来源

如果答案错了，按这个顺序排查：

```text
1. retrieved chunks 里有没有正确证据？
2. 正确证据排在第几名？
3. rerank 有没有把正确 chunk 往前排？
4. chunk 内容是否被切断？
5. prompt 是否把证据交给了大模型？
6. 大模型是否基于证据回答？
```

判断方式：

```text
retrieved chunks 没有正确证据
-> 更可能是检索、query rewrite、embedding、top_k 或 chunking 问题

retrieved chunks 有正确证据，但答案错
-> 更可能是 prompt 或大模型生成问题
```

## 8. 下一步

你完成这 10 个问题后，把结果告诉我。

不要只说“都挺好”。要按下面格式汇报：

```text
10题结果：
PASS：
PARTIAL：
FAIL：

最明显的问题：
我觉得下一步应该优化：
```

这样我们才能决定 Stage 3 是继续加功能，还是先优化检索和评估。
