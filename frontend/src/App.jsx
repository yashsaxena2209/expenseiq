import { BrowserRouter, Route, Routes } from 'react-router';

import AppLayout from './components/AppLayout.jsx';
import { PublicOnly, RequireAuth } from './components/RouteGuards.jsx';
import { AuthProvider } from './hooks/useAuth.jsx';
import ComingSoonPage from './pages/ComingSoonPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import LandingPage from './pages/LandingPage.jsx';
import LoginPage from './pages/LoginPage.jsx';
import NotFoundPage from './pages/NotFoundPage.jsx';
import RegisterPage from './pages/RegisterPage.jsx';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />

          <Route element={<PublicOnly />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>

          <Route element={<RequireAuth />}>
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route
                path="/expenses"
                element={
                  <ComingSoonPage
                    title="Expenses"
                    description="Add, edit and review your spending."
                    note="The expense list and add/edit forms are being built next."
                  />
                }
              />
              <Route
                path="/budgets"
                element={
                  <ComingSoonPage
                    title="Budgets"
                    description="Monthly spending limits per category."
                    note="Monthly category budgets arrive on Day 3."
                  />
                }
              />
              <Route
                path="/flagged"
                element={
                  <ComingSoonPage
                    title="Flagged expenses"
                    description="Unusual transactions to review. A flag means unusual, not fraud."
                    note="Anomaly detection arrives on Day 4."
                  />
                }
              />
            </Route>
          </Route>

          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
