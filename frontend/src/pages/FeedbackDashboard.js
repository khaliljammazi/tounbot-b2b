import React, { useState, useEffect, useCallback } from 'react';
import {
  ThumbsUp,
  ThumbsDown,
  Star,
  MessageSquare,
  Search,
  Download,
  CheckCircle,
  XCircle,
  AlertTriangle,
  MoreHorizontal,
  RefreshCw,
  Calendar
} from 'lucide-react';
import { adminAPI } from '../services/api';
import toast from 'react-hot-toast';

const FeedbackDashboard = () => {
  const [feedbacks, setFeedbacks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    type: '',
    search: '',
    page: 1
  });
  const [selectedFeedback, setSelectedFeedback] = useState(null);
  const [pagination, setPagination] = useState({ page: 1, pages: 1, total: 0 });

  const loadFeedbacks = useCallback(async () => {
    setLoading(true);
    try {
      const response = await adminAPI.getFeedback({
        type: filters.type || undefined,
        search: filters.search || undefined,
        page: filters.page,
        limit: 20
      });

      if (response.data.success) {
        setFeedbacks(response.data.feedbacks);
        setPagination(response.data.pagination);
      }
    } catch (error) {
      toast.error('Erreur lors du chargement des feedbacks');
      console.error('Error loading feedbacks:', error);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadFeedbacks();
  }, [loadFeedbacks]);

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({
      ...prev,
      [key]: value,
      page: key === 'page' ? value : 1
    }));
  };

  const exportFeedbacks = async () => {
    try {
      const response = await adminAPI.exportFeedback({
        type: filters.type || undefined,
        search: filters.search || undefined
      });
      const url = window.URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `feedback-tounbot-${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Export CSV téléchargé');
    } catch (error) {
      toast.error("Impossible d'exporter les feedbacks");
      console.error('Feedback export error:', error);
    }
  };

  const FeedbackCard = ({ feedback }) => {
    const feedbackTypeConfig = {
      thumbs_up: { icon: ThumbsUp, color: 'text-green-500', bg: 'bg-green-100', label: '👍 Positif' },
      thumbs_down: { icon: ThumbsDown, color: 'text-red-500', bg: 'bg-red-100', label: '👎 Négatif' },
      star_rating: { icon: Star, color: 'text-yellow-500', bg: 'bg-yellow-100', label: '⭐ Évaluation' },
      report_issue: { icon: AlertTriangle, color: 'text-orange-500', bg: 'bg-orange-100', label: '⚠️ Problème' }
    };

    const config = feedbackTypeConfig[feedback.feedback_type] || feedbackTypeConfig.star_rating;
    const FeedbackIcon = config.icon;

    return (
      <div
        className={`card hover:shadow-xl transition-all cursor-pointer ${
          selectedFeedback?.id === feedback.id ? 'ring-2 ring-tt-blue' : ''
        }`}
        onClick={() => setSelectedFeedback(selectedFeedback?.id === feedback.id ? null : feedback)}
      >
        <div className="flex items-start justify-between">
          <div className="flex-1">
            {/* User Info */}
            <div className="flex items-center space-x-3 mb-3">
              <div className="w-10 h-10 bg-gray-200 rounded-full flex items-center justify-center">
                <span className="font-semibold text-gray-600">
                  {feedback.display_name?.charAt(0) || 'U'}
                </span>
              </div>
              <div>
                <p className="font-medium">{feedback.display_name || 'Utilisateur'}</p>
                <p className="text-sm text-gray-600">@{feedback.username}</p>
              </div>
            </div>

            {/* Feedback Type */}
            <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full ${config.bg}`}>
              <FeedbackIcon size={16} className={config.color} />
              <span className="text-sm font-medium">{config.label}</span>
            </div>

            {/* Rating if exists */}
            {feedback.rating && (
              <div className="mt-2 flex items-center space-x-1">
                {[...Array(5)].map((_, i) => (
                  <Star
                    key={i}
                    size={16}
                    className={i < feedback.rating ? 'text-yellow-400 fill-current' : 'text-gray-300'}
                  />
                ))}
              </div>
            )}

            {/* Comment */}
            {feedback.comment && (
              <p className="mt-3 text-gray-700 line-clamp-2">{feedback.comment}</p>
            )}

            {/* Timestamp */}
            <div className="mt-3 flex items-center space-x-2 text-sm text-gray-500">
              <Calendar size={14} />
              <span>
                {new Date(feedback.created_at).toLocaleDateString('fr-FR', {
                  day: '2-digit',
                  month: 'short',
                  year: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </span>
            </div>
          </div>

          {/* Actions */}
          <button
            onClick={(e) => {
              e.stopPropagation();
              setSelectedFeedback(selectedFeedback?.id === feedback.id ? null : feedback);
            }}
            className="p-2 hover:bg-gray-100 rounded-lg"
          >
            <MoreHorizontal size={20} />
          </button>
        </div>

        {/* Metadata */}
        {feedback.metadata && (
          <div className="mt-3 pt-3 border-t border-gray-100">
            <details className="text-sm">
              <summary className="cursor-pointer text-gray-600 hover:text-gray-900">
                Métadonnées
              </summary>
              <pre className="mt-2 p-2 bg-gray-50 rounded text-xs overflow-auto">
                {JSON.stringify(feedback.metadata, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>
    );
  };

  const FeedbackDetail = ({ feedback }) => {
    if (!feedback) return null;

    return (
      <div className="card fixed inset-4 z-50 overflow-auto bg-white">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-bold">Détails du feedback</h2>
          <button
            onClick={() => setSelectedFeedback(null)}
            className="p-2 hover:bg-gray-100 rounded-lg"
          >
            <XCircle size={24} />
          </button>
        </div>

        <div className="space-y-6">
          {/* User Information */}
          <div>
            <h3 className="font-medium mb-3">Utilisateur</h3>
            <div className="flex items-center space-x-4">
              <div className="w-16 h-16 bg-gray-200 rounded-full flex items-center justify-center">
                <span className="text-2xl font-semibold text-gray-600">
                  {feedback.display_name?.charAt(0) || 'U'}
                </span>
              </div>
              <div>
                <p className="font-semibold text-lg">{feedback.display_name || 'Utilisateur'}</p>
                <p className="text-gray-600">@{feedback.username}</p>
                <p className="text-sm text-gray-500">ID: {feedback.user_id}</p>
              </div>
            </div>
          </div>

          {/* Feedback Details */}
          <div>
            <h3 className="font-medium mb-3">Feedback</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Type</p>
                <p className="font-medium capitalize">{feedback.feedback_type}</p>
              </div>
              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Conversation ID</p>
                <p className="font-medium">{feedback.conversation_id}</p>
              </div>
              {feedback.rating && (
                <div className="p-3 bg-gray-50 rounded-lg">
                  <p className="text-sm text-gray-600">Note</p>
                  <div className="flex items-center space-x-1">
                    {[...Array(5)].map((_, i) => (
                      <Star
                        key={i}
                        size={16}
                        className={i < feedback.rating ? 'text-yellow-400 fill-current' : 'text-gray-300'}
                      />
                    ))}
                  </div>
                </div>
              )}
              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-600">Date</p>
                <p className="font-medium">
                  {new Date(feedback.created_at).toLocaleDateString('fr-FR')}
                </p>
              </div>
            </div>
          </div>

          {/* Comment */}
          {feedback.comment && (
            <div>
              <h3 className="font-medium mb-3">Commentaire</h3>
              <div className="p-4 bg-gray-50 rounded-lg">
                <p>{feedback.comment}</p>
              </div>
            </div>
          )}

          {/* Pattern Analysis */}
          {feedback.pattern_analysis && (
            <div>
              <h3 className="font-medium mb-3">Analyse des patterns</h3>
              <div className="flex flex-wrap gap-2">
                {Array.isArray(feedback.pattern_analysis) &&
                  feedback.pattern_analysis.map((pattern, index) => (
                    <span
                      key={index}
                      className="px-3 py-1 bg-orange-100 text-orange-800 rounded-full text-sm"
                    >
                      {pattern}
                    </span>
                  ))}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex space-x-3">
            <button
              onClick={() => {
                // In a real app, this would mark as resolved
                toast.success('Feedback marqué comme résolu');
                setSelectedFeedback(null);
              }}
              className="btn-primary flex items-center space-x-2"
            >
              <CheckCircle size={18} />
              <span>Marquer comme résolu</span>
            </button>
            <button
              onClick={() => {
                // In a real app, this would contact the user
                toast.success('Utilisateur notifié');
              }}
              className="btn-secondary flex items-center space-x-2"
            >
              <MessageSquare size={18} />
              <span>Contacter l'utilisateur</span>
            </button>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="feedback-dashboard space-y-6">
      {/* Header */}
      <div className="feedback-toolbar flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard Feedback</h1>
          <p className="text-gray-600 mt-1">Analyse et gestion des retours utilisateurs</p>
        </div>

        <div className="feedback-toolbar-actions flex items-center space-x-3">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
            <input
              type="text"
              placeholder="Rechercher..."
              className="input-field pl-10 w-64"
              value={filters.search}
              onChange={(e) => handleFilterChange('search', e.target.value)}
            />
          </div>

          {/* Filter by Type */}
          <select
            className="input-field w-auto"
            value={filters.type}
            onChange={(e) => handleFilterChange('type', e.target.value)}
          >
            <option value="">Tous les types</option>
            <option value="thumbs_up">👍 Positif</option>
            <option value="thumbs_down">👎 Négatif</option>
            <option value="star_rating">⭐ Évaluation</option>
            <option value="report_issue">⚠️ Problème</option>
          </select>

          {/* Refresh */}
          <button
            onClick={loadFeedbacks}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            title="Actualiser"
          >
            <RefreshCw size={20} />
          </button>

          {/* Export */}
          <button
            onClick={exportFeedbacks}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            title="Exporter"
          >
            <Download size={20} />
          </button>
        </div>
      </div>

      {/* Stats Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-blue-100 rounded-lg">
              <MessageSquare size={20} className="text-blue-500" />
            </div>
            <div>
              <p className="text-sm text-gray-600">Total</p>
              <p className="text-2xl font-bold">{pagination.total}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-green-100 rounded-lg">
              <ThumbsUp size={20} className="text-green-500" />
            </div>
            <div>
              <p className="text-sm text-gray-600">Positifs</p>
              <p className="text-2xl font-bold">
                {feedbacks.filter(f => f.feedback_type === 'thumbs_up').length}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-red-100 rounded-lg">
              <ThumbsDown size={20} className="text-red-500" />
            </div>
            <div>
              <p className="text-sm text-gray-600">Négatifs</p>
              <p className="text-2xl font-bold">
                {feedbacks.filter(f => f.feedback_type === 'thumbs_down').length}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-yellow-100 rounded-lg">
              <Star size={20} className="text-yellow-500" />
            </div>
            <div>
              <p className="text-sm text-gray-600">Note moyenne</p>
              <p className="text-2xl font-bold">
                {feedbacks.length > 0
                  && feedbacks.some(f => f.rating)
                  ? (feedbacks.reduce((sum, f) => sum + (f.rating || 0), 0) / feedbacks.filter(f => f.rating).length).toFixed(1)
                  : '0.0'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Feedback List */}
      {loading ? (
        <div className="flex items-center justify-center h-96">
          <RefreshCw className="animate-spin" size={32} />
        </div>
      ) : feedbacks.length > 0 ? (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {feedbacks.map(feedback => (
              <FeedbackCard key={feedback.id} feedback={feedback} />
            ))}
          </div>

          {/* Pagination */}
          {pagination.pages > 1 && (
            <div className="flex items-center justify-center space-x-2">
              <button
                onClick={() => handleFilterChange('page', Math.max(1, filters.page - 1))}
                disabled={filters.page === 1}
                className="px-4 py-2 bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Précédent
              </button>
              <span className="text-sm text-gray-600">
                Page {filters.page} sur {pagination.pages}
              </span>
              <button
                onClick={() => handleFilterChange('page', Math.min(pagination.pages, filters.page + 1))}
                disabled={filters.page === pagination.pages}
                className="px-4 py-2 bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Suivant
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="text-center py-12">
          <MessageSquare size={48} className="mx-auto mb-4 text-gray-400" />
          <h3 className="text-lg font-medium text-gray-900">Aucun feedback trouvé</h3>
          <p className="text-gray-600 mt-2">
            {filters.type || filters.search
              ? 'Essayez de modifier vos filtres'
              : 'Les feedbacks des utilisateurs apparaîtront ici'}
          </p>
        </div>
      )}

      {/* Selected Feedback Detail Modal */}
      {selectedFeedback && (
        <>
          <div className="fixed inset-0 bg-black bg-opacity-50 z-40" onClick={() => setSelectedFeedback(null)} />
          <FeedbackDetail feedback={selectedFeedback} />
        </>
      )}
    </div>
  );
};

export default FeedbackDashboard;
