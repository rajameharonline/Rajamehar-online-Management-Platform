import type { ReactNode } from 'react';

import Logo from '../../components/ui/Logo';

/** Minimal layout for customer-facing pages (no sidebar, no login). */
export default function PublicShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-start justify-center bg-surface-page px-4 py-10 sm:items-center">
      <div className="w-full max-w-md rounded-xl border border-navy/10 bg-white p-6 shadow-sm">
        <Logo size="lg" className="mb-6 justify-center" wordmarkClassName="text-navy" />
        {children}
      </div>
    </div>
  );
}
