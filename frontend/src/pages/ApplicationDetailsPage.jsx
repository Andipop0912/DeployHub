import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../utils/api';
import StatusBadge from '../components/ui/StatusBadge';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import { SkeletonCard } from '../components/ui/LoadingSkeleton';
import toast from 'react-hot-toast';

const TABS = ['Overview', 'Repository', 'Build', 'Deployments', 'Environment', 'Logs'];

export default function ApplicationDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [app, setApp] = useState(null);
  const [tab, setTab] = useState('Overview');
  const [loading, setLoading] = useState(true);
  const [repo, setRepo] = useState(null);
  const [buildConfig, setBuildConfig] = useState(null);
  const [deployments, setDeployments] = useState([]);
  const [envVars, setEnvVars] = useState([]);
  const [logs, setLogs] = useState([]);
  const [branches, setBranches] = useState([]);
  const [showDelete, setShowDelete] = useState(false);
  const [showEnvModal, setShowEnvModal] = useState(false);
  const [envForm, setEnvForm] = useState({ key: '', value: '', description: '', is_secret: false, category: 'general' });

  useEffect(() => {
    async function load() {
      try {
        const res = await api.get(`/applications/${id}`);
        setApp(res.data);
      } catch { toast.error('Failed to load application'); navigate('/applications'); }
      setLoading(false);
    }
    load();
  }, [id]);

  useEffect(() => {
    if (!id) return;
    if (tab === 'Repository') api.get(`/applications/${id}/repository`).then(r => setRepo(r.data)).catch(() => {});
    if (tab === 'Repository') api.get(`/applications/${id}/repository/branches`).then(r => setBranches(r.data?.branches || [])).catch(() => {});
    if (tab === 'Build') api.get(`/applications/${id}/build-config`).then(r => setBuildConfig(r.data)).catch(() => {});
    if (tab === 'Deployments') api.get(`/applications/${id}/deployments`).then(r => setDeployments(r.data || [])).catch(() => {});
    if (tab === 'Environment') api.get(`/applications/${id}/environment`).then(r => setEnvVars(r.data || [])).catch(() => {});
  }, [tab, id]);

  const handleDeploy = () => {
    navigate(`/new-deployment?app_id=${id}`);
  };

  const handleScan = async () => {
    try { await api.post(`/applications/${id}/scan`); toast.success('Scan initiated'); } catch (e) { toast.error(e.data?.message || 'Scan failed'); }
  };

  const handleDelete = async () => {
    try { await api.delete(`/applications/${id}`); toast.success('Application deleted'); navigate('/applications'); } catch (e) { toast.error(e.data?.message || 'Delete failed'); }
  };

  const handleSyncRepo = async () => {
    try { const r = await api.post(`/applications/${id}/repository/sync`); setRepo(r.data); toast.success('Repository synced'); } catch (e) { toast.error(e.data?.message || 'Sync failed'); }
  };

  const handleDetectBuild = async () => {
    try { const r = await api.post(`/applications/${id}/build-config/detect`); setBuildConfig(r.data); toast.success('Build config detected'); } catch (e) { toast.error(e.data?.message || 'Detection failed'); }
  };

  const handleCreateEnv = async (e) => {
    e.preventDefault();
    try { await api.post(`/applications/${id}/environment`, envForm); toast.success('Variable created'); setShowEnvModal(false); setEnvForm({ key: '', value: '', description: '', is_secret: false, category: 'general' }); api.get(`/applications/${id}/environment`).then(r => setEnvVars(r.data || [])); } catch (err) { toast.error(err.data?.message || 'Failed'); }
  };

  const handleDeleteEnv = async (varId) => {
    try { await api.delete(`/applications/${id}/environment/${varId}`); toast.success('Variable deleted'); setEnvVars(envVars.filter(v => v.id !== varId)); } catch (err) { toast.error(err.data?.message || 'Failed'); }
  };

  if (loading) return <div className="space-y-4">{[1,2,3].map(i => <SkeletonCard key={i} />)}</div>;
  if (!app) return null;

  return (
    <>
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/applications')} className="p-2 hover:bg-surface-variant rounded-full transition-all">
            <span className="material-symbols-outlined text-outline">arrow_back</span>
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h2 className="font-section-header text-section-header text-on-surface">{app.name}</h2>
              <StatusBadge status={app.status || 'active'} />
            </div>
            <p className="text-on-surface-variant text-sm mt-1">{app.description || 'No description'}</p>
          </div>
        </div>
        <div className="flex gap-3">
          <button onClick={handleScan} className="px-4 py-2 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold hover:bg-surface-variant transition-all flex items-center gap-2">
            <span className="material-symbols-outlined text-[16px]">search</span>Scan
          </button>
          <button onClick={handleDeploy} className="glow-button-primary px-4 py-2 rounded-lg text-on-primary-container text-sm font-semibold flex items-center gap-2">
            <span className="material-symbols-outlined text-[16px]">rocket_launch</span>Deploy
          </button>
          <button onClick={() => setShowDelete(true)} className="px-4 py-2 rounded-lg bg-error/10 border border-error/30 text-error text-sm font-semibold hover:bg-error/20 transition-all flex items-center gap-2">
            <span className="material-symbols-outlined text-[16px]">delete</span>Delete
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-surface-container-low p-1 rounded-xl border border-border-glass overflow-x-auto">
        {TABS.map(t => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-sm font-semibold rounded-lg transition-all whitespace-nowrap ${tab === t ? 'bg-primary text-on-primary shadow-lg' : 'text-outline hover:text-on-surface hover:bg-surface-elevated'}`}>{t}</button>
        ))}
      </div>

      {/* Tab Content */}
      {tab === 'Overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
          <div className="lg:col-span-2 space-y-gutter">
            <div className="glass-card rounded-xl p-6">
              <h4 className="text-lg font-semibold text-on-surface mb-4">Application Info</h4>
              <div className="grid grid-cols-2 gap-4">
                {[
                  ['Framework', app.framework || 'Auto-detect'],
                  ['Visibility', app.visibility || 'private'],
                  ['Created', app.created_at ? new Date(app.created_at).toLocaleDateString() : '—'],
                  ['Repository', app.repository_url || 'Not connected'],
                ].map(([k, v]) => (
                  <div key={k}>
                    <p className="text-[10px] text-outline font-label-caps uppercase">{k}</p>
                    <p className="text-sm text-on-surface font-medium truncate">{v}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="glass-card rounded-xl p-6">
            <h4 className="text-lg font-semibold text-on-surface mb-4">Quick Actions</h4>
            <div className="space-y-3">
              <button onClick={handleDeploy} className="w-full py-3 px-4 rounded-xl border border-border-glass flex items-center justify-between group hover:border-accent-cyan hover:bg-surface-elevated transition-all">
                <div className="flex items-center gap-3"><span className="material-symbols-outlined text-accent-cyan">rocket_launch</span><span className="text-sm font-medium">Deploy Now</span></div>
                <span className="material-symbols-outlined text-outline group-hover:text-on-surface">chevron_right</span>
              </button>
              <button onClick={handleScan} className="w-full py-3 px-4 rounded-xl border border-border-glass flex items-center justify-between group hover:border-accent-purple hover:bg-surface-elevated transition-all">
                <div className="flex items-center gap-3"><span className="material-symbols-outlined text-accent-purple">search</span><span className="text-sm font-medium">Scan Repository</span></div>
                <span className="material-symbols-outlined text-outline group-hover:text-on-surface">chevron_right</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {tab === 'Repository' && (
        <div className="glass-card rounded-xl p-6 space-y-6">
          <div className="flex justify-between items-center">
            <h4 className="text-lg font-semibold text-on-surface">Repository Connection</h4>
            <button onClick={handleSyncRepo} className="px-4 py-2 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold hover:bg-surface-variant transition-all flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">sync</span>Sync
            </button>
          </div>
          {repo ? (
            <div className="grid grid-cols-2 gap-4">
              {[
                ['Repository URL', repo.repository_url],
                ['Provider', repo.provider],
                ['Branch', repo.current_branch],
                ['Status', repo.status],
                ['Owner', repo.repository_owner],
                ['Last Synced', repo.last_synced_at ? new Date(repo.last_synced_at).toLocaleString() : '—'],
              ].map(([k, v]) => (
                <div key={k}>
                  <p className="text-[10px] text-outline font-label-caps uppercase">{k}</p>
                  <p className="text-sm text-on-surface font-medium break-all">{v || '—'}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <p className="text-outline text-sm">No repository connected. Connect one via the application settings.</p>
            </div>
          )}
          {branches.length > 0 && (
            <div>
              <p className="text-xs text-outline font-label-caps uppercase mb-2">Available Branches</p>
              <div className="flex flex-wrap gap-2">{branches.map(b => <span key={b} className="px-3 py-1 text-xs font-mono bg-surface-container-low border border-border-glass rounded-full text-on-surface-variant">{b}</span>)}</div>
            </div>
          )}
        </div>
      )}

      {tab === 'Build' && (
        <div className="glass-card rounded-xl p-6 space-y-6">
          <div className="flex justify-between items-center">
            <h4 className="text-lg font-semibold text-on-surface">Build Configuration</h4>
            <button onClick={handleDetectBuild} className="px-4 py-2 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold hover:bg-surface-variant transition-all flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">auto_fix</span>Auto-Detect
            </button>
          </div>
          {buildConfig ? (
            <div className="grid grid-cols-2 gap-4">
              {Object.entries(buildConfig).filter(([k]) => !['id', 'application_id', 'created_at', 'updated_at'].includes(k)).map(([k, v]) => (
                <div key={k}>
                  <p className="text-[10px] text-outline font-label-caps uppercase">{k.replace(/_/g, ' ')}</p>
                  <p className="text-sm text-on-surface font-mono break-all">{String(v ?? '—')}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-outline text-sm text-center py-8">No build configuration detected yet. Click Auto-Detect to scan your repository.</p>
          )}
        </div>
      )}

      {tab === 'Deployments' && (
        <div className="glass-card rounded-xl overflow-hidden">
          <div className="p-6 border-b border-border-glass flex justify-between items-center">
            <h4 className="text-lg font-semibold text-on-surface">Deployment History</h4>
            <button onClick={handleDeploy} className="glow-button-primary px-4 py-2 rounded-lg text-on-primary-container text-sm font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">add</span>New Deployment
            </button>
          </div>
          <table className="w-full text-left">
            <thead>
              <tr className="bg-surface-container-low/50">
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">#</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Status</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Duration</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Triggered</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-glass">
              {deployments.length === 0 ? (
                <tr><td colSpan={4} className="px-6 py-12 text-center text-outline">No deployments yet.</td></tr>
              ) : deployments.map(d => (
                <tr key={d.id} className="hover:bg-surface-elevated transition-colors">
                  <td className="px-6 py-4 text-sm font-mono text-on-surface">{d.deployment_number}</td>
                  <td className="px-6 py-4"><StatusBadge status={d.status} /></td>
                  <td className="px-6 py-4 text-sm font-mono text-on-surface-variant">{d.duration_seconds ? `${d.duration_seconds}s` : '—'}</td>
                  <td className="px-6 py-4 text-sm text-on-surface-variant">{d.created_at ? new Date(d.created_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'Environment' && (
        <div className="glass-card rounded-xl overflow-hidden">
          <div className="p-6 border-b border-border-glass flex justify-between items-center">
            <h4 className="text-lg font-semibold text-on-surface">Environment Variables</h4>
            <button onClick={() => setShowEnvModal(true)} className="glow-button-primary px-4 py-2 rounded-lg text-on-primary-container text-sm font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">add</span>Add Variable
            </button>
          </div>
          <table className="w-full text-left">
            <thead>
              <tr className="bg-surface-container-low/50">
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Key</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Value</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Category</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-glass">
              {envVars.length === 0 ? (
                <tr><td colSpan={4} className="px-6 py-12 text-center text-outline">No environment variables configured.</td></tr>
              ) : envVars.map(v => (
                <tr key={v.id} className="hover:bg-surface-elevated transition-colors">
                  <td className="px-6 py-4 text-sm font-mono text-on-surface font-semibold">{v.key}</td>
                  <td className="px-6 py-4 text-sm font-mono text-on-surface-variant">{v.is_secret ? '••••••••' : v.value}</td>
                  <td className="px-6 py-4"><span className="px-2 py-1 text-[10px] font-mono bg-surface-container-low border border-border-glass rounded text-outline uppercase">{v.category}</span></td>
                  <td className="px-6 py-4">
                    <button onClick={() => handleDeleteEnv(v.id)} className="p-1.5 hover:bg-error/20 rounded text-error transition-all"><span className="material-symbols-outlined text-[18px]">delete</span></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'Logs' && (
        <div className="glass-card rounded-xl p-6">
          <h4 className="text-lg font-semibold text-on-surface mb-4">Application Logs</h4>
          <div className="bg-surface-container-lowest rounded-lg p-4 font-mono text-xs text-on-surface-variant max-h-[500px] overflow-y-auto space-y-1 border border-border-glass">
            {logs.length === 0 ? (
              <p className="text-outline">No logs available. Deploy the application to see logs here.</p>
            ) : logs.map((l, i) => (
              <div key={i} className="flex gap-2"><span className="text-outline">{l.timestamp || ''}</span><span>{l.message || l}</span></div>
            ))}
          </div>
        </div>
      )}

      <ConfirmDialog open={showDelete} onClose={() => setShowDelete(false)} onConfirm={handleDelete} title="Delete Application" message="Are you sure you want to delete this application? This action is permanent." confirmText="Delete" />

      {/* Env Create Modal */}
      {showEnvModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={() => setShowEnvModal(false)}>
          <div className="glass-card rounded-2xl p-8 max-w-lg w-full mx-4 relative" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-on-surface mb-6">Add Environment Variable</h3>
            <form className="space-y-4" onSubmit={handleCreateEnv}>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">KEY</label><input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface font-mono input-focus-cyan placeholder:text-outline/50" placeholder="DATABASE_URL" required value={envForm.key} onChange={e => setEnvForm({ ...envForm, key: e.target.value })} /></div>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">VALUE</label><input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface font-mono input-focus-cyan placeholder:text-outline/50" placeholder="postgres://..." required value={envForm.value} onChange={e => setEnvForm({ ...envForm, value: e.target.value })} /></div>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">DESCRIPTION</label><input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan placeholder:text-outline/50" placeholder="Optional description" value={envForm.description} onChange={e => setEnvForm({ ...envForm, description: e.target.value })} /></div>
              <div className="flex items-center gap-4">
                <label className="flex items-center gap-2 text-sm text-on-surface-variant"><input type="checkbox" className="w-4 h-4 rounded border-border-glass bg-surface-container-low text-accent-purple" checked={envForm.is_secret} onChange={e => setEnvForm({ ...envForm, is_secret: e.target.checked })} />Secret</label>
                <select className="bg-surface-container-low border border-border-glass rounded-lg py-2 px-3 text-sm text-on-surface" value={envForm.category} onChange={e => setEnvForm({ ...envForm, category: e.target.value })}><option value="general">General</option><option value="database">Database</option><option value="api">API</option><option value="auth">Auth</option></select>
              </div>
              <div className="flex gap-3 justify-end pt-2">
                <button type="button" onClick={() => setShowEnvModal(false)} className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all">Cancel</button>
                <button type="submit" className="glowing-button text-white px-6 py-2.5 rounded-lg font-semibold">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
