import { useEffect, useMemo, useRef, useState } from 'react'
import './App.css'
import { DiffPanel } from './components/DiffPanel'
import { PatchCard } from './components/PatchCard'
import {
  applyPatch,
  createBufferItem,
  getVaultRoot,
  getVaultTree,
  planBufferItem,
  previewPatch,
  updateBufferItemStatus,
  updateVaultRoot,
  listBufferItems,
} from './lib/api'
import { logError, logInfo } from './lib/logger'
import { resolveInitialVaultDraft, resolveVaultDraftForSave } from './lib/vaultDraftState'
import type {
  ApplyResult,
  PatchPreview,
  PendingBufferItem,
  ReviewPlanResponse,
  ReviewScope,
  SourceKind,
  VaultTreeNode,
} from './types'

const VAULT_DRAFT_STORAGE_KEY = 'ash.vaultRootDraft'

type CaptureFormState = {
  kind: SourceKind
  sourceTitle: string
  sourceUrl: string
  sourceAuthor: string
  text: string
}

const initialForm: CaptureFormState = {
  kind: 'text',
  sourceTitle: '',
  sourceUrl: '',
  sourceAuthor: '',
  text: '',
}

function App() {
  const vaultInputRef = useRef<HTMLInputElement | null>(null)
  const [form, setForm] = useState<CaptureFormState>(initialForm)
  const [vaultRoot, setVaultRoot] = useState('')
  const [vaultDraft, setVaultDraft] = useState('')
  const [vaultDraftDirty, setVaultDraftDirty] = useState(false)
  const [vaultStatus, setVaultStatus] = useState('Loading current vault...')
  const [queueStatus, setQueueStatus] = useState('Buffer is loading.')
  const [reviewStatus, setReviewStatus] = useState('Select a pending item to begin review.')
  const [previewError, setPreviewError] = useState('')
  const [pendingItems, setPendingItems] = useState<PendingBufferItem[]>([])
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null)
  const [vaultTree, setVaultTree] = useState<VaultTreeNode | null>(null)
  const [selectedScope, setSelectedScope] = useState<ReviewScope | null>(null)
  const [reviewPlan, setReviewPlan] = useState<ReviewPlanResponse | null>(null)
  const [selectedPatchPreview, setSelectedPatchPreview] = useState<PatchPreview | null>(null)
  const [applyResult, setApplyResult] = useState<ApplyResult | null>(null)

  const selectedItem = useMemo(
    () => pendingItems.find((item) => item.id === selectedItemId) ?? null,
    [pendingItems, selectedItemId],
  )
  const plannedPatch = reviewPlan?.planned_result.patch_suggestion.patches[0] ?? null
  const hasVaultRoot = vaultRoot.trim().length > 0

  useEffect(() => {
    const cachedVaultDraft = window.localStorage.getItem(VAULT_DRAFT_STORAGE_KEY)
    if (cachedVaultDraft) {
      const restored = resolveInitialVaultDraft(cachedVaultDraft, '')
      setVaultDraft(restored.vaultDraft)
      setVaultDraftDirty(restored.vaultDraftDirty)
      setVaultStatus(restored.vaultStatus)
      logInfo('vault draft restored from local storage', { vaultRoot: cachedVaultDraft })
    }

    async function bootstrap() {
      try {
        const settings = await getVaultRoot()
        setVaultRoot(settings.vault_root)
        if (!cachedVaultDraft) {
          const restored = resolveInitialVaultDraft('', settings.vault_root)
          setVaultDraft(restored.vaultDraft)
          setVaultDraftDirty(restored.vaultDraftDirty)
          setVaultStatus(restored.vaultStatus)
        }
        await Promise.all([loadPendingItems(), loadVaultTree(settings.vault_root)])
      } catch (error) {
        logError('bootstrap failed', { error: error instanceof Error ? error.message : String(error) })
        setVaultStatus(error instanceof Error ? error.message : 'Unable to load vault target.')
      }
    }

    void bootstrap()
  }, [])

  async function loadPendingItems() {
    const items = await listBufferItems()
    setPendingItems(items)
    setQueueStatus(items.length ? `${items.length} pending items ready.` : 'Buffer is empty.')
  }

  async function loadVaultTree(nextVaultRoot: string) {
    if (!nextVaultRoot.trim()) {
      setVaultTree(null)
      return
    }
    const tree = await getVaultTree(nextVaultRoot)
    setVaultTree(tree)
  }

  function handleVaultDraftChange(value: string) {
    setVaultDraft(value)
    setVaultDraftDirty(true)
    window.localStorage.setItem(VAULT_DRAFT_STORAGE_KEY, value)
  }

  async function handleSaveVaultRoot() {
    setVaultStatus('Saving vault target...')
    const nextVaultDraft = resolveVaultDraftForSave(vaultInputRef.current?.value ?? '', vaultDraft)
    setVaultDraft(nextVaultDraft)
    window.localStorage.setItem(VAULT_DRAFT_STORAGE_KEY, nextVaultDraft)
    try {
      const settings = await updateVaultRoot(nextVaultDraft)
      setVaultRoot(settings.vault_root)
      setVaultDraft(settings.vault_root)
      setVaultDraftDirty(false)
      setVaultStatus('Vault target saved.')
      await loadVaultTree(settings.vault_root)
      logInfo('vault root update completed', { vaultRoot: settings.vault_root })
    } catch (error) {
      logError('vault root update failed', { error: error instanceof Error ? error.message : String(error) })
      setVaultStatus(error instanceof Error ? error.message : 'Unable to save vault target.')
    }
  }

  async function handleCapture(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setQueueStatus('Saving capture into pending buffer...')
    try {
      await createBufferItem({
        source_kind: form.kind,
        raw_content: form.text,
        source_title: form.sourceTitle,
        source_url: form.sourceUrl.trim() || null,
        source_author: form.sourceAuthor.trim() || null,
      })
      setForm(initialForm)
      await loadPendingItems()
      setQueueStatus('Capture queued. Review can happen later.')
      logInfo('capture queued', { kind: form.kind })
    } catch (error) {
      logError('capture queue failed', { error: error instanceof Error ? error.message : String(error) })
      setQueueStatus(error instanceof Error ? error.message : 'Unable to queue capture.')
    }
  }

  function handleSelectPendingItem(item: PendingBufferItem) {
    setSelectedItemId(item.id)
    setReviewPlan(null)
    setSelectedPatchPreview(null)
    setApplyResult(null)
    setPreviewError('')
    setReviewStatus('Choose a folder, topic map, or note from the vault tree.')
    if (item.selection_scope) {
      setSelectedScope(item.selection_scope)
    } else {
      setSelectedScope(null)
    }
  }

  function handleSelectScope(scope: ReviewScope) {
    setSelectedScope(scope)
    setReviewPlan(null)
    setSelectedPatchPreview(null)
    setPreviewError('')
    setReviewStatus('Scope selected. Ask the backend to plan the note.')
    logInfo('review scope selected', { scopeType: scope.type, path: scope.path })
  }

  async function handlePlanReview() {
    if (!selectedItem) {
      setReviewStatus('Pick a pending item first.')
      return
    }
    if (!selectedScope) {
      setReviewStatus('Pick a scope from the vault tree before planning.')
      return
    }
    if (!hasVaultRoot) {
      setReviewStatus('Configure the vault root before planning.')
      return
    }

    setReviewStatus('Planning note placement and content...')
    try {
      const response = await planBufferItem(selectedItem.id, selectedScope, vaultRoot)
      setReviewPlan(response)
      setPendingItems((current) => current.map((item) => (item.id === response.pending_item.id ? response.pending_item : item)))
      setReviewStatus('Review plan is ready.')
      logInfo('review plan ready', { itemId: selectedItem.id, patchCount: response.planned_result.patch_suggestion.patches.length })
    } catch (error) {
      logError('review plan failed', { error: error instanceof Error ? error.message : String(error) })
      setReviewStatus(error instanceof Error ? error.message : 'Unable to plan review.')
    }
  }

  async function handlePreviewPatch() {
    if (!plannedPatch) {
      setPreviewError('No patch is ready to preview.')
      return
    }
    if (!hasVaultRoot) {
      setPreviewError('Configure a vault root before previewing patches.')
      return
    }
    try {
      const preview = await previewPatch(vaultRoot, plannedPatch)
      setSelectedPatchPreview(preview)
      setPreviewError('')
    } catch (error) {
      logError('patch preview failed', { error: error instanceof Error ? error.message : String(error) })
      setPreviewError(error instanceof Error ? error.message : 'Unable to preview patch.')
    }
  }

  async function handleApplyPatch() {
    if (!selectedItem || !plannedPatch) {
      setReviewStatus('Nothing is ready to apply.')
      return
    }
    if (!hasVaultRoot) {
      setReviewStatus('Configure the vault root before applying.')
      return
    }

    setReviewStatus('Applying reviewed patch...')
    try {
      const result = await applyPatch(vaultRoot, plannedPatch)
      setApplyResult(result)
      await updateBufferItemStatus(selectedItem.id, 'applied')
      await Promise.all([loadPendingItems(), loadVaultTree(vaultRoot)])
      setReviewStatus('Patch applied and map refreshed.')
      logInfo('review patch applied', { itemId: selectedItem.id, targetNote: plannedPatch.target_note })
    } catch (error) {
      logError('patch apply failed', { error: error instanceof Error ? error.message : String(error) })
      setReviewStatus(error instanceof Error ? error.message : 'Unable to apply patch.')
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Ash Knowledge System</p>
          <h1>Buffered Review Workbench</h1>
        </div>
        <div className="topbar-meta">
          <span className="status-dot status-live" />
          <span>Day capture + night review</span>
        </div>
      </header>

      <main className="workspace">
        <section className="panel panel-vault" aria-labelledby="vault-config-title">
          <div className="panel-header">
            <div>
              <p className="panel-kicker">Vault</p>
              <h2 id="vault-config-title">Write Target</h2>
            </div>
            <p className="panel-copy">
              Configure the current Obsidian vault directory. The buffer is local, but review and apply will use this vault.
            </p>
          </div>

          <div className="vault-row">
            <label className="field vault-field">
              <span>Vault Root</span>
              <input
                ref={vaultInputRef}
                value={vaultDraft}
                onChange={(event) => handleVaultDraftChange(event.target.value)}
                placeholder="D:\\obsidian存储\\obsidian_vault\\agent开发\\试验"
              />
            </label>

            <div className="vault-actions">
              <button type="button" className="btn btn-primary" onClick={handleSaveVaultRoot}>
                Save Vault Path
              </button>
              <p className="helper-text">{vaultStatus}</p>
            </div>
          </div>

          <div className="vault-current">
            <span className={`chip ${hasVaultRoot ? 'chip-success' : 'chip-warning'}`}>
              {hasVaultRoot ? 'Vault configured' : 'Vault missing'}
            </span>
            <code>{vaultRoot || 'No vault root configured yet.'}</code>
            {vaultDraftDirty ? <span className="chip chip-warning">Unsaved input</span> : null}
          </div>
        </section>

        <section className="panel panel-intake" aria-labelledby="buffer-capture-title">
          <div className="panel-header">
            <div>
              <p className="panel-kicker">Daytime Capture</p>
              <h2 id="buffer-capture-title">Pending Buffer</h2>
            </div>
            <p className="panel-copy">
              During the day, just capture content into the queue. No vault write happens at this stage.
            </p>
          </div>

          <form className="intake-form" onSubmit={handleCapture}>
            <div className="field-grid">
              <label className="field">
                <span>Source Type</span>
                <select
                  value={form.kind}
                  onChange={(event) => setForm((current) => ({ ...current, kind: event.target.value as SourceKind }))}
                >
                  <option value="text">Text</option>
                  <option value="web">Web</option>
                </select>
              </label>

              <label className="field">
                <span>Optional Reference Title</span>
                <input
                  value={form.sourceTitle}
                  onChange={(event) => setForm((current) => ({ ...current, sourceTitle: event.target.value }))}
                  placeholder="Optional reference title"
                />
              </label>

              <label className="field">
                <span>Source URL</span>
                <input
                  value={form.sourceUrl}
                  onChange={(event) => setForm((current) => ({ ...current, sourceUrl: event.target.value }))}
                  placeholder="https://example.com/article"
                />
              </label>

              <label className="field">
                <span>Source Author</span>
                <input
                  value={form.sourceAuthor}
                  onChange={(event) => setForm((current) => ({ ...current, sourceAuthor: event.target.value }))}
                  placeholder="Author name"
                />
              </label>
            </div>

            <label className="field field-body">
              <span>Source Content</span>
              <textarea
                value={form.text}
                onChange={(event) => setForm((current) => ({ ...current, text: event.target.value }))}
                rows={12}
                placeholder="Paste source content here..."
                required
              />
            </label>

            <div className="action-row">
              <button type="submit" className="btn btn-primary">
                Add To Buffer
              </button>
              <p className="helper-text">{queueStatus}</p>
            </div>
          </form>
        </section>

        <section className="panel panel-review" aria-labelledby="review-title">
          <div className="panel-header">
            <div>
              <p className="panel-kicker">Night Review</p>
              <h2 id="review-title">Serial Review Workspace</h2>
            </div>
            <p className="panel-copy">
              Pick one queued item, choose a local scope from the vault map, let AI generate the title and note, then review and apply.
            </p>
          </div>

          <div className="review-columns review-columns-buffered">
            <div className="review-sidebar">
              <section className="subpanel">
                <div className="subpanel-header">
                  <h3>Pending Queue</h3>
                  <span className="chip chip-muted">{pendingItems.length} items</span>
                </div>
                {pendingItems.length ? (
                  <div className="stacked-list">
                    {pendingItems.map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        className={`queue-item ${selectedItemId === item.id ? 'queue-item-selected' : ''}`}
                        onClick={() => handleSelectPendingItem(item)}
                      >
                        <div>
                          <strong>{item.ai_title || item.source_title || 'Untitled Capture'}</strong>
                          <p>{item.raw_content.slice(0, 120)}</p>
                        </div>
                        <span className={`chip ${item.status === 'applied' ? 'chip-success' : 'chip-warning'}`}>
                          {item.status}
                        </span>
                      </button>
                    ))}
                  </div>
                ) : (
                  <div className="stacked-list empty-state">No pending items yet.</div>
                )}
              </section>
            </div>

            <div className="review-main">
              <section className="subpanel">
                <div className="subpanel-header">
                  <h3>Vault Map</h3>
                  <span className="chip chip-muted">{selectedScope ? `${selectedScope.type}` : 'No scope'}</span>
                </div>
                {vaultTree ? (
                  <div className="tree-shell">
                    <VaultTreeView node={vaultTree} onSelect={handleSelectScope} selectedScope={selectedScope} />
                  </div>
                ) : (
                  <div className="empty-state">Vault map will appear after the vault path is saved.</div>
                )}
              </section>

              <section className="subpanel">
                <div className="subpanel-header">
                  <h3>Review Planning</h3>
                </div>
                <div className="action-row">
                  <button type="button" className="btn btn-primary" onClick={handlePlanReview} disabled={!selectedItem || !selectedScope}>
                    Plan Review
                  </button>
                  <p className="helper-text">{reviewStatus}</p>
                </div>
                {reviewPlan ? (
                  <div className="rich-block">
                    <div className="kv-list">
                      <article>
                        <strong>AI Title</strong>
                        <p>{reviewPlan.planned_result.extraction.generated_title || '(merge into existing note)'}</p>
                      </article>
                      <article>
                        <strong>Suggested Action</strong>
                        <p>{reviewPlan.pending_item.suggested_action || 'unknown'}</p>
                      </article>
                    </div>
                    <div className="kv-list">
                      <article>
                        <strong>What It Is</strong>
                        <p>{reviewPlan.planned_result.extraction.what_it_is || 'None'}</p>
                      </article>
                      <article>
                        <strong>Why It Matters</strong>
                        <p>{reviewPlan.planned_result.extraction.why_it_matters || 'None'}</p>
                      </article>
                    </div>
                    <div className="pill-row">
                      {(reviewPlan.planned_result.extraction.related_notes ?? []).map((note) => (
                        <span key={note} className="pill">
                          {note}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="empty-state">Select an item and scope, then ask the backend to plan the note.</div>
                )}
              </section>
            </div>

            <div className="review-sidebar">
              <section className="subpanel">
                <div className="subpanel-header">
                  <h3>Patch Review</h3>
                  <span className={`chip ${plannedPatch ? 'chip-warning' : 'chip-muted'}`}>
                    {plannedPatch ? plannedPatch.op : 'No patch'}
                  </span>
                </div>
                {plannedPatch ? (
                  <div className="stacked-list">
                    <PatchCard
                      patch={plannedPatch}
                      statusLabel={applyResult?.applied ? 'Applied' : 'Ready'}
                      statusTone={applyResult?.applied ? 'success' : 'warning'}
                      applyDisabled={applyResult?.applied ?? false}
                      onPreview={handlePreviewPatch}
                      onApply={handleApplyPatch}
                    />
                    <DiffPanel preview={selectedPatchPreview} error={previewError} />
                  </div>
                ) : (
                  <div className="empty-state">A single reviewed patch will appear here.</div>
                )}
              </section>

              <section className="subpanel">
                <div className="subpanel-header">
                  <h3>Apply Result</h3>
                </div>
                {applyResult ? (
                  <div className="rich-block">
                    <div className="kv-list">
                      <article>
                        <strong>Applied</strong>
                        <p>{applyResult.applied ? 'Yes' : 'No'}</p>
                      </article>
                      <article>
                        <strong>Backlinks</strong>
                        <p>{applyResult.impacted_backlinks.length}</p>
                      </article>
                    </div>
                    {applyResult.generated_machine_note ? (
                      <pre>{applyResult.generated_machine_note.body}</pre>
                    ) : null}
                  </div>
                ) : (
                  <div className="empty-state">Apply results will appear here after review.</div>
                )}
              </section>
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}

function VaultTreeView({
  node,
  onSelect,
  selectedScope,
}: {
  node: VaultTreeNode
  onSelect: (scope: ReviewScope) => void
  selectedScope: ReviewScope | null
}) {
  return (
    <ul className="tree-list">
      <li>
        <TreeNodeButton node={node} onSelect={onSelect} selectedScope={selectedScope} />
        {node.children.length ? (
          <ul className="tree-list">
            {node.children.map((child) => (
              <VaultTreeView key={child.path} node={child} onSelect={onSelect} selectedScope={selectedScope} />
            ))}
          </ul>
        ) : null}
      </li>
    </ul>
  )
}

function TreeNodeButton({
  node,
  onSelect,
  selectedScope,
}: {
  node: VaultTreeNode
  onSelect: (scope: ReviewScope) => void
  selectedScope: ReviewScope | null
}) {
  const scope = inferScope(node)
  const selected = scope ? selectedScope?.type === scope.type && selectedScope?.path === scope.path : false

  return (
    <button
      type="button"
      className={`tree-node ${selected ? 'tree-node-selected' : ''}`}
      onClick={() => scope && onSelect(scope)}
      disabled={!scope}
    >
      <span>{node.title || node.name}</span>
      <span className="tree-kind">{node.kind}</span>
    </button>
  )
}

function inferScope(node: VaultTreeNode): ReviewScope | null {
  if (node.path === '.') {
    return null
  }
  if (node.kind === 'folder') {
    return { type: 'folder', path: node.path }
  }
  if (node.kind === 'topic_map') {
    return { type: 'topic_map', path: node.path }
  }
  if (node.kind === 'basic_knowledge' || node.kind === 'reasoning_knowledge' || node.kind === 'markdown') {
    return { type: 'note', path: node.path }
  }
  return null
}

export default App
