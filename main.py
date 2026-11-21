import os
import requests
import functions_framework
from flask import jsonify

API_URL = "https://api.openweathermap.org/data/2.5/weather"

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}

@functions_framework.http
def weather(request):

    if request.method == "OPTIONS":
        return ("", 204, CORS_HEADERS)

    def error(message, status):
        return jsonify({"error": message}), status, CORS_HEADERS

    city = request.args.get("city", "").strip()
    lat = request.args.get("lat")
    lon = request.args.get("lon")

    if city:
        params = {"q": city}
    elif lat is not None and lon is not None:
        try:
            latitude = float(lat)
            longitude = float(lon)
            if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                return error("Invalid coordinates", 400)
        except ValueError:
            return error("Invalid coordinates", 400)

        params = {"lat": latitude, "lon": longitude}
    else:
        return error("City or latitude and longitude are required", 400)

    api_key = os.environ.get("OPENWEATHER_API_KEY")

    if not api_key:
        return error("Weather service is not configured", 502)

    params["appid"] = api_key
    params["units"] = "metric"

    try:
        response = requests.get(API_URL, params=params, timeout=15)

        if response.status_code == 404:
            return error("City or location not found", 404)

        if response.status_code != 200:
            return error("External weather API failed", 502)

        data = response.json()
        weather_info = data["weather"][0]

        result = {
            "location": f"{data['name']}, {data['sys']['country']}",
            "lat": data["coord"]["lat"],
            "lon": data["coord"]["lon"],
            "temp_c": data["main"]["temp"],
            "condition": weather_info["main"],
            "description": weather_info["description"],
            "icon_url": (
                "https://openweathermap.org/img/wn/"
                f"{weather_info['icon']}@2x.png"
            )
        }

        return jsonify(result), 200, CORS_HEADERS

    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return error("External weather API failed", 502)
