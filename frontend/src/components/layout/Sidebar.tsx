/** Always navy (PRD §12.5.1); content area stays light.
 * Drawer below md, icon rail (64px) at md (tablet, PRD §12.7), full width with labels at lg+. */
import { NavLink } from 'react-router-dom';

import { useAuth } from '../../hooks/useAuth';
import Icon, { type IconName } from '../ui/Icon';
import Logo from '../ui/Logo';
import type { Role } from '../../types';

const LINKS: { to: string; label: string; icon: IconName; roles?: Role[] }[] = [
  { to: '/', label: 'ড্যাশবোর্ড', icon: 'home', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/customers', label: 'গ্রাহক', icon: 'user', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/connections', label: 'সংযোগ', icon: 'link', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/invoices', label: 'ইনভয়েস', icon: 'fileText', roles: ['admin', 'billing', 'support'] },
  { to: '/payments', label: 'পেমেন্ট', icon: 'card', roles: ['admin', 'billing'] },
  { to: '/accounting/expenses', label: 'খরচ', icon: 'wallet', roles: ['admin', 'billing'] },
  { to: '/accounting/cash', label: 'ক্যাশ ক্লোজিং', icon: 'coins', roles: ['admin', 'billing'] },
  { to: '/reports/finance', label: 'আর্থিক রিপোর্ট', icon: 'pie', roles: ['admin', 'billing'] },
  { to: '/tickets', label: 'টিকেট', icon: 'tag', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/work-orders', label: 'ওয়ার্ক অর্ডার', icon: 'tool', roles: ['admin', 'support', 'noc', 'technician'] },
  { to: '/leads', label: 'লিড', icon: 'userPlus', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/plans', label: 'প্ল্যান', icon: 'package', roles: ['admin', 'billing', 'support'] },
  { to: '/network/devices', label: 'ডিভাইস', icon: 'server', roles: ['admin', 'noc', 'support'] },
  { to: '/network/onus', label: 'ONU', icon: 'signal', roles: ['admin', 'noc', 'support'] },
  { to: '/monitoring/alerts', label: 'অ্যালার্ট', icon: 'bell', roles: ['admin', 'noc', 'support'] },
  { to: '/monitoring/incidents', label: 'আউটেজ', icon: 'zap', roles: ['admin', 'noc', 'support'] },
  { to: '/reports/downtime', label: 'SLA রিপোর্ট', icon: 'chart', roles: ['admin', 'noc', 'support'] },
  { to: '/reports/usage', label: 'ডাটা ব্যবহার', icon: 'activity', roles: ['admin', 'noc', 'support'] },
  { to: '/monitoring/mac-mismatches', label: 'MAC মিসম্যাচ', icon: 'alert', roles: ['admin', 'noc', 'support'] },
  { to: '/notifications', label: 'নোটিফিকেশন', icon: 'mail', roles: ['admin', 'billing', 'support'] },
  { to: '/zones', label: 'জোন / POP', icon: 'mapPin', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/network/credentials', label: 'ক্রেডেনশিয়াল', icon: 'key', roles: ['admin'] },
  { to: '/staff', label: 'স্টাফ', icon: 'shield', roles: ['admin'] },
];

interface Props {
  open: boolean;
  onClose: () => void;
}

export default function Sidebar({ open, onClose }: Props) {
  const { me } = useAuth();
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-navy/40 md:hidden" onClick={onClose} />}
      <nav
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy px-3 py-4 text-white/80 transition-transform duration-200 md:static md:z-auto md:w-16 md:translate-x-0 md:px-2 lg:w-56 lg:px-3 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="mb-6 flex items-center justify-between px-2 md:justify-center lg:justify-between">
          <Logo size="sm" wordmarkClassName="text-white md:hidden lg:inline" />
          <button aria-label="মেনু বন্ধ করুন" className="text-white/60 hover:text-white md:hidden" onClick={onClose}>
            <Icon name="x" size={18} />
          </button>
        </div>
        <ul className="flex flex-col gap-1 overflow-y-auto">
          {LINKS.filter((l) => !l.roles || me?.is_superuser || l.roles.some((r) => me?.roles.includes(r))).map(
            (l) => (
              <li key={l.to}>
                <NavLink
                  to={l.to}
                  onClick={onClose}
                  title={l.label}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-md px-3 py-2 text-sm md:justify-center md:px-2 lg:justify-start lg:px-3 ${
                      isActive ? 'bg-white/10 text-white border-l-2 border-accent' : 'hover:bg-white/5'
                    }`
                  }
                >
                  <Icon name={l.icon} size={18} />
                  <span className="md:hidden lg:inline">{l.label}</span>
                </NavLink>
              </li>
            ),
          )}
        </ul>
        <div className="mt-auto px-2 pt-4 text-xs text-white/40 md:hidden lg:block">{me?.username}</div>
      </nav>
    </>
  );
}
