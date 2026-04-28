"""Amazon.com.au 상품 가격 크롤링 테스트."""
import asyncio, json, sys
from playwright.async_api import async_playwright
try:
    from playwright_stealth import Stealth
    HAS_STEALTH = True
except ImportError:
    HAS_STEALTH = False

async def fetch_product(asin: str) -> dict:
    url = f"https://www.amazon.com.au/dp/{asin}"
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled","--no-sandbox","--disable-dev-shm-usage"],
        )
        context = await browser.new_context(
            locale="en-AU", timezone_id="Australia/Sydney",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width":1366,"height":768},
            extra_http_headers={"Accept-Language":"en-AU,en;q=0.9"},
        )
        if HAS_STEALTH:
            await Stealth().apply_stealth_async(context)
        page = await context.new_page()
        async def block(route):
            if route.request.resource_type in {"image","font","media"}:
                await route.abort()
            else:
                await route.continue_()
        await page.route("**/*", block)
        resp = await page.goto(url, wait_until="domcontentloaded", timeout=45000)
        status = resp.status if resp else None
        await page.wait_for_timeout(1500)
        data = await page.evaluate("""() => {
            const q=(s)=>document.querySelector(s)?.textContent?.trim()||null;
            return {
              title: q('#productTitle'),
              price: q('.a-price .a-offscreen')||q('#priceblock_ourprice')||q('#priceblock_dealprice')||q('span.a-price-whole'),
              availability: q('#availability'),
              captcha: !!document.querySelector('form[action*="/errors/validateCaptcha"]'),
              url: location.href,
            };
        }""")
        await browser.close()
        return {"asin":asin,"http_status":status,**data}

async def main():
    asins = sys.argv[1:] or ["B0DGHYDZSD"]
    for a in asins:
        try: r = await fetch_product(a)
        except Exception as e: r = {"asin":a,"error":str(e)}
        print(json.dumps(r, ensure_ascii=False, indent=2))

if __name__=="__main__":
    asyncio.run(main())
