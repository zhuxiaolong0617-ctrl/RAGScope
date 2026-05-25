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
  } catch (error) {
    answerBox.textContent = error.message;
  } finally {
    askButton.disabled = false;
  }
});

function renderAnswer(data) {
  answerBox.textContent = data.answer;
  originalQuery.textContent = data.original_query;
  rewrittenQuery.textContent = data.rewritten_query;
  sourcesList.innerHTML = "";
  for (const source of data.sources) {
    const item = document.createElement("li");
    item.textContent = `${source.source || "unknown"} page=${source.page ?? "None"}`;
    sourcesList.appendChild(item);
  }
  retrievedChunks.innerHTML = "";
  for (const chunk of data.retrieved) {
    const card = document.createElement("article");
    card.className = "chunk-card";
    const rerank = chunk.rerank_score === null ? "无" : chunk.rerank_score.toFixed(4);
    card.innerHTML = `
      <div class="chunk-meta">
        #${chunk.rank} score=${chunk.score.toFixed(4)}
        rerank=${rerank} source=${chunk.source || "unknown"}
        chunk=${chunk.chunk_index ?? "None"}
      </div>
      <pre>${escapeHtml(chunk.text)}</pre>
    `;
    retrievedChunks.appendChild(card);
  }
}

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

checkHealth();
