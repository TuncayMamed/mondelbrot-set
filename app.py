from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database initialization
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'customer',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            category TEXT,
            image_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # Insert sample admin user
    try:
        cursor.execute("INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                      ("admin", "admin@example.com", generate_password_hash("admin123"), "admin"))
    except sqlite3.IntegrityError:
        pass  # Admin user already exists
    
    # Insert sample products
    sample_products = [
        ("Laptop", "High performance laptop for work and gaming", 999.99, 10, "Electronics", "laptop.jpg"),
        ("Smartphone", "Latest model smartphone with advanced features", 699.99, 25, "Electronics", "phone.jpg"),
        ("Coffee Mug", "Ceramic coffee mug perfect for daily use", 12.99, 100, "Home", "mug.jpg"),
        ("Book", "Bestseller novel with great story", 19.99, 50, "Books", "book.jpg"),
        ("Headphones", "Wireless noise cancelling headphones", 199.99, 30, "Electronics", "headphones.jpg"),
        ("T-Shirt", "Comfortable cotton t-shirt", 24.99, 75, "Clothing", "tshirt.jpg")
    ]
    
    for product in sample_products:
        try:
            cursor.execute("INSERT INTO products (name, description, price, stock, category, image_url) VALUES (?, ?, ?, ?, ?, ?)",
                          product)
        except sqlite3.IntegrityError:
            pass  # Product already exists
    
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products ORDER BY created_at DESC LIMIT 8').fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        
        # Check if user already exists
        existing_user = conn.execute('SELECT * FROM users WHERE username = ? OR email = ?', 
                                   (username, email)).fetchone()
        
        if existing_user:
            flash('Username or email already exists', 'error')
            conn.close()
            return render_template('register.html')
        
        # Create new user
        password_hash = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                    (username, email, password_hash))
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/products')
def products():
    page = request.args.get('page', 1, type=int)
    per_page = 12
    offset = (page - 1) * per_page
    
    conn = get_db_connection()
    
    # Get filter and search parameters
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    
    # Build query dynamically
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    
    if category:
        query += " AND category = ?"
        params.append(category)
    
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f'%{search}%', f'%{search}%'])
    
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([per_page, offset])
    
    products = conn.execute(query, params).fetchall()
    
    # Get total count for pagination
    count_query = "SELECT COUNT(*) FROM products WHERE 1=1"
    count_params = []
    
    if category:
        count_query += " AND category = ?"
        count_params.append(category)
    
    if search:
        count_query += " AND (name LIKE ? OR description LIKE ?)"
        count_params.extend([f'%{search}%', f'%{search}%'])
    
    total_count = conn.execute(count_query, count_params).fetchone()[0]
    
    # Get distinct categories
    categories = conn.execute('SELECT DISTINCT category FROM products').fetchall()
    
    conn.close()
    
    total_pages = (total_count + per_page - 1) // per_page
    
    return render_template('products.html', 
                         products=products, 
                         categories=categories,
                         current_category=category,
                         search=search,
                         current_page=page,
                         total_pages=total_pages)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if not product:
        return redirect(url_for('products'))
    
    return render_template('product_detail.html', product=product)

@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    total_price = 0
    total_items = 0
    
    if cart_items:
        conn = get_db_connection()
        for item in cart_items:
            product = conn.execute('SELECT * FROM products WHERE id = ?', (item['product_id'],)).fetchone()
            if product:
                item['product'] = dict(product)
                item['subtotal'] = item['quantity'] * product['price']
                total_price += item['subtotal']
                total_items += item['quantity']
        conn.close()
    
    return render_template('cart.html', cart_items=cart_items, total_price=total_price, total_items=total_items)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    quantity = int(request.form.get('quantity', 1))
    
    # Check if product exists
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if not product or product['stock'] < quantity:
        flash('Product not available or insufficient stock', 'error')
        return redirect(url_for('product_detail', product_id=product_id))
    
    # Add to cart
    cart = session.get('cart', [])
    
    # Check if product is already in cart
    found = False
    for item in cart:
        if item['product_id'] == product_id:
            item['quantity'] += quantity
            found = True
            break
    
    if not found:
        cart.append({
            'product_id': product_id,
            'quantity': quantity
        })
    
    session['cart'] = cart
    flash(f'{quantity} {product["name"]} added to cart!', 'success')
    
    return redirect(url_for('cart'))

@app.route('/remove_from_cart/<int:item_index>')
def remove_from_cart(item_index):
    cart = session.get('cart', [])
    if 0 <= item_index < len(cart):
        del cart[item_index]
        session['cart'] = cart
        flash('Item removed from cart', 'success')
    return redirect(url_for('cart'))

@app.route('/update_cart/<int:item_index>', methods=['POST'])
def update_cart(item_index):
    quantity = int(request.form.get('quantity', 1))
    
    cart = session.get('cart', [])
    if 0 <= item_index < len(cart):
        if quantity <= 0:
            del cart[item_index]
        else:
            cart[item_index]['quantity'] = quantity
        
        session['cart'] = cart
        flash('Cart updated', 'success')
    
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        flash('Please log in to checkout', 'error')
        return redirect(url_for('login'))
    
    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Your cart is empty', 'error')
        return redirect(url_for('cart'))
    
    conn = get_db_connection()
    
    # Validate stock and calculate total
    total_amount = 0
    valid_items = []
    
    for item in cart_items:
        product = conn.execute('SELECT * FROM products WHERE id = ?', (item['product_id'],)).fetchone()
        if product and product['stock'] >= item['quantity']:
            item['product'] = dict(product)
            item['subtotal'] = item['quantity'] * product['price']
            total_amount += item['subtotal']
            valid_items.append(item)
        else:
            flash(f'Insufficient stock for {product["name"]}' if product else 'Product not found', 'error')
    
    if not valid_items:
        conn.close()
        return redirect(url_for('cart'))
    
    if request.method == 'POST':
        # Process order
        try:
            # Start transaction
            conn.execute('BEGIN TRANSACTION')
            
            # Create order
            conn.execute('INSERT INTO orders (user_id, total_amount) VALUES (?, ?)',
                        (session['user_id'], total_amount))
            order_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            
            # Create order items and update stock
            for item in valid_items:
                conn.execute('INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)',
                            (order_id, item['product_id'], item['quantity'], item['product']['price']))
                
                conn.execute('UPDATE products SET stock = stock - ? WHERE id = ?',
                            (item['quantity'], item['product_id']))
            
            # Commit transaction
            conn.commit()
            
            # Clear cart
            session.pop('cart', None)
            
            flash(f'Order #{order_id} placed successfully! Total: ${total_amount:.2f}', 'success')
            return redirect(url_for('order_success', order_id=order_id))
            
        except Exception as e:
            conn.rollback()
            flash(f'Error processing order: {str(e)}', 'error')
    
    conn.close()
    return render_template('checkout.html', cart_items=valid_items, total_amount=total_amount)

@app.route('/order_success/<int:order_id>')
def order_success(order_id):
    conn = get_db_connection()
    order = conn.execute('''SELECT o.*, u.username FROM orders o 
                           JOIN users u ON o.user_id = u.id 
                           WHERE o.id = ?''', (order_id,)).fetchone()
    
    if not order or order['user_id'] != session.get('user_id'):
        conn.close()
        return redirect(url_for('index'))
    
    order_items = conn.execute('''SELECT oi.*, p.name, p.image_url FROM order_items oi 
                                 JOIN products p ON oi.product_id = p.id 
                                 WHERE oi.order_id = ?''', (order_id,)).fetchall()
    conn.close()
    
    return render_template('order_success.html', order=dict(order), order_items=order_items)

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Please log in to view your profile', 'error')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    # Get user orders
    orders = conn.execute('''SELECT o.*, COUNT(oi.id) as item_count FROM orders o
                            LEFT JOIN order_items oi ON o.id = oi.order_id
                            WHERE o.user_id = ?
                            GROUP BY o.id
                            ORDER BY o.created_at DESC''', (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template('profile.html', user=user, orders=orders)

@app.route('/admin')
def admin():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    
    # Get statistics
    stats = {}
    stats['total_users'] = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    stats['total_products'] = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    stats['total_orders'] = conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    stats['total_revenue'] = conn.execute('SELECT COALESCE(SUM(total_amount), 0) FROM orders').fetchone()[0]
    
    # Get recent orders
    recent_orders = conn.execute('''SELECT o.*, u.username FROM orders o
                                   JOIN users u ON o.user_id = u.id
                                   ORDER BY o.created_at DESC LIMIT 10''').fetchall()
    
    conn.close()
    
    return render_template('admin/dashboard.html', stats=stats, recent_orders=recent_orders)

@app.route('/admin/products')
def admin_products():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products ORDER BY created_at DESC').fetchall()
    conn.close()
    
    return render_template('admin/products.html', products=products)

@app.route('/admin/add_product', methods=['GET', 'POST'])
def admin_add_product():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        stock = int(request.form['stock'])
        category = request.form['category']
        image_url = request.form.get('image_url', 'default.jpg')
        
        conn = get_db_connection()
        conn.execute('''INSERT INTO products (name, description, price, stock, category, image_url) 
                       VALUES (?, ?, ?, ?, ?, ?)''',
                    (name, description, price, stock, category, image_url))
        conn.commit()
        conn.close()
        
        flash('Product added successfully', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin/add_product.html')

@app.route('/admin/edit_product/<int:product_id>', methods=['GET', 'POST'])
def admin_edit_product(product_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        stock = int(request.form['stock'])
        category = request.form['category']
        image_url = request.form.get('image_url', 'default.jpg')
        
        conn.execute('''UPDATE products SET name=?, description=?, price=?, stock=?, category=?, image_url=?
                       WHERE id=?''', (name, description, price, stock, category, image_url, product_id))
        conn.commit()
        conn.close()
        
        flash('Product updated successfully', 'success')
        return redirect(url_for('admin_products'))
    
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('admin_products'))
    
    return render_template('admin/edit_product.html', product=product)

@app.route('/admin/delete_product/<int:product_id>')
def admin_delete_product(product_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    
    flash('Product deleted successfully', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/orders')
def admin_orders():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    orders = conn.execute('''SELECT o.*, u.username FROM orders o
                            JOIN users u ON o.user_id = u.id
                            ORDER BY o.created_at DESC''').fetchall()
    conn.close()
    
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
def admin_update_order_status(order_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    new_status = request.form['status']
    
    conn = get_db_connection()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    conn.commit()
    conn.close()
    
    flash('Order status updated successfully', 'success')
    return redirect(url_for('admin_orders'))

@app.route('/api/cart_count')
def api_cart_count():
    cart = session.get('cart', [])
    count = sum(item['quantity'] for item in cart)
    return jsonify({'count': count})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)