import React from 'react';
import { Settings as SettingsIcon } from 'lucide-react';
import ConfigModal from './components/ConfigModal';
import LiveGrid from './components/LiveGrid';
import ExportAccordion from './components/ExportAccordion';

function App() {
  const [isSettingsOpen, setIsSettingsOpen] = React.useState(false);
  const [isActive, setIsActive] = React.useState(false);
  const [runtime, setRuntime] = React.useState(0);

  React.useEffect(() => {
    let timer: number;
    if (isActive) {
      timer = window.setInterval(() => {
        setRuntime(prev => prev + 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [isActive]);

  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600).toString().padStart(2, '0');
    const m = Math.floor((secs % 3600) / 60).toString().padStart(2, '0');
    const s = (secs % 60).toString().padStart(2, '0');
    return `${h}:${m}:${s}`;
  };

  return (
    <div className="min-h-screen flex flex-col bg-argus-dark text-gray-300 font-mono">
      {isSettingsOpen && <ConfigModal onClose={() => setIsSettingsOpen(false)} />}

      {/* Top Bar */}
      <header className="flex justify-between items-center p-4 border-b border-argus-neon shadow-[0_0_10px_rgba(0,255,65,0.2)] bg-argus-panel">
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
        <main className="flex-1 flex flex-col max-w-5xl mx-auto">
          <div className="flex-1 flex items-center justify-center p-4 bg-argus-panel border border-gray-800 rounded">
            <LiveGrid isActive={isActive} />
          </div>
          <ExportAccordion />
        </main>

        {/* Sidebar */}
        <aside className="w-80 border border-argus-neon/30 bg-argus-panel p-6 flex flex-col rounded shadow-[0_0_15px_rgba(0,0,0,0.5)]">
          <button
            onClick={() => setIsActive(true)}
            disabled={isActive}
            className={`font-bold py-4 mb-4 rounded transition-all text-lg
              ${isActive ? 'bg-gray-800 text-gray-500' : 'bg-argus-neon text-black hover:glow-neon shadow-lg'}`}
          >
            START COLLECTION
          </button>

          <button
            onClick={() => setIsActive(false)}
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
              <select className="bg-argus-dark border border-gray-600 rounded px-2 py-1 outline-none text-white w-24">
                <option>1.0s</option>
                <option>5.0s</option>
                <option>10.0s</option>
                <option>60.0s</option>
              </select>
            </div>
            <div className="flex justify-between items-center py-2">
              <span className="text-gray-400">Current Runtime</span>
              <span className="font-bold text-white tracking-widest">{formatTime(runtime)}</span>
            </div>
          </div>

          <div className="mb-6 flex-1">
            <h3 className="text-argus-neon text-lg mb-4 border-b border-argus-neon/30 pb-2">Storage Stats</h3>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">Snapshots Taken</span>
              <span className="text-white font-bold">{isActive ? runtime : 0}</span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-gray-400">Est. Data Size</span>
              <span className="text-white font-bold">{(runtime * 0.05).toFixed(2)} MB</span>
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
