import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';

export default function SettingsPage() {
  const { user, logout, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState('Profile');

  const handleLogout = async () => {
    await logout();
    toast.success('Logged out');
    navigate('/login');
  };

  const tabs = ['Profile', 'Preferences', 'API Keys', 'Danger Zone'];

  return (
    <>
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="font-section-header text-section-header text-on-surface">Settings</h2>
          <p className="text-on-surface-variant text-sm mt-1">Manage your account and preferences.</p>
        </div>
      </div>

      {/* Tab Switcher */}
      <div className="flex gap-1 bg-surface-container-low p-1 rounded-xl border border-border-glass overflow-x-auto">
        {tabs.map(t => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-sm font-semibold rounded-lg transition-all whitespace-nowrap ${tab === t ? 'bg-primary text-on-primary shadow-lg' : 'text-outline hover:text-on-surface hover:bg-surface-elevated'}`}>{t}</button>
        ))}
      </div>

      {tab === 'Profile' && (
        <div className="glass-card rounded-xl p-8 space-y-6">
          <div className="flex items-center gap-6">
            <div className="w-20 h-20 rounded-2xl bg-primary-container flex items-center justify-center border border-border-glass">
              <span className="material-symbols-outlined text-[40px] text-on-primary-container">account_circle</span>
            </div>
            <div>
              <h3 className="text-xl font-semibold text-on-surface">{user?.full_name || user?.username}</h3>
              <p className="text-on-surface-variant text-sm">{user?.email}</p>
              <p className="text-[10px] text-outline font-label-caps uppercase mt-1">@{user?.username}</p>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-6 border-t border-border-glass">
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">FULL NAME</label>
              <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan" defaultValue={user?.full_name || ''} />
            </div>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">EMAIL</label>
              <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan" defaultValue={user?.email || ''} />
            </div>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">USERNAME</label>
              <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface font-mono input-focus-cyan" value={user?.username || ''} disabled />
            </div>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">ROLE</label>
              <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan" defaultValue="SysOps Lead" />
            </div>
          </div>
          <div className="flex justify-end pt-4">
            <button className="glowing-button text-white px-6 py-2.5 rounded-lg font-semibold">Save Changes</button>
          </div>
        </div>
      )}

      {tab === 'Preferences' && (
        <div className="glass-card rounded-xl p-8 space-y-6">
          <h3 className="text-lg font-semibold text-on-surface">Preferences</h3>
          <div className="space-y-4">
            {[
              { label: 'Email notifications for deployments', key: 'deploy_notifications', defaultChecked: true },
              { label: 'Email notifications for server alerts', key: 'server_notifications', defaultChecked: true },
              { label: 'Dark mode (always on)', key: 'dark_mode', defaultChecked: true },
              { label: 'Auto-detect build configuration', key: 'auto_detect', defaultChecked: true },
            ].map(pref => (
              <div key={pref.key} className="flex items-center justify-between py-3 border-b border-border-glass last:border-0">
                <span className="text-sm text-on-surface">{pref.label}</span>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input type="checkbox" className="sr-only peer" defaultChecked={pref.defaultChecked} />
                  <div className="w-10 h-5 bg-surface-variant peer-checked:bg-accent-purple rounded-full peer-focus:ring-2 peer-focus:ring-accent-purple transition-all after:content-[''] after:absolute after:top-0.5 after:left-[2px] peer-checked:after:translate-x-5 after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all" />
                </label>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'API Keys' && (
        <div className="glass-card rounded-xl p-8 space-y-6">
          <div className="flex justify-between items-center">
            <h3 className="text-lg font-semibold text-on-surface">API Keys</h3>
            <button className="glow-button-primary px-4 py-2 rounded-lg text-on-primary-container text-sm font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">add</span>Generate Key
            </button>
          </div>
          <div className="text-center py-12">
            <div className="w-16 h-16 rounded-2xl bg-surface-container-low border border-border-glass flex items-center justify-center mx-auto mb-4">
              <span className="material-symbols-outlined text-[32px] text-outline">vpn_key</span>
            </div>
            <p className="text-outline text-sm">No API keys generated yet.</p>
            <p className="text-outline text-xs mt-1">API keys allow programmatic access to DeployHub.</p>
          </div>
        </div>
      )}

      {tab === 'Danger Zone' && (
        <div className="glass-card rounded-xl p-8 space-y-6 border-error/30">
          <h3 className="text-lg font-semibold text-error">Danger Zone</h3>
          <div className="space-y-4">
            <div className="flex items-center justify-between py-4 border-b border-border-glass">
              <div>
                <p className="text-sm font-semibold text-on-surface">Log Out</p>
                <p className="text-xs text-on-surface-variant">Sign out of your account on this device.</p>
              </div>
              <button onClick={handleLogout} className="px-6 py-2.5 rounded-lg bg-error/10 border border-error/30 text-error font-semibold hover:bg-error/20 transition-all">Log Out</button>
            </div>
            <div className="flex items-center justify-between py-4">
              <div>
                <p className="text-sm font-semibold text-on-surface">Delete Account</p>
                <p className="text-xs text-on-surface-variant">Permanently delete your account and all associated data.</p>
              </div>
              <button className="px-6 py-2.5 rounded-lg bg-error text-on-error font-semibold hover:bg-error/80 transition-all">Delete Account</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
