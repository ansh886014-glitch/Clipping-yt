import urllib.request
import zipfile
import os
import shutil

url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
zip_path = "ffmpeg.zip"

print("Downloading FFmpeg...")
urllib.request.urlretrieve(url, zip_path)

print("Extracting...")
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(".")

# Move executables to the workspace root or add to path
ffmpeg_dir = "ffmpeg-master-latest-win64-gpl/bin"
for exe in ["ffmpeg.exe", "ffprobe.exe", "ffplay.exe"]:
    src = os.path.join(ffmpeg_dir, exe)
    dst = os.path.join(".", exe)
    if os.path.exists(src):
        shutil.copy(src, dst)

# Clean up
os.remove(zip_path)
shutil.rmtree("ffmpeg-master-latest-win64-gpl")
print("FFmpeg downloaded and setup successfully in the current directory.")
