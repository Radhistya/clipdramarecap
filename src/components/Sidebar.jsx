import React from 'react';
import { Home, Database, Film, Settings, Scissors } from 'lucide-react';

const Sidebar = ({ currentTab, setCurrentTab, resultsCount }) => {
    return (
        <div className="w-64 bg-[#0a0f1c] border-r border-slate-800 flex flex-col pt-8 shadow-2xl z-20">
            <div className="px-6 mb-8">
                <h1 className="text-2xl font-black font-outfit text-white tracking-wider flex items-center gap-2">
                    <Film className="text-violet-500" /> CLiPER
                </h1>
            </div>

            <nav className="flex-1 px-4 space-y-2">
                <button
                    onClick={() => setCurrentTab('home')}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl font-medium transition-all ${currentTab === 'home' ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/20' : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`}
                >
                    <Home size={20} /> Home
                </button>
                <button
                    onClick={() => setCurrentTab('results')}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl font-medium transition-all justify-between ${currentTab === 'results' ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/20' : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`}
                >
                    <span className="flex items-center gap-3"><Database size={20} /> Hasil Klip</span>
                    {resultsCount > 0 && <span className="bg-white/20 text-xs px-2 py-0.5 rounded-full">{resultsCount}</span>}
                </button>
                <button
                    onClick={() => setCurrentTab('editor')}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl font-medium transition-all ${currentTab === 'editor' ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/20' : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`}
                >
                    <Scissors size={20} /> Editor Video
                </button>
            </nav>

            <div className="p-6 mt-auto">
                <div className="flex items-center gap-2 text-slate-500 text-[10px] font-bold uppercase tracking-widest px-2">
                    <Settings size={12} /> v1.2.0 Stable
                </div>
            </div>
        </div>
    );
};

export default Sidebar;
