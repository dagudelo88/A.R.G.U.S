import { useEffect, useRef, useState } from 'react';

interface LiveGridProps {
    isActive: boolean;
}

export default function LiveGrid({ isActive }: LiveGridProps) {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [wsStatus, setWsStatus] = useState<'connected' | 'disconnected'>('disconnected');

    useEffect(() => {
        if (!isActive) return;

        // Connect to Backend WebSocket
        const ws = new WebSocket('ws://localhost:5000/ws/grid');

        ws.onopen = () => setWsStatus('connected');
        ws.onclose = () => setWsStatus('disconnected');

        ws.onmessage = (_event) => {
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
        };

        return () => {
            ws.close();
        };
    }, [isActive]);

    return (
        <div className="relative border border-argus-neon glow-neon bg-black">
            <canvas
                ref={canvasRef}
                width={500}
                height={500}
                className="w-[500px] h-[500px]"
            />

            {/* Overlay Status */}
            <div className="absolute top-2 left-2 flex items-center gap-2 text-xs font-mono bg-black/50 px-2 py-1 rounded">
                <span className={`w-2 h-2 rounded-full ${wsStatus === 'connected' ? 'bg-argus-neon glow-neon' : 'bg-argus-alert glow-alert'}`}></span>
                <span className={wsStatus === 'connected' ? 'text-argus-neon' : 'text-argus-alert'}>
                    {wsStatus === 'connected' ? 'LINK ESTABLISHED' : 'LINK OFFLINE'}
                </span>
            </div>

            {/* Grid Overlay for aesthetics */}
            <div
                className="absolute inset-0 pointer-events-none opacity-20"
                style={{
                    backgroundImage: 'linear-gradient(#00ff41 1px, transparent 1px), linear-gradient(90deg, #00ff41 1px, transparent 1px)',
                    backgroundSize: '50px 50px'
                }}
            ></div>
        </div>
    );
}
