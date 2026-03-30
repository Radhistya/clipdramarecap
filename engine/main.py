import sys
import json
import time
import os
from ai_service import AIService
# from ai_service import AIService
from processor_recap import RecapProcessor
from processor_short import ShortProcessor
from processor_treasure import TreasureProcessor
from processor_editor import EditorProcessor

def log_status(status, message, data=None):
    print(json.dumps({
        "status": status,
        "message": message,
        "data": data
    }))
    sys.stdout.flush()

def main():
    if len(sys.argv) < 2:
        log_status("error", "No input data provided")
        return

    try:
        raw_input = sys.argv[1]
        
        # Check if input is a path to a JSON file (to avoid ENAMETOOLONG on Windows)
        if raw_input.endswith('.json') and os.path.exists(raw_input):
            with open(raw_input, 'r', encoding='utf-8') as f:
                input_data = json.load(f)
            # Cleanup temp file
            try:
                os.remove(raw_input)
            except:
                pass
        else:
            input_data = json.loads(raw_input)

        video_path = input_data.get('videoPath')
        bgm_path = input_data.get('bgmPath')
        sfx_path = input_data.get('sfxPath')
        transcript = input_data.get('transcript')
        quantity = int(input_data.get('quantity', 5))
        mode = input_data.get('mode', 'short')
        aspect_ratio = input_data.get('aspectRatio', 'original')
        global_context = input_data.get('globalContext', '')
        config = input_data.get('config', {})
        
        # Initialize Services
        ai = AIService(config.get('provider'), config.get('aiToken'))
        tts_provider = config.get('ttsProvider', 'elevenlabs')
        
        # Initialize the correct processor based on mode
        gemini_token = config.get('geminiToken') or (config.get('aiToken') if config.get('provider') == 'gemini' else None)
        
        if mode == "full":
            proc = RecapProcessor(
                elevenlabs_key=config.get('elevenLabsToken'), 
                gemini_key=gemini_token,
                tts_provider=tts_provider,
                config=config
            )
            # Ensure appropriate aspect ratio for Full Recap
            if aspect_ratio == "original": aspect_ratio = "16:9"
        elif mode == "treasure":
            proc = TreasureProcessor(
                elevenlabs_key=config.get('elevenLabsToken'), 
                gemini_key=gemini_token,
                tts_provider=tts_provider,
                config=config
            )
            # Ensure appropriate aspect ratio for Treasure (Shorts)
            if aspect_ratio == "original": aspect_ratio = "9:16"
        else:
            proc = ShortProcessor(
                elevenlabs_key=config.get('elevenLabsToken'), 
                gemini_key=gemini_token,
                tts_provider=tts_provider,
                config=config
            )
            # Ensure appropriate aspect ratio for Shorts
            if aspect_ratio == "original": aspect_ratio = "9:16"

        # --- SPECIAL MODE: EDITOR ---
        if mode == "edit":
            log_status("progress", "Starting Pro Editor Export...")
            edit_config = input_data.get('editConfig', {})
            # Add output dir to edit config
            edit_config['output_dir'] = input_data.get('exportDir', 'temp_exports')
            
            proc_editor = EditorProcessor(config=config)
            final_path = proc_editor.process_edit(video_path, edit_config)
            
            if final_path:
                result = {
                    "id": "edited_" + str(int(time.time())),
                    "title": "Edited Video",
                    "videoUrl": final_path,
                    "status": "ready"
                }
                log_status("result", "Editor Export Complete!", result)
                log_status("complete", "Video edited successfully!")
            else:
                log_status("error", "Gagal melakukan ekspor editor.")
            return

        # 1. AI Storyboard Generation (With Cache/Resume Logic)
        cache_dir = "temp_exports"
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, "cache_storyboard.json")
        
        storyboards = []
        # Cek apakah ada cache yang valid (Transcript sama)
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    cached_transcript = cache_data.get('transcript', '')
                    cached_mode = cache_data.get('mode', '')
                    
                    # Log detail untuk debugging kenapa cache tidak kena
                    print(f"DEBUG: Cache Check - Mode: current={mode}, cached={cached_mode}")
                    print(f"DEBUG: Cache Check - Transcript Len: current={len(transcript)}, cached={len(cached_transcript)}")

                    # Jika transcript sama, gunakan cache agar hemat API & waktu
                    if cached_transcript == transcript and cached_mode == mode:
                        log_status("progress", "Menggunakan storyboard dari cache (Resume)...")
                        storyboards = cache_data.get('storyboards', [])
                    else:
                        print("DEBUG: Cache mismatch (Transcript or Mode changed).")
            except Exception as e:
                print(f"DEBUG: Cache read error: {str(e)}")

        if not storyboards:
            log_status("progress", f"Analyzing transcript with {config.get('provider')} ({mode} mode)...")
            storyboards = ai.generate_storyboards(transcript, count=quantity, mode=mode, global_context=global_context)
            
            if storyboards:
                # Simpan ke cache untuk antisipasi jika crash saat render
                try:
                    with open(cache_file, 'w', encoding='utf-8') as f:
                        json.dump({
                            'transcript': transcript,
                            'mode': mode,
                            'storyboards': storyboards
                        }, f, ensure_ascii=False, indent=2)
                except:
                    pass

        if not storyboards:
            log_status("error", "AI gagal menghasilkan storyboard. Ini bisa karena transkrip terlalu panjang, kuota API habis, atau format JSON error.")
            return

        # DEBUG: Tampilkan berapa banyak yang AI hasilkan vs yang diminta
        log_status("progress", f"Berhasil mendapatkan {len(storyboards)} storyboard. Memproses ke video...")
        
        # Potong hasil sesuai jumlah yang diminta user (HARD LIMIT)
        storyboards = storyboards[:quantity]

        log_status("progress", f"Memproses {len(storyboards)} video...")

        # Tentukan voice default berdasarkan TTS provider
        default_voice = 'id-ID-GadisNeural' if tts_provider == 'edge-tts' else 'jBpfuIE2acCO8z3wKNLl'
        voice = config.get('voice', default_voice)

        success_count = 0
        for i, sb in enumerate(storyboards):
            idx = i + 1  # Gunakan index loop agar dijamin unik (Video 1, 2, 3...)
            sb['id'] = idx # Pastikan ID masuk ke object agar processor bisa akses
            log_status("progress", f"Processing Video #{idx}: {sb.get('judul')}...", {"videoIndex": idx})
            
            # Core production: AI Voice -> Video Cutting -> Mixing
            instruction = config.get('speechInstruction', "Read aloud in a cinematic and engaging tone")
            volumes = input_data.get('volumes', {"narration": 100, "bgm": 50, "video": 5})
            
            final_path = proc.process_video(
                video_path, sb, voice=voice, aspect_ratio=aspect_ratio, 
                bgm_path=bgm_path, instruction=instruction, volumes=volumes, sfx_path=sfx_path
            )
            if final_path:
                # Metadata Export: Simpan judul, deskripsi, dan narasi ke file .txt
                metadata_content = f"JUDUL: {sb.get('judul', 'No Title')}\n\nDESKRIPSI:\n{sb.get('deskripsi', 'No Description')}\n\nNARASI LENGKAP:\n{sb.get('narasi', 'No Narration')}"
                metadata_filename = os.path.join(os.path.dirname(final_path), f"video_{idx}_info.txt")
                try:
                    with open(metadata_filename, 'w', encoding='utf-8') as f:
                        f.write(metadata_content)
                except Exception as e:
                    print(f"Warning: Failed to save metadata for Video #{idx}: {e}")

                result = {
                    "id": idx,
                    "title": sb.get('judul'),
                    "description": sb.get('deskripsi'),
                    "narration": sb.get('narasi'),
                    "videoUrl": final_path,
                    "status": "ready"
                }
                success_count += 1
                log_status("result", f"Video #{idx} ready! Metadata saved to {os.path.basename(metadata_filename)}", result)
            else:
                log_status("progress", f"Warning: Failed to process Video #{idx}")

        if success_count > 0:
            log_status("complete", f"Successfully generated {success_count} videos!")

            # 3. Kesenangan Akhir: Cleanup on Success (Short & Full)
            # Hapus semua file sementara kecuali hasil akhir (final/bgm) dan metadata info
            for f in os.listdir(cache_dir):
                f_path = os.path.join(cache_dir, f)
                
                # 1. Lindungi hasil akhir & metadata
                if f.startswith(('final_', 'bgm_', 'video_')) and f.count('_info.txt') > 0:
                    continue # Biarkan file info tetap ada
                if f.startswith(('final_', 'bgm_')) and f.endswith('.mp4'):
                    continue # Biarkan video hasil akhir
                
                # 2. Hapus file audio/image sementara
                if f.endswith(('.mp3', '.wav', '.jpg', '.json', '.txt')):
                    # Kecuali cache storyboard (opsional, tapi main.py baris 169 sudah hapus cache_file)
                    try: os.remove(f_path)
                    except: pass
                
                # 3. Hapus video potongan & batch
                if f.endswith('.mp4'):
                    # Hapus sseg, vseg, batch, video_no_audio
                    if f.startswith(('sseg_', 'vseg_', 'batch_', 'video_no_audio_')):
                        try: os.remove(f_path)
                        except: pass
            
            print(f"DEBUG: Success cleanup - temp_exports cleared of temporary junk.")
        else:
            log_status("error", "Gagal menghasilkan video. Silakan periksa log untuk detailnya.")

    except Exception as e:
        log_status("error", f"System Error: {str(e)}")

if __name__ == "__main__":
    main()
