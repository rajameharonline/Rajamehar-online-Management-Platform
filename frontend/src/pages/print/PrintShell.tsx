import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

import Button from '../../components/ui/Button';
import Logo from '../../components/ui/Logo';
import { useCompany } from './useCompany';

interface Props {
  title: string;
  backTo: string;
  children: ReactNode;
}

/** A4 sheet for printable documents. The toolbar is hidden when printing; "Save as PDF" in the
 * browser's print dialog produces the PDF (renders Bengali correctly, unlike server PDF libs). */
export default function PrintShell({ title, backTo, children }: Props) {
  const { data: company } = useCompany();
  return (
    <div className="min-h-screen bg-surface-page py-6 print:bg-white print:py-0">
      <div className="mx-auto mb-4 flex max-w-[210mm] items-center justify-between px-4 print:hidden">
        <Link to={backTo} className="text-sm text-primary hover:underline">
          ফিরে যান
        </Link>
        <Button onClick={() => window.print()}>প্রিন্ট / PDF</Button>
      </div>
      <article className="mx-auto max-w-[210mm] bg-white p-8 text-sm text-navy shadow-sm print:max-w-none print:p-0 print:shadow-none">
        <header className="mb-6 flex items-start justify-between gap-4 border-b border-navy/20 pb-4">
          <div>
            <Logo size="md" wordmarkClassName="text-navy" />
            {company && (
              <div className="mt-2 space-y-0.5 text-xs text-navy/70">
                {company.address && <div>{company.address}</div>}
                {(company.phone || company.email) && (
                  <div>{[company.phone, company.email].filter(Boolean).join(' · ')}</div>
                )}
                {company.bin && <div>BIN: {company.bin}</div>}
              </div>
            )}
          </div>
          <h1 className="text-xl font-semibold">{title}</h1>
        </header>
        {children}
        <footer className="mt-10 border-t border-navy/10 pt-3 text-center text-xs text-navy/50">
          কম্পিউটারে তৈরি ডকুমেন্ট — স্বাক্ষরের প্রয়োজন নেই
        </footer>
      </article>
    </div>
  );
}

/** Label/value pair used in the document's info blocks. */
export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex gap-2">
      <span className="w-28 shrink-0 text-navy/60">{label}</span>
      <span className="font-medium">{children}</span>
    </div>
  );
}
