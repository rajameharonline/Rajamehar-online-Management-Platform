/** Form template: white card on surface-page; tagline only here (PRD §12.5). */
import LoginForm from './LoginForm';

export default function LoginPage() {
  return (
    <div className="flex h-screen flex-col items-center justify-center gap-6 bg-surface-page">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-navy">রাজমেহার অনলাইন</h1>
        <p className="text-sm text-navy/50">ISP ম্যানেজমেন্ট প্ল্যাটফর্ম</p>
      </div>
      <LoginForm />
    </div>
  );
}
