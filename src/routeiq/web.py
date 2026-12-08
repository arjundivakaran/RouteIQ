"""Locally runnable Flask dashboard and JSON service."""
from flask import Flask, Response, jsonify, request

from .routing import RoutingLimit
from .service import DATASETS, dashboard, locations_for, metadata, recommendations
from .assets import BODY_LIMIT, CSP, asset

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = BODY_LIMIT


@app.get("/")
def index():
    return Response(dashboard(), mimetype="text/html", headers={"Content-Security-Policy": CSP})


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(detail="Request exceeds 32 KiB"), 413


@app.get("/assets/<name>")
def static_asset(name):
    try:
        content, mime = asset(name)
    except KeyError:
        return jsonify(detail="Unknown asset"), 404
    return Response(content, mimetype=mime, headers={"X-Content-Type-Options": "nosniff"})


@app.get("/api/locations/<dataset>")
def locations(dataset):
    try:
        lookup = locations_for(dataset)
    except ValueError:
        return jsonify(detail="Unknown dataset"), 404
    try:
        return jsonify(lookup.search(request.args.get("q", "")))
    except ValueError as error:
        return jsonify(detail=str(error)), 422


@app.get("/api/datasets")
def datasets():
    return jsonify(list(DATASETS))


@app.get("/api/map/<dataset>")
def map_data(dataset):
    try:
        return jsonify(metadata(dataset))
    except ValueError as error:
        return jsonify(detail=str(error)), 404


@app.post("/api/routes")
def routes():
    try:
        return jsonify(recommendations(request.get_json(silent=True)))
    except (ValueError, TypeError, OverflowError) as error:
        return jsonify(detail=str(error)), 422
    except RoutingLimit as error:
        return jsonify(detail=str(error)), 503
