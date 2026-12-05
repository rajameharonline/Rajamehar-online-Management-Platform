import { useState } from 'react';
import { Outlet } from 'react-router-dom';

import Sidebar from './Sidebar';
import Topbar from './Topbar';

/** PRD §12.7: sidebar is a drawer below md (<768px), icon rail (64px) at md, full width at lg+. */
export default function AppLayout() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  return (
    <div className="flex h-screen bg-surface-page">
      <Sidebar open={drawerOpen} onClose={() => setDrawerOpen(false)} />
      <div className="flex flex-1 flex-col overflow-hidden">
        <Topbar onMenuClick={() => setDrawerOpen(true)} />
        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
