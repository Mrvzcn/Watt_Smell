import { render } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { routes } from '@/App'
import { AuthProvider } from '@/auth/AuthContext'
import { ToastProvider } from '@/components/Toast'
import type { User } from '@/domain/types'

export const testUser: User = { id: 'u_t', name: 'Merve Test', email: 'merve.test@ornek.edu.tr', role: 'user' }

export function renderApp(path: string, user: User | null = testUser) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <AuthProvider initialUser={user}>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>,
  )
  return router
}
