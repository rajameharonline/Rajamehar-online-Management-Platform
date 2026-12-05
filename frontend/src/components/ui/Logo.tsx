import logoMark from '../../assets/brand/logo-mark.svg';

const SIZES = { sm: { mark: 24, text: 'text-sm' }, md: { mark: 32, text: 'text-lg' }, lg: { mark: 48, text: 'text-2xl' } };

interface LogoProps {
  size?: keyof typeof SIZES;
  variant?: 'mark' | 'full';
  className?: string;
  wordmarkClassName?: string;
}

/** Brand mark (`assets/brand/logo-mark.svg`) alone, or with the wordmark next to it. */
export default function Logo({ size = 'md', variant = 'full', className = '', wordmarkClassName = '' }: LogoProps) {
  const { mark, text } = SIZES[size];
  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <img src={logoMark} alt="রাজমেহার অনলাইন" width={mark} height={mark} />
      {variant === 'full' && <span className={`font-bold ${text} ${wordmarkClassName}`}>রাজমেহার অনলাইন</span>}
    </div>
  );
}
