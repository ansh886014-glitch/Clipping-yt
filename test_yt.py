import asyncio
from shorts_clipper.downloader import download_video

async def main():
    try:
        print("Starting download...")
        res = await download_video("https://www.youtube.com/watch?v=jNQXAC9IVRw", "downloads", lambda pct, msg: print(f"{pct}% - {msg}"))
        print("Success:", res)
    except Exception as e:
        print("Error:", str(e))

if __name__ == "__main__":
    asyncio.run(main())
