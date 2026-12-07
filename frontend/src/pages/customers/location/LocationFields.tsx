import { useState } from 'react';

import Button from '../../../components/ui/Button';
import { FormField, TextInput } from '../../../components/ui/FormField';

export interface LatLng {
  latitude: string;
  longitude: string;
}

/** Latitude/longitude inputs + "use this device's location" (useful on site, on a phone). */
export default function LocationFields({ value, onChange }: { value: LatLng; onChange: (v: LatLng) => void }) {
  const [locating, setLocating] = useState(false);
  const [geoError, setGeoError] = useState('');

  const locate = () => {
    if (!navigator.geolocation) {
      setGeoError('এই ব্রাউজারে লোকেশন পাওয়া যায় না');
      return;
    }
    setLocating(true);
    setGeoError('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        onChange({
          latitude: pos.coords.latitude.toFixed(6),
          longitude: pos.coords.longitude.toFixed(6),
        });
      },
      () => {
        setLocating(false);
        setGeoError('লোকেশন পাওয়া যায়নি — অনুমতি দিন বা হাতে লিখুন');
      },
      { enableHighAccuracy: true, timeout: 15000 },
    );
  };

  return (
    <div className="space-y-2">
      <div className="grid grid-cols-2 gap-3">
        <FormField label="অক্ষাংশ (latitude)">
          <TextInput
            inputMode="decimal"
            value={value.latitude}
            onChange={(e) => onChange({ ...value, latitude: e.target.value })}
            placeholder="23.810331"
          />
        </FormField>
        <FormField label="দ্রাঘিমাংশ (longitude)">
          <TextInput
            inputMode="decimal"
            value={value.longitude}
            onChange={(e) => onChange({ ...value, longitude: e.target.value })}
            placeholder="90.412521"
          />
        </FormField>
      </div>
      <Button type="button" variant="secondary" isLoading={locating} onClick={locate}>
        বর্তমান লোকেশন নিন
      </Button>
      {geoError && <p className="text-sm text-danger">{geoError}</p>}
    </div>
  );
}

/** Payload helper: both blank → null pair (clears the location). */
export function toPayload(v: LatLng) {
  const lat = v.latitude.trim();
  const lng = v.longitude.trim();
  return { latitude: lat || null, longitude: lng || null };
}

export function mapUrl(lat: string, lng: string) {
  return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lng}#map=18/${lat}/${lng}`;
}
