from flask import Blueprint, jsonify

main = Blueprint("main", __name__)


@main.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "SecureShip",
        "message": "Welcome to SecureShip",
        "status": "running"
    }), 200


@main.route("/api/v1/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy"
    }), 200


@main.route("/api/v1/version", methods=["GET"])
def version():
    return jsonify({
        "application": "SecureShip",
        "version": "0.1.0"
    }), 200
