import type { PatchCandidate } from '../types'

type PatchCardProps = {
  patch: PatchCandidate
  statusLabel: string
  statusTone: 'muted' | 'warning' | 'success'
  blocked?: boolean
  applyDisabled?: boolean
  selected?: boolean
  onPreview?: () => void
  onApply?: () => void
}

export function PatchCard({
  patch,
  statusLabel,
  statusTone,
  blocked = false,
  applyDisabled = false,
  selected = false,
  onPreview,
  onApply,
}: PatchCardProps) {
  return (
    <article className="list-card">
      <header>
        <div>
          <h4>{patch.target_note}</h4>
          <p>{patch.reason}</p>
        </div>
        <span className={`chip chip-${statusTone}`}>{statusLabel}</span>
      </header>
      <div className="pill-row">
        <span className="pill">{patch.op}</span>
        {patch.target_section ? <span className="pill">{patch.target_section}</span> : null}
      </div>
      <div className="card-actions">
        {onPreview ? (
          <button type="button" className="btn btn-secondary" onClick={onPreview}>
            {selected ? 'Previewing' : 'Preview Diff'}
          </button>
        ) : null}
        {onApply ? (
          <button
            type="button"
            className="btn btn-primary"
            onClick={onApply}
            disabled={blocked || applyDisabled}
          >
            Apply Patch
          </button>
        ) : null}
      </div>
    </article>
  )
}
