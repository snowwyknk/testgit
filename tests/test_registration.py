import sqlite3

import pytest

import registration.registration as registration_module


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    db_file = tmp_path / "users.db"
    monkeypatch.setattr(registration_module, "DB_NAME", str(db_file))
    registration_module.create_db()
    return str(db_file)


@pytest.fixture
def connection(db_path):
    conn = sqlite3.connect(db_path)
    yield conn
    conn.close()


def test_create_db_creates_users_table(connection):
    cursor = connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    assert cursor.fetchone() is not None


def test_create_db_can_be_called_twice():
    registration_module.create_db()
    registration_module.create_db()


def test_add_user_returns_true_for_new_user(db_path):
    assert registration_module.add_user("new_user", "new@example.com", "pass123") is True


def test_add_user_returns_false_for_duplicate_username(db_path):
    registration_module.add_user("user1", "user1@example.com", "pass123")
    assert registration_module.add_user("user1", "user2@example.com", "pass456") is False


def test_add_user_saves_user_data(connection):
    registration_module.add_user("user1", "user1@example.com", "pass123")
    cursor = connection.cursor()
    cursor.execute("SELECT username, email, password FROM users WHERE username='user1'")
    assert cursor.fetchone() == ("user1", "user1@example.com", "pass123")


def test_authenticate_user_accepts_valid_credentials():
    registration_module.add_user("user1", "user1@example.com", "pass123")
    assert registration_module.authenticate_user("user1", "pass123") is True


def test_authenticate_user_rejects_wrong_password():
    registration_module.add_user("user1", "user1@example.com", "pass123")
    assert registration_module.authenticate_user("user1", "wrong") is False


def test_authenticate_user_rejects_unknown_user():
    assert registration_module.authenticate_user("unknown", "pass123") is False


def test_authenticate_user_rejects_empty_credentials():
    registration_module.add_user("user1", "user1@example.com", "pass123")
    assert registration_module.authenticate_user("", "") is False


@pytest.mark.parametrize(
    ("username", "password", "expected"),
    [
        ("user1", "pass123", True),
        ("user1", "wrong", False),
        ("unknown", "pass123", False),
        ("", "", False),
    ],
)
def test_authenticate_user_with_multiple_cases(username, password, expected):
    registration_module.add_user("user1", "user1@example.com", "pass123")
    assert registration_module.authenticate_user(username, password) is expected


def test_display_users_prints_all_registered_users(capsys):
    registration_module.add_user("user1", "user1@example.com", "pass123")
    registration_module.add_user("user2", "user2@example.com", "pass456")
    registration_module.display_users()
    output = capsys.readouterr().out
    assert "Логин: user1" in output
    assert "Логин: user2" in output
    assert "user1@example.com" in output
    assert "user2@example.com" in output


def test_display_users_prints_nothing_for_empty_table(capsys, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM users")
    conn.commit()
    conn.close()

    registration_module.display_users()
    assert capsys.readouterr().out == ""