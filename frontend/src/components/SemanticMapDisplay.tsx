import { useState } from 'react';
import { Download, Maximize, X, TrendingUp, TrendingDown, Minus } from 'lucide-react';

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

interface SemanticMapDisplayProps {
    testStatuses: Record<string, TestStatus>;
    layout?: 'horizontal' | 'vertical';
}

export default function SemanticMapDisplay({ testStatuses, layout = 'vertical' }: SemanticMapDisplayProps) {
    const [isZoomed, setIsZoomed] = useState(false);

    const handleExportData = () => {
        // 1. Export JSON Logs - Include ALL metrics (success and error)
        const allMetrics = Object.values(testStatuses)
            .flatMap(s => s.metrics || []);

        const exportData = {
            metadata: {
                total_metrics: allMetrics.length,
                successful_metrics: allMetrics.filter(m => !m.color?.includes('#ff') && !m.label?.includes('CACHED')).length,
                cached_metrics: allMetrics.filter(m => m.label?.includes('CACHED')).length,
                error_metrics: allMetrics.filter(m => m.color?.includes('#ff') && !m.label?.includes('CACHED')).length,
                export_timestamp: new Date().toISOString(),
                grid_coverage: `${Math.round((allMetrics.length / 400) * 100)}%`
            },
            metrics: allMetrics
        };

        if (allMetrics.length > 0) {
            const dataStr = JSON.stringify(exportData, null, 2);
            const blob = new Blob([dataStr], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'argus_mapped_targets.json';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }

        // 2. Export SVG Graphic as PNG
        const svgElement = document.getElementById('semantic-map-svg');
        if (svgElement) {
            const serializer = new XMLSerializer();
            let source = serializer.serializeToString(svgElement);
            // Add xml namespace if missing
            if (!source.match(/^<svg[^>]+xmlns="http\:\/\/www\.w3\.org\/2000\/svg"/)) {
                source = source.replace(/^<svg/, '<svg xmlns="http://www.w3.org/2000/svg"');
            }
            // Add xml declaration
            source = '<?xml version="1.0" standalone="no"?>\r\n' + source;
            const url = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(source);

            const img = new Image();
            img.onload = () => {
                const canvas = document.createElement('canvas');
                // Ensure crisp resolution
                canvas.width = 580 * 2;
                canvas.height = 500 * 2;
                const ctx = canvas.getContext('2d');
                if (ctx) {
                    ctx.fillStyle = '#0f0f0f'; // Background fallback
                    ctx.fillRect(0, 0, canvas.width, canvas.height);
                    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
                    const pngUrl = canvas.toDataURL("image/png");
                    const a = document.createElement('a');
                    a.href = pngUrl;
                    a.download = 'argus_semantic_map.png';
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                }
            };
            img.src = url;
        }
    };

    return (
        <div className={`flex flex-col mx-auto h-full max-h-full ${layout === 'horizontal' ? 'w-[90%] pt-8' : 'w-[522px] flex-shrink-0'}`}>
            <div className={`flex h-full min-h-0 ${layout === 'horizontal' ? 'gap-6 flex-row' : 'gap-4 flex-col'}`}>

                {/* Visual Map Column */}
                <div className={`flex flex-col min-w-0 ${layout === 'horizontal' ? 'flex-[3]' : 'flex-none'}`}>
                    <div className="border text-[10px] font-bold text-gray-500 tracking-widest flex items-center justify-between border-gray-800 border-b-0 px-3 py-1.5 bg-black rounded-t w-full">
                        <div className="flex items-center gap-2">
                            <span>GLOBAL SEMANTIC PREVIEW MAP</span>
                            <button
                                onClick={() => setIsZoomed(true)}
                                className="flex items-center gap-1 text-argus-neon border border-argus-neon/50 rounded px-2 py-0.5 hover:bg-argus-neon/20 transition-colors"
                                title="Maximize Map"
                            >
                                <Maximize size={12} /> Maximize
                            </button>
                            <button
                                onClick={handleExportData}
                                className="flex items-center gap-1 text-argus-neon border border-argus-neon/50 rounded px-2 py-0.5 hover:bg-argus-neon/20 transition-colors ml-2"
                                title="Export JSON & SVG Data"
                            >
                                <Download size={12} /> Export
                            </button>
                        </div>
                        <span className="text-argus-neon opacity-70">Responsive Viewport</span>
                    </div>

                    <div className="border border-gray-800 bg-[#0f0f0f] relative rounded-b flex items-center justify-center p-4 w-full flex-1 min-h-0">
                        <svg id="semantic-map-svg" viewBox="0 0 580 500" className="w-full h-full">
                            {/* Background Grid Lines (10x10) */}
                            <pattern id="master-grid" width="25" height="25" patternUnits="userSpaceOnUse">
                                <path d="M 25 0 L 0 0 0 25" fill="none" stroke="#1f2937" strokeWidth="0.5" />
                            </pattern>
                            <rect width="500" height="500" fill="url(#master-grid)" />

                            {/* Actual Block Rendering */}
                            {Object.values(testStatuses).map((statusObj, sourceIdx) => {
                                if (statusObj.status !== 'success' || !statusObj.metrics) return null;

                                // Give distinct fallbacks to each source block if missing color
                                const colors = ["#00ff41", "#08f7fe", "#fe53bb", "#f5d300", "#ff2a2a", "#00ffcc"];
                                const fallbackClr = colors[sourceIdx % colors.length];

                                return statusObj.metrics.map((mItem, idx) => {
                                    const [x1, x2, y1, y2] = mItem.region;
                                    const width = x2 - x1;
                                    const height = y2 - y1;
                                    const activeColor = mItem.color || fallbackClr;

                                    // Calculate normalized intensity [0-1] from highest RGB channel directly from hex
                                    let maxIntensity = 0;
                                    if (activeColor.startsWith('#') && activeColor.length === 7) {
                                        const r = parseInt(activeColor.substring(1, 3), 16);
                                        const g = parseInt(activeColor.substring(3, 5), 16);
                                        const b = parseInt(activeColor.substring(5, 7), 16);
                                        maxIntensity = Math.max(r, g, b) / 255.0;
                                    }
                                    const intensityStr = maxIntensity > 0 ? maxIntensity.toFixed(2).replace('0.', '.') : '';

                                    return (
                                        <g key={`${sourceIdx}-${idx}`}>
                                            <rect
                                                x={x1}
                                                y={y1}
                                                width={width}
                                                height={height}
                                                fill={activeColor}
                                                fillOpacity="0.4"
                                                stroke={activeColor}
                                                strokeWidth="1.5"
                                                className="transition-all duration-300"
                                            />
                                            {intensityStr && (
                                                <text
                                                    x={x1 + width / 2}
                                                    y={y1 + height / 2 + 3}
                                                    fill="#ffffff"
                                                    fillOpacity="0.7"
                                                    fontSize="9"
                                                    fontFamily="monospace"
                                                    textAnchor="middle"
                                                    style={{ textShadow: "0px 1px 2px rgba(0,0,0,0.8)" }}
                                                >
                                                    {intensityStr}
                                                </text>
                                            )}
                                        </g>
                                    );
                                });
                            })}

                            {/* Candlestick Sidebar Container (X: 500 to 580) */}
                            <rect x="500" y="0" width="80" height="500" fill="#0f0f0f" stroke="#1f2937" strokeWidth="1" />
                            {(() => {
                                const ohlcItems = Object.values(testStatuses)
                                    .flatMap(s => (s.status === 'success' && s.metrics ? s.metrics : []))
                                    .filter(m => m.ohlc)
                                    .slice(0, 10);

                                if (ohlcItems.length === 0) return null;

                                const slotHeight = 500 / 10;
                                return ohlcItems.map((mItem, idx) => {
                                    const ohlc = mItem.ohlc!;
                                    const isUp = ohlc.close >= ohlc.open;
                                    const color = isUp ? "#00ff41" : "#ff2a2a";

                                    const minP = ohlc.low;
                                    const maxP = ohlc.high;
                                    const range = maxP - minP || 1;

                                    const availableH = slotHeight * 0.7;
                                    const yTop = idx * slotHeight + (slotHeight - availableH) / 2;
                                    const yBot = yTop + availableH;

                                    const mapY = (val: number) => yBot - ((val - minP) / range) * availableH;

                                    const yHigh = mapY(ohlc.high);
                                    const yLow = mapY(ohlc.low);
                                    const yOpen = mapY(ohlc.open);
                                    const yClose = mapY(ohlc.close);

                                    const rectTop = Math.min(yOpen, yClose);
                                    const rectBot = Math.max(yOpen, yClose);
                                    const rectHeight = Math.max(1, rectBot - rectTop);

                                    const avg = (ohlc.high + ohlc.low) / 2;
                                    const yAvg = mapY(avg);

                                    // Parse label to get sym, e.g. binance_BTCUSDT_21[VITAL]: $... -> BTCUSDT
                                    const symMatch = mItem.label.split(':')[0].split('_')[1];
                                    const label = symMatch ? symMatch.substring(0, 7) : "SYM";

                                    // Format prices to condense them visually
                                    const formatPrice = (p: number) => {
                                        if (p >= 1000) return (p / 1000).toFixed(1) + 'k';
                                        if (p >= 100) return p.toFixed(1);
                                        if (p >= 10) return p.toFixed(2);
                                        return p.toFixed(3);
                                    };

                                    return (
                                        <g key={`ohlc-${idx}`}>
                                            {/* Wick (Center Lane X=540) */}
                                            <line x1="540" y1={yHigh} x2="540" y2={yLow} stroke={color} strokeWidth="1" opacity="0.8" />
                                            {/* Body (Center Lane X=535, Width=10) */}
                                            <rect x="535" y={rectTop} width="10" height={rectHeight} fill={color} />

                                            {/* High/Low Labels (Left Lane X=505) */}
                                            <text x="505" y={yHigh} fill="#888" fontSize="7" fontFamily="monospace" textAnchor="start" dominantBaseline="middle">{formatPrice(ohlc.high)}</text>
                                            <text x="505" y={yLow} fill="#888" fontSize="7" fontFamily="monospace" textAnchor="start" dominantBaseline="middle">{formatPrice(ohlc.low)}</text>

                                            {/* Close/Avg Labels (Right Lane X=575) */}
                                            <text x="575" y={yClose} fill={color} fontSize="7" fontFamily="monospace" textAnchor="end" dominantBaseline="middle" fontWeight="bold">{formatPrice(ohlc.close)}</text>
                                            <text x="575" y={yAvg} fill="#555" fontSize="7" fontFamily="monospace" textAnchor="end" dominantBaseline="middle">~{formatPrice(avg)}</text>

                                            {/* Label centered below Candlestick */}
                                            <text x="540" y={yBot + 10} fill="#555" fontSize="8" fontFamily="monospace" textAnchor="middle">{label}</text>
                                        </g>
                                    );
                                });
                            })()}

                        </svg>
                    </div>
                    <div className="text-[10px] text-gray-500 italic mt-2 text-center px-4 w-full">
                        Map encodes multi-modal live metric data for Vision Transformers.
                    </div>
                </div>

                {/* Logs Column */}
                <div className={`bg-black border border-gray-800 rounded p-4 flex flex-col min-h-0 ${layout === 'horizontal' ? 'flex-[2] min-w-0 max-h-[600px]' : 'flex-1 mt-2 max-h-[500px]'}`}>
                    <div className="text-sm text-argus-neon font-bold uppercase tracking-widest border-b border-gray-800 pb-2 mb-2 sticky top-0 bg-black z-10 flex justify-between flex-shrink-0">
                        <span>MAPPED TARGETS</span>
                        <div className="text-xs text-gray-500 flex items-center gap-2">
                            <span className={`px-2 py-1 rounded text-xs ${
                                Object.keys(testStatuses).length > 0 && Object.values(testStatuses).some(s => s.metrics && s.metrics.length > 0)
                                    ? 'bg-blue-900 text-blue-300'
                                    : 'bg-green-900 text-green-300'
                            }`}>
                                {Object.keys(testStatuses).length > 0 && Object.values(testStatuses).some(s => s.metrics && s.metrics.length > 0)
                                    ? 'LIVE PIPELINE DATA'
                                    : 'TEST DATA'}
                            </span>
                        </div>
                        <div className="flex items-center gap-2">
                            {(() => {
                                const totalMetrics = Object.values(testStatuses).reduce((acc, status) => acc + (status.metrics?.length || 0), 0);
                                const allMetrics = Object.values(testStatuses).flatMap(s => s.metrics || []);
                                const errorMetrics = allMetrics.filter(m => m.color?.includes('#ff') && !m.label?.includes('CACHED')).length;
                                const cachedMetrics = allMetrics.filter(m => m.label?.includes('CACHED')).length;
                                const successMetrics = totalMetrics - errorMetrics - cachedMetrics;

                                return (
                                    <>
                                        <span className={errorMetrics > 0 ? 'text-red-400' : errorMetrics === 0 && cachedMetrics === 0 ? 'text-green-400' : 'text-yellow-400'}>
                                            ({successMetrics} OK{cachedMetrics > 0 ? `, ${cachedMetrics} CACHE` : ''}{errorMetrics > 0 ? `, ${errorMetrics} ERRORS` : ''} / 400 blocks)
                                        </span>
                                        <span className="text-gray-500 text-xs">
                                            [{Math.round((totalMetrics / 400) * 100)}%]
                                        </span>
                                    </>
                                );
                            })()}
                        </div>
                    </div>

                    <div className="flex-1 overflow-y-auto custom-scrollbar pr-2">
                        {Object.values(testStatuses).some(s => s.metrics && s.metrics.length > 0) ? (
                            Object.entries(testStatuses).map(([apiId, statusObj]) => {
                                if (statusObj.status !== 'success' || !statusObj.metrics) return null;
                                return statusObj.metrics.map((mItem, idx) => (
                                    <div key={`${apiId}-${idx}`} className="text-xs text-gray-400 font-mono flex items-center gap-4 py-2 border-b border-gray-900/50 last:border-0 hover:bg-gray-900/30 transition-colors group cursor-default">
                                        <span className="w-4 h-4 rounded-sm flex-shrink-0 border border-gray-700 group-hover:border-gray-500 transition-colors shadow-sm" style={{ backgroundColor: mItem.color || '#333' }}></span>
                                        <span className="flex-1 truncate tracking-wide text-gray-300 group-hover:text-white transition-colors">{mItem.label}</span>
                                        {mItem.trend && (
                                            <span className={`w-16 text-right whitespace-nowrap flex items-center justify-end font-bold ${mItem.trend === 'up' ? 'text-green-400' : mItem.trend === 'down' ? 'text-red-400' : 'text-gray-500'}`}>
                                                {mItem.trend === 'up' && <TrendingUp size={14} className="mr-1.5 drop-shadow-[0_0_8px_rgba(0,255,65,0.4)]" />}
                                                {mItem.trend === 'down' && <TrendingDown size={14} className="mr-1.5 drop-shadow-[0_0_8px_rgba(255,42,42,0.4)]" />}
                                                {mItem.trend === 'stable' && <Minus size={14} className="mr-1.5" />}
                                                {mItem.trend.toUpperCase()}
                                            </span>
                                        )}
                                    </div>
                                ));
                            })
                        ) : (
                            <div className="text-sm text-center text-gray-600 italic py-12 border border-dashed border-gray-800 rounded m-4">
                                No targets currently populated.
                                <br />Run connections in configuration to map outputs.
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* FULLSCREEN ZOOM MODAL */}
            {isZoomed && (
                <div className="fixed inset-0 z-[60] bg-black/95 backdrop-blur-md flex items-center justify-center p-8">
                    <button
                        onClick={() => setIsZoomed(false)}
                        className="absolute top-6 right-6 p-2 bg-gray-900 border border-argus-neon text-argus-neon hover:text-white hover:bg-argus-neon/20 rounded-md transition-all z-[70] flex items-center gap-2 font-bold font-mono text-sm"
                    >
                        <X size={20} /> Close Expansion
                    </button>
                    <div className="w-[1160px] h-[1000px] max-w-[95vw] max-h-[95vh] border-2 border-argus-neon/40 shadow-[0_0_30px_rgba(0,255,65,0.15)] bg-[#0f0f0f] relative rounded overflow-hidden flex flex-col items-center justify-center">
                        <svg viewBox="0 0 580 500" className="w-full h-full opacity-90">
                            {/* Grid Backdrop */}
                            <pattern id="master-grid-zoomed" width="50" height="50" patternUnits="userSpaceOnUse">
                                <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#1f2937" strokeWidth="1" />
                            </pattern>
                            <rect width="500" height="500" fill="url(#master-grid-zoomed)" />

                            {/* Draw logic */}
                            {Object.values(testStatuses).map((statusObj, sourceIdx) => {
                                if (statusObj.status !== 'success' || !statusObj.metrics) return null;
                                const colors = ["#00ff41", "#08f7fe", "#fe53bb", "#f5d300", "#ff2a2a", "#00ffcc"];
                                const fallbackClr = colors[sourceIdx % colors.length];

                                return statusObj.metrics.map((mItem, idx) => {
                                    const [x1, x2, y1, y2] = mItem.region;
                                    const width = x2 - x1;
                                    const height = y2 - y1;
                                    const activeColor = mItem.color || fallbackClr;

                                    let maxIntensity = 0;
                                    if (activeColor.startsWith('#') && activeColor.length === 7) {
                                        const r = parseInt(activeColor.substring(1, 3), 16);
                                        const g = parseInt(activeColor.substring(3, 5), 16);
                                        const b = parseInt(activeColor.substring(5, 7), 16);
                                        maxIntensity = Math.max(r, g, b) / 255.0;
                                    }
                                    const intensityStr = maxIntensity > 0 ? maxIntensity.toFixed(2).replace('0.', '.') : '';

                                    return (
                                        <g key={`zoomed-${sourceIdx}-${idx}`}>
                                            <rect
                                                x={x1}
                                                y={y1}
                                                width={width}
                                                height={height}
                                                fill={activeColor}
                                                fillOpacity="0.4"
                                                stroke={activeColor}
                                                strokeWidth="1.5"
                                            />
                                            {intensityStr && (
                                                <text
                                                    x={x1 + width / 2}
                                                    y={y1 + height / 2 + 3}
                                                    fill="#ffffff"
                                                    fillOpacity="0.7"
                                                    fontSize="9"
                                                    fontFamily="monospace"
                                                    textAnchor="middle"
                                                    style={{ textShadow: "0px 1px 2px rgba(0,0,0,0.8)" }}
                                                >
                                                    {intensityStr}
                                                </text>
                                            )}
                                        </g>
                                    );
                                });
                            })}

                            {/* Candlestick Sidebar Container (X: 500 to 580) */}
                            <rect x="500" y="0" width="80" height="500" fill="#0f0f0f" stroke="#1f2937" strokeWidth="1" />
                            {(() => {
                                const ohlcItems = Object.values(testStatuses)
                                    .flatMap(s => (s.status === 'success' && s.metrics ? s.metrics : []))
                                    .filter(m => m.ohlc)
                                    .slice(0, 10);

                                if (ohlcItems.length === 0) return null;

                                const slotHeight = 500 / 10;
                                return ohlcItems.map((mItem, idx) => {
                                    const ohlc = mItem.ohlc!;
                                    const isUp = ohlc.close >= ohlc.open;
                                    const color = isUp ? "#00ff41" : "#ff2a2a";

                                    const minP = ohlc.low;
                                    const maxP = ohlc.high;
                                    const range = maxP - minP || 1;

                                    const availableH = slotHeight * 0.7;
                                    const yTop = idx * slotHeight + (slotHeight - availableH) / 2;
                                    const yBot = yTop + availableH;

                                    const mapY = (val: number) => yBot - ((val - minP) / range) * availableH;

                                    const yHigh = mapY(ohlc.high);
                                    const yLow = mapY(ohlc.low);
                                    const yOpen = mapY(ohlc.open);
                                    const yClose = mapY(ohlc.close);

                                    const rectTop = Math.min(yOpen, yClose);
                                    const rectBot = Math.max(yOpen, yClose);
                                    const rectHeight = Math.max(1, rectBot - rectTop);

                                    const avg = (ohlc.high + ohlc.low) / 2;
                                    const yAvg = mapY(avg);

                                    const symMatch = mItem.label.split(':')[0].split('_')[1];
                                    const label = symMatch ? symMatch.substring(0, 7) : "SYM";

                                    const formatPrice = (p: number) => {
                                        if (p >= 1000) return (p / 1000).toFixed(1) + 'k';
                                        if (p >= 100) return p.toFixed(1);
                                        if (p >= 10) return p.toFixed(2);
                                        return p.toFixed(3);
                                    };

                                    return (
                                        <g key={`zoomed-ohlc-${idx}`}>
                                            <line x1="540" y1={yHigh} x2="540" y2={yLow} stroke={color} strokeWidth="1" opacity="0.8" />
                                            <rect x="535" y={rectTop} width="10" height={rectHeight} fill={color} />

                                            <text x="505" y={yHigh} fill="#888" fontSize="7" fontFamily="monospace" textAnchor="start" dominantBaseline="middle">{formatPrice(ohlc.high)}</text>
                                            <text x="505" y={yLow} fill="#888" fontSize="7" fontFamily="monospace" textAnchor="start" dominantBaseline="middle">{formatPrice(ohlc.low)}</text>

                                            <text x="575" y={yClose} fill={color} fontSize="7" fontFamily="monospace" textAnchor="end" dominantBaseline="middle" fontWeight="bold">{formatPrice(ohlc.close)}</text>
                                            <text x="575" y={yAvg} fill="#555" fontSize="7" fontFamily="monospace" textAnchor="end" dominantBaseline="middle">~{formatPrice(avg)}</text>

                                            <text x="540" y={yBot + 10} fill="#666" fontSize="8" fontFamily="monospace" textAnchor="middle">{label}</text>
                                        </g>
                                    );
                                });
                            })()}
                        </svg>
                    </div>
                </div>
            )}
        </div>
    );
}
