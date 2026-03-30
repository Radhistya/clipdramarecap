import React from 'react';
import { FileVideo, Upload, Mic2, PlayCircle, Download, FileText, Database, FolderOpen, CheckCircle2, Play, Loader2, Zap } from 'lucide-react';

const VideoInputSection = ({
    videoPath, handleSelectVideo, formatFileUrl,
    bgmPath, setBgmPath, handleSelectBgm,
    sfxPath, setSfxPath, handleSelectSfx,
    mode, globalContext, setGlobalContext, handleSelectGlobalContext,
    transcript, setTranscript, handleSelectTranscript,
    exportDir, handleSelectDirectory,
    handleGenerate, isGenerating
}) => {
    return (
        <div className="flex-[3] flex flex-col gap-6 overflow-y-auto pr-2 custom-scrollbar pb-10">
            {/* Pemilih Video */}
            <div className="bg-slate-800/60 p-6 rounded-2xl border border-white/5 flex flex-col gap-4 shadow-xl backdrop-blur-sm">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold flex items-center gap-2 font-outfit"><FileVideo size={20} className="text-violet-400" /> Sumber Video</h2>
                    <button onClick={handleSelectVideo} className="bg-white/5 hover:bg-white/10 px-4 py-2 border border-white/10 rounded-lg text-sm font-bold transition-all flex items-center gap-2">
                        Pilih File <Upload size={14} />
                    </button>
                </div>

                {videoPath ? (
                    <div className="max-h-[250px] bg-black rounded-xl overflow-hidden border border-white/10 relative shadow-inner">
                        <video src={formatFileUrl(videoPath)} controls className="w-full h-full object-contain" />
                    </div>
                ) : (
                    <div onClick={handleSelectVideo} className="aspect-video bg-slate-900/50 rounded-xl border-2 border-dashed border-slate-700 flex flex-col items-center justify-center cursor-pointer hover:border-violet-500 hover:bg-slate-800/70 transition-colors group">
                        <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                            <Upload size={28} className="text-slate-400 group-hover:text-violet-400" />
                        </div>
                        <span className="text-slate-400 font-medium">Klik untuk memilih file video utama</span>
                    </div>
                )}
            </div>

            {/* Pemilih BGM (Musik Latar) */}
            <div className="bg-slate-800/60 p-8 rounded-2xl border border-white/5 flex flex-col gap-4 shadow-xl backdrop-blur-sm">
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold flex items-center gap-2 font-outfit"><Mic2 size={20} className="text-orange-400" /> Musik Latar (BGM)</h2>
                    <div className="flex gap-2">
                        {bgmPath && (
                            <button onClick={() => setBgmPath('')} className="bg-red-500/10 hover:bg-red-500/20 px-3 py-2 border border-red-500/20 rounded-lg text-[10px] font-bold text-red-400 transition-all uppercase">
                                Hapus
                            </button>
                        )}
                        <button onClick={handleSelectBgm} className="bg-white/5 hover:bg-white/10 px-4 py-2 border border-white/10 rounded-lg text-sm font-bold transition-all flex items-center gap-2">
                            {bgmPath ? 'Ganti BGM' : 'Pilih BGM'} <Download size={14} />
                        </button>
                    </div>
                </div>
                {bgmPath && (
                    <div className="bg-orange-500/5 p-3 rounded-xl border border-orange-500/20 flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-orange-500/20 flex items-center justify-center">
                            <PlayCircle size={16} className="text-orange-400" />
                        </div>
                        <p className="text-xs text-orange-200 truncate font-mono">{bgmPath.split(/[\\/]/).pop()}</p>
                    </div>
                )}
            </div>

            {/* Pemilih SFX (Suara Efek Transisi) */}
            <div className="bg-slate-800/60 p-6 rounded-2xl border border-white/5 flex flex-col gap-4 shadow-xl backdrop-blur-sm relative overflow-hidden">
                <div className="absolute top-0 left-0 w-1 h-full bg-gradient-to-b from-yellow-400 to-amber-600"></div>
                <div className="flex items-center justify-between pl-3">
                    <div>
                        <h2 className="text-lg font-bold flex items-center gap-2 font-outfit"><Zap size={20} className="text-yellow-400" /> Sound Effect Transisi (SFX)</h2>
                        <p className="text-[10px] text-slate-400 mt-1">Sangat dianjurkan untuk nge-Bypass Deteksi Copyright (Contoh: Suara Swoosh, Glitch, Jedar)</p>
                    </div>
                    <div className="flex gap-2 shrink-0">
                        {sfxPath && (
                            <button onClick={() => setSfxPath('')} className="bg-red-500/10 hover:bg-red-500/20 px-3 py-2 border border-red-500/20 rounded-lg text-[10px] font-bold text-red-400 transition-all uppercase">
                                Hapus
                            </button>
                        )}
                        <button onClick={handleSelectSfx} className="bg-white/5 hover:bg-white/10 px-4 py-2 border border-white/10 rounded-lg text-xs font-bold transition-all flex items-center gap-2 text-yellow-100 hover:text-yellow-300">
                            {sfxPath ? 'Ganti SFX' : 'Pilih File SFX'} <Upload size={14} />
                        </button>
                    </div>
                </div>
                {sfxPath && (
                    <div className="bg-yellow-500/10 p-3 rounded-xl border border-yellow-500/20 flex items-center gap-3 ml-3">
                        <div className="w-6 h-6 rounded-full bg-yellow-500/20 flex items-center justify-center">
                            <Zap size={12} className="text-yellow-400" />
                        </div>
                        <p className="text-xs text-yellow-200 truncate font-mono">{sfxPath.split(/[\\/]/).pop()}</p>
                    </div>
                )}
            </div>

            {/* Input Transkrip */}
            <div className="bg-slate-800/60 p-6 rounded-2xl border border-white/5 flex-1 flex flex-col gap-3 shadow-xl backdrop-blur-sm min-h-[400px]">
                <div className="flex items-center justify-between my-5">
                    <h2 className="text-lg font-bold flex items-center gap-2 font-outfit"><FileText size={20} className="text-blue-400" /> Materi Narasi</h2>
                    <div className="flex gap-2">
                        <button onClick={() => { setTranscript(''); setGlobalContext(''); }} className="text-[10px] font-bold text-slate-500 hover:text-white uppercase tracking-widest transition-colors">Reset</button>
                    </div>
                </div>

                {mode === 'short' && (
                    <div className="flex flex-col gap-2 mb-2">
                        <div className="flex items-center justify-between">
                            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
                                <Database size={12} className="text-amber-400" /> Sinopsis / Konteks Global (Opsional)
                                <span className="text-[8px] bg-amber-500/10 text-amber-500 px-1.5 py-0.5 rounded uppercase ml-auto">Anti-Dubbing</span>
                            </label>
                            <button
                                onClick={handleSelectGlobalContext}
                                className="text-[9px] bg-white/5 hover:bg-white/10 px-2 py-1 rounded border border-white/10 text-slate-400 transition-all flex items-center gap-1"
                            >
                                <Upload size={10} /> Pilih SRT/Txt
                            </button>
                        </div>
                        <textarea
                            value={globalContext}
                            onChange={(e) => setGlobalContext(e.target.value)}
                            placeholder="Tempel sinopsis atau transkrip utuh film di sini agar AI faham konteks ceritanya..."
                            className="w-full h-24 bg-slate-900/50 border border-white/5 rounded-xl p-4 text-sm text-slate-300 focus:outline-none focus:border-amber-500/50 placeholder:text-slate-600 transition-all resize-none custom-scrollbar"
                        />
                    </div>
                )}

                <div className="flex flex-col gap-2 flex-1">
                    <div className="flex items-center justify-between">
                        <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
                            <FileText size={12} className="text-blue-400" /> Transkrip Bagian Ini (Script Video)
                        </label>
                        <button
                            onClick={handleSelectTranscript}
                            className="text-[9px] bg-blue-500/10 hover:bg-blue-500/20 px-2 py-1 rounded border border-blue-500/20 text-blue-400 transition-all flex items-center gap-1"
                        >
                            <Upload size={10} /> Pilih SRT/Txt
                        </button>
                    </div>
                    <textarea
                        value={transcript}
                        onChange={(e) => setTranscript(e.target.value)}
                        placeholder="Tempel transkrip percakapan atau teks yang ingin dijadikan video di sini..."
                        className="w-full flex-1 bg-slate-900/50 border border-white/5 rounded-xl p-4 text-sm text-slate-200 focus:outline-none focus:border-violet-500/50 placeholder:text-slate-600 transition-all resize-none custom-scrollbar"
                    />
                </div>
            </div>

            {/* Folder & Generate */}
            <div className="bg-slate-800/80 p-6 rounded-2xl border border-white/10 shadow-[0_-10px_40px_rgba(0,0,0,0.3)] flex flex-col gap-4 relative overflow-hidden">
                <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-violet-500 to-indigo-500"></div>
                <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold flex items-center gap-2 font-outfit"><FolderOpen size={20} className="text-green-400" /> Output Folder</h2>
                    <button onClick={handleSelectDirectory} className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm font-bold transition-all">
                        Ubah Folder
                    </button>
                </div>
                {exportDir ? (
                    <div className="bg-black/30 p-3 rounded-lg border border-green-500/20 flex items-center gap-3">
                        <CheckCircle2 size={18} className="text-green-500 flex-shrink-0" />
                        <p className="text-sm text-green-100 truncate font-mono">{exportDir}</p>
                    </div>
                ) : (
                    <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-3">
                        <p className="text-sm text-red-200 font-medium flex items-center gap-2">⚠️ Anda belum memilih folder tempat hasil video akan disimpan otomatis.</p>
                    </div>
                )}

                <button
                    onClick={handleGenerate}
                    disabled={isGenerating}
                    className={`w-full py-4 mt-2 rounded-xl font-black font-outfit text-xl shadow-2xl shrink-0 transition-all flex items-center justify-center gap-3 ${isGenerating ? 'bg-slate-800 text-slate-500 cursor-not-allowed' : 'bg-gradient-to-r from-violet-600 to-indigo-600 text-white hover:shadow-violet-500/30 hover:scale-[1.01]'}`}
                >
                    {isGenerating ? <Loader2 className="animate-spin" /> : <Play fill="currentColor" size={24} />}
                    {isGenerating ? 'MEMPROSES...' : (mode === 'full' ? 'MULAI REVIEW FILM' : 'MULAI GENERATE KLIP')}
                </button>
            </div>
        </div>
    );
};

export default VideoInputSection;
