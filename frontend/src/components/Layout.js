import React from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  LayoutDashboard, 
  MessageSquare, 
  ThumbsUp, 
  Settings, 
  FlaskConical,
  LogOut,
  Menu,
  X
} from 'lucide-react';
import ttLogo from '../assets/tt-logo.svg';

const Layout = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = React.useState(false);

  React.useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  const handleLogout = () => {
    logout();
  };

  const isAdmin = user?.role === 'admin';

  return (
    <div className="admin-shell min-h-screen bg-gray-50 flex">
      {/* Mobile menu button */}
      <button
        className="admin-mobile-toggle lg:hidden fixed top-4 right-4 z-50 p-2 bg-white rounded-lg shadow-md"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        aria-label={sidebarOpen ? 'Fermer la navigation' : 'Ouvrir la navigation'}
        aria-expanded={sidebarOpen}
      >
        {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
      </button>

      {/* Sidebar */}
      <aside className={`
        admin-sidebar fixed lg:static inset-y-0 left-0 z-40 w-64 text-white 
        transform transition-transform duration-300 ease-in-out
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'} lg:translate-x-0
      `}>
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="p-6 border-b border-gray-700">
            <div className="flex items-center space-x-3">
              <div className="admin-brand-logo">
                <img src={ttLogo} alt="Tunisie Telecom" />
              </div>
              <div>
                <h1 className="text-lg font-bold">TounBot B2B</h1>
                <p className="text-xs text-gray-400">Tunisie Telecom</p>
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-2">
            <NavLink
              to="/chat"
              icon={<MessageSquare size={20} />}
              label="Chatbot"
              onClick={() => setSidebarOpen(false)}
            />
            
            {isAdmin && (
              <>
                <NavLink
                  to="/admin/rag-quality"
                  icon={<FlaskConical size={20} />}
                  label="Qualité RAG"
                  onClick={() => setSidebarOpen(false)}
                />
                <NavLink
                  to="/admin"
                  icon={<LayoutDashboard size={20} />}
                  label="Dashboard"
                  onClick={() => setSidebarOpen(false)}
                />
                <NavLink
                  to="/admin/feedback"
                  icon={<ThumbsUp size={20} />}
                  label="Feedback"
                  onClick={() => setSidebarOpen(false)}
                />
                <NavLink
                  to="/admin/settings"
                  icon={<Settings size={20} />}
                  label="Paramètres"
                  onClick={() => setSidebarOpen(false)}
                />
              </>
            )}
          </nav>

          {/* User info & logout */}
          <div className="p-4 border-t border-gray-700">
            <div className="flex items-center space-x-3 mb-4">
              <div className="w-10 h-10 bg-tt-blue rounded-full flex items-center justify-center">
                <span className="font-semibold">
                  {user?.display_name?.charAt(0).toUpperCase() || 'U'}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">
                  {user?.display_name || 'Utilisateur'}
                </p>
                <p className="text-xs text-gray-400 truncate">
                  {user?.username}
                </p>
              </div>
            </div>
            
            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-center space-x-2 p-3 rounded-lg bg-gray-800 hover:bg-gray-700 transition-colors"
            >
              <LogOut size={18} />
              <span>Déconnexion</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="admin-main flex-1 min-w-0 overflow-auto">
        <div className="admin-content p-4 lg:p-8">
          {children || <Outlet />}
        </div>
      </main>

      {/* Overlay for mobile */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </div>
  );
};

// NavLink component
const NavLink = ({ to, icon, label, onClick }) => {
  const location = useLocation();
  const isActive = location.pathname === to;

  return (
    <Link
      to={to}
      onClick={onClick}
      className={`
        flex items-center space-x-3 p-3 rounded-lg transition-colors
        admin-nav-link ${isActive ? 'active text-white' : 'text-gray-300'}
      `}
    >
      {icon}
      <span>{label}</span>
    </Link>
  );
};

export default Layout;
