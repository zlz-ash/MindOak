export function resolveInitialVaultDraft(
  cachedVaultDraft: string | null,
  loadedVaultRoot: string,
): {
  vaultDraft: string
  vaultDraftDirty: boolean
  vaultStatus: string
}

export function resolveVaultDraftForSave(
  inputValue: string | null | undefined,
  stateValue: string | null | undefined,
): string
