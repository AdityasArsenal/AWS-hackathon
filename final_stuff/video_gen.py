from moviepy import ImageClip, AudioFileClip

def generate_video(image_path, audio_path, out_path):
    # Load the audio clip
    audio = AudioFileClip(audio_path)
    
    # Load the image and set its duration
    video = ImageClip(image_path).with_duration(audio.duration)
    
    # Attach the audio
    video = video.with_audio(audio)
    
    # Write the file with explicit audio settings
    video.write_videofile(
        out_path, 
        fps=24, 
        codec="libx264", 
        audio_codec="aac"  # Explicitly set the audio codec
    )

if __name__ == "__main__":
    image_path = "/home/ady/prjs/AWShh/downloaded_images/page_2.jpg"
    audio_path = "/home/ady/prjs/AWShh/stitched_audios/cdc_7-9_page_2.jpg.mp3"
    out_path   = "output.mp4"

    generate_video(image_path, audio_path, out_path)