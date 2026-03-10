from flask import Flask, render_template, request, redirect, session, url_for, flash
import mysql.connector
import random
import os
from twilio.rest import Client  # Twilio import

app = Flask(__name__)
app.secret_key = "secretkey"

UPLOAD_FOLDER = os.path.join(app.root_path, 'static','uploads')
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ---------------- MySQL Connection ----------------
mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="matrimony"
)

# ---------------- Twilio Credentials ----------------
account_sid = "AC63963ac3f31d8fef75c3921e2c4254d8"
auth_token = "c82fdc3a72b359e79717967004b02a53"
twilio_number = "+15755773492"  # Your Twilio phone number
client = Client(account_sid, auth_token)

# ---------------- Routes ----------------

# ---------- Admin-Panel ----------

# Admin Login
@app.route('/adminlogin', methods=['GET','POST'])
def adminlogin():

    if request.method == "POST":

        username = request.form.get('username')
        password = request.form.get('password')

        if username == "admin" and password == "admin@9296":
            session['username'] = 'admin'
            return redirect(url_for('dashboard'))
        else:
            return render_template("admin/adminlogin.html",message="Invalid username or password")

    return render_template("admin/adminlogin.html")


# Admin Dashboard
@app.route('/dashboard')
def dashboard():

    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor()

    # Total users
    cursor.execute("SELECT COUNT(*) FROM registration")
    total_users = cursor.fetchone()[0]

    # Total groom
    cursor.execute("SELECT COUNT(*) FROM registration WHERE gender='Male'")
    total_groom = cursor.fetchone()[0]

    # Total bride
    cursor.execute("SELECT COUNT(*) FROM registration WHERE gender='Female'")
    total_bride = cursor.fetchone()[0]

    # Total contact messages
    cursor.execute("SELECT COUNT(*) FROM contact")
    total_contact = cursor.fetchone()[0]

    cursor.close()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_groom=total_groom,
        total_bride=total_bride,
        total_contact=total_contact
    )

@app.route('/admin_registrations')
def admin_registrations():

    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration")
    users = cursor.fetchall()
    cursor.close()

    return render_template("admin/registrations.html", users=users)

@app.route("/delete_user/<int:id>")
def delete_user(id):

    cursor = mydb.cursor()
    cursor.execute("DELETE FROM registration WHERE id=%s", (id,))
    mydb.commit()

    return redirect(url_for("admin_registrations"))

@app.route('/admin_groom')
def admin_groom():
    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration WHERE gender='Male'")
    grooms = cursor.fetchall()
    cursor.close()

    return render_template("admin/groom.html", users=grooms)

@app.route('/admin_bride')
def admin_bride():
    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration WHERE gender='Female'")
    brides = cursor.fetchall()
    cursor.close()

    return render_template("admin/bride.html", users=brides)

@app.route('/admin_contacts')
def admin_contacts():
    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM contact")
    contacts = cursor.fetchall()
    cursor.close()

    return render_template("admin/contacts.html", contacts=contacts)

@app.route("/delete_contact/<int:id>")
def delete_contact(id):
    if 'username' not in session or session['username'] != 'admin':
        return redirect(url_for('adminlogin'))

    cursor = mydb.cursor()
    cursor.execute("DELETE FROM contact WHERE id=%s", (id,))
    mydb.commit()
    cursor.close()

    return redirect(url_for("admin_contacts"))

# Login page
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        ID = request.form.get('ID')
        phone = request.form.get('phone')

        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="matrimony"
        )
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM registration WHERE ID=%s AND phone=%s", (ID, phone))
        user = cursor.fetchone()

        if not user:
            cursor.close()
            conn.close()
            return render_template("user/home.html", message="Invalid ID or Phone")

        otp = str(random.randint(100000, 999999))
        session['otp_dict'] = session.get('otp_dict', {})
        session['otp_dict'][phone] = otp
        session['phone'] = phone  # store phone for verify page

        try:
            client.messages.create(
                body=f"Hello {user['name']}, your OTP is {otp}",
                from_=twilio_number,
                to=phone
            )
        except Exception as e:
            print("error sending OTP:",e)
            cursor.close()
            conn.close()
            return render_template("user/homepage.html", message=f"OTP sending failed: {e}")

        cursor.close()
        conn.close()
        return redirect(url_for('verify'))

    return render_template("user/home.html")


# OTP Verification page
@app.route('/verify', methods=['GET', 'POST'])
def verify():
    if request.method == 'POST':
        user_otp = request.form.get('otp')
        phone = request.form.get('phone')

        otp_dict = session.get('otp_dict', {})

        if phone in otp_dict and user_otp == otp_dict[phone]:
            session['logged_in'] = True
            otp_dict.pop(phone)
            session['otp_dict'] = otp_dict
            return redirect(url_for('homePage'))
        else:
            return render_template("user/verify.html", message="Invalid OTP", phone=phone)

    phone = session.get('phone','')
    return render_template("user/verify.html", phone=phone)

# Home page after login
@app.route('/homePage')
def homePage():
    if session.get('logged_in'):
        return render_template("user/homePage.html")
    else:
        return redirect(url_for('login'))


# ---------------- Registration ----------------
@app.route('/register')
def register():
    return render_template("user/registration.html")

@app.route('/save_registration', methods=['POST'])
def save_registration():
    ID = request.form.get('ID')
    name = request.form.get('name')
    DOB = request.form.get('date')
    gender = request.form.get('gender')
    Status = request.form.get('martial_status')
    Caste = request.form.get('caste')
    phone = request.form.get('phone')

    photo = request.files['pic']
    if photo and photo.filename != "":
        filename = photo.filename.replace(" ", "_")
        upload_path = os.path.join(app.root_path, 'static', 'uploads', filename)
        photo.save(upload_path)
    else:
        filename = None  # or "default.jpg"

    Edu = request.form.get('education')
    Occup = request.form.get('occupation')
    add = request.form.get('address')
    email = request.form.get('email')
    expcaste = request.form.get('exp_caste')
    expoccup = request.form.get('exp_occup')
    age = request.form.get('age_diff')

    cursor = mydb.cursor()
    cursor.execute(
        """INSERT INTO registration 
        (ID,name,date,gender,martial_status,caste,phone,pic,education,occupation,address,email,exp_caste,exp_occup,age_diff) 
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (ID,name,DOB,gender,Status,Caste,phone,filename,Edu,Occup,add,email,expcaste,expoccup,age,)
    )
    mydb.commit()
    cursor.close()

    return redirect(url_for('homePage'))
# ---------------- Groom ----------------
@app.route('/Groom')
def groom():
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT ID,name,pic FROM registration WHERE gender='Male'")
    Male = cursor.fetchall()
    cursor.close()
    return render_template("user/Groom.html", Male=Male)

@app.route('/Groom1')
def groom1():
    return render_template("user/Groom1.html")

@app.route("/groom_profile/<int:id>")
def groom_profile(id):
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration WHERE ID=%s", (id,))
    groom = cursor.fetchone()
    cursor.close()
    return render_template("user/groom_profile.html", groom=groom)

@app.route("/delete_profile/<int:id>")
def delete_profile(id):
    cursor = mydb.cursor(dictionary=True)

    # Fetch profile to get gender and image filename
    cursor.execute("SELECT pic, gender FROM registration WHERE ID=%s", (id,))
    record = cursor.fetchone()

    if record:
        filename = record['pic']
        gender = record['gender']

        # Delete the database record
        cursor.execute("DELETE FROM registration WHERE ID=%s", (id,))
        mydb.commit()

        # Delete the uploaded image file
        if filename:
            file_path = os.path.join(app.root_path, 'static', 'uploads', filename)
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"Deleted image: {filename}")

    cursor.close()

    # Redirect to Groom or Bride page based on gender
    if record and gender.lower() == "Male":
        return redirect("/Groom")
    else:
        return redirect("/Bride")

@app.route('/Bride')
def bride():
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT ID,name,pic FROM registration WHERE gender='Female'")
    Female = cursor.fetchall()
    cursor.close()
    return render_template("user/Bride.html",Female=Female)

@app.route('/bride1')
def bride1():
    return render_template("user/bride1.html")

@app.route("/bride_profile/<int:id>")
def bride_profile(id):
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration WHERE ID=%s",(id,))
    bride=cursor.fetchone()
    cursor.close()
    return render_template("user/bride_profile.html",bride=bride)

@app.route("/Search")
def search():
    return render_template("user/Search.html")

@app.route("/search_results", methods=["POST"])
def search_results():
    gender = request.form.get("gender")
    caste = request.form.get("caste")
    occupation = request.form.get("occupation")
    age_diff = request.form.get("age_diff")

    cursor = mydb.cursor(dictionary=True)

    query = "SELECT * FROM registration WHERE 1=1"
    values = []

    if gender and gender.strip() !="":
        query += " AND gender = %s"
        values.append(gender)

    if caste and caste.strip() !="":
        query += " AND caste LIKE %s"
        values.append("%" + caste + "%")

    if occupation and occupation.strip() !="":
        query += " AND occupation LIKE %s"
        values.append("%" + occupation + "%")

    if age_diff and age_diff.strip() !="":
        query += " AND age_diff <= %s"
        values.append(int(age_diff))

    print("Query:",query)
    print("Values:",values)

    cursor.execute(query, tuple(values))
    results = cursor.fetchall()
    cursor.close()

    return render_template("user/search_results.html", results=results)

# ---------------- Common Profile Page ----------------
@app.route("/view_profile/<int:id>")
def view_profile(id):

    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT * FROM registration WHERE ID = %s", (id,))
    user = cursor.fetchone()
    cursor.close()

    if user:
        return render_template("user/view_profile.html", user=user)
    else:
        return "Profile not found", 404
# ---------------- Contact ----------------
@app.route('/Contactus')
def contact():
    return render_template("user/Contactus.html")

@app.route('/save_contact', methods=["POST"])
def save_contact():
    ID = request.form['ID']
    name = request.form['name']
    email = request.form['email']
    subject = request.form['subject']
    message = request.form['message']

    cursor = mydb.cursor()
    cursor.execute(
        "INSERT INTO contact (ID,name,email,subject,message) VALUES (%s,%s,%s,%s,%s)",
        (ID,name,email,subject,message)
    )
    mydb.commit()

    return redirect("/contact_success")

@app.route("/contact_success")
def contact_success():
    return render_template("user/contact_success.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)