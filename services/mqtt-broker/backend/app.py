from flask import Flask, redirect
from flask_cors import CORS
from flasgger import Swagger

from api.routes import register_routes
from config.config import Config



def create_app(data_service):
    """Initialize Flask REST API server."""
    app = Flask(__name__)

    # Allow cross-origin requests from frontend (any port/IP)
    CORS(app)

    # Swagger / OpenAPI configuration
    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "IoT Device Management API",
            "description": (
                "Backend REST API for ESP32 monitoring. "
                "Includes device, data, anomaly, and system endpoints."
            ),
            "version": "2.1.0",
            "contact": {"name": "Smart Hostel Team"},
        },
        "host": f"{Config.get_local_ip()}:{Config.WEB_PORT}",
        "basePath": "/",
        "schemes": ["http"],
        "tags": [
            {"name": "system", "description": "System health and overview APIs"},
            {"name": "devices", "description": "Device management and per-device APIs"},
            {"name": "data", "description": "Data ingestion and history APIs"},
            {"name": "anomaly", "description": "Anomaly and alert APIs"},
            {"name": "auth", "description": "Authentication APIs"},
            {"name": "settings", "description": "Configuration APIs"},
            {"name": "export", "description": "Data export APIs"},
            {"name": "aggregation", "description": "Aggregation APIs"},
            {"name": "cumulative", "description": "Cumulative usage APIs"},
        ],
    }

    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/apidocs",
        "docExpansion": "list",
        "supportedSubmitMethods": ["get", "post", "put", "delete", "patch"],
    }

    app.config["SWAGGER"] = {
        "title": "IoT Device Management API",
        "uiversion": 3,
        "docExpansion": "list",
        "supportedSubmitMethods": ["get", "post", "put", "delete", "patch"],
    }

    Swagger(app, config=swagger_config, template=swagger_template)

    # Backward-compatible aliases:
    # - Some clients still use a trailing slash (/apidocs/)
    # - "swagger" shortcut for convenience
    @app.route("/apidocs/", methods=["GET"])
    def apidocs_trailing_slash():
        return redirect("/apidocs", code=302)

    @app.route("/swagger", methods=["GET"])
    def swagger_alias():
        return redirect("/apidocs", code=302)

    # Register all existing routes (backward compatible)
    register_routes(app, data_service)

    return app
