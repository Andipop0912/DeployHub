import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const navItems = [
  { to: '/dashboard', icon: 'dashboard', label: 'Dashboard' },
  { to: '/applications', icon: 'apps', label: 'Applications' },
  { to: '/infrastructure', icon: 'cloud', label: 'Infrastructure' },
  { to: '/deployments', icon: 'rocket_launch', label: 'Deployment Center' },
  { to: '/settings', icon: 'settings', label: 'Settings' },
];

const bottomItems = [
  { to: '/dashboard', icon: 'menu_book', label: 'Documentation' },
  { to: '/applications', icon: 'contact_support', label: 'Support' },
];

export default function Sidebar() {
  const navigate = useNavigate();
  const { user } = useAuth();

  return (
    <nav className="hidden md:flex flex-col h-screen w-64 fixed left-0 top-0 bg-surface-container-lowest border-r border-border-glass backdrop-blur-3xl py-stack-md px-4 z-50">
      {/* Logo */}
      <div className="mb-10 px-3">
        <h1 className="font-section-header text-section-header text-primary font-bold">
          <a href="/" className="">DeployHub</a>
        </h1>
        <p className="font-label-caps text-label-caps text-outline mt-1 uppercase">Enterprise Plan</p>
      </div>

      {/* New Deployment CTA */}
      <button
        onClick={() => navigate('/new-deployment')}
        className="glow-button-primary w-full py-3 px-4 rounded-lg text-on-primary-container font-semibold flex items-center justify-center gap-2 mb-8 group"
      >
        <span className="material-symbols-outlined text-[20px]">add</span>
        New Deployment
      </button>

      {/* Main Nav */}
      <div className="space-y-1 flex-grow">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              isActive
                ? 'bg-primary-glow text-primary border-r-4 border-primary p-3 rounded-lg flex items-center gap-3 transition-all'
                : 'text-on-surface-variant p-3 rounded-lg flex items-center gap-3 hover:bg-surface-elevated hover:text-on-surface transition-all'
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className="material-symbols-outlined"
                  style={isActive ? { fontVariationSettings: "'FILL' 1" } : {}}
                >
                  {item.icon}
                </span>
                <span className="font-label-caps text-label-caps uppercase">{item.label}</span>
              </>
            )}
          </NavLink>
        ))}
      </div>

      {/* Bottom Links */}
      <div className="border-t border-border-glass pt-6 mt-6 space-y-1">
        {bottomItems.map((item) => (
          <a
            key={item.label}
            href="#"
            className="text-on-surface-variant p-3 rounded-lg flex items-center gap-3 hover:bg-surface-elevated hover:text-on-surface transition-all"
          >
            <span className="material-symbols-outlined">{item.icon}</span>
            <span className="font-label-caps text-label-caps uppercase text-[10px]">{item.label}</span>
          </a>
        ))}
      </div>
    </nav>
  );
}
