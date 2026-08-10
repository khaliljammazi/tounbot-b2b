import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';
import ttLogo from '../assets/tt-logo.svg';
import usePublicConfig from '../hooks/usePublicConfig';
import { 
  MessageSquare, 
  Lock, 
  User, 
  Eye, 
  EyeOff,
  Loader2
} from 'lucide-react';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login, register, loading } = useAuth();
  const publicConfig = usePublicConfig();
  const [isLogin, setIsLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [formData, setFormData] = useState({
    username: '',
    password: '',
    display_name: '',
    email: ''
  });
  const [isLoading, setIsLoading] = useState(false);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    if (isLogin) {
      // Login
      const result = await login(formData.username, formData.password);
      if (result.success) {
        toast.success('Connexion réussie !');
        navigate(result.user?.role === 'admin' ? '/admin' : '/chat');
      } else {
        toast.error(result.message);
      }
    } else {
      // Register
      if (formData.password.length < 8) {
        toast.error('Le mot de passe doit contenir au moins 8 caractères');
        setIsLoading(false);
        return;
      }

      const result = await register({
        username: formData.username,
        password: formData.password,
        display_name: formData.display_name || formData.username,
        email: formData.email
      });

      if (result.success) {
        toast.success('Compte créé avec succès !');
        // Auto login after registration
        const loginResult = await login(formData.username, formData.password);
        if (loginResult.success) {
          navigate('/chat');
        }
      } else {
        toast.error(result.message);
      }
    }

    setIsLoading(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="animate-spin" size={32} />
      </div>
    );
  }

  return (
    <div className="login-page min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo and Title */}
        <div className="text-center mb-8">
          <div className="login-logo-wrap inline-flex items-center justify-center mb-4">
            <img className="login-logo" src={ttLogo} alt="Tunisie Telecom" />
          </div>
          <h1 className="text-3xl font-bold text-white mb-2">TounBot B2B</h1>
          <p className="text-gray-300">
            Assistant virtuel Tunisie Telecom pour les entreprises
          </p>
        </div>

        {/* Form Card */}
        <div className="login-card bg-white rounded-2xl shadow-2xl p-8">
          <div className="flex mb-6 bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => setIsLogin(true)}
              className={`flex-1 py-2 px-4 rounded-md transition-all ${
                isLogin
                  ? 'bg-white shadow text-tt-red font-semibold'
                  : 'text-gray-600'
              }`}
            >
              Connexion
            </button>
            <button
              onClick={() => setIsLogin(false)}
              className={`flex-1 py-2 px-4 rounded-md transition-all ${
                !isLogin
                  ? 'bg-white shadow text-tt-red font-semibold'
                  : 'text-gray-600'
              }`}
            >
              Inscription
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Username */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Nom d'utilisateur
              </label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
                <input
                  type="text"
                  name="username"
                  value={formData.username}
                  onChange={handleChange}
                  className="input-field pl-10"
                  placeholder="Entrez votre nom d'utilisateur"
                  required
                  minLength={3}
                />
              </div>
            </div>

            {!isLogin && (
              <>
                {/* Display Name */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Nom affiché
                  </label>
                  <input
                    type="text"
                    name="display_name"
                    value={formData.display_name}
                    onChange={handleChange}
                    className="input-field"
                    placeholder="Votre nom (optionnel)"
                  />
                </div>

                {/* Email */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Email
                  </label>
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    className="input-field"
                    placeholder="votre@email.com (optionnel)"
                  />
                </div>
              </>
            )}

            {/* Password */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Mot de passe
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  className="input-field pl-10 pr-10"
                  placeholder="Entrez votre mot de passe"
                  required
                  minLength={8}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600"
                >
                  {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
              {!isLogin && (
                <p className="text-xs text-gray-500 mt-1">
                  Minimum 8 caractères
                </p>
              )}
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full btn-primary flex items-center justify-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? (
                <>
                  <Loader2 className="animate-spin" size={20} />
                  <span>Chargement...</span>
                </>
              ) : (
                <>
                  <MessageSquare size={20} />
                  <span>{isLogin ? 'Se connecter' : 'S\'inscrire'}</span>
                </>
              )}
            </button>
          </form>

          {/* Support Info */}
          <div className="mt-6 text-center text-sm text-gray-500">
            <p>Besoin d'aide ? Contactez le</p>
            <p className="font-semibold text-tt-red">{publicConfig.tunisietelecom.support_number} (Support Pro 24/7)</p>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-8 text-center text-gray-400 text-sm">
          <p>© {new Date().getFullYear()} Tunisie Telecom. Tous droits réservés.</p>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
