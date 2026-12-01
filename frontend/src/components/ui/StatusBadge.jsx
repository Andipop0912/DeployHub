const statusConfig = {
  SUCCESS: { bg: 'bg-primary/10', text: 'text-primary', dot: 'bg-primary shadow-[0_0_8px_rgba(202,190,255,0.8)]' },
  COMPLETED: { bg: 'bg-primary/10', text: 'text-primary', dot: 'bg-primary shadow-[0_0_8px_rgba(202,190,255,0.8)]' },
  IN_PROGRESS: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan animate-pulse' },
  RUNNING: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan animate-pulse' },
  BUILDING: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan animate-pulse' },
  PENDING: { bg: 'bg-tertiary/10', text: 'text-tertiary', dot: 'bg-tertiary' },
  FAILED: { bg: 'bg-error/10', text: 'text-error', dot: 'bg-error' },
  ERROR: { bg: 'bg-error/10', text: 'text-error', dot: 'bg-error' },
  STOPPED: { bg: 'bg-outline/10', text: 'text-outline', dot: 'bg-outline' },
  CANCELLED: { bg: 'bg-outline/10', text: 'text-outline', dot: 'bg-outline' },
  HEALTHY: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan' },
  UNHEALTHY: { bg: 'bg-error/10', text: 'text-error', dot: 'bg-error' },
  UNKNOWN: { bg: 'bg-outline/10', text: 'text-outline', dot: 'bg-outline' },
  OPERATIONAL: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan' },
  connected: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan' },
  disconnected: { bg: 'bg-error/10', text: 'text-error', dot: 'bg-error' },
  active: { bg: 'bg-accent-cyan/10', text: 'text-accent-cyan', dot: 'bg-accent-cyan' },
  archived: { bg: 'bg-outline/10', text: 'text-outline', dot: 'bg-outline' },
};

export default function StatusBadge({ status }) {
  const key = (status || 'UNKNOWN').toUpperCase();
  const config = statusConfig[key] || statusConfig[status] || statusConfig.UNKNOWN;
  const label = (status || 'Unknown').replace(/_/g, ' ');

  return (
    <div className={`flex items-center gap-2 px-3 py-1 ${config.bg} ${config.text} rounded-full w-fit`}>
      <div className={`status-dot ${config.dot}`} />
      <span className="text-[11px] font-bold uppercase tracking-wider">{label}</span>
    </div>
  );
}
