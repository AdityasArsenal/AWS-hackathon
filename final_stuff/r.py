import boto3
import pygame
import io
import os
import json
from botocore.exceptions import BotoCoreError, ClientError

class PollyTTS:
    def __init__(self, aws_access_key_id=None, aws_secret_access_key=None, aws_session_token=None, region_name='us-west-2'):
        """
        Initialize Amazon Polly client
        
        Args:
            aws_access_key_id: Your AWS access key ID
            aws_secret_access_key: Your AWS secret access key
            aws_session_token: Your AWS session token (for temporary credentials)
            region_name: AWS region (default: us-west-2)
        """
        try:
            # Initialize Polly client with session token support
            client_kwargs = {
                'service_name': 'polly',
                'region_name': region_name
            }
            
            if aws_access_key_id:
                client_kwargs['aws_access_key_id'] = aws_access_key_id
            if aws_secret_access_key:
                client_kwargs['aws_secret_access_key'] = aws_secret_access_key
            if aws_session_token:
                client_kwargs['aws_session_token'] = aws_session_token
                
            self.polly_client = boto3.client(**client_kwargs)
            
            # Initialize pygame mixer for audio playback
            pygame.mixer.init()
            
            # Load character voice mappings
            self.character_voices = {}
            self.default_voice = {"voice_id": "Joanna", "engine": "neural"}
            self.load_character_voices()
            
            print("✅ Amazon Polly TTS initialized successfully!")
            
        except Exception as e:
            print(f"❌ Error initializing Polly: {e}")
            raise
    
    def load_character_voices(self, config_file='character_voices.json'):
        """Load character voice mappings from JSON file"""
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    self.character_voices = config.get('character_voice_mapping', {})
                    self.default_voice = config.get('default_voice', self.default_voice)
                    print(f"📋 Loaded {len(self.character_voices)} character voice mappings")
            else:
                print(f"⚠️  Character voice config file '{config_file}' not found. Using defaults.")
        except Exception as e:
            print(f"❌ Error loading character voices: {e}")
    
    def get_voice_for_character(self, character_name):
        """
        Get voice configuration for a character
        
        Args:
            character_name: Name of the character (case-insensitive)
            
        Returns:
            dict: Voice configuration with voice_id and engine
        """
        character_key = character_name.lower().strip()
        
        if character_key in self.character_voices:
            voice_config = self.character_voices[character_key]
            print(f"🎭 Using voice '{voice_config['voice_id']}' for character '{character_name}'")
            return voice_config
        else:
            print(f"⚠️  Character '{character_name}' not found in mapping. Using default voice.")
            return self.default_voice
    
    def list_character_mappings(self):
        """Display all character voice mappings"""
        print("\n🎭 CHARACTER VOICE MAPPINGS:")
        print("-" * 40)
        
        if not self.character_voices:
            print("No character mappings loaded.")
            return
            
        for character, config in self.character_voices.items():
            description = config.get('description', 'No description')
            print(f"  {character.title():<15} → {config['voice_id']:<10} ({config['engine']}) - {description}")
        
        print(f"\n🔧 Default voice: {self.default_voice['voice_id']} ({self.default_voice['engine']})")
    
    def get_available_voices(self, language_code='en-US'):
        """Get list of available voices for a language"""
        try:
            response = self.polly_client.describe_voices(LanguageCode=language_code)
            voices = response.get('Voices', [])
            
            print(f"\n📢 Available voices for {language_code}:")
            for voice in voices:
                print(f"  - {voice['Name']} ({voice['Gender']}) - {voice.get('Engine', 'standard')}")
            
            return voices
            
        except (BotoCoreError, ClientError) as e:
            print(f"❌ Error getting voices: {e}")
            return []
    
    def text_to_speech_ssml(self, ssml_text, voice_id='Joanna', output_format='mp3', engine='neural'):
        """
        Convert SSML text to speech using Amazon Polly
        
        Args:
            ssml_text: SSML formatted text to convert to speech
            voice_id: Voice to use (e.g., 'Joanna', 'Matthew', 'Amy')
            output_format: Audio format ('mp3', 'ogg_vorbis', 'pcm')
            engine: Voice engine ('standard', 'neural', 'long-form')
        
        Returns:
            Audio data as bytes
        """
        try:
            # Request speech synthesis with SSML
            response = self.polly_client.synthesize_speech(
                Text=ssml_text,
                TextType='ssml',  # Enable SSML processing
                OutputFormat=output_format,
                VoiceId=voice_id,
                Engine=engine
            )
            
            # Get audio stream
            audio_data = response['AudioStream'].read()
            print(f"✅ Successfully generated SSML speech for: '{ssml_text[:50]}...'")
            
            return audio_data
            
        except (BotoCoreError, ClientError) as e:
            print(f"❌ Error generating SSML speech: {e}")
            return None
        """
        Convert text to speech using Amazon Polly
        
        Args:
            text: Text to convert to speech
            voice_id: Voice to use (e.g., 'Joanna', 'Matthew', 'Amy')
            output_format: Audio format ('mp3', 'ogg_vorbis', 'pcm')
            engine: Voice engine ('standard', 'neural', 'long-form')
        
        Returns:
            Audio data as bytes
        """
        try:
            # Request speech synthesis
            response = self.polly_client.synthesize_speech(
                Text=text,
                OutputFormat=output_format,
                VoiceId=voice_id,
                Engine=engine
            )
            
            # Get audio stream
            audio_data = response['AudioStream'].read()
            print(f"✅ Successfully generated speech for: '{text[:50]}...'")
            
            return audio_data
            
        except (BotoCoreError, ClientError) as e:
            print(f"❌ Error generating speech: {e}")
            return None
    
    def play_audio(self, audio_data):
        """Play audio data using pygame"""
        try:
            # Create a file-like object from audio data
            audio_file = io.BytesIO(audio_data)
            
            # Load and play the audio
            pygame.mixer.music.load(audio_file)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
                
            print("🔊 Audio playback completed!")
            
        except Exception as e:
            print(f"❌ Error playing audio: {e}")
    
    def save_audio(self, audio_data, filename, output_dir='temp_audios'):
        """Save audio data to file in specified directory"""
        try:
            # Create output directory if it doesn't exist
            os.makedirs(output_dir, exist_ok=True)
            
            # Full path to file
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'wb') as file:
                file.write(audio_data)
            print(f"💾 Audio saved to: {filepath}")
            
            return filepath
            
        except Exception as e:
            print(f"❌ Error saving audio: {e}")
            return None
    
    def speak_character_dialog(self, character_name, dialog, play_immediately=True, save_file=None):
        """
        Convert character dialog to speech using mapped voice
        
        Args:
            character_name: Name of the character
            dialog: Text dialog to convert
            play_immediately: Whether to play audio immediately
            save_file: Optional filename to save audio
        
        Returns:
            Audio data bytes
        """
        print(f"\n🎭 Character Dialog Conversion")
        print(f"Character: {character_name}")
        print(f"Dialog: {dialog}")
        
        # Get voice configuration for character
        voice_config = self.get_voice_for_character(character_name)
        
        # Generate speech with character's voice
        audio_data = self.text_to_speech(
            text=dialog,
            voice_id=voice_config['voice_id'],
            engine=voice_config['engine']
        )
        
        if audio_data:
            # Save to file if requested
            if save_file:
                self.save_audio(audio_data, save_file)
            
            # Play immediately if requested
            if play_immediately:
                self.play_audio(audio_data)
            
            return audio_data
        
        return None
    
    def process_dialog_json(self, json_data):
        """
        Process dialog from JSON data with SSML support
        
        Args:
            json_data: JSON string or dict containing character and dialog
            
        Expected JSON format:
            {
                "character": "batman",
                "dialog": "I am the night!",
                "ssml": True  # Optional, enables SSML processing
            }
            
        Returns:
            tuple: (audio_data bytes, filepath)
        """
        try:
            # Parse JSON if it's a string
            if isinstance(json_data, str):
                data = json.loads(json_data)
            else:
                data = json_data
            
            # Extract character and dialog
            character = data.get('character', '').strip()
            dialog = data.get('dialog', '').strip()
            use_ssml = data.get('ssml', False)
            
            if not character:
                raise ValueError("Character name is required in JSON")
            if not dialog:
                raise ValueError("Dialog text is required in JSON")
            
            print(f"📄 Processing JSON dialog request:")
            print(f"   Character: {character}")
            print(f"   Dialog: {dialog[:100]}...")
            print(f"   SSML: {use_ssml}")
            
            # Generate filename based on character with timestamp for uniqueness
            import time
            timestamp = int(time.time() * 1000)
            filename = f"{character.lower()}_{timestamp}.mp3"
            
            # Get voice configuration for character
            voice_config = self.get_voice_for_character(character)
            
            # Generate speech with SSML support
            if use_ssml:
                audio_data = self.text_to_speech_ssml(
                    ssml_text=dialog,
                    voice_id=voice_config['voice_id'],
                    engine=voice_config['engine']
                )
            else:
                audio_data = self.text_to_speech(
                    text=dialog,
                    voice_id=voice_config['voice_id'],
                    engine=voice_config['engine']
                )
            
            if audio_data:
                # Save to file and return both data and filepath
                filepath = self.save_audio(audio_data, filename)
                return (audio_data, filepath)
            
            return (None, None)
            
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON format: {e}")
            return (None, None)
        except Exception as e:
            print(f"❌ Error processing dialog JSON: {e}")
            return (None, None)


def main():
    """Example usage of the character-mapped Polly TTS system"""
    
    # AWS credentials - Replace with your actual credentials
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', 'your_access_key_here')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', 'your_secret_key_here')
    AWS_SESSION_TOKEN = os.getenv('AWS_SESSION_TOKEN')  # For temporary credentials
    AWS_REGION = os.getenv('AWS_DEFAULT_REGION', 'us-west-2')
    
    try:
        # Initialize Polly TTS
        tts = PollyTTS(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN,
            region_name=AWS_REGION
        )
        
        # Show character mappings
        tts.list_character_mappings()
        
        # Example JSON dialogs
        example_dialogs = [
            {
                "character": "batman",
                "dialog": "I am vengeance. I am the night. I am Batman!"
            },
            {
                "character": "catwoman", 
                "dialog": "Meow. You're purrfect, Batman."
            },
            {
                "character": "superman",
                "dialog": "Up, up, and away! Truth, justice, and the American way!"
            },
            {
                "character": "unknown_character",
                "dialog": "This character is not in the mapping, so I'll use the default voice."
            }
        ]
        
        # Process each dialog
        for i, dialog_data in enumerate(example_dialogs):
            print(f"\n{'='*60}")
            print(f"EXAMPLE {i+1}")
            print('='*60)
            
            # Process the dialog
            audio_data = tts.process_dialog_json(dialog_data)
            
            if audio_data:
                print(f"✅ Successfully generated {len(audio_data)} bytes of audio")
            else:
                print("❌ Failed to generate audio")
            
            # Wait for user input before next dialog
            input("\nPress Enter to continue to next dialog...")
        
        print("\n🎉 Character dialog demo completed!")
        
    except Exception as e:
        print(f"❌ Error in main: {e}")


if __name__ == "__main__":
    main()