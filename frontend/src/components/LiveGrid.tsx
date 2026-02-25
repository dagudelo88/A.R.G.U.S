import { useEffect, useRef, useState } from 'react';

interface LiveGridProps {
    isActive: boolean;
    onSnapshotSkipped?: (error: string) => void;
    onSnapshotSuccess?: () => void;
}

export default function LiveGrid({ isActive, onSnapshotSkipped, onSnapshotSuccess }: LiveGridProps) {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [wsStatus, setWsStatus] = useState<'connected' | 'disconnected'>('disconnected');
    const [gridStatus, setGridStatus] = useState<'ACTIVE' | 'SKIPPED'>('ACTIVE');

    useEffect(() => {
        if (!isActive) return;

        // Connect to Backend WebSocket
        const ws = new WebSocket('ws://localhost:8000/ws/grid');

        ws.onopen = () => setWsStatus('connected');
        ws.onclose = () => setWsStatus('disconnected');

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);

                if (data.status === 'SKIPPED') {
                    setGridStatus('SKIPPED');
                    if (onSnapshotSkipped) {
                        onSnapshotSkipped(data.error || "Vital API Offline");
                    }
                    return; // Retain last good frame
                }

                setGridStatus('ACTIVE');
                if (onSnapshotSuccess) onSnapshotSuccess();

                // In a real scenario, this would receive binary or JSON data
                // For now, we mock the 500x500 grid updates with random noise
                const canvas = canvasRef.current;
                if (!canvas) return;
                const ctx = canvas.getContext('2d');
                if (!ctx) return;

                const imgData = ctx.createImageData(500, 500);
                for (let i = 0; i < imgData.data.length; i += 4) {
                    // Random green noise pattern (mocking real data structure)
                    imgData.data[i] = 0; // r
                    imgData.data[i + 1] = Math.floor(Math.random() * 255); // g
                    imgData.data[i + 2] = Math.floor(Math.random() * 64); // b
                    imgData.data[i + 3] = 255; // alpha
                }
                ctx.putImageData(imgData, 0, 0);
            } catch (err) {
                console.error("WS Parse error", err);
            }
        };

        return () => {
            ws.close();
        };
    }, [isActive, onSnapshotSkipped]);

    return (
        <div className={`relative border ${gridStatus === 'SKIPPED' ? 'border-argus-alert glow-alert' : 'border-argus-neon glow-neon'} bg-black transition-colors duration-300`}>
            <canvas
                ref={canvasRef}
                width={500}
                height={500}
                className={`w-[500px] h-[500px] transition-opacity duration-300 ${gridStatus === 'SKIPPED' ? 'opacity-50 grayscale' : 'opacity-100'}`}
            />

            {/* Overlay Status */}
            <div className="absolute top-2 left-2 flex items-center gap-2 text-xs font-mono bg-black/80 px-2 py-1 rounded border border-gray-800">
                <span className={`w-2 h-2 rounded-full ${wsStatus === 'connected' ? 'bg-argus-neon glow-neon' : 'bg-argus-alert glow-alert'}`}></span>
                <span className={wsStatus === 'connected' ? 'text-argus-neon' : 'text-argus-alert'}>
                    {wsStatus === 'connected' ? 'LINK ESTABLISHED' : 'LINK OFFLINE'}
                </span>
            </div>

            {gridStatus === 'SKIPPED' && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                    <div className="bg-black/80 border-2 border-argus-alert text-argus-alert p-4 font-bold tracking-widest text-2xl rotate-[-15deg] shadow-[0_0_30px_rgba(255,0,0,0.5)]">
                        SKIPPED
                    </div>
                </div>
            )}

            {/* Grid Overlay for aesthetics */}
            <div
                className="absolute inset-0 pointer-events-none opacity-20"
                style={{
                    backgroundImage: `linear-gradient(${gridStatus === 'SKIPPED' ? '#ff003c' : '#00ff41'} 1px, transparent 1px), linear-gradient(90deg, ${gridStatus === 'SKIPPED' ? '#ff003c' : '#00ff41'} 1px, transparent 1px)`,
                    backgroundSize: '10px 10px'
                }}
            ></div>
        </div>
    );
}
