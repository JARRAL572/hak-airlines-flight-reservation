import os
import pandas as pd
import streamlit as st
import mysql.connector

def cfg(key, default=""):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)

CFG = dict(
    host=cfg("DB_HOST", "localhost"),
    port=int(cfg("DB_PORT", "3306")),
    user=cfg("DB_USER", "root"),
    password=cfg("DB_PASSWORD", ""),
    database=cfg("DB_NAME", "flight_db"),
)
if cfg("DB_SSL_CA", ""):
    CFG["ssl_ca"] = cfg("DB_SSL_CA")

def run(sql, params=()):
    """Run a query or CALL; return the result rows as a DataFrame."""
    con = mysql.connector.connect(**CFG)
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall() if cur.with_rows else []
        while cur.nextset():
            pass
        con.commit()
        return pd.DataFrame(rows)
    finally:
        con.close()

def act(sql, params, ok):
    try:
        df = run(sql, params)
        st.success(ok)
        if not df.empty:
            st.dataframe(df, hide_index=True)
    except mysql.connector.Error as e:
        st.error(e.msg)

def show(df):
    if df.empty:
        st.info("No records found.")
    else:
        st.dataframe(df, hide_index=True)

st.set_page_config(page_title="HAK Airlines", page_icon="✈️", layout="wide")
st.title("✈️ Flight Reservation System")
st.caption("HAK Airlines | DBMS Course Project | MySQL + Python")
menu = st.sidebar.selectbox("Main Menu", ["Search & Book", "My Bookings", "Admin", "Reports"])

try:
    airports = run("SELECT airport_code FROM airports ORDER BY 1")["airport_code"].tolist()
except mysql.connector.Error as e:
    st.error(f"Database connection failed: {e.msg}")
    st.stop()

if menu == "Search & Book":
    c1, c2 = st.columns(2)
    src = c1.selectbox("From", airports, index=airports.index("KHI"))
    dst = c2.selectbox("To", airports, index=airports.index("LHE"))
    flights = run("CALL sp_search_flights(%s,%s)", (src, dst))
    show(flights)
    if not flights.empty:
        with st.form("book"):
            fid = st.selectbox("Flight", flights["flight_id"].tolist(),
                format_func=lambda i: flights.set_index("flight_id").loc[i, "flight_number"])
            a, b = st.columns(2)
            first, last = a.text_input("First name"), b.text_input("Last name")
            email, phone = a.text_input("Email"), b.text_input("Phone")
            passport = a.text_input("Passport number")
            dob = b.date_input("Date of birth", value=pd.Timestamp("2004-01-01"),
                               min_value=pd.Timestamp("1930-01-01"), max_value=pd.Timestamp.today())
            seat = a.text_input("Seat (e.g. 14C)")
            cls = b.selectbox("Class", ["Economy", "Business", "First"])
            method = a.selectbox("Payment method", ["Credit Card", "Debit Card", "Cash"])
            if st.form_submit_button("Book & Pay"):
                if not all([first, last, email, passport, seat]):
                    st.warning("Please fill all required fields.")
                else:
                    act("CALL sp_book_ticket(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (first, last, email, phone, passport.strip().upper(), dob, int(fid), seat.strip(), cls, method),
                        "Booking confirmed!")

elif menu == "My Bookings":
    passport = st.text_input("Passport number", "PA123456").strip().upper()
    mine = run("""SELECT t.booking_id, t.ticket_id, f.flight_number, f.departure_datetime, f.status AS flight,
        t.seat_number, t.travel_class, t.price, b.total_amount, b.status AS booking,
        (SELECT COALESCE(SUM(amount),0) FROM payments x WHERE x.booking_id=b.booking_id AND x.status='Pending') AS due
        FROM tickets t JOIN passengers p USING(passenger_id) JOIN flights f USING(flight_id)
        JOIN bookings b USING(booking_id) WHERE p.passport_number=%s""", (passport,))
    show(mine)
    if not mine.empty:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("Add baggage")
            tid = st.selectbox("Ticket ID", mine["ticket_id"].tolist())
            kg = st.number_input("Weight (kg)", 0.5, 50.0, 15.0)
            kind = st.selectbox("Type", ["Checked", "Carry-on"])
            if st.button("Add"):
                act("CALL sp_add_baggage(%s,%s,%s)", (int(tid), kg, kind), "Baggage added. Extra fee:")
        with c2:
            st.subheader("Pay dues")
            bid = st.selectbox("Booking ID", mine["booking_id"].unique().tolist(), key="pay")
            if st.button("Pay"):
                act("CALL sp_pay_pending(%s)", (int(bid),), "Payment recorded.")
        with c3:
            st.subheader("Cancel booking")
            cid = st.selectbox("Booking ID", mine["booking_id"].unique().tolist(), key="cancel")
            if st.button("Cancel"):
                act("CALL sp_cancel_booking(%s)", (int(cid),), "Booking cancelled and refunded.")

elif menu == "Admin":
    if st.text_input("Admin password", type="password") != cfg("ADMIN_PASSWORD", "admin123"):
        st.stop()
    flights = run("SELECT * FROM v_flight_details")
    show(flights)
    labels = dict(zip(flights["flight_id"], flights["flight_number"]))
    t1, t2, t3 = st.tabs(["Flight status", "Add flight", "Crew assignment"])
    with t1:
        fid = st.selectbox("Flight", list(labels), format_func=labels.get)
        status = st.selectbox("New status", ["Scheduled", "Delayed", "Departed", "Arrived", "Cancelled"])
        if st.button("Update"):
            act("UPDATE flights SET status=%s WHERE flight_id=%s", (status, int(fid)), "Status updated.")
    with t2:
        planes = run("SELECT aircraft_id, airline_id, CONCAT(tail_number,' - ',model) AS label FROM aircrafts")
        with st.form("flight"):
            num = st.text_input("Flight number")
            plane = st.selectbox("Aircraft", planes.index, format_func=lambda i: planes.label[i])
            src = st.selectbox("From", airports)
            dst = st.selectbox("To", airports, index=1)
            day = st.date_input("Date")
            dep, arr = st.time_input("Departure"), st.time_input("Arrival")
            price = st.number_input("Base price (PKR)", 1000, 500000, 9000)
            if st.form_submit_button("Add flight"):
                start = pd.Timestamp.combine(day, dep)
                end = pd.Timestamp.combine(day, arr)
                if end <= start:
                    end += pd.Timedelta(days=1)
                act("""INSERT INTO flights(flight_number,airline_id,departure_airport_code,arrival_airport_code,
                    departure_datetime,arrival_datetime,aircraft_id,base_price) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (num, int(planes.airline_id[plane]), src, dst, start.to_pydatetime(), end.to_pydatetime(),
                     int(planes.aircraft_id[plane]), price), "Flight added.")
    with t3:
        crew = run("SELECT crew_id, CONCAT(name,' (',role,')') AS label FROM crew_members")
        names = dict(zip(crew.crew_id, crew.label))
        f2 = st.selectbox("Flight ", list(labels), format_func=labels.get)
        c = st.selectbox("Crew member", list(names), format_func=names.get)
        if st.button("Assign"):
            act("CALL sp_assign_crew(%s,%s)", (int(f2), int(c)), "Crew assigned.")
        show(run("""SELECT f.flight_number, c.name, c.role FROM crew_assignments a
            JOIN flights f USING(flight_id) JOIN crew_members c USING(crew_id)"""))

else:
    st.subheader("Revenue per flight")
    rev = run("SELECT flight_number, tickets_sold, ticket_revenue FROM v_revenue")
    show(rev)
    st.bar_chart(rev.astype({"ticket_revenue": float}), x="flight_number", y="ticket_revenue")
    st.subheader("Bookings per class")
    show(run("""SELECT travel_class, COUNT(*) AS total, SUM(price) AS revenue FROM tickets
        WHERE status='Active' GROUP BY travel_class HAVING COUNT(*)>0"""))
    st.subheader("Passenger manifest")
    show(run("SELECT flight_number, seat_number, travel_class, passenger, passport_number FROM v_passenger_manifest"))
    st.subheader("Available seats")
    show(run("SELECT flight_number, from_code, to_code, seats_left FROM v_flight_details"))
