import asyncio
from playwright.async_api import async_playwright
KEY={"teacher":"s2","plants":"s1"}
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch()
        for sid,scr in KEY.items():
            ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=3)
            pg=await ctx.new_page()
            base=f"http://localhost:8765/s/{sid}/"
            await pg.goto(base+"#"+scr); await pg.wait_for_timeout(1200)
            if sid=="plants":
                await pg.locator('.opt').nth(0).click(); await pg.wait_for_timeout(500); await pg.locator(".opt").nth(0).click(); await pg.wait_for_timeout(3200)
            await pg.screenshot(path=f"/tmp/bf/{sid}_key.png")
            await pg.goto(base+"#"); await pg.reload(); await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"/tmp/bf/{sid}_home.png")
            await pg.screenshot(path=f"/tmp/bf/{sid}_homefull.png", full_page=True)
            await ctx.close()
        await br.close()
asyncio.run(main())
