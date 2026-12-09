"""Price the Ethernet interface ADR-159 requires, from the live JLCPCB/LCSC catalogue.

WHY THIS EXISTS
    ADR-159 says the Ethernet cost "has not been priced, and it should be before the outline is
    redrawn". This script closes that open item instead of leaving it as an opinion.

WHAT IT ASKS
    Four questions, because a PHY decision is a four-part BOM line, not one part:
      1. cheapest in-stock RMII PHY (LAN8720A / DP83848 / KSZ8081 class)
      2. in-stock MagJack (RJ45 with integrated magnetics) -- the area-dominant item
      3. alternatively, a bare RJ45 plus discrete magnetics
      4. a 25 MHz crystal if the PHY needs one (LAN8720A can clock from its own crystal)

METHOD
    LCSC search API, same endpoint resolve_lcsc.py uses. Stock floor is 1,000 units to match the
    project's existing "can actually be bought" rule. Prices are the 1-unit tier, which is the
    worst case for a prototype run.
"""
import json
import sys
import urllib.parse
import urllib.request

ENDPOINT = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0",
}

QUERIES = [
    ("RMII PHY", "LAN8720A"),
    ("RMII PHY", "DP83848"),
    ("RMII PHY", "KSZ8081"),
    ("MagJack", "RJ45 with transformer"),
    ("MagJack", "HR911105A"),
    ("bare RJ45", "RJ45 connector 8P8C"),
    ("crystal", "25MHz crystal 3225"),
]


def search(keyword, page=1):
    # The working reference (resolve_lcsc.py:89) sends ONLY keyword/paging. Adding
    # componentLibraryType -- either value -- returns 0 rows for every part, so the filter is
    # omitted rather than guessed at.
    body = json.dumps({"keyword": keyword, "currentPage": page, "pageSize": 20}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    seen = {}
    for group, kw in QUERIES:
        try:
            data = search(kw)
        except Exception as exc:                      # noqa: BLE001 - report, never guess
            print("  %-10s %-26s FAILED: %s" % (group, kw, exc))
            continue
        rows = (((data.get("data") or {}).get("componentPageInfo") or {}).get("list")) or []
        print("\n== %s :: %r -> %d rows ==" % (group, kw, len(rows)))
        for row in rows[:6]:
            code = row.get("componentCode") or row.get("lcsc") or "?"
            stock = row.get("stockCount") or 0
            price = row.get("componentPrices") or []
            p1 = price[0].get("productPrice") if price else None
            desc = (row.get("describe") or row.get("componentModelEn") or "")[:58]
            if code in seen:
                continue
            seen[code] = (group, p1, stock, desc)
            print("  %-13s stock %-8s $%-7s %s" % (code, stock, p1, desc))

    print("\n== SUMMARY: in-stock (>=1000), 1-unit price ==")
    for code, (group, p1, stock, desc) in sorted(seen.items(),
                                                 key=lambda kv: (kv[1][0], kv[1][1] or 99)):
        if stock and stock >= 1000:
            print("  %-10s %-13s $%-7s stock %-8s %s" % (group, code, p1, stock, desc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
