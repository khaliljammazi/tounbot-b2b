import React, { useState, useEffect } from 'react';
import {
  Users,
  MessageSquare,
  ThumbsUp,
  TrendingUp,
  Activity,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Phone,
  FileText,
  Download,
  RefreshCw,
  BarChart3,
  PieChart,
  Globe2,
  Database,
  Play,
  Clock,
  HelpCircle,
  Layers3,
  Star
} from 'lucide-react';
import { adminAPI } from '../services/api';
import toast from 'react-hot-toast';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

const AdminDashboard = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedPeriod, setSelectedPeriod] = useState(30);
  const [pipelineRuns, setPipelineRuns] = useState({ scrapes: [], ingestion: [] });
  const [pipelineAction, setPipelineAction] = useState(null);
  const [overview, setOverview] = useState({ kpis: {}, components: {}, queues: {} });

  useEffect(() => {
    loadDashboardData();
    loadPipelineRuns();
  }, [selectedPeriod]);

  useEffect(() => {
    const active = pipelineRuns.scrapes?.some(run => ['queued', 'running'].includes(run.status))
      || pipelineRuns.ingestion?.some(run => ['queued', 'running'].includes(run.status));
    if (!active) return undefined;
    const timer = setInterval(loadPipelineRuns, 4000);
    return () => clearInterval(timer);
  }, [pipelineRuns]);

  const loadPipelineRuns = async () => {
    try {
      const response = await adminAPI.getPipelineRuns();
      setPipelineRuns(response.data);
    } catch (error) {
      console.error('Pipeline status error:', error);
    }
  };

  const runPipelineAction = async (action) => {
    setPipelineAction(action);
    try {
      const response = action === 'scrape'
        ? await adminAPI.startScrape()
        : await adminAPI.startIndex();
      toast.success(action === 'scrape'
        ? 'Nouveau scraping lancé en arrière-plan'
        : 'Indexation MySQL + Qdrant lancée');
      await loadPipelineRuns();
      return response.data;
    } catch (error) {
      toast.error(error.response?.data?.error?.message || 'Impossible de lancer cette opération');
    } finally {
      setPipelineAction(null);
    }
  };

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      const [response, overviewResponse] = await Promise.all([
        adminAPI.getDashboard(), adminAPI.getOverview()
      ]);
      setOverview(overviewResponse.data || {});
      if (response.data.success) {
        setDashboardData(response.data);
      }
    } catch (error) {
      toast.error('Erreur lors du chargement du dashboard');
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ icon: Icon, title, value, change, color = 'blue' }) => {
    const colorClasses = {
      blue: 'bg-blue-500',
      green: 'bg-green-500',
      red: 'bg-red-500',
      yellow: 'bg-yellow-500',
      purple: 'bg-purple-500',
      cyan: 'bg-cyan-500'
    };

    return (
      <div className="card hover:shadow-xl transition-shadow">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-gray-600">{title}</p>
            <p className="text-3xl font-bold mt-2">{value}</p>
            {change && (
              <p className={`text-sm mt-2 ${change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {change >= 0 ? '↑' : '↓'} {Math.abs(change)}%
              </p>
            )}
          </div>
          <div className={`${colorClasses[color]} p-3 rounded-lg`}>
            <Icon size={24} className="text-white" />
          </div>
        </div>
      </div>
    );
  };

  const renderHealthStatus = (health) => {
    const statusConfig = {
      healthy: { icon: CheckCircle, color: 'text-green-500', text: 'Sain' },
      degraded: { icon: AlertTriangle, color: 'text-yellow-500', text: 'Dégradé' },
      unhealthy: { icon: XCircle, color: 'text-red-500', text: 'Non sain' }
    };

    const statusKey = health?.overall || health?.status || 'healthy';
    const status = statusConfig[statusKey] || statusConfig.healthy;
    const StatusIcon = status.icon;

    return (
      <div className="flex items-center space-x-2">
        <StatusIcon className={status.color} size={20} />
        <span className={`font-medium ${status.color}`}>{status.text}</span>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <RefreshCw className="animate-spin" size={32} />
      </div>
    );
  }

  const stats = dashboardData?.stats || {};
  const feedbackAnalytics = dashboardData?.feedback_analytics || {};
  const qualityMetrics = dashboardData?.quality_metrics || {};
  const trends = dashboardData?.trends || {};
  const health = dashboardData?.health || {};
  const asNumber = (value) => {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : 0;
  };
  const conversationTrends = Array.isArray(trends.conversations) ? trends.conversations : [];
  const intentTrends = Array.isArray(trends.top_intents)
    ? trends.top_intents.map(item => ({ ...item, intent: item?.intent || 'Non classé' }))
    : [];
  const latestScrape = pipelineRuns.scrapes?.[0];
  const latestSuccessfulScrape = pipelineRuns.scrapes?.find(run => run.status === 'succeeded');
  const latestIndex = pipelineRuns.ingestion?.[0];
  const scraping = ['queued', 'running'].includes(latestScrape?.status);
  const indexing = ['queued', 'running'].includes(latestIndex?.status);
  const canIndex = Boolean(latestSuccessfulScrape) && !scraping && !indexing;
  const datasetAge = overview.kpis?.dataset_age_hours;
  const datasetFreshness = datasetAge == null
    ? 'Inconnue'
    : datasetAge < 24 ? `${datasetAge} h` : `${Math.floor(datasetAge / 24)} j`;
  const scrapeSourceUnavailable = /ConnectTimeout|timed out|HTTPSConnectionPool|Could not resolve/i
    .test(latestScrape?.error_message || '');
  const scrapeErrorMessage = scrapeSourceUnavailable
    ? 'Le site source de Tunisie Telecom ne répond pas actuellement. Les données RAG déjà indexées restent actives.'
    : latestScrape?.error_message;
  const telecom = overview.telecom || {};
  const offerCategories = Array.isArray(telecom.offer_categories)
    ? telecom.offer_categories : [];
  const demandIntents = Array.isArray(telecom.demand_intents)
    ? telecom.demand_intents : [];
  const mostCitedOffers = Array.isArray(telecom.most_cited_offers)
    ? telecom.most_cited_offers : [];
  const unmetNeeds = Array.isArray(telecom.unmet_needs)
    ? telecom.unmet_needs : [];
  const intentLabels = {
    info_offre: 'Informations offres',
    devis: 'Prix et devis',
    nouveau_contrat: 'Nouveaux contrats',
    assistance: 'Assistance',
    panne: 'Pannes',
    facture: 'Facturation',
    resiliation: 'Résiliation',
    contact_humain: 'Conseiller',
    info_generale: 'Informations générales',
    non_classe: 'Non classé'
  };
  const labelledDemandIntents = demandIntents.map(item => ({
    ...item,
    label: intentLabels[item.intent] || item.intent
  }));

  return (
    <div className="admin-dashboard space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard Admin</h1>
          <p className="text-gray-600 mt-1">Vue d'ensemble de l'activité TounBot B2B</p>
        </div>

        <div className="flex items-center space-x-4">
          {/* Period Selector */}
          <select
            value={selectedPeriod}
            onChange={(e) => setSelectedPeriod(parseInt(e.target.value))}
            className="input-field w-auto"
          >
            <option value={7}>7 derniers jours</option>
            <option value={30}>30 derniers jours</option>
            <option value={90}>90 derniers jours</option>
          </select>

          {/* Health Status */}
          <div className="card flex items-center space-x-3">
            {renderHealthStatus(health)}
            <span className="text-sm text-gray-600">Statut système</span>
          </div>

          {/* Refresh Button */}
          <button
            onClick={loadDashboardData}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            title="Actualiser"
          >
            <RefreshCw size={20} />
          </button>
        </div>
      </div>

      <section className="card border border-gray-200 overflow-hidden">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div>
            <div className="flex items-center gap-2 text-gray-900">
              <Database size={22} className="text-tt-red" />
              <h2 className="text-lg font-bold">Mise à jour du système RAG</h2>
            </div>
            <p className="text-sm text-gray-600 mt-2 max-w-2xl">
              Lancez d’abord un scraping frais. Après validation automatique des offres,
              indexez le résultat dans MySQL et Qdrant.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => runPipelineAction('scrape')}
              disabled={scraping || indexing || pipelineAction}
              className="flex items-center gap-2 px-4 py-3 rounded-lg bg-gray-900 text-white disabled:opacity-40"
            >
              {scraping ? <RefreshCw className="animate-spin" size={18} /> : <Globe2 size={18} />}
              {scraping ? 'Scraping en cours…' : '1. Nouveau scraping'}
            </button>
            <button
              onClick={() => runPipelineAction('index')}
              disabled={!canIndex || pipelineAction}
              className="flex items-center gap-2 px-4 py-3 rounded-lg bg-tt-red text-white disabled:opacity-40"
              title={!canIndex ? 'Un scraping validé est requis avant l’indexation' : ''}
            >
              {indexing ? <RefreshCw className="animate-spin" size={18} /> : <Play size={18} />}
              {indexing ? 'Indexation en cours…' : '2. Indexer le RAG'}
            </button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-4 mt-6">
          <div className="rounded-xl bg-gray-50 p-4 border border-gray-100">
            <div className="flex justify-between items-center">
              <span className="font-semibold">Dernier scraping</span>
              <span className={`text-xs px-2 py-1 rounded-full ${
                latestScrape?.status === 'succeeded' ? 'bg-green-100 text-green-700'
                  : latestScrape?.status === 'failed' ? 'bg-red-100 text-red-700'
                  : 'bg-yellow-100 text-yellow-700'
              }`}>{
                scrapeSourceUnavailable ? 'source indisponible'
                  : latestScrape?.status === 'succeeded' ? 'réussi'
                  : latestScrape?.status === 'failed' ? 'échoué'
                  : latestScrape?.status || 'jamais lancé'
              }</span>
            </div>
            <p className="text-sm text-gray-600 mt-2">
              {latestScrape?.scraped_count || 0} offres valides sur {latestScrape?.discovered_count || 0} découvertes
            </p>
            {scrapeErrorMessage && <p className="scrape-friendly-error">{scrapeErrorMessage}</p>}
            {latestScrape?.status === 'failed' && (
              <div className="pipeline-recovery">
                <span>
                  {latestSuccessfulScrape
                    ? `Dernier scraping valide : ${latestSuccessfulScrape.scraped_count || 0} offres.`
                    : 'Aucun nouveau contenu ne sera publié sans validation.'}
                </span>
                <button onClick={() => runPipelineAction('scrape')} disabled={pipelineAction}>
                  <RefreshCw size={14} /> Réessayer
                </button>
              </div>
            )}
          </div>
          <div className="rounded-xl bg-gray-50 p-4 border border-gray-100">
            <div className="flex justify-between items-center">
              <span className="font-semibold">Dernière indexation</span>
              <span className={`text-xs px-2 py-1 rounded-full ${
                latestIndex?.status === 'succeeded' ? 'bg-green-100 text-green-700'
                  : latestIndex?.status === 'failed' ? 'bg-red-100 text-red-700'
                  : 'bg-blue-100 text-blue-700'
              }`}>{latestIndex?.status || 'jamais lancée'}</span>
            </div>
            <p className="text-sm text-gray-600 mt-2">
              {latestIndex?.document_count || 0} documents synchronisés avec le RAG
            </p>
            {latestIndex?.error_message && <p className="text-xs text-red-600 mt-2">{latestIndex.error_message}</p>}
          </div>
        </div>
      </section>

      {/* Stats Cards */}
      <div className="dashboard-kpi-grid">
        <StatCard
          icon={Users}
          title="Utilisateurs actifs · 7 j"
          value={overview.kpis?.users_7d || 0}
          color="blue"
        />
        <StatCard
          icon={MessageSquare}
          title="Conversations · 7 j"
          value={overview.kpis?.conversations_7d || 0}
          color="green"
        />
        <StatCard
          icon={Activity}
          title="Messages · 7 j"
          value={overview.kpis?.messages_7d || 0}
          color="purple"
        />
        <StatCard
          icon={Star}
          title="Note moyenne (30j)"
          value={overview.kpis?.avg_rating ? `${asNumber(overview.kpis.avg_rating).toFixed(1)}/5` : '—'}
          color="yellow"
        />
        <StatCard
          icon={HelpCircle}
          title="Questions sans réponse"
          value={overview.kpis?.unanswered_open || 0}
          color="red"
        />
        <StatCard
          icon={Clock}
          title="Fraîcheur du dataset"
          value={datasetFreshness}
          color="cyan"
        />
        <StatCard
          icon={Database}
          title="Documents MySQL"
          value={overview.kpis?.active_documents || 0}
          color="blue"
        />
        <StatCard
          icon={Layers3}
          title="Vecteurs Qdrant"
          value={overview.rag?.qdrant_points || 0}
          color="purple"
        />
      </div>

      <section className="rag-health-strip">
        <div>
          <span className="rag-health-icon"><Database size={22} /></span>
          <div><small>Couverture RAG</small><strong>{overview.kpis?.active_documents || 0} documents actifs</strong></div>
        </div>
        <div>
          <small>Satisfaction · 30 j</small>
          <strong>{asNumber(overview.kpis?.satisfaction_rate).toFixed(1)}%</strong>
        </div>
        <div>
          <small>Feedbacks · 30 j</small>
          <strong>{overview.kpis?.feedback_30d || 0}</strong>
        </div>
        <div>
          <small>Réponses à revoir</small>
          <strong>{overview.kpis?.low_rated_30d || 0}</strong>
        </div>
        <div>
          <small>File maintenance</small>
          <strong>{overview.queues?.maintenance || 0}</strong>
        </div>
      </section>

      <section className="telecom-business-panel">
        <div className="telecom-panel-heading">
          <div>
            <span className="telecom-kicker">Données agrégées · sans tracking</span>
            <h2>Indicateurs métier Tunisie Telecom B2B</h2>
            <p>
              Ces indicateurs utilisent uniquement les offres du corpus et les
              intentions déjà enregistrées dans les conversations.
            </p>
          </div>
          <div className="telecom-summary">
            <div><strong>{overview.kpis?.active_documents || 0}</strong><span>offres actives</span></div>
            <div><strong>{offerCategories.length}</strong><span>catégories</span></div>
            <div><strong>{telecom.plan_summary?.priced_plans || 0}</strong><span>forfaits tarifés</span></div>
          </div>
        </div>

        <div className="telecom-business-grid">
          <article className="telecom-chart-card">
            <header><h3>Couverture du catalogue</h3><Layers3 size={18} /></header>
            {offerCategories.length ? (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={offerCategories} layout="vertical" margin={{ left: 18 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis type="category" dataKey="category" width={105} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#00a5df" name="Offres actives" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : <p className="telecom-empty">Aucune catégorie disponible.</p>}
          </article>

          <article className="telecom-chart-card">
            <header><h3>Demandes B2B principales</h3><BarChart3 size={18} /></header>
            {labelledDemandIntents.length ? (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={labelledDemandIntents}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} interval={0} angle={-18} height={62} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#00539b" name="Questions" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : <p className="telecom-empty">Pas encore assez de conversations.</p>}
          </article>

          <article className="telecom-list-card">
            <header><h3>Offres les plus citées</h3><FileText size={18} /></header>
            {mostCitedOffers.length ? mostCitedOffers.map((offer, index) => (
              <div className="telecom-ranked-row" key={`${offer.title}-${index}`}>
                <span>{index + 1}</span>
                <b>{offer.title}</b>
                <strong>{offer.citation_count}</strong>
              </div>
            )) : <p className="telecom-empty">Aucune citation enregistrée sur 30 jours.</p>}
          </article>

          <article className="telecom-list-card">
            <header><h3>Besoins non couverts</h3><AlertTriangle size={18} /></header>
            {unmetNeeds.length ? unmetNeeds.map((need, index) => (
              <div className="telecom-ranked-row warning" key={`${need.intent}-${index}`}>
                <span>{index + 1}</span>
                <b>{intentLabels[need.intent] || need.intent}</b>
                <strong>{need.occurrences}</strong>
              </div>
            )) : <p className="telecom-empty">Aucun besoin ouvert non couvert.</p>}
          </article>
        </div>
      </section>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Conversation Trend Chart */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Tendance des conversations</h2>
            <BarChart3 size={20} className="text-gray-400" />
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={conversationTrends}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tickFormatter={(value) => new Date(value).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' })} />
              <YAxis />
              <Tooltip labelFormatter={(value) => new Date(value).toLocaleDateString('fr-FR')} />
              <Legend />
              <Line type="monotone" dataKey="count" stroke="#00a5df" strokeWidth={3} name="Conversations" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Top Intents Chart */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Intentions principales</h2>
            <PieChart size={20} className="text-gray-400" />
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={intentTrends}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="intent" tick={{ fontSize: 12 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#0066CC" name="Fréquence" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Feedback Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Feedback Total</h2>
            <ThumbsUp size={20} className="text-gray-400" />
          </div>
          <div className="text-4xl font-bold text-center py-4">
            {feedbackAnalytics.total_feedback || 0}
          </div>
          <div className="flex justify-around mt-4">
            <div className="text-center">
              <div className="text-2xl font-bold text-green-500">
                {feedbackAnalytics.thumbs_up || 0}
              </div>
              <div className="text-sm text-gray-600">👍 Positif</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-red-500">
                {feedbackAnalytics.thumbs_down || 0}
              </div>
              <div className="text-sm text-gray-600">👎 Négatif</div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Taux de satisfaction</h2>
            <TrendingUp size={20} className="text-gray-400" />
          </div>
          <div className="text-4xl font-bold text-center py-4 text-tt-blue">
            {asNumber(feedbackAnalytics.satisfaction_rate).toFixed(1)}%
          </div>
          <div className="mt-4 bg-gray-200 rounded-full h-2">
            <div
              className="bg-tt-blue h-2 rounded-full transition-all"
              style={{ width: `${feedbackAnalytics.satisfaction_rate || 0}%` }}
            />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Score de qualité</h2>
            <CheckCircle size={20} className="text-gray-400" />
          </div>
          <div className="text-4xl font-bold text-center py-4 text-green-500">
            {asNumber(qualityMetrics.response_quality?.score).toFixed(1)}/100
          </div>
          <div className="flex items-center justify-center space-x-2 mt-4">
            <span className={`px-2 py-1 rounded text-sm ${
              qualityMetrics.response_quality?.trend === 'improving'
                ? 'bg-green-100 text-green-800'
                : qualityMetrics.response_quality?.trend === 'declining'
                ? 'bg-red-100 text-red-800'
                : 'bg-gray-100 text-gray-800'
            }`}>
              {qualityMetrics.response_quality?.trend === 'improving' ? '↗ Amélioration' :
               qualityMetrics.response_quality?.trend === 'declining' ? '↘ Déclin' : '→ Stable'}
            </span>
          </div>
        </div>
      </div>

      {/* Quality Metrics */}
      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold">Métriques de qualité</h2>
          <Download
            size={20}
            className="text-gray-400 cursor-pointer hover:text-gray-600"
            title="Télécharger le rapport"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Improvement Areas */}
          <div>
            <h3 className="font-medium mb-4">Zones d'amélioration</h3>
            {qualityMetrics.improvement_areas?.length > 0 ? (
              <div className="space-y-3">
                {qualityMetrics.improvement_areas.map((area, index) => (
                  <div
                    key={index}
                    className={`p-3 rounded-lg border ${
                      area.severity === 'high'
                        ? 'bg-red-50 border-red-200'
                        : 'bg-yellow-50 border-yellow-200'
                    }`}
                  >
                    <div className="flex items-start space-x-2">
                      <AlertTriangle
                        size={16}
                        className={area.severity === 'high' ? 'text-red-500' : 'text-yellow-500'}
                      />
                      <div>
                        <p className="font-medium text-sm">{area.description}</p>
                        <p className="text-xs text-gray-600 mt-1">
                          Sévérité: {area.severity === 'high' ? 'Haute' : 'Moyenne'}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <CheckCircle size={48} className="mx-auto mb-2 text-green-500" />
                <p>Aucune zone d'amélioration détectée</p>
              </div>
            )}
          </div>

          {/* Top Performing Responses */}
          <div>
            <h3 className="font-medium mb-4">Réponses les plus performantes</h3>
            {qualityMetrics.top_performing_responses?.length > 0 ? (
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {qualityMetrics.top_performing_responses.slice(0, 5).map((response, index) => (
                  <div key={index} className="p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-sm">#{index + 1}</span>
                      <div className="flex items-center space-x-1">
                        <ThumbsUp size={14} className="text-green-500" />
                        <span className="text-sm font-medium">{asNumber(response.avg_rating).toFixed(1)}</span>
                      </div>
                    </div>
                    <p className="text-xs text-gray-600 mt-1 truncate">
                      {response.response}
                    </p>
                    <p className="text-xs text-gray-400 mt-1">
                      Intention: {response.intent}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <FileText size={48} className="mx-auto mb-2" />
                <p>Pas assez de données</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <button
          onClick={() => window.location.href = '/admin/feedback'}
          className="card hover:shadow-xl transition-shadow text-left"
        >
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-tt-blue rounded-lg">
              <ThumbsUp size={20} className="text-white" />
            </div>
            <div>
              <h3 className="font-medium">Gérer les feedbacks</h3>
              <p className="text-sm text-gray-600">Voir et analyser les retours utilisateurs</p>
            </div>
          </div>
        </button>

        <button
          onClick={() => window.open('tel:1298')}
          className="card hover:shadow-xl transition-shadow text-left"
        >
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-tt-red rounded-lg">
              <Phone size={20} className="text-white" />
            </div>
            <div>
              <h3 className="font-medium">Support Pro</h3>
              <p className="text-sm text-gray-600">Contacter le support 24/7</p>
            </div>
          </div>
        </button>

        <button
          className="card hover:shadow-xl transition-shadow text-left"
        >
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-green-500 rounded-lg">
              <FileText size={20} className="text-white" />
            </div>
            <div>
              <h3 className="font-medium">Exporter les données</h3>
              <p className="text-sm text-gray-600">Télécharger les rapports</p>
            </div>
          </div>
        </button>
      </div>
    </div>
  );
};

export default AdminDashboard;
