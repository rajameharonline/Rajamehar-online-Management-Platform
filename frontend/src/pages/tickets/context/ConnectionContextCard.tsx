import { Link } from 'react-router-dom';

import { DateTimeText, DbmText, MacText } from '../../../components/ui/format';
import StatusBadge from '../../../components/ui/StatusBadge';
import type { CtxConnection, CtxDevice } from './useTicketContext';

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="w-24 shrink-0 text-xs text-navy/50">{label}</span>
      {children}
    </div>
  );
}

function DeviceLine({ device }: { device: CtxDevice | null }) {
  if (!device) return <span className="text-navy/50">—</span>;
  return (
    <span className="flex items-center gap-2">
      {device.name} <StatusBadge status={device.status} />
    </span>
  );
}

/** One connection: service state, NAS, last PPPoE session, ONU/OLT, alerts. */
export default function ConnectionContextCard({ c }: { c: CtxConnection }) {
  return (
    <div className="space-y-2 rounded-lg border border-navy/10 bg-white p-4 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link to={`/connections/${c.id}`} className="font-semibold text-primary hover:underline">
          {c.pppoe_username ?? c.type}
        </Link>
        <span className="flex items-center gap-2">
          <StatusBadge status={c.status} />
          <StatusBadge status={c.online_status} />
        </span>
      </div>
      {c.outage && (
        <div className="rounded-md border border-danger/20 bg-danger/5 px-3 py-2 text-navy">
          এই PON-এ চলমান আউটেজ —{' '}
          <Link to={`/monitoring/incidents/${c.outage.id}`} className="text-primary hover:underline">
            বিস্তারিত
          </Link>
        </div>
      )}
      <Row label="প্ল্যান">{c.plan}</Row>
      <Row label="শেষ অনলাইন">
        <DateTimeText value={c.last_online_at} />
      </Row>
      <Row label="NAS">
        <DeviceLine device={c.nas} />
      </Row>
      <Row label="ডিভাইস সিঙ্ক">
        <StatusBadge status={c.sync_status} />
        {c.sync_error && <span className="text-xs text-danger">{c.sync_error}</span>}
      </Row>
      {c.session && (
        <Row label="শেষ সেশন">
          <span className="tabular-nums">{c.session.framed_ip ?? '—'}</span>
          {c.session.mac && <MacText value={c.session.mac} />}
          {c.session.mac_mismatch && <StatusBadge status="mac_mismatch" />}
          <span className="text-xs text-navy/50">
            <DateTimeText value={c.session.started_at} />
          </span>
        </Row>
      )}
      {c.onus.map((o) => (
        <Row key={o.id} label="ONU">
          <Link to={`/network/onus/${o.id}`} className="text-primary hover:underline">
            {o.serial}
          </Link>
          <StatusBadge status={o.status} />
          <DbmText value={o.rx_power_dbm} />
          {o.olt && (
            <span className="flex items-center gap-1 text-xs text-navy/60">
              {o.olt.name} PON {o.port_no} <StatusBadge status={o.olt.status} />
            </span>
          )}
        </Row>
      ))}
      {c.alerts.length > 0 && (
        <ul className="space-y-1 pt-1">
          {c.alerts.map((a, i) => (
            <li key={i} className="flex items-center gap-2 text-xs">
              <StatusBadge status={a.severity} /> {a.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
