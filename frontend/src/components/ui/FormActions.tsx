import type { ReactNode } from 'react';

/** PRD §12.7: sticky bar at the bottom of the screen on mobile, a plain row below the
 * form at sm+. The parent form must keep its `p-5` padding class so the negative margins
 * here bleed the bar edge-to-edge only while sticky (below sm). */
export default function FormActions({ children }: { children: ReactNode }) {
  return (
    <div className="sticky bottom-0 -mx-5 -mb-5 mt-4 flex justify-end gap-2 border-t border-navy/10 bg-white px-5 py-4 sm:static sm:mx-0 sm:mb-0 sm:bg-transparent">
      {children}
    </div>
  );
}
