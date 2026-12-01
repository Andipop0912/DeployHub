import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';

export default function TopBar() {
  const { user } = useAuth();
  const navigate = useNavigate();

  return (
    <header className="flex justify-between items-center px-8 h-16 w-full sticky top-0 bg-surface-container/80 backdrop-blur-md border-b border-border-glass z-40">
      {/* Search */}
      <div className="flex items-center gap-4 flex-grow max-w-xl">
        <div className="relative w-full">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline">search</span>
          <input
            className="bg-surface-container-low border border-border-glass rounded-full pl-10 pr-4 py-1.5 w-full text-sm text-on-surface focus:ring-2 focus:ring-accent-cyan outline-none transition-all placeholder:text-outline/50"
            placeholder="Search resources, apps, or clusters..."
            type="text"
          />
        </div>
      </div>

      {/* Right Actions */}
      <div className="flex items-center gap-4 ml-6">
        <button className="p-2 text-on-surface-variant hover:bg-surface-variant rounded-full transition-all relative">
          <span className="material-symbols-outlined">notifications</span>
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-accent-cyan rounded-full border-2 border-surface-container"></span>
        </button>
        <button className="p-2 text-on-surface-variant hover:bg-surface-variant rounded-full transition-all">
          <span className="material-symbols-outlined">history</span>
        </button>
        <div className="h-8 w-px bg-border-glass mx-2"></div>
        <div className="flex items-center gap-3 pl-2">
          <div className="text-right hidden sm:block">
            <p className="text-xs font-semibold text-on-surface">{user?.full_name || user?.username || 'User'}</p>
            <p className="text-[10px] text-outline font-mono uppercase">SysOps Lead</p>
          </div>
          <button
            onClick={() => navigate('/settings')}
            className="w-8 h-8 rounded-full bg-primary-container flex items-center justify-center border border-border-glass"
          >
            <span className="material-symbols-outlined text-[20px] text-on-primary-container">account_circle</span>
          </button>
        </div>
      </div>
    </header>
  );
}
