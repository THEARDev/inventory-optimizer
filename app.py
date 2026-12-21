from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import numpy as np
import json
import os
import requests
from datetime import datetime, timedelta
import holidays
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

app = Flask(__name__)
app.secret_key = "dukaan_ka_maal_secret_2026"

USER_FILE = "users.json"
DATA_FILE = "data.json"


def load_json(path):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except:
            return {}


def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def get_user_data(username):
    data = load_json(DATA_FILE)
    if username not in data:
        data[username] = {"products": [], "city": "delhi", "bills": []}
        save_json(DATA_FILE, data)
    if "bills" not in data[username]:
        data[username]["bills"] = []
    return data[username]


def save_user_data(username, udata):
    data = load_json(DATA_FILE)
    data[username] = udata
    save_json(DATA_FILE, data)


CITIES = {
    "delhi": {"name": "Delhi", "lat": 28.6139, "lon": 77.2090},
    "mumbai": {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "kolkata": {"name": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    "chennai": {"name": "Chennai", "lat": 13.0827, "lon": 80.2707},
    "bangalore": {"name": "Bangalore", "lat": 12.9716, "lon": 77.5946},
    "hyderabad": {"name": "Hyderabad", "lat": 17.3850, "lon": 78.4867},
    "jaipur": {"name": "Jaipur", "lat": 26.9124, "lon": 75.7873},
    "lucknow": {"name": "Lucknow", "lat": 26.8467, "lon": 80.9462},
}


# ---------- Ready-made Catalogs (25+ per type) ----------
CATALOGS = {
    "kirana": [
        {"name": "Atta (10kg)", "unit": "bag", "price": 450, "weather_sens": "none"},
        {"name": "Basmati Rice (5kg)", "unit": "bag", "price": 520, "weather_sens": "none"},
        {"name": "Sugar (1kg)", "unit": "kg", "price": 45, "weather_sens": "none"},
        {"name": "Toor Dal (1kg)", "unit": "kg", "price": 140, "weather_sens": "none"},
        {"name": "Chana Dal (1kg)", "unit": "kg", "price": 110, "weather_sens": "none"},
        {"name": "Moong Dal (1kg)", "unit": "kg", "price": 120, "weather_sens": "none"},
        {"name": "Mustard Oil (1L)", "unit": "bottle", "price": 160, "weather_sens": "none"},
        {"name": "Sunflower Oil (1L)", "unit": "bottle", "price": 145, "weather_sens": "none"},
        {"name": "Ghee (500ml)", "unit": "jar", "price": 320, "weather_sens": "none"},
        {"name": "Salt (1kg)", "unit": "kg", "price": 20, "weather_sens": "none"},
        {"name": "Turmeric Powder (100g)", "unit": "pack", "price": 35, "weather_sens": "none"},
        {"name": "Red Chilli Powder (100g)", "unit": "pack", "price": 40, "weather_sens": "none"},
        {"name": "Coriander Powder (100g)", "unit": "pack", "price": 30, "weather_sens": "none"},
        {"name": "Garam Masala (50g)", "unit": "pack", "price": 45, "weather_sens": "none"},
        {"name": "Tea Leaves (250g)", "unit": "pack", "price": 130, "weather_sens": "rain"},
        {"name": "Coffee (100g)", "unit": "pack", "price": 180, "weather_sens": "cold"},
        {"name": "Biscuits", "unit": "pack", "price": 30, "weather_sens": "none"},
        {"name": "Soap Bar", "unit": "piece", "price": 40, "weather_sens": "none"},
        {"name": "Detergent Powder (1kg)", "unit": "kg", "price": 95, "weather_sens": "none"},
        {"name": "Dishwash Liquid", "unit": "bottle", "price": 85, "weather_sens": "none"},
        {"name": "Shampoo Sachet", "unit": "sachet", "price": 5, "weather_sens": "none"},
        {"name": "Toothpaste (100g)", "unit": "tube", "price": 65, "weather_sens": "none"},
        {"name": "Noodles Pack", "unit": "pack", "price": 15, "weather_sens": "none"},
        {"name": "Cold Drink (500ml)", "unit": "bottle", "price": 40, "weather_sens": "hot"},
        {"name": "Ice Cream (500ml)", "unit": "tub", "price": 120, "weather_sens": "hot"},
        {"name": "Namkeen (200g)", "unit": "pack", "price": 50, "weather_sens": "none"},
        {"name": "Rice Flour (1kg)", "unit": "kg", "price": 55, "weather_sens": "none"},
        {"name": "Papad Pack", "unit": "pack", "price": 40, "weather_sens": "none"},
    ],
    "medical": [
        {"name": "Paracetamol 500mg (10 tabs)", "unit": "strip", "price": 30, "weather_sens": "none"},
        {"name": "Ibuprofen 400mg (10 tabs)", "unit": "strip", "price": 40, "weather_sens": "none"},
        {"name": "Cetirizine (10 tabs)", "unit": "strip", "price": 35, "weather_sens": "none"},
        {"name": "Azithromycin 500mg (3 tabs)", "unit": "strip", "price": 95, "weather_sens": "none"},
        {"name": "ORS Sachet", "unit": "sachet", "price": 20, "weather_sens": "hot"},
        {"name": "Vitamin C Tablets", "unit": "bottle", "price": 120, "weather_sens": "cold"},
        {"name": "Multivitamin Tablets", "unit": "bottle", "price": 180, "weather_sens": "none"},
        {"name": "Cough Syrup (100ml)", "unit": "bottle", "price": 95, "weather_sens": "cold"},
        {"name": "Antacid Syrup", "unit": "bottle", "price": 85, "weather_sens": "none"},
        {"name": "Pain Relief Spray", "unit": "bottle", "price": 220, "weather_sens": "none"},
        {"name": "Bandage Roll", "unit": "pack", "price": 50, "weather_sens": "none"},
        {"name": "Cotton Roll", "unit": "roll", "price": 40, "weather_sens": "none"},
        {"name": "Antiseptic Liquid (100ml)", "unit": "bottle", "price": 95, "weather_sens": "none"},
        {"name": "Hand Sanitizer (100ml)", "unit": "bottle", "price": 80, "weather_sens": "none"},
        {"name": "Face Mask (pack of 5)", "unit": "pack", "price": 50, "weather_sens": "none"},
        {"name": "Thermometer", "unit": "piece", "price": 250, "weather_sens": "none"},
        {"name": "Blood Pressure Monitor", "unit": "piece", "price": 1500, "weather_sens": "none"},
        {"name": "Glucometer Strips (10)", "unit": "pack", "price": 250, "weather_sens": "none"},
        {"name": "Pregnancy Test Kit", "unit": "piece", "price": 120, "weather_sens": "none"},
        {"name": "Eye Drops", "unit": "bottle", "price": 65, "weather_sens": "none"},
        {"name": "Ear Drops", "unit": "bottle", "price": 70, "weather_sens": "none"},
        {"name": "Digestive Tablets", "unit": "strip", "price": 45, "weather_sens": "none"},
        {"name": "Iron Tablets", "unit": "strip", "price": 85, "weather_sens": "none"},
        {"name": "Calcium Tablets", "unit": "strip", "price": 95, "weather_sens": "none"},
        {"name": "Baby Diapers (pack of 10)", "unit": "pack", "price": 220, "weather_sens": "none"},
        {"name": "Glucose Powder (500g)", "unit": "jar", "price": 90, "weather_sens": "hot"},
        {"name": "Electrolyte Powder", "unit": "pack", "price": 30, "weather_sens": "hot"},
    ],
    "bakery": [
        {"name": "Bread Loaf", "unit": "loaf", "price": 40, "weather_sens": "none"},
        {"name": "Brown Bread", "unit": "loaf", "price": 55, "weather_sens": "none"},
        {"name": "Pav Buns (6 pcs)", "unit": "pack", "price": 30, "weather_sens": "none"},
        {"name": "Veg Patties", "unit": "piece", "price": 25, "weather_sens": "rain"},
        {"name": "Chocolate Pastry", "unit": "piece", "price": 60, "weather_sens": "none"},
        {"name": "Butterscotch Pastry", "unit": "piece", "price": 65, "weather_sens": "none"},
        {"name": "Vanilla Cupcake", "unit": "piece", "price": 45, "weather_sens": "none"},
        {"name": "Red Velvet Cake (500g)", "unit": "cake", "price": 450, "weather_sens": "none"},
        {"name": "Chocolate Cake (1kg)", "unit": "cake", "price": 650, "weather_sens": "none"},
        {"name": "Butter Cookies (250g)", "unit": "pack", "price": 90, "weather_sens": "none"},
        {"name": "Chocolate Cookies (250g)", "unit": "pack", "price": 110, "weather_sens": "none"},
        {"name": "Toast Rusk (200g)", "unit": "pack", "price": 50, "weather_sens": "rain"},
        {"name": "Brownie", "unit": "piece", "price": 70, "weather_sens": "none"},
        {"name": "Croissant", "unit": "piece", "price": 55, "weather_sens": "none"},
        {"name": "Donut", "unit": "piece", "price": 40, "weather_sens": "none"},
        {"name": "Doughnut", "unit": "piece", "price": 45, "weather_sens": "none"},
        {"name": "Muffin", "unit": "piece", "price": 50, "weather_sens": "none"},
        {"name": "Cheese Sandwich", "unit": "piece", "price": 65, "weather_sens": "none"},
        {"name": "Veg Puff", "unit": "piece", "price": 30, "weather_sens": "rain"},
        {"name": "Pineapple Pastry", "unit": "piece", "price": 60, "weather_sens": "none"},
        {"name": "Ice Cream", "unit": "cup", "price": 80, "weather_sens": "hot"},
        {"name": "Waffles", "unit": "piece", "price": 70, "weather_sens": "none"},
        {"name": "Pancakes (pack)", "unit": "pack", "price": 80, "weather_sens": "none"},
        {"name": "Flour (1kg)", "unit": "kg", "price": 55, "weather_sens": "none"},
        {"name": "Baking Powder (50g)", "unit": "pack", "price": 35, "weather_sens": "none"},
        {"name": "Cocoa Powder (100g)", "unit": "pack", "price": 90, "weather_sens": "none"},
    ],
    "stationery": [
        {"name": "Ball Pen (Blue)", "unit": "piece", "price": 10, "weather_sens": "none"},
        {"name": "Ball Pen (Black)", "unit": "piece", "price": 10, "weather_sens": "none"},
        {"name": "Gel Pen", "unit": "piece", "price": 25, "weather_sens": "none"},
        {"name": "Pencil (HB)", "unit": "piece", "price": 5, "weather_sens": "none"},
        {"name": "Mechanical Pencil", "unit": "piece", "price": 35, "weather_sens": "none"},
        {"name": "Eraser", "unit": "piece", "price": 5, "weather_sens": "none"},
        {"name": "Sharpener", "unit": "piece", "price": 8, "weather_sens": "none"},
        {"name": "Ruler (15cm)", "unit": "piece", "price": 15, "weather_sens": "none"},
        {"name": "Geometry Box", "unit": "box", "price": 120, "weather_sens": "none"},
        {"name": "Notebook (100 pages)", "unit": "piece", "price": 40, "weather_sens": "none"},
        {"name": "Notebook (200 pages)", "unit": "piece", "price": 70, "weather_sens": "none"},
        {"name": "Drawing Book", "unit": "piece", "price": 55, "weather_sens": "none"},
        {"name": "Sketch Pens (12 colors)", "unit": "pack", "price": 80, "weather_sens": "none"},
        {"name": "Crayons (12 colors)", "unit": "pack", "price": 70, "weather_sens": "none"},
        {"name": "Watercolor Set", "unit": "set", "price": 150, "weather_sens": "none"},
        {"name": "Poster Colors", "unit": "set", "price": 180, "weather_sens": "none"},
        {"name": "Craft Paper Pack", "unit": "pack", "price": 50, "weather_sens": "none"},
        {"name": "Clay (500g)", "unit": "pack", "price": 90, "weather_sens": "none"},
        {"name": "Glue Stick", "unit": "piece", "price": 25, "weather_sens": "none"},
        {"name": "Fevicol (100g)", "unit": "bottle", "price": 45, "weather_sens": "none"},
        {"name": "Stapler", "unit": "piece", "price": 110, "weather_sens": "none"},
        {"name": "Stapler Pins", "unit": "box", "price": 20, "weather_sens": "none"},
        {"name": "File Folder", "unit": "piece", "price": 35, "weather_sens": "none"},
        {"name": "Chart Paper", "unit": "piece", "price": 20, "weather_sens": "none"},
        {"name": "Greeting Card", "unit": "piece", "price": 30, "weather_sens": "none"},
        {"name": "Wrapping Paper", "unit": "piece", "price": 25, "weather_sens": "none"},
    ],
    "electronics": [
        {"name": "USB Cable (Type-C)", "unit": "piece", "price": 180, "weather_sens": "none"},
        {"name": "USB Cable (Micro)", "unit": "piece", "price": 150, "weather_sens": "none"},
        {"name": "Charger Adapter (5V)", "unit": "piece", "price": 250, "weather_sens": "none"},
        {"name": "Fast Charger (18W)", "unit": "piece", "price": 450, "weather_sens": "none"},
        {"name": "Power Bank (10000mAh)", "unit": "piece", "price": 899, "weather_sens": "none"},
        {"name": "Earphones (wired)", "unit": "piece", "price": 250, "weather_sens": "none"},
        {"name": "Bluetooth Earphones", "unit": "piece", "price": 1299, "weather_sens": "none"},
        {"name": "Bluetooth Speaker", "unit": "piece", "price": 1499, "weather_sens": "none"},
        {"name": "Mobile Stand", "unit": "piece", "price": 150, "weather_sens": "none"},
        {"name": "OTG Cable", "unit": "piece", "price": 80, "weather_sens": "none"},
        {"name": "Memory Card (32GB)", "unit": "piece", "price": 450, "weather_sens": "none"},
        {"name": "Memory Card (64GB)", "unit": "piece", "price": 750, "weather_sens": "none"},
        {"name": "Pen Drive (32GB)", "unit": "piece", "price": 350, "weather_sens": "none"},
        {"name": "Pen Drive (64GB)", "unit": "piece", "price": 550, "weather_sens": "none"},
        {"name": "LED Bulb (9W)", "unit": "piece", "price": 90, "weather_sens": "none"},
        {"name": "LED Bulb (18W)", "unit": "piece", "price": 180, "weather_sens": "none"},
        {"name": "Extension Board (4 sockets)", "unit": "piece", "price": 280, "weather_sens": "none"},
        {"name": "Torch Light", "unit": "piece", "price": 200, "weather_sens": "none"},
        {"name": "Batteries (AA pack of 4)", "unit": "pack", "price": 60, "weather_sens": "none"},
        {"name": "Batteries (AAA pack of 4)", "unit": "pack", "price": 60, "weather_sens": "none"},
        {"name": "Mobile Screen Guard", "unit": "piece", "price": 120, "weather_sens": "none"},
        {"name": "Mobile Back Cover", "unit": "piece", "price": 200, "weather_sens": "none"},
        {"name": "Headphone Cushion", "unit": "piece", "price": 150, "weather_sens": "none"},
        {"name": "Phone Holder (car)", "unit": "piece", "price": 180, "weather_sens": "none"},
        {"name": "Wire Stripper", "unit": "piece", "price": 120, "weather_sens": "none"},
        {"name": "Small Screwdriver Set", "unit": "set", "price": 250, "weather_sens": "none"},
    ],
    "clothing": [
        {"name": "Men T-Shirt (M)", "unit": "piece", "price": 350, "weather_sens": "hot"},
        {"name": "Men T-Shirt (L)", "unit": "piece", "price": 350, "weather_sens": "hot"},
        {"name": "Men Shirt (M)", "unit": "piece", "price": 650, "weather_sens": "none"},
        {"name": "Men Shirt (L)", "unit": "piece", "price": 650, "weather_sens": "none"},
        {"name": "Men Jeans (32)", "unit": "piece", "price": 900, "weather_sens": "none"},
        {"name": "Men Jeans (34)", "unit": "piece", "price": 900, "weather_sens": "none"},
        {"name": "Men Trouser", "unit": "piece", "price": 750, "weather_sens": "none"},
        {"name": "Men Kurta", "unit": "piece", "price": 700, "weather_sens": "none"},
        {"name": "Women T-Shirt", "unit": "piece", "price": 300, "weather_sens": "hot"},
        {"name": "Women Top", "unit": "piece", "price": 450, "weather_sens": "none"},
        {"name": "Women Kurti", "unit": "piece", "price": 650, "weather_sens": "none"},
        {"name": "Women Saree (Cotton)", "unit": "piece", "price": 850, "weather_sens": "none"},
        {"name": "Women Saree (Silk)", "unit": "piece", "price": 2500, "weather_sens": "none"},
        {"name": "Women Leggings", "unit": "piece", "price": 250, "weather_sens": "none"},
        {"name": "Salwar Suit", "unit": "set", "price": 1200, "weather_sens": "none"},
        {"name": "Kids T-Shirt", "unit": "piece", "price": 200, "weather_sens": "hot"},
        {"name": "Kids Frock", "unit": "piece", "price": 350, "weather_sens": "none"},
        {"name": "Kids Shorts", "unit": "piece", "price": 250, "weather_sens": "hot"},
        {"name": "Socks (pair)", "unit": "pair", "price": 100, "weather_sens": "cold"},
        {"name": "Handkerchief", "unit": "piece", "price": 50, "weather_sens": "none"},
        {"name": "Towel (bath)", "unit": "piece", "price": 300, "weather_sens": "none"},
        {"name": "Towel (hand)", "unit": "piece", "price": 150, "weather_sens": "none"},
        {"name": "Raincoat", "unit": "piece", "price": 600, "weather_sens": "rain"},
        {"name": "Umbrella (folding)", "unit": "piece", "price": 350, "weather_sens": "rain"},
        {"name": "Winter Sweater", "unit": "piece", "price": 800, "weather_sens": "cold"},
        {"name": "Shawl", "unit": "piece", "price": 500, "weather_sens": "cold"},
    ],
    "other": [
        {"name": "Product A", "unit": "units", "price": 100, "weather_sens": "none"},
        {"name": "Product B", "unit": "units", "price": 200, "weather_sens": "none"},
        {"name": "Product C", "unit": "units", "price": 300, "weather_sens": "none"},
        {"name": "Product D", "unit": "units", "price": 400, "weather_sens": "none"},
        {"name": "Product E", "unit": "units", "price": 500, "weather_sens": "none"},
    ],
}


def get_weather(city_id="delhi"):
    city = CITIES.get(city_id, CITIES["delhi"])
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={city['lat']}&longitude={city['lon']}"
        f"&current=temperature_2m,weather_code,precipitation"
        f"&timezone=Asia/Kolkata"
    )
    try:
        r = requests.get(url, timeout=5)
        data = r.json()
        cur = data["current"]
        temp = cur["temperature_2m"]
        code = cur["weather_code"]

        if code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
            condition = "rain"
            label = "Rainy Weather"
            icon = "🌧️"
        elif code in [95, 96, 99]:
            condition = "storm"
            label = "Storm / Rain"
            icon = "⛈️"
        elif temp >= 38:
            condition = "hot"
            label = f"Very Hot ({temp}°C)"
            icon = "🔥"
        elif temp <= 15:
            condition = "cold"
            label = f"Cold ({temp}°C)"
            icon = "❄️"
        else:
            condition = "normal"
            label = f"Normal ({temp}°C)"
            icon = "☀️"

        return {
            "success": True,
            "city": city["name"],
            "temp": temp,
            "condition": condition,
            "label": label,
            "icon": icon,
        }
    except Exception:
        return {
            "success": False,
            "city": city["name"],
            "temp": None,
            "condition": "normal",
            "label": "Weather unavailable",
            "icon": "🌤️",
        }


def get_calendar_context():
    today = datetime.now()
    india_holidays = holidays.India(years=today.year)

    is_sunday = today.weekday() == 6
    is_saturday = today.weekday() == 5
    day_name = today.strftime("%A")
    today_holiday = india_holidays.get(today)

    upcoming = []
    for i in range(1, 8):
        d = today + timedelta(days=i)
        h = india_holidays.get(d)
        if h:
            upcoming.append(
                {
                    "date": d.strftime("%d %b"),
                    "day": d.strftime("%A"),
                    "name": h,
                    "days_away": i,
                }
            )

    return {
        "date": today.strftime("%d %b %Y"),
        "day": day_name,
        "is_sunday": is_sunday,
        "is_saturday": is_saturday,
        "holiday": today_holiday,
        "upcoming": upcoming,
    }


@app.route("/")
def index():
    if "username" in session:
        return redirect(url_for("dashboard_page"))
    return redirect(url_for("login_page"))


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/api/register", methods=["POST"])
def register():
    d = request.get_json()
    username = d.get("username", "").strip()
    password = d.get("password", "").strip()
    name = d.get("name", "").strip()
    store_name = d.get("store_name", "").strip() or f"{name or username}'s Store"
    email = d.get("email", "").strip()
    phone = d.get("phone", "").strip()
    business_type = d.get("business_type", "kirana").strip()
    dob = d.get("dob", "").strip()
    city = d.get("city", "delhi").strip().lower()

    if not username or not password or not name:
        return jsonify({"error": "Name, username and password are required"}), 400

    users = load_json(USER_FILE)
    if username in users:
        return jsonify({"error": "Username already exists"}), 400

    users[username] = {
        "password": password,
        "name": name,
        "store_name": store_name,
        "email": email,
        "phone": phone,
        "business_type": business_type,
        "dob": dob,
        "city": city,
    }
    save_json(USER_FILE, users)
    session["username"] = username

    udata = get_user_data(username)
    udata["city"] = city
    save_user_data(username, udata)

    return jsonify({"success": True})


@app.route("/api/login", methods=["POST"])
def login():
    d = request.get_json()
    username = d.get("username", "").strip()
    password = d.get("password", "").strip()
    users = load_json(USER_FILE)
    if username not in users or users[username]["password"] != password:
        return jsonify({"error": "Invalid username or password"}), 401
    session["username"] = username
    return jsonify({"success": True})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("username", None)
    return jsonify({"success": True})


@app.route("/dashboard")
def dashboard_page():
    if "username" not in session:
        return redirect(url_for("login_page"))
    return render_template("dashboard.html")


@app.route("/api/me", methods=["GET"])
def me():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    users = load_json(USER_FILE)
    u = users.get(session["username"], {})
    return jsonify(
        {
            "username": session["username"],
            "store_name": u.get("store_name", "My Store"),
            "name": u.get("name", ""),
            "business_type": u.get("business_type", "kirana"),
        }
    )


# ---------- Ready-made Catalog API ----------
@app.route("/api/catalog", methods=["GET"])
def catalog():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    users = load_json(USER_FILE)
    u = users.get(session["username"], {})
    btype = u.get("business_type", "kirana")
    items = CATALOGS.get(btype, CATALOGS["other"])
    return jsonify({"business_type": btype, "items": items})


# ---------- Products ----------
@app.route("/api/products", methods=["GET"])
def get_products():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    udata = get_user_data(session["username"])
    return jsonify({"products": udata["products"]})


@app.route("/api/products", methods=["POST"])
def add_product():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    d = request.get_json()
    name = d.get("name", "").strip()
    unit = d.get("unit", "units").strip() or "units"
    price = float(d.get("price", 0))
    stock = float(d.get("stock", 0))
    weather_sens = d.get("weather_sens", "none")

    if not name:
        return jsonify({"error": "Product name is required"}), 400

    udata = get_user_data(session["username"])
    pid = f"p{int(np.random.randint(100000, 999999))}"
    udata["products"].append(
        {
            "id": pid,
            "name": name,
            "unit": unit,
            "price": price,
            "stock": stock,
            "weather_sens": weather_sens,
            "sales": [],
        }
    )
    save_user_data(session["username"], udata)
    return jsonify({"success": True, "id": pid})


@app.route("/api/products/<pid>", methods=["DELETE"])
def delete_product(pid):
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    udata = get_user_data(session["username"])
    udata["products"] = [p for p in udata["products"] if p["id"] != pid]
    save_user_data(session["username"], udata)
    return jsonify({"success": True})


@app.route("/api/products/<pid>/sale", methods=["POST"])
def add_sale(pid):
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    d = request.get_json()
    qty = float(d.get("qty", 0))
    date_str = d.get("date") or datetime.now().strftime("%Y-%m-%d")

    udata = get_user_data(session["username"])
    for p in udata["products"]:
        if p["id"] == pid:
            found = False
            for s in p["sales"]:
                if s["date"] == date_str:
                    s["qty"] = qty
                    found = True
                    break
            if not found:
                p["sales"].append({"date": date_str, "qty": qty})
            save_user_data(session["username"], udata)
            return jsonify({"success": True})
    return jsonify({"error": "Product not found"}), 404


@app.route("/api/context", methods=["GET"])
def context():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    udata = get_user_data(session["username"])
    city_id = udata.get("city", "delhi")
    return jsonify(
        {"weather": get_weather(city_id), "calendar": get_calendar_context()}
    )


@app.route("/api/orders", methods=["POST"])
def orders():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    d = request.get_json()
    buffer_level = d.get("buffer", "balanced")
    z_map = {"low": 0.5, "balanced": 1.0, "high": 1.5}
    safety_z = z_map.get(buffer_level, 1.0)

    udata = get_user_data(session["username"])
    city_id = udata.get("city", "delhi")
    weather = get_weather(city_id)
    cal = get_calendar_context()

    results = []
    for p in udata["products"]:
        sales_entries = p.get("sales", [])
        if len(sales_entries) < 2:
            results.append(
                {
                    "id": p["id"],
                    "name": p["name"],
                    "unit": p["unit"],
                    "stock": p["stock"],
                    "price": p["price"],
                    "need_data": True,
                }
            )
            continue

        qtys = [s["qty"] for s in sales_entries]
        arr = np.array(qtys, dtype=float)
        forecast = float(np.mean(arr))
        sigma = float(np.std(arr))
        base_order = max(0.0, forecast + safety_z * sigma)

        cal_mult = 1.0
        cal_note = ""
        if cal["is_sunday"]:
            cal_mult = 1.20
            cal_note = "Sunday boost"
        elif cal["is_saturday"]:
            cal_mult = 1.10
            cal_note = "Saturday boost"
        if cal["holiday"]:
            cal_mult = 1.30
            cal_note = f"{cal['holiday']} today"

        w_mult = 1.0
        w_note = ""
        sens = p.get("weather_sens", "none")
        cond = weather.get("condition", "normal")
        if sens == "rain":
            if cond in ["rain", "storm"]:
                w_mult = 1.20
                w_note = "High demand in rain"
            else:
                w_mult = 0.95
                w_note = "No rain effect"
        elif sens == "hot":
            if cond == "hot":
                w_mult = 1.20
                w_note = "High demand in heat"
            else:
                w_mult = 0.95
                w_note = "No heat effect"
        elif sens == "cold":
            if cond == "cold":
                w_mult = 1.20
                w_note = "High demand in cold"
            else:
                w_mult = 0.95
                w_note = "No cold effect"

        final_order = base_order * cal_mult * w_mult

        stock_status = "ok"
        if p["stock"] < forecast * 0.5:
            stock_status = "critical"
        elif p["stock"] < forecast * 0.8:
            stock_status = "low"
        elif p["stock"] > forecast * 2:
            stock_status = "high"

        results.append(
            {
                "id": p["id"],
                "name": p["name"],
                "unit": p["unit"],
                "stock": p["stock"],
                "price": p["price"],
                "avg": round(forecast, 1),
                "sigma": round(sigma, 1),
                "base_order": round(base_order, 1),
                "final_order": round(final_order, 1),
                "order_value": round(final_order * p["price"], 0),
                "cal_note": cal_note,
                "weather_note": w_note,
                "stock_status": stock_status,
                "need_data": False,
            }
        )

    results.sort(key=lambda x: (x.get("final_order", 0) or 0), reverse=True)

    return jsonify(
        {
            "products": results,
            "buffer": buffer_level,
            "weather": weather,
            "calendar": cal,
        }
    )


# ---------- Bills / POS ----------
@app.route("/api/bills", methods=["GET"])
def get_bills():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    udata = get_user_data(session["username"])
    return jsonify({"bills": udata.get("bills", [])})


@app.route("/api/bills", methods=["POST"])
def create_bill():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    d = request.get_json()
    customer = (d.get("customer") or "Walk-in Customer").strip()
    items = d.get("items", [])
    discount_percent = float(d.get("discount_percent", 0))
    if not items:
        return jsonify({"error": "Add at least 1 item to the bill"}), 400

    udata = get_user_data(session["username"])
    products = udata["products"]
    bill_items = []
    subtotal = 0.0
    date_str = datetime.now().strftime("%Y-%m-%d")
    time_str = datetime.now().strftime("%H:%M")

    for it in items:
        pid = it.get("id")
        qty = float(it.get("qty", 0))
        if qty <= 0:
            continue
        prod = next((p for p in products if p["id"] == pid), None)
        if not prod:
            continue
        price = float(prod["price"])
        line_total = price * qty
        subtotal += line_total
        bill_items.append(
            {
                "id": pid,
                "name": prod["name"],
                "unit": prod["unit"],
                "qty": qty,
                "price": price,
                "line_total": round(line_total, 2),
            }
        )
        found = False
        for s in prod["sales"]:
            if s["date"] == date_str:
                s["qty"] = round(float(s["qty"]) + qty, 2)
                found = True
                break
        if not found:
            prod["sales"].append({"date": date_str, "qty": qty})

    if not bill_items:
        return jsonify({"error": "No valid items found"}), 400

    discount_percent = max(0, min(100, discount_percent))
    discount_amount = round(subtotal * discount_percent / 100, 2)
    final_total = round(subtotal - discount_amount, 2)

    bid = f"b{int(np.random.randint(100000, 999999))}"
    bill = {
        "id": bid,
        "customer": customer,
        "date": date_str,
        "time": time_str,
        "items": bill_items,
        "subtotal": round(subtotal, 2),
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "total": final_total,
    }

    if "bills" not in udata:
        udata["bills"] = []
    udata["bills"].append(bill)
    save_user_data(session["username"], udata)

    return jsonify({"success": True, "bill": bill})


@app.route("/api/bills/<bid>", methods=["DELETE"])
def delete_bill(bid):
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    udata = get_user_data(session["username"])
    bills = udata.get("bills", [])
    target = next((b for b in bills if b["id"] == bid), None)
    if not target:
        return jsonify({"error": "Bill not found"}), 404

    products = udata.get("products", [])
    for it in target.get("items", []):
        prod = next((p for p in products if p["id"] == it["id"]), None)
        if not prod:
            continue
        for s in prod.get("sales", []):
            if s["date"] == target["date"]:
                s["qty"] = round(max(0.0, float(s["qty"]) - float(it["qty"])), 2)
                break

    udata["bills"] = [b for b in bills if b["id"] != bid]
    save_user_data(session["username"], udata)
    return jsonify({"success": True})


# ---------- Revenue Forecast ----------
@app.route("/api/sales-predict", methods=["GET"])
def sales_predict():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    udata = get_user_data(session["username"])
    bills = udata.get("bills", [])
    products = udata.get("products", [])
    city_id = udata.get("city", "delhi")
    weather = get_weather(city_id)
    cal = get_calendar_context()

    today = datetime.now()
    last7 = [0.0] * 7
    for b in bills:
        try:
            bd = datetime.strptime(b["date"], "%Y-%m-%d")
            diff = (today - bd).days
            if 0 <= diff < 7:
                last7[6 - diff] += b["total"]
        except Exception:
            pass

    rev_days = [x for x in last7 if x > 0]
    if rev_days:
        avg_rev = sum(rev_days) / len(rev_days)
        sigma = (sum((x - avg_rev) ** 2 for x in rev_days) / len(rev_days)) ** 0.5
        predicted_today = avg_rev + 1.0 * sigma
    else:
        avg_rev = 0
        sigma = 0
        predicted_today = 0

    mult = 1.0
    if cal["is_sunday"]:
        mult = 1.20
    elif cal["is_saturday"]:
        mult = 1.10
    if cal["holiday"]:
        mult = 1.30

    product_rev = {}
    for b in bills:
        for it in b.get("items", []):
            pid = it["id"]
            if pid not in product_rev:
                product_rev[pid] = {"name": it["name"], "qty": 0, "revenue": 0}
            product_rev[pid]["qty"] += it["qty"]
            product_rev[pid]["revenue"] += it["line_total"]

    for p in products:
        pid = p["id"]
        total_qty = sum(s["qty"] for s in p.get("sales", []))
        total_rev = total_qty * p["price"]
        if pid not in product_rev:
            product_rev[pid] = {"name": p["name"], "qty": total_qty, "revenue": total_rev}
        else:
            product_rev[pid]["qty"] = max(product_rev[pid]["qty"], total_qty)
            product_rev[pid]["revenue"] = max(product_rev[pid]["revenue"], total_rev)

    product_rev_list = [{"id": pid, **v} for pid, v in product_rev.items()]
    product_rev_list.sort(key=lambda x: x["revenue"], reverse=True)

    return jsonify(
        {
            "avg_revenue": round(avg_rev, 0),
            "sigma": round(sigma, 0),
            "predicted_today": round(predicted_today * mult, 0),
            "last7_revenue": [round(x, 0) for x in last7],
            "weather": weather,
            "calendar": cal,
            "total_bills": len(bills),
            "total_revenue": round(sum(b["total"] for b in bills), 0),
            "total_discount_given": round(sum(b.get("discount_amount", 0) for b in bills), 0),
            "product_revenue": product_rev_list,
            "bills_count_today": sum(1 for b in bills if b["date"] == today.strftime("%Y-%m-%d")),
            "total_items_sold": sum(
                sum(s["qty"] for s in p.get("sales", [])) for p in products
            ),
        }
    )


# ---------- Product-wise Forecast (Analytics Tab) ----------
@app.route("/api/forecast-detail", methods=["GET"])
def forecast_detail():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    udata = get_user_data(session["username"])
    products = udata.get("products", [])
    city_id = udata.get("city", "delhi")
    weather = get_weather(city_id)
    cal = get_calendar_context()

    results = []
    for p in products:
        sales = p.get("sales", [])
        if len(sales) < 2:
            results.append(
                {
                    "id": p["id"],
                    "name": p["name"],
                    "unit": p["unit"],
                    "stock": p["stock"],
                    "price": p["price"],
                    "need_data": True,
                    "sales_history": sales,
                }
            )
            continue

        qtys = [s["qty"] for s in sales]
        arr = np.array(qtys, dtype=float)
        avg = float(np.mean(arr))
        sigma = float(np.std(arr))
        base = max(0.0, avg + 1.0 * sigma)

        cal_mult = 1.20 if cal["is_sunday"] else (1.10 if cal["is_saturday"] else 1.0)
        if cal["holiday"]:
            cal_mult = 1.30
        w_mult = 1.0
        sens = p.get("weather_sens", "none")
        cond = weather.get("condition", "normal")
        if sens == "rain" and cond in ["rain", "storm"]:
            w_mult = 1.20
        elif sens == "hot" and cond == "hot":
            w_mult = 1.20
        elif sens == "cold" and cond == "cold":
            w_mult = 1.20

        final_order = base * cal_mult * w_mult
        order_value = final_order * p["price"]

        if len(qtys) >= 3:
            first = sum(qtys[: len(qtys) // 2]) / (len(qtys) // 2)
            last = sum(qtys[len(qtys) // 2 :]) / (len(qtys) - len(qtys) // 2)
            if last > first * 1.1:
                trend = "up"
            elif last < first * 0.9:
                trend = "down"
            else:
                trend = "same"
        else:
            trend = "same"

        stock_status = "ok"
        if p["stock"] < avg * 0.5:
            stock_status = "critical"
        elif p["stock"] < avg * 0.8:
            stock_status = "low"
        elif p["stock"] > avg * 2:
            stock_status = "high"

        results.append(
            {
                "id": p["id"],
                "name": p["name"],
                "unit": p["unit"],
                "stock": p["stock"],
                "price": p["price"],
                "need_data": False,
                "avg": round(avg, 1),
                "sigma": round(sigma, 1),
                "final_order": round(final_order, 1),
                "order_value": round(order_value, 0),
                "trend": trend,
                "stock_status": stock_status,
                "sales_history": sales,
                "sales_count": len(sales),
            }
        )

    results.sort(key=lambda x: (x.get("order_value", 0) or 0), reverse=True)

    return jsonify(
        {
            "products": results,
            "weather": weather,
            "calendar": cal,
        }
    )


# ---------- Groq Chatbot ----------
@app.route("/api/chat", methods=["POST"])
def chat():
    if "username" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    user_msg = (data.get("message") or "").strip()
    if not user_msg:
        return jsonify({"reply": "Please type something 😅"})

    udata = get_user_data(session["username"])
    city_id = udata.get("city", "delhi")
    products = udata.get("products", [])
    bills = udata.get("bills", [])
    weather = get_weather(city_id)
    cal = get_calendar_context()

    product_lines = []
    for p in products:
        sales = p.get("sales", [])
        avg_txt = ""
        if len(sales) >= 2:
            qtys = [s["qty"] for s in sales]
            avg_txt = f", avg {sum(qtys)/len(qtys):.1f} {p['unit']}"
        product_lines.append(
            f"- {p['name']}: stock {p['stock']} {p['unit']}, price ₹{p['price']}, "
            f"entries {len(sales)}{avg_txt}"
        )
    product_text = "\n".join(product_lines) if product_lines else "No products added."

    order_lines = []
    stock_alerts = []
    total_order_value = 0
    for p in products:
        sales_entries = p.get("sales", [])
        if len(sales_entries) < 2:
            order_lines.append(f"- {p['name']}: insufficient data (need 2+ days sales)")
            continue
        qtys = [s["qty"] for s in sales_entries]
        arr = np.array(qtys, dtype=float)
        forecast = float(np.mean(arr))
        sigma = float(np.std(arr))
        base_order = max(0.0, forecast + 1.0 * sigma)
        cal_mult = 1.20 if cal["is_sunday"] else (1.10 if cal["is_saturday"] else 1.0)
        if cal["holiday"]:
            cal_mult = 1.30
        w_mult = 1.0
        sens = p.get("weather_sens", "none")
        cond = weather.get("condition", "normal")
        if sens == "rain" and cond in ["rain", "storm"]:
            w_mult = 1.20
        elif sens == "hot" and cond == "hot":
            w_mult = 1.20
        elif sens == "cold" and cond == "cold":
            w_mult = 1.20
        final_order = base_order * cal_mult * w_mult
        total_order_value += final_order * p["price"]
        order_lines.append(
            f"- {p['name']}: order {final_order:.1f} {p['unit']} "
            f"(avg {forecast:.1f}, stock {p['stock']} {p['unit']})"
        )
        if p["stock"] < forecast * 0.5:
            stock_alerts.append(f"🚨 {p['name']}: stock almost empty!")
        elif p["stock"] < forecast * 0.8:
            stock_alerts.append(f"⚠️ {p['name']}: low stock")

    order_text = "\n".join(order_lines) if order_lines else "No order data."
    alert_text = "\n".join(stock_alerts) if stock_alerts else "No urgent stock alerts."
    total_revenue = sum(b.get("total", 0) for b in bills)
    recent_bills = bills[-3:] if bills else []
    bill_text = "\n".join(
        f"- {b['customer']}: ₹{b['total']} ({b['date']})" for b in recent_bills
    ) or "No bills yet."

    system_prompt = f"""You are a smart and helpful inventory assistant named "Dukaan Assistant".
You help small shopkeepers. Always respond in simple English (with occasional Hinglish if helpful).
Keep answers short (max 6 lines), helpful and friendly.

Today's context:
- Day: {cal['day']}, {cal['date']}
- Festival: {cal['holiday'] or 'None'}
- Weather: {weather['label']} ({weather['temp']}°C) — {weather['city']}
- Upcoming festivals: {', '.join([u['name'] + ' (' + u['date'] + ')' for u in cal['upcoming'][:3]]) or 'None'}

User's products:
{product_text}

Today's recommended orders (EXACT numbers):
{order_text}

Total order value: ₹{total_order_value:.0f}

Stock alerts:
{alert_text}

Total revenue so far: ₹{total_revenue:.0f}
Recent bills:
{bill_text}

Rules:
1. "how much to order" / "order" → give EXACT order numbers from above. Don't explain formulas.
2. Any product stock → give exact number.
3. "how to add new product" → simple steps (NOT code). Example: "1) Open 'My Inventory' tab 2) Use the quick catalog OR fill in the form 3) Click 'Add Product'".
4. "how to increase sales" / "profit" → smart business advice based on data.
5. "how to delete old bill" → "Go to Recent Bills section, click 🗑️ next to the bill, confirm — bill will be deleted and sales will be adjusted."
6. "help" → 4-5 simple suggestions.
7. If product not in list → "This product is not in your list" or suggestions.
8. NEVER say "I don't know". Politely ask for clarification.
9. Never use code, JSON, or technical language.
10. Include weather + calendar reasoning (like "Sunday so stock more")."""

    try:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            return jsonify({"reply": "GROQ_API_KEY not set. Check .env file."})
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.5,
            max_tokens=400,
        )
        reply = completion.choices[0].message.content
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"reply": f"Could not connect to Groq: {str(e)}"})


if __name__ == "__main__":
    app.run(debug=True)