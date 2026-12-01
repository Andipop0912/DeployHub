import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../utils/api';
import StatusBadge from '../components/ui/StatusBadge';
import EmptyState from '../components/ui/EmptyState';
import ConfirmDialog from '../components/ui/ConfirmDialog';
import { SkeletonTable } from '../components/ui/LoadingSkeleton';
import toast from 'react-hot-toast';

export default function ApplicationsPage() {
  const navigate = useNavigate();
  const [apps, setApps] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [frameworkFilter, setFrameworkFilter] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [offset, setOffset] = useState(0);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState({ name: '', repository_url: '', description: '', framework: '' });
  const limit = 12;

  const fetchApps = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ limit, offset, sort_by: sortBy, sort_dir: sortDir });
      if (search) params.set('search', search);
      if (statusFilter) params.set('status', statusFilter);
      if (frameworkFilter) params.set('framework', frameworkFilter);
      const res = await api.get(`/applications?${params}`);
      setApps(res.data.applications || []);
      setTotal(res.data.total || 0);
    } catch { toast.error('Failed to load applications'); }
    setLoading(false);
  };

  useEffect(() => { fetchApps(); }, [search, statusFilter, frameworkFilter, sortBy, sortDir, offset]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.delete(`/applications/${deleteTarget}`);
      toast.success('Application deleted');
      setDeleteTarget(null);
      fetchApps();
    } catch (err) { toast.error(err.data?.message || 'Delete failed'); }
  };

  const handleDeploy = (appId) => {
    navigate(`/new-deployment?app_id=${appId}`);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post('/applications', createForm);
      toast.success('Application created');
      setShowCreate(false);
      setCreateForm({ name: '', repository_url: '', description: '', framework: '' });
      fetchApps();
    } catch (err) { toast.error(err.data?.message || 'Create failed'); }
  };

  return (
    <>
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="font-section-header text-section-header text-on-surface">Applications</h2>
          <p className="text-on-surface-variant text-sm mt-1">{total} applications registered</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="glow-button-primary px-6 py-2.5 rounded-lg text-on-primary-container font-semibold flex items-center gap-2">
          <span className="material-symbols-outlined text-[18px]">add</span>
          New Application
        </button>
      </div>

      {/* Filters */}
      <div className="glass-card rounded-xl p-4 flex flex-wrap gap-4 items-center">
        <div className="relative flex-1 min-w-[200px]">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">search</span>
          <input
            className="w-full bg-surface-container-low border border-border-glass rounded-lg py-2 pl-10 pr-4 text-sm text-on-surface input-focus-cyan transition-all placeholder:text-outline/50"
            placeholder="Search applications..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
          />
        </div>
        <select className="bg-surface-container-low border border-border-glass rounded-lg py-2 px-3 text-sm text-on-surface" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setOffset(0); }}>
          <option value="">All Status</option>
          <option value="active">Active</option>
          <option value="archived">Archived</option>
        </select>
        <select className="bg-surface-container-low border border-border-glass rounded-lg py-2 px-3 text-sm text-on-surface" value={frameworkFilter} onChange={(e) => { setFrameworkFilter(e.target.value); setOffset(0); }}>
          <option value="">All Frameworks</option>
          <option value="react">React</option>
          <option value="nextjs">Next.js</option>
          <option value="flask">Flask</option>
          <option value="express">Express</option>
          <option value="django">Django</option>
          <option value="spring-boot">Spring Boot</option>
        </select>
        <select className="bg-surface-container-low border border-border-glass rounded-lg py-2 px-3 text-sm text-on-surface" value={`${sortBy}:${sortDir}`} onChange={(e) => { const [s, d] = e.target.value.split(':'); setSortBy(s); setSortDir(d); setOffset(0); }}>
          <option value="created_at:desc">Newest First</option>
          <option value="created_at:asc">Oldest First</option>
          <option value="name:asc">Name A-Z</option>
          <option value="name:desc">Name Z-A</option>
        </select>
      </div>

      {loading ? <SkeletonTable rows={5} /> : apps.length === 0 ? (
        <EmptyState
          icon="apps"
          title="No Applications Yet"
          description="Create your first application to start deploying to the cloud."
          action={
            <button onClick={() => setShowCreate(true)} className="glow-button-primary px-6 py-3 rounded-lg text-on-primary-container font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">add</span>
              Create Application
            </button>
          }
        />
      ) : (
        <>
          {/* App Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-gutter">
            {apps.map((app) => (
              <div key={app.id} className="glass-card glass-card-hover rounded-xl p-6 relative overflow-hidden cursor-pointer group" onClick={() => navigate(`/applications/${app.id}`)}>
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-primary-container/20 flex items-center justify-center text-primary">
                      <span className="material-symbols-outlined">web</span>
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-on-surface">{app.name}</h3>
                      <p className="text-[10px] text-outline font-mono">{app.framework || 'custom'}</p>
                    </div>
                  </div>
                  <StatusBadge status={app.status || 'active'} />
                </div>
                {app.description && <p className="text-xs text-on-surface-variant mb-4 line-clamp-2">{app.description}</p>}
                <div className="flex items-center justify-between mt-auto pt-4 border-t border-border-glass">
                  <span className="text-[10px] text-outline font-mono">{app.repository_url ? app.repository_url.split('/').pop() : 'No repo'}</span>
                  <div className="flex gap-1">
                    <button onClick={(e) => { e.stopPropagation(); handleDeploy(app.id); }} className="p-1.5 hover:bg-primary-container/20 rounded text-primary transition-all" title="Deploy">
                      <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
                    </button>
                    <button onClick={(e) => { e.stopPropagation(); setDeleteTarget(app.id); }} className="p-1.5 hover:bg-error/20 rounded text-error transition-all" title="Delete">
                      <span className="material-symbols-outlined text-[18px]">delete</span>
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {total > limit && (
            <div className="flex justify-center items-center gap-4 pt-4">
              <button onClick={() => setOffset(Math.max(0, offset - limit))} disabled={offset === 0} className="px-4 py-2 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold disabled:opacity-30 hover:bg-surface-variant transition-all">Previous</button>
              <span className="text-sm text-outline font-mono">{offset + 1}–{Math.min(offset + limit, total)} of {total}</span>
              <button onClick={() => setOffset(offset + limit)} disabled={offset + limit >= total} className="px-4 py-2 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold disabled:opacity-30 hover:bg-surface-variant transition-all">Next</button>
            </div>
          )}
        </>
      )}

      {/* Delete Confirm */}
      <ConfirmDialog open={!!deleteTarget} onClose={() => setDeleteTarget(null)} onConfirm={handleDelete} title="Delete Application" message="This action cannot be undone. All associated deployments, environment variables, and configurations will be permanently removed." confirmText="Delete" />

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={() => setShowCreate(false)}>
          <div className="glass-card rounded-2xl p-8 max-w-lg w-full mx-4 relative" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-on-surface mb-6">Create New Application</h3>
            <form className="space-y-5" onSubmit={handleCreate}>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">APPLICATION NAME</label>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" placeholder="my-app" required value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} />
              </div>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">REPOSITORY URL</label>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" placeholder="https://github.com/org/repo" value={createForm.repository_url} onChange={(e) => setCreateForm({ ...createForm, repository_url: e.target.value })} />
              </div>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">DESCRIPTION</label>
                <textarea className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50 resize-none h-20" placeholder="Brief description..." value={createForm.description} onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })} />
              </div>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">FRAMEWORK</label>
                <select className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 px-4 text-on-surface" value={createForm.framework} onChange={(e) => setCreateForm({ ...createForm, framework: e.target.value })}>
                  <option value="">Auto-detect</option>
                  <option value="react">React</option>
                  <option value="nextjs">Next.js</option>
                  <option value="flask">Flask</option>
                  <option value="express">Express</option>
                  <option value="django">Django</option>
                  <option value="spring-boot">Spring Boot</option>
                </select>
              </div>
              <div className="flex gap-3 justify-end pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all">Cancel</button>
                <button type="submit" className="glowing-button text-white px-6 py-2.5 rounded-lg font-semibold">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
