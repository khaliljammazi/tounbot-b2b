import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Bot, Check, ChevronRight, Menu, MessageSquarePlus, Mic, MoreVertical,
  Pause, Play, RefreshCw, Search, Send, ShieldCheck, Square, ThumbsDown, ThumbsUp, Trash2, X
} from 'lucide-react';
import { useChat } from '../context/ChatContext';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import ttLogo from '../assets/tt-logo.svg';
import usePublicConfig from '../hooks/usePublicConfig';

const ClientChatPage = () => {
  const navigate = useNavigate();
  const chat = useChat();
  const { user, logout } = useAuth();
  const publicConfig = usePublicConfig();
  const [draft, setDraft] = useState('');
  const [search, setSearch] = useState('');
  const [sidebar, setSidebar] = useState(false);
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [activeSources, setActiveSources] = useState(null);
  const recorder = useRef(null);
  const chunks = useRef([]);
  const endRef = useRef(null);

  const rtl = chat.selectedLanguage.startsWith('ar');
  const tunisianCopy = {
    newChat: 'حكاية جديدة', admin: 'فضاء الإدارة', dashboard: 'لوحة تحكّم الإدارة',
    search: 'لوّج في الحكايات…',
    privacy: 'الإجابات مبنيّة على المصادر المتوفّرة من اتصالات تونس.',
    title: 'عسلامة، مرحبا بيك في فضاء اتصالات تونس للمؤسّسات',
    subtitle: 'مساعد العروض والخدمات · الدخول متاح للناس الكل',
    kicker: 'اتصالات تونس للمؤسّسات',
    welcome: 'مؤسّستك تستاهل أحسن الحلول',
    description: 'اكتشف عروض الموبايل والإنترنت والداتا والكلاود والحلول الذكيّة.',
    prompts: ['نحبّ عرض إنترنت لمؤسّسة فيها 20 موظّف', 'قارنلي بين Box 5G Pro والفايبر', 'عندي عطب مستعجل'],
    placeholder: 'اكتب شنوة تحبّ تعرف…', sources: 'مصادر',
    transcript: 'ثبّت النصّ اللي خرج', cancel: 'إلغاء', use: 'استعمل النصّ',
    transcribing: 'Whisper قاعد يحلّل في رسالتك…', recording: 'قاعد نسجّل', finish: 'وفّي',
    messages: 'رسائل', confidence: 'نسبة الثقة', sourceTitle: 'مصادر الإجابة',
    consulted: 'وثائق تراجعوا', searching: 'TounBot قاعد يلوّج في المصادر…',
    listen: 'اسمع', pause: 'وقّف ولا كمّل', helpful: 'الإجابة نفعتني', incorrect: 'الإجابة غالطة'
  };
  const arabicCopy = {
    newChat: 'محادثة جديدة', admin: 'فضاء الإدارة', dashboard: 'لوحة تحكم الإدارة',
    search: 'البحث في المحادثات…',
    privacy: 'تعتمد الإجابات على مصادر اتصالات تونس المتاحة.',
    title: 'مرحباً بكم في اتصالات تونس للمؤسسات',
    subtitle: 'مساعد العروض والخدمات · دخول مجاني',
    kicker: 'اتصالات تونس للمؤسسات',
    welcome: 'مؤسستك تستحق أفضل الحلول',
    description: 'اكتشف عروض الهاتف الجوال والإنترنت والبيانات والحوسبة السحابية والحلول الذكية.',
    prompts: ['عرض إنترنت لمؤسسة بها 20 موظفاً', 'قارن بين Box 5G Pro والألياف البصرية', 'لدي عطب عاجل'],
    placeholder: 'اكتب سؤالك هنا…', sources: 'مصادر',
    transcript: 'راجع النص المستخرج', cancel: 'إلغاء', use: 'استخدام',
    transcribing: 'يقوم Whisper بتحليل رسالتك…', recording: 'جارٍ التسجيل', finish: 'إنهاء',
    messages: 'رسائل', confidence: 'نسبة الثقة', sourceTitle: 'مصادر الإجابة',
    consulted: 'وثائق تم الرجوع إليها', searching: 'يبحث TounBot في المصادر…',
    listen: 'استماع', pause: 'إيقاف أو متابعة', helpful: 'إجابة مفيدة', incorrect: 'إجابة غير صحيحة'
  };
  const frenchCopy = {
    newChat: 'Nouvelle conversation', admin: 'Espace administrateur',
    dashboard: 'Dashboard admin', search: 'Rechercher…',
    privacy: 'Les réponses sont fondées sur les sources Tunisie Telecom disponibles.',
    title: 'Bienvenue chez Tunisie Telecom Entreprise',
    subtitle: 'Assistant offres & services · accès libre',
    kicker: 'TUNISIE TELECOM ENTREPRISE',
    welcome: 'Votre business mérite les meilleures solutions',
    description: 'Découvrez nos offres Mobile, Data & Internet, Cloud et Smart Solutions avec un assistant disponible à tout moment.',
    prompts: ['Une offre internet pour 20 employés', 'Comparer Box 5G Pro et fibre', 'J’ai une panne urgente'],
    placeholder: 'Écrivez votre question…', sources: 'sources',
    transcript: 'Vérifiez la transcription', cancel: 'Annuler', use: 'Utiliser',
    transcribing: 'Whisper analyse votre message…', recording: 'Enregistrement', finish: 'Terminer',
    messages: 'messages', confidence: 'Confiance', sourceTitle: 'Sources de la réponse',
    consulted: 'documents consultés', searching: 'TounBot recherche dans les sources…',
    listen: 'Écouter', pause: 'Pause ou reprendre', helpful: 'Utile', incorrect: 'Incorrect'
  };
  const dynamicFrenchCopy = {
    ...frenchCopy,
    welcome: publicConfig.ui.welcome_message,
    description: publicConfig.ui.welcome_description,
    prompts: publicConfig.ui.suggested_prompts
  };
  const copy = chat.selectedLanguage === 'ar-TN'
    ? tunisianCopy
    : chat.selectedLanguage === 'ar' ? arabicCopy : dynamicFrenchCopy;
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chat.messages]);
  useEffect(() => {
    if (!recording) return undefined;
    const timer = setInterval(() => setSeconds(value => value + 1), 1000);
    return () => clearInterval(timer);
  }, [recording]);
  useEffect(() => {
    if (recording && seconds >= publicConfig.voice.max_audio_seconds) stopRecording();
  }, [recording, seconds, publicConfig.voice.max_audio_seconds]);

  const submit = async () => {
    const value = draft.trim();
    if (!value) return;
    setDraft('');
    await chat.sendMessage(value);
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const formats = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4'];
      const mimeType = formats.find(type => MediaRecorder.isTypeSupported(type));
      recorder.current = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      chunks.current = [];
      recorder.current.ondataavailable = event => chunks.current.push(event.data);
      recorder.current.onstop = async () => {
        stream.getTracks().forEach(track => track.stop());
        try {
          const blob = new Blob(chunks.current, { type: recorder.current.mimeType || mimeType || 'audio/webm' });
          if (!blob.size) throw new Error('Aucun son enregistré. Vérifiez votre microphone.');
          await chat.transcribeAudio(blob);
        } catch (error) {
          toast.error(error.message);
        }
      };
      recorder.current.start();
      setSeconds(0);
      setRecording(true);
    } catch (error) {
      toast.error(error?.name === 'NotAllowedError'
        ? 'Autorisez le microphone dans les paramètres du navigateur.'
        : `Microphone indisponible : ${error?.message || 'erreur inconnue'}`);
    }
  };

  const stopRecording = () => {
    recorder.current?.stop();
    setRecording(false);
  };

  const conversations = Array.isArray(chat.conversations) ? chat.conversations : [];
  const messages = Array.isArray(chat.messages) ? chat.messages : [];
  const filtered = conversations.filter(item =>
    (item.title || 'Nouvelle conversation').toLowerCase().includes(search.toLowerCase())
  );

  const openAdminLogin = async event => {
    event.preventDefault();
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <main className="chat-shell" dir={rtl ? 'rtl' : 'ltr'}>
      <aside className={`conversation-panel ${sidebar ? 'open' : ''}`}>
        <div className="brand">
          <img className="tt-logo" src={ttLogo} alt="Tunisie Telecom" />
          <div><b>TounBot Entreprise</b><small>Assistant digital</small></div>
        </div>
        <button className="new-chat" onClick={() => { chat.newConversation(); setSidebar(false); }}>
          <MessageSquarePlus size={18} /> {copy.newChat}
        </button>
        {user?.role === 'admin' ? (
          <Link className="new-chat" to="/admin">
            <Bot size={18} /> {copy.dashboard}
          </Link>
        ) : (
          <Link className="admin-login-link" to="/login" onClick={openAdminLogin}>
            <ShieldCheck size={17} /> {copy.admin}
          </Link>
        )}
        <label className="search-box"><Search size={16} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder={copy.search} /></label>
        <div className="conversation-list">
          {filtered.map(item => (
            <button key={item.id} className={item.id === chat.currentConversationId ? 'conversation active' : 'conversation'} onClick={() => { chat.loadConversation(item.id); setSidebar(false); }}>
              <span><b>{item.title || copy.newChat}</b><small>{item.message_count || 0} {copy.messages}</small></span>
              <Trash2 size={15} onClick={event => { event.stopPropagation(); chat.deleteConversation(item.id); }} />
            </button>
          ))}
        </div>
        <div className="privacy-note">{copy.privacy}</div>
      </aside>

      <section className="chat-workspace">
        <header className="chat-header">
          <button
            className="icon-button mobile-only"
            onClick={() => setSidebar(value => !value)}
            aria-label={sidebar ? 'Fermer les conversations' : 'Ouvrir les conversations'}
            aria-expanded={sidebar}
          ><Menu /></button>
          <div><h1>{copy.title}</h1><p><span className="online-dot" /> {copy.subtitle}</p></div>
          <select value={chat.selectedLanguage} onChange={e => chat.setSelectedLanguage(e.target.value)} aria-label="Langue">
            <option value="fr-FR">Français</option><option value="ar-TN">العربية التونسية</option><option value="ar">العربية</option>
          </select>
        </header>

        <div className="message-stream" aria-live="polite">
          {!messages.length && (
            <div className="welcome-card">
          <span className="bot-orb logo-orb">
            <img src={ttLogo} alt="Tunisie Telecom" />
          </span>
              <p className="welcome-kicker">{copy.kicker}</p>
              <h2>{copy.welcome}</h2>
              <p>{copy.description}</p>
              <div className="prompts">
                {copy.prompts.map(prompt =>
                  <button key={prompt} onClick={() => setDraft(prompt)}>{prompt}<ChevronRight size={16} /></button>
                )}
              </div>
            </div>
          )}
          {messages.map(message => {
            const sources = Array.isArray(message?.metadata?.citations)
              ? message.metadata.citations
              : [];
            const content = typeof message?.content === 'string'
              ? message.content
              : String(message?.content || '');
            return (
              <article key={message.id} className={`message ${message.role} ${message.isError ? 'error' : ''}`}>
                {message.role === 'assistant' && <span className="avatar"><Bot size={18} /></span>}
                <div className="bubble">
                  <p className="message-content">{content}</p>
                  {!!sources.length && <button className="source-trigger" onClick={() => setActiveSources(sources)}>
                    {sources.length} {copy.sources} <ChevronRight size={14} />
                  </button>}
                  {message.role === 'assistant' && !message.isError && (
                    <div className="message-actions">
                      <button onClick={() => chat.speak(content, chat.selectedLanguage)} title={copy.listen}><Play size={15} /></button>
                      <button onClick={chat.pauseSpeech} title={copy.pause}><Pause size={15} /></button>
                      <button onClick={() => chat.submitFeedback(message.id, 'helpful', 5)} title={copy.helpful}><ThumbsUp size={15} /></button>
                      <button onClick={() => chat.submitFeedback(message.id, 'incorrect', 1)} title={copy.incorrect}><ThumbsDown size={15} /></button>
                    </div>
                  )}
                </div>
              </article>
            );
          })}
          {chat.isTyping && <div className="typing"><span /><span /><span /> {copy.searching}</div>}
          <div ref={endRef} />
        </div>

        {chat.pendingTranscript && (
          <div className="transcript-review">
            <div><b>{copy.transcript}</b><small>{copy.confidence} {Math.round(Number(chat.pendingTranscript.confidence || 0) * 100)}%</small></div>
            <textarea value={chat.pendingTranscript.transcription} onChange={e => chat.setPendingTranscript({ ...chat.pendingTranscript, transcription: e.target.value })} />
            <button className="secondary" onClick={() => chat.setPendingTranscript(null)}><X size={16} /> {copy.cancel}</button>
            <button className="primary" onClick={() => { setDraft(chat.pendingTranscript.transcription); chat.setPendingTranscript(null); }}><Check size={16} /> {copy.use}</button>
          </div>
        )}

        <footer className="composer">
          {chat.isTranscribing ? (
            <div className="recording transcribing"><RefreshCw className="animate-spin" size={18} /> {copy.transcribing}</div>
          ) : recording ? (
            <div className="recording"><span className="pulse" /> {copy.recording} {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}<button onClick={stopRecording}><Square size={18} /> {copy.finish}</button></div>
          ) : (
            <>
              <textarea value={draft} onChange={e => setDraft(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } }} placeholder={copy.placeholder} maxLength={4000} />
              <button className="icon-button" onClick={startRecording} title="Message vocal"><Mic /></button>
              <button className="send-button" onClick={submit} disabled={!draft.trim() || chat.isTyping}><Send /></button>
            </>
          )}
        </footer>
      </section>

      {sidebar && (
        <button
          className="chat-sidebar-backdrop mobile-only"
          onClick={() => setSidebar(false)}
          aria-label="Fermer le menu"
        />
      )}

      {activeSources && <aside className="source-drawer">
        <header><div><b>{copy.sourceTitle}</b><small>{activeSources.length} {copy.consulted}</small></div><button onClick={() => setActiveSources(null)}><X /></button></header>
        {activeSources.map((source, index) => <a key={source.chunk_id || `${source.document_id}-${index}`} href={source.url || '#'} target="_blank" rel="noopener noreferrer" className="source-card">
          <span>{index + 1}</span><div><b>{source.title || 'Source Tunisie Telecom'}</b><p>{source.excerpt || ''}</p><small>{source.channel || 'source'} · score {Number(source.score || 0).toFixed(3)}</small></div>
        </a>)}
      </aside>}
    </main>
  );
};

export default ClientChatPage;
