"""Орієнтири з відкритих реальних даних підприємств (Olist, Бразилія): процес замовлення
у малих продавців маркетплейсу. Це НЕ фірми вибірки S1 і не режими U/A/G — лише контекст.
Вхід: каталог із olist_orders_dataset.csv та olist_order_items_dataset.csv.
Вихід: open_firm_benchmarks.json."""
import csv, sys, json, collections, statistics as st, datetime as dt
d = sys.argv[1]
T = lambda s: dt.datetime.fromisoformat(s) if s else None
orders = list(csv.DictReader(open(f"{d}/olist_orders_dataset.csv", encoding="utf-8")))
items = list(csv.DictReader(open(f"{d}/olist_order_items_dataset.csv", encoding="utf-8")))
pct = lambda v, p: sorted(v)[int(p * (len(v) - 1))]
status = collections.Counter(o["order_status"] for o in orders)
conf = [(T(o["order_approved_at"]) - T(o["order_purchase_timestamp"])).total_seconds() / 3600
        for o in orders if o["order_approved_at"]]
deliv = [o for o in orders if o["order_status"] == "delivered" and o["order_delivered_customer_date"]]
ontime = sum(T(o["order_delivered_customer_date"]) <= T(o["order_estimated_delivery_date"]) for o in deliv)
day = {o["order_id"]: o["order_purchase_timestamp"][:10] for o in orders}
seller_orders = collections.defaultdict(set); seller_day = collections.defaultdict(set)
for it in items:
    seller_orders[it["seller_id"]].add(it["order_id"])
    seller_day[(it["seller_id"], day[it["order_id"]])].add(it["order_id"])
per_seller = [len(v) for v in seller_orders.values()]
per_day = [len(v) for v in seller_day.values()]
dates = sorted(o["order_purchase_timestamp"][:10] for o in orders)
res = dict(orders=len(orders), sellers=len(seller_orders), period=[dates[0], dates[-1]],
           share_cancelled_or_unavailable=(status["canceled"] + status["unavailable"]) / len(orders),
           confirm_hours=dict(n=len(conf), median=st.median(conf), p75=pct(conf, .75), p90=pct(conf, .9),
                              share_within_1h=sum(c <= 1 for c in conf) / len(conf),
                              share_over_24h=sum(c > 24 for c in conf) / len(conf)),
           delivered=len(deliv), share_on_time=ontime / len(deliv),
           orders_per_seller=dict(median=st.median(per_seller), p90=pct(per_seller, .9),
                                  share_sellers_under_10=sum(n < 10 for n in per_seller) / len(per_seller)),
           orders_per_seller_active_day=dict(n=len(per_day), mean=st.mean(per_day), median=st.median(per_day),
                                             p90=pct(per_day, .9), p99=pct(per_day, .99),
                                             share_days_over_8=sum(n > 8 for n in per_day) / len(per_day)))
json.dump(res, open(sys.argv[2] if len(sys.argv) > 2 else "open_firm_benchmarks.json", "w"), indent=1)
print(json.dumps(res, indent=1))
