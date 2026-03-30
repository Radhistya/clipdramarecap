import os
import subprocess
import json
from processor_base import BaseVideoProcessor

class EditorProcessor(BaseVideoProcessor):
    def __init__(self, tts_provider='edge-tts', config=None):
        super().__init__(tts_provider=tts_provider, config=config)

    def process_edit(self, input_video, edit_config):
        """
        Applies edits like speed, orientation, watermarks, and BGM using FFmpeg.
        edit_config: {
            "speed": 1.0,
            "orientation": "original",
            "watermarks": [{"type": "text"|"image", "content": "...", "x": 0-100, "y": 0-100, "scale": 1.0}],
            "bgm": {"path": "...", "volume": 100},
            "output_dir": "..."
        }
        """
        output_filename = f"edited_{os.path.basename(input_video)}"
        output_path = os.path.join(edit_config.get('output_dir', 'temp_exports'), output_filename)
        
        speed = edit_config.get('speed', 1.0)
        orientation = edit_config.get('orientation', 'original')
        bgm = edit_config.get('bgm')
        watermarks = edit_config.get('watermarks', [])

        # --- BUILD FFMPEG COMMAND ---
        cmd = [self.ffmpeg_path, "-y", "-i", input_video]
        
        # Add BGM input if exists
        filter_inputs = 1
        if bgm and os.path.exists(bgm['path']):
            cmd += ["-i", bgm['path']]
            filter_inputs += 1

        # Complexity: Building the Filter Complex
        # 1. Base Scaling/Orientation
        # 2. Speed Adjustment (setpts for video, atempo for audio)
        # 3. Watermarks (overlay)
        
        filters = []
        
        # Start with base video [0:v]
        current_v = "[0:v]"
        current_a = "[0:a]"

        # A. Speed Adjustment
        if speed != 1.0:
            # Video PTS
            filters.append(f"{current_v}setpts={1/speed}*PTS[v_speed]")
            current_v = "[v_speed]"
            # Audio Tempo
            # atempo limit is 0.5 to 2.0. We should chain if outside range, but editor is limited to 0.5-2.0
            filters.append(f"{current_a}atempo={speed}[a_speed]")
            current_a = "[a_speed]"

        # B. Orientation / Aspect Ratio
        if orientation != 'original':
            target_w, target_h = (1920, 1080) if orientation == '16:9' else (1080, 1920)
            # Use Force Original Aspect Ratio and Padding (Letterbox)
            filters.append(f"{current_v}scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2[v_res]")
            current_v = "[v_res]"

        # C. Watermarks & Logos
        for i, wm in enumerate(watermarks):
            layer_name = f"v_wm_{i}"
            if wm['type'] == 'text':
                # Sanitize text
                safe_text = wm['content'].replace(":", "\\:").replace("'", "")
                # Convert percentage to FFmpeg coordinates
                x_pos = f"(w*{wm['x']/100})"
                y_pos = f"(h*{wm['y']/100})"
                # Font size scaled by video height
                font_size = f"(h*0.05*{wm.get('scale', 1.0)})"
                
                filters.append(f"{current_v}drawtext=text='{safe_text}':x={x_pos}:y={y_pos}:fontsize={font_size}:fontcolor=white:shadowcolor=black@0.5:shadowx=2:shadowy=2[{layer_name}]")
                current_v = f"[{layer_name}]"
                
            elif wm['type'] == 'image' and os.path.exists(wm['content']):
                # We need to add image as input first
                img_idx = filter_inputs
                cmd += ["-i", wm['content']]
                filter_inputs += 1
                
                # Scale the image based on video height
                filters.append(f"[{img_idx}:v]scale=w=h*0.2*{wm.get('scale', 1.0)}:h=-1[wm_{i}_scaled]")
                
                x_pos = f"(W*{wm['x']/100})"
                y_pos = f"(H*{wm['y']/100})"
                
                filters.append(f"{current_v}[wm_{i}_scaled]overlay=x={x_pos}:y={y_pos}[{layer_name}]")
                current_v = f"[{layer_name}]"

        # D. Audio Mixing (BGM)
        if bgm and os.path.exists(bgm['path']):
            # [1:a] is our BGM
            bgm_vol = bgm.get('volume', 50) / 100
            filters.append(f"[1:a]volume={bgm_vol}[bgm_vol]")
            filters.append(f"{current_a}[bgm_vol]amix=inputs=2:duration=first[a_final]")
            current_a = "[a_final]"

        # Finalize command
        if filters:
            cmd += ["-filter_complex", ";".join(filters)]
            cmd += ["-map", current_v]
            if current_a != "[0:a]" or bgm: # Map final audio if changed
                cmd += ["-map", current_a]
            else:
                cmd += ["-map", "0:a"]
        else:
            cmd += ["-map", "0:v", "-map", "0:a"]

        # Quality & Speed settings
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k"]
        cmd.append(output_path)

        print(f"DEBUG: Run FFmpeg Editor: {' '.join(cmd)}")
        try:
            subprocess.run(cmd, check=True)
            return output_path
        except Exception as e:
            print(f"FFmpeg Edit Error: {e}")
            return None
