import React, { useState, useEffect } from 'react';
import { Youtube, Save, CheckCircle, XCircle, Cpu, Box, Layers, Sparkles } from 'lucide-react';
import api from '../api/client';

function SettingsPage() {
  const [settings, setSettings] = useState({});
  const [youtubeStatus, setYoutubeStatus] = useState('unknown');
  const [comfyuiStatus, setComfyuiStatus] = useState({ status: 'unknown' });
  const [models, setModels] = useState({ checkpoints: [], loras: [], styles: [] });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    loadSettings();
    checkStatuses();
    loadModels();
  }, []);

  const loadSettings = async () => {
    try {
      const res = await api.get('/settings/');
      setSettings(res.data);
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
          styles: res.data.styles || []
        });
      }
    } catch (e) {
      console.error(e);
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

        <div className="space-y-6">
          {/* Checkpoints */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Box className="h-4 w-4 text-muted-foreground" />
              <label className="text-sm font-medium">Installed Checkpoints</label>
            </div>
            <div className="flex flex-wrap gap-2">
              {models.checkpoints.length === 0 && (
                <span className="text-sm text-muted-foreground">No checkpoints found. Run Install to download models.</span>
              )}
              {models.checkpoints.map((ckpt) => (
                <span key={ckpt} className="px-3 py-1 bg-primary/10 text-primary rounded-full text-xs">
                  {ckpt}
                </span>
              ))}
            </div>
          </div>

          {/* LoRAs */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Layers className="h-4 w-4 text-muted-foreground" />
              <label className="text-sm font-medium">Installed LoRAs</label>
            </div>
            <div className="flex flex-wrap gap-2">
              {models.loras.length === 0 && (
                <span className="text-sm text-muted-foreground">No LoRAs found. Add .safetensors files to ComfyUI/models/loras/</span>
              )}
              {models.loras.map((lora) => (
                <span key={lora} className="px-3 py-1 bg-secondary rounded-full text-xs">
                  {lora}
                </span>
              ))}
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

          <p className="text-xs text-muted-foreground">
            ComfyUI is bundled with this app. Models are stored in <code>backend/comfyui/ComfyUI/models/</code>.
            Restart the app via Pinokio to pick up newly added models.
          </p>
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
