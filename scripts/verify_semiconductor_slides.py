"""Open the delivered deck offline and check every slide, its controls and its references."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

def verify(deck):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width":1280,"height":800}, offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(deck.resolve().as_uri())
        count = page.locator("section.slide").count()
        assert count >= 2
        current = page.locator("section.slide:visible")
        titles = []
        for index in range(count):
            assert current.count() == 1
            title = current.locator("h1,h2").first.inner_text().replace("\n"," ")
            titles.append(title)
            if index + 1 < count:
                page.keyboard.press("ArrowRight")
        assert len(set(titles)) == count
        last = titles[-1]
        page.keyboard.press("Home")
        assert current.locator("h1,h2").first.inner_text().replace("\n"," ") == titles[0]
        page.locator("button", has_text="Next").click()
        assert current.locator("h1,h2").first.inner_text().replace("\n"," ") == titles[1]
        page.locator("button", has_text="Previous").click()
        assert current.locator("h1,h2").first.inner_text().replace("\n"," ") == titles[0]
        page.keyboard.press("End")
        assert current.locator("h1,h2").first.inner_text() == last
        refs = page.locator("section.slide a[href^=https]").evaluate_all("(links) => links.map(a => a.href)")
        domains = sorted({urlparse(url).hostname for url in refs})
        assert len(domains) >= 3 and not errors
        page.set_viewport_size({"width":390,"height":844})
        mobile = []
        page.keyboard.press("Home")
        for index in range(count):
            mobile.append(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
            if index + 1 < count:
                page.keyboard.press("ArrowRight")
        browser.close()
    return {"offline":True, "visible_slides_visited":count, "titles":titles, "keyboard_navigation":True,
            "button_navigation":True,"page_errors":errors,"reference_hosts":domains,
            "mobile_390_no_page_horizontal_overflow":mobile}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck",type=Path)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(args.deck),indent=2)
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    print(data)

