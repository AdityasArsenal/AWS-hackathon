# Comic Book to Video Pipeline

A complete pipeline that converts comic book JSON data into narrated videos using Amazon Polly text-to-speech and MoviePy video generation.

## 🎯 Overview

This system processes comic book pages by:
1. **Reading** comic book JSON structure with pages, scenes, and dialogue
2. **Converting** text to speech using Amazon Polly with character voice mapping
3. **Downloading** sound effects from S3 storage
4. **Stitching** audio files together with proper timing
5. **Downloading** page images from S3
6. **Generating** videos combining images with synchronized audio

## 🏗️ Architecture & Data Flow

```
Comic JSON → Audio Generation → Audio Stitching → Image Download → Video Generation
     ↓              ↓                ↓               ↓              ↓
  new.json    temp_audios/     stitched_audios/  downloaded_    output_videos/
                                                  images/
```

### Core Components

1. **`src/r.py`** - Amazon Polly TTS Engine
2. **`json_to_audio.py`** - Main audio processing pipeline
3. **`s3_puller.py`** - S3 file downloader utility
4. **`video_gen.py`** - Video generation from images and audio
5. **Configuration Files** - Character voice mappings and settings

## 📁 File Structure

```
├── src/
│   └── r.py                    # PollyTTS class - core TTS functionality
├── json_to_audio.py           # Main audio processing pipeline
├── video_gen.py               # Video generation pipeline
├── s3_puller.py               # S3 download utility
├── new.json                   # Comic book structure data
├── ch_to_voice_map.json       # Character to voice mappings
├── temp_audios/               # Individual audio files
├── stitched_audios/           # Page-based stitched audio files
├── downloaded_images/         # Page images from S3
└── output_videos/             # Final video outputs
```

## 🔄 Function Flow & Connections

### 1. Audio Generation Pipeline (`json_to_audio.py`)

#### Main Entry Point
```python
process_comic_json() → Orchestrates entire audio pipeline
```

**Flow:**
1. **`initialize_polly()`** → Creates PollyTTS instance
2. **`initialize_s3()`** → Sets up S3 client for SFX downloads
3. **For each page/scene/sequence:**
   - **`process_sequence_entry()`** → Handles individual entries
   - **`download_sfx_from_s3()`** → Downloads sound effects (if SFX entry)
   - **`tts.process_dialog_json()`** → Generates speech audio (if dialogue)
4. **`stitch_audio_files()`** → Combines audio per page with gaps
5. **Output:** Page-specific audio files in `stitched_audios/`

#### Entry Type Processing
- **`scene_narration`** → Narrator voice with expression-based SSML
- **`character_turn`** → Character-mapped voice with dialogue
- **`SFX`** → Downloads sound file from S3 bucket

### 2. Text-to-Speech Engine (`src/r.py`)

#### Core TTS Class
```python
PollyTTS → Main TTS functionality with character voice mapping
```

**Key Methods:**
- **`load_character_voices()`** → Loads voice mappings from JSON
- **`get_voice_for_character()`** → Maps character names to Polly voices
- **`text_to_speech_ssml()`** → Converts SSML text to audio
- **`process_dialog_json()`** → Main processing method for dialogue
- **`save_audio()`** → Saves audio files with timestamps

#### SSML Expression Mapping
- **`happy`** → `<prosody rate="fast" volume="loud">`
- **`sad`** → `<prosody rate="slow" volume="soft">`
- **`angry`** → `<prosody rate="fast" volume="loud">`
- **`whisper`** → `<prosody rate="slow" volume="x-soft">`

### 3. Video Generation Pipeline (`video_gen.py`)

#### Main Video Creation
```python
generate_videos_from_json() → Creates videos for all pages
```

**Flow:**
1. **`initialize_s3()`** → Sets up S3 client for image downloads
2. **For each page:**
   - **`download_image_from_s3()`** → Downloads page image
   - **Find matching audio** → Locates corresponding stitched audio
   - **`generate_video()`** → Creates video with MoviePy
3. **Output:** Page-specific videos in `output_videos/`

#### Video Creation Process
- **Image Duration** → Matches audio file length automatically
- **Audio Sync** → Perfect synchronization with image display
- **Output Format** → MP4 videos at 24 FPS

### 4. S3 Integration

#### AWS Services Used
- **Amazon Polly** → Neural text-to-speech conversion
- **Amazon S3** → Storage for images and sound effects

#### S3 Buckets & Structure
```
input-comic-images/          # Page images bucket
├── cdc_7-9/
│   ├── page_1.jpg
│   ├── page_2.jpg
│   └── page_3.jpg

comic-sfx/                   # Sound effects bucket
├── barking-dog-cute-sound-463192.mp3
├── cat-meow-fx-461188.mp3
├── angry-cat-hissing-and-growling-331460.mp3
└── ...
```

## ⚙️ Configuration

### Environment Variables

#### AWS Credentials (Required)
```bash
export AWS_ACCESS_KEY_ID="your_access_key"
export AWS_SECRET_ACCESS_KEY="your_secret_key"
export AWS_SESSION_TOKEN="your_session_token"
export AWS_DEFAULT_REGION="us-west-2"
```

#### S3 Configuration (Optional)
```bash
export S3_BUCKET="input-comic-images"
export S3_PREFIX="cdc_7-9/"
```

#### File Paths (Optional)
```bash
export COMIC_JSON_PATH="new.json"
export AUDIO_DIR="stitched_audios"
export OUTPUT_DIR="output_videos"
export IMAGE_DIR="downloaded_images"
```

### Character Voice Mapping (`ch_to_voice_map.json`)

```json
{
  "character_voice_mapping": {
    "narrator": {
      "voice_id": "Matthew",
      "engine": "neural",
      "description": "Dark, serious male voice"
    },
    "john": {
      "voice_id": "Justin",
      "engine": "standard",
      "description": "Young male voice"
    },
    "snowball": {
      "voice_id": "Amy",
      "engine": "neural",
      "description": "Strong female voice"
    }
  }
}
```

## 🚀 Usage

### 1. Generate Audio Files
```bash
python3 json_to_audio.py
```
**Output:** Creates page-specific audio files in `stitched_audios/`

### 2. Generate Videos
```bash
python3 video_gen.py
```
**Output:** Creates page-specific videos in `output_videos/`

### 3. Complete Pipeline
```bash
# Step 1: Generate audio
python3 json_to_audio.py

# Step 2: Generate videos
python3 video_gen.py
```

## 📊 Data Processing Flow

### Input: Comic JSON Structure
```json
{
  "pages": [
    {
      "page_id": "cdc_7-9/page_1.jpg",
      "scenes": [
        {
          "sequence": [
            {
              "row_type": "scene_narration",
              "text": "A dimly lit basement...",
              "expression": "unknown"
            },
            {
              "row_type": "character_turn",
              "character_name": "john",
              "dialogue": "Man I forgot I had this...",
              "expression": "happy"
            },
            {
              "row_type": "SFX",
              "sound_file": "barking-dog-cute-sound-463192.mp3"
            }
          ]
        }
      ]
    }
  ]
}
```

### Processing Steps

1. **Parse JSON** → Extract pages, scenes, sequences
2. **Process Each Entry:**
   - **Scene Narration** → Generate narrator audio with SSML
   - **Character Turn** → Generate character-specific voice audio
   - **SFX** → Download sound effect from S3
3. **Stitch Audio** → Combine all audio for each page with 1-second gaps
4. **Download Images** → Fetch page images from S3
5. **Generate Videos** → Create MP4 files with synchronized audio

### Output Structure
```
stitched_audios/
├── cdc_7-9_page_1.jpg.mp3    # Page 1 complete audio
├── cdc_7-9_page_2.jpg.mp3    # Page 2 complete audio
└── cdc_7-9_page_3.jpg.mp3    # Page 3 complete audio

output_videos/
├── cdc_7-9_page_1.jpg.mp4    # Page 1 complete video
├── cdc_7-9_page_2.jpg.mp4    # Page 2 complete video
└── cdc_7-9_page_3.jpg.mp4    # Page 3 complete video
```

## 🔧 Technical Details

### Audio Processing
- **Format:** MP3 files with 44.1kHz sample rate
- **Gaps:** 1-second silence between audio segments
- **SSML:** Expression-based prosody control for emotions
- **Stitching:** FFmpeg-based concatenation with temporary files

### Video Generation
- **Format:** MP4 videos at 24 FPS
- **Duration:** Automatically matches audio length
- **Resolution:** Preserves original image dimensions
- **Codec:** H.264 video with AAC audio

### AWS Integration
- **Polly Voices:** Neural and standard engines supported
- **S3 Downloads:** Automatic retry and error handling
- **Credentials:** Environment variable-based authentication
- **Regions:** Configurable AWS region support

## 🛠️ Dependencies

```bash
pip install boto3 moviepy pygame
```

### Required Libraries
- **`boto3`** → AWS SDK for Python (Polly, S3)
- **`moviepy`** → Video editing and generation
- **`pygame`** → Audio playback (for TTS testing)
- **`ffmpeg`** → Audio processing backend

## 🎭 Character Voice System

### Voice Mapping Process
1. **Load Mappings** → Read `ch_to_voice_map.json`
2. **Character Lookup** → Match character name to voice configuration
3. **Voice Selection** → Choose appropriate Polly voice and engine
4. **SSML Generation** → Apply expression-based prosody
5. **Audio Generation** → Convert to speech using Amazon Polly

### Supported Expressions
- **`happy`** → Fast rate, loud volume
- **`sad`** → Slow rate, soft volume  
- **`angry`** → Fast rate, loud volume
- **`whisper`** → Slow rate, extra soft volume
- **`unknown`** → Default prosody

## 🔍 Error Handling

### Audio Generation
- **Missing Characters** → Falls back to default voice
- **Invalid SSML** → Uses plain text conversion
- **S3 Download Failures** → Skips missing SFX files
- **Audio Stitching Errors** → Reports failed concatenations

### Video Generation
- **Missing Images** → Skips pages with download failures
- **Missing Audio** → Skips pages without corresponding audio
- **Video Creation Errors** → Reports MoviePy processing failures

## 📈 Performance Considerations

### Optimization Features
- **File Caching** → Avoids re-downloading existing files
- **Batch Processing** → Processes multiple pages efficiently
- **Temporary File Cleanup** → Removes intermediate files
- **Error Recovery** → Continues processing despite individual failures

### Resource Usage
- **Memory** → Moderate usage for audio/video processing
- **Storage** → Temporary files cleaned automatically
- **Network** → Efficient S3 downloads with existence checks
- **CPU** → FFmpeg and MoviePy processing intensive

## 🎉 Example Output

For a 3-page comic book, the pipeline generates:
- **3 stitched audio files** (one per page)
- **3 video files** (image + audio combined)
- **Complete narration** with character voices and sound effects
- **Synchronized timing** between visual and audio elements

The result is a complete audio-visual comic book experience with professional voice acting and sound design!