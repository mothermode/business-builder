import asyncio, sys, os, subprocess, shutil
from playwright.async_api import async_playwright
FPS=24; DUR=15.2
async def one(br, sid):
    d=f"/tmp/bf/reels/fr_{sid}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    pg=await br.new_page(viewport={"width":1080,"height":1920})
    await pg.goto(f"file:///tmp/bf/reel_{sid}.html"); await pg.wait_for_timeout(800)
    await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    n=int(DUR*FPS)
    for i in range(n):
        await pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={i*1000/FPS})")
        await pg.screenshot(path=f"{d}/{i:04d}.jpg", type="jpeg", quality=88)
    await pg.close()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",f"{d}/%04d.jpg","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",f"/tmp/bf/reels/{sid}.mp4"],check=True)
    shutil.rmtree(d)
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch()
        for sid in sys.argv[1:]: await one(br, sid)
        await br.close()
asyncio.run(main())
