import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Database, FileVideo, PlayCircle, CheckCircle2, Download, Settings } from 'lucide-react';

const ResultsPage = ({ results, isGenerating, status, formatFileUrl, handleSaveVideo, exportDir, setCurrentTab, handleStartEdit }) => {
    return (
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} className="p-8 max-w-7xl mx-auto h-full flex flex-col">
            <div className="mb-8 p-6 bg-slate-800/40 border border-white/5 rounded-2xl flex justify-between items-center shadow-lg">
                <div>
                    <h2 className="text-3xl font-black font-outfit uppercase tracking-wider mb-1 flex items-center gap-3">
                        <Database className="text-violet-400" /> Hasil Klip
                    </h2>
                    <p className="text-slate-400 font-medium">Video pendek Anda dengan narasinya akan muncul dan tersimpan otomatis dari sini.</p>
                </div>
                <div className="text-right">
                    <p className="text-xs text-slate-500 font-bold uppercase tracking-widest mb-1">Folder Export</p>
                    <p className="text-xs text-green-400 bg-green-500/10 px-3 py-1 rounded-md border border-green-500/20 font-mono inline-block">
                        {exportDir || 'Pilih di tab Home'}
                    </p>
                </div>
            </div>

            {results.length === 0 && !isGenerating && (
                <div className="flex-1 flex flex-col items-center justify-center text-slate-500 mt-10">
                    <div className="w-24 h-24 rounded-full bg-slate-800 flex items-center justify-center mb-6 border border-slate-700 shadow-xl">
                        <FileVideo size={36} className="text-slate-600" />
                    </div>
                    <h3 className="text-2xl font-bold font-outfit text-slate-300">Belum ada mahakarya</h3>
                    <p className="mt-2 text-slate-400">Silakan isi form di tab Home untuk mulai membuat klip.</p>
                    <button onClick={() => setCurrentTab('home')} className="mt-8 px-8 py-3 bg-violet-600 hover:bg-violet-500 text-white rounded-full font-bold shadow-lg shadow-violet-500/20 transition-all flex items-center gap-2">
                        <PlayCircle size={18} /> Buat Video Sekarang
                    </button>
                </div>
            )}

            {isGenerating && results.length === 0 && (
                <div className="flex-1 flex flex-col items-center justify-center mt-10">
                    <div className="w-32 h-32 relative mb-8">
                        <div className="absolute inset-0 border-[6px] border-slate-800 rounded-full"></div>
                        <div className="absolute inset-0 border-[6px] border-transparent rounded-full border-t-violet-500 animate-spin"></div>
                        <div className="absolute inset-3 border-[4px] border-transparent rounded-full border-b-blue-500 animate-[spin_1.5s_linear_infinite_reverse]"></div>
                    </div>
                    <h3 className="text-3xl font-black font-outfit text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-blue-400 animate-pulse uppercase tracking-wider">Mesin Sedang Bekerja...</h3>
                    <p className="text-slate-400 mt-3 font-medium text-lg bg-slate-800/50 px-6 py-2 rounded-full border border-slate-700">{status}</p>
                </div>
            )}

            <div className="grid grid-cols-3 gap-6 pb-20 max-w-7xl mx-auto">
                <AnimatePresence>
                    {results.map((video) => (
                        <motion.div
                            initial={{ opacity: 0, scale: 0.9, y: 20 }}
                            animate={{ opacity: 1, scale: 1, y: 0 }}
                            key={video.id}
                            className="bg-slate-800/60 border border-slate-700/50 rounded-2xl overflow-hidden shadow-xl flex flex-col backdrop-blur-sm hover:border-violet-500/40 transition-all"
                        >
                            {/* Inline Video Player */}
                            <div className="aspect-[9/16] bg-black relative border-b border-slate-700 max-h-[450px]">
                                <video
                                    src={formatFileUrl(video.videoUrl)}
                                    className="w-full h-full object-contain"
                                    controls
                                />
                            </div>

                            {/* Card Body */}
                            <div className="p-4 flex flex-col flex-1 gap-2.5">
                                <h3 className="text-base font-black font-outfit text-transparent bg-clip-text bg-gradient-to-r from-yellow-300 to-amber-500 leading-tight line-clamp-2">{video.title}</h3>
                                <p className="text-xs text-slate-400 line-clamp-2">{video.description}</p>
                                
                                <div className="mt-auto pt-4 flex gap-2">
                                    <button
                                        onClick={() => handleStartEdit(video)}
                                        className="flex-1 py-3 rounded-xl text-xs font-bold bg-slate-700 hover:bg-slate-600 text-white transition-all flex items-center justify-center gap-2"
                                    >
                                        <Settings size={14} /> Edit Video
                                    </button>
                                    <button
                                        onClick={() => handleSaveVideo(video)}
                                        disabled={video.saved}
                                        className={`flex-1 py-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-2 ${video.saved ? 'bg-green-500/20 text-green-400 border border-green-500/20' : 'bg-violet-600 hover:bg-violet-500 text-white shadow-lg'}`}
                                    >
                                        {video.saved ? <CheckCircle2 size={14} /> : <Download size={14} />}
                                        {video.saved ? 'Selesai Disimpan' : 'Simpan ke Folder'}
                                    </button>
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </AnimatePresence>
            </div>
        </motion.div>
    );
};

export default ResultsPage;
