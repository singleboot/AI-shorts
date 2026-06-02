import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, ChevronLeft, Check, Youtube, Globe, Sparkles, Type, Music, Subtitles, Calendar, Search } from 'lucide-react';
import api from '../api/client';

const STEPS = [
  { id: 'source', label: 'Source', icon: Search },
  { id: 'category', label: 'Category', icon: Sparkles },
  { id: 'visuals', label: 'Visuals', icon: Youtube },
  { id: 'audio', label: 'Audio', icon: Music },
  { id: 'captions', label: 'Captions', icon: Subtitles },
  { id: 'seo', label: 'SEO', icon: Type },
  { id: 'schedule', label: 'Schedule', icon: Calendar },
];

const CATEGORIES = {
  history: ['Explainer', 'Mystery', 'This Day That Year', 'For Children'],
  tech: ['AI News', 'Gadget Reviews', 'How It Works', 'Future Tech'],
  horror: ['Creepy Stories', 'Urban Legends', 'True Crime', 'Paranormal'],
  children_story: ['Fairy Tales', 'Educational', 'Bedtime Stories', 'Moral Stories'],
  ai: ['AI Explained', 'AI Tools', 'AI News', 'Future of AI'],
  general: ['Fun Facts', 'Top 10', 'Did You Know', 'Myth Busters']
};

const VISUAL_STYLES = {
  stock_footage: ['Cinematic', 'Documentary', 'Vibrant', 'Minimal'],
  ai_generated: []  // Now using style presets with LoRAs
};

const AI_STYLES = [
  { id: 'none', name: 'Default (No LoRA)', lora: null },
  { id: 'studio_ghibli', name: 'Studio Ghibli', lora: 'Studio_Ghibli.safetensors' },
  { id: 'cinematic', name: 'Cinematic', lora: 'Cinematic.safetensors' },
  { id: 'anime', name: 'Anime', lora: 'Anime.safetensors' },
  { id: 'realistic', name: 'Realistic', lora: 'Realistic.safetensors' },
  { id: 'cyberpunk', name: 'Cyberpunk', lora: 'Cyberpunk.safetensors' },
  { id: 'comic', name: 'Comic', lora: 'Comic.safetensors' },
  { id: 'horror', name: 'Horror', lora: 'Horror.safetensors' },
  { id: 'documentary', name: 'Documentary', lora: 'Documentary.safetensors' },
  { id: 'custom', name: 'Custom LoRA', lora: 'custom' },
];

const CAPTION_STYLES = [
  { id: 'standard', name: 'Standard', font: 'Arial-Bold', size: 48, color: '#FFFFFF', stroke: '#000000' },
  { id: 'bold_yellow', name: 'Bold Yellow', font: 'Impact', size: 52, color: '#FFD700', stroke: '#000000' },
  { id: 'red_alert', name: 'Red Alert', font: 'Impact', size: 52, color: '#FF0000', stroke: '#FFFFFF' },
  { id: 'minimal', name: 'Minimal', font: 'Helvetica', size: 40, color: '#FFFFFF', stroke: 'none' },
];

const BG_MUSIC_GENRES = ['Ambient', 'Upbeat', 'Epic', 'Lo-Fi', 'Corporate', 'Cinematic', 'None'];

function ProjectWizard() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    name: '',
    source_type: 'auto_research',
    source_value: '',
    category: 'history',
    subcategory: '',
    visual_type: 'stock_footage',
    visual_style: 'cinematic',
    ai_style: 'none',
    lora_strength: 0.8,
    custom_lora: '',
    voice_id: 'en-US-AriaNeural',
    language: 'en',
    music_genre: 'Ambient',
    caption_style: 'standard',
    title_template: '{topic} | Amazing Facts',
    description_template: 'Discover amazing facts about {topic}. Like and subscribe!',
    hashtag_count: 10,
    days: ['monday', 'wednesday', 'friday'],
    frequency: 1,
    times: ['09:00'],
    auto_generate: false,
  });

  const updateForm = (key, value) => {
    setForm(prev => ({ ...prev, [key]: value }));
  };

  const createProject = async () => {
    setLoading(true);
    try {
      await api.post('/projects/', {
        name: form.name || `${form.category} Shorts`,
        source_type: form.source_type,
        source_value: form.source_value,
        category: form.category,
        subcategory: form.subcategory,
        visual_type: form.visual_type,
        visual_settings: {
          style: form.visual_type === 'ai_generated' ? form.ai_style : form.visual_style,
          visual_type: form.visual_type,
          transitions: 'fade',
          total_duration: 45,
          ai_style: form.ai_style,
          lora_strength: form.lora_strength,
          custom_lora: form.custom_lora
        },
        audio_settings: {
          voice_id: form.voice_id,
          language: form.language,
          music_genre: form.music_genre,
          music_volume: 0.15,
          voice_volume: 1.0
        },
        caption_settings: {
          style: form.caption_style,
          ...(CAPTION_STYLES.find(c => c.id === form.caption_style) || {})
        },
        schedule_settings: {
          days: form.days,
          frequency: form.frequency,
          times: form.times,
          auto_generate: form.auto_generate
        },
        seo_settings: {
          title_template: form.title_template,
          description_template: form.description_template,
          hashtag_count: form.hashtag_count,
          auto_hashtags: true
        }
      });
      navigate('/');
    } catch (e) {
      alert('Failed to create project: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  const renderStep = () => {
    switch (STEPS[step].id) {
      case 'source':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Content Source</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[
                { id: 'auto_research', label: 'Auto Research', desc: 'AI finds trending topics daily', icon: Sparkles },
                { id: 'youtube_url', label: 'YouTube URL', desc: 'Summarize existing video', icon: Youtube },
                { id: 'web_url', label: 'Web URL', desc: 'Research from a webpage', icon: Globe },
                { id: 'topic', label: 'Fixed Topic', desc: 'Always create about one topic', icon: Type },
              ].map((opt) => {
                const Icon = opt.icon;
                return (
                  <button
                    key={opt.id}
                    onClick={() => updateForm('source_type', opt.id)}
                    className={`p-6 border rounded-xl text-left transition-all ${
                      form.source_type === opt.id
                        ? 'border-primary bg-primary/5 ring-2 ring-primary'
                        : 'border-border hover:border-primary/50'
                    }`}
                  >
                    <Icon className="h-8 w-8 mb-3 text-primary" />
                    <h4 className="font-semibold">{opt.label}</h4>
                    <p className="text-sm text-muted-foreground mt-1">{opt.desc}</p>
                  </button>
                );
              })}
            </div>
            {form.source_type !== 'auto_research' && (
              <div className="mt-4">
                <label className="block text-sm font-medium mb-2">
                  {form.source_type === 'youtube_url' ? 'YouTube URL' : form.source_type === 'web_url' ? 'Webpage URL' : 'Topic'}
                </label>
                <input
                  type="text"
                  value={form.source_value}
                  onChange={(e) => updateForm('source_value', e.target.value)}
                  placeholder={form.source_type === 'topic' ? 'e.g., Ancient Egypt Mysteries' : 'Paste URL here...'}
                  className="w-full px-4 py-2 border border-border rounded-lg bg-background"
                />
              </div>
            )}
            <div className="mt-4">
              <label className="block text-sm font-medium mb-2">Project Name</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => updateForm('name', e.target.value)}
                placeholder="My Shorts Project"
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              />
            </div>
          </div>
        );

      case 'category':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Category & Style</h3>
            <div>
              <label className="block text-sm font-medium mb-2">Category</label>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {Object.keys(CATEGORIES).map((cat) => (
                  <button
                    key={cat}
                    onClick={() => { updateForm('category', cat); updateForm('subcategory', ''); }}
                    className={`px-4 py-3 border rounded-lg capitalize text-sm font-medium transition-all ${
                      form.category === cat
                        ? 'border-primary bg-primary text-primary-foreground'
                        : 'border-border hover:border-primary/50'
                    }`}
                  >
                    {cat.replace('_', ' ')}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Subcategory</label>
              <div className="flex flex-wrap gap-2">
                {CATEGORIES[form.category]?.map((sub) => (
                  <button
                    key={sub}
                    onClick={() => updateForm('subcategory', sub)}
                    className={`px-4 py-2 border rounded-full text-sm transition-all ${
                      form.subcategory === sub
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border hover:border-primary/50'
                    }`}
                  >
                    {sub}
                  </button>
                ))}
              </div>
            </div>
          </div>
        );

      case 'visuals':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Visual Style</h3>
            <div className="grid grid-cols-2 gap-4">
              <button
                onClick={() => updateForm('visual_type', 'stock_footage')}
                className={`p-6 border rounded-xl transition-all ${
                  form.visual_type === 'stock_footage' ? 'border-primary bg-primary/5 ring-2 ring-primary' : 'border-border'
                }`}
              >
                <h4 className="font-semibold">Stock Footage</h4>
                <p className="text-sm text-muted-foreground">Free Pixabay videos & images</p>
              </button>
              <button
                onClick={() => updateForm('visual_type', 'ai_generated')}
                className={`p-6 border rounded-xl transition-all ${
                  form.visual_type === 'ai_generated' ? 'border-primary bg-primary/5 ring-2 ring-primary' : 'border-border'
                }`}
              >
                <h4 className="font-semibold">AI Generated</h4>
                <p className="text-sm text-muted-foreground">Z-Image Turbo + LoRAs</p>
              </button>
            </div>
            
            {form.visual_type === 'stock_footage' && (
              <div>
                <label className="block text-sm font-medium mb-2">Visual Style Preset</label>
                <div className="flex flex-wrap gap-2">
                  {VISUAL_STYLES[form.visual_type]?.map((style) => (
                    <button
                      key={style}
                      onClick={() => updateForm('visual_style', style.toLowerCase())}
                      className={`px-4 py-2 border rounded-lg text-sm transition-all ${
                        form.visual_style === style.toLowerCase()
                          ? 'border-primary bg-primary/10 text-primary'
                          : 'border-border hover:border-primary/50'
                      }`}
                    >
                      {style}
                    </button>
                  ))}
                </div>
              </div>
            )}
            
            {form.visual_type === 'ai_generated' && (
              <>
                <div>
                  <label className="block text-sm font-medium mb-2">AI Style / LoRA</label>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    {AI_STYLES.map((style) => (
                      <button
                        key={style.id}
                        onClick={() => updateForm('ai_style', style.id)}
                        className={`px-4 py-3 border rounded-lg text-sm transition-all ${
                          form.ai_style === style.id
                            ? 'border-primary bg-primary text-primary-foreground'
                            : 'border-border hover:border-primary/50'
                        }`}
                      >
                        {style.name}
                      </button>
                    ))}
                  </div>
                </div>
                
                {form.ai_style === 'custom' && (
                  <div>
                    <label className="block text-sm font-medium mb-2">Custom LoRA Filename</label>
                    <input
                      type="text"
                      value={form.custom_lora}
                      onChange={(e) => updateForm('custom_lora', e.target.value)}
                      placeholder="my_lora.safetensors"
                      className="w-full px-4 py-2 border border-border rounded-lg bg-background"
                    />
                    <p className="text-xs text-muted-foreground mt-1">
                      Place your .safetensors LoRA file in the ComfyUI models/loras folder
                    </p>
                  </div>
                )}
                
                {form.ai_style !== 'none' && form.ai_style !== 'custom' && (
                  <div className="p-4 bg-primary/5 border border-primary/20 rounded-xl">
                    <p className="text-sm">
                      {AI_STYLES.find(s => s.id === form.ai_style)?.lora} will be applied
                    </p>
                  </div>
                )}
                
                <div>
                  <label className="block text-sm font-medium mb-2">
                    LoRA Strength: {form.lora_strength}
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="1.5"
                    step="0.1"
                    value={form.lora_strength}
                    onChange={(e) => updateForm('lora_strength', parseFloat(e.target.value))}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-muted-foreground mt-1">
                    <span>Subtle (0.0)</span>
                    <span>Default (0.8)</span>
                    <span>Strong (1.5)</span>
                  </div>
                </div>
                
                <div className="p-4 bg-muted rounded-xl">
                  <h4 className="font-medium text-sm mb-2">Model Info</h4>
                  <p className="text-xs text-muted-foreground">
                    Using Z-Image Turbo (AuraFlow) with 8-step sampling at 1080x1920 resolution.
                    Generation time: ~10-30 seconds per image on modern GPUs.
                  </p>
                </div>
              </>
            )}
          </div>
        );

      case 'audio':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Audio Settings</h3>
            <div>
              <label className="block text-sm font-medium mb-2">Language</label>
              <select
                value={form.language}
                onChange={(e) => updateForm('language', e.target.value)}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              >
                <option value="en">English</option>
                <option value="es">Spanish</option>
                <option value="fr">French</option>
                <option value="de">German</option>
                <option value="hi">Hindi</option>
                <option value="ja">Japanese</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Voice Artist</label>
              <select
                value={form.voice_id}
                onChange={(e) => updateForm('voice_id', e.target.value)}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              >
                <option value="en-US-AriaNeural">Aria (Female, US)</option>
                <option value="en-US-GuyNeural">Guy (Male, US)</option>
                <option value="en-GB-SoniaNeural">Sonia (Female, UK)</option>
                <option value="en-GB-RyanNeural">Ryan (Male, UK)</option>
                <option value="en-IN-NeerjaNeural">Neerja (Female, India)</option>
                <option value="en-AU-NatashaNeural">Natasha (Female, AU)</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Background Music Genre</label>
              <div className="flex flex-wrap gap-2">
                {BG_MUSIC_GENRES.map((genre) => (
                  <button
                    key={genre}
                    onClick={() => updateForm('music_genre', genre)}
                    className={`px-4 py-2 border rounded-lg text-sm transition-all ${
                      form.music_genre === genre
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border hover:border-primary/50'
                    }`}
                  >
                    {genre}
                  </button>
                ))}
              </div>
            </div>
          </div>
        );

      case 'captions':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Caption Style</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {CAPTION_STYLES.map((style) => (
                <button
                  key={style.id}
                  onClick={() => updateForm('caption_style', style.id)}
                  className={`p-6 border rounded-xl text-left transition-all ${
                    form.caption_style === style.id
                      ? 'border-primary bg-primary/5 ring-2 ring-primary'
                      : 'border-border hover:border-primary/50'
                  }`}
                >
                  <h4 className="font-semibold" style={{ color: style.color, textShadow: style.stroke !== 'none' ? `2px 2px 0 ${style.stroke}` : 'none' }}>
                    {style.name}
                  </h4>
                  <p className="text-sm text-muted-foreground mt-1">
                    {style.font} • {style.size}px
                  </p>
                </button>
              ))}
            </div>
          </div>
        );

      case 'seo':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">SEO & Metadata</h3>
            <div>
              <label className="block text-sm font-medium mb-2">Title Template</label>
              <input
                type="text"
                value={form.title_template}
                onChange={(e) => updateForm('title_template', e.target.value)}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              />
              <p className="text-xs text-muted-foreground mt-1">Use {'{topic}'} as placeholder for the generated topic</p>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Description Template</label>
              <textarea
                value={form.description_template}
                onChange={(e) => updateForm('description_template', e.target.value)}
                rows={3}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Hashtag Count</label>
              <input
                type="number"
                min={5}
                max={30}
                value={form.hashtag_count}
                onChange={(e) => updateForm('hashtag_count', parseInt(e.target.value))}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              />
            </div>
          </div>
        );

      case 'schedule':
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-semibold">Publishing Schedule</h3>
            <div>
              <label className="block text-sm font-medium mb-2">Publishing Days</label>
              <div className="flex flex-wrap gap-2">
                {['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'].map((day) => (
                  <button
                    key={day}
                    onClick={() => {
                      const days = form.days.includes(day)
                        ? form.days.filter(d => d !== day)
                        : [...form.days, day];
                      updateForm('days', days);
                    }}
                    className={`px-4 py-2 border rounded-lg text-sm capitalize transition-all ${
                      form.days.includes(day)
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border hover:border-primary/50'
                    }`}
                  >
                    {day}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Frequency (per day)</label>
              <select
                value={form.frequency}
                onChange={(e) => updateForm('frequency', parseInt(e.target.value))}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              >
                {[1, 2, 3, 4].map(n => (
                  <option key={n} value={n}>{n} time{n > 1 ? 's' : ''} per day</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Upload Times</label>
              <input
                type="time"
                value={form.times[0]}
                onChange={(e) => updateForm('times', [e.target.value])}
                className="w-full px-4 py-2 border border-border rounded-lg bg-background"
              />
            </div>
            <div className="flex items-center gap-3 p-4 border border-border rounded-xl">
              <input
                type="checkbox"
                id="auto_generate"
                checked={form.auto_generate}
                onChange={(e) => updateForm('auto_generate', e.target.checked)}
                className="h-5 w-5"
              />
              <label htmlFor="auto_generate" className="text-sm font-medium cursor-pointer">
                Enable Auto-Generation (runs daily at midnight)
              </label>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="max-w-3xl mx-auto p-8">
      <h2 className="text-2xl font-bold mb-6">Create New Project</h2>

      {/* Stepper */}
      <div className="flex items-center justify-between mb-8">
        {STEPS.map((s, i) => {
          const Icon = s.icon;
          return (
            <div key={s.id} className="flex flex-col items-center">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center transition-all ${
                i <= step ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'
              }`}>
                {i < step ? <Check className="h-5 w-5" /> : <Icon className="h-5 w-5" />}
              </div>
              <span className={`text-xs mt-2 ${i <= step ? 'text-foreground font-medium' : 'text-muted-foreground'}`}>
                {s.label}
              </span>
            </div>
          );
        })}
      </div>

      {/* Step Content */}
      <div className="bg-card border border-border rounded-xl p-8">
        {renderStep()}
      </div>

      {/* Navigation */}
      <div className="flex justify-between mt-8">
        <button
          onClick={() => setStep(Math.max(0, step - 1))}
          disabled={step === 0}
          className="flex items-center gap-2 px-6 py-2 border border-border rounded-lg hover:bg-accent disabled:opacity-50"
        >
          <ChevronLeft className="h-4 w-4" />
          Back
        </button>
        
        {step < STEPS.length - 1 ? (
          <button
            onClick={() => setStep(step + 1)}
            className="flex items-center gap-2 px-6 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90"
          >
            Next
            <ChevronRight className="h-4 w-4" />
          </button>
        ) : (
          <button
            onClick={createProject}
            disabled={loading}
            className="flex items-center gap-2 px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? 'Creating...' : 'Create Project'}
            <Check className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
}

export default ProjectWizard;
