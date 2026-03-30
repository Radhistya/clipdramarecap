import os
import asyncio
import subprocess
import mimetypes
import struct
import re
import time
from moviepy import AudioFileClip

class BaseVideoProcessor:
    def __init__(self, elevenlabs_key=None, gemini_key=None, tts_provider='elevenlabs', config=None):
        self.temp_dir = "temp_exports"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.tts_provider = tts_provider
        self.config = config or {}
        self.gpu_codec = self._detect_gpu_encoder()
        self.elevenlabs_client = None
        self.gemini_client = None
        
        self.murf_client = None
        
        if elevenlabs_key and tts_provider == 'elevenlabs':
            from elevenlabs.client import ElevenLabs
            cleaned_key = elevenlabs_key.strip()
            self.elevenlabs_client = ElevenLabs(api_key=cleaned_key)
            
        if gemini_key and tts_provider == 'gemini':
            from google import genai
            cleaned_key = gemini_key.strip()
            self.gemini_client = genai.Client(api_key=cleaned_key)

        if config.get('murfToken') and tts_provider == 'murf':
            try:
                from murf import Murf
                cleaned_key = config.get('murfToken').strip()
                self.murf_client = Murf(api_key=cleaned_key)
            except ImportError:
                print("Warning: Murf SDK not found. Please install with 'pip install murf'.")

    def _get_audio_ext(self):
        return ".wav" if self.tts_provider == "gemini" else ".mp3"

    @staticmethod
    def _get_audio_duration(file_path):
        """Get audio duration using tinytag (pure Python, instant)."""
        try:
            from tinytag import TinyTag
            tag = TinyTag.get(file_path)
            if tag.duration and tag.duration > 0:
                return tag.duration
        except Exception:
            pass
        try:
            clip = AudioFileClip(file_path)
            dur = clip.duration
            clip.close()
            return dur
        except Exception:
            return 5.0

    @staticmethod
    def _detect_gpu_encoder():
        """Detect available GPU encoder for FFmpeg."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-hide_banner", "-encoders"],
                capture_output=True, text=True, timeout=5
            )
            encoder_list = result.stdout
            for codec in ["h264_nvenc", "h264_amf", "h264_qsv"]:
                if codec in encoder_list:
                    return codec
        except Exception:
            pass
        return None

    def _generate_audio_elevenlabs(self, text, output_path, voice="jBpfuIE2acCO8z3wKNLl"):
        try:
            audio_generator = self.elevenlabs_client.text_to_speech.convert(
                text=text, voice_id=voice, model_id="eleven_multilingual_v2"
            )
            with open(output_path, 'wb') as f:
                for chunk in audio_generator:
                    if chunk: f.write(chunk)
            return True
        except Exception as e:
            print(f"ElevenLabs Error: {e}")
            if os.path.exists(output_path):
                try: os.remove(output_path)
                except: pass
            return False

    def _pre_generate_all_audio(self, segments_data, video_id, selected_voice, total_segments, instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional."):
        print(f"DEBUG: Pre-generating {total_segments} audio files ({self.tts_provider})...")
        narrations = {}
        for i, seg in enumerate(segments_data):
            narasi = seg.get('narasi_segmen', '').strip()
            if not narasi: continue
            
            if i == total_segments - 1:
                if "subscribe" not in narasi.lower() and "like" not in narasi.lower():
                    narasi += " Jangan lupa like dan subscribe untuk update cerita seru lainnya."
            narrations[i] = narasi

        if not narrations: return True

        if self.tts_provider == 'edge-tts':
            return self._batch_generate_edge_tts(narrations, video_id, selected_voice)
        elif self.tts_provider == 'gemini' and self.gemini_client:
            return self._batch_generate_gemini(narrations, video_id, selected_voice, instruction)
        elif self.tts_provider == 'elevenlabs' and self.elevenlabs_client:
            return self._batch_generate_elevenlabs(narrations, video_id, selected_voice)
        elif self.tts_provider == 'murf' and self.murf_client:
            return self._batch_generate_murf(narrations, video_id, selected_voice)
        
        print(f"Error: TTS Provider {self.tts_provider} is not configured correctly.")
        return False

    def _batch_generate_edge_tts(self, narrations, video_id, voice):
        import edge_tts
        failed = []

        async def _generate_one(sem, text, output_path, idx):
            async with sem:
                for attempt in range(3): # Retry up to 3 times
                    try:
                        communicate = edge_tts.Communicate(text, voice)
                        await communicate.save(output_path)
                        return # Success
                    except Exception as e:
                        print(f"Edge TTS Attempt {attempt+1} failed for Segment {idx}: {e}")
                        if attempt < 3:
                            await asyncio.sleep(5) # Wait before retry
                        else:
                            failed.append(idx)

        async def _run_all():
            # Lower semaphore to 5 for large batches to avoid 503 rate limiting
            sem = asyncio.Semaphore(5)
            tasks = []
            for i, narasi in narrations.items():
                output_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}.mp3")
                tasks.append(_generate_one(sem, narasi, output_path, i))
            if tasks: await asyncio.gather(*tasks)

        asyncio.run(_run_all())
        return len(failed) == 0

    def _batch_generate_elevenlabs(self, narrations, video_id, voice):
        for i, narasi in narrations.items():
            output_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}.mp3")
            if i > 0:
                print(f"DEBUG: Sleeping 60s to prevent ElevenLabs anti-abuse...")
                time.sleep(60)
            
            success = self._generate_audio_elevenlabs(narasi, output_path, voice)
            if not success:
                print(f"Critical: ElevenLabs failed on segment {i}. Stopping.")
                return False
        return True

    # --- Gemini TTS Logic ---
    def _batch_generate_gemini(self, narrations, video_id, voice, instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional."):
        """Generate Gemini TTS audio files (Supports native generative audio)."""
        count = 0
        for i, narasi in narrations.items():
            if count > 0 and count % 2 == 0:
                print(f"DEBUG: Sleeping 60s to prevent Gemini API rate limiting (max 3 RPM)...")
                time.sleep(60)
                
            output_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}.wav")
            success = self._generate_audio_gemini(narasi, output_path, voice, instruction)
            if not success:
                print(f"Critical: Gemini TTS failed on segment {i}. Stopping.")
                return False
            count += 1
        return True

    def _generate_audio_gemini(self, text, output_path, voice="Zephyr", instruction="Bicaralah dengan intonasi santai namun dramatis, seperti seorang narator recap film Indonesia yang profesional."):
        try:
            from google.genai import types
            
            # Using Gemini 2.5 Flash TTS (Generative Audio) as per user request
            model_id = "gemini-2.5-flash-preview-tts" 
            
            # Combine instruction with text for better delivery as per user requirement
            full_prompt = f"{instruction}\n\n{text}"
            contents = [types.Content(role="user", parts=[types.Part.from_text(text=full_prompt)])]
            
            generate_content_config = types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                    )
                )
            )
            
            audio_data = b""
            mime_type = "audio/L16;rate=24000" # Default
            
            for chunk in self.gemini_client.models.generate_content_stream(
                model=model_id,
                contents=contents,
                config=generate_content_config,
            ):
                if chunk.parts and chunk.parts[0].inline_data:
                    audio_data += chunk.parts[0].inline_data.data
                    mime_type = chunk.parts[0].inline_data.mime_type
            
            if audio_data:
                # Convert raw PCM to WAV
                wav_data = self._convert_to_wav(audio_data, mime_type)
                with open(output_path, "wb") as f:
                    f.write(wav_data)
                return True
            return False
        except Exception as e:
            print(f"Gemini TTS Error: {e}")
            return False

    def _convert_to_wav(self, audio_data: bytes, mime_type: str) -> bytes:
        parameters = self._parse_audio_mime_type(mime_type)
        bits_per_sample = parameters["bits_per_sample"]
        sample_rate = parameters["rate"]
        num_channels = 1
        data_size = len(audio_data)
        bytes_per_sample = bits_per_sample // 8
        block_align = num_channels * bytes_per_sample
        byte_rate = sample_rate * block_align
        chunk_size = 36 + data_size

        header = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF", chunk_size, b"WAVE", b"fmt ", 16, 1,
            num_channels, sample_rate, byte_rate, block_align,
            bits_per_sample, b"data", data_size
        )
        return header + audio_data

    def _parse_audio_mime_type(self, mime_type: str) -> dict:
        bits_per_sample = 16
        rate = 24000
        parts = mime_type.split(";")
        for param in parts:
            param = param.strip()
            if param.lower().startswith("rate="):
                try: rate = int(param.split("=", 1)[1])
                except: pass
            elif param.startswith("audio/L"):
                try: bits_per_sample = int(param.split("L", 1)[1])
                except: pass
        return {"bits_per_sample": bits_per_sample, "rate": rate}

    # --- Murf Gen2 Logic ---
    def _batch_generate_murf(self, narrations, video_id, voice):
        """Generate Murf (Gen2 or Falcon) TTS audio files."""
        model = self.config.get('murfModel', 'Gen2').upper()
        
        for i, narasi in narrations.items():
            output_path = os.path.join(self.temp_dir, f"seg_{video_id}_{i}.mp3")
            
            if model == "FALCON":
                success = self._generate_audio_murf_falcon(narasi, output_path, voice)
            else:
                success = self._generate_audio_murf(narasi, output_path, voice)
                
            if not success:
                print(f"Critical: Murf TTS ({model}) failed on segment {i}. Stopping.")
                return False
        return True

    def _generate_audio_murf(self, text, output_path, voice="Juliet"):
        """Generate Murf Gen2 TTS audio file using the provided SDK snippet."""
        try:
            # Gen2 usually uses the SDK as per previous implementation
            response = self.murf_client.text_to_speech.generate(
                voice_id=voice,
                style=self.config.get('murfStyle', 'Narration'),
                text=text,
                locale=self.config.get('murfLocale', 'id-ID')
            )
            
            import requests
            r = requests.get(response.audio_file)
            if r.status_code == 200:
                with open(output_path, 'wb') as f:
                    f.write(r.content)
                return True
            return False
        except Exception as e:
            print(f"Murf Gen2 Error: {e}")
            return False

    def _generate_audio_murf_falcon(self, text, output_path, voice="Hazel"):
        """Generate Murf Falcon TTS audio file using direct requests as per documentation."""
        try:
            import requests
            url = "https://global.api.murf.ai/v1/speech/stream"
            headers = {
                "api-key": self.config.get('murfToken', '').strip(),
                "Content-Type": "application/json"
            }
            data = {
                "voice_id": voice,
                "text": text,
                "locale": self.config.get('murfLocale', 'id-ID'),
                "model": "FALCON",
                "format": "MP3",
                "sampleRate": 24000,
                "channelType": "MONO"
            }
            
            # Using style if provided (though Falcon might not use it the same way as Gen2)
            if self.config.get('murfStyle'):
                data["style"] = self.config.get('murfStyle')

            response = requests.post(url, headers=headers, json=data, stream=True)
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=1024):
                        if chunk: f.write(chunk)
                return True
            else:
                print(f"Murf Falcon API Error: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"Murf Falcon Exception: {e}")
            return False

    # --- FFmpeg Utilities ---
    def _run_ffmpeg_command(self, cmd):
        """Helper to run ffmpeg commands safely."""
        try:
            print(f"DEBUG: Executing FFmpeg: {' '.join(cmd)}")
            subprocess.run(cmd, check=True, capture_output=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"FFmpeg Error: {e.stderr.decode()}")
            return False
