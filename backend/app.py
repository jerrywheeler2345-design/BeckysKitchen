import os
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_migrate import Migrate
from werkzeug.security import check_password_hash, generate_password_hash
from models import User, Meal, Order, Review, db
from config import config_by_name
from decorators import role_required
from enums import UserRole, OrderStatus

migrate = Migrate()


def create_app(config_name='dev'):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    return app

def allowed_file(filename):
        allowed = app.config['ALLOWED_EXTENSIONS']
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed

app = create_app(os.environ.get('.env', 'dev'))


@app.route('/')
def index():
    if 'user_id' in session:

        if session.get('role') == 'admin':
            return redirect(url_for('menu'))

        elif session.get('role') == 'customer':
            return redirect(url_for('catalog'))

    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        if session.get('role') == 'admin':
            return redirect(url_for('menu'))
        return redirect(url_for('catalog'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):

            session['user_id'] = user.id
            session['username'] = user.username

            # Convert Enum role to a normal string
            role = user.role.value.lower()
            session['role'] = role

            print("Logged in role:", role)

            if role == 'admin':
                return redirect(url_for('menu'))

            elif role == 'customer':
                return redirect(url_for('catalog'))

            else:
                session.clear()
                flash('Invalid user role.', 'error')
                return redirect(url_for('login'))

        flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            password = request.form.get('password', '')
            email = request.form.get('email')
            name = request.form.get('name')

            if User.query.filter_by(username=username).first():
                flash('Username already exists.', 'error')
                return redirect(url_for('register'))

            new_user = User()
            new_user.username = username
            new_user.password_hash = generate_password_hash(password)

            # Public registration always creates a customer account
            new_user.role = UserRole.customer

            new_user.email = email
            new_user.name = name

            # NEW: Every new customer starts with an Active account
            new_user.account_status = 'Active'

            db.session.add(new_user)
            db.session.commit()

            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            print(f"Error during registration: {e}")
            db.session.rollback()
            flash('Cannot register user.', 'error')

    return render_template('/register.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# NEW: Helper function to get the logged-in user
def get_current_user():
    user_id = session.get('user_id')

    if not user_id:
        return None

    return db.session.get(User, user_id)


# NEW: Helper function to check whether a customer can place orders
def customer_account_is_active():
    customer = get_current_user()

    if not customer:
        flash('Please log in to continue.', 'error')
        return False

    if customer.role != UserRole.customer:
        return False

    if customer.account_status != 'Active':
        flash(
            'Your account is not active. Please contact the administrator.',
            'error'
        )
        return False

    return True


@app.route('/catalog')
@role_required('customer', 'admin')
def catalog():

    # Get the logged-in user
    customer = get_current_user()

    if not customer:
        session.clear()
        flash('Please log in again.', 'error')
        return redirect(url_for('login'))

    meals = Meal.query.all()

    # NEW: Get customer's order history
    orders = Order.query.filter_by(
        user_id=customer.id
    ).order_by(Order.created_at.desc()).all()

    return render_template(
        'customer/catalog.html',
        meals=meals,
        customer=customer,
        orders=orders
    )


@app.route('/menu', methods=['GET', 'POST'])
@role_required('admin')
def menu():
    meals = Meal.query.all()
    orders = Order.query.all()

    customers = User.query.filter_by(
        role=UserRole.customer
    ).all()

    revenues = db.session.query(
        db.func.sum(Order.total_price)
    ).scalar() or 0

    order_pending = Order.query.filter_by(
        status=OrderStatus.PENDING
    ).count()

    order_completed = Order.query.filter_by(
        status=OrderStatus.COMPLETED
    ).count()

    if request.method == "POST":
        try:
            name = request.form.get('name')
            price = request.form.get('price')
            category = request.form.get('category')
            description = request.form.get('description', '')
            is_available = "available" in request.form

            file = request.files.get('image', '')

            if Meal.query.filter_by(name=name).first():
                flash('Meal already exists.', 'error')
                return redirect(url_for('menu'))

            img_url = ''
            if file and allowed_file(file.filename):
                filename = file.filename or 'default.png'
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                img_url = f"/static/uploads/{filename}"

            new_meal = Meal()
            new_meal.name = name
            new_meal.price = price
            new_meal.category = category
            new_meal.description = description
            new_meal.available = is_available
            new_meal.image_url = img_url
            db.session.add(new_meal)
            db.session.commit()

            flash('Meal added successfully.', 'success')
            return redirect(url_for('menu'))

        except Exception as e:
            print(f"Error adding meal: {e}")
            db.session.rollback()
            flash('Cannot add new meal.', 'error')

    return render_template(
        'admin/menu.html',
        meals=meals,
        orders=orders,
        customers=customers,
        revenues=revenues,
        order_pending=order_pending,
        order_completed=order_completed
    )


# NEW: ADMIN CUSTOMER ACCOUNT STATUS MANAGEMENT
@app.route(
    '/admin/customer/<int:customer_id>/status',
    methods=['POST']
)
@role_required('admin')
def update_customer_status(customer_id):

    customer = User.query.filter_by(
        id=customer_id,
        role=UserRole.customer
    ).first_or_404()

    new_status = request.form.get('account_status')

    allowed_statuses = ['Active', 'Dormant', 'Blocked']

    if new_status not in allowed_statuses:
        flash('Invalid account status selected.', 'danger')
        return redirect(url_for('menu') + '#users-section')

    try:
        customer.account_status = new_status

        db.session.commit()

        flash(
            f'{customer.name} account status updated to {new_status}.',
            'success'
        )

    except Exception as e:
        db.session.rollback()
        print(f"Error updating customer status: {e}")
        flash('Unable to update customer account status.', 'danger')

    return redirect(url_for('menu') + '#users-section')

@app.route('/update_order_status/<int:order_id>', methods=['POST'])
@role_required('admin')
def update_order_status(order_id):
    if request.method == 'POST':
        order = Order.query.filter_by(id=order_id).first()

        if not order:
            flash('Order does not exist.', 'error')
            return redirect(url_for('catalog'))

        status = request.form.get('status')
        order.status = status
        db.session.commit()
        return redirect(url_for('catalog'))


@app.route('/edit_menu/<int:menu_id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_menu(menu_id):


    if request.method == 'POST':
        try:
            meal = Meal.query.filter_by(id=menu_id).first()

            name = request.form.get('name')
            price = request.form.get('price')
            category = request.form.get('category')
            description = request.form.get('description', '')
            is_available = "available" in request.form
        
            file = request.files.get('image',)

            if not meal:
                flash('Menu does not exist.', 'error')
                return redirect(url_for('catalog'))

            img_url = f"/static/uploads/{file.filename}"

            meal.name = name
            meal.price = price
            meal.category = category
            meal.description = description
            meal.available = is_available
            meal.image_url = img_url
            db.session.commit()
            flash(f'Menu {menu.id} updated successfully.', 'success') 
            return redirect(url_for('catalog'))
            
        except Exception as e:
            print(f"Error updating menu: {e}")
            db.session.rollback()
            flash('Cannot update menu.', 'error')  
         
    return render_template(
        'admin/edit_meal.html',
        meal=meal
    )


@app.route('/delete_menu/<int:menu_id>', methods=['POST'])
@role_required('admin')
def delete_menu(menu_id):
    if request.method == 'POST':
        meal = Meal.query.filter_by(id=menu_id).first()

        if not meal:
            flash('Meal does not exist.', 'error')
            return redirect(url_for('catalog'))

        db.session.delete(meal)
        db.session.commit()
        flash('Meal deleted successfully.', 'success')
        return redirect(url_for('catalog'))

    
if __name__ == '__main__':
    app.run(port=5000)
