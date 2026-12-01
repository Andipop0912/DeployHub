import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../utils/api';
import StatCard from '../components/ui/StatCard';
import StatusBadge from '../components/ui/StatusBadge';
import { SkeletonCard, SkeletonTable } from '../components/ui/LoadingSkeleton';
import toast from 'react-hot-toast';

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [deployments, setDeployments] = useState([]);
  const [servers, setServers] = useState([]);
  const [apps, setApps] = useState([]);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [ov, dep, srv, ap, act] = await Promise.allSettled([
          api.get('/dashboard/overview'),
          api.get('/dashboard/deployments'),
          api.get('/dashboard/servers'),
          api.get('/dashboard/applications'),
          api.get('/dashboard/activity'),
        ]);
        if (ov.status === 'fulfilled') setOverview(ov.value.data);
        if (dep.status === 'fulfilled') setDeployments(dep.value.data || []);
        if (srv.status === 'fulfilled') setServers(srv.value.data || []);
        if (ap.status === 'fulfilled') setApps(ap.value.data || []);
        if (act.status === 'fulfilled') setActivity(act.value.data || []);
      } catch { /* silent */ }
      setLoading(false);
    }
    load();
  }, []);

  const totalApps = overview?.total_applications ?? apps.length;
  const totalServers = overview?.total_deployment_servers ?? servers.length;
  const runningContainers = overview?.running_containers ?? apps.filter(a => a.is_container_running).length;
  const deploymentsToday = overview?.deployments_today ?? 0;
  const successRate = overview?.deployment_success_rate != null
    ? `${overview.deployment_success_rate}%`
    : deployments.length > 0
      ? `${Math.round((deployments.filter(d => d.status === 'SUCCESS' || d.status === 'COMPLETED').length / deployments.length) * 100)}%`
      : '—';

  if (loading) {
    return (
      <div className="space-y-stack-md">
        <div className="skeleton w-80 h-10 rounded-xl" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter">
          {[1,2,3,4].map(i => <SkeletonCard key={i} />)}
        </div>
        <SkeletonTable rows={3} />
      </div>
    );
  }

  return (
    <>
      {/* Welcome Banner */}
      <section className="relative overflow-hidden glass-card rounded-2xl p-8 flex flex-col md:flex-row justify-between items-center">
        <div className="relative z-10 text-center md:text-left">
          <h2 className="font-section-header text-section-header text-on-surface mb-2">
            Welcome back, {user?.full_name?.split(' ')[0] || user?.username || 'User'}.
          </h2>
          <p className="text-on-surface-variant text-body-lg">
            Your infrastructure is healthy. No critical alerts reported in the last 24 hours.
          </p>
        </div>
        <div className="mt-6 md:mt-0 flex gap-3 relative z-10">
          <button
            onClick={() => navigate('/applications')}
            className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all flex items-center gap-2"
          >
            <span className="material-symbols-outlined text-[18px]">add</span>
            New Application
          </button>
          <button
            onClick={() => navigate('/new-deployment')}
            className="glow-button-primary px-6 py-2.5 rounded-lg text-on-primary-container font-semibold transition-all flex items-center gap-2"
          >
            <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
            Deploy
          </button>
        </div>
        <div className="absolute -top-24 -right-24 w-64 h-64 bg-accent-purple/20 blur-[100px] rounded-full" />
        <div className="absolute -bottom-24 -left-24 w-64 h-64 bg-accent-cyan/10 blur-[100px] rounded-full" />
      </section>

      {/* Statistics Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter">
        <StatCard icon="apps" iconColor="bg-primary/10 text-primary" label="Active Applications" value={totalApps} badge={`${totalApps} total`} badgeColor="text-accent-cyan" />
        <StatCard icon="check_circle" iconColor="bg-secondary-fixed-dim/10 text-secondary-fixed-dim" label="Deployment Success" value={successRate} badge="Stable" badgeColor="text-accent-cyan" />
        <StatCard icon="deployed_code" iconColor="bg-accent-cyan/10 text-accent-cyan" label="Running Containers" value={runningContainers} badge={`${totalServers} servers`} badgeColor="text-outline" />
        <StatCard icon="speed" iconColor="bg-tertiary/10 text-tertiary" label="Deployments Today" value={deploymentsToday} badge={`${deployments.length} total`} badgeColor="text-outline" />
      </section>

      {/* Main Grid */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
        {/* Infrastructure Health */}
        <div className="lg:col-span-2 glass-card rounded-2xl p-8">
          <div className="flex justify-between items-center mb-8">
            <div>
              <h4 className="text-lg font-semibold text-on-surface">Infrastructure Health</h4>
              <p className="text-sm text-outline">Real-time uptime and response metrics across regions.</p>
            </div>
            <div className="flex gap-2 bg-surface-container-low p-1 rounded-lg border border-border-glass">
              <button className="px-3 py-1 text-xs font-semibold bg-primary text-on-primary rounded-md shadow-lg">Uptime</button>
              <button className="px-3 py-1 text-xs font-semibold text-outline hover:text-on-surface">Latency</button>
            </div>
          </div>
          {/* Simulated Area Chart */}
          <div className="h-64 w-full relative">
            <div className="absolute inset-0 flex items-end justify-between gap-1">
              {[85, 88, 82, 90, 94, 92, 89, 96, 93, 98, 99].map((h, i) => (
                <div key={i} className="w-full bg-gradient-to-t from-accent-purple/20 to-accent-purple/5 rounded-t-sm border-t-2 border-accent-purple" style={{ height: `${h}%` }} />
              ))}
            </div>
            <div className="absolute inset-0 border-b border-border-glass flex flex-col justify-between">
              <div className="border-t border-border-glass border-dashed w-full h-0" />
              <div className="border-t border-border-glass border-dashed w-full h-0" />
              <div className="border-t border-border-glass border-dashed w-full h-0" />
            </div>
          </div>
          <div className="grid grid-cols-3 mt-8 pt-6 border-t border-border-glass">
            {[{ label: 'US-EAST-1', value: '99.99%' }, { label: 'EU-CENTRAL-1', value: '99.98%' }, { label: 'AP-SOUTHEAST-2', value: '100%' }].map((r, i) => (
              <div key={i} className={`text-center ${i === 1 ? 'border-x border-border-glass' : ''}`}>
                <p className="text-xs text-outline uppercase font-label-caps">{r.label}</p>
                <p className="text-lg font-bold text-on-surface">{r.value}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Quick Actions */}
        <div className="flex flex-col gap-gutter">
          <div className="glass-card rounded-2xl p-6 flex flex-col justify-between h-full">
            <div>
              <h4 className="text-lg font-semibold text-on-surface mb-4">Quick Actions</h4>
              <div className="space-y-3">
                <button onClick={() => navigate('/infrastructure')} className="w-full py-3 px-4 rounded-xl border border-border-glass flex items-center justify-between group hover:border-accent-cyan hover:bg-surface-elevated transition-all">
                  <div className="flex items-center gap-3">
                    <span className="material-symbols-outlined text-accent-cyan">cloud_sync</span>
                    <span className="text-sm font-medium text-on-surface">Connect AWS Account</span>
                  </div>
                  <span className="material-symbols-outlined text-outline group-hover:text-on-surface transition-all">chevron_right</span>
                </button>
                <button className="w-full py-3 px-4 rounded-xl border border-border-glass flex items-center justify-between group hover:border-accent-purple hover:bg-surface-elevated transition-all">
                  <div className="flex items-center gap-3">
                    <span className="material-symbols-outlined text-accent-purple">terminal</span>
                    <span className="text-sm font-medium text-on-surface">Open CLI Terminal</span>
                  </div>
                  <span className="material-symbols-outlined text-outline group-hover:text-on-surface transition-all">chevron_right</span>
                </button>
                <button className="w-full py-3 px-4 rounded-xl border border-border-glass flex items-center justify-between group hover:border-primary-fixed-dim hover:bg-surface-elevated transition-all">
                  <div className="flex items-center gap-3">
                    <span className="material-symbols-outlined text-primary-fixed-dim">analytics</span>
                    <span className="text-sm font-medium text-on-surface">View Detailed Logs</span>
                  </div>
                  <span className="material-symbols-outlined text-outline group-hover:text-on-surface transition-all">chevron_right</span>
                </button>
              </div>
            </div>
            {/* HubAI Advice */}
            <div className="mt-8">
              <div className="p-4 bg-surface-container-low rounded-xl border border-border-glass">
                <div className="flex items-center gap-3 mb-2">
                  <div className="w-10 h-10 rounded-full bg-background flex items-center justify-center border border-border-glass">
                    <span className="material-symbols-outlined text-accent-cyan">robot_2</span>
                  </div>
                  <div>
                    <p className="text-xs font-bold text-on-surface">HubAI Advice</p>
                    <p className="text-[10px] text-outline">{activity.length} events logged</p>
                  </div>
                </div>
                <p className="text-xs text-on-surface-variant leading-relaxed">
                  {activity.length > 0 ? activity[0].message : 'No recent activity. Your infrastructure is running smoothly.'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Recent Deployments Table */}
      <section className="glass-card rounded-2xl overflow-hidden">
        <div className="p-6 border-b border-border-glass flex justify-between items-center">
          <h4 className="text-lg font-semibold text-on-surface">Recent Deployments</h4>
          <button onClick={() => navigate('/deployments')} className="text-sm font-semibold text-primary hover:text-accent-purple transition-all">View All Pipelines</button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="bg-surface-container-low/50">
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Application</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Deployment #</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Status</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Duration</th>
                <th className="px-6 py-4 font-label-caps text-label-caps text-outline uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-glass">
              {deployments.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-12 text-center text-outline">No deployments yet. Trigger your first deployment to see data here.</td>
                </tr>
              ) : (
                deployments.slice(0, 10).map((dep) => (
                  <tr key={dep.id} className="hover:bg-surface-elevated transition-colors">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded bg-primary-container/20 flex items-center justify-center text-primary">
                          <span className="material-symbols-outlined text-[20px]">api</span>
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-on-surface">App #{dep.application_id}</p>
                          <p className="text-[10px] text-outline font-mono">{dep.deployment_number}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <p className="text-sm font-mono text-on-surface-variant">{dep.deployment_number}</p>
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={dep.status} />
                    </td>
                    <td className="px-6 py-4">
                      <span className="text-sm text-on-surface-variant font-mono">
                        {dep.duration_seconds ? `${dep.duration_seconds}s` : '—'}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <button className="p-2 hover:bg-surface-variant rounded-full text-outline transition-all">
                        <span className="material-symbols-outlined">more_vert</span>
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
