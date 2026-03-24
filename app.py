"""
Vehicle Service Tracker — Streamlit UI
Run with: streamlit run app.py
"""
import streamlit as st
import pandas as pd
from datetime import datetime, date
import io
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Vehicle Service Tracker",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0f1117;
    border-right: 1px solid #1e2130;
}
section[data-testid="stSidebar"] * {
    color: #e0e0e0 !important;
}
section[data-testid="stSidebar"] .stRadio label {
    font-size: 0.95rem;
    padding: 6px 0;
    cursor: pointer;
}

/* Main area */
.main .block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1200px;
}

/* Page title */
.page-header {
    font-family: 'Space Mono', monospace;
    font-size: 1.8rem;
    font-weight: 700;
    color: #f5f5f5;
    letter-spacing: -0.5px;
    margin-bottom: 0.2rem;
}
.page-sub {
    color: #8a8fa8;
    font-size: 0.9rem;
    margin-bottom: 1.8rem;
}

/* Metric cards */
.metric-row {
    display: flex;
    gap: 1rem;
    margin-bottom: 1.5rem;
    flex-wrap: wrap;
}
.metric-card {
    flex: 1;
    min-width: 140px;
    background: #1a1d27;
    border: 1px solid #252836;
    border-radius: 12px;
    padding: 1.1rem 1.3rem;
    text-align: center;
}
.metric-card .val {
    font-family: 'Space Mono', monospace;
    font-size: 2rem;
    font-weight: 700;
    line-height: 1;
}
.metric-card .lbl {
    font-size: 0.78rem;
    color: #8a8fa8;
    margin-top: 4px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.metric-card.red .val   { color: #ff5c5c; }
.metric-card.amber .val { color: #ffb347; }
.metric-card.green .val { color: #4ade80; }
.metric-card.blue .val  { color: #60a5fa; }

/* Status badges */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}
.badge-OVERDUE  { background: #3b1c1c; color: #ff5c5c; border: 1px solid #7f2020; }
.badge-DUE      { background: #3b2e0f; color: #ffb347; border: 1px solid #7f5b1a; }
.badge-UPCOMING { background: #0f2e1a; color: #4ade80; border: 1px solid #1a6b3a; }

/* Section divider */
.section-title {
    font-family: 'Space Mono', monospace;
    font-size: 0.85rem;
    color: #8a8fa8;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    border-bottom: 1px solid #252836;
    padding-bottom: 6px;
    margin: 1.5rem 0 1rem 0;
}

/* Form card */
.form-card {
    background: #1a1d27;
    border: 1px solid #252836;
    border-radius: 14px;
    padding: 1.5rem;
    margin-bottom: 1.2rem;
}

/* Success / error toast */
.stAlert { border-radius: 10px !important; }

/* Table tweaks */
.stDataFrame { border-radius: 10px; overflow: hidden; }
thead tr th { background: #1a1d27 !important; color: #8a8fa8 !important; font-size: 0.8rem !important; text-transform: uppercase; letter-spacing: 0.05em; }

/* Button overrides */
.stButton > button {
    background: #2563eb;
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
    padding: 0.45rem 1.2rem;
    transition: background 0.15s;
}
.stButton > button:hover { background: #1d4ed8; }
.stButton > button[kind="secondary"] { background: #252836; color: #e0e0e0; }
.stButton > button[kind="secondary"]:hover { background: #2e3347; }

/* Danger button */
.danger-btn > button { background: #7f1d1d !important; }
.danger-btn > button:hover { background: #991b1b !important; }

/* Sidebar nav label */
.nav-logo {
    font-family: 'Space Mono', monospace;
    font-size: 1.05rem;
    font-weight: 700;
    color: #60a5fa !important;
    padding: 0.5rem 0 1.2rem 0;
    display: block;
}
</style>
""", unsafe_allow_html=True)

# ── sidebar navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<span class="nav-logo">🔧 ServiceTracker</span>', unsafe_allow_html=True)
    page = st.radio(
        "Navigate",
        ["📊 Dashboard",
         "🚗 Vehicles",
         "🔩 Service Types",
         "📋 Service Records",
         "📅 Upcoming",
         "⚠️ Overdue",
         "📜 Vehicle History"],
        label_visibility="collapsed",
    )

# ── helpers ───────────────────────────────────────────────────────────────────
def status_badge(status: str) -> str:
    return f'<span class="badge badge-{status}">{status}</span>'

def fmt_dt(s: str) -> str:
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y")
    except Exception:
        return s

def records_to_df(records):
    if not records:
        return pd.DataFrame()
    rows = []
    for r in records:
        rows.append({
            "ID":           r["id"],
            "Vehicle #":    r.get("vehicle_number", ""),
            "Owner":        r.get("owner_name", ""),
            "Model":        r.get("model", ""),
            "Service":      r.get("service_type_name", ""),
            "Service Date": fmt_dt(r["service_date"]),
            "Next Due":     fmt_dt(r["next_service_date"]),
            "Status":       r.get("status", ""),
            "Days":         r.get("days_until_due", ""),
            "Notes":        r.get("notes", ""),
        })
    return pd.DataFrame(rows)

def vehicles_to_df(vehicles):
    if not vehicles:
        return pd.DataFrame()
    rows = [{"ID": v["id"], "Vehicle #": v["vehicle_number"],
              "Owner": v["owner_name"], "Model": v["model"],
              "Registered": fmt_dt(v["created_at"])} for v in vehicles]
    return pd.DataFrame(rows)

def records_csv_bytes(records):
    df = records_to_df(records)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
if page == "📊 Dashboard":
    st.markdown('<div class="page-header">Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Overview of your fleet & service status</div>', unsafe_allow_html=True)

    vehicles      = data.get_vehicles(limit=10000)
    service_types = data.get_service_types()
    all_records   = data.get_enriched_all(limit=10000)
    overdue       = data.get_enriched_overdue()
    upcoming_7    = data.get_enriched_upcoming(days_ahead=7)
    upcoming_30   = data.get_enriched_upcoming(days_ahead=30)

    # metric cards
    st.markdown(f"""
    <div class="metric-row">
        <div class="metric-card blue"><div class="val">{len(vehicles)}</div><div class="lbl">Vehicles</div></div>
        <div class="metric-card blue"><div class="val">{len(service_types)}</div><div class="lbl">Service Types</div></div>
        <div class="metric-card green"><div class="val">{len(all_records)}</div><div class="lbl">Total Records</div></div>
        <div class="metric-card amber"><div class="val">{len(upcoming_7)}</div><div class="lbl">Due in 7 days</div></div>
        <div class="metric-card amber"><div class="val">{len(upcoming_30)}</div><div class="lbl">Due in 30 days</div></div>
        <div class="metric-card red"><div class="val">{len(overdue)}</div><div class="lbl">Overdue</div></div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-title">⚠️ Overdue Services</div>', unsafe_allow_html=True)
        if overdue:
            for r in overdue[:5]:
                st.error(
                    f"**{r['vehicle_number']}** — {r['service_type_name']}  \n"
                    f"Due: {fmt_dt(r['next_service_date'])}  ·  "
                    f"{abs(r['days_until_due'])} days overdue"
                )
        else:
            st.success("No overdue services 🎉")

    with col2:
        st.markdown('<div class="section-title">📅 Due in 7 Days</div>', unsafe_allow_html=True)
        if upcoming_7:
            for r in upcoming_7[:5]:
                st.warning(
                    f"**{r['vehicle_number']}** — {r['service_type_name']}  \n"
                    f"Due: {fmt_dt(r['next_service_date'])}  ·  "
                    f"{r['days_until_due']} days left"
                )
        else:
            st.info("Nothing due in the next 7 days")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: VEHICLES
# ─────────────────────────────────────────────────────────────────────────────
elif page == "🚗 Vehicles":
    st.markdown('<div class="page-header">Vehicles</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Manage your fleet</div>', unsafe_allow_html=True)

    # Add vehicle form
    st.markdown('<div class="section-title">Add New Vehicle</div>', unsafe_allow_html=True)
    with st.form("add_vehicle", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        vnum  = c1.text_input("Vehicle Number / Plate *")
        owner = c2.text_input("Owner Name *")
        model = c3.text_input("Model *")
        submitted = st.form_submit_button("➕ Add Vehicle")
        if submitted:
            if not vnum or not owner or not model:
                st.error("All fields are required.")
            elif data.get_vehicle_by_number(vnum):
                st.error(f"Vehicle '{vnum}' already exists.")
            else:
                data.create_vehicle(vnum.strip(), owner.strip(), model.strip())
                st.success(f"Vehicle '{vnum}' added successfully!")
                st.rerun()

    # Vehicle list
    st.markdown('<div class="section-title">All Vehicles</div>', unsafe_allow_html=True)
    vehicles = data.get_vehicles(limit=10000)
    if vehicles:
        df = vehicles_to_df(vehicles)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title">Delete Vehicle</div>', unsafe_allow_html=True)
        opts = {f"{v['vehicle_number']} (ID {v['id']})": int(v["id"]) for v in vehicles}
        sel  = st.selectbox("Select vehicle to delete", list(opts.keys()))
        st.caption("⚠️ This will also delete all associated service records.")
        with st.container():
            if st.button("🗑️ Delete Vehicle", type="secondary"):
                data.delete_vehicle(opts[sel])
                st.success("Vehicle deleted.")
                st.rerun()
    else:
        st.info("No vehicles registered yet. Add one above!")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SERVICE TYPES
# ─────────────────────────────────────────────────────────────────────────────
elif page == "🔩 Service Types":
    st.markdown('<div class="page-header">Service Types</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Define service categories and their intervals</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Add New Service Type</div>', unsafe_allow_html=True)
    with st.form("add_stype", clear_on_submit=True):
        c1, c2 = st.columns([2, 1])
        name     = c1.text_input("Service Name *  (e.g. Oil Change)")
        interval = c2.number_input("Interval (days) *", min_value=1, value=90)
        submitted = st.form_submit_button("➕ Add Service Type")
        if submitted:
            if not name:
                st.error("Service name is required.")
            else:
                data.create_service_type(name.strip(), int(interval))
                st.success(f"Service type '{name}' created!")
                st.rerun()

    st.markdown('<div class="section-title">All Service Types</div>', unsafe_allow_html=True)
    stypes = data.get_service_types()
    if stypes:
        df = pd.DataFrame(stypes)[["id", "name", "interval_days"]]
        df.columns = ["ID", "Service Name", "Interval (days)"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No service types defined yet.")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SERVICE RECORDS
# ─────────────────────────────────────────────────────────────────────────────
elif page == "📋 Service Records":
    st.markdown('<div class="page-header">Service Records</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Log a service event — next due date is auto-calculated</div>', unsafe_allow_html=True)

    vehicles = data.get_vehicles(limit=10000)
    stypes   = data.get_service_types()

    if not vehicles:
        st.warning("Add at least one vehicle first.")
    elif not stypes:
        st.warning("Add at least one service type first.")
    else:
        st.markdown('<div class="section-title">Log New Service</div>', unsafe_allow_html=True)
        with st.form("add_record", clear_on_submit=True):
            c1, c2 = st.columns(2)
            v_opts  = {f"{v['vehicle_number']} — {v['owner_name']}": int(v["id"]) for v in vehicles}
            st_opts = {f"{s['name']} ({s['interval_days']} days)": int(s["id"]) for s in stypes}
            sel_v  = c1.selectbox("Vehicle *", list(v_opts.keys()))
            sel_st = c2.selectbox("Service Type *", list(st_opts.keys()))
            sdate  = st.date_input("Service Date *", value=date.today())
            notes  = st.text_area("Notes (optional)", height=80)
            submitted = st.form_submit_button("➕ Log Service")
            if submitted:
                sdt = datetime.combine(sdate, datetime.min.time())
                try:
                    rec = data.create_service_record(
                        vehicle_id=v_opts[sel_v],
                        service_type_id=st_opts[sel_st],
                        service_date=sdt,
                        notes=notes,
                    )
                    next_due = fmt_dt(rec["next_service_date"])
                    st.success(f"Service logged! Next due: **{next_due}**")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))

    # All records table
    st.markdown('<div class="section-title">All Service Records</div>', unsafe_allow_html=True)
    records = data.get_enriched_all(limit=10000)
    if records:
        df = records_to_df(records)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # CSV export
        csv_bytes = records_csv_bytes(records)
        st.download_button(
            "⬇️ Export All as CSV",
            data=csv_bytes,
            file_name="service_records.csv",
            mime="text/csv",
        )
    else:
        st.info("No service records yet.")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: UPCOMING
# ─────────────────────────────────────────────────────────────────────────────
elif page == "📅 Upcoming":
    st.markdown('<div class="page-header">Upcoming Services</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Services due within the selected window</div>', unsafe_allow_html=True)

    days = st.slider("Look-ahead (days)", min_value=7, max_value=180, value=30, step=7)
    records = data.get_enriched_upcoming(days_ahead=days)

    st.markdown(f'<div class="section-title">Due in the next {days} days — {len(records)} records</div>',
                unsafe_allow_html=True)

    if records:
        df = records_to_df(records)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Export as CSV",
            data=records_csv_bytes(records),
            file_name=f"upcoming_{days}days.csv",
            mime="text/csv",
        )
    else:
        st.success(f"No services due in the next {days} days.")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: OVERDUE
# ─────────────────────────────────────────────────────────────────────────────
elif page == "⚠️ Overdue":
    st.markdown('<div class="page-header">Overdue Services</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Services past their due date — act fast!</div>', unsafe_allow_html=True)

    records = data.get_enriched_overdue()

    if records:
        st.error(f"**{len(records)} overdue service(s)** require attention.")
        df = records_to_df(records)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Export Overdue as CSV",
            data=records_csv_bytes(records),
            file_name="overdue_services.csv",
            mime="text/csv",
        )
    else:
        st.success("All services are up to date! 🎉")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: VEHICLE HISTORY
# ─────────────────────────────────────────────────────────────────────────────
elif page == "📜 Vehicle History":
    st.markdown('<div class="page-header">Vehicle History</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Full service history for any vehicle</div>', unsafe_allow_html=True)

    vehicles = data.get_vehicles(limit=10000)
    if not vehicles:
        st.info("No vehicles registered yet.")
    else:
        opts = {f"{v['vehicle_number']} — {v['owner_name']} ({v['model']})": int(v["id"]) for v in vehicles}
        sel  = st.selectbox("Select Vehicle", list(opts.keys()))
        vehicle, records = data.get_vehicle_history(opts[sel])

        if vehicle:
            c1, c2, c3 = st.columns(3)
            c1.metric("Vehicle #", vehicle["vehicle_number"])
            c2.metric("Owner",     vehicle["owner_name"])
            c3.metric("Model",     vehicle["model"])

        st.markdown(f'<div class="section-title">Service History — {len(records)} records</div>',
                    unsafe_allow_html=True)

        if records:
            df = records_to_df(records)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Export History as CSV",
                data=records_csv_bytes(records),
                file_name=f"history_{vehicle['vehicle_number']}.csv",
                mime="text/csv",
            )
        else:
            st.info("No service records for this vehicle yet.")