import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import api from '../services/api';
import toast from 'react-hot-toast';

const ChatContext = createContext(null);
export const useChat = () => {
  const value = useContext(ChatContext);
  if (!value) throw new Error('useChat must be used within ChatProvider');
  return value;
};

const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

export const ChatProvider = ({ children }) => {
  const [messages, setMessages] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [isTyping, setIsTyping] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [selectedLanguage, setSelectedLanguage] = useState('fr-FR');
  const [pendingTranscript, setPendingTranscript] = useState(null);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const activeAudioRef = useRef(null);
  const activeAudioUrlRef = useRef(null);

  const loadConversations = async () => {
    try {
      const { data } = await api.get('/api/v1/conversations?limit=50');
      setConversations(data.items || []);
    } catch (error) {
      if (error.response?.status !== 401) toast.error('Historique indisponible');
    }
  };

  useEffect(() => { loadConversations(); }, []);

  const sendMessage = async (content) => {
    if (!content.trim() || isTyping) return { success: false };
    const optimistic = {
      id: `local-${Date.now()}`, role: 'user', content,
      created_at: new Date().toISOString()
    };
    setMessages(previous => [...previous, optimistic]);
    setIsTyping(true);
    try {
      const { data } = await api.post('/api/v1/chat/messages', {
        message: content,
        conversation_id: currentConversationId,
        language: selectedLanguage
      });
      setCurrentConversationId(data.conversation_id);
      setMessages(previous => [...previous, {
        id: data.message_id,
        role: 'assistant',
        content: data.answer,
        created_at: new Date().toISOString(),
        metadata: {
          citations: data.citations,
          suggestedActions: data.suggested_actions,
          urgency: data.urgency,
          timingMs: data.timing_ms
        }
      }]);
      if (voiceEnabled) {
        try {
          speak(data.answer, selectedLanguage);
        } catch (speechError) {
          console.warn('Speech synthesis unavailable:', speechError);
        }
      }
      await loadConversations();
      return { success: true, data };
    } catch (error) {
      const message = error.response?.data?.error?.message || 'Réponse indisponible';
      toast.error(message);
      setMessages(previous => [...previous, {
        id: `error-${Date.now()}`, role: 'assistant', content: message, isError: true
      }]);
      return { success: false, error: message };
    } finally {
      setIsTyping(false);
    }
  };

  const transcribeAudio = async (blob) => {
    setIsTranscribing(true);
    try {
    const form = new FormData();
    const mime = (blob.type || 'audio/webm').split(';')[0];
    const extension = mime.includes('ogg') ? 'ogg' : mime.includes('mp4') ? 'm4a' : 'webm';
    form.append('audio', blob, `message.${extension}`);
    form.append('language', selectedLanguage);
    const { data } = await api.post('/api/v1/voice/transcriptions', form, {
      headers: { 'Content-Type': undefined }
    });
    for (let attempt = 0; attempt < 300; attempt += 1) {
      await wait(1000);
      const status = await api.get(`/api/v1/jobs/${data.job_id}`);
      if (status.data.status === 'success') {
        setPendingTranscript(status.data.result);
        return status.data.result;
      }
      if (status.data.status === 'failure') throw new Error('Transcription échouée');
    }
    throw new Error('La transcription prend trop de temps');
    } finally {
      setIsTranscribing(false);
    }
  };

  const loadConversation = async (id) => {
    const { data } = await api.get(`/api/v1/conversations/${id}`);
    setCurrentConversationId(id);
    setMessages(data.messages || []);
  };

  const newConversation = () => {
    setCurrentConversationId(null);
    setMessages([]);
    setPendingTranscript(null);
  };

  const renameConversation = async (id, title) => {
    await api.patch(`/api/v1/conversations/${id}`, { title });
    await loadConversations();
  };

  const deleteConversation = async (id) => {
    await api.delete(`/api/v1/conversations/${id}`);
    if (id === currentConversationId) newConversation();
    await loadConversations();
  };

  const submitFeedback = async (messageId, category, rating = null, comment = null) => {
    await api.post('/api/v1/feedback', { message_id: messageId, category, rating, comment });
    toast.success('Merci, votre avis améliore TounBot.');
  };

  const stopActiveSpeech = () => {
    if (activeAudioRef.current) {
      activeAudioRef.current.pause();
      activeAudioRef.current.currentTime = 0;
      activeAudioRef.current = null;
    }
    if (activeAudioUrlRef.current) {
      URL.revokeObjectURL(activeAudioUrlRef.current);
      activeAudioUrlRef.current = null;
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  const speakWithBrowserFallback = (text, language = 'fr-FR') => {
    if (
      typeof window === 'undefined'
      || !('speechSynthesis' in window)
      || typeof window.SpeechSynthesisUtterance !== 'function'
    ) return false;
    const cleanText = String(text || '').trim();
    if (!cleanText) return false;
    const targetLanguage = language === 'ar' ? 'ar-SA' : language;
    const chooseVoice = voices => {
      const languageCode = targetLanguage.slice(0, 2).toLowerCase();
      const candidates = voices.filter(
        voice => voice.lang?.slice(0, 2).toLowerCase() === languageCode
      );
      const score = voice => {
        const name = `${voice.name} ${voice.voiceURI}`.toLowerCase();
        let value = 0;
        if (name.includes('natural')) value += 100;
        if (name.includes('online')) value += 45;
        if (name.includes('google')) value += 35;
        if (name.includes('microsoft')) value += 30;
        if (voice.lang?.toLowerCase() === targetLanguage.toLowerCase()) value += 25;
        if (voice.localService) value += 5;
        return value;
      };
      return candidates.sort((left, right) => score(right) - score(left))[0] || null;
    };

    let played = false;
    const play = () => {
      if (played) return;
      played = true;
      const utterance = new window.SpeechSynthesisUtterance(cleanText);
      utterance.lang = targetLanguage;
      utterance.voice = chooseVoice(window.speechSynthesis.getVoices());
      utterance.rate = targetLanguage.startsWith('ar') ? 0.88 : 0.94;
      utterance.pitch = targetLanguage.startsWith('ar') ? 0.98 : 1.02;
      utterance.volume = 1;
      window.speechSynthesis.speak(utterance);
    };

    if (window.speechSynthesis.getVoices().length) play();
    else {
      window.speechSynthesis.addEventListener('voiceschanged', play, { once: true });
      window.setTimeout(play, 600);
    }
    return true;
  };

  const speak = async (text, language = 'fr-FR') => {
    const cleanText = String(text || '')
      .replace(/\[\d+\]/g, '')
      .replace(/https?:\/\/\S+/g, '')
      .replace(/\s+/g, ' ')
      .trim();
    if (!cleanText) return false;

    stopActiveSpeech();
    try {
      const queued = await api.post('/api/v1/voice/speech', {
        text: cleanText,
        language
      });
      let completed = false;
      for (let attempt = 0; attempt < 300; attempt += 1) {
        await wait(1000);
        const status = await api.get(`/api/v1/jobs/${queued.data.job_id}`);
        if (status.data.status === 'success') {
          completed = true;
          break;
        }
        if (status.data.status === 'failure') {
          throw new Error('Local speech synthesis failed');
        }
      }
      if (!completed) throw new Error('Local speech synthesis timed out');

      const response = await api.get(
        `/api/v1/voice/speech/${queued.data.job_id}/audio`,
        { responseType: 'blob', timeout: 60000 }
      );
      const audioUrl = URL.createObjectURL(
        new Blob([response.data], { type: 'audio/wav' })
      );
      const audio = new Audio(audioUrl);
      activeAudioRef.current = audio;
      activeAudioUrlRef.current = audioUrl;
      audio.addEventListener('ended', stopActiveSpeech, { once: true });
      audio.addEventListener('error', stopActiveSpeech, { once: true });
      await audio.play();
      return true;
    } catch (error) {
      console.warn('Local XTTS unavailable; using device fallback.', error);
      return speakWithBrowserFallback(cleanText, language);
    }
  };

  const pauseSpeech = () => {
    const audio = activeAudioRef.current;
    if (audio) {
      if (audio.paused) audio.play().catch(() => {});
      else audio.pause();
      return;
    }
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (window.speechSynthesis.paused) window.speechSynthesis.resume();
    else window.speechSynthesis.pause();
  };

  return <ChatContext.Provider value={{
    messages, conversations, currentConversationId, isTyping,
    voiceEnabled, selectedLanguage, pendingTranscript, isTranscribing,
    setVoiceEnabled, setSelectedLanguage, setPendingTranscript,
    sendMessage, transcribeAudio, loadConversation, loadConversations,
    newConversation, renameConversation, deleteConversation,
    submitFeedback, speak, pauseSpeech
  }}>{children}</ChatContext.Provider>;
};

export default ChatContext;
