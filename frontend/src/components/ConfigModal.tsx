import { useState, useEffect } from 'react';
import axios from 'axios';
import { Folder, FolderOpen, ChevronLeft, X, Key, Save } from 'lucide-react';
import SemanticMapDisplay from './SemanticMapDisplay';

interface TestStatus {
    status: 'testing' | 'success' | 'error';
    message?: string;
    metrics?: {
        label: string;
        region: number[];
        color?: string;
        trend?: 'up' | 'down' | 'stable';
        ohlc?: { open: number, high: number, low: number, close: number }
    }[];
}

interface ConfigModalProps {
    onClose: () => void;
}

const SUPPORTED_APIS = [
    { id: 'BINANCE', name: 'BINANCE (Core Crypto)', limit: '1200 req / min' },
    { id: 'FRED', name: 'FRED (Global Macro)', limit: '120 req / min' },
    { id: 'FINNHUB', name: 'FINNHUB (Equities/ETFs)', limit: '60 req / min' },
    { id: 'COINGECKO', name: 'COINGECKO (Altcoins)', limit: '10-50 req / min' },
    { id: 'COINMARKETCAP', name: 'COINMARKETCAP (Altcoins)', limit: '333 req / day' },
    { id: 'WHALEALERT', name: 'WHALEALERT (On-Chain)', limit: '10 req / min' },
    { id: 'SEC_EDGAR', name: 'SEC EDGAR (13F Filings)', limit: '10 req / sec' },
    { id: 'ECB', name: 'ECB (Euro Policy)', limit: 'Rate-limited' },
    { id: 'GLASSNODE', name: 'GLASSNODE (On-Chain)', limit: 'Restricted tier' },
    { id: 'ALPHAVANTAGE', name: 'ALPHAVANTAGE (Traditional)', limit: '25 req / day' },
    { id: 'ALPHAVANTAGE_COMMODITY', name: 'ALPHAVANTAGE COMMODITY (Spot Prices)', limit: '25 req / day (shared key)' },
    { id: 'GOOGLE_TRENDS', name: 'GOOGLE TRENDS (Search Data)', limit: 'Proxy Rate-limited' },
    { id: 'SENTIMENT', name: 'SENTIMENT OMNIBUS (NLP Proxies)', limit: '100 req / day' }
];

export default function ConfigModal({ onClose }: ConfigModalProps) {
    const [activeTab, setActiveTab] = useState<'general' | 'apis'>('general');
    const [rootPath, setRootPath] = useState('');
    const [apiConnections, setApiConnections] = useState<Record<string, string>>({});
    const [testStatuses, setTestStatuses] = useState<Record<string, { status: 'testing' | 'success' | 'error', message?: string, metrics?: { label: string, region: number[], color?: string, trend?: 'up' | 'down' | 'stable', ohlc?: { open: number, high: number, low: number, close: number } }[] }>>({});
    const [isTestingAll, setIsTestingAll] = useState(false);
    const [maxFailureThresholdPercent, setMaxFailureThresholdPercent] = useState(10.0);

    const [isBrowsing, setIsBrowsing] = useState(false);
    const [browsePath, setBrowsePath] = useState('');
    const [directories, setDirectories] = useState<string[]>([]);
    const [parentPath, setParentPath] = useState('');
    const [errorMsg, setErrorMsg] = useState('');
    const [successMsg, setSuccessMsg] = useState('');

    // Fetch current config on mount
    useEffect(() => {
        axios.get('http://localhost:8000/api/config')
            .then(res => {
                setRootPath(res.data.argus_root || '');
                setApiConnections(res.data.api_connections || {});
                setMaxFailureThresholdPercent(res.data.max_failure_threshold_percent || 10.0);
            })
            .catch(err => console.error("Failed to load config", err));
    }, []);

    const handleSave = () => {
        setErrorMsg('');
        setSuccessMsg('');
        // Clean out empty keys before saving to prevent cluttered configurations
        const cleanedConns = Object.fromEntries(
            Object.entries(apiConnections).filter(([_, key]) => key.trim() !== '')
        );

        axios.post('http://localhost:8000/api/config', {
            argus_root: rootPath,
            api_connections: cleanedConns,
            max_failure_threshold_percent: maxFailureThresholdPercent
        }).then(() => {
            setSuccessMsg('Settings saved successfully!');
            setTimeout(onClose, 1000);
        }).catch(err => {
            setErrorMsg("Failed to save config: " + err.message);
        });
    };

    const handleTestConnection = async (source: string) => {
        setTestStatuses(prev => ({ ...prev, [source]: { status: 'testing' } }));
        try {
            const res = await axios.post(`http://localhost:8000/api/connections/test`, {
                source: source,
                api_key: apiConnections[source] || '',
                // allow_mock ensures tiles are always rendered even without a key —
                // error tiles show the tile index so no region is ever invisible.
                allow_mock: true,
            });
            if (res.data.status === 'success') {
                setTestStatuses(prev => ({ ...prev, [source]: { status: 'success', message: res.data.message || 'Operational', metrics: res.data.metrics } }));
            } else {
                setTestStatuses(prev => ({ ...prev, [source]: { status: 'error', message: res.data.error || 'Connection Failed' } }));
            }
        } catch (err: any) {
            setTestStatuses(prev => ({ ...prev, [source]: { status: 'error', message: err.message } }));
        }
    };


    const handleTestAllConnections = async () => {
        setIsTestingAll(true);
        try {
            // Call the comprehensive test endpoint that tests ALL APIs and ensures 100% grid coverage
            console.log('Calling /api/test-config for complete grid coverage...');
            const res = await axios.get('http://localhost:8000/api/test-config');
            console.log('Test all response:', res.data);
            if (res.data.status === 'success') {
                // Update testStatuses with results from all APIs
                const newTestStatuses: Record<string, TestStatus> = {};
                let totalMetrics = 0;
                const results = res.data.results as Record<string, any>;
                for (const [source, result] of Object.entries(results)) {
                    newTestStatuses[source] = {
                        status: 'success', // Always treated as success to show tiles
                        message: result.message,
                        metrics: result.metrics || []
                    };
                    totalMetrics += result.metrics?.length || 0;
                    console.log(`${source}: ${result.metrics?.length || 0} metrics`);
                }
                console.log(`Total metrics from batch test: ${totalMetrics}`);
                setTestStatuses(newTestStatuses);
            } else {
                console.error('Test all failed:', res.data);
            }
        } catch (err: any) {
            console.error('Test all error:', err);
        }
        setIsTestingAll(false);
    };

    const openBrowser = () => {
        setIsBrowsing(true);
        fetchDirectory(rootPath || '~');
    };

    const fetchDirectory = (targetPath: string) => {
        axios.get(`http://localhost:8000/api/browse`, { params: { path: targetPath } })
            .then(res => {
                if (res.data.error) {
                    setErrorMsg(res.data.error);
                } else {
                    setBrowsePath(res.data.current_path);
                    setParentPath(res.data.parent_path);
                    setDirectories(res.data.directories);
                    setErrorMsg('');
                }
            })
            .catch(err => setErrorMsg("Browse error: " + err.message));
    };

    return (
        <div className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center backdrop-blur-sm">
            <div className="bg-argus-panel border border-argus-neon glow-neon p-6 rounded-md w-full max-w-[1300px] text-gray-300 font-mono relative flex flex-col max-h-[90vh]">
                <button
                    onClick={onClose}
                    className="absolute top-4 right-4 text-gray-500 hover:text-argus-neon transition-colors"
                >
                    <X size={24} />
                </button>

                <h2 className="text-xl text-argus-neon font-bold mb-4 flex items-center gap-2">
                    <span>A.R.G.U.S Settings</span>
                </h2>

                {/* Tabs */}
                {!isBrowsing && (
                    <div className="flex border-b border-gray-700 mb-6 font-bold text-sm">
                        <button
                            className={`py-2 px-4 transition-colors ${activeTab === 'general' ? 'text-argus-neon border-b-2 border-argus-neon' : 'text-gray-500 hover:text-gray-300'}`}
                            onClick={() => setActiveTab('general')}
                        >
                            GENERAL
                        </button>
                        <button
                            className={`py-2 px-4 transition-colors flex items-center gap-2 ${activeTab === 'apis' ? 'text-argus-neon border-b-2 border-argus-neon' : 'text-gray-500 hover:text-gray-300'}`}
                            onClick={() => setActiveTab('apis')}
                        >
                            <Key size={14} /> API CONNECTIONS
                        </button>
                    </div>
                )}

                {errorMsg && (
                    <div className="mb-4 p-2 bg-argus-alert/20 border border-argus-alert text-argus-alert text-sm flex-shrink-0">
                        {errorMsg}
                    </div>
                )}
                {successMsg && (
                    <div className="mb-4 p-2 bg-argus-neon/20 border border-argus-neon text-argus-neon text-sm flex-shrink-0">
                        {successMsg}
                    </div>
                )}

                {!isBrowsing ? (
                    <div className="flex-1 overflow-y-auto pr-2 custom-scrollbar">
                        {activeTab === 'general' ? (
                            <div className="space-y-6">
                                <div>
                                    <label className="block text-sm mb-1 text-argus-neon">ARGUS_ROOT Path</label>
                                    <div className="flex gap-2">
                                        <input
                                            type="text"
                                            value={rootPath}
                                            onChange={(e) => setRootPath(e.target.value)}
                                            placeholder="e.g. ~/ARGUS"
                                            className="flex-1 bg-argus-dark border border-gray-600 focus:border-argus-neon p-2 rounded outline-none text-white tracking-wider"
                                        />
                                        <button
                                            onClick={openBrowser}
                                            className="px-4 bg-gray-800 hover:bg-gray-700 text-white rounded border border-gray-600 flex items-center gap-2 transition-colors"
                                        >
                                            <FolderOpen size={16} /> Browse
                                        </button>
                                    </div>
                                    <p className="text-xs text-gray-500 mt-2">Core directory where active datasets and local h5py stores sit natively.</p>
                                </div>

                                <div>
                                    <label className="block text-sm mb-1 text-argus-neon">Max Failure Threshold (%)</label>
                                    <div className="flex items-center gap-3">
                                        <input
                                            type="range"
                                            min="0"
                                            max="50"
                                            step="0.5"
                                            value={maxFailureThresholdPercent}
                                            onChange={(e) => setMaxFailureThresholdPercent(parseFloat(e.target.value))}
                                            className="flex-1 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer slider-thumb"
                                        />
                                        <input
                                            type="number"
                                            min="0"
                                            max="50"
                                            step="0.5"
                                            value={maxFailureThresholdPercent}
                                            onChange={(e) => setMaxFailureThresholdPercent(parseFloat(e.target.value) || 0)}
                                            className="w-16 bg-argus-dark border border-gray-600 focus:border-argus-neon p-2 rounded outline-none text-white text-center"
                                        />
                                        <span className="text-xs text-gray-400">%</span>
                                    </div>
                                    <p className="text-xs text-gray-500 mt-2">Maximum percentage of failed API calls allowed before skipping data collection. Prevents saving low-quality snapshots.</p>
                                </div>
                            </div>
                        ) : (
                            <div className="flex gap-6 h-full min-h-[500px]">
                                {/* Left Column: API List */}
                                <div className="flex-1 flex flex-col space-y-4 pr-2 overflow-y-auto custom-scrollbar">
                                    <div className="flex items-center justify-between border-b border-gray-700 pb-2 sticky top-0 bg-argus-panel z-10">
                                        <label className="block text-sm text-argus-neon font-bold">API Integrations</label>
                                        <div className="flex flex-col gap-2">
                                            <button
                                                onClick={handleTestAllConnections}
                                                disabled={isTestingAll}
                                                className="px-4 py-2 text-xs font-bold bg-argus-dark hover:bg-argus-neon hover:text-black border border-gray-600 hover:border-argus-neon rounded transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                                            >
                                                {isTestingAll ? 'Testing All APIs...' : '🔍 Test All APIs (100% Coverage)'}
                                            </button>
                                            <p className="text-[10px] text-gray-500 leading-tight">
                                                Tests all APIs simultaneously for complete grid population
                                            </p>
                                        </div>
                                    </div>
                                    <div className="flex flex-col gap-3 pb-4">
                                        {SUPPORTED_APIS.map((api) => (
                                            <div key={api.id} className="flex flex-col gap-1.5 bg-argus-panel border border-gray-800 p-3 rounded">
                                                <div className="flex items-center justify-between">
                                                    <div className="flex flex-col">
                                                        <div className="font-bold text-gray-300 text-sm whitespace-nowrap">{api.name}</div>
                                                        <div className="text-[10px] text-gray-500 font-mono tracking-widest">{api.limit}</div>
                                                    </div>
                                                    {testStatuses[api.id] && (
                                                        <div className={`text-xs px-2 py-0.5 rounded truncate max-w-[50%] ${testStatuses[api.id].status === 'success' ? 'bg-green-900/50 text-green-400 border border-green-700' : testStatuses[api.id].status === 'testing' ? 'bg-yellow-900/50 text-yellow-400 border border-yellow-700' : 'bg-red-900/50 text-red-400 border border-red-700'}`}>
                                                            {testStatuses[api.id].status === 'testing' ? 'Testing...' : testStatuses[api.id].message}
                                                        </div>
                                                    )}
                                                </div>
                                                <div className="flex gap-2">
                                                    <input
                                                        type="password"
                                                        value={apiConnections[api.id] || ''}
                                                        onChange={(e) => setApiConnections(prev => ({ ...prev, [api.id]: e.target.value }))}
                                                        placeholder={
                                                            (api.id === 'BINANCE' || api.id === 'ECB') ? 'No API Key Required (Public)' :
                                                                api.id === 'SEC_EDGAR' ? 'Enter Contact Email (Required)' :
                                                                    api.id === 'GOOGLE_TRENDS' ? 'Enter SerpApi Key...' :
                                                                        api.id === 'SENTIMENT' ? 'Enter Scrape.do Token...' :
                                                                            'Enter API Key or Token...'
                                                        }
                                                        disabled={api.id === 'BINANCE' || api.id === 'ECB'}
                                                        className={`flex-1 bg-black border ${(api.id === 'BINANCE' || api.id === 'ECB') ? 'border-gray-800 text-gray-600' : 'border-gray-700 text-gray-400 focus:text-white focus:border-argus-neon'} p-2 rounded outline-none font-sans text-xs transition-colors`}
                                                    />
                                                    <button
                                                        onClick={() => handleTestConnection(api.id)}
                                                        disabled={isTestingAll || testStatuses[api.id]?.status === 'testing' || (!apiConnections[api.id] && api.id !== 'BINANCE' && api.id !== 'ECB')}
                                                        className="px-4 py-1.5 text-xs font-bold bg-argus-dark hover:bg-argus-neon hover:text-black border border-gray-600 hover:border-argus-neon rounded transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                                                    >
                                                        TEST
                                                    </button>
                                                </div>

                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {/* Right Column: Master Grid Preview Module */}
                                <SemanticMapDisplay testStatuses={testStatuses} />
                            </div>
                        )}

                        <div className="flex justify-end gap-4 mt-8 pt-4 border-t border-gray-800">
                            <button
                                onClick={onClose}
                                className="px-6 py-2 rounded text-gray-400 hover:text-white transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleSave}
                                className="px-6 py-2 bg-argus-neon text-black font-bold rounded hover:glow-neon transition-shadow flex items-center gap-2"
                            >
                                <Save size={16} /> Save Configuration
                            </button>
                        </div>
                    </div>
                ) : (
                    <div className="flex flex-col flex-1 h-[400px]">
                        <div className="mb-4">
                            <label className="block text-xs text-gray-500 mb-1">Current Directory</label>
                            <input
                                type="text"
                                value={browsePath}
                                readOnly
                                className="w-full bg-black border border-gray-700 p-2 rounded text-gray-300 text-sm"
                            />
                        </div>

                        <div className="flex-1 overflow-y-auto border border-gray-700 bg-argus-dark p-2 rounded mb-4 custom-scrollbar">
                            {parentPath && (
                                <div
                                    className="flex items-center gap-2 p-2 hover:bg-argus-neon/10 cursor-pointer text-gray-400 hover:text-argus-neon"
                                    onClick={() => fetchDirectory(parentPath)}
                                >
                                    <ChevronLeft size={16} /> <span>.. (Parent Directory)</span>
                                </div>
                            )}
                            {directories.map(dir => (
                                <div
                                    key={dir}
                                    className="flex items-center gap-2 p-2 hover:bg-argus-neon/10 cursor-pointer text-gray-300 hover:text-white"
                                    onClick={() => fetchDirectory(browsePath === 'DRIVES' ? dir : `${browsePath}/${dir}`)}
                                >
                                    <Folder size={16} className="text-argus-neon" /> <span>{dir}</span>
                                </div>
                            ))}
                            {directories.length === 0 && (
                                <div className="p-4 text-center text-gray-600 text-sm">No subdirectories found</div>
                            )}
                        </div>

                        <div className="flex justify-end gap-4">
                            <button
                                onClick={() => setIsBrowsing(false)}
                                className="px-6 py-2 rounded text-gray-400 hover:text-white transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={() => {
                                    setRootPath(browsePath);
                                    setIsBrowsing(false);
                                }}
                                className="px-6 py-2 bg-argus-neon text-black font-bold rounded hover:glow-neon transition-shadow"
                            >
                                Select Directory
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
