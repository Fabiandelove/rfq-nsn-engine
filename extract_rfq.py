from typing import Optional
from pydantic import BaseModel, Field

class RfqLineItem(BaseModel):
    nsn: Optional[str] = Field(default=None, description="13-znakowy kod NSN w formacie XXXX-XX-XXX-XXXX lub bez myślników")
    mpn: Optional[str] = Field(default=None, description="Dokładny numer części producenta / normy AN, MS, NAS")
    qty: int = Field(..., gt=0, description="Zamawiana ilość")
    unit: str = Field(default="EA", description="Jednostka miary, np. EA, PK, FT")

class RfqExtraction(BaseModel):
    buyer_ref: Optional[str] = Field(default=None, description="Numer RFQ / referencja z maila")
    items: list[RfqLineItem] = Field(..., min_length=1)
