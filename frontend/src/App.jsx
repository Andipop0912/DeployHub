import { Routes, Route } from 'react-router-dom';
import ProtectedRoute from './components/ProtectedRoute';
import AppLayout from './components/layout/AppLayout';

// Public pages
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';

// Protected pages
import DashboardPage from './pages/DashboardPage';
import ApplicationsPage from './pages/ApplicationsPage';
import ApplicationDetailsPage from './pages/ApplicationDetailsPage';
import InfrastructurePage from './pages/InfrastructurePage';
import NewDeploymentPage from './pages/NewDeploymentPage';
import LiveDeploymentPage from './pages/LiveDeploymentPage';
import SettingsPage from './pages/SettingsPage';
import DeploymentsPage from './pages/DeploymentsPage';

function ProtectedLayout({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      {/* Protected Routes */}
      <Route path="/dashboard" element={<ProtectedLayout><DashboardPage /></ProtectedLayout>} />
      <Route path="/applications" element={<ProtectedLayout><ApplicationsPage /></ProtectedLayout>} />
      <Route path="/applications/:id" element={<ProtectedLayout><ApplicationDetailsPage /></ProtectedLayout>} />
      <Route path="/infrastructure" element={<ProtectedLayout><InfrastructurePage /></ProtectedLayout>} />
      <Route path="/new-deployment" element={<ProtectedLayout><NewDeploymentPage /></ProtectedLayout>} />
      <Route path="/deployments/:id/live" element={<ProtectedLayout><LiveDeploymentPage /></ProtectedLayout>} />
      <Route path="/deployments" element={<ProtectedLayout><DeploymentsPage /></ProtectedLayout>} />
      <Route path="/settings" element={<ProtectedLayout><SettingsPage /></ProtectedLayout>} />

      {/* Fallback */}
      <Route path="*" element={
        <div className="min-h-screen bg-background flex items-center justify-center text-center">
          <div>
            <h1 className="font-section-header text-6xl font-bold text-primary mb-4">404</h1>
            <p className="text-on-surface-variant mb-8">Page not found</p>
            <a href="/" className="glow-button-primary px-6 py-3 rounded-lg text-on-primary-container font-semibold inline-block">Go Home</a>
          </div>
        </div>
      } />
    </Routes>
  );
}
