#!/usr/bin/env python3
"""
JSON to Audio Processor for Comic Book Narration
Processes comic book JSON format and generates audio using Amazon Polly
"""

import json
import sys
import os
import boto3
from botocore.exceptions import ClientError
sys.path.append('.')

from src.r import PollyTTS

# Your AWS credentials
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")
AWS_REGION = "us-west-2"

# S3 bucket for SFX files
SFX_BUCKET = "comic-sfx"

# Global TTS instance
tts_instance = None
s3_client = None

def initialize_polly():
    """Initialize the Polly TTS instance"""
    global tts_instance
    
    if tts_instance is None:
        tts_instance = PollyTTS(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN,
            region_name=AWS_REGION
        )
        # Load character voice mapping from ch_to_voice_map.json
        tts_instance.load_character_voices('ch_to_voice_map.json')
    
    return tts_instance

def initialize_s3():
    """Initialize S3 client"""
    global s3_client
    
    if s3_client is None:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN,
            region_name=AWS_REGION
        )
    
    return s3_client

def download_sfx_from_s3(sound_file, output_dir='temp_audios'):
    """
    Download SFX file from S3 bucket
    
    Args:
        sound_file: Name of the sound file in S3 bucket
        output_dir: Directory to save the downloaded file
    
    Returns:
        str: Path to downloaded file, or None if failed
    """
    try:
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Local file path
        local_path = os.path.join(output_dir, sound_file)
        
        # Check if file already exists
        if os.path.exists(local_path):
            print(f"   ✓ SFX already downloaded: {sound_file}")
            return local_path
        
        print(f"   📥 Downloading SFX from S3: {sound_file}")
        
        # Initialize S3 client
        s3 = initialize_s3()
        
        # Download file
        s3.download_file(SFX_BUCKET, sound_file, local_path)
        
        # Verify download
        if os.path.exists(local_path):
            file_size = os.path.getsize(local_path)
            print(f"   ✅ Downloaded: {sound_file} ({file_size / 1024:.2f} KB)")
            return local_path
        else:
            print(f"   ❌ Failed to download: {sound_file}")
            return None
            
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404' or error_code == 'NoSuchKey':
            print(f"   ❌ SFX file not found in S3: {sound_file}")
        elif error_code == 'AccessDenied':
            print(f"   ❌ Access denied to S3 file: {sound_file}")
        else:
            print(f"   ❌ S3 Error: {error_code} - {e.response['Error']['Message']}")
        return None
    except Exception as e:
        print(f"   ❌ Error downloading SFX: {e}")
        return None

def process_sequence_entry(entry, tts):
    """
    Process a single sequence entry from the comic JSON
    
    Args:
        entry: Sequence entry dict
        tts: PollyTTS instance
    
    Returns:
        tuple: (audio_data, filepath) or (None, filepath) for SFX
    """
    try:
        row_type = entry.get('row_type')
        
        # Handle SFX entries - download from S3
        if row_type == 'SFX':
            # SFX data is directly in the entry, not under 'raw'
            sound_file = entry.get('sound_file', '')
            character_name = entry.get('character_name', 'SFX_Character')
            
            if not sound_file:
                print(f"   ⚠️  SFX entry missing sound_file")
                return None
            
            # Check if this is an SFX_Character
            if character_name == 'SFX_Character' or 'sfx' in character_name.lower():
                print(f"   🔊 Processing SFX: {sound_file}")
                
                # Download SFX from S3
                sfx_path = download_sfx_from_s3(sound_file)
                
                if sfx_path:
                    # Return None for audio_data but the filepath for stitching
                    return (None, sfx_path)
                else:
                    print(f"   ⚠️  Failed to download SFX, skipping")
                    return None
            else:
                print(f"   ⏭️  Skipping non-SFX entry")
                return None
        
        # Process scene narration
        if row_type == 'scene_narration':
            text = entry.get('text', '')
            expression = entry.get('expression', 'unknown')
            
            if not text:
                return None
            
            # Map expression to SSML
            if expression == 'whisper':
                ssml_dialog = f"""<speak><prosody rate="slow" volume="x-soft">{text}</prosody></speak>"""
            elif expression == 'happy':
                ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{text}</prosody></speak>"""
            elif expression == 'sad':
                ssml_dialog = f"""<speak><prosody rate="slow" volume="soft">{text}</prosody></speak>"""
            elif expression == 'angry':
                ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{text}</prosody></speak>"""
            else:
                ssml_dialog = f"<speak>{text}</speak>"
            
            payload = {
                "character": "narrator",
                "dialog": ssml_dialog,
                "ssml": True
            }
            
            return tts.process_dialog_json(payload)
        
        # Process character turn
        elif row_type == 'character_turn':
            character_name = entry.get('character_name', '').strip()
            dialogue = entry.get('dialogue', '').strip()
            bubble_type = entry.get('bubble_type', 'speech')
            
            # Get expression from entry or use default
            expression = entry.get('expression', 'unknown')
            if not expression or expression == 'unknown':
                # Try to infer from bubble_type
                if bubble_type == 'narration':
                    expression = 'unknown'
                else:
                    expression = 'unknown'
            
            if not character_name or not dialogue:
                return None
            
            # Map expression to SSML
            if expression == 'whisper':
                ssml_dialog = f"""<speak><prosody rate="slow" volume="x-soft">{dialogue}</prosody></speak>"""
            elif expression == 'happy':
                ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialogue}</prosody></speak>"""
            elif expression == 'sad':
                ssml_dialog = f"""<speak><prosody rate="slow" volume="soft">{dialogue}</prosody></speak>"""
            elif expression == 'angry':
                ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialogue}</prosody></speak>"""
            else:
                ssml_dialog = f"<speak>{dialogue}</speak>"
            
            payload = {
                "character": character_name.lower(),
                "dialog": ssml_dialog,
                "ssml": True
            }
            
            return tts.process_dialog_json(payload)
        
        return None
        
    except Exception as e:
        print(f"❌ Error processing sequence entry: {e}")
        return None


def process_comic_json(json_file_path="/home/ady/prjs/AWShh/new.json", stitch_output=True):
    """
    Process comic book JSON format and generate audio
    
    Args:
        json_file_path: Path to the comic JSON file
        stitch_output: Whether to stitch all audio files together (default: True)
    
    Returns:
        tuple: (list of audio results, list of stitched files per page)
    """
    try:
        print("🎭 Processing Comic JSON to Audio")
        print("=" * 40)
        print(f"📁 Reading from: {json_file_path}")
        
        # Read the JSON file
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        # Initialize Polly
        tts = initialize_polly()
        
        all_audio_outputs = []
        page_audio_map = {}  # Map page_id to list of filepaths
        
        # Get pages
        pages = data.get('pages', [])
        
        if not pages:
            print("❌ No pages found in JSON")
            return (None, None)
        
        print(f"📄 Found {len(pages)} pages")
        
        # Process each page
        for page_index, page in enumerate(pages):
            page_id = page.get('page_id', f'page_{page_index + 1}')
            scenes = page.get('scenes', [])
            
            # Initialize list for this page
            page_audio_map[page_id] = []
            
            print(f"\n📖 Processing Page: {page_id}")
            print(f"   Scenes: {len(scenes)}")
            
            # Process each scene
            for scene_index, scene in enumerate(scenes):
                scene_number = scene.get('scene_number', scene_index + 1)
                sequence = scene.get('sequence', [])
                
                print(f"\n🎬 Scene {scene_number}: {len(sequence)} entries")
                
                # Process each sequence entry
                for entry_index, entry in enumerate(sequence):
                    row_type = entry.get('row_type', 'unknown')
                    print(f"   [{entry_index + 1}/{len(sequence)}] Processing {row_type}...")
                    
                    result = process_sequence_entry(entry, tts)
                    
                    if result:
                        audio_data, filepath = result
                        # For SFX, audio_data will be None but filepath will exist
                        if filepath:
                            all_audio_outputs.append(result)
                            page_audio_map[page_id].append(filepath)
                            if audio_data:
                                print(f"      ✅ Generated: {os.path.basename(filepath)}")
                            else:
                                print(f"      ✅ Downloaded SFX: {os.path.basename(filepath)}")
        
        print(f"\n🎉 Total audio files generated: {len(all_audio_outputs)}")
        
        # Stitch audio files per page
        stitched_files = []
        if stitch_output:
            # Create stitched_audios directory
            os.makedirs('stitched_audios', exist_ok=True)
            
            print(f"\n🔗 Stitching audio files by page...")
            
            for page_id, filepaths in page_audio_map.items():
                if not filepaths:
                    print(f"   ⚠️  No audio files for page: {page_id}")
                    continue
                
                # Create safe filename from page_id
                safe_page_name = page_id.replace('/', '_').replace('\\', '_')
                output_filename = f"stitched_audios/{safe_page_name}.mp3"
                
                print(f"\n📄 Page: {page_id}")
                print(f"   Files: {len(filepaths)}")
                
                stitched_file = stitch_audio_files(
                    filepaths, 
                    output_filename=output_filename, 
                    gap_duration=1.0
                )
                
                if stitched_file:
                    stitched_files.append(stitched_file)
                    print(f"   ✅ Stitched: {output_filename}")
            
            print(f"\n🎉 Created {len(stitched_files)} stitched audio files in 'stitched_audios/' folder")
            return (all_audio_outputs, stitched_files)
        
        return (all_audio_outputs, None)
        
    except FileNotFoundError:
        print(f"❌ File not found: {json_file_path}")
        return (None, None)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON format: {e}")
        return (None, None)
    except Exception as e:
        print(f"❌ Error processing file: {e}")
        import traceback
        traceback.print_exc()
        return (None, None)


def process_character_dialog_json(json_input):
    """
    Extended: supports expression-based SSML tone control
    and multi-dialog scene JSON
    
    Args:
        json_input: JSON string or dict with format:
                   Single dialog:
                   {
                       "character": "batman",
                       "dialog": "hi im batman",
                       "expression": "sad"
                   }
                   
                   Multi-dialog scene:
                   {
                       "scene": "dark room",
                       "dialogs": [
                           {"character": "batman", "dialog": "...", "expression": "sad"},
                           {"character": "catwoman", "dialog": "...", "expression": "happy"}
                       ]
                   }
    
    Returns:
        list: List of tuples (audio_data, filepath) for each generated audio
    """
    try:
        tts = initialize_polly()
        
        # Accept string or dict
        if isinstance(json_input, str):
            data = json.loads(json_input)
        else:
            data = json_input
        
        # Handle scene JSON with multiple dialogs
        if "dialogs" in data:
            audio_outputs = []
            for entry in data["dialogs"]:
                character = entry.get("character", "").lower()
                dialog = entry.get("dialog", "")
                expression = entry.get("expression", "").lower()
                
                # SSML mapping - Neural voices support volume and rate, but NOT pitch
                if expression == "happy":
                    ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialog}</prosody></speak>"""
                elif expression == "sad":
                    ssml_dialog = f"""<speak><prosody rate="slow" volume="soft">{dialog}</prosody></speak>"""
                elif expression == "angry":
                    ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialog}</prosody></speak>"""
                elif expression == "whisper":
                    ssml_dialog = f"""<speak><prosody rate="slow" volume="x-soft">{dialog}</prosody></speak>"""
                else:
                    # default fallback
                    ssml_dialog = f"<speak>{dialog}</speak>"
                
                # Build request JSON PollyTTS expects
                payload = {
                    "character": character,
                    "dialog": ssml_dialog,
                    "ssml": True
                }
                
                result = tts.process_dialog_json(payload)
                audio_outputs.append(result)
            
            return audio_outputs
        
        # ---- Single dialog mode (old behaviour but with emotion support) ----
        character = data.get("character", "").lower()
        dialog = data.get("dialog", "")
        expression = data.get("expression", "").lower()
        
        # SSML mapping - Neural voices support volume and rate, but NOT pitch
        if expression == "happy":
            ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialog}</prosody></speak>"""
        elif expression == "sad":
            ssml_dialog = f"""<speak><prosody rate="slow" volume="soft">{dialog}</prosody></speak>"""
        elif expression == "angry":
            ssml_dialog = f"""<speak><prosody rate="fast" volume="loud">{dialog}</prosody></speak>"""
        elif expression == "whisper":
            ssml_dialog = f"""<speak><prosody rate="slow" volume="x-soft">{dialog}</prosody></speak>"""
        else:
            ssml_dialog = f"<speak>{dialog}</speak>"
        
        payload = {
            "character": character,
            "dialog": ssml_dialog,
            "ssml": True
        }
        
        return tts.process_dialog_json(payload)
        
    except Exception as e:
        print(f"❌ Error processing dialog: {e}")
        return None

def process_dialog_from_file(json_file_path="/home/ady/prjs/AWShh/text.json", stitch_output=True):
    """
    Process dialog from JSON file (supports both single and multi-scene format)
    
    Args:
        json_file_path: Path to the JSON file containing character dialog
        stitch_output: Whether to stitch all audio files together (default: True)
    
    Returns:
        tuple: (list of audio results, stitched_filepath if stitch_output=True)
    """
    try:
        print("🎭 Processing Dialog from File")
        print("=" * 40)
        print(f"📁 Reading from: {json_file_path}")
        
        # Read the JSON file
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        all_audio_outputs = []
        all_filepaths = []
        
        # Check if it's an array of scenes
        if isinstance(data, list):
            print(f"📄 Loaded {len(data)} scenes")
            
            for scene_index, scene_data in enumerate(data):
                print(f"\n🎬 Processing Scene {scene_index + 1}")
                print(f"   Scene: {scene_data.get('scene', 'Unknown')}")
                
                # First, generate audio for the scene description
                scene_description = scene_data.get('scene', '')
                if scene_description:
                    scene_payload = {
                        "character": "scene",
                        "dialog": scene_description
                    }
                    
                    print(f"🎭 Generating scene narration: '{scene_description}'")
                    result = process_character_dialog_json(scene_payload)
                    if result:
                        audio_data, filepath = result
                        if audio_data and filepath:
                            all_audio_outputs.append(result)
                            all_filepaths.append(filepath)
                            print(f"✅ Scene audio generated: {len(audio_data)} bytes")
                
                # Then process all dialogs in this scene
                if "dialogs" in scene_data:
                    print(f"   Processing {len(scene_data['dialogs'])} dialogs...")
                    dialog_results = process_character_dialog_json(scene_data)
                    if dialog_results:
                        for result in dialog_results:
                            if result:
                                audio_data, filepath = result
                                if audio_data and filepath:
                                    all_audio_outputs.append(result)
                                    all_filepaths.append(filepath)
                        print(f"✅ Dialog audios generated: {len(dialog_results)} files")
            
            print(f"\n🎉 Total audio files generated: {len(all_audio_outputs)}")
            
            # Debug: Show all collected filepaths
            print(f"\n📋 Collected {len(all_filepaths)} filepaths for stitching:")
            for i, fp in enumerate(all_filepaths):
                print(f"   {i+1}. {fp}")
            
            # Stitch all audio files together
            if stitch_output and all_filepaths:
                print(f"\n🔗 Starting stitching process...")
                stitched_file = stitch_audio_files(all_filepaths, output_filename='final_output.mp3', gap_duration=1.0)
                return (all_audio_outputs, stitched_file)
            elif stitch_output:
                print("⚠️  No filepaths to stitch!")
            
            return (all_audio_outputs, None)
            
        # Handle single scene format (backward compatibility)
        elif "dialogs" in data:
            print(f"📄 Loaded single scene with {len(data['dialogs'])} dialogs")
            
            # Generate scene narration if present
            scene_description = data.get('scene', '')
            if scene_description:
                scene_payload = {
                    "character": "scene",
                    "dialog": scene_description
                }
                
                print(f"🎭 Generating scene narration: '{scene_description}'")
                result = process_character_dialog_json(scene_payload)
                if result:
                    audio_data, filepath = result
                    if audio_data and filepath:
                        all_audio_outputs.append(result)
                        all_filepaths.append(filepath)
            
            # Process dialogs
            dialog_results = process_character_dialog_json(data)
            if dialog_results:
                for result in dialog_results:
                    if result:
                        audio_data, filepath = result
                        if audio_data and filepath:
                            all_audio_outputs.append(result)
                            all_filepaths.append(filepath)
            
            # Stitch all audio files together
            if stitch_output and all_filepaths:
                stitched_file = stitch_audio_files(all_filepaths, output_filename='final_output.mp3', gap_duration=1.0)
                return (all_audio_outputs, stitched_file)
            
            return (all_audio_outputs, None)
            
        else:
            # Single dialog format
            print(f"📄 Loaded single dialog:")
            print(f"   Character: {data.get('character', 'Unknown')}")
            print(f"   Dialog: {data.get('dialog', 'No dialog')[:100]}...")
            
            result = process_character_dialog_json(data)
            if result:
                audio_data, filepath = result
                if audio_data and filepath:
                    return ([result], filepath if not stitch_output else None)
            return (None, None)
            
    except FileNotFoundError:
        print(f"❌ File not found: {json_file_path}")
        return (None, None)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON format: {e}")
        return (None, None)
    except Exception as e:
        print(f"❌ Error processing file: {e}")
        import traceback
        traceback.print_exc()
        return (None, None)

def get_character_voice_mapping():
    """Get the current character to voice mapping"""
    tts = initialize_polly()
    return tts.character_voices

def add_character_mapping(character_name, voice_id, engine='neural', description=''):
    """
    Add a new character voice mapping
    
    Args:
        character_name: Name of the character
        voice_id: Polly voice ID (e.g., 'Matthew', 'Joanna')
        engine: Voice engine ('neural', 'standard')
        description: Optional description
    """
    try:
        # Load current mappings
        with open('character_voices.json', 'r') as f:
            config = json.load(f)
        
        # Add new mapping
        config['character_voice_mapping'][character_name.lower()] = {
            'voice_id': voice_id,
            'engine': engine,
            'description': description
        }
        
        # Save updated mappings
        with open('character_voices.json', 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✅ Added mapping: {character_name} → {voice_id}")
        
        # Reload mappings in TTS instance
        global tts_instance
        if tts_instance:
            tts_instance.load_character_voices()
            
    except Exception as e:
        print(f"❌ Error adding character mapping: {e}")

def stitch_audio_files(audio_filepaths, output_filename='final_output.mp3', gap_duration=1.0):
    """
    Stitch multiple audio files together with gaps between them using ffmpeg
    
    Args:
        audio_filepaths: List of paths to audio files to stitch (in order)
        output_filename: Name of the output file
        gap_duration: Duration of silence between audio files in seconds (default: 1.0)
    
    Returns:
        str: Path to the stitched audio file
    """
    try:
        import subprocess
        import tempfile
        
        print("\n🎬 Stitching Audio Files")
        print("=" * 50)
        print(f"📁 Input files: {len(audio_filepaths)}")
        print(f"⏱️  Gap duration: {gap_duration} seconds")
        
        if not audio_filepaths:
            print("❌ No audio files to stitch!")
            return None
        
        # Filter out None values and non-existent files
        valid_filepaths = []
        for filepath in audio_filepaths:
            if filepath and os.path.exists(filepath):
                valid_filepaths.append(filepath)
            elif filepath:
                print(f"   ⚠️  Skipping missing file: {filepath}")
        
        if not valid_filepaths:
            print("❌ No valid audio files found!")
            return None
        
        print(f"\n📋 Processing {len(valid_filepaths)} files in order:")
        for i, filepath in enumerate(valid_filepaths):
            print(f"   {i+1}. {os.path.basename(filepath)}")
        
        # Create a temporary file list for ffmpeg concat
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            concat_file = f.name
            
            for i, filepath in enumerate(valid_filepaths):
                # Write file path
                f.write(f"file '{os.path.abspath(filepath)}'\n")
                
                # Add silence between files (except after last file)
                if i < len(valid_filepaths) - 1 and gap_duration > 0:
                    # Create a silent audio segment using ffmpeg
                    silence_file = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False).name
                    silence_cmd = [
                        'ffmpeg', '-f', 'lavfi', '-i', f'anullsrc=r=44100:cl=stereo',
                        '-t', str(gap_duration), '-q:a', '9', '-acodec', 'libmp3lame',
                        '-y', silence_file
                    ]
                    subprocess.run(silence_cmd, capture_output=True, check=True)
                    f.write(f"file '{os.path.abspath(silence_file)}'\n")
        
        print(f"\n🔗 Stitching files with ffmpeg...")
        
        # Use ffmpeg to concatenate
        ffmpeg_cmd = [
            'ffmpeg', '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy', '-y', output_filename
        ]
        
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        
        # Clean up temp file
        os.unlink(concat_file)
        
        if result.returncode != 0:
            print(f"❌ FFmpeg error: {result.stderr}")
            return None
        
        # Verify the file was created
        if os.path.exists(output_filename):
            file_size = os.path.getsize(output_filename)
            print(f"✅ Stitching complete!")
            print(f"📦 File size: {file_size / 1024:.2f} KB")
            print(f"🎵 Output file: {os.path.abspath(output_filename)}")
            return os.path.abspath(output_filename)
        else:
            print(f"❌ Failed to create output file: {output_filename}")
            return None
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running ffmpeg: {e}")
        return None
    except Exception as e:
        print(f"❌ Error stitching audio: {e}")
        import traceback
        traceback.print_exc()
        return None


def stitch_temp_audios(temp_folder='temp_audios', output_filename='final_output.mp3', gap_duration=1.0):
    """
    Process and stitch all audio files from temp_audios folder in creation order using ffmpeg
    
    Args:
        temp_folder: Path to the folder containing audio files (default: 'temp_audios')
        output_filename: Name of the output stitched file (default: 'final_output.mp3')
        gap_duration: Duration of silence between audio files in seconds (default: 1.0)
    
    Returns:
        str: Path to the stitched audio file, or None if failed
    """
    try:
        import subprocess
        import tempfile
        
        print("\n🎬 Stitching Audio Files from Temp Folder")
        print("=" * 50)
        print(f"📁 Folder: {temp_folder}")
        
        # Check if folder exists
        if not os.path.exists(temp_folder):
            print(f"❌ Folder not found: {temp_folder}")
            return None
        
        # Get all MP3 files from the folder
        audio_files = []
        for filename in os.listdir(temp_folder):
            if filename.endswith('.mp3'):
                filepath = os.path.join(temp_folder, filename)
                # Get file creation time for sorting
                creation_time = os.path.getctime(filepath)
                audio_files.append((filepath, creation_time))
        
        if not audio_files:
            print(f"❌ No MP3 files found in {temp_folder}")
            return None
        
        # Sort by creation time (oldest first)
        audio_files.sort(key=lambda x: x[1])
        
        # Extract just the filepaths in order
        ordered_filepaths = [filepath for filepath, _ in audio_files]
        
        print(f"📋 Found {len(ordered_filepaths)} audio files (sorted by creation time):")
        for i, filepath in enumerate(ordered_filepaths):
            print(f"   {i+1}. {os.path.basename(filepath)}")
        
        # Create a temporary file list for ffmpeg concat
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            concat_file = f.name
            
            for i, filepath in enumerate(ordered_filepaths):
                # Write file path
                f.write(f"file '{os.path.abspath(filepath)}'\n")
                
                # Add silence between files (except after last file)
                if i < len(ordered_filepaths) - 1 and gap_duration > 0:
                    # Create a silent audio segment using ffmpeg
                    silence_file = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False).name
                    silence_cmd = [
                        'ffmpeg', '-f', 'lavfi', '-i', f'anullsrc=r=44100:cl=stereo',
                        '-t', str(gap_duration), '-q:a', '9', '-acodec', 'libmp3lame',
                        '-y', silence_file
                    ]
                    subprocess.run(silence_cmd, capture_output=True, check=True)
                    f.write(f"file '{os.path.abspath(silence_file)}'\n")
        
        print(f"\n🔗 Stitching files with ffmpeg and {gap_duration}s gaps...")
        
        # Use ffmpeg to concatenate
        ffmpeg_cmd = [
            'ffmpeg', '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy', '-y', output_filename
        ]
        
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        
        # Clean up temp file
        os.unlink(concat_file)
        
        if result.returncode != 0:
            print(f"❌ FFmpeg error: {result.stderr}")
            return None
        
        # Verify the file was created
        if os.path.exists(output_filename):
            file_size = os.path.getsize(output_filename)
            print(f"✅ Stitching complete!")
            print(f"📦 File size: {file_size / 1024:.2f} KB")
            print(f"🎵 Output file: {os.path.abspath(output_filename)}")
            return os.path.abspath(output_filename)
        else:
            print(f"❌ Failed to create output file: {output_filename}")
            return None
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running ffmpeg: {e}")
        return None
    except Exception as e:
        print(f"❌ Error stitching audio: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    # Process comic JSON file
    audio_results, stitched_files = process_comic_json()
    
    if audio_results:
        print("\n🎉 Comic audio processing completed successfully!")
        if stitched_files:
            print(f"🎵 Created {len(stitched_files)} stitched audio files:")
            for sf in stitched_files:
                print(f"   - {sf}")
    else:
        print("\n❌ Comic audio processing failed!")
    
    print("\n" + "="*50)
    print("🔧 FUNCTION USAGE:")
    print("="*50)
    print("To use this in your code:")
    print()
    print("from json_to_audio import process_comic_json, stitch_audio_files, stitch_temp_audios")
    print()
    print("# Method 1: Process comic JSON with auto-stitching by page")
    print("audio_results, stitched_files = process_comic_json('/path/to/comic.json')")
    print()
    print("# Method 2: Process without stitching")
    print("audio_results, _ = process_comic_json('/path/to/comic.json', stitch_output=False)")
    print()
    print("# Method 3: Stitch all files from temp_audios folder")
    print("stitched = stitch_temp_audios('temp_audios', 'final_output.mp3', gap_duration=1.0)")
    print()
    print("Character mappings:")
    tts = initialize_polly()
    tts.list_character_mappings()