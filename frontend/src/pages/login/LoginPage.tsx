/** Form template: white card on surface-page; tagline only here (PRD §12.5). */
import Logo from '../../components/ui/Logo';
import LoginForm from './LoginForm';

export default function LoginPage() {
  return (
    <div className="flex h-screen flex-col items-center justify-center gap-6 bg-surface-page">
      <div className="text-center">
        <Logo size="lg" className="justify-center" wordmarkClassName="text-navy" />
        <p className="mt-1 text-sm text-navy/50">ISP ম্যানেজমেন্ট প্ল্যাটফর্ম</p>
      </div>
      <LoginForm />
    </div>
  );
}
