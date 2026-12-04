/** Suspend/disconnect use ConfirmDialog with a reason — these affect a live service (PRD §12.3). */
import { useState } from 'react';

import Button from '../../components/ui/Button';
import { ConfirmDialog } from '../../components/ui/Dialog';
import { FormField, TextInput } from '../../components/ui/FormField';
import type { Connection } from '../../types';

interface Props {
  connection: Connection;
  onAction: (action: 'activate' | 'suspend' | 'disconnect', reason: string) => void;
  isLoading: boolean;
}

const ALLOWED: Record<Connection['status'], ('activate' | 'suspend' | 'disconnect')[]> = {
  pending: ['activate', 'disconnect'],
  active: ['suspend', 'disconnect'],
  suspended: ['activate', 'disconnect'],
  disconnected: [],
};

const LABEL = { activate: 'চালু করুন', suspend: 'সাসপেন্ড করুন', disconnect: 'সংযোগ বিচ্ছিন্ন করুন' };

export default function ConnectionActionBar({ connection, onAction, isLoading }: Props) {
  const [pending, setPending] = useState<'activate' | 'suspend' | 'disconnect' | null>(null);
  const [reason, setReason] = useState('');

  return (
    <>
      <div className="flex gap-2">
        {ALLOWED[connection.status].map((action) => (
          <Button
            key={action}
            variant={action === 'disconnect' ? 'danger' : action === 'suspend' ? 'secondary' : 'primary'}
            onClick={() => setPending(action)}
          >
            {LABEL[action]}
          </Button>
        ))}
      </div>
      <ConfirmDialog
        title={pending ? LABEL[pending] : ''}
        open={pending !== null}
        danger={pending === 'disconnect'}
        isLoading={isLoading}
        onClose={() => setPending(null)}
        onConfirm={() => {
          if (pending) onAction(pending, reason);
          setPending(null);
          setReason('');
        }}
      >
        <FormField label="কারণ" required>
          <TextInput value={reason} onChange={(e) => setReason(e.target.value)} autoFocus />
        </FormField>
      </ConfirmDialog>
    </>
  );
}
