import os
import csv
import io
import requests
import ipaddress
import sqlite3
from flask_wtf.csrf import CSRFProtect

from flask import (
    Flask, render_template, request,
    redirect, session, jsonify , send_file
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import (
    get_connection,
    create_table,
    save_search_history,
    get_search_history,
    delete_search_history,
    clear_search_history
)


app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is not set!")

# SESSION SECURITY SETTINGS

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = True

# CSRF PROTECTION

csrf = CSRFProtect(app)

# Create database tables
create_table()


# LOGIN PAGE
@app.route("/")
def home():
    return render_template("login.html")


# REGISTER PAGE
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # INPUT VALIDATION

        if not name or not email or not password:
            return render_template(
                "register.html",
                error="All fields are required!"
            )

        if "@" not in email or "." not in email.split("@")[-1]:
            return render_template(
                "register.html",
                error="Please enter a valid email address!"
            )

        if len(name) > 100 or len(email) > 254:
            return render_template(
                "register.html",
                error="Name or email is too long!"
            )

        if password != confirm_password:
            return render_template(
                "register.html",
                error="Passwords do not match!"
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                error="Password must contain at least 8 characters!"
            )

        hashed_password = generate_password_hash(password)

        conn = get_connection()

        try:
            conn.execute(
                """INSERT INTO users (name, email, password)
                   VALUES (?, ?, ?)""",
                (name, email, hashed_password)
            )

            conn.commit()
            return redirect("/")

        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                error="Email already registered!"
            )

        finally:
            conn.close()

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return redirect("/")
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    # LOGIN INPUT VALIDATION

    if not email or not password:
        return render_template(
            "login.html",
            error="Email and password are required!"
        )

    if len(email) > 254 or len(password) > 256:
        return render_template(
            "login.html",
            error="Invalid email or password!"
        )

    conn = get_connection()

    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
    finally:
        conn.close()

    if user and check_password_hash(user["password"], password):

        session.clear()

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]

        return redirect("/dashboard")

    return render_template(
        "login.html",
        error="Invalid email or password!"
    )





# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/")

    conn = get_connection()

    # RECENT SEARCH HISTORY
    history = conn.execute("""
        SELECT id, ip, country, city, isp, created_at
        FROM search_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 20
    """, (session["user_id"],)).fetchall()

    # TOTAL SEARCHES
    total_searches = conn.execute("""
        SELECT COUNT(*)
        FROM search_history
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()[0]

    # UNIQUE IP ADDRESSES
    unique_ips = conn.execute("""
        SELECT COUNT(DISTINCT ip)
        FROM search_history
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()[0]

   
    # UNIQUE COUNTRIES
    countries_tracked = conn.execute("""
        SELECT COUNT(DISTINCT country)
        FROM search_history
        WHERE user_id = ?
        AND country IS NOT NULL
        AND country != ''
    """, (session["user_id"],)).fetchone()[0]

    # COUNTRY-WISE SEARCH ANALYTICS
    country_stats = conn.execute("""
        SELECT country, COUNT(*) AS total
        FROM search_history
        WHERE user_id = ?
        AND country IS NOT NULL
        AND country != ''
        GROUP BY country
        ORDER BY total DESC
    """, (session["user_id"],)).fetchall()

    country_stats = [dict(row) for row in country_stats]

        # MOST SEARCHED IP ADDRESS
    most_searched_ip = conn.execute("""
        SELECT ip, COUNT(*) AS total
        FROM search_history
        WHERE user_id = ?
        GROUP BY ip
        ORDER BY total DESC
        LIMIT 1
    """, (session["user_id"],)).fetchone()

    # MOST SEARCHED COUNTRY
    most_searched_country = conn.execute("""
        SELECT country, COUNT(*) AS total
        FROM search_history
        WHERE user_id = ?
        AND country IS NOT NULL
        AND country != ''
        GROUP BY country
        ORDER BY total DESC
        LIMIT 1
    """, (session["user_id"],)).fetchone()

    # LATEST SEARCH DATE
    latest_search = conn.execute("""
        SELECT created_at
        FROM search_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
    """, (session["user_id"],)).fetchone()

        # IP VERSION DISTRIBUTION
    ip_version_stats = conn.execute("""
        SELECT
            CASE
                WHEN instr(ip, ':') > 0 THEN 'IPv6'
                ELSE 'IPv4'
            END AS version,
            COUNT(*) AS total
        FROM search_history
        WHERE user_id = ?
        GROUP BY version
    """, (session["user_id"],)).fetchall()

    ip_version_stats = [dict(row) for row in ip_version_stats]

    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        history=history,
        total_searches=total_searches,
        unique_ips=unique_ips,
        countries_tracked=countries_tracked,
        country_stats=country_stats,
        ip_version_stats=ip_version_stats,
        most_searched_ip=most_searched_ip,
        most_searched_country=most_searched_country,
        latest_search=latest_search
    )

# LOGOUT
@app.route("/logout", methods=["POST"])
def logout():

    session.clear()
    return redirect("/")



# ADVANCED IP TRACKER API
@app.route("/api/track")
def track_ip():

    if "user_id" not in session:
        return jsonify({"error": "Please login first"}), 401

    ip = request.args.get("ip", "").strip()

    # VALIDATE IP ADDRESS
    try:
        address = ipaddress.ip_address(ip)

        if not address.is_global:
            return jsonify({
                "error": "Please enter a public IP address"
            }), 400

    except ValueError:
        return jsonify({"error": "Invalid IP address"}), 400

    # IP LOOKUP API
    try:
        response = requests.get(
            f"https://free.freeipapi.com/api/v1/json/{ip}",
            timeout=10
        )

        if response.status_code == 429:
            app.logger.warning(
                "FREEIPAPI RATE LIMIT: %s",
                response.text[:500]
            )
            return jsonify({
                "error": "IP lookup provider rate limit reached. Please try later."
            }), 429

        response.raise_for_status()
        data = response.json()

        if not data.get("ipAddress"):
            return jsonify({
                "error": "IP lookup failed"
            }), 400

        
        # EXTRACT API DETAILS
        country_code = data.get("countryCode")
        organization = data.get("asnOrganization")

        time_zones = data.get("timeZones") or []
        timezone = time_zones[0] if time_zones else None

        history_data = {
            "ip": data.get("ipAddress"),
            "country": data.get("countryName"),
            "city": data.get("cityName"),
            "region": data.get("regionName"),
            "isp": organization,
            "timezone": timezone
        }

        # SAVE SEARCH HISTORY
        save_search_history(
            session["user_id"],
            history_data
        )


        # SEND ADVANCED RESULTS
        return jsonify({
            "ip": data.get("ipAddress"),
            "ip_type": f"IPv{address.version}",

            "country": data.get("countryName"),
            "country_code": country_code,
            "country_flag": None,
            "flag_url": (
                f"https://flagcdn.com/w40/{country_code.lower()}.png"
                if country_code else None
            ),

            "continent": data.get("continent"),
            "city": data.get("cityName"),
            "region": data.get("regionName"),
            "postal": data.get("zipCode"),
            "capital": data.get("capital"),

            "isp": organization,
            "organization": organization,
            "asn": data.get("asn"),
            "domain": None,

            "timezone": timezone,
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude")
        })

    except requests.RequestException as error:
        app.logger.error(
            "IP lookup request failed: %s", error
        )
        return jsonify({
            "error": "Unable to contact IP lookup service"
        }), 502

    
# DELETE ONE SEARCH HISTORY RECORD
@app.route("/history/delete/<int:history_id>", methods=["POST"])
def delete_history(history_id):

    if "user_id" not in session:
        return redirect("/")

    delete_search_history(history_id, session["user_id"])

    return redirect("/dashboard#history")


# CLEAR ALL SEARCH HISTORY
@app.route("/history/clear", methods=["POST"])
def clear_history():

    if "user_id" not in session:
        return redirect("/")

    clear_search_history(session["user_id"])

    return redirect("/dashboard#history")

    
# EXPORT SEARCH HISTORY TO CSV
@app.route("/history/export")
def export_history():

    if "user_id" not in session:
        return redirect("/")

    conn = get_connection()

    history = conn.execute("""
        SELECT ip, country, city, region, isp, timezone, created_at
        FROM search_history
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "IP Address",
        "Country",
        "City",
        "Region",
        "ISP",
        "Timezone",
        "Date & Time"
    ])

    for item in history:
        writer.writerow([
            item["ip"],
            item["country"],
            item["city"],
            item["region"],
            item["isp"],
            item["timezone"],
            item["created_at"]
        ])

    memory_file = io.BytesIO()
    memory_file.write(output.getvalue().encode("utf-8-sig"))
    memory_file.seek(0)

    return send_file(
        memory_file,
        mimetype="text/csv",
        as_attachment=True,
        download_name="IP_Search_History.csv"
    )


if __name__ == "__main__":
    app.run(debug=False)
