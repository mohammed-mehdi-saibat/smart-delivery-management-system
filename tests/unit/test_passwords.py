from app.core.passwords import hash_password, verify_password


def test_password_is_hashed() -> None:
    password = "SmartLogi2026!"
    hashed_password = hash_password(password)

    assert hashed_password != password
    assert hashed_password.startswith("$argon2id$")


def test_correct_password_is_accepted() -> None:
    password = "SmartLogi2026!"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_incorrect_password_is_rejected() -> None:
    hashed_password = hash_password("SmartLogi2026!")

    assert verify_password("WrongPassword", hashed_password) is False


def test_same_password_produces_different_hashes() -> None:
    password = "SmartLogi2026!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)
