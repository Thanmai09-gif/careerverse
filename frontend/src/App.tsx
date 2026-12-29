import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { AdminPage } from "./pages/AdminPage";
import { AuthPage } from "./pages/AuthPage";
import { CareerHubPage } from "./pages/CareerHubPage";
import { CompetencyPage } from "./pages/CompetencyPage";
import { DashboardPage } from "./pages/DashboardPage";
import { IndustryHubPage } from "./pages/IndustryHubPage";
import { JobDetailPage } from "./pages/JobDetailPage";
import { LandingPage } from "./pages/LandingPage";
import { LearningStudioPage } from "./pages/LearningStudioPage";
import { ProfilePage } from "./pages/ProfilePage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/career" element={<ProtectedRoute><CareerHubPage /></ProtectedRoute>} />
          <Route path="/competencies" element={<ProtectedRoute><CompetencyPage /></ProtectedRoute>} />
          <Route path="/learning" element={<ProtectedRoute><LearningStudioPage /></ProtectedRoute>} />
          <Route path="/industry" element={<ProtectedRoute><IndustryHubPage /></ProtectedRoute>} />
          <Route path="/industry/:jobId" element={<ProtectedRoute><JobDetailPage /></ProtectedRoute>} />
          <Route path="/admin" element={<ProtectedRoute><AdminPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
