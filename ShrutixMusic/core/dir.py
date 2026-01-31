# TgMusic/core/dir.py
import os
from ShrutixMusic.logging import LOGGING  # fixed import for Heroku

# Base directories
BASE_DIR = os.getcwd()
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloads")
COUPLE_DIR = os.path.join(BASE_DIR, "couples")
CACHE_DIR = os.path.join(BASE_DIR, "cache")

def dirr():
    """Clean current folder images and ensure required directories exist."""
    
    # Delete images in current working directory
    for file in os.listdir(BASE_DIR):
        if file.lower().endswith((".jpg", ".jpeg", ".png")):
            os.remove(os.path.join(BASE_DIR, file))

    # Ensure directories exist
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(COUPLE_DIR, exist_ok=True)

    LOGGER.info("Directories updated successfully.")
    
