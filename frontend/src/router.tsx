import { createBrowserRouter, Navigate } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { RequireRole } from '@/components/layout/RequireRole'
import LoginPage from '@/features/accounts/pages/LoginPage'
import CheckInPage from '@/features/checkin/pages/CheckInPage'
import InterviewersPage from '@/features/checkin/pages/InterviewersPage'
import CandidateHistoryPage from '@/features/history/pages/CandidateHistoryPage'
import InterviewerHistoryPage from '@/features/history/pages/InterviewerHistoryPage'
import MyPastVisitsPage from '@/features/history/pages/MyPastVisitsPage'
import VisitHistoryPage from '@/features/history/pages/VisitHistoryPage'
import LiveViewPage from '@/features/live-view/pages/LiveViewPage'
import MyCandidatesPage from '@/features/live-view/pages/MyCandidatesPage'
import ResetPasswordPage from '@/features/accounts/pages/ResetPasswordPage'
import SetPasswordPage from '@/features/accounts/pages/SetPasswordPage'
import TaMembersPage from '@/features/accounts/pages/TaMembersPage'

// Public routes come first. Other modules add their routes inside the AppShell tree.
export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  { path: '/set-password', element: <SetPasswordPage /> },
  { path: '/reset-password', element: <ResetPasswordPage /> },
  {
    element: (
      <RequireRole>
        <AppShell />
      </RequireRole>
    ),
    children: [
      { path: '/', element: <Navigate to="/live-view" replace /> },
      // LiveViewPage sends interviewers on to /my-candidates.
      { path: '/live-view', element: <LiveViewPage /> },
      {
        path: '/my-candidates',
        element: (
          <RequireRole roles={['interviewer']}>
            <MyCandidatesPage />
          </RequireRole>
        ),
      },
      {
        path: '/check-in',
        element: (
          <RequireRole roles={['admin', 'ta']}>
            <CheckInPage />
          </RequireRole>
        ),
      },
      {
        path: '/interviewers',
        element: (
          <RequireRole roles={['admin', 'ta']}>
            <InterviewersPage />
          </RequireRole>
        ),
      },
      {
        path: '/ta-members',
        element: (
          <RequireRole roles={['admin']}>
            <TaMembersPage />
          </RequireRole>
        ),
      },
      {
        path: '/history',
        element: (
          <RequireRole roles={['admin', 'ta']}>
            <VisitHistoryPage />
          </RequireRole>
        ),
      },
      {
        path: '/history/candidates/:email',
        element: (
          <RequireRole roles={['admin', 'ta']}>
            <CandidateHistoryPage />
          </RequireRole>
        ),
      },
      {
        path: '/history/interviewers',
        element: (
          <RequireRole roles={['admin', 'ta']}>
            <InterviewerHistoryPage />
          </RequireRole>
        ),
      },
      {
        path: '/my/past-visits',
        element: (
          <RequireRole roles={['interviewer']}>
            <MyPastVisitsPage />
          </RequireRole>
        ),
      },
      { path: '*', element: <p className="text-sm">Nothing here yet.</p> },
    ],
  },
])
