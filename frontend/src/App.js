import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import AdminDashboard from './pages/AdminDashboard';
import ClientChatPage from './pages/ClientChatPage';
import FeedbackDashboard from './pages/FeedbackDashboard';
import SettingsPage from './pages/SettingsPage';
import RagQualityPage from './pages/RagQualityPage';

// Protected Route Component
const ProtectedRoute = ({ children, requireAdmin = false }) => {
  const { user, isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (requireAdmin && user?.role !== 'admin') {
    return <Navigate to="/chat" replace />;
  }

  return requireAdmin ? <Layout>{children}</Layout> : children;
};

// Public Route Component
const PublicRoute = ({ children }) => {
  const { user, isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="spinner"></div>
      </div>
    );
  }

  // Guest chat sessions are server-side identities used to isolate conversations.
  // They must never prevent access to the administrator credential form.
  if (isAuthenticated && user?.role !== 'guest') {
    return user?.role === 'admin' 
      ? <Navigate to="/admin" replace />
      : <Navigate to="/chat" replace />;
  }

  return children;
};

function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Routes>
        {/* Public Routes */}
        <Route 
          path="/login" 
          element={
            <PublicRoute>
              <LoginPage />
            </PublicRoute>
          } 
        />
        
        {/* Client Routes */}
        <Route 
          path="/chat" 
          element={<ClientChatPage />} 
        />
        
        {/* Admin Routes */}
        <Route 
          path="/admin" 
          element={
            <ProtectedRoute requireAdmin>
              <AdminDashboard />
            </ProtectedRoute>
          } 
        />
        
        <Route 
          path="/admin/feedback" 
          element={
            <ProtectedRoute requireAdmin>
              <FeedbackDashboard />
            </ProtectedRoute>
          } 
        />
        
        <Route 
          path="/admin/rag-quality"
          element={
            <ProtectedRoute requireAdmin>
              <RagQualityPage />
            </ProtectedRoute>
          }
        />

        <Route 
          path="/admin/settings" 
          element={
            <ProtectedRoute requireAdmin>
              <SettingsPage />
            </ProtectedRoute>
          } 
        />
        
        {/* Default Route */}
        <Route 
          path="/" 
          element={<Navigate to="/chat" replace />} 
        />
        
        {/* 404 Route */}
        <Route 
          path="*" 
          element={
            <div className="min-h-screen flex items-center justify-center">
              <div className="text-center">
                <h1 className="text-4xl font-bold text-gray-900 mb-4">404</h1>
                <p className="text-gray-600 mb-4">Page non trouvée</p>
                <button 
                  onClick={() => window.history.back()}
                  className="btn-primary"
                >
                  Retour
                </button>
              </div>
            </div>
          } 
        />
      </Routes>
    </div>
  );
}

export default App;
