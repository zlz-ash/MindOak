type LogPayload = Record<string, unknown>

function serialize(payload?: LogPayload): string {
  if (!payload) return ''
  try {
    return JSON.stringify(payload)
  } catch {
    return '[unserializable payload]'
  }
}

export function logInfo(message: string, payload?: LogPayload) {
  if (import.meta.env.DEV) {
    console.info(`[ash-frontend] ${message}`, serialize(payload))
  }
}

export function logWarn(message: string, payload?: LogPayload) {
  console.warn(`[ash-frontend] ${message}`, serialize(payload))
}

export function logError(message: string, payload?: LogPayload) {
  console.error(`[ash-frontend] ${message}`, serialize(payload))
}
