import psycopg2

for line in psycopg2:
    clean_code = (line.get("raw_code") or "").upper().strip()
    qty = (line.get("qty") or 0)
    price = (line.get("invoiced_price") or 0)
    total = round(price * qty, 2)
    ref_price = (REF_PRICES.get(clean_code))
    if ref_price is None:
        print("Brak ceny bazowej")
        continue
    diffrence = ((price - ref_price) / ref_price * 100)
    if diffrence > + 10:
        print("Cena wyzsza niz bazowa")
    elif diffrence < - 15:
        print("Cena nizsza niz bazowa")
    else:
        print("Cena jest zgodna z bazowa")