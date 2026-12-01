import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import api from '../utils/api';
import toast from 'react-hot-toast';

export default function NewDeploymentPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const appIdParam = searchParams.get('app_id');

  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(true);

  // Data loaded from backend
  const [apps, setApps] = useState([]);
  const [servers, setServers] = useState([]);
  const [cloudAccounts, setCloudAccounts] = useState([]);

  // Selections
  const [selectedApp, setSelectedApp] = useState(null);
  const [strategy, setStrategy] = useState('auto'); // auto, existing, dedicated
  
  // Existing server selection
  const [selectedServer, setSelectedServer] = useState(null);

  // Dedicated server configuration
  const [dedicatedConfig, setDedicatedConfig] = useState({
    cloud_account_id: '',
    region: 'us-east-1',
    instance_type: 't3.micro',
    storage_size: 20,
    auto_scaling: false
  });

  useEffect(() => {
    async function load() {
      try {
        const [a, s, c] = await Promise.allSettled([
          api.get('/applications?limit=100'),
          api.get('/deployment-servers'),
          api.get('/cloud-accounts'),
        ]);
        
        let loadedApps = [];
        if (a.status === 'fulfilled') {
          loadedApps = a.value.data?.applications || [];
          setApps(loadedApps);
        }
        if (s.status === 'fulfilled') setServers(s.value.data || []);
        if (c.status === 'fulfilled') {
          const accounts = c.value.data || [];
          setCloudAccounts(accounts);
          if (accounts.length > 0) {
            setDedicatedConfig(prev => ({ ...prev, cloud_account_id: accounts[0].id }));
          }
        }

        if (appIdParam && loadedApps.length > 0) {
          const matched = loadedApps.find(app => app.id === Number(appIdParam));
          if (matched) {
            setSelectedApp(matched);
          }
        }
      } catch (err) {
        toast.error('Failed to load metadata');
      }
      setLoading(false);
    }
    load();
  }, [appIdParam]);

  const calculateCost = () => {
    let base = 0;
    if (dedicatedConfig.instance_type === 't3.micro') base = 8.50;
    else if (dedicatedConfig.instance_type === 't3.small') base = 17.00;
    else if (dedicatedConfig.instance_type === 't3.medium') base = 34.00;
    
    // Add storage cost: $0.10 per GB
    const storageCost = dedicatedConfig.storage_size * 0.10;
    return (base + storageCost).toFixed(2);
  };

  const handleNextStep = () => {
    if (step === 1) {
      if (!selectedApp) {
        toast.error('Please select an application');
        return;
      }
      setStep(2);
    } else if (step === 2) {
      if (strategy === 'existing' && !selectedServer) {
        toast.error('Please select an existing deployment server');
        return;
      }
      if (strategy === 'dedicated' && !dedicatedConfig.cloud_account_id) {
        toast.error('Please select a cloud account');
        return;
      }
      setStep(3);
    }
  };

  const handleDeploy = async () => {
    try {
      const payload = {
        application_id: selectedApp.id,
        deployment_mode: strategy,
        environment: 'production',
        trigger_type: 'manual'
      };

      if (strategy === 'existing') {
        payload.existing_server_id = selectedServer.id;
      } else if (strategy === 'dedicated') {
        payload.cloud_account_id = Number(dedicatedConfig.cloud_account_id);
        payload.region = dedicatedConfig.region;
        payload.instance_type = dedicatedConfig.instance_type;
        payload.storage_size = Number(dedicatedConfig.storage_size);
      }

      const res = await api.post('/deployments', payload);
      toast.success('Deployment workflow initiated!');
      navigate(`/deployments/${res.data.deployment_id}/live`);
    } catch (err) {
      if (err.data?.errors) {
        const fieldErrors = Object.entries(err.data.errors)
          .map(([field, msg]) => `${field}: ${msg}`)
          .join('\n');
        toast.error(fieldErrors);
      } else {
        toast.error(err.data?.message || err.message || 'Deployment initiation failed');
      }
    }
  };

  return (
    <div className="space-y-stack-md max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 hover:bg-surface-variant rounded-full transition-all">
          <span className="material-symbols-outlined text-outline">arrow_back</span>
        </button>
        <div>
          <h2 className="font-section-header text-section-header text-on-surface">New Deployment</h2>
          <p className="text-on-surface-variant text-sm mt-1">Configure and launch a new orchestrated deployment flow.</p>
        </div>
      </div>

      {/* Step Tracker */}
      <div className="glass-card rounded-xl p-6">
        <div className="flex items-center justify-between">
          {[
            { label: 'Select App', val: 1 },
            { label: 'Deployment Strategy', val: 2 },
            { label: 'Review & Launch', val: 3 }
          ].map((s) => (
            <div key={s.val} className="flex items-center gap-2 flex-1">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${
                step > s.val ? 'bg-accent-cyan text-background' : step === s.val ? 'bg-primary text-on-primary' : 'bg-surface-container-low text-outline border border-border-glass'
              }`}>
                {step > s.val ? <span className="material-symbols-outlined text-[16px]">check</span> : s.val}
              </div>
              <span className={`text-xs font-semibold hidden sm:inline ${step === s.val ? 'text-on-surface' : 'text-outline'}`}>{s.label}</span>
              {s.val < 3 && <div className={`flex-1 h-0.5 mx-4 ${step > s.val ? 'bg-accent-cyan' : 'bg-border-glass'}`} />}
            </div>
          ))}
        </div>
      </div>

      {/* STEP 1: SELECT APP */}
      {step === 1 && (
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-on-surface">Choose Application</h3>
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[1, 2].map(i => <div key={i} className="skeleton h-24 rounded-xl" />)}
            </div>
          ) : apps.length === 0 ? (
            <div className="glass-card p-12 text-center">
              <p className="text-outline">No applications found. Connect an application first.</p>
              <button onClick={() => navigate('/applications')} className="mt-4 glow-button-primary px-6 py-2.5 rounded-lg text-on-primary-container">Go to Applications</button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {apps.map(app => (
                <button
                  key={app.id}
                  onClick={() => setSelectedApp(app)}
                  className={`glass-card rounded-xl p-5 text-left transition-all relative overflow-hidden group ${selectedApp?.id === app.id ? 'border-primary bg-primary-glow' : 'hover:bg-surface-elevated'}`}
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-lg bg-primary-container/20 flex items-center justify-center text-primary">
                      <span className="material-symbols-outlined text-[24px]">web</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-semibold text-on-surface truncate">{app.name}</h4>
                      <p className="text-xs text-outline font-mono truncate">{app.framework || 'auto-detect'}</p>
                    </div>
                  </div>
                  {selectedApp?.id === app.id && (
                    <div className="absolute top-2 right-2 text-primary">
                      <span className="material-symbols-outlined text-sm">check_circle</span>
                    </div>
                  )}
                </button>
              ))}
            </div>
          )}

          <div className="flex justify-end pt-4">
            <button
              onClick={handleNextStep}
              disabled={!selectedApp}
              className="glow-button-primary px-8 py-3 rounded-lg text-on-primary-container font-semibold disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Continue to Strategy
            </button>
          </div>
        </div>
      )}

      {/* STEP 2: STRATEGY & CONFIGURATION */}
      {step === 2 && (
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-on-surface">Choose Deployment Strategy</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter">
            {/* Auto Placement */}
            <button
              onClick={() => setStrategy('auto')}
              className={`glass-card rounded-xl p-6 text-left flex flex-col justify-between h-48 relative overflow-hidden transition-all ${
                strategy === 'auto' ? 'border-primary bg-primary-glow/10 shadow-[0_0_20px_rgba(202,190,255,0.15)]' : 'hover:bg-surface-elevated'
              }`}
            >
              <div className="absolute top-3 right-3 bg-accent-cyan/10 text-accent-cyan text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider">Recommended</div>
              <div>
                <span className="material-symbols-outlined text-primary text-[32px] mb-4">settings_suggest</span>
                <h4 className="text-sm font-bold text-on-surface mb-1">Auto Placement</h4>
                <p className="text-xs text-on-surface-variant leading-relaxed">DeployHub automatically chooses an existing server or provisions a new one based on system workload.</p>
              </div>
            </button>

            {/* Existing Server */}
            <button
              onClick={() => setStrategy('existing')}
              className={`glass-card rounded-xl p-6 text-left flex flex-col justify-between h-48 transition-all ${
                strategy === 'existing' ? 'border-primary bg-primary-glow/10 shadow-[0_0_20px_rgba(202,190,255,0.15)]' : 'hover:bg-surface-elevated'
              }`}
            >
              <div>
                <span className="material-symbols-outlined text-accent-cyan text-[32px] mb-4">dns</span>
                <h4 className="text-sm font-bold text-on-surface mb-1">Deploy to Existing</h4>
                <p className="text-xs text-on-surface-variant leading-relaxed">Manually pick an active server instance from your existing infrastructure catalog.</p>
              </div>
            </button>

            {/* Dedicated Server */}
            <button
              onClick={() => setStrategy('dedicated')}
              className={`glass-card rounded-xl p-6 text-left flex flex-col justify-between h-48 transition-all ${
                strategy === 'dedicated' ? 'border-primary bg-primary-glow/10 shadow-[0_0_20px_rgba(202,190,255,0.15)]' : 'hover:bg-surface-elevated'
              }`}
            >
              <div>
                <span className="material-symbols-outlined text-accent-purple text-[32px] mb-4">add_to_queue</span>
                <h4 className="text-sm font-bold text-on-surface mb-1">Dedicated Instance</h4>
                <p className="text-xs text-on-surface-variant leading-relaxed">Automatically provision a clean virtual EC2 server dedicated exclusively to this project.</p>
              </div>
            </button>
          </div>

          {/* Strategy Details forms */}
          {strategy === 'existing' && (
            <div className="space-y-4">
              <h4 className="text-sm font-semibold text-on-surface">Select Deployment Server</h4>
              {servers.length === 0 ? (
                <p className="text-outline text-xs">No active deployment servers found. Try choosing Auto or Dedicated instead.</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {servers.map(srv => (
                    <button
                      key={srv.id}
                      onClick={() => setSelectedServer(srv)}
                      className={`glass-card rounded-xl p-5 text-left transition-all relative overflow-hidden ${
                        selectedServer?.id === srv.id ? 'border-accent-cyan bg-accent-cyan/5 shadow-[0_0_15px_rgba(0,240,255,0.1)]' : 'hover:bg-surface-elevated'
                      }`}
                    >
                      <div className="flex justify-between items-start mb-3">
                        <div className="flex items-center gap-3">
                          <span className="material-symbols-outlined text-accent-cyan">dns</span>
                          <div>
                            <h5 className="text-xs font-bold text-on-surface">{srv.name}</h5>
                            <p className="text-[10px] text-outline font-mono">{srv.public_ip || 'No IP'}</p>
                          </div>
                        </div>
                        <span className="text-[10px] text-accent-cyan font-mono uppercase bg-accent-cyan/10 px-2 py-0.5 rounded">{srv.region}</span>
                      </div>
                      
                      {/* Metric Estimates */}
                      <div className="grid grid-cols-3 gap-2 mt-2 pt-2 border-t border-border-glass text-[10px] text-outline font-mono">
                        <div>
                          <p>CPU</p>
                          <p className="text-on-surface font-semibold">12%</p>
                        </div>
                        <div>
                          <p>RAM</p>
                          <p className="text-on-surface font-semibold">45%</p>
                        </div>
                        <div>
                          <p>Disk</p>
                          <p className="text-on-surface font-semibold">28%</p>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {strategy === 'dedicated' && (
            <div className="glass-card rounded-xl p-6 space-y-4">
              <h4 className="text-sm font-semibold text-on-surface">Instance Configuration</h4>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Cloud Account */}
                <div className="space-y-1">
                  <label className="font-label-caps text-label-caps text-outline text-[10px]">Cloud Account</label>
                  <select
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-2.5 px-3 text-xs text-on-surface"
                    value={dedicatedConfig.cloud_account_id}
                    onChange={e => setDedicatedConfig({ ...dedicatedConfig, cloud_account_id: e.target.value })}
                  >
                    {cloudAccounts.length === 0 && <option value="">No Accounts Connected</option>}
                    {cloudAccounts.map(acc => (
                      <option key={acc.id} value={acc.id}>{acc.account_name} ({acc.provider})</option>
                    ))}
                  </select>
                </div>

                {/* Region */}
                <div className="space-y-1">
                  <label className="font-label-caps text-label-caps text-outline text-[10px]">Region</label>
                  <select
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-2.5 px-3 text-xs text-on-surface"
                    value={dedicatedConfig.region}
                    onChange={e => setDedicatedConfig({ ...dedicatedConfig, region: e.target.value })}
                  >
                    <option value="us-east-1">US East (N. Virginia)</option>
                    <option value="us-west-2">US West (Oregon)</option>
                    <option value="eu-central-1">EU (Frankfurt)</option>
                    <option value="ap-south-1">Asia Pacific (Mumbai)</option>
                  </select>
                </div>

                {/* Instance Type */}
                <div className="space-y-1">
                  <label className="font-label-caps text-label-caps text-outline text-[10px]">Instance Type</label>
                  <select
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-2.5 px-3 text-xs text-on-surface"
                    value={dedicatedConfig.instance_type}
                    onChange={e => setDedicatedConfig({ ...dedicatedConfig, instance_type: e.target.value })}
                  >
                    <option value="t3.micro">t3.micro (1 vCPU, 1 GiB RAM) - $8.50/mo</option>
                    <option value="t3.small">t3.small (2 vCPU, 2 GiB RAM) - $17.00/mo</option>
                    <option value="t3.medium">t3.medium (2 vCPU, 4 GiB RAM) - $34.00/mo</option>
                  </select>
                </div>

                {/* Storage Size */}
                <div className="space-y-1">
                  <label className="font-label-caps text-label-caps text-outline text-[10px]">Storage Size (GB)</label>
                  <input
                    type="number"
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-2 px-3 text-xs text-on-surface"
                    value={dedicatedConfig.storage_size}
                    min="8"
                    max="500"
                    onChange={e => setDedicatedConfig({ ...dedicatedConfig, storage_size: Number(e.target.value) })}
                  />
                </div>
              </div>

              {/* Auto Scaling Toggle */}
              <div className="flex items-center justify-between pt-2 border-t border-border-glass">
                <div>
                  <h5 className="text-xs font-semibold text-on-surface">Auto Scaling</h5>
                  <p className="text-[10px] text-outline">Scale instance size automatically during heavy load spikes.</p>
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    className="sr-only peer"
                    checked={dedicatedConfig.auto_scaling}
                    onChange={e => setDedicatedConfig({ ...dedicatedConfig, auto_scaling: e.target.checked })}
                  />
                  <div className="w-9 h-5 bg-surface-variant peer-checked:bg-accent-purple rounded-full after:content-[''] after:absolute after:top-0.5 after:left-[2px] peer-checked:after:translate-x-4 after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all" />
                </label>
              </div>

              {/* Cost Estimator */}
              <div className="p-4 bg-primary-glow/5 border border-primary/20 rounded-lg flex justify-between items-center mt-4">
                <span className="text-xs text-outline font-semibold">Estimated Monthly Cost</span>
                <span className="text-base font-bold text-primary font-mono">${calculateCost()} / month</span>
              </div>
            </div>
          )}

          <div className="flex justify-between pt-4">
            <button
              onClick={() => setStep(1)}
              className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold hover:bg-surface-variant transition-all"
            >
              Back
            </button>
            <button
              onClick={handleNextStep}
              className="glow-button-primary px-8 py-3 rounded-lg text-on-primary-container font-semibold"
            >
              Review & Plan
            </button>
          </div>
        </div>
      )}

      {/* STEP 3: REVIEW & DEPLOY */}
      {step === 3 && (
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-on-surface">Confirm Deployment Configuration</h3>
          
          <div className="glass-card rounded-xl p-6 space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-[10px] text-outline font-label-caps uppercase">Application</p>
                <p className="text-sm font-semibold text-on-surface">{selectedApp?.name}</p>
              </div>
              <div>
                <p className="text-[10px] text-outline font-label-caps uppercase">Repository</p>
                <p className="text-sm text-on-surface font-mono truncate">{selectedApp?.repository_url || '—'}</p>
              </div>
              <div>
                <p className="text-[10px] text-outline font-label-caps uppercase">Strategy</p>
                <p className="text-sm text-on-surface capitalize font-medium">{strategy}</p>
              </div>
              <div>
                <p className="text-[10px] text-outline font-label-caps uppercase">Estimated Monthly Cost</p>
                <p className="text-sm text-on-surface font-mono font-semibold">
                  {strategy === 'dedicated' ? `$${calculateCost()} / month` : '$0.00 (Shared Server)'}
                </p>
              </div>
              {strategy === 'existing' && (
                <div className="col-span-2">
                  <p className="text-[10px] text-outline font-label-caps uppercase">Target Server</p>
                  <p className="text-sm text-accent-cyan font-semibold">{selectedServer?.name} ({selectedServer?.public_ip})</p>
                </div>
              )}
              {strategy === 'dedicated' && (
                <>
                  <div>
                    <p className="text-[10px] text-outline font-label-caps uppercase">Instance Type</p>
                    <p className="text-sm text-on-surface font-mono">{dedicatedConfig.instance_type}</p>
                  </div>
                  <div>
                    <p className="text-[10px] text-outline font-label-caps uppercase">Region</p>
                    <p className="text-sm text-on-surface uppercase font-mono">{dedicatedConfig.region}</p>
                  </div>
                </>
              )}
            </div>

            <div className="p-4 bg-surface-container-low rounded-lg text-xs text-on-surface-variant flex items-center gap-3 border border-border-glass">
              <span className="material-symbols-outlined text-accent-cyan">info</span>
              <p>Deployment will begin instantly. Orchestration actions will be executed and streamed to you in real-time.</p>
            </div>
          </div>

          <div className="flex justify-between pt-4">
            <button
              onClick={() => setStep(2)}
              className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface text-sm font-semibold hover:bg-surface-variant transition-all"
            >
              Back
            </button>
            <button
              onClick={handleDeploy}
              className="glowing-button text-white px-10 py-3.5 rounded-lg font-semibold flex items-center gap-2"
            >
              <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
              Deploy Now
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
