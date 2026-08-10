import React, { useEffect, useState } from 'react';
import { Brain, Database, Globe, Info, Mic, RefreshCw, Save, Settings, Shield } from 'lucide-react';
import toast from 'react-hot-toast';
import { adminAPI } from '../services/api';

const Field = ({ label, value, onChange, type = 'text', min, max, disabled = false }) => (
  <label className="block">
    <span className="mb-2 block text-sm font-medium text-gray-700">{label}</span>
    <input className="input-field disabled:cursor-not-allowed disabled:bg-gray-100" type={type} value={value ?? ''} min={min} max={max} disabled={disabled}
      onChange={(event) => onChange(type === 'number' ? Number(event.target.value) : event.target.value)} />
  </label>
);

const SettingsPage = () => {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('general');

  const loadSettings = async () => {
    setLoading(true);
    try {
      const response = await adminAPI.getSettings();
      setSettings(response.data.settings);
    } catch (error) {
      toast.error('Impossible de charger les paramètres');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadSettings(); }, []);

  const change = (section, key, value) => {
    setSettings(current => ({
      ...current,
      [section]: { ...current[section], [key]: value }
    }));
  };

  const save = async () => {
    setSaving(true);
    try {
      const response = await adminAPI.updateSettings(settings);
      setSettings(response.data.settings);
      toast.success('Paramètres enregistrés et appliqués');
    } catch (error) {
      toast.error(error.response?.data?.error || 'Échec de la sauvegarde');
    } finally {
      setSaving(false);
    }
  };

  if (loading || !settings) {
    return <div className="flex h-96 items-center justify-center"><RefreshCw className="animate-spin" size={32} /></div>;
  }

  const tabs = [
    { id: 'general', icon: Settings, label: 'Général' },
    { id: 'llm', icon: Brain, label: 'LLM' },
    { id: 'database', icon: Database, label: 'Base de données' },
    { id: 'voice', icon: Mic, label: 'Voix' },
    { id: 'security', icon: Shield, label: 'Sécurité' }
  ];

  const Section = ({ icon: Icon, title, description, children }) => (
    <section className="card">
      <header className="mb-6 flex items-start gap-4">
        <div className="rounded-lg bg-tt-blue p-2"><Icon size={20} className="text-white" /></div>
        <div><h2 className="text-lg font-semibold">{title}</h2><p className="mt-1 text-sm text-gray-600">{description}</p></div>
      </header>
      <div className="space-y-4">{children}</div>
    </section>
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Paramètres</h1>
          <p className="mt-1 text-gray-600">Configuration de l'application TounBot B2B</p>
        </div>
        <div className="flex gap-3">
          <button onClick={loadSettings} className="flex items-center gap-2 rounded-lg bg-gray-200 px-4 py-2 hover:bg-gray-300">
            <RefreshCw size={18} /> Actualiser
          </button>
          <button onClick={save} disabled={saving} className="btn-primary flex items-center gap-2 disabled:opacity-50">
            {saving ? <RefreshCw className="animate-spin" size={18} /> : <Save size={18} />}
            Sauvegarder
          </button>
        </div>
      </div>

      <div className="flex space-x-1 overflow-x-auto rounded-lg bg-gray-100 p-1">
        {tabs.map(({ id, icon: Icon, label }) => (
          <button key={id} onClick={() => setActiveTab(id)}
            className={`flex items-center gap-2 whitespace-nowrap rounded-lg px-4 py-2 transition-all ${activeTab === id ? 'bg-white font-medium text-tt-red shadow' : 'text-gray-600 hover:bg-gray-200'}`}>
            <Icon size={18} />{label}
          </button>
        ))}
      </div>

      {activeTab === 'general' && (
        <div className="space-y-6">
        <Section icon={Globe} title="Tunisie Telecom" description="Coordonnées affichées et utilisées par le chatbot">
          <Field label="Numéro du support" value={settings.tunisietelecom.support_number}
            onChange={(value) => change('tunisietelecom', 'support_number', value)} />
          <Field label="Site officiel" value={settings.tunisietelecom.website}
            onChange={(value) => change('tunisietelecom', 'website', value)} />
          <Field label="Espace entreprises" value={settings.tunisietelecom.business_url}
            onChange={(value) => change('tunisietelecom', 'business_url', value)} />
        </Section>
        <Section icon={Settings} title="Accueil du chatbot" description="Contenu affiché aux visiteurs avant leur première question">
          <Field label="Message d'accueil" value={settings.ui.welcome_message}
            onChange={(value) => change('ui', 'welcome_message', value)} />
          <Field label="Description" value={settings.ui.welcome_description}
            onChange={(value) => change('ui', 'welcome_description', value)} />
          <Field label="Suggestions (séparées par |)" value={settings.ui.suggested_prompts.join(' | ')}
            onChange={(value) => change('ui', 'suggested_prompts', value.split('|').map(item => item.trim()).filter(Boolean))} />
        </Section>
        </div>
      )}

      {activeTab === 'llm' && <div className="space-y-6">
        <Section icon={Brain} title="Configuration LLM" description="Paramètres du modèle de langage">
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-gray-700">Fournisseur</span>
            <select className="input-field" value={settings.llm.provider}
              onChange={(event) => change('llm', 'provider', event.target.value)}>
              <option value="groq">Groq</option>
              <option value="openai">OpenAI</option>
              <option value="fallback">Réponse de secours</option>
            </select>
          </label>
          <Field label="Modèle" value={settings.llm.model} onChange={(value) => change('llm', 'model', value)} />
        </Section>
        <Section icon={Brain} title="Système RAG" description="Configuration de la recherche documentaire">
          <Field label="Nombre de résultats RAG" type="number" min="1" max="20"
            value={settings.rag.top_k_results} onChange={(value) => change('rag', 'top_k_results', value)} />
        </Section>
      </div>}

      {activeTab === 'database' && (
        <Section icon={Database} title="Configuration MySQL" description="Connexion gérée par l'environnement Docker local">
          <Field label="Hôte" value="mysql" disabled onChange={() => {}} />
          <Field label="Port" value="3306" disabled onChange={() => {}} />
          <Field label="Base" value="tt_chatbot_b2b" disabled onChange={() => {}} />
          <div className="flex gap-2 rounded-lg border border-yellow-200 bg-yellow-50 p-3 text-sm text-yellow-800">
            <Info size={17} className="shrink-0" /> Ces valeurs d'infrastructure restent protégées pour éviter de couper la connexion du dashboard.
          </div>
        </Section>
      )}

      {activeTab === 'voice' && (
        <Section icon={Mic} title="Services vocaux" description="État de la configuration locale Whisper et XTTS">
          <label className="flex items-center gap-3">
            <input type="checkbox" checked={settings.voice.enabled}
              onChange={(event) => change('voice', 'enabled', event.target.checked)} />
            <span className="text-sm">Activer les fonctions vocales dans l'interface</span>
          </label>
          <label className="block">
            <span className="mb-2 block text-sm font-medium text-gray-700">Modèle Whisper</span>
            <select className="input-field" value={settings.voice.whisper_model}
              onChange={(event) => change('voice', 'whisper_model', event.target.value)}>
              <option value="small">Small</option><option value="medium">Medium</option><option value="large-v3">Large v3</option>
            </select>
          </label>
          <Field label="Durée maximale d'un enregistrement (secondes)" type="number" min="10" max="300"
            value={settings.voice.max_audio_seconds} onChange={(value) => change('voice', 'max_audio_seconds', value)} />
          <p className="text-sm text-gray-600">Le modèle utilisé par un worker déjà démarré sera rechargé à son prochain redémarrage.</p>
        </Section>
      )}

      {activeTab === 'security' && (
        <Section icon={Shield} title="Sécurité" description="Paramètres protégés de l'application">
          <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900">Les secrets, mots de passe et clés API ne sont jamais renvoyés au navigateur.</div>
          <p className="text-sm text-gray-600">Modifie les secrets dans <code>.env</code>, puis redémarre le backend.</p>
        </Section>
      )}

      <p className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900">
        Les champs modifiables sont enregistrés dans MySQL et utilisés dès la requête suivante.
      </p>
    </div>
  );
};

export default SettingsPage;
