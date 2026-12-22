import base64
import os
from pathlib import Path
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

# Presentation theme palette
NAVY = "#091E42"
BLUE = "#0B4F9E"
GOLD = "#F0AB00"
BG = "#F5F7FB"
SOFT_BLUE = "#E8EEF8"
BORDER = "#CBD5E1"
TEXT = "#1E293B"
MUTED = "#64748B"

LOGO_PATH = Path(__file__).parent / "logo.png"

def logo_data_uri():
    if LOGO_PATH.exists():
        b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return ""

def apply_theme():
    logo_uri = logo_data_uri()
    st.markdown(f"""
    <style>
      /* App background and typography */
      .stApp {{
        background-color: {BG};
        color: {TEXT};
        font-family: "Segoe UI", "Calibri", system-ui, -apple-system, sans-serif;
      }}
      .block-container {{
        padding-top: 1.2rem;
        padding-bottom: 1.8rem;
        padding-left: 1.8rem;
        padding-right: 1.8rem;
        max-width: 100%;
      }}

      /* Subtle top bar & hide default deploy chrome */
      header[data-testid="stHeader"] {{
        background: transparent;
      }}
      #MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"] {{
        display: none !important;
      }}

      /* Deep navy sidebar matching PPT slides */
      section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {NAVY} 0%, #0D2958 65%, {BLUE} 100%);
        border-right: 4px solid {GOLD};
        min-width: 245px !important;
        max-width: 245px !important;
        width: 245px !important;
      }}
      section[data-testid="stSidebar"] * {{
        color: #FFFFFF;
      }}
      section[data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p {{
        color: {GOLD} !important;
        font-weight: 700 !important;
        font-size: 0.78rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}
      section[data-testid="stSidebar"] .react-aria-ComboBox [role="group"],
      section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
        background-color: #FFFFFF !important;
        border: 2px solid {GOLD} !important;
        border-radius: 8px !important;
      }}
      section[data-testid="stSidebar"] .react-aria-ComboBox input,
      section[data-testid="stSidebar"] div[data-baseweb="select"] * {{
        color: {NAVY} !important;
        -webkit-text-fill-color: {NAVY} !important;
        font-weight: 700 !important;
        background-color: transparent !important;
      }}
      section[data-testid="stSidebar"] .react-aria-ComboBox button,
      section[data-testid="stSidebar"] .react-aria-ComboBox svg,
      section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{
        fill: {NAVY} !important;
        color: {NAVY} !important;
      }}
      [data-testid="stSidebarCollapseButton"] svg,
      [data-testid="collapsedControl"] svg {{
        fill: {NAVY} !important;
      }}
      section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg {{
        fill: #FFFFFF !important;
      }}
      .sidebar-brand {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 4px 0 14px 0;
        border-bottom: 1px solid rgba(240, 171, 0, 0.45);
        margin-bottom: 16px;
      }}
      .sidebar-brand img {{
        width: 46px;
        height: 46px;
        border-radius: 10px;
        border: 2px solid {GOLD};
        background: {NAVY};
      }}
      .sidebar-brand-title {{
        font-size: 1.08rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        line-height: 1.15;
        color: #FFFFFF;
      }}
      .sidebar-brand-sub {{
        font-size: 0.72rem;
        color: #CBD5E1 !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        margin-top: 2px;
      }}
      .sidebar-footer {{
        margin-top: 1.6rem;
        padding: 12px 14px;
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.08);
        border-left: 3px solid {GOLD};
        font-size: 0.78rem;
        line-height: 1.45;
      }}
      .sidebar-footer span {{
        color: {GOLD} !important;
        font-weight: 700;
      }}

      /* Hero banner */
      .hak-hero {{
        background: linear-gradient(115deg, {NAVY} 0%, #0D2D64 55%, {BLUE} 100%);
        border-bottom: 4px solid {GOLD};
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        box-shadow: 0 6px 18px rgba(9, 30, 66, 0.14);
      }}
      .hak-hero-left {{
        display: flex;
        align-items: center;
        gap: 16px;
      }}
      .hak-hero-logo {{
        width: 54px;
        height: 54px;
        border-radius: 12px;
        border: 2px solid {GOLD};
        flex-shrink: 0;
      }}
      .hak-eyebrow {{
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: {GOLD};
        margin-bottom: 2px;
      }}
      .hak-title {{
        font-size: 1.65rem;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
        line-height: 1.15;
      }}
      .hak-subtitle {{
        font-size: 0.86rem;
        color: #DBEAFE;
        margin-top: 3px;
      }}
      .hak-badge {{
        background: {GOLD};
        color: {NAVY};
        font-size: 0.75rem;
        font-weight: 800;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        padding: 6px 14px;
        border-radius: 999px;
        white-space: nowrap;
      }}

      /* Section titles with gold accent bar */
      .hak-section {{
        font-size: 1.05rem;
        font-weight: 700;
        color: {NAVY};
        border-left: 4px solid {GOLD};
        padding: 2px 0 2px 10px;
        margin: 14px 0 8px 0;
      }}
      h2, h3 {{
        color: {NAVY} !important;
        border-left: 4px solid {GOLD};
        padding-left: 10px !important;
        font-weight: 700 !important;
      }}

      /* White cards for forms & bordered containers */
      [data-testid="stForm"],
      div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: #FFFFFF;
        border: 1px solid {BORDER} !important;
        border-top: 3px solid {BLUE} !important;
        border-radius: 12px !important;
        padding: 16px 18px !important;
        box-shadow: 0 3px 10px rgba(9, 30, 66, 0.05);
      }}

      /* Metric cards */
      [data-testid="stMetric"] {{
        background: #FFFFFF;
        border: 1px solid {BORDER};
        border-top: 3px solid {GOLD};
        border-radius: 10px;
        padding: 10px 14px;
        box-shadow: 0 2px 8px rgba(9, 30, 66, 0.05);
      }}
      [data-testid="stMetricLabel"] {{
        color: {MUTED} !important;
        font-weight: 600;
      }}
      [data-testid="stMetricValue"] {{
        color: {NAVY} !important;
        font-weight: 800;
      }}

      /* Buttons */
      .stButton > button,
      [data-testid="stFormSubmitButton"] > button {{
        background: linear-gradient(135deg, {BLUE} 0%, {NAVY} 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-bottom: 3px solid {GOLD} !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        padding: 0.45rem 1.2rem !important;
        transition: transform 0.12s ease, box-shadow 0.12s ease;
      }}
      .stButton > button:hover,
      [data-testid="stFormSubmitButton"] > button:hover {{
        background: {NAVY} !important;
        box-shadow: 0 4px 12px rgba(11, 79, 158, 0.28);
        transform: translateY(-1px);
      }}

      /* Inputs & labels */
      label[data-testid="stWidgetLabel"] p {{
        color: {NAVY} !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
      }}
      .stTextInput input, .stNumberInput input, .stDateInput input, .stTimeInput input {{
        border-color: {BORDER} !important;
        background-color: #FFFFFF !important;
      }}
      div[data-baseweb="select"] > div {{
        border-color: {BORDER} !important;
        background-color: #FFFFFF !important;
      }}

      /* Dataframe frame */
      [data-testid="stDataFrame"] {{
        border: 1px solid {BORDER};
        border-radius: 10px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(9, 30, 66, 0.04);
      }}

      /* Tabs */
      [role="tab"],
      button[data-baseweb="tab"] {{
        background-color: {SOFT_BLUE} !important;
        color: {NAVY} !important;
        border-radius: 8px 8px 0 0 !important;
        padding: 8px 18px !important;
        font-weight: 600 !important;
        margin-right: 4px !important;
      }}
      [role="tab"][aria-selected="true"],
      button[data-baseweb="tab"][aria-selected="true"] {{
        background-color: {NAVY} !important;
        color: #FFFFFF !important;
        border-bottom: 3px solid {GOLD} !important;
      }}
      [role="tab"][aria-selected="true"] *,
      button[data-baseweb="tab"][aria-selected="true"] * {{
        color: #FFFFFF !important;
      }}
      [data-baseweb="tab-highlight"] {{
        background-color: {GOLD} !important;
      }}

      /* Subtle info/success boxes */
      [data-testid="stAlert"] {{
        border-radius: 10px;
        border-left-width: 4px;
      }}
    </style>
    """, unsafe_allow_html=True)

    # Branded hero banner
    logo_html = f'<img src="{logo_uri}" class="hak-hero-logo" alt="HAK Airlines logo"/>' if logo_uri else ""
    st.markdown(f"""
    <div class="hak-hero">
      <div class="hak-hero-left">
        {logo_html}
        <div>
          <div class="hak-eyebrow">DBMS Lab &bull; Final Project</div>
          <div class="hak-title">Flight Reservation System</div>
          <div class="hak-subtitle">HAK Airlines &nbsp;|&nbsp; MySQL 8.0 &amp; Python Streamlit Portal</div>
        </div>
      </div>
      <div class="hak-badge">{st.session_state.get("active_menu", "Search & Book")}</div>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    logo_uri = logo_data_uri()
    with st.sidebar:
        logo_img = f'<img src="{logo_uri}" alt="HAK Airlines"/>' if logo_uri else ""
        st.markdown(f"""
        <div class="sidebar-brand">
          {logo_img}
          <div>
            <div class="sidebar-brand-title">HAK AIRLINES</div>
            <div class="sidebar-brand-sub">Reservation Portal</div>
          </div>
        </div>
        """, unsafe_allow_html=True)
        choice = st.selectbox("Main Menu", ["Search & Book", "My Bookings", "Admin", "Reports"])
        st.session_state["active_menu"] = choice
        st.markdown("""
        <div class="sidebar-footer">
          <span>System Info</span><br/>
          Engine: MySQL 8.0 + InnoDB<br/>
          Backend: Stored Procedures<br/>
          Frontend: Python + Streamlit<br/>
          SZABIST-ISB &bull; DBMS Lab
        </div>
        """, unsafe_allow_html=True)
    return choice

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
            st.dataframe(df, hide_index=True, width="stretch")
    except mysql.connector.Error as e:
        st.error(e.msg)

def show(df):
    if df.empty:
        st.info("No records found.")
    else:
        st.dataframe(df, hide_index=True, width="stretch")

st.set_page_config(
    page_title="HAK Airlines — Flight Reservation System",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "✈️",
    layout="wide",
)

menu = render_sidebar()
apply_theme()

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
    st.markdown('<div class="hak-section">Available Flights</div>', unsafe_allow_html=True)
    show(flights)
    if not flights.empty:
        st.markdown('<div class="hak-section">Passenger Booking Form</div>', unsafe_allow_html=True)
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
    st.markdown('<div class="hak-section">Passenger Tickets & Status</div>', unsafe_allow_html=True)
    show(mine)
    if not mine.empty:
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.container(border=True):
                st.subheader("Add baggage")
                tid = st.selectbox("Ticket ID", mine["ticket_id"].tolist())
                kg = st.number_input("Weight (kg)", 0.5, 50.0, 15.0)
                kind = st.selectbox("Type", ["Checked", "Carry-on"])
                if st.button("Add"):
                    act("CALL sp_add_baggage(%s,%s,%s)", (int(tid), kg, kind), "Baggage added. Extra fee:")
        with c2:
            with st.container(border=True):
                st.subheader("Pay dues")
                bid = st.selectbox("Booking ID", mine["booking_id"].unique().tolist(), key="pay")
                if st.button("Pay"):
                    act("CALL sp_pay_pending(%s)", (int(bid),), "Payment recorded.")
        with c3:
            with st.container(border=True):
                st.subheader("Cancel booking")
                cid = st.selectbox("Booking ID", mine["booking_id"].unique().tolist(), key="cancel")
                if st.button("Cancel"):
                    act("CALL sp_cancel_booking(%s)", (int(cid),), "Booking cancelled and refunded.")

elif menu == "Admin":
    if st.text_input("Admin password", type="password") != cfg("ADMIN_PASSWORD", "admin123"):
        st.stop()
    st.markdown('<div class="hak-section">All Scheduled Flights</div>', unsafe_allow_html=True)
    flights = run("SELECT * FROM v_flight_details")
    show(flights)
    labels = dict(zip(flights["flight_id"], flights["flight_number"]))
    t1, t2, t3 = st.tabs(["Flight status", "Add flight", "Crew assignment"])
    with t1:
        with st.container(border=True):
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
        with st.container(border=True):
            f2 = st.selectbox("Flight ", list(labels), format_func=labels.get)
            c = st.selectbox("Crew member", list(names), format_func=names.get)
            if st.button("Assign"):
                act("CALL sp_assign_crew(%s,%s)", (int(f2), int(c)), "Crew assigned.")
        show(run("""SELECT f.flight_number, c.name, c.role FROM crew_assignments a
            JOIN flights f USING(flight_id) JOIN crew_members c USING(crew_id)"""))

else:
    rev = run("SELECT flight_number, tickets_sold, ticket_revenue FROM v_revenue")
    total_rev = float(rev["ticket_revenue"].astype(float).sum()) if not rev.empty else 0.0
    total_tickets = int(rev["tickets_sold"].sum()) if not rev.empty else 0
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Ticket Revenue", f"PKR {total_rev:,.0f}")
    k2.metric("Tickets Sold", total_tickets)
    k3.metric("Active Flights", len(rev))

    st.subheader("Revenue per flight")
    r1, r2 = st.columns([1.05, 1])
    with r1:
        show(rev)
    with r2:
        st.bar_chart(rev.astype({"ticket_revenue": float}), x="flight_number", y="ticket_revenue", color=BLUE)
    st.subheader("Bookings per class")
    show(run("""SELECT travel_class, COUNT(*) AS total, SUM(price) AS revenue FROM tickets
        WHERE status='Active' GROUP BY travel_class HAVING COUNT(*)>0"""))
    st.subheader("Passenger manifest")
    show(run("SELECT flight_number, seat_number, travel_class, passenger, passport_number FROM v_passenger_manifest"))
    st.subheader("Available seats")
    show(run("SELECT flight_number, from_code, to_code, seats_left FROM v_flight_details"))
