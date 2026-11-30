
import os
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_migrate import Migrate
from werkzeug.security import check_password_hash, generate_password_hash
from decorators import role_required
from config import config_by_name
from models import Meal, User, db
from enums import MenuCategory, UserRole, OrderStatus


migrate = Migrate()


def create_app(config_name='dev'):
    app = Flask(__name__)

    app.config.from_object(config_by_name[config_name])

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    return app


app = create_app(os.environ.get('.env', 'dev'))

@app.route('/register', methods=['GET', 'POST'])
def register():
   
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            password = request.form.get('password') or ''
            role = request.form.get('role', 'customer')
            email = request.form.get('email')
            name = request.form.get('name')

            if User.query.filter_by(username=username).first():
                flash('Username already exists', 'error')
                return redirect(url_for('login'))

            new_user = User()
            new_user.username = username
            new_user.password_hash = generate_password_hash(password)
            new_user.role = role
            new_user.email = email
            new_user.name = name
            
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('login'))
        
        except Exception as e:
            print(f'Error during registration: {e}')
            db.session.rollback()
            flash('cannot register user.', 'error')
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()
        if user:
            if check_password_hash(user.password_hash, password):
                session['user_id'] = user.id
                session['username'] = user.username
                session['role'] = user.role.value

                if user.role == 'admin':
                    return redirect(url_for('menu'))

                return redirect(url_for('catalog'))
            flash('Invalid username or password', 'error')
        else:
            flash('Invalid username or password', 'error')
    return render_template('/login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(port=5000)

@app.route('/catalog')
@role_required('customer', 'admin')
def catalog():
   
    return render_template(
        'customer/catalog.html'
        )

# @app.route('/menu', methods=['GET', 'POST'])
# @role_required('admin')
# def menu():
#     if request.method == 'POST':
#         try:
#             name = request.form.get('name')
#             category = request.form.get('category')
#             price = float(request.form.get('price'))
#               # image = request.form.get('image', '')
#             description = request.form.get('description')

#             if Meal.query.filter_by(name=name).first():
#                     flash('Meal already exists', 'error')
#                     return redirect(url_for('menu'))

#             new_meal = Meal()
#             new_meal.name = name
#             new_meal.category = category
#             new_meal.price = price
#             new_meal.description = description
    
#             db.session.add(new_meal)
#             db.session.commit() 
#             flash('Meal added successfully.', 'success')
#             return redirect(url_for('menu'))
#         except Exception as e:
#             print(f'Error during meal addition: {e}')
#             db.session.rollback()
#             flash('Failed to add meal.', 'error')
   
#     return render_template(
#         'admin/menu.html'
#         )

@app.route('/menu', methods=['GET', 'POST'])
@role_required('admin')
def menu():

    if request.method == 'POST':
        try:
            name = request.form.get('name').strip()
            category_name = request.form.get('category')
            price = float(request.form.get('price'))
            description = request.form.get('description')
            image_url = request.form.get('image', '').strip()

            category = MenuCategory[category_name]

            new_meal = Meal(
                name=name,
                category=category,
                price=price,
                description=description,
                image_url=image_url,
                available=request.form.get('is_available') == '1'
            )

            db.session.add(new_meal)
            db.session.commit()

            flash('Meal added successfully!', 'success')

            return redirect(url_for('menu'))

        except Exception as e:
            db.session.rollback()
            print(f'Error adding meal: {e}')
            flash('Failed to add meal.', 'error')

    # GET ALL MEALS FROM MYSQL
    menu_items = Meal.query.order_by(Meal.id.desc()).all()

    return render_template(
        'admin/menu.html',
        menu_items=menu_items
    )

if __name__ == '__main__':
    app.run(port=5000)

# import os

# from flask import (
#     Flask,
#     flash,
#     redirect,
#     render_template,
#     request,
#     session,
#     url_for
# )

# from flask_migrate import Migrate
# from werkzeug.security import check_password_hash, generate_password_hash

# from config import config_by_name
# from models import User, db


# migrate = Migrate()


# def create_app(config_name='dev'):
#     app = Flask(__name__)

#     app.config.from_object(config_by_name[config_name])

#     os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

#     db.init_app(app)
#     migrate.init_app(app, db)

#     return app


# app = create_app(os.environ.get('.env', 'dev'))


# @app.route('/register', methods=['GET', 'POST'])
# def register():

#     if request.method == 'POST':
#         try:
#             username = request.form.get('username')
#             password = request.form.get('password') or ''
#             role = request.form.get('role', 'customer')
#             email = request.form.get('email')
#             name = request.form.get('name')

#             if User.query.filter_by(username=username).first():
#                 flash('Username already exists', 'error')
#                 return redirect(url_for('login'))

#             new_user = User()
#             new_user.username = username
#             new_user.password_hash = generate_password_hash(password)
#             new_user.role = role
#             new_user.email = email
#             new_user.name = name

#             db.session.add(new_user)
#             db.session.commit()

#             flash('Registration successful. Please log in.', 'success')
#             return redirect(url_for('login'))

#         except Exception as e:
#             print(f'Error during registration: {e}')
#             db.session.rollback()
#             flash('cannot register user.', 'error')
#             return render_template('register.html')

#     return render_template('register.html')


# @app.route('/login', methods=['GET', 'POST'])
# def login():

#     if request.method == 'POST':
#         username = request.form.get('username', '').strip()
#         password = request.form.get('password', '')

#         user = User.query.filter_by(username=username).first()

#         if user:
#             if check_password_hash(user.password, password):
#                 session['user_id'] = user.id
#                 session['username'] = user.username
#                 session['role'] = user.role

#                 if user.role == 'admin':
#                     return redirect(url_for('admin.menu'))

#                 return redirect(url_for('customer.catalog'))

#             flash('Invalid username or password', 'error')

#     return render_template('login.html')


# @app.route('/logout')
# def logout():
#     session.clear()
#     return redirect(url_for('login'))


# if __name__ == '__main__':
#     app.run(port=5000)
