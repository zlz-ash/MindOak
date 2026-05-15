(function () {
  const state = {
    ingestResult: null,
    selectedPatchIndex: null,
    selectedPatchPreview: null,
    sourceApproved: false,
    applyLog: [],
    backlinkQueue: [],
    machineNote: null,
    ingestError: "",
    previewError: "",
  };

  const elements = {
    form: document.getElementById("ingest-form"),
    ingestStatus: document.getElementById("ingest-status"),
    normalizedCount: document.getElementById("normalized-count"),
    sourcePatchCount: document.getElementById("source-patch-count"),
    knowledgePatchCount: document.getElementById("knowledge-patch-count"),
    sourceStageState: document.getElementById("source-stage-state"),
    sourceStage: document.getElementById("source-stage"),
    knowledgeStage: document.getElementById("knowledge-stage"),
    knowledgeQueueCount: document.getElementById("knowledge-queue-count"),
    extractionPanel: document.getElementById("extraction-panel"),
    diffPanel: document.getElementById("diff-panel"),
    selectedPatchState: document.getElementById("selected-patch-state"),
    applyLog: document.getElementById("apply-log"),
    machineNotePanel: document.getElementById("machine-note-panel"),
    backlinkQueue: document.getElementById("backlink-queue"),
    backlinkCount: document.getElementById("backlink-count"),
  };

  const api = {
    async ingestPreview(payload) {
      return requestJson("/ingest/preview", payload);
    },
    async previewPatch(payload) {
      return requestJson("/patches/preview", payload);
    },
    async applyPatch(payload) {
      return requestJson("/patches/apply", payload);
    },
  };

  elements.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    state.ingestError = "";
    elements.ingestStatus.textContent = "Generating workflow preview...";

    const formData = new FormData(elements.form);
    const payload = {
      source_input: {
        kind: formData.get("kind"),
        title: String(formData.get("title") || "").trim(),
        text: String(formData.get("text") || ""),
        url: String(formData.get("url") || "").trim() || null,
        source_author: String(formData.get("sourceAuthor") || "").trim() || null,
      },
      current_topic_map: String(formData.get("topicMap") || "").trim() || null,
      machine_notes: [],
    };

    try {
      state.ingestResult = await api.ingestPreview(payload);
      state.selectedPatchIndex = null;
      state.selectedPatchPreview = null;
      state.sourceApproved = false;
      state.applyLog = [];
      state.backlinkQueue = [];
      state.machineNote = null;
      elements.ingestStatus.textContent = "Workflow preview ready.";
    } catch (error) {
      state.ingestError = error.message || "Unable to preview workflow.";
      elements.ingestStatus.textContent = state.ingestError;
    }

    render();
  });

  function getPatches() {
    return state.ingestResult?.patch_suggestion?.patches || [];
  }

  function getSourcePatch() {
    return getPatches().find((patch) => patch.target_note.startsWith("Sources/")) || null;
  }

  function getKnowledgePatches() {
    return getPatches().filter((patch) => !patch.target_note.startsWith("Sources/"));
  }

  function getSelectedPatch() {
    const patches = getKnowledgePatches();
    if (state.selectedPatchIndex == null) return null;
    return patches[state.selectedPatchIndex] || null;
  }

  async function previewKnowledgePatch(index) {
    state.selectedPatchIndex = index;
    state.previewError = "";
    const patch = getKnowledgePatches()[index];
    if (!patch) {
      render();
      return;
    }

    elements.selectedPatchState.textContent = "Loading preview...";
    render();

    try {
      state.selectedPatchPreview = await api.previewPatch({
        vault_root: "D:/ash/backend/test-fixtures/vault",
        patch,
      });
    } catch (error) {
      state.previewError = error.message || "Unable to preview patch.";
      state.selectedPatchPreview = null;
    }

    render();
  }

  async function approveSourcePatch() {
    const patch = getSourcePatch();
    if (!patch) return;

    elements.ingestStatus.textContent = "Writing raw source note...";
    try {
      const result = await api.applyPatch({
        vault_root: "D:/ash/backend/test-work/live-vault",
        patch,
      });
      state.sourceApproved = result.applied;
      state.applyLog.unshift({
        title: patch.target_note,
        reason: patch.reason,
        type: "source",
        result,
      });
      elements.ingestStatus.textContent = "Raw source note approved.";
    } catch (error) {
      elements.ingestStatus.textContent = error.message || "Source approval failed.";
    }
    render();
  }

  async function applyKnowledgePatch(index) {
    const patch = getKnowledgePatches()[index];
    if (!patch) return;

    elements.selectedPatchState.textContent = "Applying patch...";
    render();

    try {
      const result = await api.applyPatch({
        vault_root: "D:/ash/backend/test-work/live-vault",
        patch,
      });
      state.applyLog.unshift({
        title: patch.target_note,
        reason: patch.reason,
        type: "knowledge",
        result,
      });
      state.machineNote = result.generated_machine_note;
      state.backlinkQueue = mergeBacklinks(state.backlinkQueue, result.impacted_backlinks || []);
      state.selectedPatchPreview = result.preview;
      elements.selectedPatchState.textContent = "Applied";
    } catch (error) {
      state.previewError = error.message || "Apply failed.";
      elements.selectedPatchState.textContent = "Apply failed";
    }

    render();
  }

  function mergeBacklinks(existing, incoming) {
    const seen = new Set(existing.map((item) => `${item.source_note}|${item.note}|${item.section || ""}`));
    const merged = [...existing];
    incoming.forEach((item) => {
      const key = `${item.source_note}|${item.note}|${item.section || ""}`;
      if (!seen.has(key)) {
        seen.add(key);
        merged.push(item);
      }
    });
    return merged;
  }

  function requestJson(url, payload) {
    return fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(async (response) => {
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Request failed");
      }
      return data;
    });
  }

  function renderSourceStage() {
    const sourcePatch = getSourcePatch();
    if (!sourcePatch) {
      elements.sourceStageState.className = "chip chip-muted";
      elements.sourceStageState.textContent = "Waiting";
      elements.sourceStage.className = "stacked-list empty-state";
      elements.sourceStage.textContent = "Source preview will appear here.";
      return;
    }

    elements.sourceStage.className = "stacked-list";
    elements.sourceStageState.className = state.sourceApproved ? "chip chip-success" : "chip chip-warning";
    elements.sourceStageState.textContent = state.sourceApproved ? "Approved" : "Needs approval";
    elements.sourceStage.innerHTML = `
      <article class="list-card">
        <header>
          <div>
            <h4>${escapeHtml(sourcePatch.target_note)}</h4>
            <p>${escapeHtml(sourcePatch.reason)}</p>
          </div>
          <span class="chip ${state.sourceApproved ? "chip-success" : "chip-warning"}">
            ${state.sourceApproved ? "Written" : "Pending"}
          </span>
        </header>
        <div class="pill-row">
          <span class="pill">${escapeHtml(sourcePatch.op)}</span>
        </div>
        <div class="card-actions">
          <button class="btn btn-primary" ${state.sourceApproved ? "disabled" : ""} data-action="approve-source">
            Approve Source Write
          </button>
        </div>
      </article>
    `;

    const button = elements.sourceStage.querySelector('[data-action="approve-source"]');
    if (button) button.addEventListener("click", approveSourcePatch);
  }

  function renderKnowledgeQueue() {
    const patches = getKnowledgePatches();
    elements.knowledgeQueueCount.textContent = `${patches.length} item${patches.length === 1 ? "" : "s"}`;

    if (!patches.length) {
      elements.knowledgeStage.className = "stacked-list empty-state";
      elements.knowledgeStage.textContent = "Knowledge candidates will appear here after source preview.";
      return;
    }

    elements.knowledgeStage.className = "stacked-list";
    elements.knowledgeStage.innerHTML = patches
      .map((patch, index) => {
        const isSelected = state.selectedPatchIndex === index;
        return `
          <article class="list-card">
            <header>
              <div>
                <h4>${escapeHtml(patch.target_note)}</h4>
                <p>${escapeHtml(patch.reason)}</p>
              </div>
              <span class="chip ${state.sourceApproved ? "chip-muted" : "chip-warning"}">
                ${state.sourceApproved ? "Ready" : "Blocked by source approval"}
              </span>
            </header>
            <div class="pill-row">
              <span class="pill">${escapeHtml(patch.op)}</span>
              ${patch.target_section ? `<span class="pill">${escapeHtml(patch.target_section)}</span>` : ""}
            </div>
            <div class="card-actions">
              <button class="btn btn-secondary" data-action="preview-patch" data-index="${index}">
                ${isSelected ? "Previewing" : "Preview Diff"}
              </button>
              <button class="btn btn-primary" data-action="apply-patch" data-index="${index}" ${
                state.sourceApproved ? "" : "disabled"
              }>
                Apply Patch
              </button>
            </div>
          </article>
        `;
      })
      .join("");

    elements.knowledgeStage.querySelectorAll('[data-action="preview-patch"]').forEach((button) => {
      button.addEventListener("click", () => previewKnowledgePatch(Number(button.dataset.index)));
    });
    elements.knowledgeStage.querySelectorAll('[data-action="apply-patch"]').forEach((button) => {
      button.addEventListener("click", () => applyKnowledgePatch(Number(button.dataset.index)));
    });
  }

  function renderExtraction() {
    const extraction = state.ingestResult?.extraction;
    if (!extraction) {
      elements.extractionPanel.className = "rich-block empty-state";
      elements.extractionPanel.textContent = "Extraction output will appear here.";
      return;
    }

    elements.extractionPanel.className = "rich-block";
    elements.extractionPanel.innerHTML = `
      <div class="kv-list">
        <article>
          <strong>Summary</strong>
          <p>${escapeHtml(extraction.summary)}</p>
        </article>
        <article>
          <strong>Topic Map</strong>
          <p>${escapeHtml(state.ingestResult.retrieval_bundle.current_topic_map || "None")}</p>
        </article>
      </div>
      <div class="kv-list">
        <article>
          <strong>Basic Knowledge Points</strong>
          <div class="pill-row">
            ${extraction.basic_knowledge_points.map((point) => `<span class="pill">${escapeHtml(point)}</span>`).join("") || "<span class='helper-text'>None</span>"}
          </div>
        </article>
        <article>
          <strong>Reasoning Points</strong>
          <div class="pill-row">
            ${extraction.reasoning_points.map((point) => `<span class="pill">${escapeHtml(point)}</span>`).join("") || "<span class='helper-text'>None</span>"}
          </div>
        </article>
      </div>
    `;
  }

  function renderDiff() {
    const preview = state.selectedPatchPreview;
    if (!preview) {
      elements.diffPanel.className = "diff-grid empty-state";
      elements.diffPanel.textContent = state.previewError || "Select a patch to preview before approval.";
      elements.selectedPatchState.className = "chip chip-muted";
      elements.selectedPatchState.textContent = "No patch selected";
      return;
    }

    elements.diffPanel.className = "rich-block";
    elements.selectedPatchState.className = preview.conflict ? "chip chip-danger" : "chip chip-success";
    elements.selectedPatchState.textContent = preview.conflict ? "Conflict" : "Preview ready";

    const warnings = [
      ...(preview.missing_note_links || []).map((link) => `Missing note link: ${link.raw}`),
      ...(preview.missing_section_links || []).map((link) => `Missing section link: ${link.raw}`),
    ];

    elements.diffPanel.innerHTML = `
      <div class="diff-grid">
        <article class="diff-column">
          <header>Before</header>
          <pre>${escapeHtml(preview.before_text || "(new note)")}</pre>
        </article>
        <article class="diff-column">
          <header>After</header>
          <pre>${escapeHtml(preview.after_text || "(no output)")}</pre>
        </article>
      </div>
      ${
        warnings.length
          ? `<div class="warning-list">${warnings
              .map((warning) => `<div class="warning-item">${escapeHtml(warning)}</div>`)
              .join("")}</div>`
          : ""
      }
      ${
        preview.conflict && preview.conflict_reason
          ? `<div class="warning-item">Conflict reason: ${escapeHtml(preview.conflict_reason)}</div>`
          : ""
      }
    `;
  }

  function renderApplyLog() {
    if (!state.applyLog.length) {
      elements.applyLog.className = "stacked-list empty-state";
      elements.applyLog.textContent = "No patches applied yet.";
      return;
    }

    elements.applyLog.className = "stacked-list";
    elements.applyLog.innerHTML = state.applyLog
      .map(
        (entry) => `
          <article class="result-card">
            <header>
              <div>
                <h4>${escapeHtml(entry.title)}</h4>
                <p>${escapeHtml(entry.reason)}</p>
              </div>
              <span class="chip chip-success">${entry.type === "source" ? "Source written" : "Patch applied"}</span>
            </header>
          </article>
        `
      )
      .join("");
  }

  function renderMachineNote() {
    if (!state.machineNote) {
      elements.machineNotePanel.className = "rich-block empty-state";
      elements.machineNotePanel.textContent = "Machine note output will appear here after apply.";
      return;
    }

    elements.machineNotePanel.className = "rich-block";
    elements.machineNotePanel.innerHTML = `
      <div class="kv-list">
        <article>
          <strong>Canonical Title</strong>
          <p>${escapeHtml(state.machineNote.frontmatter.canonical_title)}</p>
        </article>
        <article>
          <strong>Human Note Path</strong>
          <p>${escapeHtml(state.machineNote.frontmatter.human_note_path)}</p>
        </article>
      </div>
      <pre>${escapeHtml(state.machineNote.body)}</pre>
    `;
  }

  function renderBacklinks() {
    const queue = state.backlinkQueue;
    elements.backlinkCount.textContent = `${queue.length} item${queue.length === 1 ? "" : "s"}`;

    if (!queue.length) {
      elements.backlinkQueue.className = "stacked-list empty-state";
      elements.backlinkQueue.textContent = "No backlink impacts yet.";
      return;
    }

    elements.backlinkQueue.className = "stacked-list";
    elements.backlinkQueue.innerHTML = queue
      .map(
        (item) => `
          <article class="result-card">
            <header>
              <div>
                <h4>${escapeHtml(item.source_note)}</h4>
                <p>${escapeHtml(item.note)}${item.section ? `#${escapeHtml(item.section)}` : ""}</p>
              </div>
              <span class="chip chip-warning">Needs review</span>
            </header>
          </article>
        `
      )
      .join("");
  }

  function renderSummary() {
    const normalizedText = state.ingestResult?.normalized_text || "";
    elements.normalizedCount.textContent = `${normalizedText.length} chars`;
    elements.sourcePatchCount.textContent = getSourcePatch() ? "1" : "0";
    elements.knowledgePatchCount.textContent = String(getKnowledgePatches().length);
  }

  function render() {
    renderSummary();
    renderSourceStage();
    renderKnowledgeQueue();
    renderExtraction();
    renderDiff();
    renderApplyLog();
    renderMachineNote();
    renderBacklinks();
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  render();
})();
