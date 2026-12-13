import os
import random
from datetime import datetime, timedelta
import psycopg2
from psycopg2.extras import execute_values

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "rfq_nsn_db"),
    "user": os.getenv("DB_USER", "rfq_user"),
    "password": os.getenv("DB_PASSWORD", "rfq_password"),
}

PARTS = [
    ("5315", "MS24665-283", "PIN, COTTER, CRES, 3/32 IN DIA, 1-1/2 IN LG", "EA", (0.08, 0.65)),
    ("5310", "MS21044C3", "NUT, SELF-LOCKING, HEX, CRES, 10-32 UNF-3B", "EA", (0.45, 2.40)),
    ("5310", "NAS1149F0432P", "WASHER, FLAT, AL 7075-T6, 0.250 IN ID", "EA", (0.12, 0.85)),
    ("5315", "MS20470AD4-6", "RIVET, SOLID, UNIVERSAL HEAD, 2117-T4, 1/8 IN", "EA", (0.06, 0.40)),
    ("4730", "AN815-6D", "UNION, FLARED TUBE, 37 DEG, AL, 3/8 IN OD", "EA", (2.80, 14.50)),
    ("5340", "MS21919WDG6", "CLAMP, CUSHIONED, LOOP, CRES, 3/8 IN DIA", "EA", (1.40, 6.80)),
    ("5935", "MS3106E18-1S", "CONNECTOR, PLUG, ELECTRICAL, STRAIGHT, SHELL 18", "EA", (28.00, 115.00)),
    ("2915", "MS29512-06", "PACKING, PREFORMED, FLUOROCARBON, -006", "EA", (0.60, 3.90)),
]

SUPPLIERS = [
    ("Aviall Defense & Spares", "quotes@aviall-def.example", 7),
    ("Wesco Aircraft Hardware", "rfq@wesco-aero.example", 10),
    ("B&B Specialties Mil-Spec", "sales@bbspec-mil.example", 14),
    ("Aero-Missile Fasteners Inc.", "bids@aeromissile.example", 21),
    ("Defense Logistics Supply Co.", "rfq@dls-supply.example", 5),
    ("Patriot Airframe Components", "desk@patriot-airframe.example", 12),
]

SUFFIXES = ["-1", "-2", "-3", "A", "B", "C", "D", "-8"]

def main():
    rng = random.Random(2026)
    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE historical_quotes, part_equivalents, rfqs, parts, suppliers RESTART IDENTITY CASCADE;")
            execute_values(cur, "INSERT INTO suppliers (name, email, lead_time_days) VALUES %s RETURNING id;", SUPPLIERS)
            sup_ids = [r[0] for r in cur.fetchall()]

            parts_data, ranges = [], []
            for i in range(10_000):
                fsc, base_mpn, desc, unit, pr = PARTS[i % len(PARTS)]
                v = i // len(PARTS)
                mpn = base_mpn if v == 0 else f"{base_mpn}{SUFFIXES[v % len(SUFFIXES)]}" if v < 8 else f"{base_mpn}-{v}"
                nsn = f"{fsc}-{10 + (i % 90):02d}-{(i * 104729) % 10_000_000:07d}"
                full_desc = desc if v == 0 else f"{desc} | VAR-{v}"
                parts_data.append((nsn, mpn, full_desc, unit))
                ranges.append(pr)

            execute_values(cur, "INSERT INTO parts (nsn, mpn, description, unit) VALUES %s RETURNING id, mpn;", parts_data, page_size=1000)
            parts_rows = cur.fetchall()

            eq_data = [
                (pid, f"{mpn}-ALT", "Alternate candidate - verify drawing")
                for pid, mpn in parts_rows[::6]
            ]
            execute_values(cur, "INSERT INTO part_equivalents (part_id, equivalent_mpn, notes) VALUES %s;", eq_data, page_size=1000)

            now = datetime.utcnow()
            quotes_data = []
            for idx, (pid, _) in enumerate(parts_rows):
                lo, hi = ranges[idx]
                for _ in range(rng.randint(1, 3)):
                    qty = rng.choice([1, 10, 25, 50, 100, 250])
                    disc = 1.0 if qty <= 10 else (0.85 if qty <= 100 else 0.72)
                    price = round(rng.uniform(lo, hi) * disc, 2)
                    dt = now - timedelta(days=rng.randint(1, 365))
                    quotes_data.append((pid, rng.choice(sup_ids), qty, price, dt))

            execute_values(
                cur,
                "INSERT INTO historical_quotes (part_id, supplier_id, qty, unit_price, quoted_at) VALUES %s;",
                quotes_data,
                page_size=1000,
            )
        conn.commit()
        print(f"OK: parts={len(parts_rows)}, quotes={len(quotes_data)}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
