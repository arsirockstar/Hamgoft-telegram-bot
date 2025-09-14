from dataclasses import dataclass

@dataclass
class Product:
    sku: str
    title: str
    price: int  # Toman
    pay_link: str
    desc: str
    stock: int

PRODUCTS = [
    Product("SKU-TS-01", "تیشرت آبی", 490_000, "https://zarinp.al/your_link_ts01", "نخی، فری‌سایز", 12),
    Product("SKU-JK-02", "کت مشکی", 1_990_000, "https://zarinp.al/your_link_jk02", "اسلیم‌فیت", 5),
    Product("SKU-SN-03", "کفش اسپرت", 1_290_000, "https://zarinp.al/your_link_sn03", "راحتی روزمره", 20),
]

def search_products(q: str):
    q = (q or "").lower()
    hits = [p for p in PRODUCTS if q in p.title.lower() or q in p.sku.lower()]
    return hits