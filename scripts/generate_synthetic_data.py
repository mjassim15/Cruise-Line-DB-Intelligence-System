#!/usr/bin/env python3
"""Generate the fictional Cruise Intelligence historical snapshot.

Uses only Python's standard library. A fixed seed makes the data reproducible.
"""

from __future__ import annotations

import argparse
import csv
import random
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 20260815

FIRST_NAMES = "Avery Maya Noah Elena Theo Priya Julian Sofia Miles Leila Owen Nora Elias Clara Mateo Zara Caleb Amara Felix Iris Daniel Hana Lucas Rina Adrian Mina Jonah Selene Marco Talia Samir Eva Rowan Nadia Leo Anika Kiran Daphne Micah Lina Evan Yara Omar Keira Nico Aisha Ben Celia Ravi June".split()
LAST_NAMES = "Hart Moreno Chen Patel Bennett Santos Kim Okafor Rivera Ali Fischer Nguyen Dawson Mehta Park Sullivan Ibrahim Costa Baker Singh Vega Torres Wright Khan Miller Lopez Hughes Diaz Reed Morgan Shaw Martin Hayes Cole Brooks Tran Young Ahmed Bell Gomez Ross Jensen Nair Flores Grant Yoon Price Das Lane Watson".split()

PORTS = [
    (1, "AZR", "Port Azure", "Belmare", "Western Isles"),
    (2, "CRL", "Coral Haven", "Belmare", "Western Isles"),
    (3, "MRD", "Meridian Bay", "Astoria", "Sun Coast"),
    (4, "SOL", "Solara Point", "Astoria", "Sun Coast"),
    (5, "LUM", "Lumen Harbor", "Caledon", "Northern Passage"),
    (6, "CPE", "Cape Ember", "Caledon", "Northern Passage"),
    (7, "VRT", "Verdant Key", "Marisol", "Island Arc"),
    (8, "MIR", "Mirage Cove", "Marisol", "Island Arc"),
]
SHIPS = [(1, "AUR", "Aurora", 240, 2018), (2, "HOR", "Horizon", 240, 2020), (3, "SOL", "Solstice", 240, 2022)]
VOYAGE_SPECS = [
    (1, 1, date(2025, 1, 6), (1, 2, 7)), (2, 2, date(2025, 2, 17), (3, 4, 8)),
    (3, 3, date(2025, 4, 7), (5, 6, 1)), (4, 1, date(2025, 5, 19), (2, 7, 1)),
    (5, 2, date(2025, 7, 7), (4, 8, 3)), (6, 3, date(2025, 8, 25), (6, 1, 5)),
    (7, 1, date(2025, 10, 6), (7, 2, 1)), (8, 2, date(2025, 11, 24), (8, 3, 4)),
    (9, 3, date(2026, 1, 12), (1, 5, 6)), (10, 1, date(2026, 3, 2), (2, 1, 7)),
    (11, 2, date(2026, 4, 20), (3, 4, 8)), (12, 3, date(2026, 6, 1), (5, 6, 1)),
]
OUTLETS = [("DIN", "Harbor Kitchen", "Dining"), ("BEV", "Blue Current Bar", "Beverage"), ("RET", "Compass Retail", "Retail"), ("SPA", "Swell Spa", "Spa"), ("ACT", "Voyager Experiences", "Activities")]
PRODUCTS = {
    "Dining": [("Sunrise Breakfast", 18), ("Seaside Lunch", 24), ("Chef's Dinner", 44), ("Oceanview Tasting", 58), ("Late Night Plate", 16), ("Family Dinner", 36), ("Fresh Catch", 49), ("Garden Bowl", 22), ("Dessert Trio", 14), ("Celebration Cake", 32)],
    "Beverage": [("Sparkling Water", 5), ("Citrus Cooler", 9), ("House Coffee", 6), ("Harbor Mocktail", 12), ("Island Cocktail", 16), ("Wine by the Glass", 14), ("Craft Soda", 7), ("Premium Coffee", 8), ("Sunset Spritz", 15), ("Tasting Flight", 20)],
    "Retail": [("Voyage Journal", 18), ("Port Postcard Set", 9), ("Canvas Tote", 26), ("Sun Hat", 32), ("Ship Hoodie", 48), ("Travel Adapter", 29), ("Photo Print", 22), ("Local Craft", 38), ("Reusable Bottle", 24), ("Keepsake Ornament", 16)],
    "Spa": [("Massage Session", 95), ("Facial Treatment", 88), ("Thermal Pass", 42), ("Salon Service", 55), ("Wellness Class", 24), ("Aromatherapy Add-on", 18), ("Recovery Treatment", 72), ("Spa Day Pass", 64), ("Manicure", 36), ("Relaxation Package", 120)],
    "Activities": [("Shore Activity", 68), ("Harbor Walking Tour", 44), ("Photo Session", 32), ("Cooking Workshop", 38), ("Navigation Talk", 14), ("Art Class", 24), ("Deck Experience", 20), ("Local Tasting", 52), ("Family Game Pass", 16), ("Sunset Viewing", 28)],
}


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def choose(rng: random.Random, weights: dict[str, float]) -> str:
    names, values = zip(*weights.items())
    return rng.choices(names, weights=values, k=1)[0]


def build(mode: str) -> dict[str, list[dict]]:
    full = mode == "full"
    rng = random.Random(SEED if full else SEED + 1)
    guest_count, passengers, charge_range = (1800, 200, (9, 16)) if full else (30, 20, (4, 6))
    voyage_specs = VOYAGE_SPECS if full else VOYAGE_SPECS[:2]
    active_ship_ids = {spec[1] for spec in voyage_specs}
    ships = [ship for ship in SHIPS if ship[0] in active_ship_ids]
    data: dict[str, list[dict]] = defaultdict(list)
    data["ports"] = [dict(zip(("port_id", "port_code", "port_name", "country", "region"), row)) for row in PORTS]
    data["ships"] = [dict(zip(("ship_id", "ship_code", "ship_name", "guest_capacity", "launched_year"), row)) for row in ships]

    cabins_by_ship: dict[int, list[int]] = defaultdict(list)
    cabin_id = 1
    for ship_id, _, _, _, _ in ships:
        for number in range(1, 121):
            cabin_class = "Interior" if number <= 36 else "Oceanview" if number <= 72 else "Balcony" if number <= 108 else "Suite"
            data["cabins"].append({"cabin_id": cabin_id, "ship_id": ship_id, "cabin_number": f"{number:04d}", "cabin_class": cabin_class, "capacity": 2})
            cabins_by_ship[ship_id].append(cabin_id)
            cabin_id += 1

    for guest_id in range(1, guest_count + 1):
        data["guests"].append({
            "guest_id": guest_id,
            "first_name": FIRST_NAMES[(guest_id - 1) % len(FIRST_NAMES)],
            "last_name": LAST_NAMES[((guest_id - 1) // len(FIRST_NAMES)) % len(LAST_NAMES)],
            "loyalty_tier": choose(rng, {"Blue": .48, "Silver": .28, "Gold": .18, "Platinum": .06}),
            "home_region": choose(rng, {"North America": .46, "Europe": .25, "Latin America": .16, "Asia Pacific": .13}),
        })
    guest_by_id = {row["guest_id"]: row for row in data["guests"]}
    cabin_by_id = {row["cabin_id"]: row for row in data["cabins"]}

    products_by_ship_category: dict[tuple[int, str], list[dict]] = defaultdict(list)
    outlet_id, product_id = 1, 1
    for ship_id, ship_code, _, _, _ in ships:
        for outlet_code, outlet_name, category in OUTLETS:
            data["outlets"].append({"outlet_id": outlet_id, "ship_id": ship_id, "outlet_code": outlet_code, "outlet_name": outlet_name, "outlet_type": category})
            for index, (name, price) in enumerate(PRODUCTS[category], 1):
                product = {"product_id": product_id, "outlet_id": outlet_id, "product_code": f"{ship_code}-{outlet_code}-{index:02d}", "product_name": name, "category": category, "list_price": f"{price:.2f}"}
                data["products"].append(product)
                products_by_ship_category[(ship_id, category)].append(product)
                product_id += 1
            outlet_id += 1

    reservation_id = voyage_stop_id = charge_line_id = 1
    next_new_guest = 1
    reservation_contexts = []
    for voyage_id, ship_id, start_date, stop_ports in voyage_specs:
        end_date = start_date + timedelta(days=7)
        data["voyages"].append({"voyage_id": voyage_id, "voyage_code": f"VY-{start_date:%Y%m%d}-{ship_id}", "ship_id": ship_id, "start_date": start_date.isoformat(), "end_date": end_date.isoformat(), "status": "completed"})
        for stop_order, port_id in enumerate(stop_ports, 1):
            arrival = datetime.combine(start_date + timedelta(days=(2, 4, 6)[stop_order - 1]), datetime.min.time()).replace(hour=8)
            data["voyage_stops"].append({"voyage_stop_id": voyage_stop_id, "voyage_id": voyage_id, "port_id": port_id, "stop_order": stop_order, "arrival_at": arrival.isoformat(sep=" "), "departure_at": arrival.replace(hour=18).isoformat(sep=" ")})
            voyage_stop_id += 1
        voyage_guests, seen = [], set()
        while len(voyage_guests) < passengers:
            guest_id = next_new_guest if next_new_guest <= guest_count else rng.randint(1, guest_count)
            if guest_id not in seen:
                seen.add(guest_id)
                voyage_guests.append(guest_id)
                if next_new_guest <= guest_count:
                    next_new_guest += 1
        for index, guest_id in enumerate(voyage_guests):
            cabin_id_for_reservation = cabins_by_ship[ship_id][index // 2]
            data["reservations"].append({"reservation_id": reservation_id, "reservation_code": f"RSV-{reservation_id:06d}", "guest_id": guest_id, "voyage_id": voyage_id, "cabin_id": cabin_id_for_reservation, "booked_on": (start_date - timedelta(days=rng.randint(21, 180))).isoformat(), "reservation_status": "completed"})
            reservation_contexts.append((reservation_id, ship_id, start_date, guest_by_id[guest_id], cabin_by_id[cabin_id_for_reservation]))
            reservation_id += 1

    ship_multiplier = {1: {"Dining": 1, "Beverage": .98, "Retail": 1.22, "Spa": .93, "Activities": 1}, 2: {"Dining": 1, "Beverage": 1.02, "Retail": .98, "Spa": 1.20, "Activities": 1}, 3: {"Dining": 1.12, "Beverage": 1.05, "Retail": 1, "Spa": 1, "Activities": 1.10}}
    cabin_multiplier = {"Interior": .84, "Oceanview": .96, "Balcony": 1.13, "Suite": 1.42}
    loyalty_multiplier = {"Blue": .93, "Silver": .99, "Gold": 1.08, "Platinum": 1.18}
    for reservation_id_for_charge, ship_id, start_date, guest, cabin in reservation_contexts:
        for _ in range(rng.randint(*charge_range)):
            day = rng.randrange(7)
            weights = {"Dining": .36, "Beverage": .25, "Retail": .16, "Spa": .10, "Activities": .13}
            if day in (2, 4, 6):
                weights = {"Dining": .27, "Beverage": .18, "Retail": .15, "Spa": .07, "Activities": .33}
            for category in weights:
                weights[category] *= ship_multiplier[ship_id][category]
            category = choose(rng, weights)
            product = rng.choice(products_by_ship_category[(ship_id, category)])
            quantity = 2 if rng.random() < .12 and category in ("Dining", "Beverage") else 1
            amount = float(product["list_price"]) * cabin_multiplier[cabin["cabin_class"]] * loyalty_multiplier[guest["loyalty_tier"]] * rng.uniform(.90, 1.10)
            charged_at = datetime.combine(start_date + timedelta(days=day), datetime.min.time()).replace(hour=rng.randint(8, 22), minute=rng.choice((0, 15, 30, 45)))
            data["charge_lines"].append({"charge_line_id": charge_line_id, "charge_code": f"CHG-{charge_line_id:08d}", "reservation_id": reservation_id_for_charge, "product_id": product["product_id"], "charged_at": charged_at.isoformat(sep=" "), "quantity": quantity, "unit_amount": f"{amount:.2f}"})
            charge_line_id += 1
    return data


FIELDS = {
    "ports": "port_id port_code port_name country region", "ships": "ship_id ship_code ship_name guest_capacity launched_year",
    "voyages": "voyage_id voyage_code ship_id start_date end_date status", "voyage_stops": "voyage_stop_id voyage_id port_id stop_order arrival_at departure_at",
    "cabins": "cabin_id ship_id cabin_number cabin_class capacity", "guests": "guest_id first_name last_name loyalty_tier home_region",
    "reservations": "reservation_id reservation_code guest_id voyage_id cabin_id booked_on reservation_status", "outlets": "outlet_id ship_id outlet_code outlet_name outlet_type",
    "products": "product_id outlet_id product_code product_name category list_price", "charge_lines": "charge_line_id charge_code reservation_id product_id charged_at quantity unit_amount",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("full", "sample"), default="full")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        shutil.rmtree(args.output)
    data = build(args.mode)
    for table, field_string in FIELDS.items():
        write_csv(args.output / f"{table}.csv", field_string.split(), data[table])
    print(f"Generated {args.mode}: {len(data['ships'])} ships, {len(data['voyages'])} voyages, {len(data['guests'])} guests, {len(data['charge_lines'])} charge lines")


if __name__ == "__main__":
    main()
