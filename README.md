# 🎬 Cliper (Cinematic Recap Engine)

Cliper adalah sistem **Otomatisasi Recap Film Sinematik** dengan tingkat profesional yang menggabungkan integrasi AI (*Artificial Intelligence*) dan *Engine Rendering* Python yang sangat presisi. 

Tujuan utama sistem ini adalah mengambil video mentah sebuah film berserta transkrip subtitle-nya (SRT), lalu mereduksinya menjadi skrip cerita yang mengalir, menceritakannya menggunakan pengisi suara AI (Text-To-Speech), dan merendernya otomatis menjadi video ringkasan (Recap) siap tayang lengkap dengan efek transisi, BGM, dan *Sound Effect* (SFX).

Capaian (*Masterpiece*) terbesar dari Cliper terletak pada sistem algoritma **Hardcore Anti-Copyright** yang didesain secara arsitektural untuk menembus dan **melakukan bypass terhadap detektor hak cipta (Content ID) YouTube** secara organik.

---

## ⚡ Fitur Utama (Core Features)

### 1. 🛡️ Advanced Anti-Copyright Matrix
Sistem rendering ini didesain sepenuhnya tidak untuk sekadar menggabungkan gambar, melainkan untuk melakukan *Micro-Chopping* dan pembiasan *Audio-Visual Fingerprint* yang akan membuat alat pemindai hak cipta bot kewalahan.

*   **Logika Montage Dinamis (V-V-V-C):** Memaksa AI untuk membangun struktur 3 visual (Video B-roll 3-5 detik) dan 1 adegan dialog asli klimaks (10 Detik) secara berpola.
*   **Time-Skip Jump-Cuts:** Antar adegan visual B-roll tidak mengalir nyambung layaknya rel kereta. Sistem memaksakan lompatan detik film sejauh 4-5 detik ke depan antar adegan potong. 
*   **1-Second Blank Interruption:** Di bagian rentetan isi (Body Recap), setiap kali narator selesai membicarakan satu titik kejadian (setiap berganti segmen V1 ke V2, V2 ke V3, dsb), video akan menjatuhkan **Layar Murni Hitam Bisu selama 1.0 Detik**. Langkah ini merusak deteksi *Pattern* frame visual secara massal.
*   **Original Clip Micro-Chopping:** Memutar adegan dialog nyata dari film berbahaya bagi copyright. Cliper melewatinya dengan membiarkan klip dialog tayang 5 detik, **langsung memecahnya secara fisik dengan Layar Hitam & Letupan Efek Suara (SFX)**, dan menyambungnya lagi dengan sisa 5 detik aslinya. Suara dialog pun turut dibisukan sesaat.
*   **Audio Ducking Otomatis:** Menurunkan volume Musik Latar (BGM) menjadi 10% tepat saat dialog tokoh di *Original Clip* dimainkan, agar fokus suara utama tidak beradu.

### 2. 🤖 AI Storyboard Prompting
Ditenagai oleh penyedia LLM tangguh (Gemini, OpenAI, Groq), sistem ini bertindak layaknya "Sutradara". Ia tidak sekadar meringkas, melainkan dituntut menulis Narasi "Third-Person" berdasarkan timestamp visual, sekaligus menghitung lompatan detik Jump-Cut dan durasi segmen hingga koma terkecil secara matematis dalam bentuk respon JSON utuh. 
Mendukung mode pembuatan: **Full Movie Recap**, **Shorts/Reels Part**, dan mode **Viral Treasure Hooks**.

### 3. 🎙️ Stabilizer Audio TTS
Mensinkronisasikan Teks Narator dan Video bukan hal mudah dalam penggabungan FFmpeg. 
*   **Apad Padding Sync**: Python engine memaksakan durasi audio TTS menjadi sama persis akurasinya dengan durasi file pecahan videonya menggunakan filter padding `-af apad`, sehingga mustahil rekaman suara tertinggal (*drifting/desync*) bahkan dalam render video berdurasai 3 jam sekalipun.
*   **Safe-Format Converter**: Mencegah *bug* "Suara Chipmunk" khas library MoviePy saat menelan format SFX bertipe *Variable Bit Rate* (VBR) dengan me-*re-encode* SFX ke gelombang murni PCM WAV 44.1kHz stereo sebelum dirender.

---

## 🏗️ Struktur Arsitektur (Tech Stack)

Cliper dibangun menggunakan pondasi Desktop Backend konvensional:
*   **Frontend (GUI)**: React.js + Vite, TailwindCSS, diwadahi oleh kontainer *Electron* untuk performa aplikasi desktop.
*   **Backend / Engine**: Python murni.
*   **Processing Core**: `MoviePy` (Manipulasi Array Piksel Visual) dan `FFmpeg` (Muxing, Master Audio Concat, dan Heavy Codec Rendering multithread). 
*   **AI Integration**: Pustaka eksternal `google-generativeai`, `groq`, dan `azure-ai-inference`.
*   **Suara (TTS)**: Pustaka Edge-TTS.

### Direktori Kunci
*   `/engine/ai_service.py`: Logika "Otak" Prompt dan Parsing jawaban AI.
*   `/engine/processor_recap.py`: Logika perakitan video (Renderer) untuk mode sinematik pelindung hak cipta.
*   `/engine/processor_short.py` & `processor_treasure.py`: Renderer video potong pendek.

---

## 🚀 Instalasi & Cara Menjalankan (Installation)

### Prasyarat
Sistem wajib memiliki paket berikut untuk terinstal di skala *Environment Variables* OS Anda:
1.  **Python 3.9+**
2.  **Node.js & npm** (Untuk build antarmuka)
3.  **FFmpeg** (Ini harus di-install secara native dan bisa diakses via *Command Prompt*, wajib untuk `moviepy` jalurnya).

### Menjalankan Engine Backend (Python)
1. Buka folder root. Masuk ke direktori engine:
   ```bash
   cd engine
   ```
2. Instal library python yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server lokal engine:
   ```bash
   python main.py
   ```

### Menjalankan Frontend (React/Electron UI)
1. Buka terminal baru di root folder (sejajar dengan `/src`).
2. Instal depedensi Javascript:
   ```bash
   npm install
   ```
3. Mulai development server:
   ```bash
   npm run dev
   ```

---

## 🎥 Panduan Logika Rendisi (Workflow Example)

Jika Anda memberikan instruksi kepada **Cliper** untuk mengerjakan satu file video:

1.  **Fase Analisis (AI Service)**:
    File `SRT` (Subtitle) dicincang ke format ringkas (hemat char), dibungkus bersama aturan *Jump-Cut*, dan dikirim ke LLM. LLM membalas dengan struktur Array Teks Narasi & Timestamp presisi.
2.  **Fase Sulih Suara (Audio Gen)**:
    Teks dari LLM dibacakan oleh mesin *Text-To-Speech*, dihasilkan dan dipotong rata menjadi ratusan file `.wav` berurutan.
3.  **Fase Operasi Visual (Processor Base)**:
    Klip video asli dibelah berdasarkan detak timestamp. `processor_recap.py` bertugas meng-infus *Transisi Hitam, Kilat Putih, efek Ken Burns, dan SFX* pada titik potong tertentu.
4.  **Fase Curing / Batch Encode**:
    Menghindari habisnya RAM (Memory RAM Leak akibat MoviePy), kumpulan file disetorkan dalam paket *Batch* (per 30 segmen) untuk di-encode sementara ke `.mp4` polos oleh FFmpeg.
5.  **Fase Final (Mastering Mix)**:
    FFmpeg menggabungkan seluruh *Batch MP4*, lalu me- *muxing* pita kaset suaranya (Dialog Bebas Bisu + Narator AI + SFX Transisi + BGM dengan fitur *ducking*). Dan, `Final_recap.mp4` tercipta!

---
*Dikembangkan secara epik oleh Engineer AI untuk Dominasi Sistem.* 💀
