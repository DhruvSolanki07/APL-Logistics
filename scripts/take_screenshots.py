import os
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8501"
PAGES = [("", "01-command-center.png"), ("?page=customer", "02-customer-value.png"),
         ("?page=product", "03-product-category.png"), ("?page=discount", "04-discount-analyzer.png"),
         ("?page=markets", "05-markets-regions.png")]
os.makedirs("screenshots", exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True)
    pg = b.new_page(viewport={"width": 1600, "height": 1000})
    for q, name in PAGES:
        pg.goto(BASE + "/" + q, wait_until="domcontentloaded", timeout=120000)
        try:
            pg.wait_for_selector(".js-plotly-plot", timeout=120000)
        except Exception as e:
            print(name, "no plotly:", e)
        pg.wait_for_timeout(6000)
        pg.screenshot(path=f"screenshots/{name}")
        print("shot", name, flush=True)
    b.close()
print("done")
