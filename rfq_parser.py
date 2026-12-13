import re
from typing import Optional
from pydantic import BaseModel, Field

NSN_RE = re.compile(r"\b(\d{4}-?\d{2}-?\d{3}-?\d{4})\b")
MPN_RE = re.compile(r"\b((?:AN|MS|NAS)[A-Z0-9-]{2,})\b", re.IGNORECASE)
QTY_RE = re.compile(r"(?:\b(?:QTY|Q-TY|NEED|FOR)\s*[:x-]?\s*(\d{1,6})\b|\b(\d{1,6})\s*(EA|PK|FT|PCS|PC)\b)", re.IGNORECASE)

class RfqLineItem(BaseModel):
    nsn: Optional[str] = None
    mpn: Optional[str] = None
    qty: int = Field(default=1, gt=0)
    unit: str = Field(default="EA")

class RfqExtraction(BaseModel):
    buyer_ref: Optional[str] = None
    items: list[RfqLineItem]

def normalize_nsn(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 13:
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:9]}-{digits[9:]}"
    return raw.upper()

def parse_rfq_text(text: str) -> RfqExtraction:
    ref_match = re.search(r"\bRFQ\s*#?\s*([A-Z0-9-]+)", text, re.IGNORECASE)
    buyer_ref = ref_match.group(1) if ref_match else None

    nsns = [normalize_nsn(m) for m in NSN_RE.findall(text)]
    mpns = [m.upper() for m in MPN_RE.findall(text)]

    qty_match = QTY_RE.search(text)
    if qty_match:
        qty = int(qty_match.group(1) or qty_match.group(2))
        unit = (qty_match.group(3) or "EA").upper()
    else:
        qty, unit = 1, "EA"

    count = max(len(nsns), len(mpns), 1)
    items = [
        RfqLineItem(
            nsn=nsns[i] if i < len(nsns) else None,
            mpn=mpns[i] if i < len(mpns) else None,
            qty=qty,
            unit=unit,
        )
        for i in range(count)
    ]
    return RfqExtraction(buyer_ref=buyer_ref, items=items)

if __name__ == "__main__":
    sample = "RFQ #409: Need 50 EA MS21044C3 and NSN 5310-12-345-6789 urgently."
    print(parse_rfq_text(sample).model_dump_json(indent=2))
