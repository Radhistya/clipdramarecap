import os
import gc
import numpy as np
import subprocess
from moviepy import VideoFileClip, ImageClip, concatenate_videoclips, AudioFileClip, CompositeAudioClip, vfx
from processor_base import BaseVideoProcessor

class TreasureProcessor(BaseVideoProcessor):
    def process_video(self, video_path, storyboard, voice=None, aspect_ratio="9:16", bgm_path=None, instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional.", volumes=None):
        video = None
        if volumes is None:
            volumes = {"narration": 100, "bgm": 50, "video": 100} # Video set to 100% for highlight
            
        try:
            video = VideoFileClip(video_path)
            segments_data = storyboard.get('segments', [])
            video_id = storyboard.get('id', 'treasure')
            total_segments = len(segments_data)
            
            print(f"DEBUG: Starting Treasure Processing for Video #{video_id} ({total_segments} segments)")

            # 1. Voice Setup
            default_voice = 'id-ID-GadisNeural' if self.tts_provider == 'edge-tts' else 'jBpfuIE2acCO8z3wKNLl'
            selected_voice = voice if voice else default_voice

            # 2. Pre-generate all Audio (Specifically for Seg 0/Hook)
            if not self._pre_generate_all_audio(segments_data, video_id, selected_voice, total_segments, instruction=instruction):
                print(f"ERROR: Audio generation failed for Video #{video_id}. Stopping.")
                return None

            # 3. Process segments
            clips_to_concat = []
            target_w, target_h = (720, 1280) if aspect_ratio == "9:16" else (1280, 720)
            hook_actual_dur = 0
            
            for i, seg in enumerate(segments_data):
                visual_type = seg.get('visual_type', 'video')
                
                # A. Handle Hook Montage (Phase 1)
                if visual_type == "hook_montage":
                    ext = self._get_audio_ext()
                    seg_audio_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}{ext}")
                    if not os.path.exists(seg_audio_path): continue
                    
                    narration_dur = self._get_audio_duration(seg_audio_path)
                    hook_clips_data = seg.get('clips', [])
                    
                    montage_pieces = []
                    for j, clip_data in enumerate(hook_clips_data):
                        c_start = float(clip_data['start'])
                        c_end = float(clip_data['end'])
                        
                        # Subclip 2-3s
                        piece = video.subclipped(c_start, min(c_end, video.duration - 0.1))
                        
                        # Removed Zoom as requested by user
                        
                        piece = self._resize_and_crop(piece, target_w, target_h)
                        montage_pieces.append(piece)
                    
                    if not montage_pieces: continue
                    
                    # Concat montage pieces
                    hook_visual = concatenate_videoclips(montage_pieces, method="compose")
                    
                    # Safety: Match hook visual duration to narration duration
                    if hook_visual.duration < narration_dur:
                         hook_visual = hook_visual.with_effects([vfx.Loop(duration=narration_dur)])
                    else:
                         hook_visual = hook_visual.subclipped(0, narration_dur)
                    
                    # Add VO with High BGM
                    seg_audio = AudioFileClip(seg_audio_path)
                    n_vol = volumes.get('narration', 100) / 100.0
                    hook_visual = hook_visual.with_audio(seg_audio.with_volume_scaled(n_vol))
                    
                    clips_to_concat.append(hook_visual)
                
                # B. Handle Viral Scene (Phase 2)
                else:
                    v_start = float(seg.get('start', 0))
                    # CAP: Ensure viral scene doesn't exceed 100 seconds
                    v_end = float(seg.get('end', v_start + 60))
                    v_end = min(v_end, v_start + 100)
                    
                    # Safety: trim 0.1s to avoid EOF issues
                    end_raw = min(v_end, video.duration - 0.1)
                    
                    # Subclip
                    video_seg = video.subclipped(v_start, end_raw)
                    video_seg = self._resize_and_crop(video_seg, target_w, target_h)
                    
                    clips_to_concat.append(video_seg)

            # 4. Final Concat & Master Mix via FFmpeg
            if not clips_to_concat: return None
            
            # Concat all segments into one video (Video only for speed)
            final_video_visual = concatenate_videoclips(clips_to_concat, method="compose")
            
            # Save a temporary video-only file
            temp_video_path = os.path.join(self.temp_dir, f"temp_visual_{video_id}.mp4")
            final_video_visual.write_videofile(
                temp_video_path, 
                codec=self.gpu_codec or "libx264", 
                audio=True, # We keep internal audio for the viral part
                fps=24, 
                logger=None,
                preset="fast"
            )
            
            # Determine hook duration for ducking
            hook_dur = clips_to_concat[0].duration if segments_data[0].get('visual_type') == 'hook_montage' else 0
            
            # --- FINAL MIXING VIA FFMPEG (Robust way) ---
            final_output = os.path.join(self.temp_dir, f"final_treasure_{video_id}.mp4")
            
            # If no BGM, just use the video
            if not bgm_path or not os.path.exists(bgm_path):
                os.rename(temp_video_path, final_output)
            else:
                # BGM Ducking Mix:
                # Input 0: Video (with Narration & Original Audio)
                # Input 1: BGM
                # Filter: Ducking BGM based on hook_dur
                b_vol_high = volumes.get('bgm', 50) / 100.0
                b_vol_low = 0.05 # 5% volume during climax
                
                # BOOSTER: Make sure BGM is audible (amix averages volume, so we compensate)
                # We use 'weights' to prioritize narration/original audio but keep BGM present
                mix_cmd = [
                    "ffmpeg", "-y",
                    "-i", temp_video_path,
                    "-stream_loop", "-1", "-i", bgm_path,
                    "-filter_complex", 
                    f"[1:a]volume='if(lt(t,{hook_dur}),{b_vol_high},{b_vol_low})':eval=frame[bgm_ducked];"
                    f"[0:a][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=0:weights=1 1[a]",
                    "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest",
                    final_output
                ]
                
                print(f"DEBUG: Running Treasure Final Mix: {' '.join(mix_cmd)}")
                import subprocess
                subprocess.run(mix_cmd, check=True)

            # Cleanup
            for c in clips_to_concat: c.close()
            final_video_visual.close()
            gc.collect()
            
            return os.path.abspath(final_output)

        except Exception as e:
            print(f"TREASURE ERROR: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if video: video.close()

    def _resize_and_crop(self, clip, target_w, target_h):
        curr_w, curr_h = clip.size
        curr_ratio = curr_w / curr_h
        target_ratio = target_w / target_h

        if curr_ratio > target_ratio:
            # Clip is wider than target -> Crop sides
            new_w = int(curr_h * target_ratio)
            x_center = curr_w / 2
            clip = clip.cropped(x1=x_center - new_w / 2, y1=0, x2=x_center + new_w / 2, y2=curr_h)
        else:
            # Clip is taller than target -> Crop top/bottom
            new_h = int(curr_w / target_ratio)
            y_center = curr_h / 2
            clip = clip.cropped(x1=0, y1=y_center - new_h / 2, x2=curr_w, y2=y_center + new_h / 2)
        
        return clip.resized(width=target_w, height=target_h)
