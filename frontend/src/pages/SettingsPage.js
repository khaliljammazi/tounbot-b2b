import React, { useState, useEffect } from 'react';
import {
  Settings,
  Save,
  RefreshCw,
  Database,
  Brain,
  Mic,
  Shield,
  Bell,
  Globe,
  User,
  Info
} from 'lucide-react';
import { adminAPI } from '../services/api';
import toast from 'react-hot-toast';

const SettingsPage = () => {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('general');

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const response = await adminAPI.getSettings();
      if (response.data.success) {
        setSettings(response.data.settings);
      }
    } catch (error) {
      toast.error('Erreur lors du chargement des paramètres');
      console.error('Error loading settings:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    setSaving(true);
    try {
      const response = await adminAPI.updateSettings(settings);
      if (response.data.success) {
        toast.success('Paramètres sauvegardés avec succès');
      }
    } catch (error) {
      toast.error('Erreur lors de la sauvegarde des paramètres');
      console.error('Error saving settings:', error);
    } finally {
      setSaving(false);
    }
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
  };

  const TabContent = ({ children, tab }) => {
    return activeTab === tab ? <div className="space-y-6">{children}</div> : null;
  };

  const SettingSection = ({ icon: Icon, title, description, children }) => (
    <div className="card">
      <div className="flex items-start space-x-4 mb-6">
        <div className="p-2 bg-tt-blue rounded-lg">
          <Icon size={20} className="text-white" />
        </div>
        <div>
          <h3 className="font-semibold text-lg">{title}</h3>
          {description && <p className="text-gray-600 text-sm mt-1">{description}</p>}
        </div>
      </div>
      {children}
    </div>
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <RefreshCw className="animate-spin" size={32} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Paramètres</h1>
          <p className="text-gray-600 mt-1">Configuration de l'application TounBot B2B</p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={loadSettings}
            className="flex items-center space-x-2 px-4 py-2 bg-gray-200 rounded-lg hover:bg-gray-300 transition-colors"
          >
            <RefreshCw size={18} />
            <span>Actualiser</span>
          </button>
          <button
            onClick={handleSaveSettings}
            disabled={saving}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {saving ? (
              <>
                <RefreshCw size={18} className="animate-spin" />
                <span>Sauvegarde...</span>
              </>
            ) : (
              <>
                <Save size={18} />
                <span>Sauvegarder</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex space-x-1 bg-gray-100 rounded-lg p-1">
        {[
          { id: 'general', icon: Settings, label: 'Général' },
          { id: 'llm', icon: Brain, label: 'LLM' },
          { id: 'database', icon: Database, label: 'Base de données' },
          { id: 'voice', icon: Mic, label: 'Voix' },
          { id: 'security', icon: Shield, label: 'Sécurité' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => handleTabChange(tab.id)}
            className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-all ${
              activeTab === tab.id
                ? 'bg-white shadow text-tt-red font-medium'
                : 'text-gray-600 hover:bg-gray-200'
            }`}
          >
            <tab.icon size={18} />
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {/* General Settings */}
      <TabContent tab="general">
        <SettingSection
          icon={Globe}
          title="Langue et région"
          description="Préférences linguistiques de l'application"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Langue par défaut
              </label>
              <select className="input-field">
                <option value="ar-TN">العربية التونسية</option>
                <option value="fr-FR">Français</option>
                <option value="en-US">English</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Fuseau horaire
              </label>
              <select className="input-field">
                <option value="Africa/Tunis">Afrique/Tunis (GMT+1)</option>
                <option value="Europe/Paris">Europe/Paris (GMT+1)</option>
              </select>
            </div>
          </div>
        </SettingSection>

        <SettingSection
          icon={Bell}
          title="Notifications"
          description="Préférences de notification"
        >
          <div className="space-y-4">
            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Notifications par email</span>
            </label>
            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Alertes système</span>
            </label>
            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" />
              <span className="text-sm">Rapports hebdomadaires</span>
            </label>
          </div>
        </SettingSection>
      </TabContent>

      {/* LLM Settings */}
      <TabContent tab="llm">
        <SettingSection
          icon={Brain}
          title="Configuration LLM"
          description="Paramètres du modèle de langage"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Provider LLM
              </label>
              <select className="input-field" defaultValue="openai">
                <option value="openai">OpenAI</option>
                <option value="groq">Groq</option>
                <option value="cohere">Cohere</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Modèle
              </label>
              <select className="input-field" defaultValue="gpt-4o-mini">
                <option value="gpt-4o-mini">GPT-4o Mini</option>
                <option value="gpt-4">GPT-4</option>
                <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Température
              </label>
              <input
                type="range"
                min="0"
                max="1"
                step="0.1"
                defaultValue="0.7"
                className="w-full"
              />
              <div className="flex justify-between text-xs text-gray-500 mt-1">
                <span>Plus précis</span>
                <span>Plus créatif</span>
              </div>
            </div>
          </div>
        </SettingSection>

        <SettingSection
          icon={Brain}
          title="Système RAG"
          description="Configuration du système de retrieval"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Méthode de retrieval
              </label>
              <select className="input-field" defaultValue="mysql">
                <option value="mysql">MySQL (recherche mots-clés)</option>
                <option value="vector_store">Vector Store (recherche sémantique)</option>
                <option value="hybrid">Hybride</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Nombre de résultats
              </label>
              <input type="number" className="input-field" defaultValue="5" min="1" max="10" />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Taille du chunk
              </label>
              <input type="number" className="input-field" defaultValue="500" min="100" max="2000" />
            </div>
          </div>
        </SettingSection>
      </TabContent>

      {/* Database Settings */}
      <TabContent tab="database">
        <SettingSection
          icon={Database}
          title="Configuration MySQL"
          description="Paramètres de connexion à la base de données"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Hôte
              </label>
              <input type="text" className="input-field" defaultValue="localhost" />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Port
              </label>
              <input type="number" className="input-field" defaultValue="3306" />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Nom de la base
              </label>
              <input type="text" className="input-field" defaultValue="tt_chatbot_b2b" />
            </div>

            <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
              <div className="flex items-start space-x-2">
                <Info size={16} className="text-yellow-600 mt-0.5" />
                <p className="text-sm text-yellow-800">
                  Les modifications de la base de données nécessitent un redémarrage de l'application.
                </p>
              </div>
            </div>
          </div>
        </SettingSection>
      </TabContent>

      {/* Voice Settings */}
      <TabContent tab="voice">
        <SettingSection
          icon={Mic}
          title="Services vocaux"
          description="Configuration de la reconnaissance et synthèse vocale"
        >
          <div className="space-y-4">
            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Activer les services vocaux</span>
            </label>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Langue par défaut
              </label>
              <select className="input-field" defaultValue="ar-TN">
                <option value="ar-TN">Arabe Tunisien</option>
                <option value="fr-FR">Français</option>
                <option value="en-US">Anglais</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Voix par défaut
              </label>
              <select className="input-field" defaultValue="onyx">
                <option value="onyx">Onyx (Masculine)</option>
                <option value="nova">Nova (Féminine)</option>
                <option value="alloy">Alloy (Neutre)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Vitesse de lecture
              </label>
              <input
                type="range"
                min="0.5"
                max="2"
                step="0.1"
                defaultValue="1"
                className="w-full"
              />
              <div className="text-center text-sm text-gray-500 mt-1">1.0x</div>
            </div>
          </div>
        </SettingSection>

        <SettingSection
          icon={Mic}
          title="Reconnaissance vocale"
          description="Paramètres de la reconnaissance vocale (STT)"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Modèle de reconnaissance
              </label>
              <select className="input-field" defaultValue="medium-int8">
                <option value="medium-int8">faster-whisper Medium (local int8)</option>
                <option value="small-int8">faster-whisper Small (local int8)</option>
              </select>
            </div>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Détection automatique de la langue</span>
            </label>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" />
              <span className="text-sm">Transcription en temps réel</span>
            </label>
          </div>
        </SettingSection>
      </TabContent>

      {/* Security Settings */}
      <TabContent tab="security">
        <SettingSection
          icon={Shield}
          title="Sécurité"
          description="Paramètres de sécurité de l'application"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Timeout de session (heures)
              </label>
              <input type="number" className="input-field" defaultValue="24" min="1" max="168" />
            </div>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Authentification à deux facteurs (2FA)</span>
            </label>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Journalisation des activités</span>
            </label>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" />
              <span className="text-sm">Blocage après échecs multiples</span>
            </label>
          </div>
        </SettingSection>

        <SettingSection
          icon={User}
          title="Gestion des utilisateurs"
          description="Paramètres de gestion des utilisateurs"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Longueur minimale du mot de passe
              </label>
              <input type="number" className="input-field" defaultValue="8" min="6" max="32" />
            </div>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Exiger un caractère spécial</span>
            </label>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" defaultChecked />
              <span className="text-sm">Exiger un chiffre</span>
            </label>

            <label className="flex items-center space-x-3">
              <input type="checkbox" className="w-4 h-4 text-tt-red rounded" />
              <span className="text-sm">Validation par email</span>
            </label>
          </div>
        </SettingSection>
      </TabContent>
    </div>
  );
};

export default SettingsPage;
