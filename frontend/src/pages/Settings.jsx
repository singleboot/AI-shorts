import React, { useState, useEffect } from 'react';
import { Youtube, Save, CheckCircle, XCircle, Cpu, Box, Layers, Sparkles, FolderOpen, Link as LinkIcon, Unlink } from 'lucide-react';
import api from '../api/client';

function SettingsPage() {
  const [settings, setSettings] = useState({});
  const [youtubeStatus, setYoutubeStatus] = useState('unknown');
  const [comfyuiStatus, setComfyuiStatus] = useState({ status: 'unknown' });
  const [models, setModels] = useState({ checkpoints: [], loras: [], styles: [], models_linked: false, external_models_dir: '' });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [externalPath, setExternalPath] = useState('');
  const [linking, setLinking] = useState(false);

  useEffect(() => {
    loadSettings();
    checkStatuses();
    loadModels();
  }, []);

  const loadSettings = async () => {
    try {
      const res = await api.get('/settings/');
      setSettings(res.data);
      if (res.data.external_models_dir) {
        setExternalPath(res.data.external_models_dir);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const checkStatuses = async () => {
    try {
      const [ytRes, cfRes] = await Promise.all([
        api.get('/settings/youtube/status').catch(() => ({ data: { status: 'error' } })),
        api.get('/settings/comfyui/status').catch(() => ({ data: { status: 'disconnected' } }))
      ]);
      setYoutubeStatus(ytRes.data.status);
      setComfyuiStatus(cfRes.data);
    } catch (e) {
      console.error(e);
    }
  };

  const loadModels = async () => {
    try {
      const res = await api.get('/settings/comfyui/models');
      if (res.data.status === 'success') {
        setModels({
          checkpoints: res.data.checkpoints || [],
          loras: res.data.loras || [],
          styles: res.data.styles || [],
          models_linked: res.data.models_linked || false,
          external_models_dir: res.data.external_models_dir || ''
        });
      }
    } catch (e) {
      console.error(e);
    }
  };

  const linkModels = async () => {
    if (!externalPath) {
      alert('Please enter the path to your ComfyUI models folder');
      return;
    }
    setLinking(true);
    try {
      const res = await api.post('/settings/comfyui/link-models', { external_models_dir: externalPath });
      if (res.data.status === 'success') {
        setMessage('Models linked successfully! Restart the app to apply changes.');
        loadModels();
      } else {
        alert('Failed to link: ' + res.data.message);
      }
    } catch (e) {
      alert('Error: ' + e.message);
    } finally {
      setLinking(false);
    }
  };

  const saveSettings = async () => {
    setSaving(true);
    try {
      await api.put('/settings/', settings);
      setMessage('Settings saved successfully!');
      setTimeout(() => setMessage(''), 3000);
    } catch (e) {
      setMessage('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  const startYoutubeAuth = async () => {
    try {
      const res = await api.post('/settings/youtube/auth');
      if (res.data.status === 'needs_auth') {
        window.open(res.data.auth_url, '_blank');
        alert('Please complete YouTube authentication in the popup window, then paste the auth code here.');
        const code = prompt('Enter the auth code from the redirect URL:');
        if (code) {
          const complete = await api.post('/settings/youtube/auth', { code });
          if (complete.data.status === 'success') {
            setYoutubeStatus('authenticated');
            alert('YouTube connected successfully!');
          }
        }
      } else {
        setYoutubeStatus('authenticated');
      }
    } catch (e) {
      alert('Auth failed: ' + e.message);
    }
  };

  const revokeYoutube = async () => {
    try {
      await api.post('/settings/youtube/revoke');
      setYoutubeStatus('not_authenticated');
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="p-8 max-w-4xl">
      <h2 className="text-3xl font-bold mb-8">Settings</h2>

      {message && (
        <div className="mb-6 p-4 bg-green-500/10 border border-green-500/20 rounded-lg text-green-600">
          {message}
        </div>
      )}

      {/* YouTube Integration */}
      <div className="bg-card border border-border rounded-xl p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <Youtube className="h-6 w-6 text-red-600" />
            <h3 className="text-lg font-semibold">YouTube Integration</h3>
          </div>
          <div className="flex items-center gap-2">
            {youtubeStatus === 'authenticated' ? (
              <span className="flex items-center gap-1 text-sm text-green-600">
                <CheckCircle className="h-4 w-4" /> Connected
              </span>
            ) : (
              <span className="flex items-center gap-1 text-sm text-gray-500">
                <XCircle className="h-4 w-4" /> Not Connected
              </span>
            )}
          </div>
        </div>
        
        <p className="text-sm text-muted-foreground mb-4">
          Connect your YouTube channel to enable automatic uploads and scheduling.
        </p>
        
        <div className="flex gap-3">
          {youtubeStatus !== 'authenticated' ? (
            <button
              onClick={startYoutubeAuth}
              className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
            >
              <Youtube className="h-4 w-4" />
              Connect YouTube
            </button>
          ) : (
            <button
              onClick={revokeYoutube}
              className="flex items-center gap-2 px-4 py-2 border border-border rounded-lg hover:bg-accent"
            >
              <XCircle className="h-4 w-4" />
              Disconnect
            </button>
          )}
        </div>
      </div>

      {/* Built-in ComfyUI / AI Models */}
      <div className="bg-card border border-border rounded-xl p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <Cpu className="h-6 w-6 text-primary" />
            <h3 className="text-lg font-semibold">AI Models (Built-in ComfyUI)</h3>
          </div>
          <div className="flex items-center gap-2">
            {comfyuiStatus.status === 'connected' ? (
              <span className="flex items-center gap-1 text-sm text-green-600">
                <CheckCircle className="h-4 w-4" /> Running
              </span>
            ) : (
              <span className="flex items-center gap-1 text-sm text-orange-500">
                <XCircle className="h-4 w-4" /> {comfyuiStatus.message || 'Not Running'}
              </span>
            )}
          </div>
        </div>

        {/* Models Link Status */}
        <div className={`p-4 rounded-xl mb-4 ${models.models_linked ? 'bg-green-500/10 border border-green-500/20' : 'bg-muted'}`}>
          <div className="flex items-center gap-2 mb-2">
            {models.models_linked ? <LinkIcon className="h-4 w-4 text-green-600" /> : <Unlink className="h-4 w-4 text-muted-foreground" />}
            <span className="text-sm font-medium">
              {models.models_linked ? 'Models Linked' : 'Using Default Model Path'}
            </span>
          </div>
          {models.models_linked && (
            <p className="text-xs text-muted-foreground">
              Source: {models.external_models_dir}
            </p>
          )}
        </div>

        {/* Link Models Form */}
        <div className="space-y-3 mb-6">
          <label className="block text-sm font-medium">Link Existing ComfyUI Models</label>
          <div className="flex gap-2">
            <input
              type="text"
              value={externalPath}
              onChange={(e) => setExternalPath(e.target.value)}
              placeholder="e.g., F:\ComfyUI\models"
              className="flex-1 px-4 py-2 border border-border rounded-lg bg-background"
            />
            <button
              onClick={linkModels}
              disabled={linking}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50"
            >
              {linking ? 'Linking...' : 'Link Models'}
            </button>
          </div>
          <p className="text-xs text-muted-foreground">
            Enter the path to your existing ComfyUI models folder to use them instead of downloading duplicates.
            Example: F:\001 Comfyui Easy installer\ComfyUI-Easy-Install\ComfyUI-Easy-Install\ComfyUI\models
          </p>
        </div>

        <div className="space-y-6">
          {/* Checkpoints */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Box className="h-4 w-4 text-muted-foreground" />
              <label className="text-sm font-medium">Installed Checkpoints ({models.checkpoints.length})</label>
            </div>
            <div className="flex flex-wrap gap-2 max-h-32 overflow-y-auto">
              {models.checkpoints.length === 0 && (
                <span className="text-sm text-muted-foreground">No checkpoints found.</span>
              )}
              {models.checkpoints.slice(0, 20).map((ckpt) => (
                <span key={ckpt} className="px-3 py-1 bg-primary/10 text-primary rounded-full text-xs">
                  {ckpt}
                </span>
              ))}
              {models.checkpoints.length > 20 && (
                <span className="px-3 py-1 bg-muted rounded-full text-xs">+{models.checkpoints.length - 20} more</span>
              )}
            </div>
          </div>

          {/* LoRAs */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Layers className="h-4 w-4 text-muted-foreground" />
              <label className="text-sm font-medium">Installed LoRAs ({models.loras.length})</label>
            </div>
            <div className="flex flex-wrap gap-2 max-h-32 overflow-y-auto">
              {models.loras.length === 0 && (
                <span className="text-sm text-muted-foreground">No LoRAs found.</span>
              )}
              {models.loras.slice(0, 20).map((lora) => (
                <span key={lora} className="px-3 py-1 bg-secondary rounded-full text-xs">
                  {lora}
                </span>
              ))}
              {models.loras.length > 20 && (
                <span className="px-3 py-1 bg-muted rounded-full text-xs">+{models.loras.length - 20} more</span>
              )}
            </div>
          </div>

          {/* Style Availability */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="h-4 w-4 text-muted-foreground" />
              <label className="text-sm font-medium">Style Presets</label>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
              {models.styles.map((style) => (
                <div 
                  key={style.id}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
                    style.available ? 'bg-green-500/10 text-green-700' : 'bg-muted text-muted-foreground'
                  }`}
                >
                  <div className={`w-2 h-2 rounded-full ${style.available ? 'bg-green-500' : 'bg-gray-400'}`} />
                  {style.name}
                  {style.available && <span className="text-xs ml-auto">Ready</span>}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* External Services */}
      <div className="bg-card border border-border rounded-xl p-6 mb-6">
        <h3 className="text-lg font-semibold mb-4">External Services</h3>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">Ollama Host</label>
            <input
              type="text"
              value={settings.ollama_host || 'http://localhost:11434'}
              onChange={(e) => setSettings({ ...settings, ollama_host: e.target.value })}
              className="w-full px-4 py-2 border border-border rounded-lg bg-background"
            />
            <p className="text-xs text-muted-foreground mt-1">Local LLM server for script generation</p>
          </div>
          
          <div>
            <label className="block text-sm font-medium mb-2">Pixabay API Key</label>
            <input
              type="password"
              value={settings.pixabay_api_key || ''}
              onChange={(e) => setSettings({ ...settings, pixabay_api_key: e.target.value })}
              placeholder="Optional - get free key from pixabay.com"
              className="w-full px-4 py-2 border border-border rounded-lg bg-background"
            />
            <p className="text-xs text-muted-foreground mt-1">
              Optional. Improves stock footage results. Free at pixabay.com/api/docs
            </p>
          </div>
        </div>
      </div>

      {/* Save */}
      <div className="flex justify-end">
        <button
          onClick={saveSettings}
          disabled={saving}
          className="flex items-center gap-2 px-6 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Settings'}
        </button>
      </div>
    </div>
  );
}

export default SettingsPage;
