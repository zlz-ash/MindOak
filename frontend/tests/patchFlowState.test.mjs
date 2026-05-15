import test from 'node:test'
import assert from 'node:assert/strict'

import { getNextKnowledgeSelection, isPatchApplied } from '../src/lib/patchFlowState.js'

test('applied patch is recognized by target note', () => {
  const applied = isPatchApplied(
    [
      {
        title: 'Sources/Tool Calling.md',
        reason: 'Create raw source note',
        type: 'source',
        result: { applied: true },
      },
    ],
    'Sources/Tool Calling.md',
  )

  assert.equal(applied, true)
})

test('next knowledge selection skips already applied notes', () => {
  const nextIndex = getNextKnowledgeSelection(
    [
      { op: 'create_note', target_note: 'Knowledge/Basic/A.md', reason: 'A' },
      { op: 'create_note', target_note: 'Knowledge/Basic/B.md', reason: 'B' },
    ],
    [
      {
        title: 'Knowledge/Basic/A.md',
        reason: 'A',
        type: 'knowledge',
        result: { applied: true },
      },
    ],
  )

  assert.equal(nextIndex, 1)
})

test('next knowledge selection returns null when all patches are applied', () => {
  const nextIndex = getNextKnowledgeSelection(
    [{ op: 'create_note', target_note: 'Knowledge/Basic/A.md', reason: 'A' }],
    [
      {
        title: 'Knowledge/Basic/A.md',
        reason: 'A',
        type: 'knowledge',
        result: { applied: true },
      },
    ],
  )

  assert.equal(nextIndex, null)
})
