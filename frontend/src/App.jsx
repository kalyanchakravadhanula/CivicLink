
import React from 'react';
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  Outlet,
} from 'react-router-dom';

import {
  AuthProvider,
  useAuth,
} from './context/AuthContext';

import { NotificationProvider } from './context/NotificationContext';

import { Navbar } from './components/common/Navbar';
import { Sidebar } from './components/common/Sidebar';
import { Footer } from './components/common/Footer';
import { ProtectedRoute } from './components/common/ProtectedRoute';

import { Login } from './pages/auth/Login';
import { Register } from './pages/auth/Register';

import { PublicHome } from './pages/public/PublicHome';
import { Services } from './pages/public/Services';
import { TrackComplaint } from './pages/public/TrackComplaint';
import { CityPulse } from './pages/public/CityPulse';
import { About } from './pages/public/About';
import { Help } from './pages/public/Help';

import { CitizenDashboard } from './pages/citizen/CitizenDashboard';
import { CreateComplaint } from './pages/citizen/CreateComplaint';
import { ComplaintDetail } from './pages/citizen/ComplaintDetail';

import { OfficerDashboard } from './pages/officer/OfficerDashboard';
import { DeptHeadDashboard } from './pages/department/DeptHeadDashboard';
import { AuthorityDashboard } from './pages/authority/AuthorityDashboard';
import AdminAccounts from './pages/authority/AdminAccounts';
import { FieldEmployeeDashboard } from './pages/field/FieldEmployeeDashboard';

import { ChatbotWidget } from './components/ChatbotWidget';

const OVERSIGHT_ROLES = ['AUTHORITY', 'DISTRICT_AUTHORITY', 'HIGHER_AUTHORITY', 'REPRESENTATIVE', 'MINISTER', 'DEPUTY_CM', 'CHIEF_MINISTER', 'ADMIN'];

/**
 * Redirect authenticated users to their role-specific dashboard.
 */
const HomeRoleRedirect = () => {
  const { user } = useAuth();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  switch (user.role) {
    case 'CITIZEN':
      return <CitizenDashboard />;

    case 'OFFICER':
      return <OfficerDashboard />;

    case 'FIELD_EMPLOYEE':
      return <FieldEmployeeDashboard />;

    case 'DEPT_HEAD':
      return <DeptHeadDashboard />;

    case 'AUTHORITY':
    case 'DISTRICT_AUTHORITY':
    case 'HIGHER_AUTHORITY':
    case 'REPRESENTATIVE':
    case 'MINISTER':
    case 'DEPUTY_CM':
    case 'CHIEF_MINISTER':
      return <AuthorityDashboard />;

    case 'ADMIN':
      return <Navigate to="/admin/accounts" replace />;

    default:
      return <CitizenDashboard />;
  }
};

/**
 * Public website layout.
 * Includes the public header, page content, and footer.
 */
const PublicLayout = () => {
  return (
    <div className="app-container">
      <Navbar />

      <main className="public-main-content">
        <Outlet />
      </main>

      <Footer />
    </div>
  );
};

/**
 * Authenticated application layout.
 * Includes the application navbar, sidebar, page content, and footer.
 */
const AppShell = () => {
  return (
    <div className="app-container">
      <Navbar />

      <div className="app-main-layout">
        <Sidebar />

        <main className="main-content">
          <Outlet />
        </main>
      </div>

      <Footer />
    </div>
  );
};

/**
 * Main CivicLink application.
 */
export const App = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        <NotificationProvider>
          <Routes>
            {/* Public website routes */}
            <Route element={<PublicLayout />}>
              <Route
                path="/"
                element={<PublicHome />}
              />

              <Route
                path="/services"
                element={<Services />}
              />

              <Route
                path="/track"
                element={<TrackComplaint />}
              />

              <Route
                path="/city-pulse"
                element={<CityPulse />}
              />

              <Route
                path="/about"
                element={<About />}
              />

              <Route
                path="/help"
                element={<Help />}
              />

              <Route
                path="/login"
                element={<Login />}
              />

              <Route
                path="/register"
                element={<Register />}
              />
            </Route>

            {/* Authenticated application routes */}
            <Route element={<AppShell />}>
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <HomeRoleRedirect />
                  </ProtectedRoute>
                }
              />

              {/* Citizen routes */}
              <Route
                path="/create-complaint"
                element={
                  <ProtectedRoute
                    allowedRoles={['CITIZEN', 'ADMIN']}
                  >
                    <CreateComplaint />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/my-complaints"
                element={
                  <ProtectedRoute
                    allowedRoles={['CITIZEN', 'ADMIN']}
                  >
                    <CitizenDashboard />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/complaints/:id"
                element={
                  <ProtectedRoute>
                    <ComplaintDetail />
                  </ProtectedRoute>
                }
              />

              {/* Officer routes */}
              <Route
                path="/officer-queue"
                element={
                  <ProtectedRoute
                    allowedRoles={['OFFICER', 'ADMIN']}
                  >
                    <OfficerDashboard />
                  </ProtectedRoute>
                }
              />

              {/* Field employee routes */}
              <Route
                path="/field-queue"
                element={
                  <ProtectedRoute
                    allowedRoles={['FIELD_EMPLOYEE', 'ADMIN']}
                  >
                    <FieldEmployeeDashboard />
                  </ProtectedRoute>
                }
              />

              {/* Department head routes */}
              <Route
                path="/triage-queue"
                element={
                  <ProtectedRoute
                    allowedRoles={['DEPT_HEAD', 'ADMIN']}
                  >
                    <DeptHeadDashboard />
                  </ProtectedRoute>
                }
              />

              {/* Executive authority routes */}
              <Route
                path="/executive-analytics"
                element={
                  <ProtectedRoute
                    allowedRoles={OVERSIGHT_ROLES}
                  >
                    <AuthorityDashboard />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/city-heatmap"
                element={
                  <ProtectedRoute
                    allowedRoles={OVERSIGHT_ROLES}
                  >
                    <AuthorityDashboard />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/reports"
                element={
                  <ProtectedRoute
                    allowedRoles={OVERSIGHT_ROLES}
                  >
                    <AuthorityDashboard />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/admin/accounts"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <AdminAccounts />
                  </ProtectedRoute>
                }
              />
            </Route>

            {/* Redirect unknown routes to the public homepage */}
            <Route
              path="*"
              element={<Navigate to="/" replace />}
            />
          </Routes>

          {/* Civic assistant widget */}
          <ChatbotWidget />
        </NotificationProvider>
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;
