/** The only place status colors are chosen (PRD §12.5.1): color always comes with text. */
type Tone = 'success' | 'warning' | 'danger' | 'neutral' | 'info';

const TONE_CLASS: Record<Tone, string> = {
  success: 'bg-success/10 text-success-text',
  warning: 'bg-warning/15 text-accent',
  danger: 'bg-danger/10 text-danger',
  neutral: 'bg-muted-light/40 text-navy/70',
  info: 'bg-primary-200/50 text-primary',
};

const STATUS_MAP: Record<string, { label: string; tone: Tone }> = {
  active: { label: 'সক্রিয়', tone: 'success' },
  scheduled: { label: 'নির্ধারিত', tone: 'info' },
  done: { label: 'সম্পন্ন', tone: 'success' },
  cancelled: { label: 'বাতিল', tone: 'neutral' },
  suspended: { label: 'সাসপেন্ড', tone: 'warning' },
  disconnected: { label: 'সংযোগ বিচ্ছিন্ন', tone: 'danger' },
  terminated: { label: 'স্থায়ীভাবে বন্ধ', tone: 'neutral' },
  pending: { label: 'অপেক্ষমাণ', tone: 'neutral' },
  draft: { label: 'ড্রাফট', tone: 'neutral' },
  issued: { label: 'ইস্যুকৃত', tone: 'info' },
  partial: { label: 'আংশিক', tone: 'warning' },
  paid: { label: 'পরিশোধিত', tone: 'success' },
  void: { label: 'বাতিল', tone: 'neutral' },
  success: { label: 'সফল', tone: 'success' },
  failed: { label: 'ব্যর্থ', tone: 'danger' },
  queued: { label: 'সারিতে', tone: 'neutral' },
  sent: { label: 'পাঠানো হয়েছে', tone: 'success' },
  refunded: { label: 'ফেরত', tone: 'neutral' },
  open: { label: 'খোলা', tone: 'info' },
  in_progress: { label: 'চলছে', tone: 'warning' },
  escalated: { label: 'এস্কেলেটেড', tone: 'danger' },
  resolved: { label: 'সমাধান হয়েছে', tone: 'success' },
  closed: { label: 'বন্ধ', tone: 'neutral' },
  low: { label: 'নিম্ন', tone: 'neutral' },
  medium: { label: 'মধ্যম', tone: 'info' },
  high: { label: 'উচ্চ', tone: 'warning' },
  critical: { label: 'সংকটজনক', tone: 'danger' },
  synced: { label: 'সিঙ্ক হয়েছে', tone: 'success' },
  new: { label: 'নতুন', tone: 'info' },
  surveyed: { label: 'জরিপ হয়েছে', tone: 'warning' },
  converted: { label: 'রূপান্তরিত', tone: 'success' },
  rejected: { label: 'প্রত্যাখ্যাত', tone: 'danger' },
  online: { label: 'অনলাইন', tone: 'success' },
  offline: { label: 'অফলাইন', tone: 'neutral' },
  mac_mismatch: { label: 'MAC মিসম্যাচ', tone: 'danger' },
  mac_ok: { label: 'MAC ঠিক আছে', tone: 'success' },
  up: { label: 'চালু', tone: 'success' },
  down: { label: 'বন্ধ', tone: 'danger' },
  unknown: { label: 'অজানা', tone: 'neutral' },
  warning: { label: 'সতর্কতা', tone: 'warning' },
  signal_ok: { label: 'সিগন্যাল ভালো', tone: 'success' },
  signal_low: { label: 'দুর্বল সিগন্যাল', tone: 'warning' },
  ongoing: { label: 'চলমান', tone: 'danger' },
  ended: { label: 'শেষ', tone: 'success' },
  expired: { label: 'মেয়াদোত্তীর্ণ', tone: 'neutral' },
  revoked: { label: 'বাতিলকৃত', tone: 'neutral' },
  cancel: { label: 'বাতিল', tone: 'neutral' },
};

export default function StatusBadge({ status }: { status: string }) {
  const { label, tone } = STATUS_MAP[status] ?? { label: status, tone: 'neutral' as Tone };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${TONE_CLASS[tone]}`}>
      {label}
    </span>
  );
}
