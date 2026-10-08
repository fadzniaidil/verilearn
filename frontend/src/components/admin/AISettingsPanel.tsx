import { useEffect, useState, type FormEvent } from 'react'

import {
  fetchAIProviderSettings,
  saveAIProviderSettings,
  testAIProviderConnection,
  type AIProviderSettings,
} from '../../api/admin'

/**
 * AI provider setup.
 *
 * There is one provider — the locally installed Claude Code CLI — so this screen
 * has no provider picker and no API key field. It authenticates through the
 * CLI's own signed-in session, which means the application stores no AI
 * credential at all, and also means the check only runs where `claude` is
 * installed and signed in for the process serving the backend.
 */
/** What each CLI is offered in the Model select.
 *
 * A fixed list rather than free text, so an administrator cannot mistype a
 * model name and only discover it when a student's draft fails to be checked.
 * The cost is that the list goes stale as new models ship, which is why a value
 * already stored is always kept as an option - upgrading the app must never
 * silently switch a deployment to a different model.
 */
const MODEL_OPTIONS: Record<string, { value: string; label: string }[]> = {
  claude_cli: [
    { value: 'claude-fable-5-1', label: 'claude-fable-5-1 — most capable' },
    { value: 'claude-opus-5-5', label: 'claude-opus-5-5 — deep reasoning' },
    { value: 'claude-sonnet-5-5', label: 'claude-sonnet-5-5 — balanced' },
    { value: 'claude-haiku-4-5-20251001', label: 'claude-haiku-4-5 — fast and affordable' },
  ],
  // Taken from `codex` itself (~/.codex/models_cache.json, the listed models in
  // its Select Model order), not guessed. An earlier list of plausible-looking
  // names was rejected with a 400 on every one: Codex model names are
  // account-scoped and do not follow the API's.
  codex_cli: [
    // Blank means "omit --model", so Codex uses its own configured model. Still
    // the safest choice: it is by definition one this account can use.
    { value: '', label: 'Codex default (from ~/.codex/config.toml)' },
    { value: 'gpt-6-astra', label: 'gpt-6-astra — frontier, most demanding work' },
    { value: 'gpt-6-sol', label: 'gpt-6-sol — everyday workhorse' },
    { value: 'gpt-6-luna', label: 'gpt-6-luna — fast and affordable' },
    { value: 'gpt-5.6-sol', label: 'gpt-5.6-sol — older, complex work' },
    { value: 'gpt-5.6-terra', label: 'gpt-5.6-terra — older, balanced' },
    { value: 'gpt-5.6-luna', label: 'gpt-5.6-luna — older, fast' },
    { value: 'gpt-5.5', label: 'gpt-5.5 — legacy' },
  ],
}

function modelOptions(provider: string, current: string) {
  const options = MODEL_OPTIONS[provider] ?? []
  if (options.some((option) => option.value === current)) return options
  // A stored value this build does not know about. Shown rather than dropped,
  // so opening the page never quietly rewrites what the deployment is running.
  return [{ value: current, label: `${current || '(blank)'} \u2014 current` }, ...options]
}

export function AISettingsPanel() {
  const [settings, setSettings] = useState<AIProviderSettings | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    void fetchAIProviderSettings()
      .then(setSettings)
      .catch((error: unknown) =>
        setMessage(error instanceof Error ? error.message : 'Could not load AI settings'),
      )
  }, [])

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!settings) return
    setBusy(true)
    setMessage(null)
    try {
      const updated = await saveAIProviderSettings({
        provider: settings.provider,
        model: settings.model,
        enabled: settings.enabled,
      })
      setSettings(updated)
      setMessage('AI settings saved.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Could not save AI settings')
    } finally {
      setBusy(false)
    }
  }

  async function testConnection() {
    if (!settings) return
    setBusy(true)
    setMessage(
      `Asking the local ${settings.provider === 'codex_cli' ? 'Codex' : 'Claude Code'} CLI to respond…`,
    )
    try {
      const updated = await saveAIProviderSettings({
        provider: settings.provider,
        model: settings.model,
        enabled: settings.enabled,
      })
      setSettings(updated)
      const result = await testAIProviderConnection()
      setMessage(result.message)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Connection test failed')
    } finally {
      setBusy(false)
    }
  }

  if (!settings) {
    return (
      <div className="card">
        <div className="card-body">
          <p className="mb-0">{message ?? 'Loading AI settings…'}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="card mt-4">
      <div className="card-header pb-0">
        <h5>AI verification setup</h5>
        <p className="text-sm text-secondary mb-0">
          Powers the reference fabrication check and claim–evidence analysis. Human review
          remains mandatory for uncertain, conflicting, or flagged results.
        </p>
      </div>
      <div className="card-body">
        <form onSubmit={save}>
          <div className="row g-3">
            <div className="col-md-6">
              <label className="form-label" htmlFor="ai-provider">
                Provider
              </label>
              <select
                id="ai-provider"
                className="form-control"
                value={settings.provider}
                onChange={(event) => {
                  const provider = event.target.value as AIProviderSettings['provider']
                  // Restore the model remembered for the provider being switched
                  // to. Carrying the current one across would hand Codex a name
                  // like "claude-sonnet-5", which fails at the next verification
                  // run rather than here.
                  setSettings({
                    ...settings,
                    provider,
                    model: settings.models?.[provider] ?? '',
                  })
                }}
              >
                <option value="claude_cli">Local Claude Code CLI</option>
                <option value="codex_cli">Local Codex CLI</option>
              </select>
              <p className="text-xs text-secondary mt-1 mb-0">
                No API key: each CLI uses its own signed-in session.
              </p>
            </div>
            <div className="col-md-6">
              <label className="form-label" htmlFor="ai-model">
                Model
              </label>
              <select
                id="ai-model"
                className="form-control"
                value={settings.model}
                onChange={(event) => setSettings({ ...settings, model: event.target.value })}
              >
                {modelOptions(settings.provider, settings.model).map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              <p className="text-xs text-secondary mt-1 mb-0">
                {settings.provider === 'codex_cli'
                  ? // Availability is account-scoped: on this machine every named
                    // model was rejected with a 400 while the account's own
                    // configured default worked. So the default is the safe pick
                    // and Test connection is the only real proof.
                    'Which models a Codex account may use varies. The default reads ~/.codex/config.toml and always works; test the connection after choosing another.'
                  : 'Test the connection after changing it \u2014 the name is only checked when a run happens.'}
              </p>
            </div>
          </div>

          <div className="form-check form-switch mt-3">
            <input
              className="form-check-input"
              type="checkbox"
              checked={settings.enabled}
              onChange={(event) => setSettings({ ...settings, enabled: event.target.checked })}
              id="ai-enabled"
            />
            <label className="form-check-label" htmlFor="ai-enabled">
              Enable AI verification
            </label>
          </div>

          <div className="alert alert-warning mt-3 mb-0">
            The CLI runs on the machine hosting the backend and needs{' '}
            <code>{settings.provider === 'codex_cli' ? 'codex' : 'claude'}</code> installed
            and signed in <em>there</em>, not on your own machine. On a host without it, AI
            verification reports itself unavailable rather than passing unchecked references
            as clean. Intended for development and demos.
          </div>

          <p className="text-xs text-secondary mt-3 mb-0">
            Only bounded claims, reference metadata, and excerpts retrieved from ingested papers
            are sent. Thesis body text is never transmitted.
          </p>

          {message && <div className="alert alert-info mt-3 mb-0">{message}</div>}

          <div className="d-flex gap-2 mt-3">
            <button className="btn btn-dark mb-0" disabled={busy} type="submit">
              {busy ? 'Working…' : 'Save settings'}
            </button>
            <button
              className="btn btn-outline-dark mb-0"
              disabled={busy}
              type="button"
              onClick={testConnection}
            >
              Test connection
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
