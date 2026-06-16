import os
import sys
from huggingface_hub import HfApi

TOKEN = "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"
SPACE_NAME = "ai-shorts-clipper-api"

try:
    api = HfApi(token=TOKEN)
    user_info = api.whoami()
    username = user_info["name"]
    repo_id = f"{username}/{SPACE_NAME}"

    print(f"Logged in as {username}. Creating Space {repo_id}...")
    
    try:
        api.create_repo(
            repo_id=repo_id,
            repo_type="space",
            space_sdk="docker",
            exist_ok=True,
            private=True  # Keeping it private for security
        )
        print(f"Space {repo_id} created or already exists.")
    except Exception as e:
        print(f"Error creating space: {e}")
        sys.exit(1)

    print("Uploading backend files to Hugging Face Spaces...")
    # Upload everything except frontend, git, and data folders
    api.upload_folder(
        folder_path=".",
        repo_id=repo_id,
        repo_type="space",
        ignore_patterns=[
            "frontend/*",
            ".git/*",
            ".next/*",
            "node_modules/*",
            "data/*",
            "clips/*",
            "downloads/*",
            "__pycache__/*",
            "deploy_hf.py",
            "client_secret.json",
            "brain/*",
            ".gemini/*"
        ]
    )
    print(f"Upload complete! Your backend is building at: https://huggingface.co/spaces/{repo_id}")
    
    # We should also set the secrets in the Space!
    from dotenv import dotenv_values
    env_vars = dotenv_values(".env")
    if env_vars:
        print("Setting Space secrets from .env...")
        for key, value in env_vars.items():
            if value:
                try:
                    api.add_space_secret(repo_id=repo_id, key=key, value=value)
                    print(f"Secret {key} set successfully.")
                except Exception as e:
                    print(f"Failed to set secret {key}: {e}")
                    
    print("Deployment finished successfully! Hugging Face is now building the Docker container.")

except Exception as e:
    print(f"Deployment script failed: {e}")
