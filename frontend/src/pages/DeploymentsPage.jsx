import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../utils/api';
import toast from 'react-hot-toast';

const STATUS_PROGRESS_MAP = {
  'CREATED': 5,
  'QUEUED': 10,
  'VALIDATING': 15,
  'WAITING_FOR_EXECUTOR': 20,
  'EXECUTION_ACCEPTED': 25,
  'PROVISIONING': 35,
  'INSTALLING_DEPENDENCIES': 45,
  'INSTALLING_DOCKER': 50,
  'INSTALLING_AGENT': 55,
  'BUILDING': 65,
  'TESTING': 70,
  'DOCKER_BUILD': 75,
  'DOCKER_PUSH': 80,
  'DEPLOYING': 85,
  'HEALTH_CHECK': 90,
  'RUNNING': 95,
  'COMPLETED': 100,
  'SUCCESS': 100,
  'FAILED': 100,
  'CANCELLED': 100,
  'ROLLED_BACK': 100
};

export default function DeploymentsPage() {
  const navigate = useNavigate();
  const [deployments, setDeployments] = useState([]);
  const [apps, setApps] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Search & Filters
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [appFilter, setAppFilter] = useState('');

  useEffect(() => {
    // Load static applications list for filter dropdown
    api.get('/applications?limit=100')
      .then(res => setApps(res.data?.applications || []))
      .catch(() => {});
      
    loadDeployments();
  }, []);

  async function loadDeployments() {
    try {
      const res = await api.get('/deployments');
      setDeployments(res.data || []);
    } catch (err) {
      toast.error('Failed to load deployments');
    } finally {
      setLoading(false);
    }
  }

  const handleCancel = async (id) => {
    try {
      await api.post(`/deployments/${id}/cancel`);
      toast.success('Deployment cancelled successfully');
      loadDeployments();
    } catch (err) {
      toast.error(err.data?.message || 'Failed to cancel deployment');
    }
  };

  const handleRedeploy = async (id) => {
    try {
      const res = await api.post(`/deployments/${id}/redeploy`);
      toast.success('Redeployment triggered successfully');
      navigate(`/deployments/${res.data.data.deployment_id}/live`);
    } catch (err) {
      toast.error(err.data?.message || 'Failed to trigger redeployment');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Are you sure you want to delete this deployment history? This action cannot be undone.')) {
      try {
        await api.delete(`/deployments/${id}`);
        toast.success('Deployment history deleted successfully');
        loadDeployments();
      } catch (err) {
        toast.error(err.data?.message || 'Failed to delete deployment');
      }
    }
  };


  const getStatusClass = (status) => {
    switch (status) {
      case 'COMPLETED':
      case 'SUCCESS':
        return 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/25';
      case 'RUNNING':
        return 'bg-sky-500/10 text-sky-400 border border-sky-500/25 animate-pulse';
      case 'FAILED':
        return 'bg-rose-500/10 text-rose-400 border border-rose-500/25';
      case 'CANCELLED':
        return 'bg-amber-500/10 text-amber-400 border border-amber-500/25';
      default:
        return 'bg-sky-500/10 text-sky-400 border border-sky-500/25';
    }
  };

  const isActiveStatus = (status) => {
    return !['COMPLETED', 'SUCCESS', 'FAILED', 'CANCELLED', 'ROLLED_BACK'].includes(status);
  };

  const getProgressPercent = (status) => {
    return STATUS_PROGRESS_MAP[status] || 0;
  };

  // Filter deployments locally for super reactive UI experience
  const filteredDeployments = deployments.filter(dep => {
    if (search.trim()) {
      const q = search.toLowerCase();
      const numMatch = dep.deployment_number?.toLowerCase().includes(q);
      const branchMatch = dep.branch?.toLowerCase().includes(q);
      const hashMatch = dep.commit_hash?.toLowerCase().includes(q);
      const msgMatch = dep.commit_message?.toLowerCase().includes(q);
      const appMatch = dep.application_name?.toLowerCase().includes(q);
      
      if (!numMatch && !branchMatch && !hashMatch && !msgMatch && !appMatch) {
        return false;
      }
    }

    if (appFilter && dep.application_id !== Number(appFilter)) {
      return false;
    }

    if (statusFilter && dep.status !== statusFilter) {
      return false;
    }

    return true;
  });

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[500px]">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-stack-lg max-w-7xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border-glass pb-6">
        <div>
          <h1 className="font-section-header text-section-header font-bold text-primary">Deployment Center</h1>
          <p className="text-on-surface-variant mt-1">Real-time execution dashboard for building, testing, and deploying your code.</p>
        </div>
      </div>

      {/* Filters Form */}
      <div className="glass-card p-4 flex flex-col md:flex-row gap-4 items-end">
        <div className="flex-grow space-y-1 w-full">
          <label className="text-xs font-semibold text-outline uppercase">Search Commit / Branch / ID</label>
          <div className="relative">
            <span className="material-symbols-outlined absolute left-3 top-2.5 text-outline text-[20px]">search</span>
            <input
              type="text"
              placeholder="Search by commit message, hash, branch, or DEP-ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="bg-surface-elevated text-on-surface pl-10 pr-4 py-2 w-full rounded border border-border-glass focus:border-primary focus:outline-none text-sm"
            />
          </div>
        </div>

        <div className="w-full md:w-48 space-y-1">
          <label className="text-xs font-semibold text-outline uppercase">Application</label>
          <select
            value={appFilter}
            onChange={(e) => setAppFilter(e.target.value)}
            className="bg-surface-elevated text-on-surface px-4 py-2 w-full rounded border border-border-glass focus:border-primary focus:outline-none text-sm"
          >
            <option value="">All Applications</option>
            {apps.map(app => (
              <option key={app.id} value={app.id}>{app.name}</option>
            ))}
          </select>
        </div>

        <div className="w-full md:w-48 space-y-1">
          <label className="text-xs font-semibold text-outline uppercase">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-surface-elevated text-on-surface px-4 py-2 w-full rounded border border-border-glass focus:border-primary focus:outline-none text-sm"
          >
            <option value="">All Statuses</option>
            <option value="RUNNING">Running</option>
            <option value="COMPLETED">Completed</option>
            <option value="FAILED">Failed</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>
      </div>

      {/* Deployments List */}
      {filteredDeployments.length === 0 ? (
        <div className="glass-card text-center py-16">
          <span className="material-symbols-outlined text-outline text-5xl mb-4">rocket_launch</span>
          <p className="text-on-surface-variant font-medium text-lg">No deployments found</p>
          <p className="text-outline text-sm mt-1">Start by creating a new deployment in the sidebar.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredDeployments.map((dep) => {
            const active = isActiveStatus(dep.status);
            const progress = getProgressPercent(dep.status);
            return (
              <div key={dep.id} className="glass-card p-5 hover:border-primary/45 transition-all flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
                {/* Info Column */}
                <div className="space-y-3 flex-grow w-full md:w-auto">
                  <div className="flex flex-wrap items-center gap-3">
                    <h3 className="font-semibold text-lg text-on-surface">Deployment {dep.deployment_number}</h3>
                    <span className="text-xs text-outline font-mono">({dep.environment})</span>
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wider ${getStatusClass(dep.status)}`}>
                      {dep.status}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-5 gap-x-6 gap-y-2 text-sm text-on-surface-variant">
                    <div>
                      <span className="text-outline text-xs uppercase font-semibold block">Application</span>
                      <span className="font-medium text-on-surface">{dep.application_name || 'Generic App'}</span>
                    </div>
                    <div>
                      <span className="text-outline text-xs uppercase font-semibold block">Branch / SHA</span>
                      <span className="font-mono text-xs text-on-surface truncate block max-w-[150px]">
                        {dep.branch || 'N/A'} {dep.commit_hash ? `/ ${dep.commit_hash.substring(0, 7)}` : ''}
                      </span>
                    </div>
                    <div>
                      <span className="text-outline text-xs uppercase font-semibold block">Strategy</span>
                      <span className="capitalize text-on-surface">{dep.deployment_mode}</span>
                    </div>
                    <div>
                      <span className="text-outline text-xs uppercase font-semibold block">Duration</span>
                      <span className="text-on-surface">{dep.duration_seconds ? `${dep.duration_seconds}s` : '--'}</span>
                    </div>
                    <div>
                      <span className="text-outline text-xs uppercase font-semibold block">Started At</span>
                      <span className="text-xs text-on-surface">
                        {dep.started_at ? new Date(dep.started_at).toLocaleString() : 'N/A'}
                      </span>
                    </div>
                  </div>

                  {dep.commit_message && (
                    <p className="text-xs text-outline italic mt-1 font-mono">"{dep.commit_message}"</p>
                  )}

                  {/* Progress bar */}
                  {active && (
                    <div className="space-y-1 pt-2 max-w-xl">
                      <div className="flex justify-between text-xs font-medium text-outline">
                        <span>Executing Step: <strong className="text-primary">{dep.current_stage || dep.status}</strong></span>
                        <span>{progress}%</span>
                      </div>
                      <div className="w-full bg-surface-elevated h-2.5 rounded-full overflow-hidden border border-border-glass">
                        <div
                          className="bg-primary h-full rounded-full transition-all duration-500 shadow-glow"
                          style={{ width: `${progress}%` }}
                        ></div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Actions Column */}
                <div className="flex md:flex-col gap-2 w-full md:w-auto items-stretch md:items-end justify-start">
                  <button
                    onClick={() => navigate(`/deployments/${dep.id}/live`)}
                    className="glow-button-primary px-4 py-2 rounded text-xs font-semibold inline-flex items-center justify-center gap-1.5 flex-grow md:flex-grow-0"
                  >
                    <span className="material-symbols-outlined text-[16px]">terminal</span>
                    Live Console
                  </button>

                  {active && (
                    <button
                      onClick={(e) => { e.stopPropagation(); handleCancel(dep.id); }}
                      className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 px-4 py-2 rounded text-xs font-semibold inline-flex items-center justify-center gap-1.5 flex-grow md:flex-grow-0"
                    >
                      <span className="material-symbols-outlined text-[16px]">cancel</span>
                      Cancel
                    </button>
                  )}

                   {!active && (
                    <>
                      <button
                        onClick={(e) => { e.stopPropagation(); handleRedeploy(dep.id); }}
                        className="bg-surface-elevated hover:bg-surface-elevated-hover text-on-surface border border-border-glass px-4 py-2 rounded text-xs font-semibold inline-flex items-center justify-center gap-1.5 flex-grow md:flex-grow-0"
                      >
                        <span className="material-symbols-outlined text-[16px]">refresh</span>
                        Redeploy
                      </button>
                      <button
                        onClick={(e) => { e.stopPropagation(); handleDelete(dep.id); }}
                        className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 px-4 py-2 rounded text-xs font-semibold inline-flex items-center justify-center gap-1.5 flex-grow md:flex-grow-0"
                      >
                        <span className="material-symbols-outlined text-[16px]">delete</span>
                        Delete
                      </button>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
