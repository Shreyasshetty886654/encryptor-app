from flask import Flask, request, render_template_string, send_file, flash, redirect, url_for, session
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64, io, json, os

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# ===== AES Utilities =====
def pad(data):
    pad_len = 16 - (len(data) % 16)
    return data + bytes([pad_len]) * pad_len

def unpad(data):
    return data[:-data[-1]]

def get_aes_key(password):
    return password.ljust(32, "0")[:32].encode()

def encrypt_text(plain_text, password):
    key = get_aes_key(password)
    iv = get_random_bytes(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    ciphertext = cipher.encrypt(pad(plain_text.encode()))
    return base64.b64encode(iv + ciphertext).decode()

def decrypt_text(cipher_text, password):
    key = get_aes_key(password)
    data = base64.b64decode(cipher_text)
    iv = data[:16]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted = cipher.decrypt(data[16:])
    return unpad(decrypted).decode(errors="ignore")

def encrypt_file(file_data, password):
    key = get_aes_key(password)
    iv = get_random_bytes(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    ciphertext = cipher.encrypt(pad(file_data))
    return iv + ciphertext

def decrypt_file(file_data, password):
    key = get_aes_key(password)
    iv = file_data[:16]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted = cipher.decrypt(file_data[16:])
    return unpad(decrypted)

# ===== User Storage =====
USER_FILE = "users.json"

def load_users():
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USER_FILE, "w") as f:
        json.dump(users, f)

# ===== HTML Templates =====
login_html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Login / Register</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<div class="container mt-5">
  <div class="row justify-content-center">
    <div class="col-md-6">
      <div class="card shadow mb-4">
        <div class="card-body">
          <h3 class="text-center text-primary mb-4">Login</h3>
          {% with messages = get_flashed_messages() %}
          {% if messages %}
              <div class="alert alert-danger">
                  {% for message in messages %}
                      {{ message }}
                  {% endfor %}
              </div>
          {% endif %}
          {% endwith %}
          <form method="POST" action="{{ url_for('login') }}">
              <div class="mb-3">
                  <input type="text" name="username" class="form-control" placeholder="Username" required>
              </div>
              <div class="mb-3">
                  <input type="password" name="login_password" class="form-control" placeholder="Login Password" required>
              </div>
              <button type="submit" class="btn btn-primary w-100">Login</button>
          </form>
          <hr>
          <h5 class="text-center text-secondary">Or Register New User</h5>
          <form method="POST" action="{{ url_for('register') }}">
              <div class="mb-3">
                  <input type="text" name="new_username" class="form-control" placeholder="New Username" required>
              </div>
              <div class="mb-3">
                  <input type="password" name="new_password" class="form-control" placeholder="New Login Password" required>
              </div>
              <button type="submit" class="btn btn-success w-100">Register</button>
          </form>
        </div>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""

dashboard_html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Encryption Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<div class="container mt-5">
    <h2 class="text-success">Welcome, {{ username }} 🎉</h2>
    <a href="{{ url_for('logout') }}" class="btn btn-danger float-end">Logout</a>
    <hr>
    {% with messages = get_flashed_messages() %}
    {% if messages %}
        <div class="alert alert-warning">
            {% for message in messages %}
                {{ message }}
            {% endfor %}
        </div>
    {% endif %}
    {% endwith %}
    <div class="row">
        <!-- Encrypt Text -->
        <div class="col-md-6">
            <div class="card shadow mb-4">
                <div class="card-body">
                    <h4 class="text-primary">Encrypt Text</h4>
                    <form method="POST" action="{{ url_for('process') }}">
                        <input type="hidden" name="action" value="encrypt">
                        <input type="hidden" name="target" value="text">
                        <textarea name="plain_text" class="form-control mb-3" rows="3" placeholder="Enter text here"></textarea>
                        <input type="password" name="key_password" class="form-control mb-3" placeholder="Encryption Password" required>
                        <button type="submit" class="btn btn-success w-100">Encrypt</button>
                    </form>
                    {% if encrypted_text %}
                    <div class="mt-3">
                        <label class="fw-bold text-success">Encrypted Text:</label>
                        <textarea class="form-control" rows="3" readonly>{{ encrypted_text }}</textarea>
                    </div>
                    {% endif %}
                </div>
            </div>
        </div>
        <!-- Decrypt Text -->
        <div class="col-md-6">
            <div class="card shadow mb-4">
                <div class="card-body">
                    <h4 class="text-danger">Decrypt Text</h4>
                    <form method="POST" action="{{ url_for('process') }}">
                        <input type="hidden" name="action" value="decrypt">
                        <input type="hidden" name="target" value="text">
                        <textarea name="cipher_text" class="form-control mb-3" rows="3" placeholder="Paste encrypted text"></textarea>
                        <input type="password" name="key_password" class="form-control mb-3" placeholder="Encryption Password" required>
                        <button type="submit" class="btn btn-danger w-100">Decrypt</button>
                    </form>
                    {% if decrypted_text %}
                    <div class="mt-3">
                        <label class="fw-bold text-danger">Decrypted Text:</label>
                        <textarea class="form-control" rows="3" readonly>{{ decrypted_text }}</textarea>
                    </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>
    <!-- File Encryption/Decryption -->
    <div class="row">
        <div class="col-md-6">
            <div class="card shadow mb-4">
                <div class="card-body">
                    <h4 class="text-primary">Encrypt File</h4>
                    <form method="POST" action="{{ url_for('process') }}" enctype="multipart/form-data">
                        <input type="hidden" name="action" value="encrypt">
                        <input type="hidden" name="target" value="file">
                        <input type="file" name="plain_file" class="form-control mb-3" required>
                        <input type="password" name="key_password" class="form-control mb-3" placeholder="Encryption Password" required>
                        <button type="submit" class="btn btn-success w-100">Encrypt File</button>
                    </form>
                </div>
            </div>
        </div>
        <div class="col-md-6">
            <div class="card shadow mb-4">
                <div class="card-body">
                    <h4 class="text-danger">Decrypt File</h4>
                    <form method="POST" action="{{ url_for('process') }}" enctype="multipart/form-data">
                        <input type="hidden" name="action" value="decrypt">
                        <input type="hidden" name="target" value="file">
                        <input type="file" name="cipher_file" class="form-control mb-3" required>
                        <input type="password" name="key_password" class="form-control mb-3" placeholder="Encryption Password" required>
                        <button type="submit" class="btn btn-danger w-100">Decrypt File</button>
                    </form>
                </div>
            </div>
        </div>
    </div>
</div>
</body>
</html>
"""

# ===== Routes =====
@app.route('/', methods=['GET'])
def index():
    if 'username' in session:
        return render_template_string(dashboard_html, username=session['username'])
    return render_template_string(login_html)

@app.route('/register', methods=['POST'])
def register():
    new_username = request.form.get('new_username')
    new_password = request.form.get('new_password')
    users = load_users()
    if new_username in users:
        flash("Username already exists!")
        return redirect(url_for('index'))
    users[new_username] = new_password
    save_users(users)
    flash("Registration successful! Please login.")
    return redirect(url_for('index'))

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    login_password = request.form.get('login_password')
    users = load_users()
    if username in users and users[username] == login_password:
        session['username'] = username
        return redirect(url_for('index'))
    flash("Invalid username or password!")
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/process', methods=['POST'])
def process():
    if 'username' not in session:
        flash("Please login first!")
        return redirect(url_for('index'))

    action = request.form.get("action")
    target = request.form.get("target")
    key_password = request.form.get("key_password")

    if target == "text":
        if action == "encrypt":
            plain_text = request.form.get("plain_text")
            if not plain_text:
                flash("No text provided!")
                return redirect(url_for('index'))
            cipher_text = encrypt_text(plain_text, key_password)
            return render_template_string(dashboard_html, username=session['username'], encrypted_text=cipher_text)
        elif action == "decrypt":
            cipher_text = request.form.get("cipher_text")
            try:
                decrypted_text = decrypt_text(cipher_text, key_password)
                return render_template_string(dashboard_html, username=session['username'], decrypted_text=decrypted_text)
            except Exception:
                flash("Decryption failed. Check encryption password or text.")
                return redirect(url_for('index'))

    elif target == "file":
        file_obj = request.files.get("plain_file") if action=="encrypt" else request.files.get("cipher_file")
        if not file_obj:
            flash("No file uploaded!")
            return redirect(url_for('index'))
        file_data = file_obj.read()
        try:
            if action == "encrypt":
                output_data = encrypt_file(file_data, key_password)
                output_name = f"{file_obj.filename}.enc"
            else:
                output_data = decrypt_file(file_data, key_password)
                output_name = file_obj.filename.replace(".enc","")
            output = io.BytesIO(output_data)
            output.seek(0)
            return send_file(output, as_attachment=True, download_name=output_name)
        except Exception:
            flash("File operation failed. Check encryption password or file.")
            return redirect(url_for('index'))

    return redirect(url_for('index'))

# ===== Run App =====
if __name__ == "__main__":
    app.run(debug=True)
