import type { PatchPreview } from '../types'

type DiffPanelProps = {
  preview: PatchPreview | null
  error: string
}

export function DiffPanel({ preview, error }: DiffPanelProps) {
  if (!preview) {
    return <div className="diff-grid empty-state">{error || 'Select a patch to preview before approval.'}</div>
  }

  const warnings = [
    ...preview.missing_note_links.map((link) => `Missing note link: ${link.raw}`),
    ...preview.missing_section_links.map((link) => `Missing section link: ${link.raw}`),
  ]

  return (
    <div className="rich-block">
      <div className="diff-grid">
        <article className="diff-column">
          <header>Before</header>
          <pre>{preview.before_text ?? '(new note)'}</pre>
        </article>
        <article className="diff-column">
          <header>After</header>
          <pre>{preview.after_text ?? '(no output)'}</pre>
        </article>
      </div>
      {warnings.length > 0 ? (
        <div className="warning-list">
          {warnings.map((warning) => (
            <div key={warning} className="warning-item">
              {warning}
            </div>
          ))}
        </div>
      ) : null}
      {preview.conflict && preview.conflict_reason ? (
        <div className="warning-item">Conflict reason: {preview.conflict_reason}</div>
      ) : null}
    </div>
  )
}

