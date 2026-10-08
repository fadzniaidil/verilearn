/** Turn a failed response into a message a person can read.
 *
 * FastAPI returns `{"detail": "..."}`, and `response.text()` surfaces that raw
 * JSON straight into the UI — so a supervisor who needs to be told "run analysis
 * on the current version first" was shown the braces and the key name too.
 *
 * Falls back to the raw body, then to the status code, so an error is never
 * swallowed into an empty string. */
export async function readApiError(response: Response, fallback?: string): Promise<string> {
  const body = await response.text()
  if (body) {
    try {
      const parsed = JSON.parse(body) as { detail?: unknown }
      if (typeof parsed.detail === 'string' && parsed.detail) {
        return parsed.detail
      }
      // Pydantic validation errors arrive as a list of objects; join their messages.
      if (Array.isArray(parsed.detail)) {
        const messages = parsed.detail
          .map((item) => (item as { msg?: unknown })?.msg)
          .filter((msg): msg is string => typeof msg === 'string')
        if (messages.length) return messages.join('; ')
      }
    } catch {
      // Not JSON — the raw body is the best available message.
    }
    return body
  }
  return fallback ?? `Request failed with status ${response.status}`
}
