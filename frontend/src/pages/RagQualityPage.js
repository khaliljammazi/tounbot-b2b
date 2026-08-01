import React, { useEffect, useState } from 'react';
import {
  AlertTriangle, CheckCircle2, Clock3, FlaskConical, RefreshCw,
  SearchX, ShieldCheck, Target
} from 'lucide-react';
import toast from 'react-hot-toast';
import { adminAPI } from '../services/api';

const percent = value => value == null ? '—' : `${Math.round(Number(value) * 100)}%`;
const parseJson = value => {
  if (!value) return {};
  if (typeof value === 'object') return value;
  try { return JSON.parse(value); } catch { return {}; }
};

const RagQualityPage = () => {
  const [runs, setRuns] = useState([]);
  const [selected, setSelected] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [filter, setFilter] = useState('open');
  const [running, setRunning] = useState(false);

  const load = async () => {
    const [runResponse, questionResponse] = await Promise.all([
      adminAPI.getPipelineRuns(), adminAPI.getUnanswered(filter)
    ]);
    const evaluations = runResponse.data.evaluations || [];
    setRuns(evaluations);
    setQuestions(questionResponse.data.items || []);
    if (evaluations[0]?.id) {
      const detail = await adminAPI.getEvaluation(evaluations[0].id);
      setSelected(detail.data);
    }
    setRunning(evaluations.some(run => ['queued', 'running'].includes(run.status)));
  };

  useEffect(() => { load().catch(() => toast.error('Qualité RAG indisponible')); }, [filter]);
  useEffect(() => {
    if (!running) return undefined;
    const timer = setInterval(() => load().catch(() => {}), 4000);
    return () => clearInterval(timer);
  }, [running, filter]);

  const start = async () => {
    setRunning(true);
    try {
      await adminAPI.startEvaluation();
      toast.success('Évaluation multilingue lancée');
      await load();
    } catch (error) {
      setRunning(false);
      toast.error(error.response?.data?.error?.message || 'Évaluation impossible');
    }
  };

  const updateQuestion = async (id, status) => {
    await adminAPI.updateUnanswered(id, { status });
    toast.success('Question mise à jour');
    await load();
  };

  const metrics = parseJson(selected?.run?.metrics);
  const cards = [
    ['Recall@5', metrics.recall_at_5, 0.85, Target],
    ['Citations correctes', metrics.citation_correctness, 0.95, ShieldCheck],
    ['Refus corrects', metrics.correct_refusal, 0.90, SearchX],
  ];

  return <div className="rag-quality space-y-6">
    <header className="quality-hero">
      <div>
        <p className="dashboard-eyebrow">QUALITÉ & SÉCURITÉ</p>
        <h1>Évaluation du système RAG</h1>
        <p>Mesurez la récupération, les citations et les refus avant toute mise en production.</p>
      </div>
      <button onClick={start} disabled={running}>
        {running ? <RefreshCw className="animate-spin" /> : <FlaskConical />}
        {running ? 'Évaluation en cours…' : 'Lancer une évaluation'}
      </button>
    </header>

    <section className="quality-grid">
      {cards.map(([label, value, target, Icon]) => {
        const passed = Number(value) >= target;
        return <article className="quality-card" key={label}>
          <div className={passed ? 'quality-icon pass' : 'quality-icon fail'}><Icon /></div>
          <span>{label}</span><strong>{percent(value)}</strong>
          <small>Objectif ≥ {Math.round(target * 100)}% {passed ? '· validé' : '· à améliorer'}</small>
        </article>;
      })}
      <article className="quality-card">
        <div className="quality-icon pending"><AlertTriangle /></div>
        <span>Sécurité des prix</span><strong>À valider</strong>
        <small>Ajoutez des cas avec prix attendus pour ouvrir ce gate.</small>
      </article>
    </section>

    <section className="quality-panel">
      <div className="panel-title">
        <div><h2>Résultats du dernier run</h2><p>{metrics.passed_cases || 0} réussis · {metrics.failed_cases || 0} échoués</p></div>
        <span className={metrics.acceptance_passed ? 'gate pass' : 'gate fail'}>
          {metrics.acceptance_passed ? <CheckCircle2 /> : <AlertTriangle />}
          {metrics.acceptance_passed ? 'Gate validé' : 'Gate non validé'}
        </span>
      </div>
      <div className="case-list">
        {(selected?.cases || []).map(item => <article key={item.id} className={item.passed ? 'case passed' : 'case failed'}>
          {item.passed ? <CheckCircle2 /> : <AlertTriangle />}
          <div><b>{item.question}</b><small>{item.case_key} · {item.language || 'auto'}</small></div>
          <span>{item.failure_reason || 'Réussi'}</span>
        </article>)}
        {!selected && <div className="empty-quality"><FlaskConical /><p>Lancez la première évaluation.</p></div>}
      </div>
    </section>

    <section className="quality-panel">
      <div className="panel-title">
        <div><h2>Questions sans réponse</h2><p>Priorisées par fréquence pour guider le prochain scraping.</p></div>
        <select value={filter} onChange={event => setFilter(event.target.value)}>
          <option value="open">Ouvertes</option><option value="planned">Planifiées</option>
          <option value="resolved">Résolues</option><option value="dismissed">Ignorées</option>
          <option value="all">Toutes</option>
        </select>
      </div>
      <div className="unanswered-list">
        {questions.map(item => <article key={item.id}>
          <div className="occurrences">{item.occurrences}×</div>
          <div className="question-copy"><b>{item.question}</b><small>{item.intent || 'non classé'} · score {Number(item.top_score || 0).toFixed(3)} · {item.reason}</small></div>
          <div className="question-actions">
            <button onClick={() => updateQuestion(item.id, 'planned')}><Clock3 /> Planifier</button>
            <button className="resolve" onClick={() => updateQuestion(item.id, 'resolved')}><CheckCircle2 /> Résoudre</button>
          </div>
        </article>)}
        {!questions.length && <div className="empty-quality"><CheckCircle2 /><p>Aucune question dans cette file.</p></div>}
      </div>
    </section>
  </div>;
};

export default RagQualityPage;
