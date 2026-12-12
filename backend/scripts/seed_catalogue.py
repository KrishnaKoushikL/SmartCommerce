"""Explicit local opt-in only. Run from backend as a module."""
import argparse
from decimal import Decimal

from sqlalchemy import select, text

from app.database import SessionLocal
from app.models import Product
from app.repositories.inventory_repository import create_inventory_log

CATALOGUE = {
    "Office": [
        ("Fold Desk Lamp", 1499, "Dimmable warm light with a folding arm."),
        ("Grid Desk Mat", 899, "Wide charcoal felt surface with a rubber base."),
        ("Lift Laptop Stand", 1899, "Ventilated aluminium riser for 13 to 16 inch laptops."),
        ("Stack File Tray", 649, "Two stackable powder-coated document trays."),
    ],
    "Lifestyle": [
        ("Trail Flask", 1199, "Leak-resistant insulated steel bottle, 750 ml."),
        ("Metro Daypack", 2499, "18 litre commuter bag with a padded laptop sleeve."),
        ("Canvas Cable Pouch", 499, "Zip organiser with six elastic loops."),
        ("Focus Timer", 799, "Quiet magnetic timer with a rotating dial."),
    ],
    "Electronics": [
        ("Stream Webcam", 2899, "1080p USB webcam with a privacy shutter."),
        ("Pocket Power Bank", 2199, "10000 mAh battery with two USB-C ports."),
        ("GaN Travel Charger", 2799, "Compact 65 W dual-port wall adapter."),
        ("View 24 Monitor", 10999, "Full HD IPS display with adjustable tilt."),
    ],
    "Audio": [
        ("Mini Conference Mic", 1899, "USB tabletop microphone with mute control."),
        ("Pebble Speaker", 1999, "Rechargeable Bluetooth speaker with a carry loop."),
        ("Loop Earbuds", 2999, "In-ear wireless pair with a compact charging case."),
        ("Studio Headphones", 4499, "Over-ear cushions and a detachable braided cable."),
    ],
    "Accessories": [
        ("Link USB Hub", 1599, "Four USB ports in a slim aluminium shell."),
        ("Glide Silent Mouse", 999, "Quiet switches and adjustable tracking speed."),
        ("Type Mechanical Keyboard", 3499, "Compact layout with tactile switches."),
        ("Arc Headphones", 5999, "Wireless over-ear design with memory foam pads."),
    ],
}


def seed(db):
    db.execute(text("SELECT pg_advisory_xact_lock(913091)"))
    existing = set(db.scalars(select(Product.name)))
    for category, rows in CATALOGUE.items():
        for name, price, description in rows:
            if name in existing:
                continue
            image = next((url for word, url in (
                ("Mouse", "/mouse.svg"), ("Keyboard", "/keyboard.svg"),
                ("Headphones", "/audio.svg")) if word in name),
                "/" + name.lower().replace(" ", "-") + ".svg")
            product = Product(name=name, category=category, description=description,
                              price=Decimal(price), stock_quantity=12, image_url=image)
            db.add(product)
            db.flush()
            create_inventory_log(db, product.id, 12, "INITIAL_STOCK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", required=True, action="store_true")
    parser.parse_args()
    with SessionLocal.begin() as session:
        if session.scalar(text("SELECT current_database()")) != "neondb":
            raise SystemExit("Unexpected development target")
        seed(session)

