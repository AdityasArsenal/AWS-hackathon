#!/usr/bin/env python3
"""
Helper script to update AWS credentials in json_dialog_processor.py
"""

import sys

def update_credentials():
    """Interactive credential updater"""
    
    print("🔑 AWS Credentials Updater")
    print("=" * 50)
    print("\nPaste your new AWS credentials below:")
    print("(Press Ctrl+D or Ctrl+Z when done)\n")
    
    # Get credentials from user
    print("AWS_ACCESS_KEY_ID=")
    access_key = input().strip()
    
    print("\nAWS_SECRET_ACCESS_KEY=")
    secret_key = input().strip()
    
    print("\nAWS_SESSION_TOKEN=")
    session_token = input().strip()
    
    print("\nAWS_REGION (default: us-west-2)=")
    region = input().strip() or "us-west-2"
    
    if not access_key or not secret_key:
        print("❌ Access Key and Secret Key are required!")
        return
    
    # Read the current file
    try:
        with open('json_dialog_processor.py', 'r') as f:
            content = f.read()
        
        # Find and replace credentials section
        import re
        
        # Replace ACCESS_KEY_ID
        content = re.sub(
            r'AWS_ACCESS_KEY_ID = ".*?"',
            f'AWS_ACCESS_KEY_ID = "{access_key}"',
            content
        )
        
        # Replace SECRET_ACCESS_KEY
        content = re.sub(
            r'AWS_SECRET_ACCESS_KEY = ".*?"',
            f'AWS_SECRET_ACCESS_KEY = "{secret_key}"',
            content
        )
        
        # Replace SESSION_TOKEN
        content = re.sub(
            r'AWS_SESSION_TOKEN = ".*?"',
            f'AWS_SESSION_TOKEN = "{session_token}"',
            content
        )
        
        # Replace REGION
        content = re.sub(
            r'AWS_REGION = ".*?"',
            f'AWS_REGION = "{region}"',
            content
        )
        
        # Write back
        with open('json_dialog_processor.py', 'w') as f:
            f.write(content)
        
        print("\n✅ Credentials updated successfully!")
        print("You can now run: python json_dialog_processor.py")
        
    except Exception as e:
        print(f"❌ Error updating credentials: {e}")

if __name__ == "__main__":
    update_credentials()