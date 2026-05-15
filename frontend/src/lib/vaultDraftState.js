export function resolveInitialVaultDraft(cachedVaultDraft, loadedVaultRoot) {
  if (cachedVaultDraft) {
    return {
      vaultDraft: cachedVaultDraft,
      vaultDraftDirty: true,
      vaultStatus: 'Using your last vault input.',
    }
  }

  return {
    vaultDraft: loadedVaultRoot,
    vaultDraftDirty: false,
    vaultStatus: 'Vault target loaded.',
  }
}

export function resolveVaultDraftForSave(inputValue, stateValue) {
  const currentInputValue = (inputValue ?? '').trim()
  if (currentInputValue) {
    return currentInputValue
  }
  return (stateValue ?? '').trim()
}
