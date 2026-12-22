# HAK Airlines — Flight Reservation System

Streamlit + MySQL 8.0 web application for searching/booking flights, managing bookings & baggage, admin operations, and revenue reports.

## Public Deployment (Free Tier)

### 1. Create a MySQL 8.0 Database
Provision a free MySQL 8.0 instance on **Aiven**, **TiDB Cloud**, or **Railway**, then import the schema and sample data:

```bash
mysql -h <DB_HOST> -P <DB_PORT> -u <DB_USER> -p < flight_system.sql
```

*(If your provider uses a pre-created database name other than `flight_db`, remove lines 3–5 of `flight_system.sql`, pass your database name to `mysql`, and set `DB_NAME` in Streamlit secrets.)*

### 2. Deploy on Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **New app**, select this repository, branch `main`, and main file `app.py`.
3. Open **Advanced settings → Secrets** and paste your credentials (see `.streamlit/secrets.toml.example`):
   ```toml
   DB_HOST = "your-mysql-host"
   DB_PORT = "3306"
   DB_USER = "your-mysql-user"
   DB_PASSWORD = "your-mysql-password"
   DB_NAME = "flight_db"
   ADMIN_PASSWORD = "your-admin-password"
   ```
4. Click **Deploy**.

## Local Development
```bash
pip install -r requirements.txt
mysql -u root < flight_system.sql
DB_HOST=127.0.0.1 DB_USER=root DB_PASSWORD="" streamlit run app.py
```

- Sample passenger passport for **My Bookings**: `PA123456`
- Default **Admin** password (override with `ADMIN_PASSWORD`): `admin123`
