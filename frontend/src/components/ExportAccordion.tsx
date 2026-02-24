import { useState } from 'react';
import { Download } from 'lucide-react';

export default function ExportAccordion() {
    const [isOpen, setIsOpen] = useState(false);

    return (
        <div className="mt-4 border border-argus-neon/50 rounded overflow-hidden">
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="w-full bg-argus-panel hover:bg-argus-dark text-argus-neon font-bold py-3 flex justify-between items-center px-4 transition-colors"
            >
                <span>DATA EXPORT (TRANSFORMERS)</span>
                <span className="text-xl">{isOpen ? '−' : '+'}</span>
            </button>

            {isOpen && (
                <div className="bg-argus-dark p-4 flex gap-4 text-sm font-mono">
                    <div className="flex-1 border border-gray-700 p-4 hover:border-argus-neon transition-colors cursor-pointer group">
                        <h4 className="text-white font-bold mb-2 flex items-center justify-between">
                            Tabular (Parquet)
                            <Download size={16} className="text-gray-500 group-hover:text-argus-neon" />
                        </h4>
                        <p className="text-gray-500">Raw/normalized metrics flat matrices for XGBoost/LGBM.</p>
                    </div>

                    <div className="flex-1 border border-gray-700 p-4 hover:border-argus-neon transition-colors cursor-pointer group">
                        <h4 className="text-white font-bold mb-2 flex items-center justify-between">
                            Sequences (.npz)
                            <Download size={16} className="text-gray-500 group-hover:text-argus-neon" />
                        </h4>
                        <p className="text-gray-500">Sliding-window sequences aligned for LSTMs/Transformers.</p>
                    </div>

                    <div className="flex-1 border border-gray-700 p-4 hover:border-argus-neon transition-colors cursor-pointer group">
                        <h4 className="text-white font-bold mb-2 flex items-center justify-between">
                            Multimodal Tensors
                            <Download size={16} className="text-gray-500 group-hover:text-argus-neon" />
                        </h4>
                        <p className="text-gray-500">Vision grids + numeric metrics aligned for ViTs.</p>
                    </div>
                </div>
            )}
        </div>
    );
}
