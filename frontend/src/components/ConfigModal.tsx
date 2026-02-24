import { useState, useEffect } from 'react';
import axios from 'axios';
import { Folder, FolderOpen, ChevronLeft, X } from 'lucide-react';

interface ConfigModalProps {
    onClose: () => void;
}

export default function ConfigModal({ onClose }: ConfigModalProps) {
    const [rootPath, setRootPath] = useState('');
    const [apiKey, setApiKey] = useState('');
    const [isBrowsing, setIsBrowsing] = useState(false);
    const [browsePath, setBrowsePath] = useState('');
    const [directories, setDirectories] = useState<string[]>([]);
    const [parentPath, setParentPath] = useState('');
    const [errorMsg, setErrorMsg] = useState('');

    // Fetch current config on mount
    useEffect(() => {
        axios.get('http://localhost:5000/api/config')
            .then(res => {
                setRootPath(res.data.argus_root || '');
                setApiKey(res.data.api_key || '');
            })
            .catch(err => console.error("Failed to load config", err));
    }, []);

    const handleSave = () => {
        axios.post('http://localhost:5000/api/config', {
            argus_root: rootPath,
            api_key: apiKey
        }).then(() => {
            onClose();
        }).catch(err => {
            setErrorMsg("Failed to save config: " + err.message);
        });
    };

    const openBrowser = () => {
        setIsBrowsing(true);
        fetchDirectory(rootPath || '~');
    };

    const fetchDirectory = (targetPath: string) => {
        axios.get(`http://localhost:5000/api/browse`, { params: { path: targetPath } })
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
            <div className="bg-argus-panel border border-argus-neon glow-neon p-6 rounded-md w-[600px] text-gray-300 font-mono relative">
                <button
                    onClick={onClose}
                    className="absolute top-4 right-4 text-gray-500 hover:text-argus-neon transition-colors"
                >
                    <X size={24} />
                </button>

                <h2 className="text-xl text-argus-neon font-bold mb-4 border-b border-argus-neon/50 pb-2 flex items-center gap-2">
                    <span>A.R.G.U.S Settings</span>
                </h2>

                {errorMsg && (
                    <div className="mb-4 p-2 bg-argus-alert/20 border border-argus-alert text-argus-alert text-sm">
                        {errorMsg}
                    </div>
                )}

                {!isBrowsing ? (
                    <>
                        <div className="mb-6">
                            <label className="block text-sm mb-1 text-argus-neon">ARGUS_ROOT Path</label>
                            <div className="flex gap-2">
                                <input
                                    type="text"
                                    value={rootPath}
                                    onChange={(e) => setRootPath(e.target.value)}
                                    placeholder="e.g. ~/ARGUS"
                                    className="flex-1 bg-argus-dark border border-gray-600 focus:border-argus-neon p-2 rounded outline-none text-white"
                                />
                                <button
                                    onClick={openBrowser}
                                    className="px-4 bg-gray-800 hover:bg-gray-700 text-white rounded border border-gray-600 flex items-center gap-2"
                                >
                                    <FolderOpen size={16} /> Browse
                                </button>
                            </div>
                            <p className="text-xs text-gray-500 mt-1">Directory where datasets and keys are stored locally.</p>
                        </div>

                        <div className="mb-8">
                            <label className="block text-sm mb-1 text-argus-neon">Exchange API Key</label>
                            <input
                                type="password"
                                value={apiKey}
                                onChange={(e) => setApiKey(e.target.value)}
                                placeholder="Enter your API key"
                                className="w-full bg-argus-dark border border-gray-600 focus:border-argus-neon p-2 rounded outline-none text-white font-sans"
                            />
                            <p className="text-xs text-gray-500 mt-1">Your secret key for trading. Stored locally.</p>
                        </div>

                        <div className="flex justify-end gap-4">
                            <button
                                onClick={onClose}
                                className="px-6 py-2 rounded text-gray-400 hover:text-white transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleSave}
                                className="px-6 py-2 bg-argus-neon text-black font-bold rounded hover:glow-neon transition-shadow"
                            >
                                Save Settings
                            </button>
                        </div>
                    </>
                ) : (
                    <div className="flex flex-col h-[400px]">
                        <div className="mb-4">
                            <label className="block text-xs text-gray-500 mb-1">Current Directory</label>
                            <input
                                type="text"
                                value={browsePath}
                                readOnly
                                className="w-full bg-black border border-gray-700 p-2 rounded text-gray-300 text-sm"
                            />
                        </div>

                        <div className="flex-1 overflow-y-auto border border-gray-700 bg-argus-dark p-2 rounded mb-4">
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
