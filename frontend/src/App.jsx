import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import CompanyProfilePage from "./pages/CompanyProfilePage";
import DashboardPage from "./pages/DashboardPage";
import DecisionStudioPage from "./pages/DecisionStudioPage";
import { AdminUsersPage, HistoryPage } from "./pages/HistoryAdminPage";
import LoginPage from "./pages/LoginPage";
import TenderDetailPage from "./pages/TenderDetailPage";
import TendersPage from "./pages/TendersPage";

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">
        Verifying session...
      </div>
    );
  }
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="tenders" element={<TendersPage />} />
            <Route path="tenders/:tenderId" element={<TenderDetailPage />} />
            <Route path="analysis" element={<DecisionStudioPage />} />
            <Route path="company" element={<CompanyProfilePage />} />
            <Route path="history" element={<HistoryPage />} />
            <Route path="admin" element={<AdminUsersPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
