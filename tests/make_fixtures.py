"""Generate small, clearly synthetic fixture files in the Amazon Reviews 2023 schema, for tests only.
The real analysis runs on downloaded data (see README)."""
import json
from pathlib import Path

HERE = Path(__file__).parent / "fixtures"

REVIEWS = [
    # (parent_asin, user, rating, title, text, ms timestamp, helpful, verified)
    ("B0BLEND01", "U1", 5, "Great", "Crushes ice easily and cleans up in seconds.", 1672531200000, 3, True),
    ("B0BLEND01", "U2", 1, "Loud", "Extremely loud motor and the lid leaked after two weeks.", 1675209600000, 10, True),
    ("B0BLEND01", "U3", 2, "Broke", "The blade assembly cracked within a month. Wish it had a glass jar.", 1677628800000, 4, False),
    ("B0BLEND01", "U4", 4, "Good value", "Solid power for the price<br />but the cord is short.", 1680307200000, 0, True),
    ("B0BLEND01", "U4", 4, "Good value", "Solid power for the price<br />but the cord is short.", 1680307200000, 0, True),  # duplicate
    ("B0VACUM02", "U5", 1, "Battery", "Battery dies after ten minutes and customer service never replied.", 1672617600000, 7, True),
    ("B0VACUM02", "U6", 5, "Love it", "Suction is amazing on carpet and pet hair. Would love a bigger bin.", 1675296000000, 2, True),
    ("B0VACUM02", "U7", 3, "Okay", "Works fine but the brush roll tangles with long hair constantly.", 1677715200000, 1, True),
    ("B0VACUM02", "U8", 2, "Heavy", "Too heavy to carry upstairs &amp; the filter is hard to clean.", 1680393600000, 5, True),
    ("B0VACUM02", "U9", 5, "", "ok", 1680393600000, 0, True),  # too short
    ("B0FRYER03", "U10", 4, "Crispy", "Fries come out crispy. Basket coating started peeling though.", 1675382400000, 1, True),
]

META = [
    {"parent_asin": "B0BLEND01", "title": "PowerBlend 1200W Countertop Blender", "store": "BrandA", "price": 89.99,
     "average_rating": 4.1, "rating_number": 5120},
    {"parent_asin": "B0VACUM02", "title": "Cordless Stick Vacuum with Pet Tool", "store": "BrandB", "price": None,
     "average_rating": 3.9, "rating_number": 2210},
    {"parent_asin": "B0FRYER03", "title": "5 Quart Air Fryer", "store": "BrandC", "price": 69.0,
     "average_rating": 4.5, "rating_number": 18000},
]


def write():
    HERE.mkdir(exist_ok=True)
    with (HERE / "reviews.jsonl").open("w") as fh:
        for p, u, r, t, x, ts, h, v in REVIEWS:
            fh.write(json.dumps({"rating": float(r), "title": t, "text": x, "images": [], "asin": p,
                                 "parent_asin": p, "user_id": u + "AAAAAAAAAAAAAAAA", "timestamp": ts,
                                 "helpful_vote": h, "verified_purchase": v}) + "\n")
    with (HERE / "meta.jsonl").open("w") as fh:
        for m in META:
            fh.write(json.dumps(m) + "\n")


if __name__ == "__main__":
    write()
