import os
import psycopg2
from rfq_parser import parse_rfq_text

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "rfq_nsn_db"),
    "user": os.getenv("DB_USER", "rfq_user"),
    "password": os.getenv("DB_PASSWORD", "rfq_password"),
}

def match_item(cur, mpn: str | None, nsn: str | None):
    if mpn:
        cur.execute("SELECT id, nsn, mpn, description, unit FROM parts WHERE UPPER(mpn) = UPPER(%s) LIMIT 5;", (mpn,))
        rows = cur.fetchall()
        if rows:
            return "EXACT_MPN", rows

    if nsn:
        cur.execute("SELECT id, nsn, mpn, description, unit FROM parts WHERE nsn = %s LIMIT 5;", (nsn,))
        rows = cur.fetchall()
        if rows:
            return "EXACT_NSN", rows

    query_str = mpn or nsn or ""
    cur.execute(
        """
        SELECT id, nsn, mpn, description, unit, similarity(mpn, %s) AS sim
        FROM parts
        WHERE mpn %% %s OR description %% %s
        ORDER BY sim DESC
        LIMIT 5;
        """,
        (query_str, query_str, query_str),
    )
    return "TRIGRAM", cur.fetchall()

def get_quotes(cur, part_id: int):
    cur.execute(
        """
        SELECT q.qty, q.unit_price, s.name, s.lead_time_days
        FROM historical_quotes q
        LEFT JOIN suppliers s ON s.id = q.supplier_id
        WHERE q.part_id = %s
        ORDER BY q.quoted_at DESC
        LIMIT 5;
        """,
        (part_id,),
    )
    return cur.fetchall()

def main():
    sample = "RFQ #409: Need 50 EA MS21044C3 and NSN 5310-12-345-6789 urgently."
    parsed = parse_rfq_text(sample)

    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            for item in parsed.items:
                mode, matches = match_item(cur, item.mpn, item.nsn)
                print(f"REQ qty={item.qty} {item.unit} | mpn={item.mpn} | nsn={item.nsn} -> {mode}")
                for m in matches:
                    part_id = m[0]
                    quotes = get_quotes(cur, part_id)
                    print(f"  MATCH id={part_id} nsn={m[1]} mpn={m[2]} | {m[3][:65]}")
                    for q in quotes:
                        print(f"    quote: qty={q[0]} @  | sup={q[2]} ({q[3]}d)")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
