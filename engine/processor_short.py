import os
import gc
from moviepy import VideoFileClip, ImageClip, concatenate_videoclips, AudioFileClip, CompositeAudioClip
from processor_base import BaseVideoProcessor

class ShortProcessor(BaseVideoProcessor):
    def process_video(self, video_path, storyboard, voice=None, aspect_ratio="9:16", bgm_path=None, instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional.", volumes=None):
        video = None
        if volumes is None:
            volumes = {"narration": 100, "bgm": 50, "video": 5}
            
        try:
            video = VideoFileClip(video_path)
            segments_data = storyboard.get('segments', [])
            video_id = storyboard.get('id', 'short')
            total_segments = len(segments_data)
            
            print(f"DEBUG: Starting Shorts Processing for Video #{video_id} ({total_segments} segments)")

            # 1. Voice Setup
            default_voice = 'id-ID-GadisNeural' if self.tts_provider == 'edge-tts' else 'jBpfuIE2acCO8z3wKNLl'
            selected_voice = voice if voice else default_voice

            # 2. Pre-generate all Audio
            if not self._pre_generate_all_audio(segments_data, video_id, selected_voice, total_segments, instruction=instruction):
                print(f"ERROR: Audio generation failed for Video #{video_id}. Stopping.")
                return None

            # 3. Process segments (Opsi A: Render individually)
            rendered_segments = []
            target_w, target_h = (720, 1280) if aspect_ratio == "9:16" else (1280, 720)
            
            for i, seg in enumerate(segments_data):
                seg_output = os.path.join(self.temp_dir, f"sseg_{video_id}_{i}.mp4")
                ext = self._get_audio_ext()
                seg_audio_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}{ext}")
                
                if not os.path.exists(seg_audio_path): continue

                dur = self._get_audio_duration(seg_audio_path)
                start = float(seg['start'])
                visual_type = seg.get('visual_type', 'video')

                # A. Build Continuous Visual (Anti-Repeat Strategy)
                if i > 0 and 'last_visual_end' in locals():
                    if start < last_visual_end:
                        start = last_visual_end
                
                if start >= video.duration:
                    start = max(0, video.duration - dur - 1)

                end_raw = min(start + dur, video.duration)
                seg_visual = video.subclipped(start, end_raw)
                last_visual_end = start + dur

                if seg_visual.duration < (dur - 0.05):
                    last_f = seg_visual.get_frame(seg_visual.duration - 0.1)
                    freeze = ImageClip(last_f, duration=dur - seg_visual.duration)
                    seg_visual = concatenate_videoclips([seg_visual, freeze], method="compose")

                # B. Vertical Cropping & Resizing (Simplified for brevity as it's repetitive)
                curr_w, curr_h = seg_visual.size
                curr_ratio = curr_w / curr_h
                target_ratio = target_w / target_h

                if curr_ratio > target_ratio:
                    new_w = int(curr_h * target_ratio)
                    x_center = curr_w / 2
                    seg_visual = seg_visual.cropped(x1=x_center - new_w / 2, y1=0, x2=x_center + new_w / 2, y2=curr_h)
                else:
                    new_h = int(curr_w / target_ratio)
                    y_center = curr_h / 2
                    seg_visual = seg_visual.cropped(x1=0, y1=y_center - new_h / 2, x2=curr_w, y2=y_center + new_h / 2)
                
                seg_visual = seg_visual.resized(width=target_w, height=target_h)

                # C. Add Audio with Dynamic Volume
                seg_audio = None
                try:
                    seg_audio = AudioFileClip(seg_audio_path)
                    n_vol = volumes.get('narration', 100) / 100.0
                    v_vol = volumes.get('video', 5) / 100.0
                    
                    if seg_visual.audio:
                        final_audio = CompositeAudioClip([
                            seg_audio.with_volume_scaled(n_vol),
                            seg_visual.audio.with_volume_scaled(v_vol)
                        ])
                    else:
                        final_audio = seg_audio.with_volume_scaled(n_vol)
                    
                    final_seg_clip = seg_visual.with_audio(final_audio)
                except Exception as ae:
                    print(f"Warning: Failed to load audio segment {i}: {ae}")
                    final_seg_clip = seg_visual # Fallback to no audio if clip failed to load
                
                # D. Export Segment
                write_params = {
                    "codec": self.gpu_codec or "libx264",
                    "fps": 24,
                    "preset": "fast" if self.gpu_codec else "ultrafast",
                    "logger": None,
                    "audio_codec": "aac"
                }
                final_seg_clip.write_videofile(seg_output, **write_params)
                
                final_seg_clip.close()
                if seg_audio: seg_audio.close()
                rendered_segments.append(seg_output)
                gc.collect()

            # 4. Final Concat & BGM
            if not rendered_segments: return None
            
            concat_file = os.path.join(self.temp_dir, f"concat_s_{video_id}.txt")
            with open(concat_file, 'w') as f:
                for rs in rendered_segments:
                    f.write(f"file '{os.path.abspath(rs).replace('\\', '/')}'\n")

            final_output = os.path.join(self.temp_dir, f"final_s_{video_id}.mp4")
            concat_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", final_output]
            
            if self._run_ffmpeg_command(concat_cmd):
                if bgm_path and os.path.exists(bgm_path):
                    bgm_output = os.path.join(self.temp_dir, f"bgm_s_{video_id}.mp4")
                    b_vol = volumes.get('bgm', 50) / 100.0
                    mix_cmd = [
                        "ffmpeg", "-y", "-i", final_output, "-stream_loop", "-1", "-i", bgm_path,
                        "-filter_complex", f"[1:a]volume={b_vol}[bgm];[0:a][bgm]amix=inputs=2:duration=first[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", bgm_output
                    ]
                    if self._run_ffmpeg_command(mix_cmd):
                        return os.path.abspath(bgm_output)
                return os.path.abspath(final_output)

            return None
        except Exception as e:
            print(f"SHORT ERROR: {e}")
            return None
        finally:
            if video: video.close()
