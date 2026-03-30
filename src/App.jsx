import React, { useState, useEffect, useRef } from 'react';
import Sidebar from './components/Sidebar';
import HomePage from './pages/HomePage';
import ResultsPage from './pages/ResultsPage';
import EditorPage from './pages/EditorPage';

const App = () => {
    const [currentTab, setCurrentTab] = useState('home');
    const [editingVideo, setEditingVideo] = useState(null);
    const [videoPath, setVideoPath] = useState('');
    const [bgmPath, setBgmPath] = useState('');
    const [sfxPath, setSfxPath] = useState('');
    const [transcript, setTranscript] = useState('');
    const [globalContext, setGlobalContext] = useState('');
    const [quantity, setQuantity] = useState(1);
    const [mode, setMode] = useState('short');
    const [aspectRatio, setAspectRatio] = useState('original');
    const [isGenerating, setIsGenerating] = useState(false);
    const [results, setResults] = useState([]);
    const [exportDir, setExportDir] = useState('');
    const [config, setConfig] = useState({
        provider: 'Gemini',
        aiToken: '',
        ttsProvider: 'edge-tts',
        elevenLabsToken: '',
        geminiToken: '',
        voice: 'id-ID-GadisNeural',
        speechInstruction: 'Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional.',
        lastSceneTimestamp: ''
    });
    const [status, setStatus] = useState('Ready to Generate');
    const [logs, setLogs] = useState([]);
    const [volumes, setVolumes] = useState({
        narration: 150,
        bgm: 30,
        video: 5
    });
    const logsEndRef = useRef(null);

    const addLog = (message, type = 'info') => {
        setLogs(prev => [...prev, { time: new Date().toLocaleTimeString(), message, type }]);
    };

    const formatFileUrl = (path) => {
        if (!path) return '';
        const normalized = path.replace(/\\/g, '/');
        if (normalized.startsWith('media://')) return normalized;
        const cleanPath = normalized.replace(/^\/+/, '');
        return `media://${cleanPath}`;
    };

    useEffect(() => {
        logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    useEffect(() => {
        if (window.electronAPI) {
            if (window.electronAPI.removeAllListeners) {
                window.electronAPI.removeAllListeners('python-update');
            }

            window.electronAPI.onPythonUpdate((update) => {
                if (update.status === 'progress') {
                    setStatus(update.message);
                    addLog(update.message, 'info');
                } else if (update.status === 'result') {
                    setResults(prev => {
                        const exists = prev.some(v => v.id === update.data.id);
                        if (exists) return prev;
                        return [...prev, { ...update.data, saved: false }];
                    });
                    addLog(`Klip '${update.data.title}' berhasil dibuat!`, 'success');
                } else if (update.status === 'complete') {
                    setIsGenerating(false);
                    setStatus('Success!');
                    addLog('Semua proses telah selesai dengan sukses.', 'success');
                } else if (update.status === 'error') {
                    setStatus(`Error: ${update.message}`);
                    setIsGenerating(false);
                    addLog(`ERROR: ${update.message}`, 'error');
                }
            });
        }
    }, []);

    const handleSelectVideo = async () => {
        try {
            if (!window.electronAPI) return;
            const path = await window.electronAPI.selectVideo();
            if (path) setVideoPath(path);
        } catch (error) {
            console.error(error);
        }
    };

    const handleSelectBgm = async () => {
        try {
            if (!window.electronAPI) return;
            const path = await window.electronAPI.selectAudio();
            if (path) setBgmPath(path);
        } catch (error) {
            console.error(error);
        }
    };

    const handleSelectSfx = async () => {
        try {
            if (!window.electronAPI) return;
            const path = await window.electronAPI.selectAudio(); // Reuse selectAudio channel from IPC
            if (path) setSfxPath(path);
        } catch (error) {
            console.error(error);
        }
    };

    const handleSelectTranscript = async () => {
        try {
            if (!window.electronAPI) return;
            const content = await window.electronAPI.selectTranscriptFile();
            if (content) setTranscript(content);
        } catch (error) {
            console.error(error);
        }
    };

    const handleSelectGlobalContext = async () => {
        try {
            if (!window.electronAPI) return;
            const content = await window.electronAPI.selectTranscriptFile();
            if (content) setGlobalContext(content);
        } catch (error) {
            console.error(error);
        }
    };

    const handleSelectDirectory = async () => {
        if (!window.electronAPI) return;
        const dir = await window.electronAPI.selectDirectory();
        if (dir) setExportDir(dir);
    };

    const handleSaveVideo = async (video) => {
        if (!exportDir) {
            alert('Silakan pilih Folder Output di halaman Home terlebih dahulu!');
            setCurrentTab('home');
            return;
        }
        const fileName = `Viral_Video_${video.id}_${Date.now()}.mp4`;
        const res = await window.electronAPI.saveVideo({
            sourcePath: video.videoUrl,
            targetDir: exportDir,
            fileName,
            metadata: {
                title: video.title,
                description: video.description,
                narration: video.narration
            }
        });
        if (res.success) {
            setResults(prev => prev.map(v => v.id === video.id ? { ...v, saved: true } : v));
        }
    };

    const handleExport = async (editConfig) => {
        if (isGenerating) return;

        setIsGenerating(true);
        setStatus('Starting Export...');
        setLogs(['[SYSTEM] Memulai proses ekspor editor...']);

        const inputData = {
            videoPath: editingVideo.videoUrl, // Original generated video
            mode: 'edit',
            exportDir: exportDir,
            editConfig: editConfig,
            config: config
        };

        const res = await window.electronAPI.runMain(inputData);

        if (res.success) {
            // Success log handled by Python output
        } else {
            setStatus('Error!');
            setLogs(prev => [...prev, `[ERROR] Gagal menjalankan proses editor: ${res.error}`]);
            setIsGenerating(false);
        }
    };

    const handleStartEdit = (video) => {
        setEditingVideo(video);
        setCurrentTab('editor');
    };

    const handleGenerate = () => {
        if (!videoPath || !transcript || !exportDir) {
            alert('Mohon pilih Video, masukkan Transkrip, dan pilih Folder Output terlebih dahulu!');
            return;
        }
        setResults([]);
        setLogs([]);
        addLog('Memulai Produksi Video...', 'info');
        setIsGenerating(true);
        window.electronAPI.generateContent({
            videoPath, bgmPath, sfxPath, transcript, globalContext, quantity, mode, aspectRatio, config, volumes
        });
    };

    const commonProps = {
        videoPath, setVideoPath, handleSelectVideo, formatFileUrl,
        bgmPath, setBgmPath, handleSelectBgm,
        sfxPath, setSfxPath, handleSelectSfx,
        transcript, setTranscript, handleSelectTranscript,
        globalContext, setGlobalContext, handleSelectGlobalContext,
        quantity, setQuantity,
        mode, setMode,
        aspectRatio, setAspectRatio,
        isGenerating, setIsGenerating,
        results, setResults,
        exportDir, setExportDir, handleSelectDirectory,
        config, setConfig,
        status, setStatus,
        logs, setLogs, logsEndRef,
        volumes, setVolumes,
        handleSaveVideo, handleGenerate, handleStartEdit, handleExport, setCurrentTab,
        editingVideo, setEditingVideo
    };

    return (
        <div className="flex h-screen w-screen bg-[#0f172a] text-white overflow-hidden font-sans">
            <Sidebar currentTab={currentTab} setCurrentTab={setCurrentTab} resultsCount={results.length} />

            <div className="flex-1 overflow-y-auto bg-slate-900 relative">
                <div className="absolute top-[-20%] right-[-10%] w-[50%] h-[50%] bg-violet-600/10 blur-[120px] rounded-full pointer-events-none"></div>

                {currentTab === 'home' && <HomePage {...commonProps} />}
                {currentTab === 'results' && <ResultsPage {...commonProps} />}
                {currentTab === 'editor' && <EditorPage {...commonProps} />}
            </div>
        </div>
    );
};

export default App;
