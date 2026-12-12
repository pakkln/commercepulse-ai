"""Generate reproducible synthetic campaign data; no API calls required."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb

SEED = 42
OUT = Path(__file__).resolve().parent


def main():
    rng = np.random.default_rng(SEED)
    categories = ['FMCG', 'Fashion', 'Lifestyle', 'Electronics']
    counts = [90, 54, 54, 2]
    shares = np.array(counts) / sum(counts)
    names = {
        'FMCG': ['Shampoo', 'Snack', 'Body wash', 'Detergent', 'Tea'],
        'Fashion': ['T-shirt', 'Jeans', 'Dress', 'Blouse', 'Skirt'],
        'Lifestyle': ['Mug', 'Pillow', 'Lamp', 'Organizer', 'Bottle'],
        'Electronics': ['Cable', 'Charger'],
    }
    price_ranges = [(80, 220), (150, 400), (120, 350), (200, 500)]
    products = []
    for cat, count, (lo, hi) in zip(categories, counts, price_ranges):
        for i in range(count):
            products.append((f'P{len(products)+1:03}', f'{names[cat][i % len(names[cat])]} {i+1}', cat, int(rng.integers(lo, hi+1)), int(rng.integers(500, 2500))))
    products = pd.DataFrame(products, columns=['product_id','name','category','price','stock'])
    vouchers = []
    for cat in categories:
        for kind, value in [('free_shipping',30),('pct_off',10),('fixed_off',20),('free_shipping',40),('pct_off',15)]:
            vouchers.append((f'V{len(vouchers)+1:02}',kind,value,cat))
    vouchers = pd.DataFrame(vouchers, columns=['voucher_id','type','value','category_scope'])
    content, performance = [], []
    # Allocate exposure by category and compensate for average price/conversion
    # so revenue shares remain approximately aligned with the target mix.
    for cat, n in zip(categories, [675,405,405,15]):
        pool = products[products.category == cat].reset_index(drop=True)
        vp = vouchers[vouchers.category_scope == cat].reset_index(drop=True)
        # Expected conversion and CTR multipliers, used only for exposure scaling.
        mean_ctr = (1 + (0.3/4 if cat == 'Lifestyle' else 0)) * (1 + 0.25*0.5*0.5)
        mean_cvr = (1 + (0.4/4 if cat == 'Fashion' else 0)) * (1 + (0.3*0.4 if cat == 'FMCG' else 0))
        mean_slot = 1 + (0.5*0.25*3/24 if cat == 'FMCG' else 0)
        for _ in range(n):
            p = pool.iloc[int(rng.integers(len(pool)))]
            v = vp.iloc[int(rng.integers(len(vp)))]
            fmt = rng.choice(['short_video','livestream','banner'], p=[.5,.25,.25])
            style = rng.choice(['styling','review','unboxing','showcase'])
            duration = int(rng.choice([15,20,30,45,60,90])) if fmt == 'short_video' else int(rng.integers(900,3601)) if fmt == 'livestream' else 0
            hour = int(rng.integers(24))
            weekday = rng.choice(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])
            tone = rng.choice(['warm','cool'])
            cid = f'C{len(content)+1:04}'
            content.append((cid,p.product_id,fmt,style,duration,hour,weekday,tone,v.voucher_id))
            exposure = 4000 * 200 / (p.price * mean_ctr * mean_cvr * mean_slot)
            if cat == 'FMCG' and fmt == 'livestream' and 20 <= hour <= 22:
                exposure *= 1.5  # P2: additional audience, not higher conversion
            views = max(1,int(exposure*rng.lognormal(-.5*.25**2,.25)))
            ctr = .065 * rng.lognormal(-.5*.10**2,.10)
            if cat == 'Lifestyle' and style == 'review': ctr *= 1.3
            if fmt == 'short_video' and duration <= 30: ctr *= 1.25
            clicks = int(rng.binomial(views,min(ctr, .95)))
            carts = int(rng.binomial(clicks,.32))
            conversion = .25 * rng.lognormal(-.5*.10**2,.10)
            if cat == 'Fashion' and style == 'styling': conversion *= 1.4
            if cat == 'FMCG' and v.type == 'free_shipping': conversion *= 1.3
            orders = int(rng.binomial(carts,min(conversion,.95)))
            redemptions = int(rng.binomial(orders,.7))
            # Gross merchandise revenue before vouchers; not profit or net revenue.
            performance.append((cid,views,clicks,carts,orders,redemptions,int(orders*p.price)))
    content = pd.DataFrame(content, columns=['content_id','product_id','format','style','duration_sec','post_hour','weekday','thumbnail_tone','voucher_id'])
    performance = pd.DataFrame(performance, columns=['content_id','views','clicks','add_to_cart','orders','voucher_redemptions','revenue'])
    assert len(products)==200 and len(vouchers)==20 and len(content)==len(performance)==1500
    assert (performance.views >= performance.clicks).all()
    assert (performance.clicks >= performance.add_to_cart).all()
    assert (performance.add_to_cart >= performance.orders).all()
    assert (performance.orders >= performance.voucher_redemptions).all()
    key = {'seed': SEED, 'definitions': {'CTR':'sum(clicks)/sum(views)', 'CVR':'sum(orders)/sum(clicks)', 'orders':'mean orders per content', 'revenue':'gross merchandise revenue in THB before voucher discounts'}, 'patterns': [
        {'id':'P1','category':'Fashion','metric':'CVR','segment_a':'styling','segment_b':'showcase','target_ratio':1.4},
        {'id':'P2','category':'FMCG','metric':'orders','filter':'livestream','segment_a':'post_hour 20–22 inclusive','segment_b':'other hours','target_ratio':1.5},
        {'id':'P3','category':'FMCG','metric':'CVR','segment_a':'free_shipping','segment_b':'pct_off','target_ratio':1.3},
        {'id':'P4','category':'Lifestyle','metric':'CTR','segment_a':'review','segment_b':'other styles','target_ratio':1.3},
        {'id':'P5','category':'All','metric':'CTR','filter':'short_video','segment_a':'duration_sec <= 30','segment_b':'duration_sec > 30','target_ratio':1.25}], 'decoys':[{'id':'D1','factor':'weekday'},{'id':'D2','factor':'thumbnail_tone'}]}
    OUT.mkdir(parents=True,exist_ok=True)
    with duckdb.connect(str(OUT/'commercepulse.duckdb')) as db:
        for name, frame in [('products',products),('vouchers',vouchers),('content',content),('performance',performance)]:
            db.register('generated_frame',frame)
            db.execute(f'CREATE OR REPLACE TABLE {name} AS SELECT * FROM generated_frame')
            db.unregister('generated_frame')
            print(f'{name}: {len(frame):,} rows')
    (OUT/'answer_key.json').write_text(json.dumps(key,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Created commercepulse.duckdb and answer_key.json')


if __name__ == '__main__':
    main()
