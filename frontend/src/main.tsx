import { StrictMode, Suspense, lazy, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./index.css";
import "./i18n";
import { useMe } from "@/lib/auth";
import type { Role } from "@/lib/api";
import { AppLayout } from "@/components/layout/AppLayout";
import { LoginPage } from "@/pages/Login";
import { DashboardPage } from "@/pages/Dashboard";
import { setLanguage } from "@/i18n";
import { useEffect } from "react";

// Login and Dashboard load with the app; every other page is its own chunk.
const UsersPage = lazy(() => import("@/pages/Users").then((m) => ({ default: m.UsersPage })));
const SsoSettingsPage = lazy(() => import("@/pages/SsoSettings").then((m) => ({ default: m.SsoSettingsPage })));
const MailSettingsPage = lazy(() => import("@/pages/MailSettings").then((m) => ({ default: m.MailSettingsPage })));
const SystemPage = lazy(() => import("@/pages/System").then((m) => ({ default: m.SystemPage })));
const AuditPage = lazy(() => import("@/pages/Audit").then((m) => ({ default: m.AuditPage })));
const ConsolesPage = lazy(() => import("@/pages/Consoles").then((m) => ({ default: m.ConsolesPage })));
const VehiclesPage = lazy(() => import("@/pages/Vehicles").then((m) => ({ default: m.VehiclesPage })));
const ImportPage = lazy(() => import("@/pages/Import").then((m) => ({ default: m.ImportPage })));
const StatisticsPage = lazy(() => import("@/pages/Statistics").then((m) => ({ default: m.StatisticsPage })));
const ApiKeysPage = lazy(() => import("@/pages/ApiKeys").then((m) => ({ default: m.ApiKeysPage })));
const BackupPage = lazy(() => import("@/pages/Backup").then((m) => ({ default: m.BackupPage })));
const NotificationsPage = lazy(() => import("@/pages/Notifications").then((m) => ({ default: m.NotificationsPage })));
const ImportSchedulesPage = lazy(() => import("@/pages/ImportSchedules").then((m) => ({ default: m.ImportSchedulesPage })));
const SecurityPage = lazy(() => import("@/pages/Security").then((m) => ({ default: m.SecurityPage })));

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } } });

function RequireAuth({ children, roles }: { children: ReactNode; roles?: Role[] }) {
  const { data: me, isLoading } = useMe();
  useEffect(() => {
    if (me) setLanguage(me.language);
  }, [me?.language]); // eslint-disable-line react-hooks/exhaustive-deps
  if (isLoading) return null;
  if (!me) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(me.role)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <RequireAuth>
                <AppLayout />
              </RequireAuth>
            }
          >
            <Route
              element={
                <Suspense fallback={null}>
                  <Outlet />
                </Suspense>
              }
            >
              <Route index element={<DashboardPage />} />
              <Route path="vehicles" element={<VehiclesPage />} />
              <Route path="consoles" element={<ConsolesPage />} />
              <Route path="import" element={<RequireAuth roles={["admin", "operator"]}><ImportPage /></RequireAuth>} />
              <Route path="import/schedules" element={<RequireAuth roles={["admin", "operator"]}><ImportSchedulesPage /></RequireAuth>} />
              <Route path="statistics" element={<StatisticsPage />} />
              <Route path="admin/api-keys" element={<RequireAuth roles={["admin"]}><ApiKeysPage /></RequireAuth>} />
              <Route path="admin/users" element={<RequireAuth roles={["admin"]}><UsersPage /></RequireAuth>} />
              <Route path="admin/sso" element={<RequireAuth roles={["admin"]}><SsoSettingsPage /></RequireAuth>} />
              <Route path="admin/mail" element={<RequireAuth roles={["admin"]}><MailSettingsPage /></RequireAuth>} />
              <Route path="admin/notifications" element={<RequireAuth roles={["admin"]}><NotificationsPage /></RequireAuth>} />
              <Route path="admin/backup" element={<RequireAuth roles={["admin"]}><BackupPage /></RequireAuth>} />
              <Route path="admin/security" element={<RequireAuth roles={["admin"]}><SecurityPage /></RequireAuth>} />
              <Route path="admin/system" element={<RequireAuth roles={["admin"]}><SystemPage /></RequireAuth>} />
              <Route path="admin/audit" element={<RequireAuth roles={["admin", "operator"]}><AuditPage /></RequireAuth>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
