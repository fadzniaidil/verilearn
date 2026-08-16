import { useEffect, useState, type FormEvent } from 'react'

import {
  fetchAIProviderSettings,
  saveAIProviderSettings,
  testAIProviderConnection,
  type AIProviderSettings,
} from '../../api/admin'

type AIProvider = 'openai' | 'anthropic' | 'ollama'

const defaults: Record<AIProvider, string> = {
  openai: 'gpt-5-mini',
  anthropic: 'claude-sonnet-4-20250514',
  ollama: 'gpt-oss:120b',
}

export function AISettingsPanel() {
  const [settings, setSettings] = useState<AIProviderSettings | null>(null)
  const [apiKey, setApiKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    void fetchAIProviderSettings()
      .then(setSettings)
      .catch((error: unknown) => setMessage(error instanceof Error ? error.message : 'Could not load AI settings'))
  }, [])

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!settings) return
    setBusy(true); setMessage(null)
    try {
      const updated = await saveAIProviderSettings({
        provider: settings.provider, model: settings.model, enabled: settings.enabled,
        ...(apiKey ? { api_key: apiKey } : {}),
      })
      setSettings(updated); setApiKey(''); setMessage('AI settings saved. The API key is never returned to the browser.')
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not save AI settings') }
    finally { setBusy(false) }
  }

  async function testConnection() {
    setBusy(true); setMessage(null)
    try {
      if (!settings) return
      const updated = await saveAIProviderSettings({
        provider: settings.provider,
        model: settings.model,
        enabled: settings.enabled,
        ...(apiKey ? { api_key: apiKey } : {}),
      })
      setSettings(updated)
      setApiKey('')
      const result = await testAIProviderConnection()
      setMessage(result.message)
    }
    catch (error) { setMessage(error instanceof Error ? error.message : 'Connection test failed') }
    finally { setBusy(false) }
  }

  if (!settings) return <div className="card"><div className="card-body"><p className="mb-0">{message ?? 'Loading AI settings…'}</p></div></div>

  return (
    <div className="card mt-4">
      <div className="card-header pb-0"><h5>AI provider setup</h5><p className="text-sm text-secondary mb-0">Configure optional claim–evidence analysis. Human review remains mandatory for uncertain or conflicting results.</p></div>
      <div className="card-body">
        <form onSubmit={save}>
          <div className="row g-3">
            <div className="col-md-4"><label className="form-label">Provider</label><select className="form-select" value={settings.provider} onChange={(e) => { const provider = e.target.value as AIProvider; setSettings({ ...settings, provider, model: defaults[provider] }) }}><option value="openai">OpenAI</option><option value="anthropic">Anthropic Claude</option><option value="ollama">Ollama Cloud</option></select></div>
            <div className="col-md-4"><label className="form-label">Model</label><input className="form-control" value={settings.model} onChange={(e) => setSettings({ ...settings, model: e.target.value })} required /></div>
            <div className="col-md-4"><label className="form-label">API key</label><input className="form-control" type="password" autoComplete="new-password" placeholder={settings.api_key_configured ? 'Configured — enter to replace' : 'Enter provider API key'} value={apiKey} onChange={(e) => setApiKey(e.target.value)} /></div>
          </div>
          <div className="form-check form-switch mt-3"><input className="form-check-input" type="checkbox" checked={settings.enabled} onChange={(e) => setSettings({ ...settings, enabled: e.target.checked })} id="ai-enabled" /><label className="form-check-label" htmlFor="ai-enabled">Enable AI claim analysis</label></div>
          {!settings.encryption_configured && <div className="alert alert-warning mt-3 mb-0">Set <code>AI_SETTINGS_ENCRYPTION_KEY</code> on the backend before saving an API key.</div>}
          <p className="text-xs text-secondary mt-3 mb-0">Key status: {settings.api_key_configured ? 'configured' : 'not configured'}. Only bounded claims and excerpts retrieved from ingested papers are sent.</p>
          {message && <div className="alert alert-info mt-3 mb-0">{message}</div>}
          <div className="d-flex gap-2 mt-3"><button className="btn btn-dark mb-0" disabled={busy} type="submit">{busy ? 'Working…' : 'Save settings'}</button><button className="btn btn-outline-dark mb-0" disabled={busy || !settings.api_key_configured} type="button" onClick={testConnection}>Test connection</button></div>
        </form>
      </div>
    </div>
  )
}
