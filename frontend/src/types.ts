export type SourceKind = 'text' | 'web'

export type VaultRootSettings = {
  vault_root: string
}

export type PatchOperation =
  | 'create_note'
  | 'replace_note'
  | 'append_section'
  | 'replace_section'
  | 'delete_section'

export type PatchCandidate = {
  op: PatchOperation
  target_note: string
  target_section?: string | null
  content?: string | null
  reason: string
}

export type RetrievalNote = {
  canonical_title: string
  summary: string
  human_note_path?: string | null
  topic_maps?: string[]
  section_index: string[]
  related_notes: string[]
  source_notes: string[]
}

export type RetrievalBundle = {
  current_topic_map: string | null
  machine_notes: RetrievalNote[]
}

export type ExtractionResult = {
  generated_title?: string
  summary: string
  basic_knowledge_points: string[]
  reasoning_points: string[]
  what_it_is?: string
  why_it_matters?: string
  how_to_use?: string[]
  related_notes?: string[]
  relationship_notes?: string[]
  merge_strategy?: string
  best_target_note?: string
}

export type IngestResult = {
  normalized_text: string
  retrieval_bundle: RetrievalBundle
  extraction: ExtractionResult
  patch_suggestion: {
    patches: PatchCandidate[]
  }
}

export type PatchPreview = {
  patch: PatchCandidate
  resolved_path: string
  before_text: string | null
  after_text: string | null
  conflict: boolean
  conflict_reason?: string | null
  missing_note_links: Array<Record<string, string | null>>
  missing_section_links: Array<Record<string, string | null>>
}

export type MachineNoteResult = {
  frontmatter: {
    canonical_title: string
    human_note_path: string
  }
  body: string
}

export type ApplyResult = {
  applied: boolean
  preview: PatchPreview
  written_text: string | null
  generated_machine_note: MachineNoteResult | null
  updated_card_status: string | null
  impacted_backlinks: Array<{
    source_note: string
    note: string
    section?: string | null
    alias?: string | null
  }>
}

export type PendingStatus = 'queued' | 'scoped' | 'reviewed' | 'applied' | 'rejected'

export type ReviewScopeType = 'folder' | 'topic_map' | 'note'

export type ReviewScope = {
  type: ReviewScopeType
  path: string
}

export type PendingBufferItem = {
  id: string
  created_at: string
  updated_at: string
  source_kind: SourceKind
  source_title: string
  raw_content: string
  source_url?: string | null
  source_author?: string | null
  status: PendingStatus
  selection_scope?: ReviewScope | null
  ai_title?: string
  suggested_action?: string
  target_note?: string
  review_snapshot?: Record<string, unknown> | null
}

export type VaultTreeNode = {
  path: string
  name: string
  kind: string
  title?: string | null
  parent_path?: string | null
  children: VaultTreeNode[]
}

export type ScopedKnowledgeMap = {
  scope: ReviewScope
  notes: RetrievalNote[]
}

export type ReviewPlanResponse = {
  pending_item: PendingBufferItem
  scoped_map: ScopedKnowledgeMap
  planned_result: IngestResult
}
