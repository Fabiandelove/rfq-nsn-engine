from config import DB
import psycopg2
trafienia = 0
braki = 0
wariant = 0
bazowe = 0
koncowka_litera = 0
conn = psycopg2.connect(**DB)
try:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT mpn, description FROM parts WHERE description ILIKE %s ORDER BY mpn LIMIT 10000",
            ("%nut%",)
        )
        rows = cur.fetchall()
        for mpn, opis in rows:
            if opis is None:
                braki += 1
            elif "nut" in opis.lower():
                trafienia +=1
                if mpn[-1].isalpha():
                    koncowka_litera += 1
                if "-" in mpn:
                    wariant +=1
                else:
                    bazowe +=1
    print(f"Trafienia: {trafienia} / Operacje: {len(rows)} \nWariant: {wariant} \nBazowe: {bazowe} \nBraki: {braki} \ntyp {koncowka_litera} ")
finally:
    conn.close()