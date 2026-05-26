# UI Page Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the current RAGScope Web page into a compact two-column learning workbench with bounded reading windows for answers, evidence, and history.

**Architecture:** Keep the existing FastAPI API and plain HTML/CSS/JavaScript frontend. Reorganize only the static UI layer: HTML defines the workbench structure, CSS controls two-column layout and scroll windows, JavaScript keeps the same API calls while rendering clearer Chinese labels and evaluation states.

**Tech Stack:** FastAPI static files, vanilla HTML, vanilla CSS, vanilla JavaScript, pytest.

---

## Scope And Safety Notes

Current dirty files that must not be overwritten:

- `README.md`
- `tests/test_web_app.py`
- `tests/test_web_services.py`

This plan avoids those files. It adds one new static UI test file and modifies only the frontend static files:

- Create: `tests/test_web_static_ui.py`
- Modify: `src/rag_app/web/static/index.html`
- Modify: `src/rag_app/web/static/styles.css`
- Modify: `src/rag_app/web/static/app.js`

Why add a new test file:

The current UI has no automated frontend build. A small pytest file can still protect the important static structure and Chinese labels. This is not fancy frontend testing. It is a cheap guardrail, and cheap guardrails beat expensive surprises.

## File Structure

### `tests/test_web_static_ui.py`

Responsibility:

- Read static frontend files as UTF-8 text.
- Assert that the new two-column workbench structure exists.
- Assert that bounded scroll containers exist in CSS.
- Assert that JavaScript uses Chinese `清空标记` and evaluation classes.

### `src/rag_app/web/static/index.html`

Responsibility:

- Define page structure.
- Split the main task area into left control rail and right result rail.
- Keep IDs used by `app.js`.
- Add semantic containers for bounded answer, evidence, and history windows.

### `src/rag_app/web/static/styles.css`

Responsibility:

- Define the visual system.
- Create the two-column layout.
- Limit the height of answer, evidence, chunk, and history reading areas.
- Add responsive single-column behavior on small screens.
- Style PASS / PARTIAL / FAIL / unmarked states.

### `src/rag_app/web/static/app.js`

Responsibility:

- Keep current API requests unchanged.
- Render empty source state.
- Render retrieved chunks into compact evidence cards.
- Render history evaluation pills with state classes.
- Change `Clear` to `清空标记`.
- Add status classes without changing backend behavior.

---

### Task 1: Add Static UI Guard Tests

**Files:**

- Create: `tests/test_web_static_ui.py`
- Do not modify: `tests/test_web_app.py`
- Do not modify: `tests/test_web_services.py`

- [ ] **Step 1: Write the failing static UI tests**

Create `tests/test_web_static_ui.py` with this content:

```python
from pathlib import Path


STATIC_DIR = Path("src/rag_app/web/static")


def read_static_file(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


def test_index_uses_two_column_learning_workbench():
    html = read_static_file("index.html")

    assert 'class="top-bar"' in html
    assert 'class="taskbench"' in html
    assert 'class="control-rail"' in html
    assert 'class="result-rail"' in html
    assert "操作控制台" in html
    assert "答案与证据" in html
    assert "历史复盘" in html


def test_css_bounds_long_reading_regions():
    css = read_static_file("styles.css")

    assert ".taskbench" in css
    assert ".answer-box" in css
    assert ".evidence-window" in css
    assert ".history-list" in css
    assert "overflow-y: auto" in css
    assert "max-height" in css


def test_javascript_renders_chinese_evaluation_actions():
    js = read_static_file("app.js")

    assert "清空标记" in js
    assert "evaluation-pass" in js
    assert "evaluation-partial" in js
    assert "evaluation-fail" in js
    assert "暂无来源。" in js
```

为什么做：

先写测试，把 UI 优化的关键结构钉住。否则页面改着改着又变回“功能平铺大卖场”，看着热闹，实际难用。

解决什么问题：

防止实现时漏掉双栏结构、滚动窗口、中文标记文案。

你能学到什么：

即使没有 React 测试框架，普通 pytest 也能给静态页面做基础保护。

- [ ] **Step 2: Run the new test and verify it fails**

Run:

```powershell
python -m pytest tests/test_web_static_ui.py -q
```

Expected:

```text
FAILED tests/test_web_static_ui.py::test_index_uses_two_column_learning_workbench
FAILED tests/test_web_static_ui.py::test_css_bounds_long_reading_regions
FAILED tests/test_web_static_ui.py::test_javascript_renders_chinese_evaluation_actions
```

The exact assertion line may differ. The important point is that the tests fail because the current UI has not been reorganized yet.

- [ ] **Step 3: Commit the failing tests**

Run:

```powershell
git add tests/test_web_static_ui.py
git commit -m "test: add static UI workbench guards"
```

Expected:

```text
1 file changed
```

---

### Task 2: Rework The HTML Into A Two-Column Workbench

**Files:**

- Modify: `src/rag_app/web/static/index.html`
- Test: `tests/test_web_static_ui.py`

- [ ] **Step 1: Replace the body structure in `index.html`**

Keep the existing `head` unchanged. Replace the current `<body>...</body>` with:

```html
  <body>
    <main class="app-shell">
      <header class="top-bar">
        <div class="brand-block">
          <h1>RAGScope 学习工作台</h1>
          <p>本地 RAG 问答、证据查看与人工评估。</p>
        </div>
        <div class="top-meta">
          <span id="healthStatus" class="status-pill">检查服务中</span>
          <span class="status-pill muted-pill">embedding real</span>
          <span class="status-pill muted-pill">top_k 8</span>
          <span class="status-pill muted-pill">rerank keyword</span>
          <span class="status-pill muted-pill">rewrite rule</span>
        </div>
      </header>

      <section class="taskbench" aria-label="RAGScope 双栏任务台">
        <aside class="control-rail">
          <section class="panel compact-panel">
            <div class="section-kicker">步骤 1</div>
            <h2>文档与知识库</h2>
            <p>上传 docx、pdf、txt 或 md 文件。重建知识库会覆盖旧向量库。</p>
            <div class="upload-stack">
              <input id="fileInput" type="file" accept=".docx,.pdf,.txt,.md" />
              <div class="button-row">
                <button id="uploadButton" type="button">上传文档</button>
                <button id="ingestButton" type="button" class="secondary-button">重建知识库</button>
              </div>
            </div>
          </section>

          <section class="panel compact-panel">
            <div class="section-kicker">步骤 2</div>
            <h2>提问设置</h2>
            <label for="questionInput">问题</label>
            <textarea id="questionInput" rows="6">第8周的主作品集项目是什么？</textarea>
            <div class="question-controls">
              <label for="topKInput">top_k</label>
              <input id="topKInput" type="number" min="1" max="20" value="8" />
              <button id="askButton" type="button">发送问题</button>
            </div>
          </section>

          <section class="panel compact-panel status-panel">
            <div class="section-kicker">状态</div>
            <h2>当前状态</h2>
            <pre id="documentStatus" class="status-box">等待上传文档。</pre>
          </section>
        </aside>

        <section class="result-rail">
          <section class="panel answer-panel">
            <div class="section-heading">
              <div>
                <div class="section-kicker">结果</div>
                <h2>答案与证据</h2>
              </div>
            </div>
            <div id="answerBox" class="answer-box">等待提问。</div>

            <div class="source-block">
              <h3>来源引用</h3>
              <ul id="sourcesList" class="sources-list">
                <li class="empty-state">暂无来源。</li>
              </ul>
            </div>
          </section>

          <section class="panel evidence-panel">
            <div class="section-kicker">证据链</div>
            <h2>检索过程</h2>
            <div class="query-grid">
              <div>
                <h3>原始问题</h3>
                <pre id="originalQuery">等待提问。</pre>
              </div>
              <div>
                <h3>改写后的问题</h3>
                <pre id="rewrittenQuery">等待提问。</pre>
              </div>
            </div>
            <div id="retrievedChunks" class="chunk-list evidence-window"></div>
          </section>
        </section>
      </section>

      <section class="panel history-panel">
        <div class="section-heading">
          <div>
            <div class="section-kicker">复盘</div>
            <h2>历史复盘</h2>
          </div>
          <button id="refreshHistoryButton" type="button" class="secondary-button">刷新历史</button>
        </div>
        <div id="historyList" class="history-list">还没有历史记录。</div>
      </section>
    </main>
    <script src="/static/app.js"></script>
  </body>
```

为什么做：

HTML 先把页面骨架摆对。CSS 再漂亮，也救不了结构乱的页面。

解决什么问题：

把当前“文档区、提问区、回答区、调试区、历史区”的纵向平铺，重组成“左侧操作、右侧观察、底部复盘”。

你能学到什么：

HTML 不是纯容器。它决定页面的信息架构，是 UI 的地基。

- [ ] **Step 2: Run the static UI test**

Run:

```powershell
python -m pytest tests/test_web_static_ui.py -q
```

Expected:

```text
FAILED tests/test_web_static_ui.py::test_css_bounds_long_reading_regions
FAILED tests/test_web_static_ui.py::test_javascript_renders_chinese_evaluation_actions
```

The HTML structure test should now pass.

- [ ] **Step 3: Commit the HTML structure**

Run:

```powershell
git add src/rag_app/web/static/index.html
git commit -m "feat: reorganize UI into workbench layout"
```

Expected:

```text
1 file changed
```

---

### Task 3: Rewrite CSS For The Compact Workbench

**Files:**

- Modify: `src/rag_app/web/static/styles.css`
- Test: `tests/test_web_static_ui.py`

- [ ] **Step 1: Replace `styles.css` with the workbench stylesheet**

Replace the full file with:

```css
:root {
  --bg: #f4f6f8;
  --panel: #ffffff;
  --panel-soft: #f8fafc;
  --text: #16202c;
  --muted: #5f6b7a;
  --line: #d8dee8;
  --line-strong: #c3ccd9;
  --accent: #2457c5;
  --accent-dark: #183f91;
  --success: #147a3d;
  --success-bg: #e8f5ee;
  --warning: #9a5b00;
  --warning-bg: #fff3d6;
  --danger: #b42318;
  --danger-bg: #fde8e7;
  --neutral-bg: #eef2f6;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
}

button,
input,
textarea {
  font: inherit;
}

button {
  border: 0;
  border-radius: 6px;
  background: var(--accent);
  color: #ffffff;
  cursor: pointer;
  padding: 10px 14px;
  min-height: 40px;
}

button:hover {
  background: var(--accent-dark);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

input,
textarea {
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 10px;
  background: #ffffff;
  color: var(--text);
}

label {
  display: block;
  color: var(--muted);
  font-size: 13px;
  margin: 12px 0 6px;
}

pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.app-shell {
  width: min(1320px, calc(100% - 32px));
  margin: 0 auto;
  padding: 18px 0 28px;
}

.top-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}

.brand-block h1 {
  margin: 0 0 4px;
  font-size: 24px;
}

.brand-block p,
.panel p {
  color: var(--muted);
  margin: 0;
}

.top-meta {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.status-pill {
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #ffffff;
  color: var(--muted);
  padding: 7px 10px;
  font-size: 13px;
  white-space: nowrap;
}

.muted-pill {
  background: var(--neutral-bg);
}

.taskbench {
  display: grid;
  grid-template-columns: minmax(300px, 0.78fr) minmax(0, 1.22fr);
  gap: 14px;
  align-items: start;
}

.control-rail,
.result-rail {
  display: grid;
  gap: 14px;
}

.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 16px;
}

.compact-panel {
  padding: 14px;
}

.panel h2 {
  margin: 0 0 8px;
  font-size: 18px;
}

.panel h3 {
  margin: 14px 0 8px;
  font-size: 14px;
}

.section-kicker {
  color: var(--accent);
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 4px;
}

.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.upload-stack {
  display: grid;
  gap: 10px;
  margin-top: 12px;
}

.button-row,
.question-controls,
.evaluation-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.question-controls label {
  margin: 0;
}

.question-controls input {
  width: 88px;
}

.secondary-button {
  background: #eef2f8;
  color: var(--text);
  border: 1px solid var(--line);
}

.secondary-button:hover {
  background: #dfe6f1;
}

.status-box,
.answer-box,
.query-grid pre,
.chunk-card,
.history-item {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--panel-soft);
}

.status-box {
  max-height: 180px;
  overflow-y: auto;
  padding: 12px;
}

.answer-box {
  min-height: 150px;
  max-height: 260px;
  overflow-y: auto;
  padding: 14px;
  line-height: 1.7;
}

.source-block {
  margin-top: 12px;
}

.sources-list {
  margin: 0;
  padding-left: 20px;
  color: var(--text);
}

.empty-state {
  color: var(--muted);
}

.query-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.query-grid pre {
  min-height: 74px;
  max-height: 128px;
  overflow-y: auto;
  padding: 10px;
}

.evidence-window {
  max-height: 340px;
  overflow-y: auto;
  padding-right: 4px;
}

.chunk-card {
  margin-top: 10px;
  padding: 12px;
}

.chunk-card pre {
  max-height: 180px;
  overflow-y: auto;
  line-height: 1.6;
}

.chunk-meta {
  color: var(--muted);
  font-size: 13px;
  margin-bottom: 8px;
}

.history-panel {
  margin-top: 14px;
}

.history-list {
  display: grid;
  gap: 10px;
  max-height: 420px;
  overflow-y: auto;
  padding-right: 4px;
}

.history-item {
  padding: 12px;
}

.history-summary {
  display: grid;
  grid-template-columns: 172px 1fr auto;
  gap: 12px;
  align-items: center;
  cursor: pointer;
}

.history-question {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.evaluation-pill {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 4px 8px;
  color: var(--muted);
  background: #ffffff;
  text-align: center;
  min-width: 72px;
}

.evaluation-pass {
  color: var(--success);
  background: var(--success-bg);
  border-color: #9fd3b5;
}

.evaluation-partial {
  color: var(--warning);
  background: var(--warning-bg);
  border-color: #e7c56f;
}

.evaluation-fail {
  color: var(--danger);
  background: var(--danger-bg);
  border-color: #efaaa4;
}

.history-detail {
  display: none;
  margin-top: 12px;
  border-top: 1px solid var(--line);
  padding-top: 12px;
}

.history-item.open .history-detail {
  display: block;
}

.history-detail pre {
  max-height: 180px;
  overflow-y: auto;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #ffffff;
  padding: 10px;
}

.error {
  color: var(--danger);
}

@media (max-width: 920px) {
  .top-bar,
  .taskbench,
  .query-grid,
  .history-summary {
    grid-template-columns: 1fr;
    display: grid;
  }

  .top-meta {
    justify-content: flex-start;
  }
}
```

为什么做：

CSS 负责把设计文档里的“不要过长”落实成真正的高度边界。

解决什么问题：

答案、证据链、历史记录不会无限撑高页面。

你能学到什么：

`max-height` 和 `overflow-y: auto` 是调试型页面的基本功。信息可以很多，但不能把主流程挤没。

- [ ] **Step 2: Run the static UI test**

Run:

```powershell
python -m pytest tests/test_web_static_ui.py -q
```

Expected:

```text
FAILED tests/test_web_static_ui.py::test_javascript_renders_chinese_evaluation_actions
```

The HTML and CSS tests should now pass.

- [ ] **Step 3: Commit the CSS workbench styling**

Run:

```powershell
git add src/rag_app/web/static/styles.css
git commit -m "feat: style compact UI workbench"
```

Expected:

```text
1 file changed
```

---

### Task 4: Update JavaScript Rendering Labels And Evaluation States

**Files:**

- Modify: `src/rag_app/web/static/app.js`
- Test: `tests/test_web_static_ui.py`

- [ ] **Step 1: Add small rendering helpers after `renderAnswer`**

Insert these helper functions after the existing `renderAnswer` function:

```javascript
function renderSources(sources) {
  sourcesList.innerHTML = "";
  if (!sources.length) {
    const item = document.createElement("li");
    item.className = "empty-state";
    item.textContent = "暂无来源。";
    sourcesList.appendChild(item);
    return;
  }

  for (const source of sources) {
    const item = document.createElement("li");
    item.textContent = `${source.source || "unknown"} page=${source.page ?? "None"}`;
    sourcesList.appendChild(item);
  }
}

function evaluationClass(evaluation) {
  if (evaluation === "PASS") return "evaluation-pass";
  if (evaluation === "PARTIAL") return "evaluation-partial";
  if (evaluation === "FAIL") return "evaluation-fail";
  return "";
}
```

- [ ] **Step 2: Replace source rendering inside `renderAnswer`**

Replace this block:

```javascript
  sourcesList.innerHTML = "";
  for (const source of data.sources) {
    const item = document.createElement("li");
    item.textContent = `${source.source || "unknown"} page=${source.page ?? "None"}`;
    sourcesList.appendChild(item);
  }
```

with:

```javascript
  renderSources(data.sources);
```

为什么做：

来源为空时要显示“暂无来源”，不是留一个空列表让用户猜。

解决什么问题：

空状态清楚，页面不装哑巴。

你能学到什么：

空状态也是 UI 状态。没数据时告诉用户“没有”，比什么都不显示强。

- [ ] **Step 3: Replace the history item template in `renderHistory`**

Inside `renderHistory(records)`, before `item.innerHTML =`, add:

```javascript
    const evaluationLabel = record.evaluation || "未标记";
    const evaluationStateClass = evaluationClass(record.evaluation);
```

Then replace the current `item.innerHTML =` template with:

```javascript
    item.innerHTML = `
      <div class="history-summary">
        <span>${escapeHtml(record.created_at)}</span>
        <span class="history-question">${escapeHtml(record.question)}</span>
        <span class="evaluation-pill ${evaluationStateClass}">${escapeHtml(evaluationLabel)}</span>
      </div>
      <div class="history-detail">
        <div class="evaluation-actions">
          <button data-evaluation="PASS">PASS</button>
          <button data-evaluation="PARTIAL">PARTIAL</button>
          <button data-evaluation="FAIL">FAIL</button>
          <button data-evaluation="" class="secondary-button">清空标记</button>
        </div>
        <h3>答案</h3>
        <pre>${escapeHtml(record.answer)}</pre>
        <h3>来源</h3>
        <ul>${record.sources.map(renderHistorySource).join("")}</ul>
        <h3>原始问题</h3>
        <pre>${escapeHtml(record.original_query)}</pre>
        <h3>改写后的问题</h3>
        <pre>${escapeHtml(record.rewritten_query)}</pre>
        <h3>Retrieved chunks</h3>
        <div>${record.retrieved.map(renderHistoryChunk).join("")}</div>
      </div>
    `;
```

为什么做：

当前 evaluation 需要颜色状态，`Clear` 要改成中文。

解决什么问题：

让 PASS / PARTIAL / FAIL 一眼可见，避免中英文混杂。

你能学到什么：

CSS class 和数据状态要对应。界面不是只显示文字，还要通过视觉编码帮用户扫读。

- [ ] **Step 4: Run the static UI test**

Run:

```powershell
python -m pytest tests/test_web_static_ui.py -q
```

Expected:

```text
3 passed
```

- [ ] **Step 5: Commit JavaScript rendering changes**

Run:

```powershell
git add src/rag_app/web/static/app.js
git commit -m "feat: improve UI rendering states"
```

Expected:

```text
1 file changed
```

---

### Task 5: Run Full Automated Verification

**Files:**

- No file changes expected.

- [ ] **Step 1: Run the whole test suite**

Run:

```powershell
python -m pytest
```

Expected:

```text
105 passed
```

If the count differs because other tests were added in parallel, the important expectation is that all tests pass.

Why 105:

The project previously had 102 passing tests. Task 1 adds 3 static UI tests.

- [ ] **Step 2: Check git status**

Run:

```powershell
git status --short --branch
```

Expected:

```text
## codex/stage-1-cli-rag
 M README.md
 M tests/test_web_app.py
 M tests/test_web_services.py
```

The exact branch line may include the current branch. The important point is that the only remaining dirty files are the three pre-existing user changes.

---

### Task 6: Manual Browser Verification

**Files:**

- No file changes expected unless a visual issue is found.

- [ ] **Step 1: Start the local Web app**

Run:

```powershell
python scripts\serve_web.py
```

Expected:

```text
Uvicorn running on http://127.0.0.1:8000
```

- [ ] **Step 2: Open the app**

Open:

```text
http://127.0.0.1:8000
```

- [ ] **Step 3: Verify layout**

Expected:

- Top status bar is compact.
- Main workbench has left control rail and right result rail.
- Answer and evidence areas are visible without scrolling far.
- History section is below the main workbench.
- Evidence and history areas use internal scrolling when content is long.

- [ ] **Step 4: Verify normal RAG flow**

Use the existing local documents and ask:

```text
第8周的主作品集项目是什么？
```

Expected:

- Answer appears in the right answer area.
- Sources appear near the answer.
- Original query and rewritten query appear in the evidence section.
- Retrieved chunks appear in the evidence scroll window.
- A new history record appears in the history review section.

- [ ] **Step 5: Verify evaluation flow**

Click:

```text
PASS
```

Expected:

- The evaluation pill changes to PASS.
- PASS uses the green state.
- Refreshing the page keeps the PASS mark.

- [ ] **Step 6: Commit any visual fix if needed**

If a small visual fix is required, commit only the relevant static file:

```powershell
git add src/rag_app/web/static/index.html src/rag_app/web/static/styles.css src/rag_app/web/static/app.js
git commit -m "fix: polish workbench UI layout"
```

If no fix is required, do not create an empty commit.

---

### Task 7: Final Review

**Files:**

- No file changes expected.

- [ ] **Step 1: Review final diff against the UI design**

Run:

```powershell
git log --oneline -5
git status --short --branch
```

Expected:

- Recent commits include the static UI test and frontend UI changes.
- The three pre-existing dirty files remain unstaged and unchanged by this work.

- [ ] **Step 2: Explain final result in Chinese**

Final user-facing summary should include:

- Changed files.
- What the new layout does.
- Verification commands and results.
- Manual browser verification result.
- Reminder that `README.md`, `tests/test_web_app.py`, and `tests/test_web_services.py` were not touched by this UI work.

Use short Chinese explanations:

```text
为什么做：
解决什么问题：
你能学到什么：
```

Do not bury the user in raw diffs. They asked for teaching, not a filing cabinet.

---

## Plan Self-Review

Spec coverage:

- Two-column workbench: Task 2 and Task 3.
- Bounded reading windows: Task 3.
- Chinese labels and `清空标记`: Task 4.
- PASS / PARTIAL / FAIL visual states: Task 3 and Task 4.
- Do not touch dirty README and existing tests: Scope notes, Task 1, Task 5, Task 7.
- No backend/API changes: All implementation tasks are static UI files plus one new static test.

Incomplete-marker scan:

- No incomplete markers or vague implementation notes are present.

Type and name consistency:

- HTML IDs still match existing JavaScript selectors: `healthStatus`, `fileInput`, `uploadButton`, `ingestButton`, `documentStatus`, `questionInput`, `topKInput`, `askButton`, `answerBox`, `sourcesList`, `originalQuery`, `rewrittenQuery`, `retrievedChunks`, `refreshHistoryButton`, `historyList`.
- CSS class names used by tests and JavaScript are defined: `taskbench`, `control-rail`, `result-rail`, `evidence-window`, `evaluation-pass`, `evaluation-partial`, `evaluation-fail`.
