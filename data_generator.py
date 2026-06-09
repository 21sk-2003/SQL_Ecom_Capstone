import sqlite3
import random
import datetime
import os

def generate_data(db_path='ecommerce_analytics.db', seed=42):
    random.seed(seed)
    
    # Remove existing database if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # ---------------------------------------------------------
    # 1. Create Tables
    # ---------------------------------------------------------
    cursor.execute("""
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        customer_name TEXT NOT NULL,
        email TEXT NOT NULL,
        segment TEXT NOT NULL,
        join_date TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        product_name TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL,
        cost REAL NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE promotions (
        promotion_id INTEGER PRIMARY KEY,
        promo_name TEXT NOT NULL,
        discount_percentage REAL NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        promotion_id INTEGER,
        order_date TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id),
        FOREIGN KEY (promotion_id) REFERENCES promotions(promotion_id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE shipments (
        shipment_id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL,
        shipment_date TEXT NOT NULL,
        delivery_date TEXT,
        carrier TEXT NOT NULL,
        shipping_cost REAL NOT NULL,
        shipment_status TEXT NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE reviews (
        review_id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        customer_id INTEGER NOT NULL,
        rating INTEGER NOT NULL,
        review_text TEXT NOT NULL,
        review_date TEXT NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id),
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );
    """)
    
    # ---------------------------------------------------------
    # 2. Generate Products (~800 rows)
    # ---------------------------------------------------------
    categories = ['Electronics', 'Apparel', 'Home & Kitchen', 'Beauty', 'Sports & Outdoors']
    category_products = {
        'Electronics': ['Smartphone', 'Laptop', 'Wireless Earbuds', 'Smart Watch', 'Tablet', 'Bluetooth Speaker', 'Charger', 'HDMI Cable', 'Gaming Console', 'Monitor'],
        'Apparel': ['T-Shirt', 'Jeans', 'Hoodie', 'Jacket', 'Sneakers', 'Socks', 'Cap', 'Sweater', 'Dress', 'Shorts'],
        'Home & Kitchen': ['Blender', 'Coffee Maker', 'Air Fryer', 'Toaster', 'Knife Set', 'Dinnerware Set', 'Vacuum Cleaner', 'Desk Lamp', 'Pillow', 'Bed Sheets'],
        'Beauty': ['Moisturizer', 'Sunscreen', 'Lipstick', 'Foundation', 'Perfume', 'Shampoo', 'Conditioner', 'Face Wash', 'Mascara', 'Eye Cream'],
        'Sports & Outdoors': ['Yoga Mat', 'Dumbbells', 'Water Bottle', 'Backpack', 'Running Shoes', 'Sleeping Bag', 'Camping Tent', 'Bicycle Helmet', 'Tennis Racket', 'Resistance Bands']
    }
    
    product_records = []
    num_products = 800
    for pid in range(1, num_products + 1):
        cat = categories[(pid - 1) % len(categories)]
        base_name = random.choice(category_products[cat])
        product_name = f"{base_name} Model {pid}"
        
        # Price and margin logic
        if cat == 'Electronics':
            price = round(random.uniform(50.0, 1200.0), 2)
            margin = random.uniform(0.6, 0.8)
        elif cat == 'Apparel':
            price = round(random.uniform(15.0, 150.0), 2)
            margin = random.uniform(0.4, 0.6)
        elif cat == 'Home & Kitchen':
            price = round(random.uniform(20.0, 400.0), 2)
            margin = random.uniform(0.5, 0.7)
        elif cat == 'Beauty':
            price = round(random.uniform(10.0, 120.0), 2)
            margin = random.uniform(0.3, 0.5)
        else: # Sports & Outdoors
            price = round(random.uniform(12.0, 350.0), 2)
            margin = random.uniform(0.5, 0.7)
            
        cost = round(price * margin, 2)
        product_records.append((pid, product_name, cat, price, cost))
        
    cursor.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?);", product_records)
    
    # ---------------------------------------------------------
    # 3. Generate Promotions (~120 rows)
    # ---------------------------------------------------------
    promo_records = []
    num_promotions = 120
    promo_discounts = [10.0, 15.0, 20.0, 25.0, 30.0]
    
    # Add a default 'No Promo' record at ID 0 to simplify SQL JOINs
    promo_records.append((0, 'NO_PROMOTION', 0.0, '2024-01-01', '2025-12-31'))
    
    for pr_id in range(1, num_promotions + 1):
        discount = random.choice(promo_discounts)
        promo_name = f"PROMO_{int(discount)}OFF_V{pr_id}"
        
        # Start and end date within 2024-2025
        start_days = random.randint(0, 650)
        duration = random.randint(5, 30)
        start_date = datetime.date(2024, 1, 1) + datetime.timedelta(days=start_days)
        end_date = start_date + datetime.timedelta(days=duration)
        
        promo_records.append((pr_id, promo_name, discount, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
        
    cursor.executemany("INSERT INTO promotions VALUES (?, ?, ?, ?, ?);", promo_records)
    
    # ---------------------------------------------------------
    # 4. Generate Customers (~5,000 rows)
    # ---------------------------------------------------------
    first_names = ['John', 'Jane', 'Michael', 'Emily', 'David', 'Sarah', 'James', 'Jessica', 'Robert', 'Karen',
                   'William', 'Donna', 'Joseph', 'Ashley', 'Charles', 'Amanda', 'Thomas', 'Melissa', 'Daniel', 'Stephanie',
                   'Matthew', 'Nicole', 'Christopher', 'Elizabeth', 'Andrew', 'Heather', 'Richard', 'Megan', 'Joshua', 'Katherine']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                  'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
                  'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson']
    cities_states = [
        ('New York', 'NY'), ('Los Angeles', 'CA'), ('Chicago', 'IL'), ('Houston', 'TX'), ('Phoenix', 'AZ'),
        ('Philadelphia', 'PA'), ('San Antonio', 'TX'), ('San Diego', 'CA'), ('Dallas', 'TX'), ('San Jose', 'CA'),
        ('Austin', 'TX'), ('Jacksonville', 'FL'), ('Fort Worth', 'TX'), ('Columbus', 'OH'), ('Charlotte', 'NC'),
        ('San Francisco', 'CA'), ('Indianapolis', 'IN'), ('Seattle', 'WA'), ('Denver', 'CO'), ('Washington', 'DC'),
        ('Boston', 'MA'), ('El Paso', 'TX'), ('Nashville', 'TN'), ('Detroit', 'MI'), ('Oklahoma City', 'OK'),
        ('Portland', 'OR'), ('Las Vegas', 'NV'), ('Memphis', 'TN'), ('Louisville', 'KY'), ('Baltimore', 'MD')
    ]
    
    customer_records = []
    num_customers = 5000
    
    # Exactly 800 Champions, 600 At-Risk, 3600 Others (Loyal, Promising, New, Hibernating)
    segments = ['Champion'] * 800 + ['At-Risk'] * 600 + ['Loyal'] * 1200 + ['Promising'] * 900 + ['New'] * 1000 + ['Hibernating'] * 500
    # Shuffle the segment assignments so they are distributed randomly across customer IDs
    random.shuffle(segments)
    
    for cid in range(1, num_customers + 1):
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        customer_name = f"{fn} {ln}"
        email = f"{fn.lower()}.{ln.lower()}{cid}@example.com"
        segment = segments[cid - 1]
        
        # join date in 2023 or 2024
        join_days = random.randint(0, 600)
        join_date = datetime.date(2023, 1, 1) + datetime.timedelta(days=join_days)
        
        city, state = random.choice(cities_states)
        customer_records.append((cid, customer_name, email, segment, join_date.strftime('%Y-%m-%d'), city, state))
        
    cursor.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?);", customer_records)
    
    # Create segment mapping dictionary for easy lookups
    customer_segments = {c[0]: c[3] for c in customer_records}
    
    # ---------------------------------------------------------
    # 5. Generate Orders & Calibrate (~28,000 rows)
    # ---------------------------------------------------------
    num_orders = 28000
    
    # We will distribute orders among customers:
    # Champions: 800 customers -> 10,000 orders (average 12.5 orders)
    # At-Risk: 600 customers -> 4,000 orders (average 6.67 orders)
    # Others: 3,600 customers -> 14,000 orders (average 3.88 orders)
    
    champions_cids = [c[0] for c in customer_records if c[3] == 'Champion']
    atrisk_cids = [c[0] for c in customer_records if c[3] == 'At-Risk']
    others_cids = [c[0] for c in customer_records if c[3] not in ('Champion', 'At-Risk')]
    
    # Allocate orders to each customer
    customer_order_counts = {}
    
    # Champions order allocation (exactly 10,000 total)
    champ_orders = [8] * len(champions_cids)
    remaining = 10000 - sum(champ_orders) # 10000 - 6400 = 3600
    for i in range(remaining):
        champ_orders[i % len(champ_orders)] += 1
    for cid, count in zip(champions_cids, champ_orders):
        customer_order_counts[cid] = count
        
    # At-Risk order allocation (exactly 4,000 total)
    atrisk_orders = [4] * len(atrisk_cids)
    remaining = 4000 - sum(atrisk_orders) # 4000 - 2400 = 1600
    for i in range(remaining):
        atrisk_orders[i % len(atrisk_orders)] += 1
    for cid, count in zip(atrisk_cids, atrisk_orders):
        customer_order_counts[cid] = count
        
    # Others order allocation (exactly 14,000 total)
    others_orders = [2] * len(others_cids) # 3600 * 2 = 7200
    remaining = 14000 - sum(others_orders) # 14000 - 7200 = 6800
    for i in range(remaining):
        others_orders[i % len(others_orders)] += 1
    for cid, count in zip(others_cids, others_orders):
        customer_order_counts[cid] = count
        
    # Total order count check
    assert sum(customer_order_counts.values()) == num_orders, f"Order sum mismatch: {sum(customer_order_counts.values())}"
    
    # Calculate Gaps to satisfy "Average Repurchase Cycle = 47 Days"
    # Total Gaps = Total Orders - Total Customers = 28000 - 5000 = 23000
    num_gaps = num_orders - num_customers # 23000
    target_avg_gap = 47.0
    target_sum_gaps = int(num_gaps * target_avg_gap) # 1081000
    
    # Generate 23000 gaps with average close to 47
    gaps = []
    for _ in range(num_gaps):
        gap = int(random.normalvariate(47, 12))
        gap = max(10, min(120, gap)) # clip to realistic bounds
        gaps.append(gap)
        
    # Calibrate gap sum to exactly 1081000
    gap_sum = sum(gaps)
    scale_factor = target_sum_gaps / gap_sum
    gaps = [int(g * scale_factor) for g in gaps]
    
    # Fix rounding difference
    diff = target_sum_gaps - sum(gaps)
    # Distribute the difference
    for idx in range(abs(diff)):
        gaps[idx % len(gaps)] += 1 if diff > 0 else -1
        
    assert sum(gaps) == target_sum_gaps, f"Gaps calibration failed: {sum(gaps)} vs {target_sum_gaps}"
    
    # Shuffle gaps so they are randomly assigned
    random.shuffle(gaps)
    gap_idx = 0
    
    # Generate order records (temporary structure, dates are generated first)
    order_temp_records = []
    
    # We will generate dates within 2024-01-01 (Day 0) and 2025-12-31 (Day 730)
    # To do this safely for each customer:
    # 1. We look at their order count C.
    # 2. If C = 1: their order is on a random date. We assign a probability: 45% in 2024, 55% in 2025.
    # 3. If C > 1: we pull C-1 gaps. Sum of gaps = S.
    #    We choose a start date D0 between Day 0 and Day 730 - S.
    #    The order dates are D0, D0+g1, D0+g1+g2, etc.
    #    (If S > 680, we scale down the gaps for this customer to make S <= 680, and adjust the global gaps list accordingly. But with mean 47, max order count 16, max S is around 15 * 47 = 705. We cap S at 680).
    
    order_id_counter = 1
    
    for cid, C in customer_order_counts.items():
        if C == 1:
            if random.random() < 0.45:
                day = random.randint(0, 365) # 2024
            else:
                day = random.randint(366, 730) # 2025
            order_days = [day]
        else:
            cust_gaps = []
            for _ in range(C - 1):
                cust_gaps.append(gaps[gap_idx])
                gap_idx += 1
                
            S = sum(cust_gaps)
            # If sum of gaps is too large for the 2-year window, scale them down
            if S > 680:
                scale = 680 / S
                cust_gaps = [int(g * scale) for g in cust_gaps]
                # Fix rounding
                cust_gaps = [max(1, g) for g in cust_gaps]
                S = sum(cust_gaps)
                
            # Choose starting day D0
            max_start = 730 - S
            D0 = random.randint(0, max_start)
            
            order_days = [D0]
            current_day = D0
            for g in cust_gaps:
                current_day += g
                order_days.append(current_day)
                
        # Generate order templates
        for idx, day in enumerate(order_days):
            order_date = datetime.date(2024, 1, 1) + datetime.timedelta(days=day)
            order_temp_records.append({
                'order_id': order_id_counter,
                'customer_id': cid,
                'segment': customer_segments[cid],
                'order_date': order_date,
                'year': order_date.year,
                'product_id': random.randint(1, num_products),
                'promotion_id': random.randint(0, num_promotions) if random.random() < 0.25 else 0,
                'quantity': random.choice([1, 1, 1, 2, 2, 3]),
                'status': random.choice(['Completed', 'Completed', 'Completed', 'Shipped', 'Shipped', 'Processing', 'Cancelled'])
            })
            order_id_counter += 1
            
    # Quick assert on order count
    assert len(order_temp_records) == num_orders
    
    # ---------------------------------------------------------
    # 6. Calibrate Order Amounts to hit targets exactly
    # ---------------------------------------------------------
    # Target values:
    # 2024 Total = $2,000,000
    # 2025 Total = $2,368,000 (YoY Growth = 18.4%)
    # Champion Share = 62.0% of Total ($4,368,000 * 0.62 = $2,708,160)
    # At-Risk 2025 = $420,000
    #
    # Let's group and allocate targets:
    # Group 1 (2024 Champion): $1,240,000
    # Group 2 (2025 Champion): $1,468,160
    # Group 3 (2024 At-Risk): $180,000
    # Group 4 (2025 At-Risk): $420,000
    # Group 5 (2024 Others): $580,000
    # Group 6 (2025 Others): $479,840
    
    # Check sums:
    # 2024 total = 1,240,000 + 180,000 + 580,000 = 2,000,000. Correct!
    # 2025 total = 1,468,160 + 420,000 + 479,840 = 2,368,000. Correct!
    # Champion total = 1,240,000 + 1,468,160 = 2,708,160 (62% of 4,368,000). Correct!
    # At-Risk 2025 = 420,000. Correct!
    
    targets = {
        (2024, 'Champion'): 1240000.0,
        (2025, 'Champion'): 1468160.0,
        (2024, 'At-Risk'): 180000.0,
        (2025, 'At-Risk'): 420000.0,
        (2024, 'Others'): 580000.0,
        (2025, 'Others'): 479840.0
    }
    
    # We will classify each order into one of the 6 target categories:
    # If customer is not Champion or At-Risk, they are in 'Others' category
    def get_target_key(order):
        seg = order['segment']
        if seg not in ('Champion', 'At-Risk'):
            seg = 'Others'
        return (order['year'], seg)
        
    # Group orders by their target key
    grouped_orders = {key: [] for key in targets}
    for o in order_temp_records:
        key = get_target_key(o)
        grouped_orders[key].append(o)
        
    # Get product price mappings for base calculation
    cursor.execute("SELECT product_id, price FROM products;")
    product_prices = {row[0]: row[1] for row in cursor.fetchall()}
    cursor.execute("SELECT promotion_id, discount_percentage FROM promotions;")
    promo_discounts = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Calculate base amounts and scale
    final_order_records = []
    for key, orders_in_group in grouped_orders.items():
        target_sum = targets[key]
        
        # Calculate base total amount for the group
        base_amounts = []
        for o in orders_in_group:
            p_price = product_prices[o['product_id']]
            qty = o['quantity']
            p_disc = promo_discounts[o['promotion_id']]
            base_amt = p_price * qty * (1.0 - p_disc/100.0)
            base_amounts.append(base_amt)
            
        sum_base = sum(base_amounts)
        scale = target_sum / sum_base
        
        # Scale each order amount and round to 2 decimals
        scaled_amounts = [round(b * scale, 2) for b in base_amounts]
        
        # Fix rounding error
        diff = target_sum - sum(scaled_amounts)
        if len(scaled_amounts) > 0:
            scaled_amounts[-1] = round(scaled_amounts[-1] + diff, 2)
            
        # Verify sum
        assert abs(sum(scaled_amounts) - target_sum) < 0.01, f"Calibration failed for {key}: sum={sum(scaled_amounts)} vs target={target_sum}"
        
        # Update templates
        for o, amt in zip(orders_in_group, scaled_amounts):
            o['total_amount'] = amt
            final_order_records.append((
                o['order_id'],
                o['customer_id'],
                o['product_id'],
                o['promotion_id'],
                o['order_date'].strftime('%Y-%m-%d'),
                o['quantity'],
                o['total_amount'],
                o['status']
            ))
            
    # Insert orders into table
    # Sort by order_id first
    final_order_records.sort(key=lambda x: x[0])
    cursor.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?);", final_order_records)
    
    # ---------------------------------------------------------
    # 7. Generate Shipments (~26,000 rows)
    # ---------------------------------------------------------
    # We want exactly 26,000 shipments for the 28,000 orders.
    # Exclude orders that are 'Cancelled' or 'Processing' from shipments.
    # Let's count non-cancelled, non-processing orders.
    # Actually, we can just pick a subset of 26,000 orders to have shipments.
    # Let's sort orders by order_id and filter:
    # Completed/Shipped orders are prime candidates.
    shippable_orders = [o for o in order_temp_records if o['status'] in ('Completed', 'Shipped')]
    # If we don't have enough, we include others.
    if len(shippable_orders) < 26000:
        shippable_orders = order_temp_records[:26000]
    else:
        # Take exactly 26000
        shippable_orders = random.sample(shippable_orders, 26000)
        
    shipment_records = []
    carriers = ['FedEx', 'UPS', 'USPS', 'DHL']
    
    for sh_id, o in enumerate(shippable_orders, 1):
        order_date = o['order_date']
        
        # shipment date: 1 to 3 days after order date
        ship_days = random.randint(1, 3)
        shipment_date = order_date + datetime.timedelta(days=ship_days)
        
        # delivery date: 2 to 7 days after shipment date (nullable for some pending ones)
        if o['status'] == 'Shipped' and random.random() < 0.15:
            delivery_date_str = None
            shipment_status = 'In Transit'
        else:
            delivery_days = random.randint(2, 7)
            delivery_date = shipment_date + datetime.timedelta(days=delivery_days)
            delivery_date_str = delivery_date.strftime('%Y-%m-%d')
            shipment_status = 'Delivered'
            
        carrier = random.choice(carriers)
        shipping_cost = round(random.uniform(5.0, 35.0), 2)
        
        shipment_records.append((
            sh_id,
            o['order_id'],
            shipment_date.strftime('%Y-%m-%d'),
            delivery_date_str,
            carrier,
            shipping_cost,
            shipment_status
        ))
        
    cursor.executemany("INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?);", shipment_records)
    
    # ---------------------------------------------------------
    # 8. Generate Reviews (~18,000 rows)
    # ---------------------------------------------------------
    # Exactly 18,000 reviews. Let's select 18,000 random orders from our 28,000.
    reviewed_orders = random.sample(order_temp_records, 18000)
    
    review_records = []
    review_texts_by_rating = {
        5: ['Excellent product! Exceeded my expectations.', 'Very high quality. Highly recommend!', 'Absolutely love this product. Perfect buy.', 'Super fast shipping, works perfectly.', 'Brilliant service and amazing quality.'],
        4: ['Good value for money. Pleased with the purchase.', 'Decent quality product, works as advertised.', 'Satisfied with the product, minor issues but overall good.', 'Pretty good, arrived on time.', 'Would buy again, good customer support.'],
        3: ['Average product. Nothing special.', 'It is okay, but has some flaws.', 'Decent but overpriced for what it is.', 'Shipping was slow, product is average.', 'It works but quality could be better.'],
        2: ['Not satisfied. The quality is quite poor.', 'Disappointed with this purchase.', 'Had issues within the first week of use.', 'Would not recommend. Poor design.', 'Product feels cheap and flimsy.'],
        1: ['Terrible product! Broke immediately.', 'Worst purchase ever. Waste of money.', 'Did not work at all, returning for refund.', 'Horrible quality and slow customer support.', 'Do not buy! Waste of time and money.']
    }
    
    for rev_id, o in enumerate(reviewed_orders, 1):
        # Determine rating based on customer segment or random
        # Champions give higher ratings
        if o['segment'] == 'Champion':
            rating = random.choices([5, 4, 3], weights=[0.70, 0.25, 0.05])[0]
        elif o['segment'] == 'At-Risk':
            rating = random.choices([3, 2, 1], weights=[0.20, 0.40, 0.40])[0]
        else:
            rating = random.choices([5, 4, 3, 2, 1], weights=[0.40, 0.35, 0.15, 0.06, 0.04])[0]
            
        review_text = random.choice(review_texts_by_rating[rating])
        
        # review date: 5 to 20 days after order date
        rev_days = random.randint(5, 20)
        review_date = o['order_date'] + datetime.timedelta(days=rev_days)
        
        review_records.append((
            rev_id,
            o['order_id'],
            o['product_id'],
            o['customer_id'],
            rating,
            review_text,
            review_date.strftime('%Y-%m-%d')
        ))
        
    cursor.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, ?);", review_records)
    
    conn.commit()
    conn.close()
    print("Database generated successfully!")

if __name__ == '__main__':
    generate_data()
