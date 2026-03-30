import os
import json
import google.generativeai as genai
from azure.ai.inference import ChatCompletionsClient
from azure.core.credentials import AzureKeyCredential
from groq import Groq
import re

class AIService:
    def __init__(self, provider, api_key):
        self.provider = provider
        self.api_key = api_key

    def generate_storyboards(self, transcript, count, mode="short", global_context=""):
        # Clean SRT format to reduce token usage
        transcript = self._clean_srt(transcript)
        
        if mode == "full":
            # FIX: Jangan truncate untuk full recap — multi-pass chunking di dalam
            # _generate_full_review sudah menangani transkrip panjang secara otomatis
            return self._generate_full_review(transcript)
        elif mode == "treasure":
            # Treasure Mode: Pick N interesting parts and write hooks
            transcript = self._truncate_transcript(transcript)
            cleaned_context = self._clean_srt(global_context) if global_context else ""
            return self._generate_treasure_parts(transcript, count, cleaned_context)
        else:
            # Truncate hanya untuk mode short (single-pass, perlu limit token)
            transcript = self._truncate_transcript(transcript)
            # Clean global context too if it exists
            cleaned_context = self._clean_srt(global_context) if global_context else ""
            return self._generate_short_parts(transcript, count, cleaned_context)

    def _generate_short_parts(self, transcript, count, global_context=""):
        # STORY BIBLE (Konteks Global / Full Transcript)
        story_bible = global_context if global_context else "Gunakan transkrip yang diberikan sebagai satu-satunya sumber."

        # PREPARE CHUNKS FOR EVEN DISTRIBUTION
        chunks = self._split_transcript(transcript, count)
        chunked_transcript = ""
        for i, chunk in enumerate(chunks):
            chunked_transcript += f"\n\n=== MATERI WAJIB UNTUK VIDEO {i+1} ===\n{chunk}\n====================================\n"

        prompt_dict = {
            "role": "Senior Video Editor dan Storyteller Profesional. Anda ahli merancang naskah Recap Film pendek yang akurat secara visual.",
            "task": f"Analisis 'target_territory_transcript'. Pilih momen terbaik untuk {count} video Shorts secara merata tanpa menumpuk di satu video.",
            "story_bible": story_bible,
            "target_territory_transcript": chunked_transcript,
            "instructions": [
                f"1. PEMBAGIAN MATERI ADIL: Transkrip 'target_territory_transcript' telah dibagi rata menjadi {count} Bagian (Label '=== MATERI WAJIB UNTUK VIDEO X ===').",
                f"2. ATURAN PEMOTONGAN KETAT: Video 1 WAJIB HANYA memakai cerita dari 'MATERI WAJIB UNTUK VIDEO 1'. Video 2 dari 'MATERI WAJIB UNTUK VIDEO 2', dan seterusnya. DILARANG KERAS menumpuk semua cerita hanya di video terakhir.",
                f"3. DUAL TRANSCRIPT ANALYSIS: Gunakan 'story_bible' (Full Transcript) untuk memahami alur cerita. TAPI, visual (timestamp) WAJIB HANYA diambil dari 'target_territory_transcript' sesuai porsi videonya masing-masing.",
                f"4. TEKNIK BRIDGE: Gunakan pengetahuan dari bagian transkrip sebelum/sesudahnya untuk menyambung emosi antar Part.",
                f"5. SINKRONISASI VISUAL-NARASI & JUMP-CUT (KRITIS): Teks narasi ('narasi_segmen') pada blok V WAJIB EKSLUSIF menceritakan kejadian visual di detik start-end tersebut. Tiap blok V WAJIB melompat/Time-Skip 4-5 detik dari blok V sebelumnya (Anti-Copyright Jump-Cut). DILARANG menarasikan kejadian di rentang waktu yang dibuang (Gap).",
                f"6. PERSONA STORYTELLER: Anda adalah Narator Review Film. DILARANG Dubbing (membacakan dialog). Ubah menjadi narasi orang ketiga yang emosional dan dramatis.",
                f"7. TIMESTAMP ACCURACY: Timestamp (start & end) WAJIB AKURAT sesuai detik di transkrip. Jangan gunakan timestamp di luar jangkauan video tersebut.",
                f"8. DURASI SEGMEN & KUOTA: Distribusikan 6-8 segmen per video. KRITIS: Setiap segment berdurasi 8-12 detik.",
            ],
            "rules": {
                "sudut_pandang": "Orang Ketiga. Gunakan subjek deskriptif (Pria itu, Sang gadis, dll).",
                "durasi_segmen": "KRITIS: Setiap segment berdurasi 8-12 detik.",
                "durasi_total_video": "TARGET: 70-90 detik per video DILARANG MELEBIHI 100 DETIK untuk setiap video.",
                "timestamp_accuracy": "Timestamp HARUS akurat sesuai transkrip. Gunakan format detik (contoh: 12.5).",
                "narasi_paragraf": "Gabungan narasi video ini (MINIMAL 130 kata, FAKTUAL sesuai transkrip, DILARANG KELUAR DARI FAKTA TRANSKRIP).",
                "ending_wajib": "Hanya di segmen terakhir video terakhir, tambahkan: 'bagaimana kisah selanjutnya jangan lupa like dan subscribe agar update ceritanya.'",
                "judul": "Clickbait, dramatis, HURUF BESAR untuk kata penting.",
                "visual_type": "Gunakan 'photo' untuk adegan romantis dewasa/vulgar, konflik, perkelahian, atau adegan sensitif demi keamanan platform.",
                "deskripsi": "Maks 100 karakter, cliffhanger/penasaran."
            },
            "expected_output_format": [
                {
                    "judul": "JUDUL VIDEO 1 HURUF BESAR",
                    "deskripsi": "Deskripsi pendek",
                    "visual_clue": "Deskripsi visual adegan pembuka",
                    "narasi_paragraf": "PANJANG 130-160 KATA: Masukkan narasi dramatis yang mendeskripsikan FAKTA transkrip di wilayah waktu ini secara mendalam. Jabarkan ekspresi dan aksi fisik yang terjadi tanpa mengarang kejadian baru...",
                    "segments": [
                        {"start": 5.0, "end": 15.0, "visual_type": "video", "narasi_segmen": "[Kalimat narasi 1...]"},
                        {"start": 18.0, "end": 28.0, "visual_type": "photo", "narasi_segmen": "[Kalimat narasi 2 (Gunakan photo jika adegan sensitif)...]"},
                        {"start": 32.0, "end": 42.0, "visual_type": "video", "narasi_segmen": "[Kalimat narasi 3...]"}
                    ]
                },
                {
                    "judul": "JUDUL VIDEO 2 HURUF BESAR",
                    "deskripsi": "Deskripsi cliffhanger",
                    "visual_clue": "Deskripsi visual nyambung dari V1",
                    "narasi_paragraf": "PANJANG 130-160 KATA: (Kalimat Bridge nyambung V1) + (Narasi faktual kejadian di wilayah transkrip V2, jabarkan detail tanpa mengarang kisah)...",
                    "segments": [
                        {"start": 200.0, "end": 212.0, "narasi_segmen": "[Kalimat bridge dan narasi 1...]"},
                        {"start": 215.0, "end": 225.0, "narasi_segmen": "[Kalimat narasi faktual 2...]"}
                    ]
                },
                {
                    "judul": "JUDUL VIDEO 3 HURUF BESAR",
                    "deskripsi": "Deskripsi ending",
                    "visual_clue": "Deskripsi visual nyambung dari V2",
                    "narasi_paragraf": "PANJANG 130-160 KATA: (Kalimat Bridge nyambung V2) + (Narasi faktual klimaks di wilayah transkrip V3) + (Terakhir: bagaimana kisah selanjutnya jangan lupa like dan subscribe agar update ceritanya.)]",
                    "segments": [
                        {"start": 500.0, "end": 512.0, "narasi_segmen": "[Kalimat bridge dan narasi klimaks...]"},
                        {"start": 515.0, "end": 528.0, "narasi_segmen": "[Kalimat narasi faktual klimaks 2...]"},
                        {"start": 560.0, "end": 572.0, "narasi_segmen": "bagaimana kisah selanjutnya jangan lupa like dan subscribe agar update ceritanya."}
                    ]
                }
            ],

            "IMPORTANT": f"BALAS HANYA DENGAN JSON ARRAY BERISI TEPAT {count} OBJEK. DILARANG MEMBERIKAN TEKS TAMBAHAN. JANGAN GUNAKAN MARKDOWN.",
            "transcript_input": chunked_transcript
        }
        return self._send_request(prompt_dict)

    def _generate_treasure_parts(self, transcript, count, global_context=""):
        # STORY BIBLE (Konteks Global / Full Transcript)
        story_bible = global_context if global_context else "Gunakan transkrip yang diberikan sebagai satu-satunya sumber."

        # PREPARE CHUNKS FOR EVEN DISTRIBUTION
        chunks = self._split_transcript(transcript, count)
        chunked_transcript = ""
        for i, chunk in enumerate(chunks):
            chunked_transcript += f"\n\n=== MATERI WAJIB UNTUK VIDEO {i+1} ===\n{chunk}\n====================================\n"

        prompt_dict = {
            "role": "Senior Viral Content Creator dan Storyteller. Anda ahli memilih momen paling emosional dan klimaks untuk dijadikan video Viral Shorts.",
            "task": f"Analisis 'target_territory_transcript'. Pilih {count} momen 'Harta Karun' (Treasure) yang paling menarik secara merata dan tuliskan naskah Hook pembuka.",
            "story_bible": story_bible,
            "target_territory_transcript": chunked_transcript,
            "instructions": [
                f"1. PEMBAGIAN MATERI ADIL: Transkrip telah dibagi rata menjadi {count} Bagian (Label '=== MATERI WAJIB UNTUK VIDEO X ===').",
                f"2. IDENTIFIKASI VIRAL EVENT: Untuk setiap bagian (WAJIB 1 video per bagian), tentukan SATU kejadian tunggal (Single Event) yang paling menarik, klimaks, emosional, atau sensual (Durasi video utama 60-80 detik).",
                f"3. KESATUAN KONTEKS (UTAMA): Narasi Hook, Hook Clips (Montage), dan Viral Scene WAJIB membahas kejadian yang SAMA. Dilarang Narator membahas Kejadian A tapi Video menampilkan Kejadian B.",
                "4. PENULISAN HOOK SPESIFIK: Tulis narasi pembuka yang memperkenalkan atau memicu rasa penasaran KHUSUS untuk kejadian viral atau menarik yang Anda pilih tersebut. Langsung masuk ke inti konflik klip tersebut, dan gunakan hooks yang memicu penonton stay untuk menaikan retensi",
                "5. MONTAGE (PHASE 1): Pilih 4-6 potongan klip (2-3 detik) yang diambil hanya dari dalam kejadian viral tersebut sebagai introduksi visual yang cepat.",
                "6. VIRAL SCENE (PHASE 2): Tentukan start dan end timestamp yang akurat untuk kejadian utama tersebut (Klimaks).",
                f"7. KUOTA: Berikan TEPAT {count} buah rencana video."
            ],
            "rules": {
                "narasi_hook": "PANJANG 35-50 KATA (Durasi VO 10-20 detik). Fokus pada hook yang membuat orang berhenti scrolling dan meningkatkan retensi.",
                "hook_clips": "Daftar 4-6 objek dengan key 'start' dan 'end' (tiap potongan berjarak sekitar 2 detik).",
                "viral_clip": "Objek dengan key 'start' dan 'end' untuk adegan utama. Wajib durasi (selisih end-start) ANTARA 60-80 detik.",
                "total_duration": "RESTRIKSI KETAT: Secara total, video (Hook Montage + Viral Scene) WAJIB berada di rentang 60-100 DETIK. JANGAN KURANG ATAU LEBIH.",
                "format_output": "JSON Array berisi objek dengan key: judul, narasi_hook, hook_clips, viral_clip, deskripsi."
            },
            "expected_output_format": [
                {
                    "judul": "JUDUL VIRAL 1",
                    "narasi_hook": "Narasi hook untuk montage...",
                    "hook_clips": [
                        {"start": 100.0, "end": 102.0},
                        {"start": 120.5, "end": 122.5},
                        {"start": 150.0, "end": 152.0}
                    ],
                    "viral_clip": {"start": 100.0, "end": 170.0},
                    "deskripsi": "Momen mencekam saat terjebak."
                }
            ],
            "IMPORTANT": f"BALAS HANYA DENGAN JSON ARRAY BERISI TEPAT {count} OBJEK. PASTIKAN OBJEK KE-N DIAMBIL DARI MATERI WAJIB KE-N. JANGAN GUNAKAN MARKDOWN."
        }
        
        # Normalize the specialized treasure output to the standard storyboard format
        res = self._send_request(prompt_dict)
        if not res: return []

        normalized = []
        for i, item in enumerate(res):            # Convert to standard storyboard format used by processing engine
            # Treassure structure: [Hook Segment] + [Highlight Segment]
            viral_data = item.get('viral_clip', {})
            std_item = {
                "id": i + 1,
                "judul": item.get('judul', f"Treasure Part {i+1}"),
                "deskripsi": item.get('deskripsi', ""),
                "narasi": item.get('narasi_hook', ""), 
                "segments": [
                    {
                        "visual_type": "hook_montage", 
                        "narasi_segmen": item.get('narasi_hook', ""),
                        "clips": item.get('hook_clips', [])
                    },
                    {
                        "start": viral_data.get('start', 0), 
                        "end": viral_data.get('end', viral_data.get('start', 0) + 60), 
                        "visual_type": "video", 
                        "narasi_segmen": "" # No narration during climax
                    }
                ]
            }
            normalized.append(std_item)

        
        return normalized

    def _generate_full_review(self, transcript):
        """
        NEW MODE: Full Movie Review (Recap).
        Uses Multi-Pass chunking to ensure 100% of the long transcript is covered 
        without hitting AI output token limits.
        """
        # 1. Hitung kebutuhan pass (1 pass aman untuk ~25k chars cleaned)
        text_len = len(transcript)
        num_passes = max(1, (text_len // 25000) + 1)
        
        if num_passes > 1:
            print(f"DEBUG: Full Recap is very long ({len(transcript)} chars). Splitting into {num_passes} passes...")
            chunks = self._split_transcript(transcript, num_passes)
        else:
            chunks = [transcript]

        all_segments = []
        final_meta = {"judul": "RECAP FILM LENGKAP", "deskripsi": "Review alur cerita dari awal sampai akhir."}

        # --- NEW: Generate Intro/Highlight (Pass 0) ---
        print("DEBUG: Generating Intro Highlight...")
        intro_segments = self._generate_intro(transcript)
        if intro_segments:
            all_segments.extend(intro_segments)
            print(f"DEBUG: Added {len(intro_segments)} intro segments.")

        for i, chunk in enumerate(chunks):
            print(f"DEBUG: Starting Pass {i+1}/{num_passes}...")
            # Prompt khusus untuk potongan (chunk)
            chunk_prompt = {
                "role": f"Senior Movie Analyst profesional. Anda sedang membuat naskah Recap Film Bagian ke-{i+1} dari {num_passes}.",
                "task": f"Analisis transkrip bagian ini. Buatlah segmen-segmen narasi per 5 detik secara faktual.",
                "instructions": [
                    "1. KONTINUITAS PLOT MUTLAK: Ceritakan SELURUH alur film dari awal sampai tamat. DILARANG KERAS melompati kejadian penting (plot points) yang ada di transkrip.",
                    "2. RINGKASAN ELITE (1 KALIMAT): Setiap 'narasi_segmen' WAJIB hanya 1 KALIMAT PENDEK (8-12 kata, 1 titik). DILARANG KERAS menulis 2 kalimat atau lebih dalam satu segmen.",
                    "3. ANTI-HALUSINASI TIMESTAMP: Wajib menggunakan timestamp 'start' dan 'end' yang TEPAT sesuai kejadian tersebut di transkrip. DILARANG KERAS menggunakan angka yang lebih besar dari detik terakhir di transkrip bagian ini.",
                    "4. VISUAL STRATEGY: Gunakan 'visual_strategy': 'interleaved' agar sistem bisa menampilkan ringkasan visual Video-Foto-Video dari rentang waktu tersebut.",
                    "5. BUDGET KATA: Setiap narasi_segmen MAKSIMAL 12 kata agar durasi TTS pas 3-5 detik.",
                    "6. KONTEKS FILM: Gunakan gaya bahasa Reviewer Film profesional yang menjaga ketegangan cerita dari awal sampai akhir.",
                    "7. DETEKSI SENSITIF: Jika rentang kejadian mengandung konten dewasa atau kekerasan, tandai 'visual_type' sebagai 'photo'. Selain itu gunakan 'video'.",
                    "8. AKURASI: Pastikan narasi_segmen BENAR-BENAR mendeskripsikan apa yang terjadi antara timestamp 'start' dan 'end' tersebut.",
                    "9. KRITIS: JANGAN PERNAH MENGGUNAKAN KATA DIALOG DALAM NARASI SEPERTI (dalam dialognya si a berkata kepada si b) GANTIKAN DENGAN (si a dan si b berbicara).",
                    "10. GAYA NARASI: Gunakan gaya narasi yang dramatis dan penuh ketegangan, dan fleksibel.",
                    "11. TUGAS UTAMA (REKAPUTULASI TOTAL): Anda adalah editor profesional yang bertugas membagi SELURUH durasi transkrip ini menjadi rangkaian SEGMEN montase yang sangat dinamis sekaligus AMAN DARI COPYRIGHT. DILARANG melompati satu kalimatpun dari naskah ASLI.",
                    "12. HUKUM JUMP-CUT & SINKRONISASI KERAS (ANTI-COPYRIGHT): Gap waktu antar segmen 'video' WAJIB TEPAT 4-5 detik (Time-Skip). Rumus: V2.start = V1.end + 4. Jangan buat visual berjalan mulus tanpa henti (anti rel kereta). TAPI KRUSIAL: Kalimat 'narasi_segmen' WAJIB selaras mengeksklusifkan kejadian di dalam detik start-end tersebut! Dilarang keras menceritakan adegan yang terjadi di masa 'Gap' (waktu yang dibuang)!",
                    "13. POLA MONTAGE DINAMIS: Setiap grup WAJIB memiliki 3 segmen visual sebelum 'original_clip' (C). Photo (P) BOLEH menggantikan salah satu V. Pola BENAR: V-V-V-C, V-V-P-C. Pola SALAH: V-V-C, V-C. DURASI setiap segmen 'video' WAJIB TEPAT 3-5 detik (WAJIB MAKSIMAL 5 detik). Jika durasi video > 5 detik, output GAGAL.",
                    "14. HUKUM FAST-FORWARD REPLAY (KLIMAKS): Segmen 'original_clip' (C) WAJIB BERDURASI TEPAT 10 DETIK (DILARANG LEBIH ATAU KURANG). Timestamp 'start' HARUS SAMA PERSIS (overlapping) dengan 'start' segmen visual SEBELUMNYA. 'original_clip' WAJIB tanpa narasi (kosong \"\"). Timestamp 'end' HARUS TEPAT 10 DETIK dari start (Rumus: end = start + 10). Usahakan start point pas dengan awal dialog menarik.",
                    "15. KESINAMBUNGAN NARASI (PENTING): Meskipun detiknya melompat-lompat, kalimat dalam 'narasi_segmen' harus NYAMBUNG MENGALIR secara logis seolah-olah penonton mendengar cerita yang utuh. Narator tidak boleh putus alurnya.",
                    "16. BRIDGING SCENE (WAJIB - KRITIS): Aturan ini berlaku untuk SEMUA pasangan segmen berurutan (termasuk V ke P, V ke V, atau P ke C di dalam satu grup). Jika gap antara segmen MANAPUN yang berurutan > 20 detik, Anda WAJIB: (a) Memulai narasi dengan kata penjembatan (Setelah/Sementara itu/Keesokan harinya/Tak lama kemudian), DAN (b) Merangkum kejadian di gap tersebut. Contoh BENAR: 'Setelah perdebatan panjang, Grace akhirnya...'. Jika gap > 20 detik tanpa bridging, output GAGAL.",
                    "17. STRUKTUR OUTPUT: Output HARUS berupa JSON array berisi 1 objek dengan key 'judul', 'deskripsi', dan 'segments' yang berisi array segmen."
                ],
            }

            # --- KHUSUS PASS TERAKHIR: Penutupan Plot ---
            if i == num_passes - 1:
                chunk_prompt["instructions"].extend([
                    "13. PENUTUPAN PLOT (WAJIB): Di segmen paling akhir, tutup cerita dengan narasi yang pas (dan filmpun berakhir...). "
                    "Jika film selesai: 'Dan akhirnya cerita pun selesai/tamat'. "
                    "Jika masih bersambung: 'dan ceritapun belum selesai, to be continued atau bersambung'. "
                    "DILARANG menambahkan ajakan subscribe atau like di sini, sistem akan menambahkannya otomatis.",
                    "14. WAJIB ORIGINAL CLIP DI AKHIR: Tepat sebelum segmen narator mengucapkan kalimat penutup ('freeze_last' style) yang disebutkan di poin di atas, ANDA WAJIB menyisipkan satu elemen 'original_clip' (durasi TEPAT 10 detik, aturan sama seperti poin 14) untuk menjadi adegan penutup klimaks yang epik.",
                    "15. TIMESTAMP END-OF-FILE (KRITIS): Segmen paling akhir WAJIB memiliki timestamp 'end' yang bernilai TEPAT sama dengan detik terakhir di transkrip bagian ini. Jangan berhenti sebelum cerita benar-benar habis."
                ])

            chunk_prompt.update({
                "rules": {
                    "durasi_segmen": "Video WAJIB 3-5 detik. PENGECUALIAN: Hindari visual nyambung persis ('rel kereta'). Gap WAJIB 4-5 detik. Original Clip WAJIB TEPAT 10 detik.",
                    "visual_type": "3 visual (V/P) -> original_clip. P boleh gantikan V manapun.",
                    "narasi_segmen": "1 kalimat (8-12 kata). MURNI Deskripsikan visual yang tayang saat teks itu jalan, bukan memborong kejadian di titik waktu lain.",
                    "visual_strategy": "V-V-V-[P]-C. Gap V-V-V = 4-5 detik. Original clip overlap + end harus pas 10s.",
                    "faktual": "Hanya gunakan informasi dari transkrip yang disediakan."
                },
                "expected_output_format": [
                    {
                        "judul": "Awal Ketegangan Memuncak",
                        "deskripsi": "Joni tiba di markas dan menemukan paket misterius.",
                        "segments": [
                            {"start": 10.0, "end": 14.0, "visual_type": "video", "narasi_segmen": "Joni tiba di gedung tua tanpa menyadari bahaya di depannya."},
                            {"start": 18.0, "end": 22.0, "visual_type": "video", "narasi_segmen": "Ia menelusuri lorong gelap menuju lantai dua gedung tersebut."},
                            {"start": 26.0, "end": 30.0, "visual_type": "video", "narasi_segmen": "Akhirnya tangannya berhasil menemukan benda misterius di laci meja."},
                            {"start": 26.0, "end": 40.0, "visual_type": "original_clip", "narasi_segmen": ""}
                        ]
                    }
                ],
                "IMPORTANT": "BALAS HANYA DENGAN JSON ARRAY BERISI TEPAT 1 OBJEK. DILARANG MEMBERIKAN TEKS TAMBAHAN. JANGAN MARKDOWN/CODE BLOCKS.",
                "transcript_input": chunk
            })
            
            # FIX: Retry logic — coba 2x jika pass gagal (terutama penting untuk pass terakhir)
            res = None
            for attempt in range(2):
                res = self._send_request(chunk_prompt)
                if res and isinstance(res, list) and len(res) > 0:
                    break
                print(f"WARNING: Pass {i+1} attempt {attempt+1} failed or empty, {'retrying...' if attempt == 0 else 'giving up.'}")
            
            if res and isinstance(res, list) and len(res) > 0:
                # AMBIL SEGMENTS
                segments = res[0].get('segments', [])
                
                # FALLBACK: Jika AI memberikan format groups atau list langsung
                if not segments:
                    groups = res[0].get('groups', [])
                    if groups:
                        for g in groups: segments.extend(g.get('segments', []))
                    elif 'start' in res[0] or 'narasi_segmen' in res[0]:
                        segments = res if isinstance(res, list) else [res]

                if segments:
                    all_segments.extend(segments)
                    # Ambil judul/deskripsi dari pass pertama (jika ada)
                    if i == 0:
                        final_meta["judul"] = res[0].get('judul', final_meta["judul"])
                        final_meta["deskripsi"] = res[0].get('deskripsi', final_meta["deskripsi"])
                else:
                    print(f"WARNING: Pass {i+1}/{num_passes} resulted in 0 segments.")
            else:
                print(f"ERROR: Pass {i+1}/{num_passes} FAILED after 2 attempts.")

        if not all_segments:
            return []

        # --- AUTO-INJECTION: Tambahkan CTA Penutup di Segmen Terakhir ---
        cta_text = " Jangan lupa like, komen, share dan subscribe untuk cerita seru lainnya ya!"
        last_seg = all_segments[-1]
        original_narasi = last_seg.get('narasi_segmen', '').strip()
        if cta_text not in original_narasi:
            last_seg['narasi_segmen'] = original_narasi + cta_text
        
        # Tandai sebagai visual freeze frame khusus
        last_seg['visual_type'] = 'freeze_last'

        # Kembalikan sebagai list dengan 1 objek storyboard raksasa yang berisi SEMUA segments
        return [{
            "judul": final_meta["judul"],
            "deskripsi": final_meta["deskripsi"],
            "segments": all_segments
        }]

    def _generate_intro(self, transcript):
        """
        Generates a 5-10 second intro with climax highlights.
        """
        # Truncate heavily to save tokens, just enough to get the gist
        summary_transcript = self._truncate_transcript(transcript, max_chars=15000)
        
        intro_prompt = {
            "role": "Senior Movie Trailer Editor.",
            "task": "Buatlah Intro Recap yang sangat menarik (High Tension) berdasarkan transkrip ini.",
            "instructions": [
                "1. COLD OPEN (AWAL INTRO): SEBAGAI SEGMEN PERTAMA KALI, berikan 1 klip klimaks berdurasi TEPAT 5 detik dengan `visual_type`: `original_clip` dan `narasi_segmen` KOSONG (\"\"). Ini untuk menghentak penonton dengan suara asli aktor di detik ke-nol. WAJIB jatuh tepat di AKHIR kalimat dialog/subtitle terdekat di transkrip (DILARANG memotong di tengah dialog).",
                "2. FAST MONTAGE (TENGAH INTRO): Buat narasi pembuka (5-10 detik) yang merangkum konflik. Pecah narasi ini ke dalam 2-3 momen/segmen kilat (2-3 detik) berlabel `visual_type`: `intro`. Gunakan kalimat Hook yang memancing rasa penasaran.",
                "3. BRIDGE: Di segmen montage terakhir, akhiri narasi dengan kalimat transisi: 'Mari kita bahas ceritanya...'",
                "4. MIC-DROP (AKHIR INTRO): SEBAGAI SEGMEN PALING TERAKHIR, susul kembali dengan 1 klip berdurasi TEPAT 5 detik dengan `visual_type`: `original_clip` dan KOSONGKAN isi `narasi_segmen`-nya (\"\"). Ini menjadi PUNCHLINE akhir sebelum cerita utama mengalun. WAJIB jatuh tepat di AKHIR kalimat dialog/subtitle terdekat di transkrip (DILARANG memotong di tengah dialog).",
                "5. KRITIS: JANGAN PERNAH MENGGUNAKAN KATA DIALOG DALAM NARASI SEPERTI (dalam dialognya si a berkata kepada si b) GANTIKAN DENGAN (si a dan si b berbicara)."
            ],
            "rules": {
                "faktual": "Gunakan informasi nyata dari transkrip dan jangan pernah menggunakan teks dari transkrip.",
                "gaya": "Dramatis, penuh ketegangan, seperti narasi trailer film.",
                "tehnik": "WAJIB menggunakan Hooks tehniks yang menarik untuk memancing rasa penasaran penonton.",
                "original_clip": "Segmen original_clip di awal dan akhir intro WAJIB berdurasi 5 detik."
            },
            "expected_output_format": [
                {
                    "segments": [
                        {"start": 300.0, "end": 305.0, "visual_type": "original_clip", "narasi_segmen": ""},
                        {"start": 100.5, "end": 103.0, "visual_type": "intro", "narasi_segmen": "Di dunia yang dipenuhi para pengkhianat..."},
                        {"start": 500.2, "end": 503.0, "visual_type": "intro", "narasi_segmen": "Joni harus bertahan hidup sendirian."},
                        {"start": 1200.0, "end": 1204.0, "visual_type": "intro", "narasi_segmen": "Mari kita bahas, cerita dimulai saat..."},
                        {"start": 1204.5, "end": 1209.5, "visual_type": "original_clip", "narasi_segmen": ""}
                    ]
                }
            ],
            "importance": "HANYA BALAS DENGAN JSON ARRAY. JANGAN ADA TEKS LAIN.",
            "transcript_input": summary_transcript
        }

        res = self._send_request(intro_prompt)
        if res and isinstance(res, list) and len(res) > 0:
            return res[0].get('segments', [])
        return []

    def _send_request(self, prompt_dict):
        prompt = json.dumps(prompt_dict, indent=2, ensure_ascii=False)

        if self.provider == "Gemini":
            genai.configure(api_key=self.api_key)
            models_to_try = [ 
                'gemini-3-flash-preview',  
                'gemini-3.1-flash-lite-preview',
                'gemini-3-flash',   # User Preferred
                'gemini-3.1-flash-lite',  # User Preferred
                'gemini-2.5-flash-lite',  
                'gemini-2.5-flash', 
                'gemini-3-flash',         # User Preferred
                'gemini-1.5-flash',       # Safety Fallback 1
                'gemini-2.0-flash-exp',   # Safety Fallback 2
            ]
            error_msg = ""
            for model_name in models_to_try:
                try:
                    actual_name = model_name if model_name.startswith('models/') else f"models/{model_name}"
                    print(f"DEBUG: Trying model {actual_name}...")
                    model = genai.GenerativeModel(actual_name)
                    response = model.generate_content(prompt)
                    res_data = self._parse_json(response.text)
                    if res_data:
                        print(f"DEBUG: Model {model_name} succeeded.")
                        return res_data
                    else:
                        print(f"DEBUG: Model {model_name} returned invalid/empty JSON.")
                except Exception as e:
                    if "404" in str(e) or "not found" in str(e).lower():
                        continue
                    error_msg = str(e)
                    print(f"Gemini API Error details: {error_msg}")
                    break
            
            if not error_msg:
                error_msg = "All attempted models were 'not found' (404/400). Please check your model names."
                
            print(f"Gemini Final Error: {error_msg}")
            return []

        elif self.provider == "OpenAI":
            client = ChatCompletionsClient(endpoint="https://models.github.ai/inference", credential=AzureKeyCredential(self.api_key))
            try:
                response = client.complete(model="openai/gpt-4o-mini", messages=[{"role": "user", "content": prompt}], temperature=1.0)
                return self._parse_json(response.choices[0].message.content)
            except Exception as e:
                print(f"OpenAI Error: {e}")
                return []

        elif self.provider == "Groq":
            client = Groq(api_key=self.api_key)
            try:
                response = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"})
                return self._parse_json(response.choices[0].message.content)
            except Exception as e:
                print(f"Groq Error: {e}")
                return []
        
        return []

    def _parse_json(self, text):
        if not text:
            return []
        
        try:
            # 1. Coba cari blok array [] terlebih dahulu (prioritas Master Plan)
            # Menggunakan greedy match dari [ pertama ke ] terakhir
            match_arr = re.search(r'(\[.*\])', text, re.DOTALL)
            if match_arr:
                try:
                    data = json.loads(match_arr.group(1))
                    if isinstance(data, list):
                        return self._normalize_storyboards(data)
                except json.JSONDecodeError:
                    pass # Coba metode lain jika gagal
            
            # 2. Coba cari blok object {} (fallback)
            match_obj = re.search(r'(\{.*\})', text, re.DOTALL)
            if match_obj:
                try:
                    data = json.loads(match_obj.group(1))
                    if isinstance(data, dict):
                        # Jika itu dict, coba cari value mana yang berupa list storyboard
                        for val in data.values():
                            if isinstance(val, list) and len(val) > 0 and isinstance(val[0], dict):
                                return self._normalize_storyboards(val)
                        return self._normalize_storyboards([data])
                except json.JSONDecodeError:
                    pass

            # 3. Fallback terakhir: Bersihkan markdown dan coba parse mentah
            clean_text = text.replace('```json', '').replace('```', '').strip()
            # Jika masih ada teks sebelum/sesudah JSON, bersihkan lagi secara agresif
            # Cari index [ pertama dan ] terakhir
            first_bracket = clean_text.find('[')
            last_bracket = clean_text.rfind(']')
            if first_bracket != -1 and last_bracket != -1:
                clean_text = clean_text[first_bracket:last_bracket+1]
            
            data = json.loads(clean_text)
            if isinstance(data, dict):
                data = [data]
            return self._normalize_storyboards(data)

        except Exception as e:
            # AUTO-REPAIR: Jika JSON terpotong (Missing closing brackets)
            try:
                repaired_text = text.strip()
                
                # FIX: Cari segmen terakhir yang LENGKAP (berakhir dengan },)
                # Lalu buang segmen terpotong di belakangnya
                last_complete_seg = repaired_text.rfind('},')  # Akhir segmen valid terakhir
                if last_complete_seg > 0:
                    # Potong sampai segmen valid terakhir, lalu tutup array & object
                    repaired_text = repaired_text[:last_complete_seg+1] + '}]'
                    print(f"DEBUG: JSON auto-repair — truncated at char {last_complete_seg}, discarded incomplete trailing segment.")
                else:
                    # Fallback: tutup bracket saja
                    if not repaired_text.endswith('}]'): repaired_text += '}]'
                
                # Coba parse dari bracket terakhir yang valid
                match_last = re.search(r'(\[.*\])', repaired_text, re.DOTALL)
                if match_last:
                    data = json.loads(match_last.group(1))
                    if data:
                        print(f"DEBUG: JSON auto-repair succeeded — recovered {len(data)} items.")
                    return self._normalize_storyboards(data)
            except:
                pass

            print(f"JSON Parsing Error: {e}")
            # Log 1000 karakter terakhir (biasanya tempat error terjadi)
            print(f"Raw AI response (last 1000 chars): ...{text[-1000:]}") 
            return []

    def _normalize_storyboards(self, data):
        """Validasi & Normalisasi: Pastikan setiap item punya key lengkap"""
        final_list = []
        if not isinstance(data, list):
            return []
            
        for item in data:
            if isinstance(item, dict):
                # Pastikan key wajib ada, jika tidak ada isi default agar tidak KeyError
                item['id'] = item.get('id', len(final_list) + 1)
                item['judul'] = item.get('judul', 'Klip Video Tanpa Judul')
                item['deskripsi'] = item.get('deskripsi', 'Deskripsi otomatis...')
                item['narasi'] = item.get('narasi', item.get('narasi_paragraf', ''))
                item['segments'] = item.get('segments', [])
                item['groups'] = item.get('groups', [])
                final_list.append(item)
        return final_list

    def _clean_srt(self, text):
        """
        Converts SRT subtitle format to compact timestamp format to save tokens.
        Input:  "1\n00:00:05,050 --> 00:00:06,966\neh dia adalah nona\n\n2\n..."
        Output: "5.05-6.97: eh dia adalah nona\n7.20-8.48: kiana yang tertukar"
        If the text is not SRT format, returns it as-is.
        """
        if not text or '-->' not in text:
            return text  # Bukan SRT, kembalikan apa adanya
        
        def srt_time_to_seconds(time_str):
            """Convert '00:00:05,050' to 5.05"""
            time_str = time_str.strip().replace(',', '.')
            parts = time_str.split(':')
            h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
            total = h * 3600 + m * 60 + s
            return round(total, 2)
        
        lines = text.strip().split('\n')
        result = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines and sequence numbers (pure digits)
            if not line or line.isdigit():
                i += 1
                continue
            
            # Detect timestamp line: "00:00:05,050 --> 00:00:06,966"
            if '-->' in line:
                try:
                    parts = line.split('-->')
                    start = srt_time_to_seconds(parts[0])
                    end = srt_time_to_seconds(parts[1])
                    
                    # Collect all text lines until next empty line or number
                    i += 1
                    text_parts = []
                    while i < len(lines):
                        tl = lines[i].strip()
                        if not tl or tl.isdigit():
                            break
                        text_parts.append(tl)
                        i += 1
                    
                    if text_parts:
                        result.append(f"{start}-{end}: {' '.join(text_parts)}")
                except (ValueError, IndexError):
                    i += 1
                    continue
            else:
                i += 1
        
        if result:
            cleaned = '\n'.join(result)
            original_len = len(text)
            cleaned_len = len(cleaned)
            saved_pct = round((1 - cleaned_len / original_len) * 100)
            print(f"SRT Cleaned: {original_len} -> {cleaned_len} chars (hemat {saved_pct}% token)")
            return cleaned
        
        return text  # Gagal parse, kembalikan aslinya

    def _truncate_transcript(self, text, max_chars=100000):
        """
        Truncates the transcript to a safe length for free-tier AI models.
        """
        if not text:
            return ""
        if len(text) <= max_chars:
            return text
        
        print(f"Warning: Transcript too long ({len(text)} chars). Truncating to {max_chars} chars.")
        return text[:max_chars] + "... [Truncated for Token Limits]"

    def _split_transcript(self, text, parts):
        """
        Splits transcript text into 'parts' roughly equal segments.
        Attempts to split at newline boundaries to avoid cutting middle of a line.
        """
        if not text:
            return [""] * parts

        lines = text.split('\n')
        total_lines = len(lines)
        
        if total_lines < parts:
            # Jika baris terlalu sedikit, bagi kasar per karakter
            chunk_size = len(text) // parts
            segments = []
            for i in range(parts):
                start = i * chunk_size
                end = (i + 1) * chunk_size if i < parts - 1 else len(text)
                segments.append(text[start:end])
            return segments

        avg_lines = total_lines // parts
        segments = []
        
        for i in range(parts):
            start_idx = i * avg_lines
            # Bagian terakhir mengambil sisa baris
            if i == parts - 1:
                end_idx = total_lines
            else:
                end_idx = (i + 1) * avg_lines
            
            segments.append('\n'.join(lines[start_idx:end_idx]))
            
        return segments
