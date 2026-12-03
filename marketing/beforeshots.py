import asyncio
from playwright.async_api import async_playwright
IDS=["firsthome","dinner","wedding","teacher","plants","market"]
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(); ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=3); pg=await ctx.new_page()
        for i in IDS:
            for k in ["notes","pdf"]:
                await pg.goto(f"file:///tmp/bf/{i}_{k}.html"); await pg.wait_for_timeout(300); await pg.screenshot(path=f"/tmp/bf/{i}_{k}.png")
        await br.close()
asyncio.run(main())
