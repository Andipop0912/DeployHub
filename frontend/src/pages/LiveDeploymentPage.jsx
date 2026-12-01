import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../utils/api';
import toast from 'react-hot-toast';

const STATUS_STEPS = [
  { key: 'PROVISIONING', label: 'Provisioning EC2 Server', icon: 'cloud_queue' },
  { key: 'INSTALLING_DEPENDENCIES', label: 'SSM Agent Handshake', icon: 'sync' },
  { key: 'INSTALLING_DOCKER', label: 'Installing Docker Engine', icon: 'settings' },
  { key: 'INSTALLING_AGENT', label: 'Registering DeployHub Agent', icon: 'support_agent' },
  { key: 'BUILDING', label: 'Cloning Git Repository', icon: 'git_branch' },
  { key: 'TESTING', label: 'Running Test Suites', icon: 'checklist' },
  { key: 'DOCKER_BUILD', label: 'Building Docker Image', icon: 'developer_board' },
  { key: 'DOCKER_PUSH', label: 'Pushing Image to Registry', icon: 'publish' },
  { key: 'DEPLOYING', label: 'Launching Docker Container', icon: 'view_in_ar' },
  { key: 'HEALTH_CHECK', label: 'Performing HTTP Health Check', icon: 'local_hospital' }
];

export default function LiveDeploymentPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  
  const [deployment, setDeployment] = useState(null);
  const [currentStep, setCurrentStep] = useState(0);
  const [status, setStatus] = useState('CREATED');
  
  // Left Panel Tab: 'overview' or 'stages'
  const [activeTab, setActiveTab] = useState('overview');
  
  // Stages & Detailed Pipeline Logs
  const [stages, setStages] = useState([]);
  const [selectedStageName, setSelectedStageName] = useState('Checkout Repository');
  const [pipelineLogs, setPipelineLogs] = useState('');
  
  // High-level event logs (for Overview console)
  const [eventLogs, setEventLogs] = useState([]);
  
  // Search & Filter within Console
  const [searchQuery, setSearchQuery] = useState('');
  const [logFilter, setLogFilter] = useState('all'); // all, errors, system
  
  const logTerminalRef = useRef(null);

  useEffect(() => {
    // 1. Fetch initial details
    api.get(`/deployments/${id}`)
      .then(res => {
        const dep = res.data;
        setDeployment(dep);
        setStatus(dep.status);
        setStages(dep.stages || []);
        setPipelineLogs(dep.pipeline_logs || '');
        if (dep.current_stage) {
          setSelectedStageName(dep.current_stage);
        }
        if (dep.events) {
          setEventLogs(dep.events.map(ev => `[${ev.created_at.split('T')[1].substring(0, 8)}] ${ev.message}`));
        }
      })
      .catch(() => {
        toast.error('Failed to load deployment details');
      });

    // 2. Connect to Server-Sent Events stream
    const sseUrl = `${window.location.origin}/deployments/${id}/events`;
    const es = new EventSource(sseUrl);

    es.onopen = () => {
      logger_log('Connected to real-time events pipeline...');
    };

    // Default message handler for high-level events
    es.onmessage = (e) => {
      try {
        const ev = JSON.parse(e.data);
        const logLine = `[${new Date(ev.created_at).toLocaleTimeString()}] ${ev.message}`;
        
        setEventLogs(prev => {
          if (prev.includes(logLine)) return prev;
          return [...prev, logLine];
        });

        setStatus(ev.status);
      } catch (err) {
        // Ignored
      }
    };

    // Log chunk listener for pipeline logs
    es.addEventListener('log', (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.chunk) {
          setPipelineLogs(prev => prev + data.chunk);
        }
      } catch (err) {}
    });

    // Update listener for stages status changes
    es.addEventListener('update', (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.status) {
          setStatus(data.status);
        }
        if (data.stages) {
          setStages(data.stages);
        }
        if (data.current_stage) {
          setSelectedStageName(data.current_stage);
        }
      } catch (err) {}
    });

    es.onerror = () => {
      es.close();
    };

    return () => {
      es.close();
    };
  }, [id]);

  // Sync current index step based on active status
  useEffect(() => {
    const stepIdx = STATUS_STEPS.findIndex(step => step.key === status);
    if (stepIdx !== -1) {
      setCurrentStep(stepIdx);
    } else if (status === 'COMPLETED') {
      setCurrentStep(STATUS_STEPS.length);
    }
  }, [status]);

  // Auto scroll logs
  useEffect(() => {
    if (logTerminalRef.current) {
      logTerminalRef.current.scrollTop = logTerminalRef.current.scrollHeight;
    }
  }, [eventLogs, pipelineLogs]);

  const logger_log = (msg) => {
    setEventLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ${msg}`]);
  };

  const getStepStatus = (index) => {
    if (status === 'FAILED') {
      if (index === currentStep) return 'failed';
      if (index < currentStep) return 'success';
      return 'pending';
    }
    if (index < currentStep) return 'success';
    if (index === currentStep) return 'active';
    return 'pending';
  };

  const getStageStatusIcon = (stageStatus) => {
    switch (stageStatus) {
      case 'COMPLETED':
        return <span className="material-symbols-outlined text-emerald-400 text-[18px]">check_circle</span>;
      case 'RUNNING':
        return <span className="material-symbols-outlined text-sky-400 text-[18px] animate-spin">sync</span>;
      case 'FAILED':
        return <span className="material-symbols-outlined text-rose-400 text-[18px]">cancel</span>;
      case 'CANCELLED':
        return <span className="material-symbols-outlined text-amber-400 text-[18px]">block</span>;
      default:
        return <span className="material-symbols-outlined text-outline text-[18px]">pending</span>;
    }
  };

  const handleCancel = async () => {
    try {
      await api.post(`/deployments/${id}/cancel`);
      toast.success('Deployment cancelled successfully');
      // Refresh details
      const res = await api.get(`/deployments/${id}`);
      setDeployment(res.data);
      setStatus(res.data.status);
    } catch (err) {
      toast.error('Failed to cancel deployment');
    }
  };

  const handleRedeploy = async () => {
    try {
      const res = await api.post(`/deployments/${id}/redeploy`);
      toast.success('Redeployment triggered successfully');
      navigate(`/deployments/${res.data.data.deployment_id}/live`);
    } catch (err) {
      toast.error(err.data?.message || 'Failed to trigger redeployment');
    }
  };


  const getFilteredLogs = () => {
    if (activeTab === 'overview') {
      let lines = [...eventLogs];
      if (logFilter === 'errors') {
        lines = lines.filter(l => l.toLowerCase().includes('fail') || l.toLowerCase().includes('error'));
      }
      if (searchQuery) {
        lines = lines.filter(l => l.toLowerCase().includes(searchQuery.toLowerCase()));
      }
      return lines.join('\n');
    } else {
      const selectedStage = stages.find(s => s.stage === selectedStageName);
      let logsText = selectedStage ? (selectedStage.logs || "") : pipelineLogs;
      let lines = logsText.split('\n');

      if (logFilter === 'errors') {
        lines = lines.filter(l => l.toLowerCase().includes('fail') || l.toLowerCase().includes('error') || l.toLowerCase().includes('crash'));
      } else if (logFilter === 'system') {
        lines = lines.filter(l => l.startsWith('---') || l.includes('Connected') || l.includes('initialized'));
      }

      if (searchQuery) {
        lines = lines.filter(l => l.toLowerCase().includes(searchQuery.toLowerCase()));
      }

      return lines.join('\n');
    }
  };

  const isTerminal = ['COMPLETED', 'SUCCESS', 'FAILED', 'CANCELLED', 'ROLLED_BACK'].includes(status);

  return (
    <div className="space-y-stack-md max-w-6xl mx-auto px-4 py-8">
      {/* Back Button */}
      <button 
        onClick={() => navigate('/deployments')} 
        className="text-outline hover:text-on-surface flex items-center gap-1.5 transition-all text-sm font-semibold mb-4"
      >
        <span className="material-symbols-outlined text-[18px]">arrow_back</span>
        Back to Deployment Center
      </button>

      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="font-section-header text-section-header text-on-surface">
              Deployment {deployment?.deployment_number || `#${id}`}
            </h2>
            <span className={`px-3 py-1 rounded-full text-xs font-bold font-mono uppercase ${
              status === 'COMPLETED' || status === 'SUCCESS' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/25' :
              status === 'FAILED' ? 'bg-rose-500/10 text-rose-400 border border-rose-500/25' :
              'bg-sky-500/10 text-sky-400 border border-sky-500/25 animate-pulse'
            }`}>
              {status}
            </span>
          </div>
          <p className="text-on-surface-variant text-sm mt-1">
            Application: <span className="text-on-surface font-semibold">{deployment?.application_name || '—'}</span>
            {deployment?.branch && <span className="ml-4">Branch: <span className="font-mono text-xs">{deployment.branch}</span></span>}
          </p>
        </div>

        <div className="flex gap-2 w-full sm:w-auto">
          {!isTerminal && (
            <button
              onClick={handleCancel}
              className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 px-4 py-2 rounded-lg text-sm font-semibold flex-grow sm:flex-grow-0 text-center"
            >
              Cancel Execution
            </button>
          )}
          {isTerminal && deployment && (
            <button
              onClick={handleRedeploy}
              className="glow-button-primary px-4 py-2 rounded-lg text-sm font-semibold flex-grow sm:flex-grow-0 text-center"
            >
              Redeploy
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-gutter">
        {/* Left Side Panel: Timeline / Pipeline stages tabs */}
        <div className="lg:col-span-1 flex flex-col gap-4">
          <div className="glass-card rounded-2xl overflow-hidden flex flex-col h-[520px]">
            {/* Tabs Header */}
            <div className="flex border-b border-border-glass bg-surface-elevated/20">
              <button
                onClick={() => setActiveTab('overview')}
                className={`flex-1 py-3 text-xs font-bold uppercase tracking-wider text-center border-r border-border-glass transition-all ${
                  activeTab === 'overview' ? 'bg-primary-glow text-primary font-semibold border-b-2 border-b-primary' : 'text-outline hover:text-on-surface'
                }`}
              >
                Overview Steps
              </button>
              <button
                onClick={() => setActiveTab('stages')}
                className={`flex-1 py-3 text-xs font-bold uppercase tracking-wider text-center transition-all ${
                  activeTab === 'stages' ? 'bg-primary-glow text-primary font-semibold border-b-2 border-b-primary' : 'text-outline hover:text-on-surface'
                }`}
              >
                Pipeline Stages
              </button>
            </div>

            {/* Content list */}
            <div className="flex-grow p-5 overflow-y-auto">
              {activeTab === 'overview' ? (
                <div className="relative border-l border-border-glass pl-6 space-y-6 ml-3">
                  {STATUS_STEPS.map((step, idx) => {
                    const stepStatus = getStepStatus(idx);
                    return (
                      <div key={step.key} className="relative flex items-start gap-4">
                        <div className={`absolute -left-[35px] w-6 h-6 rounded-full flex items-center justify-center border text-[14px] ${
                          stepStatus === 'success' ? 'bg-emerald-500/20 border-emerald-500/40 text-emerald-400' :
                          stepStatus === 'active' ? 'bg-primary border-primary text-on-primary animate-pulse' :
                          stepStatus === 'failed' ? 'bg-rose-500/20 border-rose-500/40 text-rose-400' :
                          'bg-surface-container-low border-border-glass text-outline'
                        }`}>
                          {stepStatus === 'success' ? (
                            <span className="material-symbols-outlined text-[14px] font-bold">check</span>
                          ) : stepStatus === 'failed' ? (
                            <span className="material-symbols-outlined text-[14px] font-bold">close</span>
                          ) : (
                            <span className="material-symbols-outlined text-[14px]">{step.icon}</span>
                          )}
                        </div>
                        <div>
                          <p className={`text-xs font-semibold ${stepStatus === 'active' ? 'text-on-surface' : stepStatus === 'success' ? 'text-on-surface-variant' : 'text-outline'}`}>
                            {step.label}
                          </p>
                          {stepStatus === 'active' && (
                            <p className="text-[10px] text-primary font-mono mt-0.5 animate-pulse">Running step...</p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="space-y-1">
                  {stages.length === 0 ? (
                    <div className="text-center text-outline text-xs py-10">No stages created for this run yet.</div>
                  ) : (
                    stages.map((stage) => {
                      const isSelected = stage.stage === selectedStageName;
                      return (
                        <button
                          key={stage.id}
                          onClick={() => setSelectedStageName(stage.stage)}
                          className={`w-full text-left p-3 rounded-lg flex items-center justify-between transition-all ${
                            isSelected
                              ? 'bg-primary-glow border border-primary/20 text-primary font-semibold'
                              : 'hover:bg-surface-elevated text-on-surface-variant hover:text-on-surface'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            {getStageStatusIcon(stage.status)}
                            <span className="text-xs truncate">{stage.stage}</span>
                          </div>
                          {stage.duration !== null && stage.duration !== undefined && (
                            <span className="text-[10px] text-outline">{stage.duration}s</span>
                          )}
                        </button>
                      );
                    })
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Side Panel: Log Console Terminal */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="glass-card rounded-2xl p-6 flex-grow flex flex-col h-[520px] bg-[#0b0c10] border border-border-glass/65 shadow-inner-terminal">
            {/* Toolbar */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center pb-4 border-b border-border-glass gap-3">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                <span className="text-xs text-outline font-mono ml-2">
                  {activeTab === 'overview' ? 'deployhub-event.log' : `stage-${selectedStageName.toLowerCase().replace(/\s+/g, '-')}.log`}
                </span>
              </div>
              
              <div className="flex items-center gap-2 w-full sm:w-auto">
                <div className="relative flex-grow sm:flex-grow-0">
                  <span className="material-symbols-outlined absolute left-2 top-1.5 text-outline text-[16px]">search</span>
                  <input
                    type="text"
                    placeholder="Search logs..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="bg-surface-elevated text-on-surface pl-7 pr-2.5 py-1 w-full sm:w-40 rounded border border-border-glass text-xs focus:outline-none"
                  />
                </div>
                
                <select
                  value={logFilter}
                  onChange={(e) => setLogFilter(e.target.value)}
                  className="bg-surface-elevated text-on-surface px-2 py-1 rounded border border-border-glass text-xs focus:outline-none"
                >
                  <option value="all">All Logs</option>
                  <option value="errors">Errors Only</option>
                  {activeTab === 'stages' && <option value="system">Flags Only</option>}
                </select>
              </div>
            </div>
            
            {/* Logs Console Area */}
            <div
              ref={logTerminalRef}
              className="flex-grow p-4 mt-4 font-mono text-xs leading-relaxed text-slate-300 overflow-y-auto space-y-1.5 scrollbar-thin scrollbar-thumb-border-glass"
            >
              {getFilteredLogs() ? (
                <pre className="whitespace-pre-wrap">{getFilteredLogs()}</pre>
              ) : (
                <div className="text-outline text-center py-20 italic">No logs captured for this view yet.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
