import test from 'node:test'
import assert from 'node:assert/strict'

import {
  resolveInitialVaultDraft,
  resolveVaultDraftForSave,
} from '../src/lib/vaultDraftState.js'

test('cached draft wins over loaded vault root', () => {
  const result = resolveInitialVaultDraft('D:/typed/vault', 'D:/server/vault')

  assert.deepEqual(result, {
    vaultDraft: 'D:/typed/vault',
    vaultDraftDirty: true,
    vaultStatus: 'Using your last vault input.',
  })
})

test('loaded vault root is used when there is no cached draft', () => {
  const result = resolveInitialVaultDraft('', 'D:/server/vault')

  assert.deepEqual(result, {
    vaultDraft: 'D:/server/vault',
    vaultDraftDirty: false,
    vaultStatus: 'Vault target loaded.',
  })
})

test('save uses the current input value instead of stale state', () => {
  const nextValue = resolveVaultDraftForSave('D:/fresh/input', 'D:/stale/state')

  assert.equal(nextValue, 'D:/fresh/input')
})

test('save falls back to state when input value is empty', () => {
  const nextValue = resolveVaultDraftForSave('', 'D:/state/value')

  assert.equal(nextValue, 'D:/state/value')
})
