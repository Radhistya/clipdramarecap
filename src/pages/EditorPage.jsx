import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
    ArrowLeft, Save, Play, Pause, RotateCcw, 
    FastForward, Rewind, Scissors, Type, 
    Image as ImageIcon, Monitor, Music, Download, 
    ChevronRight, ChevronLeft, Plus, Trash2, 
    Maximize, Minimize, Move, Settings2, Maximize2, Loader2
} from 'lucide-react';
import DraggableOverlay from '../components/editor/DraggableOverlay';

const EditorPage = ({ 
    editingVideo, setEditingVideo, setCurrentTab, formatFileUrl, 
    handleSaveVideo, handleExport, status, isGenerating 
}) => {
    // 1. Core State
    const [isPlaying, setIsPlaying] = useState(false);
    const [currentTime, setCurrentTime] = useState(0);
    const [duration, setDuration] = useState(0);
    const [speed, setSpeed] = useState(1);
    const [volume, setVolume] = useState(100);
    const [orientation, setOrientation] = useState('original'); // 'original', '9:16', '16:9'
    const [videoTransform, setVideoTransform] = useState({ scale: 1, x: 0, y: 0 });
    
    // 2. Editing Assets State
    const [bgm, setBgm] = useState(null); // {path, volume, startTime}
    const [watermarks, setWatermarks] = useState([]); // [{id, type: 'image'|'text', content, x, y, scale}]
    const [selectedElementId, setSelectedElementId] = useState(null);
    const [subtitles, setSubtitles] = useState([]); // [{id, text, startTime, duration}]

    // 3. Refs for Preview Sync
    const videoRef = useRef(null);
    const bgmRef = useRef(null);

    if (!editingVideo) {
        return (
            <div className="h-full flex flex-col items-center justify-center gap-4">
                <p className="text-slate-400">Tidak ada video yang dipilih untuk diedit.</p>
                <button onClick={() => setCurrentTab('results')} className="text-violet-400 font-bold hover:underline">Kembali ke Hasil</button>
            </div>
        );
    }

    // Toggle Play/Pause for both Video and BGM
    const togglePlay = () => {
        if (!videoRef.current) return;
        if (videoRef.current.paused) {
            videoRef.current.play();
            if (bgmRef.current && bgm) bgmRef.current.play();
            setIsPlaying(true);
        } else {
            videoRef.current.pause();
            if (bgmRef.current) bgmRef.current.pause();
            setIsPlaying(false);
        }
    };

    // Sync BGM with Video Time
    const handleTimeUpdate = () => {
        if (!videoRef.current) return;
        setCurrentTime(videoRef.current.currentTime);
        if (bgmRef.current && bgm) {
            if (Math.abs(bgmRef.current.currentTime - videoRef.current.currentTime) > 0.3) {
                bgmRef.current.currentTime = videoRef.current.currentTime;
            }
        }
    };

    // --- Editor Actions ---
    const addText = () => {
        const id = Date.now();
        setWatermarks([...watermarks, { id, type: 'text', content: 'DOUBLE CLICK UNTUK EDIT', x: 20, y: 20, scale: 1 }]);
        setSelectedElementId(id);
    };

    const addLogo = async () => {
        if (!window.electronAPI) return;
        const path = await window.electronAPI.selectImage ? await window.electronAPI.selectImage() : await window.electronAPI.selectAudio(); // Fallback if selectImage not implemented
        if (path) {
            const id = Date.now();
            setWatermarks([...watermarks, { id, type: 'image', content: formatFileUrl(path), x: 40, y: 40, scale: 0.5 }]);
            setSelectedElementId(id);
        }
    };

    const updateElement = (id, updates) => {
        if (updates.delete) {
            setWatermarks(prev => prev.filter(w => w.id !== id));
            setSelectedElementId(null);
            return;
        }
        setWatermarks(prev => prev.map(w => w.id === id ? { ...w, ...updates } : w));
    };

    const handleSelectBGM = async () => {
        if (!window.electronAPI) return;
        const path = await window.electronAPI.selectAudio();
        if (path) {
            setBgm({ path, volume: 50 });
            if (bgmRef.current) {
                bgmRef.current.src = formatFileUrl(path);
                bgmRef.current.volume = 0.5;
            }
        }
    };

    const handleFinalExport = () => {
        const editConfig = {
            speed,
            orientation,
            watermarks,
            bgm,
        };
        handleExport(editConfig);
    };

    const updateVideoTransform = (id, updates) => {
        setVideoTransform(prev => ({ ...prev, ...updates }));
    };

    return (
        <div className="h-full flex flex-col bg-[#0a0f1c] text-white overflow-hidden">
            {/* Header / Top Bar */}
            <div className="h-16 border-b border-white/5 flex items-center justify-between px-6 bg-[#0f172a]/80 backdrop-blur-md z-30">
                <div className="flex items-center gap-4">
                    <button 
                        onClick={() => setCurrentTab('results')}
                        className="p-2 hover:bg-white/5 rounded-full transition-colors text-slate-400 hover:text-white"
                    >
                        <ArrowLeft size={20} />
                    </button>
                    <div>
                        <h1 className="text-sm font-black font-outfit uppercase tracking-wider leading-none">Editor Pro</h1>
                        <p className="text-[10px] text-slate-500 font-bold font-mono truncate max-w-[200px] mt-1">{editingVideo.title}</p>
                    </div>
                </div>

                <div className="flex items-center gap-3">
                    <div className="flex bg-slate-900 border border-white/5 rounded-lg p-1 mr-4">
                        <button 
                            onClick={() => setOrientation('16:9')}
                            className={`p-1.5 rounded-md transition-all ${orientation === '16:9' ? 'bg-violet-600 text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'}`}
                        >
                            <Monitor size={14} />
                        </button>
                        <button 
                            onClick={() => setOrientation('9:16')}
                            className={`p-1.5 rounded-md transition-all ${orientation === '9:16' ? 'bg-violet-600 text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'}`}
                        >
                            <div className="w-2.5 h-4 border-2 border-current rounded-[2px]" />
                        </button>
                    </div>
                    <button className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 px-4 py-2 rounded-lg text-xs font-bold transition-all border border-white/5">
                        <Download size={14} /> Draft
                    </button>
                    <button 
                        onClick={handleFinalExport}
                        disabled={isGenerating}
                        className="flex items-center gap-2 bg-gradient-to-r from-violet-600 to-indigo-600 px-6 py-2 rounded-lg text-xs font-black shadow-lg shadow-violet-500/20 hover:scale-105 transition-all disabled:opacity-50 disabled:grayscale"
                    >
                        {isGenerating ? <Loader2 className="animate-spin" size={14} /> : <Save size={14} />}
                        {isGenerating ? 'PROCESSING...' : 'EXPORT FINAL'}
                    </button>
                </div>
            </div>

            {/* Main Editor Area */}
            <div className="flex-1 flex overflow-hidden">
                {/* Left Panel: Tools */}
                <div className="w-80 border-r border-white/5 bg-[#0f172a]/50 flex flex-col">
                    <div className="flex border-b border-white/5 h-12">
                        <button className="flex-1 flex items-center justify-center gap-2 text-[10px] font-black uppercase tracking-widest text-violet-400 border-b-2 border-violet-500 bg-violet-500/5">
                            <Settings2 size={12} /> Transform
                        </button>
                        <button className="flex-1 flex items-center justify-center gap-2 text-[10px] font-black uppercase tracking-widest text-slate-500 hover:text-white transition-colors">
                            <ImageIcon size={12} /> Elements
                        </button>
                    </div>

                    <div className="flex-1 overflow-y-auto custom-scrollbar p-6 space-y-8">
                        {/* Speed Control */}
                        <div className="space-y-4">
                            <div className="flex items-center justify-between">
                                <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-2">
                                    <FastForward size={12} className="text-violet-400" /> Playback Speed
                                </label>
                                <span className="text-xs font-bold text-violet-400 bg-violet-400/10 px-2 py-0.5 rounded">{speed}x</span>
                            </div>
                            <div className="grid grid-cols-4 gap-2">
                                {[0.5, 1, 1.5, 2].map(s => (
                                    <button 
                                        key={s}
                                        onClick={() => { setSpeed(s); if(videoRef.current) videoRef.current.playbackRate = s; }}
                                        className={`py-2 text-[10px] font-bold rounded-lg border transition-all ${speed === s ? 'bg-violet-600 border-violet-500 text-white' : 'bg-slate-900 border-white/5 text-slate-500 hover:border-slate-700'}`}
                                    >
                                        {s}x
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Watermark Section */}
                        <div className="space-y-4 pt-8 border-t border-white/5">
                            <div className="flex items-center justify-between flex-wrap gap-2">
                                <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-2">
                                    <ImageIcon size={12} className="text-blue-400" /> Layer & Text
                                </label>
                                <div className="flex gap-1">
                                    <button onClick={addText} className="p-1 px-2 bg-slate-800 text-slate-300 text-[9px] font-black rounded border border-white/5 hover:bg-slate-700 transition-all flex items-center gap-1">
                                        <Plus size={10} /> +TEKS
                                    </button>
                                    <button onClick={addLogo} className="p-1 px-2 bg-blue-500/10 text-blue-400 text-[9px] font-black rounded border border-blue-500/20 hover:bg-blue-500/20 transition-all flex items-center gap-1">
                                        <Plus size={10} /> +LOGO
                                    </button>
                                </div>
                            </div>
                            <div className="space-y-2">
                                <p className="text-[10px] text-slate-600 italic leading-relaxed">Klik elemen di preview untuk mengaktifkan kontrol drag & resize.</p>
                            </div>
                        </div>

                        {/* Audio Overlays */}
                        <div className="space-y-4 pt-8 border-t border-white/5">
                             <div className="flex items-center justify-between">
                                <label className="text-[10px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-2">
                                    <Music size={12} className="text-orange-400" /> Custom BGM
                                </label>
                                {bgm && (
                                    <button 
                                        onClick={() => setBgm(null)}
                                        className="text-[10px] text-red-400 font-bold hover:underline"
                                    >
                                        Hapus
                                    </button>
                                )}
                            </div>
                            
                            {bgm ? (
                                <div className="bg-slate-900 border border-white/5 p-3 rounded-xl flex items-center gap-3">
                                    <div className="w-10 h-10 rounded-lg bg-orange-500/10 flex items-center justify-center">
                                        <Music size={16} className="text-orange-400" />
                                    </div>
                                    <div className="flex-1 overflow-hidden">
                                        <p className="text-[10px] font-bold truncate text-slate-300 uppercase tracking-widest">
                                            {bgm.path.split(/[\\/]/).pop()}
                                        </p>
                                        <div className="mt-1 flex items-center gap-2">
                                            <div className="flex-1 h-2 relative flex items-center pointer-events-auto">
                                                <input 
                                                    type="range" min="0" max="100" value={bgm.volume} 
                                                    onChange={(e) => {
                                                        const newVol = parseInt(e.target.value);
                                                        setBgm({...bgm, volume: newVol});
                                                        if (bgmRef.current) bgmRef.current.volume = newVol / 100;
                                                    }}
                                                    className="w-full h-1 bg-white/10 rounded-full appearance-none cursor-pointer [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:w-3 [&::-webkit-slider-thumb]:h-3 [&::-webkit-slider-thumb]:bg-orange-500 [&::-webkit-slider-thumb]:rounded-full relative z-50 pointer-events-auto"
                                                />
                                                <div className="absolute left-0 h-1 bg-orange-500 rounded-full pointer-events-none" style={{ width: `${bgm.volume}%` }} />
                                            </div>
                                            <span className="text-[9px] font-bold text-slate-500 w-6 text-right">{bgm.volume}%</span>
                                        </div>
                                    </div>
                                </div>
                            ) : (
                                <button 
                                    onClick={handleSelectBGM}
                                    className="w-full py-3 bg-slate-900 border border-dashed border-slate-700 rounded-xl flex flex-col items-center justify-center gap-1 hover:border-orange-500/50 hover:bg-slate-800 transition-all group"
                                >
                                    <Plus size={16} className="text-slate-500 group-hover:text-orange-400" />
                                    <span className="text-[9px] font-bold text-slate-600 group-hover:text-slate-400 uppercase tracking-widest">Select Audio File</span>
                                </button>
                            )}
                        </div>
                    </div>
                </div>

                {/* Right Panel: Preview Canvas */}
                <div className="flex-1 bg-black flex flex-col relative group/canvas overflow-hidden">
                    <div className="absolute inset-0 opacity-[0.03] pointer-events-none" style={{ backgroundImage: 'radial-gradient(circle, #fff 1px, transparent 1px)', backgroundSize: '30px 30px' }} />

                    <div className="flex-1 flex items-center justify-center p-12">
                        <div 
                            className={`relative bg-[#0a0f1c] shadow-[0_0_100px_rgba(0,0,0,0.5)] overflow-hidden transition-all duration-500 flex items-center justify-center ${
                                orientation === '9:16' ? 'aspect-[9/16] h-full' : 
                                orientation === '16:9' ? 'aspect-[16/9] w-full' : 
                                'h-full aspect-auto'
                            }`}
                            onClick={() => setSelectedElementId(null)}
                        >
                            <DraggableOverlay 
                                id="main-video"
                                x={videoTransform.x}
                                y={videoTransform.y}
                                scale={videoTransform.scale}
                                isSelected={selectedElementId === 'main-video'}
                                onSelect={setSelectedElementId}
                                onUpdate={updateVideoTransform}
                            >
                                <video 
                                    ref={videoRef}
                                    src={formatFileUrl(editingVideo.videoUrl)}
                                    className="max-w-[800px] object-contain pointer-events-none"
                                    onTimeUpdate={handleTimeUpdate}
                                    onLoadedMetadata={() => setDuration(videoRef.current.duration)}
                                />
                            </DraggableOverlay>

                            {/* Watermark Overlay Layer */}
                            <div className="absolute inset-0 pointer-events-none">
                                {watermarks.map(wm => (
                                    <DraggableOverlay 
                                        key={wm.id}
                                        id={wm.id}
                                        x={wm.x}
                                        y={wm.y}
                                        scale={wm.scale}
                                        isSelected={selectedElementId === wm.id}
                                        onSelect={setSelectedElementId}
                                        onUpdate={updateElement}
                                    >
                                        {wm.type === 'image' ? (
                                            <img src={wm.content} className="max-w-[200px]" draggable={false} />
                                        ) : (
                                            <input 
                                                className="bg-transparent text-white font-outfit font-black text-2xl outline-none text-center drop-shadow-[0_2px_4px_rgba(0,0,0,0.8)] border-none pointer-events-auto"
                                                value={wm.content}
                                                onChange={(e) => updateElement(wm.id, { content: e.target.value })}
                                                onClick={(e) => e.stopPropagation()}
                                                onMouseDown={(e) => e.stopPropagation()}
                                                draggable={false}
                                            />
                                        )}
                                    </DraggableOverlay>
                                ))}
                            </div>
                        </div>
                    </div>

                    {/* Timeline */}
                    <div className="h-32 bg-[#0f172a]/95 border-t border-white/5 backdrop-blur-md flex flex-col z-20">
                        <div className="w-full h-1 relative bg-white/5 cursor-pointer group/seek" onClick={(e) => {
                            const rect = e.currentTarget.getBoundingClientRect();
                            const pos = (e.clientX - rect.left) / rect.width;
                            videoRef.current.currentTime = pos * duration;
                        }}>
                             <div className="h-full bg-violet-600 transition-all" style={{ width: `${(currentTime / duration) * 100}%` }} />
                        </div>
                        
                        <div className="flex-1 flex items-center justify-between px-8">
                            <div className="flex items-center gap-6">
                                <button onClick={() => videoRef.current.currentTime -= 5} className="text-slate-400 hover:text-white transition-colors"><Rewind size={20} /></button>
                                <button onClick={togglePlay} className="w-14 h-14 rounded-full bg-white text-black flex items-center justify-center hover:scale-110 active:scale-95 transition-all shadow-xl">
                                    {isPlaying ? <Pause fill="currentColor" size={24} /> : <Play fill="currentColor" size={24} className="ml-1" />}
                                </button>
                                <button onClick={() => videoRef.current.currentTime += 5} className="text-slate-400 hover:text-white transition-colors"><FastForward size={20} /></button>
                            </div>

                            <div className="flex flex-col items-center">
                                <div className="text-2xl font-black font-mono tracking-tighter text-white">
                                    {Math.floor(currentTime / 60).toString().padStart(2, '0')}:
                                    {Math.floor(currentTime % 60).toString().padStart(2, '0')}.
                                    <span className="text-violet-500 text-lg">{(currentTime % 1).toFixed(2).split('.')[1]}</span>
                                </div>
                                <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Total: {Math.floor(duration/60)}:{Math.floor(duration%60).toString().padStart(2, '0')}</div>
                            </div>

                            <div className="flex items-center gap-4">
                                <button className="p-2 text-slate-400 hover:text-white transition-colors"><Maximize size={18} /></button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <audio ref={bgmRef} loop />
        </div>
    );
};

export default EditorPage;
