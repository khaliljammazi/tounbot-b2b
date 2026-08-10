import { useEffect, useState } from 'react';
import api from '../services/api';

const defaults = {
  tunisietelecom: { support_number: '1298' },
  ui: {
    welcome_message: 'Votre business mérite les meilleures solutions',
    welcome_description: 'Découvrez nos offres Mobile, Data & Internet, Cloud et Smart Solutions avec un assistant disponible à tout moment.',
    suggested_prompts: ['Une offre internet pour 20 employés', 'Comparer Box 5G Pro et fibre', 'J’ai une panne urgente']
  },
  voice: { enabled: true, max_audio_seconds: 60, whisper_model: 'medium' }
};

export default function usePublicConfig() {
  const [config, setConfig] = useState(defaults);
  useEffect(() => {
    api.get('/api/config').then(({ data }) => setConfig({
      ...defaults, ...data,
      tunisietelecom: { ...defaults.tunisietelecom, ...data.tunisietelecom },
      ui: { ...defaults.ui, ...data.ui },
      voice: { ...defaults.voice, ...data.voice }
    })).catch(() => {});
  }, []);
  return config;
}
