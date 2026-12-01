export default function EmptyState({ icon = 'inventory_2', title, description, action }) {
  return (
    <div className="glass-card rounded-2xl p-16 flex flex-col items-center justify-center text-center">
      <div className="w-20 h-20 rounded-2xl bg-surface-container-low border border-border-glass flex items-center justify-center mb-6">
        <span className="material-symbols-outlined text-[40px] text-outline">{icon}</span>
      </div>
      <h3 className="font-section-header text-xl font-semibold text-on-surface mb-2">{title}</h3>
      <p className="text-on-surface-variant text-sm max-w-md mb-8">{description}</p>
      {action}
    </div>
  );
}
