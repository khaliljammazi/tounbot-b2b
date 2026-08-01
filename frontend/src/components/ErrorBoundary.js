import React from 'react';

class ErrorBoundary extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error, info) {
    console.error('Application error', error, info);
    fetch('/api/v1/csrf', { credentials: 'include' })
      .then(response => response.json())
      .then(({ csrf_token: csrfToken }) => fetch('/api/v1/client-errors', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': csrfToken
        },
        body: JSON.stringify({
          message: error?.stack || error?.message || String(error),
          component_stack: info?.componentStack || '',
          page: window.location.href
        })
      }))
      .catch(reportError => console.warn('Could not report client error', reportError));
  }

  render() {
    if (this.state.failed) {
      return <main className="welcome-card">
        <h1>TounBot a rencontré un problème</h1>
        <p>Vos données n’ont pas été modifiées. Rechargez l’application pour réessayer.</p>
        <button className="new-chat" onClick={() => window.location.reload()}>Recharger</button>
      </main>;
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
