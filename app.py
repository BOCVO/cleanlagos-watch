import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import plotly.express as px

st.set_page_config(page_title="CleanLagos Watch", page_icon="♻️", layout="wide")

DATA_FILE = Path("waste_reports.csv")

COLUMNS = [
    "report_id", "created_at", "name", "phone", "lga", "community",
    "issue_type", "severity", "description", "latitude", "longitude",
    "operator", "status", "resolved_at"
]

SAMPLE_DATA = [
    ["CLW-001", "2026-06-01 09:12", "Anonymous", "", "Surulere", "Bode Thomas",
     "Overflowing Waste Bin", "High", "Waste has overflowed for three days near the junction.",
     6.5000, 3.3500, "Operator A", "In Progress", ""],
    ["CLW-002", "2026-06-02 14:45", "Resident", "", "Ikeja", "Allen Avenue",
     "Illegal Dumping", "Medium", "Illegal dumping beside a drainage channel.",
     6.6018, 3.3515, "Operator B", "Submitted", ""],
    ["CLW-003", "2026-06-03 08:25", "Anonymous", "", "Lagos Island", "Idumota",
     "Blocked Drainage", "Critical", "Drainage blocked with refuse after market activity.",
     6.4541, 3.3947, "Operator C", "Resolved", "2026-06-04 10:30"],
    ["CLW-004", "2026-06-04 18:50", "Community rep", "", "Alimosho", "Egbeda",
     "Missed Collection", "High", "Waste truck has not visited this area this week.",
     6.6150, 3.2850, "Operator A", "Assigned", ""],
]

def load_data():
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)
    else:
        df = pd.DataFrame(SAMPLE_DATA, columns=COLUMNS)
        df.to_csv(DATA_FILE, index=False)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

def next_report_id(df):
    nums = []
    for item in df["report_id"].astype(str):
        try:
            nums.append(int(item.split("-")[-1]))
        except Exception:
            pass
    return f"CLW-{max(nums + [0]) + 1:03d}"

df = load_data()

st.title("♻️ CleanLagos Watch")
st.caption("Citizen waste reporting, service accountability, and sanitation intelligence dashboard for Lagos.")

tabs = st.tabs(["Citizen Report", "Command Dashboard", "Map & Hotspots", "Operator Performance", "Policy Insights"])

with tabs[0]:
    st.subheader("Submit a Waste Report")
    st.write("Residents can report overflowing waste, missed collections, illegal dumping, and blocked drainage.")

    with st.form("report_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name", value="Anonymous")
            phone = st.text_input("Phone / WhatsApp (optional)")
            lga = st.selectbox(
                "LGA / LCDA",
                ["Alimosho", "Ajeromi-Ifelodun", "Apapa", "Eti-Osa", "Ikeja", "Kosofe",
                 "Lagos Island", "Lagos Mainland", "Mushin", "Oshodi-Isolo", "Somolu", "Surulere", "Other"]
            )
            community = st.text_input("Community / Street / Landmark")
        with col2:
            issue_type = st.selectbox(
                "Issue Type",
                ["Overflowing Waste Bin", "Missed Collection", "Illegal Dumping", "Blocked Drainage",
                 "Market Waste", "Industrial Waste", "Other"]
            )
            severity = st.selectbox("Severity", ["Low", "Medium", "High", "Critical"])
            latitude = st.number_input("Latitude", value=6.5244, format="%.6f")
            longitude = st.number_input("Longitude", value=3.3792, format="%.6f")

        description = st.text_area("Describe the issue")
        submitted = st.form_submit_button("Submit Report")

    if submitted:
        new_row = {
            "report_id": next_report_id(df),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "name": name,
            "phone": phone,
            "lga": lga,
            "community": community,
            "issue_type": issue_type,
            "severity": severity,
            "description": description,
            "latitude": latitude,
            "longitude": longitude,
            "operator": "Unassigned",
            "status": "Submitted",
            "resolved_at": ""
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        save_data(df)
        st.success(f"Report submitted successfully. Tracking ID: {new_row['report_id']}")

with tabs[1]:
    st.subheader("Command Dashboard")

    total = len(df)
    unresolved = df[~df["status"].isin(["Resolved"])].shape[0]
    critical = df[df["severity"] == "Critical"].shape[0]
    resolved = df[df["status"] == "Resolved"].shape[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Reports", total)
    c2.metric("Unresolved", unresolved)
    c3.metric("Critical Issues", critical)
    c4.metric("Resolved", resolved)

    st.markdown("### Reports")
    status_filter = st.multiselect("Filter by status", sorted(df["status"].dropna().unique().tolist()))
    view = df[df["status"].isin(status_filter)] if status_filter else df
    st.dataframe(view.sort_values("created_at", ascending=False), use_container_width=True)

    st.markdown("### Update Report Status")
    if not df.empty:
        report_id = st.selectbox("Select Report ID", df["report_id"].tolist())
        selected = df[df["report_id"] == report_id].iloc[0]
        col1, col2, col3 = st.columns(3)
        with col1:
            statuses = ["Submitted", "Assigned", "In Progress", "Resolved"]
            index = statuses.index(selected["status"]) if selected["status"] in statuses else 0
            new_status = st.selectbox("New Status", statuses, index=index)
        with col2:
            new_operator = st.selectbox("Assigned Operator", ["Unassigned", "Operator A", "Operator B", "Operator C", "Operator D"])
        with col3:
            update = st.button("Update")

        if update:
            idx = df.index[df["report_id"] == report_id][0]
            df.loc[idx, "status"] = new_status
            df.loc[idx, "operator"] = new_operator
            if new_status == "Resolved":
                df.loc[idx, "resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            save_data(df)
            st.success("Report updated. Refresh the page to view changes.")

with tabs[2]:
    st.subheader("Map & Hotspots")

    map_df = df.copy()
    map_df["latitude"] = pd.to_numeric(map_df["latitude"], errors="coerce")
    map_df["longitude"] = pd.to_numeric(map_df["longitude"], errors="coerce")
    map_df = map_df.dropna(subset=["latitude", "longitude"])

    if not map_df.empty:
        st.map(map_df.rename(columns={"latitude": "lat", "longitude": "lon"}), latitude="lat", longitude="lon")

    col1, col2 = st.columns(2)
    with col1:
        by_lga = df.groupby("lga").size().reset_index(name="reports").sort_values("reports", ascending=False)
        st.plotly_chart(px.bar(by_lga, x="lga", y="reports", title="Reports by LGA / LCDA"), use_container_width=True)

    with col2:
        by_issue = df.groupby("issue_type").size().reset_index(name="reports").sort_values("reports", ascending=False)
        st.plotly_chart(px.pie(by_issue, values="reports", names="issue_type", title="Issue Type Breakdown"), use_container_width=True)

with tabs[3]:
    st.subheader("Operator Performance")
    op_df = df.copy()
    op_df["is_resolved"] = op_df["status"].eq("Resolved")
    perf = op_df.groupby("operator").agg(
        total_reports=("report_id", "count"),
        resolved=("is_resolved", "sum")
    ).reset_index()
    perf["resolution_rate_%"] = (perf["resolved"] / perf["total_reports"] * 100).round(1)
    st.dataframe(perf, use_container_width=True)
    st.plotly_chart(px.bar(perf, x="operator", y="resolution_rate_%", title="Operator Resolution Rate"), use_container_width=True)

with tabs[4]:
    st.subheader("Policy Insights")
    st.markdown("""
    **What this dashboard helps Lagos do:**

    - Detect sanitation hotspots before they become crises.
    - Track communities with repeated missed collections.
    - Hold waste operators accountable with measurable response data.
    - Protect drainage channels and reduce flood-related risks.
    - Build public trust by showing that complaints are received, assigned, acted upon, and closed.

    **Governance principle:** success should not be measured by emergency evacuation after refuse accumulates, but by preventing accumulation in the first place.
    """)

    st.download_button(
        "Download Reports as CSV",
        data=df.to_csv(index=False),
        file_name="cleanlagos_reports.csv",
        mime="text/csv"
    )
