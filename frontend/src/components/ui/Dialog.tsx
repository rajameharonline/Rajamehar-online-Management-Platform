import type { ReactNode } from 'react';

import Button from './Button';

interface Props {
  title: string;
  open: boolean;
  onClose: () => void;
  children?: ReactNode;
}

export default function Dialog({ title, open, onClose, children }: Props) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-navy/40 sm:items-center sm:p-4">
      <div className="max-h-[90vh] w-full overflow-y-auto rounded-t-lg bg-white p-5 shadow-xl sm:max-w-md sm:rounded-lg">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-navy">{title}</h2>
          <button onClick={onClose} aria-label="বন্ধ করুন" className="text-navy/50 hover:text-navy">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

interface ConfirmProps {
  title: string;
  open: boolean;
  danger?: boolean;
  isLoading?: boolean;
  onConfirm: () => void;
  onClose: () => void;
  children?: ReactNode;
}

export function ConfirmDialog({ title, open, danger, isLoading, onConfirm, onClose, children }: ConfirmProps) {
  return (
    <Dialog title={title} open={open} onClose={onClose}>
      <div className="space-y-4">
        <div className="text-sm text-navy/80">{children}</div>
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>
            বাতিল
          </Button>
          <Button variant={danger ? 'danger' : 'primary'} isLoading={isLoading} onClick={onConfirm}>
            নিশ্চিত করুন
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
