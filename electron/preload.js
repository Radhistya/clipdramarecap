const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
    selectVideo: () => ipcRenderer.invoke('select-video'),
    selectAudio: () => ipcRenderer.invoke('select-audio'),
    selectImage: () => ipcRenderer.invoke('select-image'),
    selectTranscriptFile: () => ipcRenderer.invoke('select-transcript-file'),
    selectDirectory: () => ipcRenderer.invoke('select-directory'),
    saveVideo: (data) => ipcRenderer.invoke('save-video', data),
    generateContent: (data) => ipcRenderer.invoke('generate-content', data),
    onPythonUpdate: (callback) => ipcRenderer.on('python-update', (_event, value) => callback(value)),
    removeAllListeners: (channel) => ipcRenderer.removeAllListeners(channel),
});
