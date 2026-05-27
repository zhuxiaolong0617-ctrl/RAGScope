const healthStatus = document.querySelector("#healthStatus");
const fileInput = document.querySelector("#fileInput");
const uploadButton = document.querySelector("#uploadButton");
const ingestButton = document.querySelector("#ingestButton");
const documentStatus = document.querySelector("#documentStatus");
const questionInput = document.querySelector("#questionInput");
const topKInput = document.querySelector("#topKInput");
const askButton = document.querySelector("#askButton");
const answerBox = document.querySelector("#answerBox");
const sourcesList = document.querySelector("#sourcesList");
const originalQuery = document.querySelector("#originalQuery");
const rewrittenQuery = document.querySelector("#rewrittenQuery");
const retrievedChunks = document.querySelector("#retrievedChunks");
const refreshHistoryButton = document.querySelector("#refreshHistoryButton");
const historyList = document.querySelector("#historyList");

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "请求失败。");
  return data;
}

async function checkHealth() {
  try {
    await requestJson("/api/health");
    healthStatus.textContent = "服务正常";
  } catch (error) {
    healthStatus.textContent = "服务异常";
    healthStatus.classList.add("error");
  }
}

uploadButton.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) {
    documentStatus.textContent = "请先选择一个文档。";
    return;
  }
  const form = new FormData();
  form.append("file", file);
  uploadButton.disabled = true;
  documentStatus.textContent = "正在上传文档...";
  try {
    const data = await requestJson("/api/documents/upload", { method: "POST", body: form });
    documentStatus.textContent = `上传成功：${data.file_name}\n保存位置：${data.saved_path}`;
  } catch (error) {
    documentStatus.textContent = error.message;
  } finally {
    uploadButton.disabled = false;
  }
});

ingestButton.addEventListener("click", async () => {
  ingestButton.disabled = true;
  documentStatus.textContent = "正在重建知识库，这一步会调用 embedding API...";
  try {
    const data = await requestJson("/api/ingest", { method: "POST" });
    documentStatus.textContent = [
      "知识库重建完成。",
      `文档数量：${data.document_count}`,
      `chunk 数量：${data.chunk_count}`,
      `chunk_size：${data.chunk_size}`,
      `chunk_overlap：${data.chunk_overlap}`,
      `embedding：${data.embedding_mode}`,
      `Chroma：${data.chroma_dir}`,
    ].join("\n");
  } catch (error) {
    documentStatus.textContent = error.message;
  } finally {
    ingestButton.disabled = false;
  }
});

askButton.addEventListener("click", async () => {
  const question = questionInput.value.trim();
  const topK = Number(topKInput.value);
  if (!question) {
    answerBox.textContent = "问题不能为空。";
    return;
  }
  askButton.disabled = true;
  answerBox.textContent = "正在检索并生成答案...";
  sourcesList.innerHTML = "";
  retrievedChunks.innerHTML = "";
  try {
    const data = await requestJson("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: topK }),
    });
    renderAnswer(data);
    await loadHistory();
  } catch (error) {
    answerBox.textContent = error.message;
  } finally {
    askButton.disabled = false;
  }
});

refreshHistoryButton.addEventListener("click", loadHistory);

function renderAnswer(data) {
  answerBox.textContent = data.answer;
  originalQuery.textContent = data.original_query;
  rewrittenQuery.textContent = data.rewritten_query;
  renderSources(data.sources);
  retrievedChunks.innerHTML = "";
  for (const chunk of data.retrieved) {
    const card = document.createElement("article");
    card.className = "chunk-card";
    const rerank = chunk.rerank_score === null ? "无" : chunk.rerank_score.toFixed(4);
    card.innerHTML = `
      <div class="chunk-meta">
        #${chunk.rank} score=${chunk.score.toFixed(4)}
        rerank=${rerank} source=${escapeHtml(chunk.source || "unknown")}
        chunk=${chunk.chunk_index ?? "None"}
      </div>
      <pre>${escapeHtml(chunk.text)}</pre>
    `;
    retrievedChunks.appendChild(card);
  }
}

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

async function loadHistory() {
  try {
    const data = await requestJson("/api/history");
    renderHistory(data.records);
  } catch (error) {
    historyList.textContent = error.message;
  }
}

function renderHistory(records) {
  if (!records.length) {
    historyList.textContent = "还没有历史记录。";
    return;
  }

  historyList.innerHTML = "";
  for (const record of records) {
    const item = document.createElement("article");
    item.className = "history-item";
    const evaluationLabel = record.evaluation || "未标记";
    const evaluationStateClass = evaluationClass(record.evaluation);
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

    item.querySelector(".history-summary").addEventListener("click", () => {
      item.classList.toggle("open");
    });
    for (const button of item.querySelectorAll("[data-evaluation]")) {
      button.addEventListener("click", async (event) => {
        event.stopPropagation();
        const value = button.dataset.evaluation || null;
        await updateEvaluation(record.id, value);
      });
    }
    historyList.appendChild(item);
  }
}

function renderHistorySource(source) {
  return `<li>${escapeHtml(source.source || "unknown")} page=${escapeHtml(source.page ?? "None")}</li>`;
}

function renderHistoryChunk(chunk) {
  const rerank = chunk.rerank_score === null ? "无" : chunk.rerank_score.toFixed(4);
  return `
    <article class="chunk-card">
      <div class="chunk-meta">
        #${chunk.rank} score=${chunk.score.toFixed(4)}
        rerank=${rerank} source=${escapeHtml(chunk.source || "unknown")}
        chunk=${escapeHtml(chunk.chunk_index ?? "None")}
      </div>
      <pre>${escapeHtml(chunk.text)}</pre>
    </article>
  `;
}

async function updateEvaluation(recordId, evaluation) {
  await requestJson(`/api/history/${recordId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ evaluation }),
  });
  await loadHistory();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

checkHealth();
loadHistory();
