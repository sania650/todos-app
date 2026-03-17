import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
# 2. Setup App
basedir = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.secret_key = 'todosapp' # Flask needs this to "remember" the login

# Database Configuration
# If you want to use MySQL, replace this line with the mysql:// connection string
# Format: mysql+pymysql://username:password@localhost/database_name
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:root@localhost/logind'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# 4. CREATE THE DB OBJECT HERE (Crucial Step)
db = SQLAlchemy(app)

# --- Models ---
class User(db.Model):
    __tablename__ = 'userd'
    user_id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100))
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(80), nullable=False)
    dob = db.Column(db.String(20))
    age = db.Column(db.Integer)
    phone_no = db.Column(db.String(15))
    uploaded_file = db.Column(db.String(100), default='no_file.jpg')

class Todo(db.Model):
    __tablename__ = 'todos'  # Make this explicit
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('userd.user_id')) 
    task_text = db.Column(db.String(200))
    status = db.Column(db.String(20), default='pending')
    
# Initialize Database
with app.app_context():
    db.create_all()

# --- Routes ---

@app.route('/')

@app.route('/login')
def login():
    return render_template('login.html') # Assuming your file is named login.html

@app.route('/login_action', methods=['POST'])
def login_action():
    username_input = request.form.get('username', "").strip()
    password_input = request.form.get('password', "").strip()

    # Use SQLAlchemy query instead of cursor
    user = User.query.filter_by(username=username_input, password=password_input).first()
    print(f"Logged in user: {user.username}, Table Name: {User.__tablename__}")

    if user:
        session['user_id'] = user.user_id
        session['username'] = user.username
        return redirect(url_for('dashboard')) # Go to dashboard
    else:
        return "Invalid Credentials", 401

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        try:
            # 1. Capture data from form
            # Check signup.html: if name="phone_no", use that here!
            phone_val = request.form.get('phone_no')
            
            new_user = User(
                fullname=request.form.get('fullname'),
                username=request.form.get('username'),
                password=request.form.get('password'),
                dob=request.form.get('dob'),
                age=request.form.get('age'),
                phone_no=phone_val
            )
            
            # 2. Add and Commit
            db.session.add(new_user)
            db.session.commit()
            print(f"User {new_user.username} successfully added to logind.db")
            return redirect(url_for('login'))

        except Exception as e:
            db.session.rollback()
            print(f"Signup Error: {e}")
            return f"Error during signup: {e}"

    return render_template('signup.html')


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if user is None:
        session.clear()
        return redirect(url_for('login'))
    
    todos = Todo.query.filter_by(user_id=user.user_id).all()
    return render_template('welcome.html', users=[user], todos=todos)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- TODO API Routes ---

@app.route('/add_todo', methods=['POST'])
def add_todo():
    if 'user_id' not in session:
        return "Unauthorized", 401
        
    task_text = request.form.get('task_input')
    if not task_text:
        return "Empty Task", 400

    try:
        new_todo = Todo(user_id=session['user_id'], task_text=task_text)
        db.session.add(new_todo)
        db.session.commit() # This sends the data to MySQL
        return str(new_todo.id)
    except Exception as e:
        db.session.rollback()
        print(f"Todo Error: {e}")
        return "Error saving task", 500

@app.route('/update_todo_status', methods=['POST'])
def update_todo_status():
    todo_id = request.form.get('id')
    status = request.form.get('status')
    todo = Todo.query.get(todo_id)
    if todo:
        todo.status = status
        db.session.commit()
    return 'OK'

@app.route('/delete_todo', methods=['POST'])
def delete_todo():
    todo_id = request.form.get('id')
    todo = Todo.query.get(todo_id)
    if todo:
        db.session.delete(todo)
        db.session.commit()
    return 'OK'

@app.route('/update_user', methods=['POST'])
def update_user():
    # 1. Get the ID from the hidden input in the modal
    user_id = request.form.get('user_id')
    
    # 2. Find that specific user in the 'userd' table
    user = User.query.get(user_id)
    
    if user:
        try:
            # 3. Update the fields with data from the form
            user.dob = request.form.get('dob')
            user.age = request.form.get('age')
            user.phone_no = request.form.get('phone_no')
            
            # 4. Save changes permanently
            db.session.commit()
            print(f"Success: User {user.username} updated.")
            
        except Exception as e:
            db.session.rollback() # Undo if there is an error
            print(f"Update failed: {e}")
            return f"Database Error: {e}", 500
            
    return redirect(url_for('dashboard'))

@app.route('/update_photo', methods=['POST'])
def update_photo():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user = User.query.get(session['user_id'])
    file = request.files.get('new_photo')
    
    if file and user:
        filename = file.filename # Use secure_filename in production
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        user.uploaded_file = filename
        db.session.commit()
        
    return redirect(url_for('dashboard'))

@app.route('/update_todo_text', methods=['POST'])
def update_todo_text():
    todo_id = request.form.get('id')
    new_text = request.form.get('new_text')
    
    todo = Todo.query.get(todo_id)
    if todo:
        todo.task_text = new_text
        db.session.commit()
        return "Success", 200
    return "Task not found", 404
if __name__ == '__main__':
    app.run(debug=True)