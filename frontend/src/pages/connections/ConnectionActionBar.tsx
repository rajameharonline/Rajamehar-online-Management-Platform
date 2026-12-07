/** Suspend/disconnect use ConfirmDialog with a reason — these affect a live service (PRD §12.3). */
import { useState } from 'react';

import Button from '../../components/ui/Button';
import { ConfirmDialog } from '../../components/ui/Dialog';
import { FormField, TextInput } from '../../components/ui/FormField';
import PermissionGate from '../../components/ui/PermissionGate';
import type { Connection } from '../../types';
import type { Action } from './useConnection';

interface Props {
  connection: Connection;
  onAction: (action: Action, reason: string) => void;
  isLoading: boolean;
}

const ALLOWED: Record<Connection['status'], Action[]> = {
  pending: ['activate', 'disconnect'],
  active: ['suspend', 'disconnect'],
  suspended: ['activate', 'disconnect'],
  disconnected: ['terminate'],
  terminated: [],
};

const LABEL: Record<Action, string> = {
  activate: 'চালু করুন',
  suspend: 'সাসপেন্ড করুন',
  disconnect: 'সংযোগ বিচ্ছিন্ন করুন',
  terminate: 'স্থায়ীভাবে বন্ধ করুন',
};
const DANGER: Action[] = ['disconnect', 'terminate'];

export default function ConnectionActionBar({ connection, onAction, isLoading }: Props) {
  const [pending, setPending] = useState<Action | null>(null);
  const [reason, setReason] = useState('');

  return (
    <>
      <div className="flex gap-2">
        {ALLOWED[connection.status].map((action) => (
          <PermissionGate key={action} roles={action === 'terminate' ? ['admin'] : ['admin', 'billing', 'noc']}>
            <Button
              variant={DANGER.includes(action) ? 'danger' : action === 'suspend' ? 'secondary' : 'primary'}
              onClick={() => setPending(action)}
            >
              {LABEL[action]}
            </Button>
          </PermissionGate>
        ))}
      </div>
      <ConfirmDialog
        title={pending ? LABEL[pending] : ''}
        open={pending !== null}
        danger={pending !== null && DANGER.includes(pending)}
        isLoading={isLoading}
        onClose={() => setPending(null)}
        onConfirm={() => {
          if (pending) onAction(pending, reason);
          setPending(null);
          setReason('');
        }}
      >
        {pending === 'terminate' && (
          <p className="mb-3 text-sm text-navy/70">
            এটি আর ফেরানো যাবে না। নিবন্ধিত MAC ও ONU মুক্ত হবে; বকেয়া বিল থাকলে বন্ধ করা যাবে না।
          </p>
        )}
        <FormField label="কারণ" required>
          <TextInput value={reason} onChange={(e) => setReason(e.target.value)} autoFocus />
        </FormField>
      </ConfirmDialog>
    </>
  );
}
