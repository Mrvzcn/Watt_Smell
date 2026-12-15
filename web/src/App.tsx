import { createBrowserRouter, Navigate, RouterProvider, type RouteObject } from 'react-router'
import { AuthProvider } from '@/auth/AuthContext'
import { RequireAuth, RequireRole } from '@/auth/guards'
import { AppLayout } from '@/components/AppLayout'
import { ToastProvider } from '@/components/Toast'
import { AdminPage } from '@/pages/AdminPage'
import { ComingSoonPage } from '@/pages/ComingSoonPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { FixPage } from '@/pages/FixPage'
import { HistoryPage } from '@/pages/HistoryPage'
import { LatestAnalysisRedirect } from '@/pages/LatestAnalysisRedirect'
import { LoginPage } from '@/pages/LoginPage'
import { MeasurementsPage } from '@/pages/MeasurementsPage'
import { NewAnalysisPage } from '@/pages/NewAnalysisPage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { ProjectsPage } from '@/pages/ProjectsPage'
import { ResultsPage } from '@/pages/ResultsPage'
import { SplashPage } from '@/pages/SplashPage'

export const routes: RouteObject[] = [
  { path: '/', element: <SplashPage /> },
  { path: '/login', element: <LoginPage /> },
  {
    element: (
      <RequireAuth>
        <AppLayout />
      </RequireAuth>
    ),
    children: [
      { path: '/dashboard', element: <DashboardPage /> },
      { path: '/projects', element: <ProjectsPage /> },
      { path: '/analyses/new', element: <NewAnalysisPage /> },
      { path: '/analyses/latest', element: <LatestAnalysisRedirect to="results" /> },
      { path: '/analyses/latest/fix', element: <LatestAnalysisRedirect to="fix" /> },
      { path: '/analyses/:id', element: <ResultsPage /> },
      { path: '/analyses/:id/fix/:findingId', element: <FixPage /> },
      { path: '/measurements', element: <MeasurementsPage /> },
      { path: '/history', element: <HistoryPage /> },
      // Raporlar ekranı henüz yok (P1); PDF rapor şimdilik Analiz Geçmişi'nde.
      { path: '/reports', element: <Navigate to="/history" replace /> },
      {
        path: '/admin',
        element: (
          <RequireRole role="admin">
            <AdminPage />
          </RequireRole>
        ),
      },
      {
        path: '/settings',
        element: <ComingSoonPage title="Ayarlar" icon="sliders" text="Hesap, bildirim ve analiz ayarları burada olacak. Bu ekran P2 önceliğinde; tasarımı henüz yapılmadı." />,
      },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
]

const router = createBrowserRouter(routes)

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>
  )
}
