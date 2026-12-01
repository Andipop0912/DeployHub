export default function StatCard({ icon, iconColor, label, value, badge, badgeColor }) {
  return (
    <div className="glass-card glass-card-hover p-6 rounded-xl relative overflow-hidden group">
      <div className="flex justify-between items-start mb-4">
        <div className={`p-2 ${iconColor || 'bg-primary/10 text-primary'} rounded-lg`}>
          <span className="material-symbols-outlined">{icon}</span>
        </div>
        {badge && (
          <span className={`${badgeColor || 'text-accent-cyan'} text-xs font-mono`}>{badge}</span>
        )}
      </div>
      <p className="text-outline font-label-caps text-label-caps uppercase mb-1">{label}</p>
      <h3 className="text-4xl font-bold text-on-surface">{value}</h3>
    </div>
  );
}
