from __future__ import annotations

import datetime
import logging
import re
from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup

from grocery_bot.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

COLES_SPECIALS_URL = "https://www.coles.com.au/on-special"

# End of current week (Saturday) is the typical Coles specials cycle end
_WEEKDAY_NAMES = {
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
}


def _next_wednesday() -> str:
    """Return the ISO date of next Wednesday (or today if today is Wednesday)."""
    today = datetime.date.today()
    days_ahead = (2 - today.weekday()) % 7  # Wednesday = weekday 2
    return (today + datetime.timedelta(days=days_ahead)).isoformat()


def _parse_price(text: str) -> Optional[float]:
    """Extract the first decimal number from a price string."""
    match = re.search(r"\d+\.?\d*", text.replace(",", ""))
    return float(match.group()) if match else None


def _is_js_only_page(soup: BeautifulSoup) -> bool:
    """Return True if the page likely requires JavaScript rendering."""
    # Coles SPA: body has almost no content without JS
    main = soup.find("main") or soup.find("div", id="main") or soup.find("body")
    if main is None:
        return True
    text = main.get_text(strip=True)
    return len(text) < 200


class ColesScaler(BaseScraper):
    """Scraper for Coles weekly specials.

    Known limitation: The Coles website is a React SPA and requires JavaScript
    rendering for full product listings. In a Lambda environment (no Playwright),
    this scraper performs a best-effort parse of whatever server-rendered HTML
    is returned. If the page is JS-only, a note is recorded and an empty list
    is returned (no exception raised — the run is still logged as 'success'
    with 0 deals and an informational message in error_message).
    """

    name = "coles"
    store_name = "Coles"

    async def fetch_deals(self) -> list[dict[str, Any]]:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; GroceryPromoBot/1.0; +https://github.com)"
            ),
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-AU,en;q=0.9",
        }

        async with httpx.AsyncClient(
            follow_redirects=True, timeout=30.0, headers=headers
        ) as client:
            response = await client.get(COLES_SPECIALS_URL)
            response.raise_for_status()
            html = response.text

        soup = BeautifulSoup(html, "html.parser")

        if _is_js_only_page(soup):
            logger.warning(
                "Coles specials page appears to require JavaScript rendering. "
                "Playwright is not available in Lambda. Returning 0 deals. "
                "Consider using a pre-rendered API endpoint or Playwright in a "
                "separate container job."
            )
            # Raise a known-limitation error so base.run() logs it to scraper_runs
            # but with a descriptive message rather than a crash trace.
            raise _JsOnlyPageError(
                "Coles specials page requires JavaScript rendering (SPA). "
                "Playwright is not available in Lambda — this is a known limitation. "
                "No deals were scraped."
            )

        deals: list[dict[str, Any]] = []

        # Try multiple CSS selectors that Coles has used historically
        product_tiles = (
            soup.select("[data-testid='product-tile']")
            or soup.select(".product-tile")
            or soup.select("article.product")
            or soup.select("li.product-item")
        )

        for tile in product_tiles:
            deal = _extract_deal_from_tile(tile)
            if deal:
                deals.append(deal)

        logger.info("Coles scraper extracted %d deals from HTML", len(deals))
        return deals


def _extract_deal_from_tile(tile: Any) -> Optional[dict[str, Any]]:
    """Extract deal fields from a single product tile element."""
    # Item name
    name_el = (
        tile.find(attrs={"data-testid": "product-name"})
        or tile.find(class_=re.compile(r"product.?name", re.I))
        or tile.find("h2")
        or tile.find("h3")
    )
    if not name_el:
        return None
    item_name = name_el.get_text(strip=True)
    if not item_name:
        return None

    # Sale price
    sale_el = (
        tile.find(attrs={"data-testid": "product-pricing"})
        or tile.find(class_=re.compile(r"sale.?price|price.?special", re.I))
        or tile.find(class_=re.compile(r"product.?price", re.I))
    )
    sale_price: Optional[float] = None
    if sale_el:
        sale_price = _parse_price(sale_el.get_text(strip=True))

    # Was-price (original price)
    was_el = (
        tile.find(attrs={"data-testid": "product-was-price"})
        or tile.find(class_=re.compile(r"was.?price|original.?price", re.I))
    )
    original_price: Optional[float] = None
    if was_el:
        original_price = _parse_price(was_el.get_text(strip=True))

    # Unit quantity / pack size
    unit_el = tile.find(class_=re.compile(r"unit|pack.?size|quantity", re.I))
    unit_quantity: Optional[str] = unit_el.get_text(strip=True) if unit_el else None

    # Expiry / offer end date — Coles typically shows "Until dd MMM" or similar
    expiry_date: Optional[str] = None
    date_el = tile.find(class_=re.compile(r"end.?date|valid|until|offer", re.I))
    if date_el:
        raw_date = date_el.get_text(strip=True)
        expiry_date = _parse_expiry_date(raw_date)

    # Discount calculation
    discount_type: Optional[str] = None
    discount_value: Optional[float] = None
    if original_price and sale_price and original_price > sale_price:
        discount_value = round(original_price - sale_price, 2)
        discount_type = "fixed"

    return {
        "store_name": "Coles",
        "item_name": item_name,
        "sale_price": sale_price,
        "original_price": original_price,
        "unit_quantity": unit_quantity,
        "discount_type": discount_type,
        "discount_value": discount_value,
        "expiry_date": expiry_date,
        "source": "scraper",
    }


def _parse_expiry_date(text: str) -> Optional[str]:
    """Try to parse an expiry date string to ISO 8601."""
    # Patterns: "Until 2 Apr", "Ends 02/04/2025", "Valid to 2 Apr 2025"
    text = text.strip()

    # Try dd/mm/yyyy or dd/mm/yy
    m = re.search(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", text)
    if m:
        day, month = int(m.group(1)), int(m.group(2))
        year_str = m.group(3)
        year = datetime.date.today().year
        if year_str:
            year = int(year_str) if len(year_str) == 4 else 2000 + int(year_str)
        try:
            return datetime.date(year, month, day).isoformat()
        except ValueError:
            pass

    # Try "dd Mon" or "dd Mon yyyy"
    month_names = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    m2 = re.search(
        r"(\d{1,2})\s+([A-Za-z]{3})(?:\s+(\d{4}))?", text
    )
    if m2:
        day = int(m2.group(1))
        mon = month_names.get(m2.group(2).lower())
        year = int(m2.group(3)) if m2.group(3) else datetime.date.today().year
        if mon:
            try:
                return datetime.date(year, mon, day).isoformat()
            except ValueError:
                pass

    return None


class _JsOnlyPageError(RuntimeError):
    """Raised when the Coles page is detected as a JS-only SPA."""
