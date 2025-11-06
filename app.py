from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, get_flashed_messages
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import requests
import json

app = Flask(__name__)
app.secret_key = 'DAR@shan146777'

API_KEY = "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"

def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT NOT NULL,
        password TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        question TEXT,
        answer TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    conn.commit()
    conn.close()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                      (username, email, password))
            conn.commit()
            conn.close()
            flash('Registration successful. Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists!', 'danger')
    messages = get_flashed_messages(with_categories=True)
    return render_template('register.html', messages=messages)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials!', 'danger')
    messages = get_flashed_messages(with_categories=True)
    return render_template('login.html', messages=messages)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    username = session.get('username', 'User')
    return render_template('dashboard.html', username=username)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/assistant')
def assistant():
    username = session.get('username', 'User')
    return render_template('adhi_search_space.html', username=username)

@app.route('/ask', methods=['POST'])
def ask():
    if 'user_id' not in session:
        return jsonify({'answer': 'Login required for chat.'})
    data = request.json
    question = data.get('question')
    if not question:
        return jsonify({'answer': 'No question provided'})
    headers = {
        "Authorization": "Bearer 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",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "nvidia/nemotron-nano-9b-v2:free",
        "messages": [
            {
                "role": "user",
                "content": question
            }
        ]
    }
    response = requests.post(
        url="https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        data=json.dumps(payload)
    )
    if response.status_code == 200:
        answer = response.json()['choices'][0]['message']['content']
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute("INSERT INTO chat_history (user_id, question, answer) VALUES (?, ?, ?)",
                  (session['user_id'], question, answer))
        conn.commit()
        conn.close()
        return jsonify({'answer': answer})
    else:
        return jsonify({'answer': f"Error {response.status_code}: {response.text}"})


@app.route('/chat_history')
def chat_history():
    if 'user_id' not in session:
        return jsonify([])
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT question, answer, timestamp FROM chat_history WHERE user_id=? ORDER BY timestamp DESC LIMIT 20", (session['user_id'],))
    rows = c.fetchall()
    conn.close()
    return jsonify([{'question': r[0], 'answer': r[1], 'timestamp': r[2]} for r in rows])

@app.route('/chat_history_page')
def chat_history_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    username = session.get('username', 'User')
    return render_template('chat_history.html', username=username)

@app.route('/subscribe', methods=['GET', 'POST'])
def subscribe():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        # TODO: save subscription info to database or send email here
        flash(f'Thank you for subscribing, {name}!', 'success')
        return redirect(url_for('subscribe'))
    return render_template('subscription.html')

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        # TODO: Validate input, check current password, update user info in database securely
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('settings'))
    username = session.get('username', '')
    email = ''  # Fetch email from database by user_id
    return render_template('settings.html', username=username, email=email)

@app.route('/clear_chat_history', methods=['POST'])
def clear_chat_history():
    if 'user_id' not in session:
        return 'Unauthorized', 401
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("DELETE FROM chat_history WHERE user_id=?", (session['user_id'],))
    conn.commit()
    conn.close()
    return '', 204

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT username, email FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    if user:
        username, email = user
    else:
        username, email = 'Unknown', ''
    return render_template('view_profile.html', username=username, email=email)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
