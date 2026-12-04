import type { ReactNode } from 'react';

interface Props {
  title: string;
  actions?: ReactNode;
  breadcrumbs?: string[];
}

export default function PageHeader({ title, actions, breadcrumbs }: Props) {
  return (
    <div className="mb-4 flex items-start justify-between">
      <div>
        {breadcrumbs && (
          <div className="mb-1 text-xs text-navy/50">{breadcrumbs.join(' / ')}</div>
        )}
        <h1 className="text-xl font-semibold text-navy">{title}</h1>
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  );
}
