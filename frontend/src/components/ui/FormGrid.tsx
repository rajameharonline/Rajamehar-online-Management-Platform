import type { ReactNode } from 'react';

/** PRD §12.7: one column on mobile, two columns from sm+. Wrap a field in
 * `<div className="sm:col-span-2">` to span both columns (e.g. a long text field). */
export default function FormGrid({ children }: { children: ReactNode }) {
  return <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">{children}</div>;
}
