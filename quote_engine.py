import os
import psycopg2
from match_parts import DB, match_item
from rfq_parser import parse_rfq_text

def get_pricing_and_draft(cur, part_row, req_nsn: str | None, qty: int, unit: str):
    part_id, db_nsn, db_mpn, desc, db_unit = part_row
    flags = []
    if req_nsn and db_nsn and req_nsn != db_nsn:
        flags.append(f"NSN_MISMATCH: req={req_nsn} vs db={db_nsn}")

    cur.execute(
        """
        SELECT q.qty, q.unit_price, s.name, s.email, s.lead_time_days
        FROM historical_quotes q
        LEFT JOIN suppliers s ON s.id = q.supplier_id
        WHERE q.part_id = %s
        ORDER BY ABS(q.qty - %s) ASC, q.quoted_at DESC
        LIMIT 3;
        """,
        (part_id, qty),
    )
    direct_quotes = cur.fetchall()

    if direct_quotes:
        avg_unit = round(sum(float(r[1]) for r in direct_quotes) / len(direct_quotes), 2)
        best_sup = direct_quotes[0][2] or "TBD Supplier"
        lead = direct_quotes[0][4]
        return {
            "status": "QUOTED_HISTORY",
            "flags": flags,
            "unit_price": avg_unit,
            "total_price": round(avg_unit * qty, 2),
            "supplier": best_sup,
            "lead_time_days": lead,
            "supplier_rfq_draft": None,
        }

    base_prefix = db_mpn[:7]
    cur.execute(
        """
        SELECT q.unit_price, s.name, s.email
        FROM historical_quotes q
        JOIN parts p ON p.id = q.part_id
        LEFT JOIN suppliers s ON s.id = q.supplier_id
        WHERE p.mpn LIKE %s
        ORDER BY q.quoted_at DESC
        LIMIT 5;
        """,
        (f"{base_prefix}%",),
    )
    fam_quotes = cur.fetchall()
    flags.append("NO_DIRECT_QUOTE_HISTORY")

    if fam_quotes:
        est_unit = round(sum(float(r[0]) for r in fam_quotes) / len(fam_quotes), 2)
        sup_name, sup_email = fam_quotes[0][1] or "Mil-Spec Vendor", fam_quotes[0][2] or "rfq@vendor.example"
    else:
        est_unit = 1.50
        sup_name, sup_email = "Mil-Spec Vendor", "rfq@vendor.example"

    draft = (
        f"TO: {sup_email} ({sup_name})\n"
        f"SUBJECT: RFQ Quote Request - MPN {db_mpn} / NSN {db_nsn or 'N/A'}\n"
        f"Please quote unit price, lead time, and CoC for {qty} {unit or db_unit} of {db_mpn} ({desc})."
    )
    return {
        "status": "NEEDS_SUPPLIER_RFQ",
        "flags": flags,
        "est_unit_price": est_unit,
        "est_total_price": round(est_unit * qty, 2),
        "supplier_rfq_draft": draft,
    }

def main():
    sample = "RFQ #409: Need 50 EA MS21044C3 and NSN 5310-12-345-6789 urgently."
    parsed = parse_rfq_text(sample)

    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            for item in parsed.items:
                mode, matches = match_item(cur, item.mpn, item.nsn)
                print(f"=== ITEM: qty={item.qty} {item.unit} | mpn={item.mpn} | nsn={item.nsn} ({mode}) ===")
                for m in matches[:1]:
                    res = get_pricing_and_draft(cur, m, item.nsn, item.qty, item.unit)
                    print(f"Part: id={m[0]} | mpn={m[2]} | nsn={m[1]}")
                    print(f"Status: {res['status']} | Flags: {res['flags']}")
                    if res.get("unit_price") is not None:
                        print(f"Price: ${res['unit_price']}/ea -> Total: ${res['total_price']} (sup={res['supplier']}, lead={res['lead_time_days']}d)")
                    else:
                        print(f"Est. Price: ${res['est_unit_price']}/ea -> Est. Total: ${res['est_total_price']}")
                        print("--- DRAFT RFQ DO DOSTAWCY ---")
                        print(res["supplier_rfq_draft"])
    finally:
        conn.close()

if __name__ == "__main__":
    main()
