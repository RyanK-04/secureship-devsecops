from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db, limiter
from app.models import TokenBlocklist, User


api_auth = Blueprint(
    "api_auth",
    __name__,
    url_prefix="/api/v1/auth"
)


def revoke_token(jti, token_type, user_id, expires_at):
    """Persist a token identifier in the database blocklist."""
    db.session.add(
        TokenBlocklist(
            jti=jti,
            token_type=token_type,
            user_id=user_id,
            expires_at=datetime.fromtimestamp(
                expires_at,
                tz=timezone.utc
            )
        )
    )


@api_auth.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    """Authenticate a user and issue access and refresh tokens."""
    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON request body"), 400

    if set(data) != {"username", "password"}:
        return jsonify(
            error="Provide exactly username and password"
        ), 400

    username = data["username"]
    password = data["password"]

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or not username.strip()
        or not password
        or len(username) > 80
        or len(password) > 1024
    ):
        return jsonify(
            error="Invalid username or password"
        ), 400

    user = db.session.execute(
        select(User).where(
            db.func.lower(User.username) == username.strip().lower()
        )
    ).scalar_one_or_none()

    if user is None or not user.check_password(password):
        return jsonify(
            error="Invalid username or password"
        ), 401

    access_token = create_access_token(
        identity=str(user.id)
    )

    refresh_token = create_refresh_token(
        identity=str(user.id)
    )

    return jsonify(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="Bearer",
        expires_in=900
    ), 200


@api_auth.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Rotate refresh tokens and issue new tokens."""
    claims = get_jwt()
    user_id = int(get_jwt_identity())

    # Revoke the old refresh token to prevent reuse.
    revoke_token(
        jti=claims["jti"],
        token_type="refresh",
        user_id=user_id,
        expires_at=claims["exp"]
    )

    new_access_token = create_access_token(
        identity=str(user_id)
    )

    new_refresh_token = create_refresh_token(
        identity=str(user_id)
    )

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(
            error="Could not rotate tokens"
        ), 500

    return jsonify(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="Bearer",
        expires_in=900
    ), 200


@api_auth.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """Revoke the current access token and supplied refresh token."""
    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or set(data) != {"refresh_token"}:
        return jsonify(
            error="A refresh_token is required"
        ), 400

    refresh_token = data["refresh_token"]

    if not isinstance(refresh_token, str) or not refresh_token:
        return jsonify(
            error="Invalid refresh token"
        ), 400

    try:
        refresh_claims = decode_token(refresh_token)
    except Exception:
        return jsonify(
            error="Invalid refresh token"
        ), 401

    current_user_id = str(get_jwt_identity())

    # Ensure the supplied token is a refresh token belonging to this user.
    if (
        refresh_claims.get("type") != "refresh"
        or refresh_claims.get("sub") != current_user_id
    ):
        return jsonify(
            error="Invalid refresh token"
        ), 401

    # Reject refresh tokens that have already been revoked.
    existing_revocation = db.session.execute(
        select(TokenBlocklist.id).where(
            TokenBlocklist.jti == refresh_claims["jti"]
        )
    ).scalar_one_or_none()

    if existing_revocation is not None:
        return jsonify(
            error="Invalid refresh token"
        ), 401

    access_claims = get_jwt()

    # Revoke the current access token.
    revoke_token(
        jti=access_claims["jti"],
        token_type="access",
        user_id=int(current_user_id),
        expires_at=access_claims["exp"]
    )

    # Revoke the supplied refresh token.
    revoke_token(
        jti=refresh_claims["jti"],
        token_type="refresh",
        user_id=int(current_user_id),
        expires_at=refresh_claims["exp"]
    )

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(
            error="Could not revoke tokens"
        ), 500

    return jsonify(
        message="Successfully logged out"
    ), 200
