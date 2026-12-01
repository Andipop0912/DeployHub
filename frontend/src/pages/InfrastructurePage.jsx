import { useState, useEffect } from 'react';
import api from '../utils/api';
import StatusBadge from '../components/ui/StatusBadge';
import EmptyState from '../components/ui/EmptyState';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import { SkeletonCard } from '../components/ui/LoadingSkeleton';
import toast from 'react-hot-toast';

export default function InfrastructurePage() {
  const [tab, setTab] = useState('servers');
  const [servers, setServers] = useState([]);
  const [cloudAccounts, setCloudAccounts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateServer, setShowCreateServer] = useState(false);
  const [showConnectCloud, setShowConnectCloud] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteType, setDeleteType] = useState('');
  const [serverForm, setServerForm] = useState({ name: '', hostname: '', port: 22, username: 'ubuntu', ssh_key: '', provider: 'aws' });
  const [cloudForm, setCloudForm] = useState({ provider: 'aws', account_name: '', access_key_id: '', secret_access_key: '', region: 'us-east-1' });

  useEffect(() => {
    async function load() {
      try {
        const [srv, ca] = await Promise.allSettled([
          api.get('/deployment-servers'),
          api.get('/cloud-accounts'),
        ]);
        if (srv.status === 'fulfilled') setServers(srv.value.data || []);
        if (ca.status === 'fulfilled') setCloudAccounts(ca.value.data || []);
      } catch {}
      setLoading(false);
    }
    load();
  }, []);

  const refreshServers = async () => { try { const r = await api.get('/deployment-servers'); setServers(r.data || []); } catch {} };
  const refreshCloud = async () => { try { const r = await api.get('/cloud-accounts'); setCloudAccounts(r.data || []); } catch {} };

  const handleCreateServer = async (e) => {
    e.preventDefault();
    try {
      await api.post('/deployment-servers', serverForm);
      toast.success('Server created');
      setShowCreateServer(false);
      setServerForm({ name: '', hostname: '', port: 22, username: 'ubuntu', ssh_key: '', provider: 'aws' });
      refreshServers();
    } catch (err) { toast.error(err.data?.message || 'Failed'); }
  };

  const handleConnectCloud = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        provider: cloudForm.provider,
        account_name: cloudForm.account_name,
        access_key: cloudForm.access_key_id,
        secret_key: cloudForm.secret_access_key,
        default_region: cloudForm.region
      };
      await api.post('/cloud-accounts/connect', payload);
      toast.success('Cloud account connected');
      setShowConnectCloud(false);
      setCloudForm({ provider: 'aws', account_name: '', access_key_id: '', secret_access_key: '', region: 'us-east-1' });
      refreshCloud();
    } catch (err) { toast.error(err.data?.message || 'Failed'); }
  };

  const handleDelete = async () => {
    try {
      if (deleteType === 'server') { await api.delete(`/deployment-servers/${deleteTarget}`); refreshServers(); }
      else { await api.delete(`/cloud-accounts/${deleteTarget}`); refreshCloud(); }
      toast.success('Deleted successfully');
    } catch (err) { toast.error(err.data?.message || 'Delete failed'); }
    setDeleteTarget(null);
  };

  const handleServerAction = async (serverId, action) => {
    try {
      await api.post(`/deployment-servers/${serverId}/${action}`);
      toast.success(`Server ${action} successful`);
      refreshServers();
    } catch (err) { toast.error(err.data?.message || `${action} failed`); }
  };

  if (loading) return <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter">{[1,2,3,4].map(i => <SkeletonCard key={i} />)}</div>;

  return (
    <>
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="font-section-header text-section-header text-on-surface">Infrastructure</h2>
          <p className="text-on-surface-variant text-sm mt-1">Manage your deployment servers and cloud accounts.</p>
        </div>
      </div>

      {/* Tab Switcher */}
      <div className="flex gap-1 bg-surface-container-low p-1 rounded-xl border border-border-glass">
        <button onClick={() => setTab('servers')} className={`px-6 py-2 text-sm font-semibold rounded-lg transition-all ${tab === 'servers' ? 'bg-primary text-on-primary shadow-lg' : 'text-outline hover:text-on-surface'}`}>
          Deployment Servers ({servers.length})
        </button>
        <button onClick={() => setTab('cloud')} className={`px-6 py-2 text-sm font-semibold rounded-lg transition-all ${tab === 'cloud' ? 'bg-primary text-on-primary shadow-lg' : 'text-outline hover:text-on-surface'}`}>
          Cloud Accounts ({cloudAccounts.length})
        </button>
      </div>

      {/* Servers Tab */}
      {tab === 'servers' && (
        <>

          {servers.length === 0 ? (
            <EmptyState icon="dns" title="No Deployment Servers" description="Create a new dedicated server or run a deployment wizard to automatically provision a server." />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter">
              {servers.map(srv => (
                <div key={srv.id} className="glass-card glass-card-hover rounded-xl p-6 relative overflow-hidden">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-accent-cyan/10 flex items-center justify-center text-accent-cyan">
                        <span className="material-symbols-outlined">dns</span>
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-on-surface">{srv.name}</h3>
                        <p className="text-[10px] text-outline font-mono">{srv.hostname}:{srv.port}</p>
                      </div>
                    </div>
                    <StatusBadge status={srv.status || 'UNKNOWN'} />
                  </div>
                  <div className="grid grid-cols-2 gap-2 mb-4 text-xs">
                    <div><span className="text-outline">Provider:</span> <span className="text-on-surface-variant">{srv.provider}</span></div>
                    <div><span className="text-outline">User:</span> <span className="text-on-surface-variant font-mono">{srv.username}</span></div>
                    <div><span className="text-outline">Docker:</span> <span className="text-on-surface-variant">{srv.docker_status || '—'}</span></div>
                    <div><span className="text-outline">Jenkins:</span> <span className="text-on-surface-variant">{srv.jenkins_status || '—'}</span></div>
                  </div>
                  <div className="flex gap-2 pt-4 border-t border-border-glass">
                    <button onClick={() => handleServerAction(srv.id, 'start')} className="px-3 py-1.5 rounded-lg bg-accent-cyan/10 text-accent-cyan text-xs font-semibold hover:bg-accent-cyan/20 transition-all">Start</button>
                    <button onClick={() => handleServerAction(srv.id, 'stop')} className="px-3 py-1.5 rounded-lg bg-tertiary/10 text-tertiary text-xs font-semibold hover:bg-tertiary/20 transition-all">Stop</button>
                    <button onClick={() => handleServerAction(srv.id, 'restart')} className="px-3 py-1.5 rounded-lg bg-primary/10 text-primary text-xs font-semibold hover:bg-primary/20 transition-all">Restart</button>
                    <button onClick={() => handleServerAction(srv.id, 'sync')} className="px-3 py-1.5 rounded-lg bg-surface-elevated text-on-surface-variant text-xs font-semibold hover:bg-surface-variant transition-all">Sync</button>
                    <button onClick={() => { setDeleteTarget(srv.id); setDeleteType('server'); }} className="ml-auto px-3 py-1.5 rounded-lg bg-error/10 text-error text-xs font-semibold hover:bg-error/20 transition-all">Delete</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* Cloud Accounts Tab */}
      {tab === 'cloud' && (
        <>
          <div className="flex justify-end">
            <button onClick={() => setShowConnectCloud(true)} className="glow-button-primary px-6 py-2.5 rounded-lg text-on-primary-container font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">cloud_sync</span>Connect Account
            </button>
          </div>

          {cloudAccounts.length === 0 ? (
            <EmptyState icon="cloud" title="No Cloud Accounts" description="Connect your AWS, GCP, or Azure account to manage infrastructure." action={
              <button onClick={() => setShowConnectCloud(true)} className="glow-button-primary px-6 py-3 rounded-lg text-on-primary-container font-semibold flex items-center gap-2"><span className="material-symbols-outlined text-[18px]">cloud_sync</span>Connect Account</button>
            } />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter">
              {cloudAccounts.map(ca => (
                <div key={ca.id} className="glass-card glass-card-hover rounded-xl p-6 relative overflow-hidden">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center text-primary">
                        <span className="material-symbols-outlined">cloud</span>
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-on-surface">{ca.account_name || ca.provider}</h3>
                        <p className="text-[10px] text-outline font-mono uppercase">{ca.provider} • {ca.region}</p>
                      </div>
                    </div>
                    <StatusBadge status={ca.status || 'connected'} />
                  </div>
                  <div className="grid grid-cols-2 gap-2 mb-4 text-xs">
                    <div><span className="text-outline">Account ID:</span> <span className="text-on-surface-variant font-mono">{ca.aws_account_id || '—'}</span></div>
                    <div><span className="text-outline">Default:</span> <span className="text-on-surface-variant">{ca.is_default ? 'Yes' : 'No'}</span></div>
                  </div>
                  <div className="flex gap-2 pt-4 border-t border-border-glass">
                    <button onClick={async () => { try { await api.post(`/cloud-accounts/${ca.id}/validate`); toast.success('Account validated'); } catch(e) { toast.error(e.data?.message || 'Validation failed'); } }} className="px-3 py-1.5 rounded-lg bg-accent-cyan/10 text-accent-cyan text-xs font-semibold hover:bg-accent-cyan/20 transition-all">Validate</button>
                    <button onClick={() => { setDeleteTarget(ca.id); setDeleteType('cloud'); }} className="ml-auto px-3 py-1.5 rounded-lg bg-error/10 text-error text-xs font-semibold hover:bg-error/20 transition-all">Delete</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      <ConfirmDialog open={!!deleteTarget} onClose={() => setDeleteTarget(null)} onConfirm={handleDelete} title={`Delete ${deleteType === 'server' ? 'Server' : 'Cloud Account'}`} message="This action cannot be undone." confirmText="Delete" />

      {/* Connect Cloud Modal */}
      {showConnectCloud && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={() => setShowConnectCloud(false)}>
          <div className="glass-card rounded-2xl p-8 max-w-lg w-full mx-4 relative" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-on-surface mb-6">Connect Cloud Account</h3>
            <form className="space-y-4" onSubmit={handleConnectCloud}>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">PROVIDER</label><select className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface" value={cloudForm.provider} onChange={e => setCloudForm({...cloudForm, provider: e.target.value})}><option value="aws">AWS</option><option value="gcp">GCP</option><option value="azure">Azure</option></select></div>
                <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">ACCOUNT NAME</label><input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan placeholder:text-outline/50" placeholder="My AWS Account" required value={cloudForm.account_name} onChange={e => setCloudForm({...cloudForm, account_name: e.target.value})} /></div>
              </div>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">ACCESS KEY ID</label><input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface font-mono input-focus-cyan placeholder:text-outline/50" placeholder="AKIA..." required value={cloudForm.access_key_id} onChange={e => setCloudForm({...cloudForm, access_key_id: e.target.value})} /></div>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">SECRET ACCESS KEY</label><input type="password" className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface font-mono input-focus-cyan placeholder:text-outline/50" placeholder="••••••••" required value={cloudForm.secret_access_key} onChange={e => setCloudForm({...cloudForm, secret_access_key: e.target.value})} /></div>
              <div className="space-y-2"><label className="font-label-caps text-label-caps text-outline block">REGION</label><select className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface" value={cloudForm.region} onChange={e => setCloudForm({...cloudForm, region: e.target.value})}><option value="us-east-1">US East (N. Virginia)</option><option value="us-west-2">US West (Oregon)</option><option value="eu-central-1">EU (Frankfurt)</option><option value="ap-south-1">Asia Pacific (Mumbai)</option><option value="ap-southeast-2">Asia Pacific (Sydney)</option></select></div>
              <div className="flex gap-3 justify-end pt-2">
                <button type="button" onClick={() => setShowConnectCloud(false)} className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all">Cancel</button>
                <button type="submit" className="glowing-button text-white px-6 py-2.5 rounded-lg font-semibold">Connect</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
