/** Always navy (PRD §12.5.1); content area stays light. Drawer below lg, static at lg+ (§12.7). */
import { NavLink } from 'react-router-dom';

import { useAuth } from '../../hooks/useAuth';
import Icon from '../ui/Icon';
import Logo from '../ui/Logo';
import type { Role } from '../../types';

const LINKS: { to: string; label: string; roles?: Role[] }[] = [
  { to: '/', label: 'ড্যাশবোর্ড' },
  { to: '/customers', label: 'গ্রাহক' },
  { to: '/connections', label: 'সংযোগ' },
  { to: '/invoices', label: 'ইনভয়েস', roles: ['admin', 'billing', 'support'] },
  { to: '/payments', label: 'পেমেন্ট', roles: ['admin', 'billing'] },
  { to: '/tickets', label: 'টিকেট' },
  { to: '/leads', label: 'লিড', roles: ['admin', 'billing', 'support', 'noc'] },
  { to: '/plans', label: 'প্ল্যান', roles: ['admin', 'billing', 'support'] },
  { to: '/network/devices', label: 'ডিভাইস', roles: ['admin', 'noc', 'support'] },
  { to: '/network/credentials', label: 'ক্রেডেনশিয়াল', roles: ['admin'] },
  { to: '/staff', label: 'স্টাফ', roles: ['admin'] },
];

interface Props {
  open: boolean;
  onClose: () => void;
}

export default function Sidebar({ open, onClose }: Props) {
  const { me } = useAuth();
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-navy/40 lg:hidden" onClick={onClose} />}
      <nav
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy px-3 py-4 text-white/80 transition-transform duration-200 lg:static lg:z-auto lg:w-56 lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="mb-6 flex items-center justify-between px-2">
          <Logo size="sm" wordmarkClassName="text-white" />
          <button aria-label="মেনু বন্ধ করুন" className="text-white/60 hover:text-white lg:hidden" onClick={onClose}>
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
                  className={({ isActive }) =>
                    `block rounded-md px-3 py-2 text-sm ${isActive ? 'bg-white/10 text-white border-l-2 border-accent' : 'hover:bg-white/5'}`
                  }
                >
                  {l.label}
                </NavLink>
              </li>
            ),
          )}
        </ul>
        <div className="mt-auto px-2 pt-4 text-xs text-white/40">{me?.username}</div>
      </nav>
    </>
  );
}
