import boto3

s3 = boto3.client("s3")
s3.download_file(
    "comic-sfx",
    "barking-dog-cute-sound-463192.mp3",
    "barking-dog.mp3"   # local file name
)
