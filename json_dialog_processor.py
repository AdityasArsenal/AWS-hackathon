#!/usr/bin/env python3
"""
Simple JSON Dialog Processor for Amazon Polly
Accepts JSON with character and dialog, returns voice audio
"""

import json
import sys
import os
sys.path.append('.')

from src.r import PollyTTS

# Your AWS credentials
import os
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")
AWS_REGION = "us-west-2"

# Global TTS instance
tts_instance = None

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
    
    return tts_instance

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
    # Process dialog from the text.json file
    audio_results, stitched_file = process_dialog_from_file()
    
    if audio_results:
        print("\n🎉 Dialog processing completed successfully!")
        if stitched_file:
            print(f"🎵 Final stitched audio: {stitched_file}")
    else:
        print("\n❌ Dialog processing failed!")
    
    print("\n" + "="*50)
    print("🔧 FUNCTION USAGE:")
    print("="*50)
    print("To use this in your code:")
    print()
    print("from json_dialog_processor import process_character_dialog_json, process_dialog_from_file, stitch_audio_files, stitch_temp_audios")
    print()
    print("# Method 1: Process from file with auto-stitching")
    print("audio_results, stitched_file = process_dialog_from_file('/path/to/your/dialog.json')")
    print()
    print("# Method 2: Process without stitching")
    print("audio_results, _ = process_dialog_from_file('/path/to/your/dialog.json', stitch_output=False)")
    print()
    print("# Method 3: Manual stitching from file list")
    print("filepaths = ['temp_audios/file1.mp3', 'temp_audios/file2.mp3']")
    print("stitched = stitch_audio_files(filepaths, 'output.mp3', gap_duration=1.0)")
    print()
    print("# Method 4: Stitch all files from temp_audios folder (NEW!)")
    print("stitched = stitch_temp_audios('temp_audios', 'final_output.mp3', gap_duration=1.0)")
    print()
    print("Character mappings:")
    tts = initialize_polly()
    tts.list_character_mappings()