import clsx from 'clsx';

export default function GlassCard({ children, className, hover = true, ...props }) {
  return (
    <div
      className={clsx(
        'glass-card rounded-xl relative overflow-hidden',
        hover && 'glass-card-hover',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
