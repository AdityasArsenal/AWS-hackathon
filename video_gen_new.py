#!/usr/bin/env python3
"""
Video Generator for Comic Book Pages
Downloads images from S3 and generates videos with corresponding audio
"""

import os
import json
import boto3
from botocore.exceptions import ClientError
from moviepy import ImageClip, AudioFileClip

# AWS credentials from environment variables
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-west-2")

# S3 bucket and folder from environment variables (with defaults)
S3_BUCKET = os.getenv("S3_BUCKET", "input-comic-images")
S3_PREFIX = os.getenv("S3_PREFIX", "cdc_7-9/")

# File paths from environment variables (with defaults)
JSON_FILE_PATH = os.getenv("COMIC_JSON_PATH", "new.json")
AUDIO_DIR = os.getenv("AUDIO_DIR", "stitched_audios")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output_videos")
IMAGE_DIR = os.getenv("IMAGE_DIR", "downloaded_images")

def initialize_s3():
    """Initialize S3 client"""
    return boto3.client(
        's3',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        aws_session_token=AWS_SESSION_TOKEN,
        region_name=AWS_REGION
    )

def download_image_from_s3(page_id, output_dir=None):
    """
    Download image from S3 bucket
    
    Args:
        page_id: Page ID from JSON (e.g., 'cdc_7-9/page_1.jpg')
        output_dir: Directory to save the downloaded image (defaults to IMAGE_DIR env var)
    
    Returns:
        str: Path to downloaded image, or None if failed
    """
    if output_dir is None:
        output_dir = IMAGE_DIR
    
    try:
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Extract filename from page_id
        filename = os.path.basename(page_id)
        local_path = os.path.join(output_dir, filename)
        
        # Check if file already exists
        if os.path.exists(local_path):
            print(f"   ✓ Image already downloaded: {filename}")
            return local_path
        
        print(f"   📥 Downloading image from S3: {page_id}")
        
        # Initialize S3 client
        s3 = initialize_s3()
        
        # Download file
        s3.download_file(S3_BUCKET, page_id, local_path)
        
        # Verify download
        if os.path.exists(local_path):
            file_size = os.path.getsize(local_path)
            print(f"   ✅ Downloaded: {filename} ({file_size / 1024:.2f} KB)")
            return local_path
        else:
            print(f"   ❌ Failed to download: {filename}")
            return None
            
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404' or error_code == 'NoSuchKey':
            print(f"   ❌ Image not found in S3: {page_id}")
        elif error_code == 'AccessDenied':
            print(f"   ❌ Access denied to S3 file: {page_id}")
        else:
            print(f"   ❌ S3 Error: {error_code} - {e.response['Error']['Message']}")
        return None
    except Exception as e:
        print(f"   ❌ Error downloading image: {e}")
        return None

def generate_video(image_path, audio_path, out_path):
    """
    Generate video from image and audio
    
    Args:
        image_path: Path to the image file
        audio_path: Path to the audio file
        out_path: Output video path
    """
    try:
        print(f"   🎬 Creating video: {os.path.basename(out_path)}")
        
        # Load the audio clip
        audio = AudioFileClip(audio_path)
        
        # Load the image and set its duration
        video = ImageClip(image_path).with_duration(audio.duration)
        
        # Set the audio
        video = video.with_audio(audio)
        
        # Write the file
        video.write_videofile(out_path, fps=24, verbose=False, logger=None)
        
        print(f"   ✅ Video created: {out_path}")
        
    except Exception as e:
        print(f"   ❌ Error creating video: {e}")

def generate_videos_from_json(json_file_path=None, 
                               audio_dir=None,
                               output_dir=None):
    """
    Generate videos for all pages in the comic JSON
    
    Args:
        json_file_path: Path to the comic JSON file (defaults to JSON_FILE_PATH env var)
        audio_dir: Directory containing stitched audio files (defaults to AUDIO_DIR env var)
        output_dir: Directory to save output videos (defaults to OUTPUT_DIR env var)
    
    Returns:
        list: Paths to generated video files
    """
    # Use environment variables as defaults
    if json_file_path is None:
        json_file_path = JSON_FILE_PATH
    if audio_dir is None:
        audio_dir = AUDIO_DIR
    if output_dir is None:
        output_dir = OUTPUT_DIR
    
    try:
        print("🎬 Generating Videos from Comic Pages")
        print("=" * 50)
        print(f"📁 Reading JSON: {json_file_path}")
        
        # Read the JSON file
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Get pages
        pages = data.get('pages', [])
        
        if not pages:
            print("❌ No pages found in JSON")
            return []
        
        print(f"📄 Found {len(pages)} pages\n")
        
        generated_videos = []
        
        # Process each page
        for page_index, page in enumerate(pages):
            page_id = page.get('page_id', f'page_{page_index + 1}')
            
            print(f"📖 Page {page_index + 1}/{len(pages)}: {page_id}")
            
            # Download image from S3
            image_path = download_image_from_s3(page_id)
            
            if not image_path:
                print(f"   ⚠️  Skipping page due to missing image\n")
                continue
            
            # Find corresponding audio file
            safe_page_name = page_id.replace('/', '_').replace('\\', '_')
            audio_path = os.path.join(audio_dir, f"{safe_page_name}.mp3")
            
            if not os.path.exists(audio_path):
                print(f"   ⚠️  Audio file not found: {audio_path}")
                print(f"   ⚠️  Skipping page\n")
                continue
            
            print(f"   🔊 Audio: {os.path.basename(audio_path)}")
            
            # Generate output video path
            video_filename = f"{safe_page_name}.mp4"
            output_path = os.path.join(output_dir, video_filename)
            
            # Generate video
            generate_video(image_path, audio_path, output_path)
            
            if os.path.exists(output_path):
                generated_videos.append(output_path)
            
            print()
        
        print("=" * 50)
        print(f"🎉 Generated {len(generated_videos)} videos in '{output_dir}/' folder")
        
        if generated_videos:
            print("\n📹 Generated videos:")
            for video in generated_videos:
                print(f"   - {video}")
        
        return generated_videos
        
    except FileNotFoundError:
        print(f"❌ File not found: {json_file_path}")
        return []
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON format: {e}")
        return []
    except Exception as e:
        print(f"❌ Error generating videos: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    # Generate videos for all pages using environment variables
    videos = generate_videos_from_json()
    
    if videos:
        print(f"\n✅ Successfully generated {len(videos)} videos!")
    else:
        print("\n❌ No videos were generated!")
    
    print("\n" + "="*50)
    print("🔧 ENVIRONMENT VARIABLES:")
    print("="*50)
    print("AWS Configuration:")
    print(f"  AWS_ACCESS_KEY_ID: {'✓ Set' if AWS_ACCESS_KEY_ID else '✗ Not set'}")
    print(f"  AWS_SECRET_ACCESS_KEY: {'✓ Set' if AWS_SECRET_ACCESS_KEY else '✗ Not set'}")
    print(f"  AWS_SESSION_TOKEN: {'✓ Set' if AWS_SESSION_TOKEN else '✗ Not set'}")
    print(f"  AWS_DEFAULT_REGION: {AWS_REGION}")
    print()
    print("S3 Configuration:")
    print(f"  S3_BUCKET: {S3_BUCKET}")
    print(f"  S3_PREFIX: {S3_PREFIX}")
    print()
    print("File Paths:")
    print(f"  COMIC_JSON_PATH: {JSON_FILE_PATH}")
    print(f"  AUDIO_DIR: {AUDIO_DIR}")
    print(f"  OUTPUT_DIR: {OUTPUT_DIR}")
    print(f"  IMAGE_DIR: {IMAGE_DIR}")