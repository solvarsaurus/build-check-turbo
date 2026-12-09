import hashlib

USERS = {}


def register(email, password):
    USERS[email] = hashlib.sha256(password.encode()).hexdigest()


def login_page():
    return "<form method='post'><input name='email'><input name='password' type='password'><button>Log in</button></form>"


def check_login(email, password):
    stored = USERS.get(email)
    return stored is not None and stored == hashlib.sha256(password.encode()).hexdigest()
