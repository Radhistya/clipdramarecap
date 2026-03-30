import React from 'react';
import { Settings2, Loader2, CheckCircle2, Film, FileVideo, Settings, Mic2, PlayCircle, Database, PlayCircle as PlayCircleIcon, Download } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const SettingsPanel = ({
    status, isGenerating, mode, setMode, aspectRatio, setAspectRatio, config, setConfig, volumes, setVolumes, quantity, setQuantity, logs, logsEndRef, results, formatFileUrl, handleSaveVideo
}) => {
    return (
        <div className="flex-[2] flex flex-col gap-6 overflow-y-auto pr-2 custom-scrollbar pb-10">
            <div className="bg-slate-800/60 p-8 rounded-2xl border border-white/5 shadow-xl backdrop-blur-sm">
                {status !== 'Ready to Generate' && status !== 'Success!' && status !== 'All Done!' && (
                    <div className="bg-violet-600/10 p-5 rounded-xl border border-violet-500/20 mb-8 flex items-center gap-4 animate-in fade-in slide-in-from-top-4 duration-500">
                        <div className="w-12 h-12 rounded-full bg-violet-600/20 flex items-center justify-center flex-shrink-0 border border-violet-500/30 shadow-lg">
                            {isGenerating ? <Loader2 size={24} className="animate-spin text-violet-400" /> : <CheckCircle2 size={24} className="text-green-400" />}
                        </div>
                        <div>
                            <div className="text-[10px] font-bold text-violet-400 uppercase tracking-widest mb-1">Status Sistem</div>
                            <p className="text-sm text-white font-semibold leading-tight">{status}</p>
                        </div>
                    </div>
                )}

                <div className="flex items-center justify-center gap-5 border-b border-white/10 pb-6 mb-8">
                    {/* <div className="w-10 h-10 rounded-xl bg-violet-600/20 flex items-center text-center justify-center border border-violet-500/30 shadow-inner">
                        <Settings2 className="text-violet-400" size={20} />
                    </div> */}
                    <div>
                        <h2 className="text-xl font-black font-outfit tracking-wider text-center text-white">PENGATURAN MESIN</h2>
                        <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest text-center">Konfigurasi AI & Produksi</p>
                    </div>
                </div>

                <div className="space-y-12">
                    {/* Mode Selector */}
                    <div className="relative pt-4">
                        <div className="flex items-center gap-2 mb-4">
                            <div className="w-8 h-8 rounded-lg bg-violet-500/10 flex items-center justify-center border border-violet-500/20">
                                <Film size={16} className="text-violet-400" />
                            </div>
                            <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">Mode Produksi</h3>
                        </div>
                        <div className="pl-11 grid grid-cols-2 gap-3">
                            <button
                                onClick={() => setMode('short')}
                                className={`py-3 px-4 rounded-xl border text-sm font-bold transition-all ${mode === 'short' ? 'bg-violet-600 border-violet-500 text-white shadow-lg' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Short Clips (Parts)
                            </button>
                            <button
                                onClick={() => setMode('treasure')}
                                className={`py-3 px-4 rounded-xl border text-sm font-bold transition-all ${mode === 'treasure' ? 'bg-violet-600 border-violet-500 text-white shadow-lg' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Treasure Clips (Viral)
                            </button>
                            <button
                                onClick={() => setMode('full')}
                                className={`py-3 px-4 rounded-xl border text-sm font-bold transition-all col-span-2 ${mode === 'full' ? 'bg-violet-600 border-violet-500 text-white shadow-lg' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Full Movie Review
                            </button>
                        </div>
                        {mode === 'full' && (
                            <div className="mt-3 ml-11 p-3 bg-violet-600/10 border border-violet-500/20 rounded-lg">
                                <p className="text-[11px] text-violet-300 leading-relaxed font-medium">
                                    ✨ <strong>Mode Recap:</strong> Membuat 1 video review utuh. Visual berganti setiap 5 detik (Copyright Safe) sesuai narasi cerita.
                                </p>
                            </div>
                        )}
                        {mode === 'treasure' && (
                            <div className="mt-3 ml-11 p-3 bg-indigo-600/10 border border-indigo-500/20 rounded-lg">
                                <p className="text-[11px] text-indigo-300 leading-relaxed font-medium">
                                    💎 <strong>Mode Treasure:</strong> Mencari momen 'Harta Karun' (Klimaks) dan menambahkan Narasi Penasaran (Hook) di awal video. Cocok untuk Viral Shorts.
                                </p>
                            </div>
                        )}
                    </div>

                    {/* NEW: Last Scene Timestamp - Only for Full Mode */}
                    {mode === 'full' && (
                        <div className="relative pt-8 border-t border-white/10">
                            <div className="flex items-center gap-2 mb-4">
                                <div className="w-8 h-8 rounded-lg bg-amber-500/10 flex items-center justify-center border border-amber-500/20">
                                    <PlayCircle size={16} className="text-amber-400" />
                                </div>
                                <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">Adegan Penutup (Smart Capture)</h3>
                            </div>
                            <div className="pl-10 space-y-4">
                                <div className="bg-slate-900/40 p-5 rounded-xl border border-white/5 group focus-within:border-amber-500/40 transition-all">
                                    <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-2 block group-focus-within:text-amber-400 transition-colors">Timestamp Adegan Terakhir</label>
                                    <input
                                        type="text"
                                        value={config.lastSceneTimestamp}
                                        onChange={e => setConfig({ ...config, lastSceneTimestamp: e.target.value })}
                                        placeholder="Contoh: 02:05:00 atau 120.5"
                                        className="w-full bg-slate-950/50 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-amber-500/50 text-white font-mono placeholder:text-slate-700 focus:outline-none focus:ring-1 focus:ring-amber-500/20 transition-all"
                                    />
                                    <p className="text-[10px] text-slate-500 mt-3 leading-relaxed">
                                        Kosongkan untuk otomatis <strong>(5 detik dari akhir)</strong>. Gunakan format waktu untuk momen spesifik yang ingin dijadikan latar belakang penutup.
                                    </p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Aspect Ratio Selector */}
                    <div className="relative pt-12 border-t border-white/20">
                        <div className="flex items-center gap-2 mb-4">
                            <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20">
                                <FileVideo size={16} className="text-indigo-400" />
                            </div>
                            <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">Format Video (Aspect Ratio)</h3>
                        </div>
                        <div className="pl-11 grid grid-cols-3 gap-3">
                            <button
                                onClick={() => setAspectRatio('original')}
                                className={`py-2 px-3 rounded-lg border text-[11px] font-bold transition-all ${aspectRatio === 'original' ? 'bg-indigo-600 border-indigo-500 text-white shadow-md' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Original
                            </button>
                            <button
                                onClick={() => setAspectRatio('9:16')}
                                className={`py-2 px-3 rounded-lg border text-[11px] font-bold transition-all ${aspectRatio === '9:16' ? 'bg-indigo-600 border-indigo-500 text-white shadow-md' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Portrait (9:16)
                            </button>
                            <button
                                onClick={() => setAspectRatio('16:9')}
                                className={`py-2 px-3 rounded-lg border text-[11px] font-bold transition-all ${aspectRatio === '16:9' ? 'bg-indigo-600 border-indigo-500 text-white shadow-md' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-500'}`}
                            >
                                Landscape (16:9)
                            </button>
                        </div>
                    </div>

                    {/* AI Provider Section */}
                    <div className="relative pt-12 border-t border-white/20">
                        <div className="flex items-center gap-2 mb-4">
                            <div className="w-8 h-8 rounded-lg bg-blue-500/10 flex items-center justify-center border border-blue-500/20">
                                <Settings size={16} className="text-blue-400" />
                            </div>
                            <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">AI Scripting (Penulis)</h3>
                        </div>
                        <div className="pl-11 space-y-4">
                            <div>
                                <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Pilih AI Model</label>
                                <select
                                    value={config.provider}
                                    onChange={e => setConfig({ ...config, provider: e.target.value })}
                                    className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-medium"
                                >
                                    <option value="Gemini">Gemini (Google) - Rekomendasi</option>
                                    <option value="Groq">Groq (Mixtral) - Tercepat</option>
                                    <option value="OpenAI">OpenAI (GPT-4) - Terpintar</option>
                                </select>
                            </div>
                            <div>
                                <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">API Key ({config.provider})</label>
                                <input
                                    type="password"
                                    value={config.aiToken}
                                    onChange={e => setConfig({ ...config, aiToken: e.target.value })}
                                    placeholder="Masukkan API Key Anda..."
                                    className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                />
                            </div>
                        </div>
                    </div>

                    {/* TTS Voice Section */}
                    <div className="relative pt-12 border-t border-white/20">
                        <div className="flex items-center gap-2 mb-4">
                            <div className="w-8 h-8 rounded-lg bg-orange-500/10 flex items-center justify-center border border-orange-500/20">
                                <Mic2 size={16} className="text-orange-400" />
                            </div>
                            <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">AI Voice (Narator)</h3>
                        </div>
                        <div className="pl-11 space-y-4">
                            <div>
                                <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">TTS Provider</label>
                                <select
                                    value={config.ttsProvider}
                                    onChange={e => {
                                        const newProvider = e.target.value;
                                        setConfig({
                                            ...config,
                                            ttsProvider: newProvider,
                                            voice: newProvider === 'edge-tts' ? 'id-ID-GadisNeural' :
                                                newProvider === 'gemini' ? 'Zephyr' : 
                                                newProvider === 'murf' ? 'Juliet' : 'jBpfuIE2acCO8z3wKNLl'
                                        });
                                    }}
                                    className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-medium"
                                >
                                    <option value="edge-tts">Edge TTS (Gratis - Tanpa API Key)</option>
                                    <option value="gemini">Gemini TTS (Generative Audio - Canggih)</option>
                                    <option value="murf">Murf AI (Gen2 - Studio Quality)</option>
                                    <option value="elevenlabs">ElevenLabs (Premium - Butuh API Key)</option>
                                </select>
                            </div>

                            {config.ttsProvider === 'edge-tts' && (
                                <div className="bg-green-500/5 border border-green-500/20 rounded-xl p-4">
                                    <div className="flex items-center gap-2 mb-1">
                                        <CheckCircle2 size={14} className="text-green-400" />
                                        <span className="text-xs font-bold text-green-300">Siap Digunakan — Tanpa Token!</span>
                                    </div>
                                    <p className="text-[11px] text-slate-400 leading-snug">
                                        Voice: <span className="text-white font-mono font-bold">id-ID-GadisNeural</span> (Perempuan Indonesia)
                                    </p>
                                </div>
                            )}

                            {config.ttsProvider === 'elevenlabs' && (
                                <>
                                    <div>
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">API Key ElevenLabs</label>
                                        <input
                                            type="password"
                                            value={config.elevenLabsToken}
                                            onChange={e => setConfig({ ...config, elevenLabsToken: e.target.value })}
                                            placeholder="Masukkan API Key ElevenLabs..."
                                            className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Voice ID Narator</label>
                                        <input
                                            type="text"
                                            value={config.voice}
                                            onChange={e => setConfig({ ...config, voice: e.target.value })}
                                            placeholder="Contoh: jBpfuIE2acCO8z3wKNLl"
                                            className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                        />
                                    </div>
                                </>
                            )}

                            {config.ttsProvider === 'murf' && (
                                <>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div>
                                            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Model Murf</label>
                                            <select
                                                value={config.murfModel || 'Gen2'}
                                                onChange={e => {
                                                    const model = e.target.value;
                                                    setConfig({ 
                                                        ...config, 
                                                        murfModel: model,
                                                        voice: model === 'FALCON' ? 'Hazel' : 'Juliet'
                                                    });
                                                }}
                                                className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-medium"
                                            >
                                                <option value="Gen2">Gen2 (Ultra Realistic)</option>
                                                <option value="FALCON">FALCON (High Speed API)</option>
                                            </select>
                                        </div>
                                        <div>
                                            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Style</label>
                                            <input
                                                type="text"
                                                value={config.murfStyle || 'Narration'}
                                                onChange={e => setConfig({ ...config, murfStyle: e.target.value })}
                                                placeholder="Narration, Promo, dll"
                                                className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                            />
                                        </div>
                                    </div>
                                    <div className="mt-4">
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">API Key Murf AI</label>
                                        <input
                                            type="password"
                                            value={config.murfToken}
                                            onChange={e => setConfig({ ...config, murfToken: e.target.value })}
                                            placeholder="Masukkan API Key Murf..."
                                            className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                        />
                                    </div>
                                    <div className="grid grid-cols-2 gap-3 mt-4">
                                        <div>
                                            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Voice ID</label>
                                            <input
                                                type="text"
                                                value={config.voice}
                                                onChange={e => setConfig({ ...config, voice: e.target.value })}
                                                placeholder="Contoh: Juliet / Hazel"
                                                className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                            />
                                        </div>
                                        <div>
                                            <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Locale</label>
                                            <input
                                                type="text"
                                                value={config.murfLocale || 'id-ID'}
                                                onChange={e => setConfig({ ...config, murfLocale: e.target.value })}
                                                className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                            />
                                        </div>
                                    </div>
                                </>
                            )}

                            {config.ttsProvider === 'gemini' && (
                                <>
                                    <div>
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">API Key Gemini (Generative Audio)</label>
                                        <input
                                            type="password"
                                            value={config.geminiToken}
                                            onChange={e => setConfig({ ...config, geminiToken: e.target.value })}
                                            placeholder="Masukkan API Key Gemini (Opsional jika AI Provider juga Gemini)..."
                                            className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-mono"
                                        />
                                    </div>
                                    <div>
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Nama Suara (Speaker Name)</label>
                                        <select
                                            value={config.voice}
                                            onChange={e => setConfig({ ...config, voice: e.target.value })}
                                            className="w-full bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-white font-medium"
                                        >
                                            <option value="Zephyr">Zephyr (Warm & Welcoming)</option>
                                            <option value="Puck">Puck (Cheerful & Energetic)</option>
                                            <option value="Charon">Charon (Deep & Professional)</option>
                                            <option value="Kore">Kore (Sharp & Clear)</option>
                                            <option value="Fenrir">Fenrir (Strong & Narrative)</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label className="text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-1.5 block">Instruksi Suara (Speech Instruction)</label>
                                        <textarea
                                            value={config.speechInstruction}
                                            onChange={e => setConfig({ ...config, speechInstruction: e.target.value })}
                                            placeholder="Contoh: Read aloud in a warm, welcoming tone..."
                                            className="w-full h-20 bg-slate-900 border border-slate-700/50 rounded-lg p-3 text-sm focus:border-violet-500 text-slate-300 resize-none"
                                        />
                                        <p className="text-[9px] text-slate-500 mt-1.5 leading-snug">
                                            Berikan instruksi gaya bicara (Tone, Speed, Emotion) untuk Narator Gemini.
                                        </p>
                                    </div>
                                </>
                            )}
                        </div>
                    </div>

                    {/* Audio Volume Controls */}
                    <div className="relative pt-12 border-t border-white/20">
                        <div className="flex items-center gap-2 mb-4">
                            <div className="w-8 h-8 rounded-lg bg-red-500/10 flex items-center justify-center border border-red-500/20">
                                <Mic2 size={16} className="text-red-400" />
                            </div>
                            <h3 className="font-bold text-sm text-slate-200 uppercase tracking-wide">Kontrol Suara</h3>
                        </div>
                        <div className="pl-11 space-y-4">
                            {/* Narration Volume */}
                            <div className="bg-slate-900/50 p-3 rounded-xl border border-slate-700/50">
                                <div className="flex justify-between items-center mb-1.5">
                                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Volume Narasi</label>
                                    <span className="text-xs font-bold text-violet-400">{volumes.narration}%</span>
                                </div>
                                <input
                                    type="range" min="0" max="200"
                                    value={volumes.narration}
                                    onChange={e => setVolumes({ ...volumes, narration: parseInt(e.target.value) })}
                                    className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-violet-500"
                                />
                            </div>
                            {/* BGM Volume */}
                            <div className="bg-slate-800/60 p-3 rounded-xl border border-white/5">
                                <div className="flex justify-between items-center mb-1.5">
                                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Volume BGM (Musik)</label>
                                    <span className="text-xs font-bold text-orange-400">{volumes.bgm}%</span>
                                </div>
                                <input
                                    type="range" min="0" max="100"
                                    value={volumes.bgm}
                                    onChange={e => setVolumes({ ...volumes, bgm: parseInt(e.target.value) })}
                                    className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-orange-500"
                                />
                            </div>
                            {/* Video Volume */}
                            <div className="bg-slate-900/50 p-3 rounded-xl border border-slate-700/50">
                                <div className="flex justify-between items-center mb-1.5">
                                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Volume Video Asli</label>
                                    <span className="text-xs font-bold text-blue-400">{volumes.video}%</span>
                                </div>
                                <input
                                    type="range" min="0" max="100"
                                    value={volumes.video}
                                    onChange={e => setVolumes({ ...volumes, video: parseInt(e.target.value) })}
                                    className="w-full h-1.5 bg-slate-900 rounded-lg appearance-none cursor-pointer accent-blue-500"
                                />
                            </div>
                        </div>
                    </div>

                    {/* Quantity Section - Only for Short Mode */}
                    { (mode === 'short' || mode === 'treasure') && (
                        <div className="relative pt-6 border-t border-white/5">
                            <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-700">
                                <div className="flex justify-between items-center mb-3">
                                    <label className="text-sm font-bold text-slate-200 uppercase tracking-wider">
                                        Jumlah Potongan Output
                                    </label>
                                    <span className="text-violet-300 font-bold font-outfit text-xl bg-violet-600/20 px-3 py-1 rounded-lg border border-violet-500/20">{quantity} Klip</span>
                                </div>
                                <input
                                    type="range" min="1" max="6"
                                    value={quantity}
                                    onChange={e => setQuantity(e.target.value)}
                                    className="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-violet-500 mt-2"
                                />
                                <div className="flex justify-between text-xs text-slate-500 mt-2 font-mono font-bold px-1">
                                    <span>1</span><span>2</span><span>3</span><span>4</span><span>5</span><span>6 Klip</span>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Terminal Log Console */}
                    <div className="relative pt-6 border-t border-white/5 flex-1 flex flex-col">
                        <h3 className="font-semibold text-slate-200 mb-3 flex items-center gap-2 font-outfit">
                            <Database size={16} className="text-violet-400" /> System Logs (Live)
                        </h3>
                        <div className="bg-black/80 rounded-xl border border-slate-700/50 p-4 font-mono text-[11px] h-[180px] overflow-y-auto w-full custom-scrollbar flex flex-col shadow-inner relative">
                            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-violet-500/20 to-transparent"></div>
                            {logs.length === 0 ? (
                                <div className="flex-1 flex items-center justify-center text-slate-600 italic">
                                    [ Menunggu aktivitas... Log terminal akan muncul di sini saat proses berjalan. ]
                                </div>
                            ) : (
                                <div className="space-y-1.5 pb-2">
                                    {logs.map((log, index) => (
                                        <div key={index} className="flex items-start gap-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
                                            <span className="text-slate-500/70 shrink-0">[{log.time}]</span>
                                            <span className={`${log.type === 'error' ? 'text-red-400 font-bold' :
                                                log.type === 'success' ? 'text-green-400 font-bold' : 'text-slate-300'
                                                } break-words leading-relaxed`}>
                                                &gt; {log.message}
                                            </span>
                                        </div>
                                    ))}
                                    <div ref={logsEndRef} />
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Live Preview Generasi (Muncul Satu per Satu) */}
                    {results.length > 0 && (
                        <div className="relative pt-6 border-t border-white/5 flex flex-col gap-4">
                            <h3 className="font-semibold text-slate-200 flex items-center justify-between gap-2 font-outfit text-sm">
                                <span className="flex items-center gap-2"><CheckCircle2 size={16} className="text-green-400" /> Preview Hasil</span>
                                <span className="text-[10px] bg-slate-800 px-2 py-0.5 rounded text-slate-400 font-mono">{results.length} Klip</span>
                            </h3>
                            <div className="grid grid-cols-3 gap-3">
                                {results.map((video) => (
                                    <motion.div
                                        initial={{ opacity: 0, scale: 0.9 }}
                                        animate={{ opacity: 1, scale: 1 }}
                                        key={`mini-${video.id}`}
                                        className="bg-slate-800/80 rounded-xl overflow-hidden border border-slate-700/50 flex flex-col group hover:border-violet-500 transition-all shadow-lg"
                                    >
                                        <div className="aspect-[9/16] bg-black relative cursor-pointer overflow-hidden"
                                            onClick={() => {
                                                const v = document.getElementById(`vid-${video.id}`);
                                                if (v) { if (v.paused) v.play(); else v.pause(); }
                                            }}
                                        >
                                            <video src={formatFileUrl(video.videoUrl)} className="w-full h-full object-cover" id={`vid-${video.id}`} />
                                            <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 to-transparent p-2">
                                                <div className="text-[9px] text-white font-bold truncate">{video.title}</div>
                                            </div>
                                            <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                                <PlayCircleIcon size={24} className="text-white drop-shadow-lg" />
                                            </div>
                                        </div>
                                        <button
                                            onClick={() => handleSaveVideo(video)}
                                            disabled={video.saved}
                                            className={`w-full py-2 text-[10px] font-black uppercase tracking-wider transition-all flex items-center justify-center gap-1 ${video.saved ? 'bg-green-500/20 text-green-400' : 'bg-violet-600 hover:bg-violet-500 text-white'}`}
                                        >
                                            {video.saved ? <CheckCircle2 size={10} /> : <Download size={10} />}
                                            {video.saved ? 'Saved' : 'Save'}
                                        </button>
                                    </motion.div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default SettingsPanel;
