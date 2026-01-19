#!/usr/bin/env python3
"""
Test the stitch_temp_audios function
"""

from json_dialog_processor import stitch_temp_audios

if __name__ == "__main__":
    print("🎵 Testing stitch_temp_audios function")
    print("=" * 50)
    print()
    print("This will stitch all MP3 files in the temp_audios folder")
    print("in the order they were created (downloaded).")
    print()
    
    # Stitch all audio files from temp_audios folder
    result = stitch_temp_audios(
        temp_folder='temp_audios',
        output_filename='final_output.mp3',
        gap_duration=1.0
    )
    
    if result:
        print(f"\n✅ Success! Stitched audio saved to: {result}")
    else:
        print("\n❌ Failed to stitch audio files")
        print("\nMake sure:")
        print("1. temp_audios folder exists")
        print("2. There are MP3 files in the folder")
        print("3. pydub is installed: pip install pydub")
        print("4. ffmpeg is installed: sudo pacman -S ffmpeg (Arch Linux)")