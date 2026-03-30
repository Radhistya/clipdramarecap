import os
import gc
from moviepy import VideoFileClip, ImageClip, concatenate_videoclips, AudioFileClip, CompositeAudioClip, ColorClip, vfx
from processor_base import BaseVideoProcessor

BATCH_SIZE = 30  # Segments per batch — balance antara speed dan memory

class RecapProcessor(BaseVideoProcessor):

    def _build_segment_clip(self, video, seg, i, video_id, is_last=False, sfx_path=None):
        """Build 1 segment clip (visual only) tanpa audio.
        Returns final_seg_visual."""
        ext = self._get_audio_ext()
        seg_audio_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}{ext}")

        visual_type = seg.get('visual_type', 'video')
        start = float(seg['start'])
        end = float(seg['end'])
        mid = (start + end) / 2

        if visual_type == 'original_clip':
            print(f"DEBUG: Processing Cinematic original_clip for segment {i}...")
            from moviepy.audio.AudioClip import AudioClip
            
            # === ANTI-COPYRIGHT: MICRO-CHOPPING DENGAN SFX ===
            orig_clip = video.subclipped(start, min(end, video.duration))
            
            sfx_dur = 1.0  # default berdasar instruksi terbaru: jika SFX kosong, jadikan 1 detik
            sfx_audio = None
            if sfx_path and os.path.exists(sfx_path):
                try:
                    sfx_audio = AudioFileClip(sfx_path)
                    sfx_dur = sfx_audio.duration
                except Exception as e:
                    print(f"WARNING: SFX Load Failed - {e}")
            
            black_screen = ColorClip(size=video.size, color=(0,0,0), duration=sfx_dur)
            silence_for_black = AudioClip(lambda t: [0,0], duration=sfx_dur, fps=44100)
            black_screen = black_screen.with_audio(silence_for_black)
            
            # Speed up video 1.1x
            orig_clip_vid_only = orig_clip.without_audio().with_effects([vfx.MultiplySpeed(1.1)])
            
            orig_audio = orig_clip.audio
            clip_has_audio = orig_audio is not None
            if clip_has_audio:
                orig_audio_fast = orig_audio.with_effects([vfx.MultiplySpeed(1.1)])
                orig_clip_fast = orig_clip_vid_only.with_audio(orig_audio_fast)
            else:
                orig_clip_fast = orig_clip_vid_only
                
            actual_dur = orig_clip_fast.duration

            if actual_dur <= 6.0:
                # Intro Original Clip (5s awal / akhir) -> TIDAK dibelah.
                final_seg_visual = orig_clip_fast
                final_audio_for_mix = final_seg_visual.audio if final_seg_visual.audio is not None else AudioClip(lambda t: [0,0], duration=final_seg_visual.duration, fps=44100)
            else:
                # Body Original Clip (10s klimaks) -> Belah dua tepat di tengah
                mid_point = actual_dur / 2.0
                clip_part_1 = orig_clip_fast.subclipped(0, mid_point)
                clip_part_2 = orig_clip_fast.subclipped(mid_point, actual_dur)
                
                # Rakit: Bagian 1 -> Black Screen (Bisu dialog) -> Bagian 2
                final_seg_visual = concatenate_videoclips([clip_part_1, black_screen, clip_part_2], method="chain")
                
                base_audio = final_seg_visual.audio if final_seg_visual.audio is not None else AudioClip(lambda t: [0,0], duration=final_seg_visual.duration, fps=44100)
                
                if sfx_audio is not None:
                    # Timpa SFX persis di posisi munculnya black screen
                    pos_sfx = clip_part_1.duration
                    sfx_placed = sfx_audio.with_start(pos_sfx)
                    final_audio_for_mix = CompositeAudioClip([base_audio, sfx_placed])
                else:
                    final_audio_for_mix = base_audio
                
            final_audio_for_mix.write_audiofile(seg_audio_path, fps=44100, logger=None)
                
            return final_seg_visual, seg_audio_path

        if not os.path.exists(seg_audio_path):
            print(f"WARNING: Audio for segment {i} missing.")
            return None

        # A. Get Audio Duration
        dur = self._get_audio_duration(seg_audio_path)
        is_intro = (visual_type == 'intro')

        # B. Build Interleaved Visual

        clips_to_stack = []

        # Part 1: Video Start (Max 5s)
        v1_dur = min(dur / 2.5, 5.0)
        if start >= video.duration:
            start = max(0, video.duration - v1_dur - 1)

        v1 = video.subclipped(start, min(start + v1_dur, video.duration))
        clips_to_stack.append(v1)

        # Part 2: Image Mid + Video End (OR Freeze Frame for Ending)
        remaining = dur - v1.duration
        if remaining > 0:
            if is_last or visual_type == 'freeze_last':
                # KHUSUS ENDING: Gunakan Foto Saja untuk sisa durasi (untuk CTA Like/Sub)
                # Ambil dari config jika ada, jika tidak fallback ke 'end' dari segmen terakhhir
                custom_ts = self.config.get('lastSceneTimestamp')
                capture_t = min(end, video.duration - 0.1)
                
                if custom_ts:
                    try:
                        capture_t = min(self._parse_timestamp(str(custom_ts)), video.duration - 0.1)
                        print(f"DEBUG: Using custom last scene timestamp for freeze: {capture_t}s")
                    except Exception as e:
                        print(f"WARNING: Failed to parse custom timestamp '{custom_ts}': {e}.")
                
                frame = video.get_frame(capture_t)
                img_ending = ImageClip(frame, duration=remaining)
                clips_to_stack.append(img_ending)
            elif visual_type == 'photo':
                # PHOTO: Interleaved Video → Freeze Frame (Ken Burns) → Video
                v2_dur = min(remaining / 2, 5.0)
                v2_start = max(start, end - v2_dur)
                v2 = video.subclipped(v2_start, min(end, video.duration))

                img_dur = dur - v1.duration - v2.duration
                if img_dur > 0:
                    frame = video.get_frame(min(mid, video.duration - 0.1))
                    img = ImageClip(frame, duration=img_dur)
                    
                    # EFFECT: Ken Burns (Subtle Zoom)
                    orig_w, orig_h = img.size
                    scale = 1.08
                    img = img.with_effects([
                        vfx.Resize(scale),
                        vfx.Crop(x_center=int(orig_w * scale) // 2, y_center=int(orig_h * scale) // 2, width=orig_w, height=orig_h)
                    ])
                    
                    clips_to_stack.insert(1, img)

                clips_to_stack.append(v2)
            else:
                # VIDEO/INTRO: Pure continuous footage, NO freeze frame
                # Extend beyond 'end' if narration is longer than clip range
                v_end = min(start + dur, video.duration)
                v_full = video.subclipped(start, v_end)
                
                # If still shorter than narration, take footage from further ahead
                if v_full.duration < dur - 0.1:
                    extra_needed = dur - v_full.duration
                    extra_start = min(v_end, video.duration - 0.1)
                    extra_end = min(extra_start + extra_needed, video.duration)
                    if extra_end > extra_start + 0.1:
                        extra = video.subclipped(extra_start, extra_end)
                        v_full = concatenate_videoclips([v_full, extra], method="chain")
                
                clips_to_stack = [v_full]

        # Combine & Force Duration
        # Optimization 2: Use "chain" instead of "compose" (identical results for same resolutions)
        final_seg_visual = concatenate_videoclips(clips_to_stack, method="chain")
        
        # EFFECT: Smooth Transition (Fade In) — uses FadeIn instead of CrossFadeIn to avoid mask dimension issues
        final_seg_visual = final_seg_visual.with_effects([vfx.FadeIn(0.4)])
        
        # EFFECT: Intro Flash (Klimaks)
        if is_intro:
            # Add a very brief white flash at the start
            flash = ColorClip(size=final_seg_visual.size, color=(255,255,255), duration=0.1)
            final_seg_visual = concatenate_videoclips([flash, final_seg_visual.subclipped(0.1)], method="compose")

        if abs(final_seg_visual.duration - dur) > 0.1:
            final_seg_visual = final_seg_visual.with_duration(dur)

        return final_seg_visual, seg_audio_path

    def _encode_batch(self, batch_clips, video_id, batch_idx):
        """Encode 1 batch (list of visual segments) → 1 MP4 file (Video Only)."""
        batch_output = os.path.join(self.temp_dir, f"batch_{video_id}_{batch_idx}.mp4")

        # Optimization 2: Use "chain" instead of "compose"
        batch_clip = concatenate_videoclips(batch_clips, method="chain")

        write_params = {
            "codec": self.gpu_codec or "libx264",
            "fps": 24,
            "preset": "fast" if self.gpu_codec else "ultrafast",
            "threads": 4,  # Optimization 3: Multi-core encoding
            "logger": None
        }
        # Optimization 1: Encode video-only (avoid slow Python audio mixing)
        batch_clip.write_videofile(batch_output, audio=False, **write_params)

        # Cleanup
        batch_clip.close()
        for clip in batch_clips:
            if isinstance(clip, ImageClip):
                clip.close()
        del batch_clips, batch_clip
        gc.collect()

        return batch_output

    def process_video(self, video_path, storyboard, voice=None, aspect_ratio="original", bgm_path=None, instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional.", volumes=None, sfx_path=None):
        video = None
        if volumes is None:
            # Mengubah default video menjadi 0 mutlak untuk menghindari copyright audio bocor
            volumes = {"narration": 100, "bgm": 50, "video": 0}
            
        # --- FIX BUG SFX CEPAT (CHIPMUNK) ---
        # MoviePy sering gagal decode MP3 (khususnya VBR) membuat audio SFX terdengar dicepatkan.
        # Kita convert dulu via FFmpeg ke standar WAV 44.1kHz sebelum mesin Python memprosesnya.
        if sfx_path and os.path.exists(sfx_path):
            safe_sfx_path = os.path.join(self.temp_dir, "safe_sfx_master.wav")
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", sfx_path, "-ar", "44100", "-ac", "2", safe_sfx_path]
            if self._run_ffmpeg_command(cmd):
                sfx_path = safe_sfx_path
                print(f"DEBUG: Converted SFX to safe WAV: {safe_sfx_path}")
                
        try:
            video = VideoFileClip(video_path)
            # SUPPORT BOTH: Flat segments (legacy) or Nested groups (new cinematic)
            groups_data = storyboard.get('groups', [])
            if groups_data:
                print(f"DEBUG: Processing Group-Based Storyboard ({len(groups_data)} groups found)")
                segments_data = []
                for g_idx, grp in enumerate(groups_data):
                    segments_data.extend(grp.get('segments', []))
            else:
                segments_data = storyboard.get('segments', [])

            video_id = storyboard.get('id', 'recap')
            total_segments = len(segments_data)
            total_batches = (total_segments + BATCH_SIZE - 1) // BATCH_SIZE

            print(f"DEBUG: Starting Elite Recap for Video #{video_id} ({total_segments} segments, {total_batches} batches of {BATCH_SIZE})")

            # 1. Voice Setup
            default_voice = 'id-ID-GadisNeural' if self.tts_provider == 'edge-tts' else 'jBpfuIE2acCO8z3wKNLl'
            selected_voice = voice if voice else default_voice

            # 2. Pre-generate all Audio (FASE 1)
            if not self._pre_generate_all_audio(segments_data, video_id, selected_voice, total_segments, instruction=instruction):
                print(f"ERROR: Audio generation failed for Video #{video_id}. Stopping.")
                return None
            # 3. Build & Encode in Batches
            rendered_batches = []
            current_batch = []
            audio_paths = []
            seg_durations = []
            batch_idx = 0
            
            duck_intervals = []
            current_video_time = 0.0

            for i, seg in enumerate(segments_data):
                is_last = (i == total_segments - 1)
                res = self._build_segment_clip(video, seg, i, video_id, is_last=is_last, sfx_path=sfx_path)
                if res is None: continue
                
                seg_clip, audio_path = res
                
                # Track duck intervals for BGM
                if seg.get('visual_type') == 'original_clip':
                    duck_intervals.append((current_video_time, current_video_time + seg_clip.duration))
                current_video_time += seg_clip.duration
                
                current_batch.append(seg_clip)
                audio_paths.append(audio_path)
                seg_durations.append(seg_clip.duration)
                print(f"DEBUG: Segment {i+1}/{total_segments} built.")

                # --- NEW TRANSITION INJECTION LOGIC ---
                visual_type = seg.get('visual_type', 'video')
                trans_type = None
                
                if visual_type == 'intro':
                    # Only append SFX black if the NEXT segment is the ending original_clip for intro
                    if i + 1 < len(segments_data) and segments_data[i+1].get('visual_type') == 'original_clip':
                        trans_type = 'sfx_black'
                elif visual_type == 'original_clip':
                    is_intro_oc = ((seg['end'] - seg['start']) <= 6.0)
                    if is_intro_oc:
                        if i == 0:  # Jika ini original_clip paling awal (Cold Open Intro)
                            trans_type = 'sfx_black'
                    else:
                        # Original clip Body (10s) -> 1 detik blank sesudahnya
                        trans_type = '1s_blank'
                elif visual_type in ['video', 'photo']:
                    trans_type = '1s_blank'
                
                # Jika ini adalah segmen terakhir (menutup jalannya video/freeze_last)
                if is_last or visual_type == 'freeze_last':
                    trans_type = None

                if trans_type:
                    from moviepy.audio.AudioClip import AudioClip
                    trans_dur = 1.0  # Default disamaratakan 1.0 detik jika file SFX kosong
                    t_sfx_audio = None
                    
                    if trans_type == 'sfx_black' and sfx_path and os.path.exists(sfx_path):
                        try:
                            t_sfx_audio = AudioFileClip(sfx_path)
                            trans_dur = t_sfx_audio.duration
                        except: pass
                    
                    t_vid = ColorClip(size=video.size, color=(0,0,0), duration=trans_dur)
                    t_audio_path = os.path.join(self.temp_dir, f"trans_{video_id}_{i}_{trans_type}.wav")
                    
                    if trans_type == 'sfx_black' and t_sfx_audio is not None:
                        import shutil
                        shutil.copy(sfx_path, t_audio_path)
                    else:
                        silence = AudioClip(lambda t: [0,0], duration=trans_dur, fps=44100)
                        silence.write_audiofile(t_audio_path, fps=44100, logger=None)
                        
                    current_video_time += t_vid.duration
                    
                    # Tambahkan klip transisi ke pipeline batch
                    current_batch.append(t_vid)
                    audio_paths.append(t_audio_path)
                    seg_durations.append(t_vid.duration)
                    print(f"DEBUG: Injected inter-segment transition: {trans_type} ({trans_dur}s).")

                if len(current_batch) >= BATCH_SIZE:
                    print(f"DEBUG: Encoding batch {batch_idx+1}/{total_batches}...")
                    batch_file = self._encode_batch(current_batch, video_id, batch_idx)
                    rendered_batches.append(batch_file)
                    current_batch = []
                    batch_idx += 1

            if current_batch:
                batch_file = self._encode_batch(current_batch, video_id, batch_idx)
                rendered_batches.append(batch_file)

            # 4. Final Concat & Audio Mastering
            if not rendered_batches: return None

            # A. Concat Video
            video_no_audio = os.path.join(self.temp_dir, f"video_no_audio_{video_id}.mp4")
            if len(rendered_batches) == 1:
                os.rename(rendered_batches[0], video_no_audio)
            else:
                concat_list = os.path.join(self.temp_dir, f"vconcat_{video_id}.txt")
                with open(concat_list, 'w') as f:
                    for rb in rendered_batches:
                        f.write(f"file '{os.path.abspath(rb).replace('\\', '/')}'\n")
                
                v_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", video_no_audio]
                if not self._run_ffmpeg_command(v_cmd): return None

            # B. Concat All TTS Audio (Force synchronization with exact WAV conversion)
            full_tts = os.path.join(self.temp_dir, f"full_tts_{video_id}.wav")
            aconcat_list = os.path.join(self.temp_dir, f"aconcat_{video_id}.txt")
            
            fixed_audio_paths = []
            print(f"DEBUG: Synchronizing {len(audio_paths)} audio segments to exact visual durations...")
            for idx, (ap, dur) in enumerate(zip(audio_paths, seg_durations)):
                fixed_ap = os.path.join(self.temp_dir, f"fixed_seg_{video_id}_{idx}.wav")
                # Use apad and -t to force exact audio length, removing accumulated MP3 padding drift
                cmd = [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", 
                    "-i", ap, 
                    "-af", "apad", "-t", str(dur), 
                    "-ar", "44100", "-ac", "2", 
                    fixed_ap
                ]
                self._run_ffmpeg_command(cmd)
                fixed_audio_paths.append(fixed_ap)

            with open(aconcat_list, 'w') as f:
                for ap in fixed_audio_paths:
                    f.write(f"file '{os.path.abspath(ap).replace('\\', '/')}'\n")
            
            a_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", aconcat_list, "-c", "copy", full_tts]
            if not self._run_ffmpeg_command(a_cmd): return None

            # C. Mix Audio & Mux Video (Final Master)
            # Mix: Narasi + Original
            final_output = os.path.join(self.temp_dir, f"final_{video_id}.mp4")
            total_dur = sum(seg_durations) # Use exact sum instead of possibly drifted audio duration
            
            v_vol = volumes.get('video', 5) / 100.0
            n_vol = volumes.get('narration', 100) / 100.0
            
            mix_cmd = [
                "ffmpeg", "-y",
                "-i", video_no_audio,     # [0:v]
                "-i", full_tts,           # [1:a] - Narasi
                "-i", video_path,         # [2:a] - Original
                "-filter_complex", 
                f"[2:a]atrim=0:{total_dur},volume={v_vol}[bg];[1:a]volume={n_vol}[n];[n][bg]amix=inputs=2:duration=first[a]",
                "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                final_output
            ]
            
            if not self._run_ffmpeg_command(mix_cmd): return None

            # 5. Add BGM if exists
            if bgm_path and os.path.exists(bgm_path):
                bgm_output = os.path.join(self.temp_dir, f"bgm_{video_id}.mp4")
                b_vol = volumes.get('bgm', 50) / 100.0
                duck_vol = 0.1  # Duck to 10% during original_clip
                
                if duck_intervals:
                    conds = "+".join([f"between(t,{s},{e})" for s, e in duck_intervals])
                    vol_filter = f"volume=eval=frame:volume='{duck_vol}*({conds}) + {b_vol}*(1-({conds}))'"
                else:
                    vol_filter = f"volume={b_vol}"
                
                mix_bgm = [
                    "ffmpeg", "-y", "-i", final_output, "-stream_loop", "-1", "-i", bgm_path,
                    "-filter_complex", f"[1:a]{vol_filter}[bgm];[0:a][bgm]amix=inputs=2:duration=first[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", bgm_output
                ]
                if self._run_ffmpeg_command(mix_bgm):
                    return os.path.abspath(bgm_output)

            return os.path.abspath(final_output)

        except Exception as e:
            print(f"CRITICAL RECAP ERROR: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if video: video.close()

    def _parse_timestamp(self, ts_str):
        """Parse HH:MM:SS, MM:SS, or seconds to float seconds."""
        ts_str = ts_str.strip()
        if not ts_str: return 0.0
        
        parts = ts_str.split(':')
        if len(parts) == 3: # HH:MM:SS
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2: # MM:SS
            return int(parts[0]) * 60 + float(parts[1])
        
        return float(ts_str)
