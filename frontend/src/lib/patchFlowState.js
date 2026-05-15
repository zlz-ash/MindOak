export function isPatchApplied(applyLog, targetNote) {
  return applyLog.some((entry) => entry.title === targetNote && entry.result?.applied)
}

export function getNextKnowledgeSelection(knowledgePatches, applyLog) {
  const nextIndex = knowledgePatches.findIndex((patch) => !isPatchApplied(applyLog, patch.target_note))
  return nextIndex === -1 ? null : nextIndex
}
