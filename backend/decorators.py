# from functools import wraps
# from flask import session, redirect, url_for, flash, request, jsonify
 
# def is_api_request():
#     return request.path.startswith('/api/') or request.path.startswith('/admin/api/')
 
# def role_required(*allowed_roles):
#     def decorator(f):
#         @wraps(f)
#         def decorated_function(*args, **kwargs):
 
#             if 'user_id' not in session:
#                 if is_api_request():
#                     return jsonify({'error': 'Authentication required'}), 401
#                 flash('Please log in to continue.', 'error')
#                 return redirect(url_for('login'))

#             print(allowed_roles)
#             if session.get('role').capitalize() not in allowed_roles:
#                 if is_api_request():
#                     return jsonify({'error': 'Insufficient permissions'}), 403
#                 flash('Access denied for your account role.', 'error')
#                 return redirect(url_for('login'))
 
#             return f(*args, **kwargs)
#         return decorated_function
#     return decorator




from functools import wraps
from flask import session, redirect, url_for, flash, request, jsonify


def is_api_request():
    return (
        request.path.startswith('/api/')
        or request.path.startswith('/admin/api/')
    )


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):

            # Check if user is logged in
            if 'user_id' not in session:
                if is_api_request():
                    return jsonify({
                        'error': 'Authentication required'
                    }), 401

                flash('Please log in to continue.', 'error')
                return redirect(url_for('login'))

            # Get user's role and normalize it
            user_role = str(session.get('role', '')).lower()

            # Normalize allowed roles
            allowed = [str(role).lower() for role in allowed_roles]

            # Check user's permissions
            if user_role not in allowed:

                if is_api_request():
                    return jsonify({
                        'error': 'Insufficient permissions'
                    }), 403

                flash('Access denied for your account role.', 'error')
                return redirect(url_for('login'))

            return f(*args, **kwargs)

        return decorated_function
    return decorator


