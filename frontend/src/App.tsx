import React from 'react';
import { Settings as SettingsIcon } from 'lucide-react';
import ConfigModal from './components/ConfigModal';
import SemanticMapDisplay from './components/SemanticMapDisplay';
import ExportAccordion from './components/ExportAccordion';

function App() {
  const [isSettingsOpen, setIsSettingsOpen] = React.useState(false);
  const [isActive, setIsActive] = React.useState(false);
  const [runtime, setRuntime] = React.useState(0);
  const [skipError, setSkipError] = React.useState<string | null>(null);
  const [currentConfig, setCurrentConfig] = React.useState<any>(null);
  const [dashboardStatuses, setDashboardStatuses] = React.useState<Record<string, any>>({});
  const [isPolling, setIsPolling] = React.useState(false);
  const [pipelineStatus, setPipelineStatus] = React.useState<'idle' | 'running' | 'error'>('idle');
  const [pipelineError, setPipelineError] = React.useState<string | null>(null);
  const [lastSnapshot, setLastSnapshot] = React.useState<any>(null);
  const [actualSnapshotsTaken, setActualSnapshotsTaken] = React.useState(0);

  React.useEffect(() => {
    fetch('http://localhost:8000/api/config')
      .then(r => r.json())
      .then(data => setCurrentConfig(data))
      .catch(console.error);
  }, [isSettingsOpen]); // Refetch when settings close

  const handleIntervalChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    if (!currentConfig) return;
    const newInterval = parseFloat(e.target.value);
    const updated = { ...currentConfig, interval_seconds: newInterval };
    setCurrentConfig(updated);

    fetch('http://localhost:8000/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(updated)
    }).catch(console.error);
  };

  const pollMapData = async () => {
    if (isPolling) return;
    setIsPolling(true);
    try {
      const res = await fetch('http://localhost:8000/api/test-config');
      const data = await res.json();
      if (data.status === 'success') {
        setDashboardStatuses(data.results);
        setSkipError(null);
      } else {
        setSkipError(data.message || 'Data fetch failed');
      }
    } catch (err: any) {
      setSkipError(err.message || 'Connection Refused');
    } finally {
      setIsPolling(false);
    }
  };

  React.useEffect(() => {
    let timer: number | undefined;
    let pollTimer: number | undefined;
    let ws: WebSocket | null = null;

    const cleanup = () => {
      if (timer) clearInterval(timer);
      if (pollTimer) clearInterval(pollTimer);
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
    };

    if (isActive) {
      setPipelineStatus('running');
      setPipelineError(null);
      setActualSnapshotsTaken(0); // Reset counter when starting

      fetch('http://localhost:8000/api/pipeline/start', { method: 'POST' })
        .then(() => {
          console.log('Pipeline started successfully');
        })
        .catch(err => {
          console.error('Failed to start pipeline:', err);
          setPipelineStatus('error');
          setPipelineError('Failed to start pipeline');
        });

      // Perform initial poll immediately
      pollMapData();

      // Setup 1-second system clock timer
      timer = window.setInterval(() => {
        setRuntime(prev => prev + 1);
      }, 1000);

      // Setup WebSocket for real-time updates
      ws = new WebSocket('ws://localhost:8000/ws/grid');

      ws.onopen = () => {
        console.log('WebSocket connected for real-time pipeline updates');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('📡 WebSocket received pipeline update:', {
            status: data.status,
            tiles: data.tiles?.length || 0,
            timestamp: data.timestamp,
            failure_rate: data.failure_rate_percent,
            error: data.error
          });

          setLastSnapshot(data);

          // Track actual snapshots saved (not skipped)
          if (data.status === 'ACTIVE') {
            setActualSnapshotsTaken(prev => {
              const newCount = prev + 1;
              console.log(`📸 Snapshot count updated: ${prev} → ${newCount}`);
              return newCount;
            });
          }

          if (data.status === 'SKIPPED') {
            setPipelineStatus('error');
            setPipelineError(data.error || 'Pipeline paused due to data quality check');
            setSkipError(data.error || 'Pipeline paused due to data quality check');
            // Don't update dashboard with skipped data - keep showing last successful data
            console.log('Pipeline skipped due to quality threshold - keeping previous successful data');

          } else if (data.status === 'ACTIVE') {
            setPipelineStatus('running');
            setPipelineError(null);
            setSkipError(null);

            // Update dashboard with real pipeline data
            // The pipeline sends tiles data, so we need to format it like the test results
            if (data.tiles && Array.isArray(data.tiles)) {
              // Group tiles by API source for the dashboard
              const apiStatuses: Record<string, any> = {};

              data.tiles.forEach((tile: any) => {
                // Extract API source from tile label (format: "binance_BTCUSDT_0: ...")
                const labelParts = tile.label.split(':')[0].split('_');
                if (labelParts.length >= 2) {
                  const source = labelParts[0].toUpperCase();

                  if (!apiStatuses[source]) {
                    apiStatuses[source] = {
                      status: 'success',
                      message: `Pipeline active (${data.tiles.length} tiles)`,
                      metrics: []
                    };
                  }

                  apiStatuses[source].metrics.push(tile);
                }
              });

              setDashboardStatuses(apiStatuses);
              console.log('Updated dashboard with', Object.keys(apiStatuses).length, 'API sources from live pipeline');
            }
          } else if (data.status === 'ERROR') {
            setPipelineStatus('error');
            setPipelineError(data.error || 'Pipeline encountered an error');
            console.log('Pipeline error - not updating dashboard');
          }

          // Show detailed status in terminal
          if (data.failure_rate_percent !== undefined) {
            console.log(`Pipeline Status: ${data.status} | Tiles: ${data.successful_tiles}/${data.total_tiles} | Failure Rate: ${data.failure_rate_percent.toFixed(1)}%`);
          }

        } catch (err) {
          console.error('WebSocket message parse error:', err);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setPipelineStatus('error');
        setPipelineError('WebSocket connection failed');
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
      };

      // Keep polling as backup (less frequent)
      const intervalMs = Math.max((currentConfig?.interval_seconds || 10) * 1000, 30000); // At least 30s
      pollTimer = window.setInterval(() => {
        if (pipelineStatus === 'running') {
          pollMapData();
        }
      }, intervalMs);

    } else {
      setPipelineStatus('idle');
      setPipelineError(null);
      fetch('http://localhost:8000/api/pipeline/stop', { method: 'POST' }).catch(console.error);
      // Don't reset snapshot counter here - keep the final count
    }

    return cleanup;
  }, [isActive, currentConfig?.interval_seconds]);

  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600).toString().padStart(2, '0');
    const m = Math.floor((secs % 3600) / 60).toString().padStart(2, '0');
    const s = (secs % 60).toString().padStart(2, '0');
    return `${h}:${m}:${s}`;
  };

  return (
    <div className="min-h-screen flex flex-col bg-argus-dark text-gray-300 font-mono relative overflow-hidden">
      {isSettingsOpen && <ConfigModal onClose={() => setIsSettingsOpen(false)} />}

      {/* SKIPPED Banner overlay */}
      {skipError && (
        <div className="absolute top-0 left-0 right-0 bg-argus-alert text-black font-bold text-center py-2 z-40 animate-pulse border-b-2 border-red-900 shadow-[0_0_20px_rgba(255,0,0,0.5)] flex items-center justify-center gap-4">
          <span className="bg-black text-argus-alert px-2 py-1 rounded text-xs">VITAL DATA OFFLINE</span>
          {skipError.toUpperCase()}
        </div>
      )}

      {/* Top Bar */}
      <header className={`flex justify-between items-center p-4 border-b ${skipError ? 'border-argus-alert shadow-[0_0_10px_rgba(255,0,0,0.2)]' : 'border-argus-neon shadow-[0_0_10px_rgba(0,255,65,0.2)]'} bg-argus-panel transition-colors duration-300`}>
        <div className="text-xl font-bold text-argus-neon">A.R.G.U.S — Argus Panoptes is Watching</div>
        <div className="flex items-center gap-6">
          <div className="text-sm">Local Time: {new Date().toLocaleTimeString()}</div>
          <button
            onClick={() => setIsSettingsOpen(true)}
            className="text-gray-400 hover:text-argus-neon transition-colors p-2 rounded-full hover:bg-argus-neon/10"
            title="Settings"
          >
            <SettingsIcon size={20} />
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden p-6 gap-6">
        {/* Main Grid Area */}
        <main className="flex-1 flex flex-col h-full overflow-hidden">
          <div className={`flex-1 flex p-4 bg-argus-panel border ${skipError ? 'border-argus-alert/50' : 'border-gray-800'} rounded transition-colors duration-300 overflow-hidden`}>
            <SemanticMapDisplay testStatuses={dashboardStatuses} layout="horizontal" />
          </div>
          <ExportAccordion />
        </main>

        {/* Sidebar */}
        <aside className="w-80 border border-argus-neon/30 bg-argus-panel p-6 flex flex-col rounded shadow-[0_0_15px_rgba(0,0,0,0.5)]">
          {/* Pipeline Status Indicator */}
          <div className="mb-4 p-3 bg-black/50 border border-gray-700 rounded">
            <div className="flex items-center gap-2 mb-2">
              <span className={`w-3 h-3 rounded-full ${
                pipelineStatus === 'running' ? 'bg-argus-neon animate-pulse' :
                pipelineStatus === 'error' ? 'bg-argus-alert animate-pulse' :
                'bg-gray-600'
              }`}></span>
              <span className="text-sm font-bold uppercase">
                {pipelineStatus === 'running' ? 'COLLECTION ACTIVE' :
                 pipelineStatus === 'error' ? 'COLLECTION ERROR' :
                 'COLLECTION IDLE'}
              </span>
            </div>
            {pipelineError && (
              <div className="text-xs text-argus-alert bg-argus-alert/10 p-2 rounded border border-argus-alert/20">
                {pipelineError}
                {skipError && (
                  <div className="mt-1 text-xs text-gray-400">
                    💡 Grid shows last successful collection data
                  </div>
                )}
              </div>
            )}
            {lastSnapshot && (
              <div className="text-xs text-gray-400 mt-2 space-y-1">
                <div>Last: {new Date(lastSnapshot.timestamp).toLocaleTimeString()}</div>
                <div>Tiles: {lastSnapshot.successful_tiles || 0}/{lastSnapshot.total_tiles || 0}</div>
                {lastSnapshot.failure_rate_percent !== undefined && (
                  <div>Failure Rate: {lastSnapshot.failure_rate_percent.toFixed(1)}%</div>
                )}
              </div>
            )}
          </div>

          <button
            onClick={() => setIsActive(true)}
            disabled={isActive}
            className={`font-bold py-4 mb-4 rounded transition-all text-lg
              ${isActive ? 'bg-gray-800 text-gray-500' : 'bg-argus-neon text-black hover:glow-neon shadow-lg'}`}
          >
            START COLLECTION
          </button>

          <button
            onClick={() => {
              setIsActive(false);
              setSkipError(null);
              setPipelineError(null);
              setLastSnapshot(null);
            }}
            disabled={!isActive}
            className={`font-bold py-4 mb-8 rounded transition-all text-lg
              ${!isActive ? 'bg-gray-800 text-gray-500' : 'bg-argus-alert text-white hover:glow-alert shadow-lg'}`}
          >
            STOP
          </button>

          <div className="mb-8">
            <h3 className="text-argus-neon text-lg mb-4 border-b border-argus-neon/30 pb-2">Options</h3>
            <div className="flex justify-between items-center py-2">
              <span className="text-gray-400">Interval</span>
              <select
                className="bg-argus-dark border border-gray-600 rounded px-2 py-1 outline-none text-white w-24"
                value={currentConfig?.interval_seconds || 10}
                onChange={handleIntervalChange}
              >
                <option value={10}>10.0s</option>
                <option value={15}>15.0s</option>
                <option value={20}>20.0s</option>
                <option value={25}>25.0s</option>
                <option value={30}>30.0s</option>
                <option value={60}>1.0m</option>
                <option value={300}>5.0m</option>
                <option value={900}>15.0m</option>
              </select>
              {isActive && (
                <div className="text-xs text-gray-500 mt-1">
                  Active: every {formatTime(currentConfig?.interval_seconds || 10)}
                </div>
              )}
            </div>
            <div className="flex justify-between items-center py-2">
              <span className="text-gray-400">Current Runtime</span>
              <span className="font-bold text-white tracking-widest">{formatTime(runtime)}</span>
            </div>
            {isActive && currentConfig?.interval_seconds && (
              <div className="flex justify-between items-center py-2">
                <span className="text-gray-400">Next Collection</span>
                <span className="font-bold text-argus-neon tracking-widest">
                  {(() => {
                    const interval = currentConfig.interval_seconds;
                    const nextIn = interval - (runtime % interval);
                    return formatTime(nextIn);
                  })()}
                </span>
              </div>
            )}
          </div>

          <div className="mb-6 flex-1">
            <h3 className="text-argus-neon text-lg mb-4 border-b border-argus-neon/30 pb-2">Storage Stats</h3>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">Snapshots Taken</span>
              <span className="text-white font-bold">{actualSnapshotsTaken}</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">Est. Data Size</span>
              <span className="text-white font-bold">{(actualSnapshotsTaken * 0.05).toFixed(2)} MB</span>
            </div>
            <div className="mt-4 pt-4 border-t border-gray-800">
              <span className="text-xs text-gray-500 break-all">
                HDF5: argus_{new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14)}_[Local].hdf5
              </span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

export default App;
