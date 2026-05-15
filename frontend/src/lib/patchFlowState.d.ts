import type { ApplyResult, PatchCandidate } from '../types'

export type ApplyLogEntry = {
  title: string
  reason: string
  type: 'source' | 'knowledge'
  result: ApplyResult
}

export declare function isPatchApplied(applyLog: ApplyLogEntry[], targetNote: string): boolean
export declare function getNextKnowledgeSelection(
  knowledgePatches: PatchCandidate[],
  applyLog: ApplyLogEntry[],
): number | null
