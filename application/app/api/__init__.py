
from app.extensions import db, jwt
from app.models import TokenBlocklist


@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    token_jti = jwt_payload["jti"]

    revoked_token = db.session.execute(
        db.select(TokenBlocklist.id).where(
            TokenBlocklist.jti == token_jti
        )
    ).scalar_one_or_none()

    return revoked_token is not None
