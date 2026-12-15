import { Outlet } from 'react-router'
import { Sidebar } from './Sidebar'

/** Giriş yapılmış ekranların ortak iskeleti: yan menü + gren dokulu ana alan. */
export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink lg:flex-row">
      <aside className="bg-panel lg:w-[248px] lg:shrink-0">
        <Sidebar />
      </aside>
      <main id="main" className="bgfx box-border flex min-w-0 flex-1 flex-col gap-6 px-5 pt-7 pb-12 sm:px-10 sm:pt-9">
        <Outlet />
      </main>
    </div>
  )
}
