const { app, BrowserWindow, ipcMain, dialog, protocol } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let pythonProcess;

function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1200,
        height: 800,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            contextIsolation: true,
            nodeIntegration: false,
            webSecurity: false,
        },
        backgroundColor: '#0f172a',
        title: 'Pabrik Konten',
    });

    if (process.env.NODE_ENV === 'development') {
        mainWindow.loadURL('http://localhost:5179');
    } else {
        mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
    }
}

app.whenReady().then(() => {
    protocol.registerFileProtocol('media', (request, callback) => {
        const url = request.url.replace('media://', '');
        try {
            return callback(decodeURIComponent(url));
        } catch (error) {
            console.error(error);
        }
    });
    createWindow();
});

ipcMain.handle('select-video', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openFile'],
        filters: [{ name: 'Videos', extensions: ['mp4', 'mkv', 'avi', 'mov'] }]
    });
    return result.filePaths[0];
});

ipcMain.handle('select-audio', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openFile'],
        filters: [{ name: 'Audio', extensions: ['mp3', 'wav', 'm4a'] }]
    });
    return result.filePaths[0];
});

ipcMain.handle('select-image', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openFile'],
        filters: [{ name: 'Images', extensions: ['png', 'jpg', 'jpeg'] }]
    });
    return result.filePaths[0];
});

ipcMain.handle('select-transcript-file', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openFile'],
        filters: [{ name: 'Transcript Files', extensions: ['txt', 'srt'] }]
    });

    if (result.canceled || result.filePaths.length === 0) {
        return null;
    }

    const fs = require('fs');
    try {
        const content = fs.readFileSync(result.filePaths[0], 'utf-8');
        return content;
    } catch (e) {
        console.error("Gagal membaca file transkrip:", e);
        return null;
    }
});

ipcMain.handle('select-directory', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openDirectory']
    });
    return result.filePaths[0];
});

ipcMain.handle('save-video', async (event, { sourcePath, targetDir, fileName, metadata }) => {
    const fs = require('fs');
    const targetPath = path.join(targetDir, fileName);
    try {
        // Salin file Video
        fs.copyFileSync(sourcePath, targetPath);

        // Jika ada metadata, simpan ke file .txt dengan nama yang sama
        if (metadata) {
            const infoFileName = fileName.replace('.mp4', '_info.txt');
            const infoPath = path.join(targetDir, infoFileName);
            const infoContent = `JUDUL: ${metadata.title}\n\nDESKRIPSI:\n${metadata.description}\n\nNARASI LENGKAP:\n${metadata.narration}`;
            fs.writeFileSync(infoPath, infoContent, 'utf-8');
        }

        return { success: true, path: targetPath };
    } catch (e) {
        return { success: false, error: e.message };
    }
});

ipcMain.handle('generate-content', (event, data) => {
    // Execute Python Engine
    const enginePath = path.join(__dirname, '../engine/main.py');
    const tempDir = path.join(__dirname, '../temp_exports');
    if (!require('fs').existsSync(tempDir)) require('fs').mkdirSync(tempDir);

    const inputFilePath = path.join(tempDir, `input_${Date.now()}.json`);
    require('fs').writeFileSync(inputFilePath, JSON.stringify(data), 'utf-8');

    // Pass the file path instead of the raw JSON string to avoid ENAMETOOLONG on Windows
    pythonProcess = spawn('python', [enginePath, inputFilePath]);

    // Buffer untuk menangani data stdout yang terpotong antar chunk
    let stdoutBuffer = '';

    pythonProcess.stdout.on('data', (chunk) => {
        // Gabungkan chunk baru dengan sisa buffer sebelumnya
        stdoutBuffer += chunk.toString();

        // Pecah berdasarkan newline, proses setiap baris
        const lines = stdoutBuffer.split('\n');

        // Simpan baris terakhir (mungkin belum lengkap) ke buffer
        stdoutBuffer = lines.pop();

        for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) continue;

            console.log(`Python: ${trimmed}`);

            // Coba parse sebagai JSON
            try {
                const json = JSON.parse(trimmed);
                mainWindow.webContents.send('python-update', json);
            } catch (e) {
                // Bukan JSON (progress bar MoviePy, dll) - abaikan saja
            }
        }
    });

    // Ketika proses selesai, flush sisa buffer
    pythonProcess.stdout.on('end', () => {
        if (stdoutBuffer.trim()) {
            console.log(`Python: ${stdoutBuffer.trim()}`);
            try {
                const json = JSON.parse(stdoutBuffer.trim());
                mainWindow.webContents.send('python-update', json);
            } catch (e) {
                // Bukan JSON
            }
        }
        stdoutBuffer = '';
    });

    pythonProcess.stderr.on('data', (data) => {
        console.error(`Python Error: ${data.toString()}`);
    });

    return { status: 'started' };
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        if (pythonProcess) pythonProcess.kill();
        app.quit();
    }
});
