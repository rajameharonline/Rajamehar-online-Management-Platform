import { useState } from 'react';

import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { FormField } from '../../components/ui/FormField';
import { useToast } from '../../components/ui/Toast';
import type { Role, Staff } from '../../types';
import RoleCheckboxes from './RoleCheckboxes';
import { useUpdateStaff } from './useStaff';

export default function EditStaffDialog({ staff, onClose }: { staff: Staff; onClose: () => void }) {
  const update = useUpdateStaff(staff.id);
  const [roles, setRoles] = useState<Role[]>(staff.roles);
  const toast = useToast();

  return (
    <Dialog title={staff.username} open onClose={onClose}>
      <div className="space-y-3">
        <FormField label="রোল">
          <RoleCheckboxes value={roles} onChange={setRoles} />
        </FormField>
        <div className="flex justify-between gap-2 pt-2">
          <Button
            variant={staff.is_active ? 'danger' : 'secondary'}
            type="button"
            onClick={() =>
              update.mutate(
                { is_active: !staff.is_active },
                {
                  onSuccess: () => {
                    toast('success', staff.is_active ? 'নিষ্ক্রিয় করা হয়েছে' : 'সক্রিয় করা হয়েছে');
                    onClose();
                  },
                  onError: () => toast('danger', 'অবস্থা পরিবর্তন ব্যর্থ হয়েছে'),
                },
              )
            }
            isLoading={update.isPending}
          >
            {staff.is_active ? 'নিষ্ক্রিয় করুন' : 'সক্রিয় করুন'}
          </Button>
          <Button
            type="button"
            onClick={() =>
              update.mutate(
                { roles },
                {
                  onSuccess: () => {
                    toast('success', 'রোল সেভ হয়েছে');
                    onClose();
                  },
                  onError: () => toast('danger', 'রোল সেভ করা যায়নি'),
                },
              )
            }
            isLoading={update.isPending}
          >
            রোল সেভ করুন
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
