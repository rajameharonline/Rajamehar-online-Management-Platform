import { useAuth } from '../../hooks/useAuth';
import Button from '../ui/Button';
import Icon from '../ui/Icon';

export default function Topbar({ onMenuClick }: { onMenuClick: () => void }) {
  const { logout } = useAuth();
  return (
    <header className="flex h-14 items-center justify-between gap-3 border-b border-navy/10 bg-white px-3 sm:px-5">
      <button aria-label="মেনু" className="text-navy/70 hover:text-navy md:hidden" onClick={onMenuClick}>
        <Icon name="menu" />
      </button>
      <div className="ml-auto flex items-center gap-3">
        <button aria-label="নোটিফিকেশন" className="text-navy/60 hover:text-navy">
          <Icon name="bell" />
        </button>
        <Button variant="ghost" leftIcon={<Icon name="logout" size={16} />} onClick={logout}>
          লগআউট
        </Button>
      </div>
    </header>
  );
}
