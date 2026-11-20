"""Provision a privileged user without exposing privileged public registration."""

import argparse
import getpass
import os
import re
import sys

from pydantic import ValidationError

from app.models.database import get_db_connection, init_db, insert_and_get_id
from app.models.schemas import UserBase, UserRole
from app.utils.auth import hash_password


def validate_password(password: str) -> None:
    if not 8 <= len(password) <= 128:
        raise ValueError("Password must be between 8 and 128 characters")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include an uppercase letter")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include a lowercase letter")
    if not re.search(r"\d", password):
        raise ValueError("Password must include a number")


def read_password(environment_name: str | None) -> str:
    if environment_name:
        password = os.getenv(environment_name)
        if not password:
            raise ValueError(f"Environment variable {environment_name!r} is empty or missing")
        return password

    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Passwords do not match")
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an administrator or counselor account")
    parser.add_argument("--role", choices=("admin", "counselor"), required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--first-name", required=True)
    parser.add_argument("--last-name", required=True)
    parser.add_argument(
        "--password-env",
        help="Read the password from this environment variable instead of prompting",
    )
    args = parser.parse_args()

    try:
        validated_user = UserBase(
            username=args.username,
            email=args.email,
            first_name=args.first_name,
            last_name=args.last_name,
            role=UserRole(args.role),
        )
        password = read_password(args.password_env)
        validate_password(password)
    except (ValidationError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    init_db()
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (validated_user.username, validated_user.email),
        )
        if cursor.fetchone():
            print("Error: that username or email already exists", file=sys.stderr)
            return 1

        user_id = insert_and_get_id(
            cursor,
            """
            INSERT INTO users (username, email, password_hash, role, first_name, last_name)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                validated_user.username,
                validated_user.email,
                hash_password(password),
                validated_user.role.value,
                validated_user.first_name,
                validated_user.last_name,
            ),
        )

        if validated_user.role == UserRole.COUNSELOR:
            cursor.execute("INSERT INTO counselor_profiles (user_id) VALUES (?)", (user_id,))

        connection.commit()
        print(f"Created {validated_user.role.value} account: {validated_user.username}")
        return 0
    except Exception as error:
        connection.rollback()
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
