import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session
import requests
import joblib

app = Flask(__name__)
app.secret_key = "smart_agriculture_secret"


model = joblib.load("crop_model.pkl")

@app.route("/", methods=["GET", "POST"])
def index():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    # 🔁 PAGE REFRESH (GET)
    if request.method == "GET":
        session.pop("crop", None)   # refresh pe sab clear
        return render_template(
            "index.html",
            username=session.get("username")
        )

    # 📤 FORM SUBMIT (POST)
    try:
        form = {
            "N": request.form["N"],
            "P": request.form["P"],
            "K": request.form["K"],
            "temperature": request.form["temperature"],
            "humidity": request.form["humidity"],
            "ph": request.form["ph"],
            "rainfall": request.form["rainfall"],
        }

        prediction = model.predict([[
            float(form["N"]),
            float(form["P"]),
            float(form["K"]),
            float(form["temperature"]),
            float(form["humidity"]),
            float(form["ph"]),
            float(form["rainfall"])
        ]])

        session["crop"] = prediction[0]

        return render_template(
            "index.html",
            crop=session["crop"],
            form=form,                 # 👈 inputs preserved
            username=session.get("username")
        )

    except ValueError as e:
        return render_template(
            "index.html",
            error=str(e),
            form=request.form,
            username=session.get("username")
        )





@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["logged_in"] = True
            session["username"] = username   # 🔥 THIS LINE
            return redirect(url_for("index"))
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

@app.route("/fertilizer")
def fertilizer_page():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    crop = session.get("crop")
    if not crop:
        return redirect(url_for("index"))

    API_KEY = os.getenv("OPENWEATHER_API_KEY")
    CITY = "Delhi,IN"

    url = f"https://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"
    response = requests.get(url).json()

    print("WEATHER API RESPONSE:", response)

    if response.get("cod") != 200:
        return render_template(
            "fertilizer.html",
            crop=crop,
            weather="Weather data not available",
            temp="N/A",
            humidity="N/A",
            fertilizer="General NPK",
            quantity="N/A"
        )

    temp = response["main"]["temp"]
    humidity = response["main"]["humidity"]
    weather = response["weather"][0]["description"]

    base_quantity = 50
    if humidity > 80:
        base_quantity -= 10
    if temp > 35:
        base_quantity += 5

    fertilizer_map = {
        "rice": "Urea + DAP",
        "wheat": "NPK 10:26:26",
        "maize": "Urea + SSP",
        "muskmelon": "DAP + Potash",
        "mothbeans": "DAP + SSP"
    }

    fertilizer = fertilizer_map.get(crop.lower(), "General NPK")

    return render_template(
        "fertilizer.html",
        crop=crop,
        weather=weather,
        temp=temp,
        humidity=humidity,
        fertilizer=fertilizer,
        quantity=base_quantity
    )



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)


