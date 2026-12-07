import PermissionGate from '../../../components/ui/PermissionGate';
import type { Customer } from '../../../types';
import LocationDialog from '../location/LocationDialog';
import { mapUrl } from '../location/LocationFields';
import CustomerZoneField from './CustomerZoneField';

export default function CustomerInfoTab({ customer }: { customer: Customer }) {
  const { latitude, longitude } = customer;
  return (
    <div className="space-y-4">
      <dl className="grid max-w-md grid-cols-2 gap-3 text-sm">
        <dt className="text-navy/50">ইমেইল</dt>
        <dd>{customer.email || '—'}</dd>
        <dt className="text-navy/50">জোন</dt>
        <dd>
          <CustomerZoneField customer={customer} />
        </dd>
        <dt className="text-navy/50">ঠিকানা</dt>
        <dd>{customer.address || '—'}</dd>
        <dt className="text-navy/50">লোকেশন</dt>
        <dd>
          {latitude && longitude ? (
            <a href={mapUrl(latitude, longitude)} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline">
              {latitude}, {longitude}
            </a>
          ) : (
            '—'
          )}
        </dd>
      </dl>
      <PermissionGate roles={['admin', 'billing', 'support']}>
        <LocationDialog customer={customer} />
      </PermissionGate>
    </div>
  );
}
