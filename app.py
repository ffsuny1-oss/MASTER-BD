import os, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'dev-only-change-this-secret-before-deploying'
db_url = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(BASE_DIR, 'master_bd.db'))
if db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
db = SQLAlchemy(app)
csrf = CSRFProtect(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='customer', nullable=False)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, default='')
    price = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=0, nullable=False)
    image = db.Column(db.String(255), default='')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    delivery_charge = db.Column(db.Integer, default=0)
    status = db.Column(db.String(30), default='Pending')
    payment_method = db.Column(db.String(40), default='Cash on Delivery')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, nullable=True)
    product_name = db.Column(db.String(160), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Integer, nullable=False)

def current_user():
    uid = session.get('user_id')
    return db.session.get(User, uid) if uid else None

@app.context_processor
def inject_globals():
    return {'current_user': current_user(), 'cart_count': sum(session.get('cart', {}).values())}

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash('এই কাজের জন্য আগে লগইন করুন।', 'warning')
            return redirect(url_for('login', next=request.path))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user or user.role != 'admin':
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    query = Product.query.filter_by(active=True)
    if q:
        query = query.filter(Product.name.ilike(f'%{q}%'))
    if category:
        query = query.filter_by(category=category)
    products = query.order_by(Product.created_at.desc()).all()
    categories = [x[0] for x in db.session.query(Product.category).filter_by(active=True).distinct().all()]
    return render_template('index.html', products=products, categories=categories, q=q, selected_category=category)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not name or not email or len(password) < 8:
            flash('নাম, সঠিক ইমেইল এবং কমপক্ষে ৮ অক্ষরের পাসওয়ার্ড দিন।', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('এই ইমেইল দিয়ে অ্যাকাউন্ট আছে।', 'warning')
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user); db.session.commit()
            session.clear(); session['user_id'] = user.id
            flash('অ্যাকাউন্ট তৈরি হয়েছে।', 'success')
            return redirect(url_for('index'))
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear(); session['user_id'] = user.id
            flash('লগইন সফল হয়েছে।', 'success')
            target = request.args.get('next')
            return redirect(target if target and target.startswith('/') else url_for('index'))
        flash('ইমেইল অথবা পাসওয়ার্ড সঠিক নয়।', 'danger')
    return render_template('auth.html', mode='login')

@app.post('/logout')
@login_required
def logout():
    session.clear(); flash('লগআউট হয়েছে।', 'success'); return redirect(url_for('index'))

@app.post('/cart/add/<int:product_id>')
def cart_add(product_id):
    p = Product.query.filter_by(id=product_id, active=True).first_or_404()
    cart = session.get('cart', {})
    key = str(product_id)
    if int(cart.get(key, 0)) < p.stock:
        cart[key] = int(cart.get(key, 0)) + 1
        session['cart'] = cart
        flash('কার্টে যোগ হয়েছে।', 'success')
    else:
        flash('স্টকে পর্যাপ্ত পণ্য নেই।', 'warning')
    return redirect(request.referrer or url_for('index'))

@app.route('/cart')
def cart_view():
    cart = session.get('cart', {})
    items = []
    subtotal = 0
    for pid, qty in cart.items():
        p = db.session.get(Product, int(pid))
        if p and p.active and int(qty) > 0:
            items.append({'product': p, 'qty': int(qty), 'line': p.price * int(qty)})
            subtotal += p.price * int(qty)
    return render_template('cart.html', items=items, subtotal=subtotal)

@app.post('/cart/update')
def cart_update():
    cart = session.get('cart', {})
    for pid in list(cart):
        try:
            qty = max(0, int(request.form.get(f'qty_{pid}', 0)))
        except ValueError:
            qty = 0
        p = db.session.get(Product, int(pid))
        if not p or qty == 0:
            cart.pop(pid, None)
        else:
            cart[pid] = min(qty, p.stock)
    session['cart'] = cart
    return redirect(url_for('cart_view'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart = session.get('cart', {})
    items = []
    subtotal = 0
    for pid, qty in cart.items():
        p = db.session.get(Product, int(pid))
        if p and p.active and int(qty) > 0:
            items.append((p, int(qty))); subtotal += p.price * int(qty)
    if not items:
        flash('তোমার কার্ট খালি।', 'warning'); return redirect(url_for('cart_view'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        if not name or not phone or not address:
            flash('নাম, ফোন ও ঠিকানা পূরণ করো।', 'danger')
        elif any(p.stock < qty for p, qty in items):
            flash('কোনো পণ্যের স্টক পরিবর্তিত হয়েছে। কার্ট আবার দেখো।', 'warning')
            return redirect(url_for('cart_view'))
        else:
            order = Order(customer_id=current_user().id, customer_name=name, phone=phone, address=address, total=subtotal, delivery_charge=0)
            db.session.add(order); db.session.flush()
            for p, qty in items:
                db.session.add(OrderItem(order_id=order.id, product_id=p.id, product_name=p.name, quantity=qty, unit_price=p.price))
                p.stock -= qty
            db.session.commit(); session['cart'] = {}
            flash(f'অর্ডার #{order.id} গ্রহণ করা হয়েছে।', 'success')
            return redirect(url_for('my_orders'))
    return render_template('checkout.html', items=items, subtotal=subtotal)

@app.route('/my-orders')
@login_required
def my_orders():
    orders = Order.query.filter_by(customer_id=current_user().id).order_by(Order.created_at.desc()).all()
    return render_template('my_orders.html', orders=orders)

@app.route('/admin')
@admin_required
def admin_dashboard():
    return render_template('admin/dashboard.html', product_count=Product.query.count(), order_count=Order.query.count(), pending_count=Order.query.filter_by(status='Pending').count(), recent=Order.query.order_by(Order.created_at.desc()).limit(8).all())

@app.route('/admin/products', methods=['GET', 'POST'])
@admin_required
def admin_products():
    if request.method == 'POST':
        name = request.form.get('name', '').strip(); category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        try: price = int(request.form.get('price', 0)); stock = int(request.form.get('stock', 0))
        except ValueError: price, stock = 0, -1
        image_name = ''
        upload = request.files.get('image')
        if upload and upload.filename:
            if not allowed_file(upload.filename):
                flash('ছবির ফাইল PNG, JPG, JPEG অথবা WEBP হতে হবে।', 'danger'); return redirect(url_for('admin_products'))
            image_name = secrets.token_hex(12) + '_' + secure_filename(upload.filename)
            upload.save(os.path.join(app.config['UPLOAD_FOLDER'], image_name))
        if not name or not category or price <= 0 or stock < 0:
            flash('পণ্যের নাম, ক্যাটাগরি, সঠিক দাম ও স্টক দিন।', 'danger')
        else:
            db.session.add(Product(name=name, category=category, description=description, price=price, stock=stock, image=image_name)); db.session.commit()
            flash('পণ্য যোগ হয়েছে।', 'success')
        return redirect(url_for('admin_products'))
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products.html', products=products)

@app.post('/admin/products/<int:product_id>/delete')
@admin_required
def admin_delete_product(product_id):
    p = Product.query.get_or_404(product_id); p.active = False; db.session.commit()
    flash('পণ্যটি স্টোর থেকে সরানো হয়েছে।', 'success'); return redirect(url_for('admin_products'))

@app.route('/admin/orders')
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)

@app.post('/admin/orders/<int:order_id>/status')
@admin_required
def admin_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    status = request.form.get('status', '')
    if status in {'Pending', 'Confirmed', 'Processing', 'Shipped', 'Delivered', 'Cancelled'}:
        order.status = status; db.session.commit(); flash('অর্ডারের অবস্থা আপডেট হয়েছে।', 'success')
    return redirect(url_for('admin_orders'))

@app.errorhandler(403)
def forbidden(_):
    return render_template('message.html', heading='প্রবেশ নিষিদ্ধ', message='এই পেজটি শুধু অনুমোদিত অ্যাডমিন ব্যবহার করতে পারবেন।'), 403

with app.app_context():
    db.create_all()
    # Create the first admin only from private environment variables; never use a hard-coded password.
    admin_email = os.environ.get('ADMIN_EMAIL', '').strip().lower()
    admin_password = os.environ.get('ADMIN_PASSWORD', '')
    if admin_email and admin_password and not User.query.filter_by(email=admin_email).first():
        db.session.add(User(name='MASTER BD Admin', email=admin_email, password_hash=generate_password_hash(admin_password), role='admin'))
        db.session.commit()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
