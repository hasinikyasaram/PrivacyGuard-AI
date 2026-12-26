"""Demo e-commerce storefront catalog and inventory data.

Provides realistic sample products for a small independent gear & lifestyle
store ("Northwind Goods"). Requests to these resources pass through the
PrivacyGuard AI gateway and enforcement layer.
"""

from __future__ import annotations

from typing import Any

PRODUCTS: list[dict[str, Any]] = [
    {
        "id": "prod-101",
        "sku": "NW-CAM-01",
        "name": "Meridian Canvas Tote",
        "category": "Bags",
        "price_usd": 68.00,
        "short_description": "Water-resistant 16oz waxed canvas everyday carry tote.",
        "description": "Built for daily commutes and weekend markets with reinforced bridle leather handles, a padded 15-inch laptop sleeve, and two quick-access exterior pockets.",
        "rating": 4.8,
        "reviews_count": 124,
        "in_stock": True,
        "stock_qty": 42,
        "accent": "#38BDF8",
    },
    {
        "id": "prod-102",
        "sku": "NW-TEC-04",
        "name": "Kestrel Desk Lamp",
        "category": "Lighting",
        "price_usd": 119.00,
        "short_description": "Dimmable matte-aluminum task lamp with warm-to-daylight CRI 95 LED.",
        "description": "Precision-machined counterweight arm with stepless rotary dimming and memory presets. Engineered for flicker-free late-night reading and studio desks.",
        "rating": 4.9,
        "reviews_count": 89,
        "in_stock": True,
        "stock_qty": 18,
        "accent": "#818CF8",
    },
    {
        "id": "prod-103",
        "sku": "NW-KTC-07",
        "name": "Solstice Ceramic Pour-Over",
        "category": "Kitchen",
        "price_usd": 54.00,
        "short_description": "Hand-glazed stoneware brewer with spiral drainage ribs.",
        "description": "Wheel-thrown matte slate stoneware holds thermal mass steady through extraction. Fits standard size-02 paper filters and includes a cork coaster.",
        "rating": 4.7,
        "reviews_count": 63,
        "in_stock": True,
        "stock_qty": 31,
        "accent": "#34D399",
    },
    {
        "id": "prod-104",
        "sku": "NW-AUD-02",
        "name": "Harbor Wireless Speaker",
        "category": "Audio",
        "price_usd": 149.00,
        "short_description": "Compact IP67 Bluetooth speaker with 18-hour battery life.",
        "description": "Dual passive radiators deliver balanced room-filling sound inside a woven acoustic fabric shell. USB-C fast charging and stereo pairing supported.",
        "rating": 4.6,
        "reviews_count": 211,
        "in_stock": True,
        "stock_qty": 12,
        "accent": "#FBBF24",
    },
    {
        "id": "prod-105",
        "sku": "NW-OUT-09",
        "name": "Alpine Insulated Flask",
        "category": "Outdoors",
        "price_usd": 38.00,
        "short_description": "Double-wall vacuum stainless steel 750ml bottle.",
        "description": "Keeps drinks cold for 24 hours or hot for 12 hours. Powder-coated grip finish resists scratches and fits standard bicycle cages.",
        "rating": 4.8,
        "reviews_count": 304,
        "in_stock": True,
        "stock_qty": 67,
        "accent": "#38BDF8",
    },
    {
        "id": "prod-106",
        "sku": "NW-WRK-11",
        "name": "Atlas Mechanical Keyboard",
        "category": "Workspace",
        "price_usd": 165.00,
        "short_description": "75% hot-swappable tactile keyboard with gasket mount.",
        "description": "CNC-anodized navy top frame paired with PBT dye-sub keycaps, per-key south-facing lighting, and tri-mode wireless connectivity.",
        "rating": 4.9,
        "reviews_count": 147,
        "in_stock": True,
        "stock_qty": 9,
        "accent": "#A78BFA",
    },
    {
        "id": "prod-107",
        "sku": "NW-TRV-03",
        "name": "Waypoint Tech Pouch",
        "category": "Bags",
        "price_usd": 45.00,
        "short_description": "Accordion organizer for chargers, cables, and SD cards.",
        "description": "Weatherproof recycled ripstop shell with magnetic clamshell opening, elastic loops, and a hidden passport pocket.",
        "rating": 4.7,
        "reviews_count": 98,
        "in_stock": True,
        "stock_qty": 54,
        "accent": "#2DD4BF",
    },
    {
        "id": "prod-108",
        "sku": "NW-HOM-05",
        "name": "Drift Merino Throw",
        "category": "Home",
        "price_usd": 128.00,
        "short_description": "Breathable 100% extrafine merino wool knit blanket.",
        "description": "Responsibly sourced wool woven in a subtle herringbone pattern. Soft next to skin and naturally temperature-regulating year-round.",
        "rating": 4.8,
        "reviews_count": 76,
        "in_stock": True,
        "stock_qty": 15,
        "accent": "#F472B6",
    },
]

_PRODUCTS_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in PRODUCTS}


def list_products(category: str | None = None) -> list[dict[str, Any]]:
    """Return public catalog summaries (without internal warehouse metadata)."""
    items = PRODUCTS
    if category and category.lower() != "all":
        items = [p for p in items if p["category"].lower() == category.lower()]
    return [
        {k: v for k, v in p.items() if k not in {"stock_qty"}}
        for p in items
    ]


def get_product(product_id: str) -> dict[str, Any] | None:
    """Return detailed product info by ID."""
    product = _PRODUCTS_BY_ID.get(product_id)
    if not product:
        return None
    return {k: v for k, v in product.items() if k not in {"stock_qty"}}


def get_inventory_snapshot() -> list[dict[str, Any]]:
    """Return SKU-level inventory counts for authorized integrations only."""
    return [
        {
            "id": p["id"],
            "sku": p["sku"],
            "name": p["name"],
            "stock_qty": p["stock_qty"],
            "in_stock": p["in_stock"],
            "reorder_needed": p["stock_qty"] < 15,
        }
        for p in PRODUCTS
    ]
