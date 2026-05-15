import type {
  ApplyResult,
  PatchCandidate,
  PatchPreview,
  PendingBufferItem,
  PendingStatus,
  ReviewPlanResponse,
  ReviewScope,
  ScopedKnowledgeMap,
  SourceKind,
  VaultRootSettings,
  VaultTreeNode,
} from '../types'
import { logError, logInfo } from './logger'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8010'

async function requestJson<T>(path: string, options: { method?: string; payload?: unknown } = {}): Promise<T> {
  const { method = 'POST', payload } = options
  logInfo('api request start', { method, path })
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: payload === undefined ? undefined : JSON.stringify(payload),
  })

  const data = (await response.json().catch(() => ({}))) as T & { detail?: string }
  if (!response.ok) {
    logError('api request failed', { method, path, status: response.status, detail: data.detail })
    throw new Error((data as { detail?: string }).detail ?? 'Request failed')
  }
  logInfo('api request completed', { method, path, status: response.status })
  return data
}

export function previewPatch(vaultRoot: string, patch: PatchCandidate): Promise<PatchPreview> {
  return requestJson<PatchPreview>('/patches/preview', {
    payload: {
      vault_root: vaultRoot,
      patch,
    },
  })
}

export function applyPatch(vaultRoot: string, patch: PatchCandidate): Promise<ApplyResult> {
  return requestJson<ApplyResult>('/patches/apply', {
    payload: {
      vault_root: vaultRoot,
      patch,
    },
  })
}

export function getVaultRoot(): Promise<VaultRootSettings> {
  return requestJson<VaultRootSettings>('/settings/vault-root', { method: 'GET' })
}

export function updateVaultRoot(vaultRoot: string): Promise<VaultRootSettings> {
  return requestJson<VaultRootSettings>('/settings/vault-root', {
    method: 'PUT',
    payload: { vault_root: vaultRoot },
  })
}

export function listBufferItems(status?: PendingStatus): Promise<PendingBufferItem[]> {
  const query = status ? `?status=${status}` : ''
  return requestJson<PendingBufferItem[]>(`/buffer/items${query}`, { method: 'GET' })
}

export function createBufferItem(payload: {
  source_kind: SourceKind
  raw_content: string
  source_title?: string
  source_url?: string | null
  source_author?: string | null
}): Promise<PendingBufferItem> {
  return requestJson<PendingBufferItem>('/buffer/items', {
    payload: {
      source_kind: payload.source_kind,
      raw_content: payload.raw_content,
      source_title: payload.source_title ?? '',
      source_url: payload.source_url ?? null,
      source_author: payload.source_author ?? null,
    },
  })
}

export function updateBufferItemStatus(itemId: string, status: PendingStatus): Promise<PendingBufferItem> {
  return requestJson<PendingBufferItem>(`/buffer/items/${itemId}/status`, {
    method: 'PUT',
    payload: { status },
  })
}

export function planBufferItem(
  itemId: string,
  scope: ReviewScope,
  vaultRoot: string,
): Promise<ReviewPlanResponse> {
  return requestJson<ReviewPlanResponse>(`/buffer/items/${itemId}/plan`, {
    payload: {
      scope,
      vault_root: vaultRoot,
    },
  })
}

export function getVaultTree(vaultRoot?: string): Promise<VaultTreeNode> {
  const query = vaultRoot ? `?vault_root=${encodeURIComponent(vaultRoot)}` : ''
  return requestJson<VaultTreeNode>(`/vault-map/tree${query}`, { method: 'GET' })
}

export function getScopedMap(vaultRoot: string, scope: ReviewScope): Promise<ScopedKnowledgeMap> {
  return requestJson<ScopedKnowledgeMap>('/vault-map/scoped', {
    payload: {
      vault_root: vaultRoot,
      scope,
    },
  })
}
