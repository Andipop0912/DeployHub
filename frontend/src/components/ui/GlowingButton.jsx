import clsx from 'clsx';

export default function GlowingButton({ children, variant = 'primary', className, ...props }) {
  const base = variant === 'primary'
    ? 'glowing-button text-white font-semibold'
    : 'bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all';

  return (
    <button className={clsx(base, 'px-6 py-2.5 rounded-lg flex items-center justify-center gap-2', className)} {...props}>
      {children}
    </button>
  );
}
