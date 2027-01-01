import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import AppLayout from "./layouts/AppLayout";
import LandingPage from "./pages/LandingPage";
import AuthPage from "./pages/AuthPage";
import OnboardingPage from "./pages/OnboardingPage";
import OverviewPage from "./pages/app/OverviewPage";
import MyHealthPage from "./pages/app/MyHealthPage";
import NutritionPage from "./pages/app/NutritionPage";
import HealthSupportPage from "./pages/app/HealthSupportPage";
import AIAssistantPage from "./pages/app/AIAssistantPage";
import FamilyAccountPage from "./pages/app/FamilyAccountPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 15000, retry: 1 },
  },
});

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm font-medium" style={{ backgroundColor: "var(--bg)", color: "var(--muted)" }}>
        Loading MomNMe!...
      </div>
    );
  }
  if (!user) return <Navigate to="/auth" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route
              path="/onboarding"
              element={
                <ProtectedRoute>
                  <OnboardingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/app"
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/app/overview" replace />} />
              <Route path="overview" element={<OverviewPage />} />
              <Route path="health" element={<MyHealthPage />} />
              <Route path="nutrition" element={<NutritionPage />} />
              <Route path="support" element={<HealthSupportPage />} />
              <Route path="assistant" element={<AIAssistantPage />} />
              <Route path="family" element={<FamilyAccountPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
