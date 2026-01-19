# AWS Configuration Template
# Copy this file and update with your actual AWS credentials

# Method 1: Direct credentials (not recommended for production)
AWS_ACCESS_KEY_ID = "your_access_key_id_here"
AWS_SECRET_ACCESS_KEY = "your_secret_access_key_here"
AWS_REGION = "us-east-1"  # Choose your preferred region

# Method 2: Environment variables (recommended)
# Set these in your environment:
# export AWS_ACCESS_KEY_ID="your_access_key_id"
# export AWS_SECRET_ACCESS_KEY="your_secret_access_key"
# export AWS_DEFAULT_REGION="us-east-1"

# Available regions for Polly:
AVAILABLE_REGIONS = [
    "us-east-1",      # US East (N. Virginia)
    "us-west-2",      # US West (Oregon)
    "eu-west-1",      # Europe (Ireland)
    "ap-southeast-2", # Asia Pacific (Sydney)
    "ap-northeast-1", # Asia Pacific (Tokyo)
    "eu-central-1",   # Europe (Frankfurt)
]

# Popular voice options:
VOICE_OPTIONS = {
    "en-US": ["Joanna", "Matthew", "Amy", "Brian", "Emma", "Justin", "Kendra", "Kimberly", "Salli"],
    "en-GB": ["Amy", "Brian", "Emma"],
    "es-US": ["Penelope", "Miguel"],
    "fr-FR": ["Celine", "Mathieu"],
    "de-DE": ["Marlene", "Hans"],
    "it-IT": ["Carla", "Giorgio"],
    "pt-BR": ["Vitoria", "Ricardo"],
    "ja-JP": ["Mizuki", "Takumi"],
}