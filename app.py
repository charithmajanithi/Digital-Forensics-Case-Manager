import json
import hashlib
import uuid
from datetime import datetime

import streamlit as st

from database import (
    initialize_database,
    load_cases,
    save_case,
    load_evidence,
    save_evidence,
    save_custody_event,
    load_custody_events,
)

st.set_page_config(
    page_title="Digital Forensics Case Manager",
    page_icon="🔎",
    layout="wide",
)

initialize_database()

case_rows = load_cases()
evidence_rows = load_evidence()
custody_rows = load_custody_events()

st.session_state.cases = []

for row in case_rows:
    st.session_state.cases.append(
        {
            "id": row["case_id"],
            "title": row["title"],
            "analyst": row["analyst"],
            "description": row["description"],
            "created": row["created_at"],
            "evidence": [],
        }
    )

for record in evidence_rows:
    for case in st.session_state.cases:
        if case["id"] == record["case_id"]:
            case["evidence"].append(
                {
                    "evidence_id": record["evidence_id"],
                    "filename": record["filename"],
                    "size": record["file_size"],
                    "sha256": record["sha256"],
                    "added": record["added_at"],
                }
            )
            break

st.title("Digital Forensics Case Manager")
st.write("Create investigation cases and record evidence integrity.")

st.subheader("Create a new case")

with st.form("new_case_form"):
    case_title = st.text_input("Case title")
    analyst_name = st.text_input("Analyst name")
    description = st.text_area("Case description")

    submitted = st.form_submit_button("Create case")

    if submitted:
        if not case_title.strip() or not analyst_name.strip():
            st.error("Enter a case title and analyst name.")
        else:
            now = datetime.now()
            case_id = (
                f"CASE-{now.strftime('%Y%m%d-%H%M%S')}-"
                f"{uuid.uuid4().hex[:6].upper()}"
            )
            created_at = now.strftime("%Y-%m-%d %H:%M")

            save_case(
                case_id,
                case_title.strip(),
                analyst_name.strip(),
                description.strip(),
                created_at,
            )

            st.session_state.cases.insert(
                0,
                {
                    "id": case_id,
                    "title": case_title.strip(),
                    "analyst": analyst_name.strip(),
                    "description": description.strip(),
                    "created": created_at,
                    "evidence": [],
                },
            )

            st.success(f"Case created and saved: {case_id}")

st.divider()
st.subheader("Add evidence")

if not st.session_state.cases:
    st.info("Create a case before adding evidence.")
else:
    case_options = {
        f"{case['title']} ({case['id']})": case["id"]
        for case in st.session_state.cases
    }

    selected_label = st.selectbox(
        "Select a case",
        list(case_options.keys()),
    )
    selected_case_id = case_options[selected_label]

    selected_case = next(
        case
        for case in st.session_state.cases
        if case["id"] == selected_case_id
    )

    uploaded_file = st.file_uploader(
        "Choose an evidence file",
        type=["txt", "pdf", "csv", "log"],
        key="add_evidence_file",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        st.write(f"**File:** {uploaded_file.name}")
        st.write(f"**Size:** {len(file_bytes)} bytes")
        st.write("**SHA-256:**")
        st.code(file_hash)

        if st.button("Add evidence to case"):
            existing_hashes = {
                item["sha256"] for item in selected_case["evidence"]
            }

            if file_hash in existing_hashes:
                st.warning("This file is already recorded in this case.")
            else:
                added_at = datetime.now().strftime("%Y-%m-%d %H:%M")

                evidence_id = save_evidence(
                    selected_case["id"],
                    uploaded_file.name,
                    len(file_bytes),
                    file_hash,
                    added_at,
                )

                save_custody_event(
                    evidence_id,
                    "Collected",
                    selected_case["analyst"],
                    added_at,
                    "Evidence recorded and SHA-256 calculated.",
                )

                selected_case["evidence"].append(
                    {
                        "evidence_id": evidence_id,
                        "filename": uploaded_file.name,
                        "size": len(file_bytes),
                        "sha256": file_hash,
                        "added": added_at,
                    }
                )

                custody_rows = load_custody_events()
                st.success("Evidence and its first custody event were saved.")

st.divider()
st.subheader("Verify evidence integrity")

evidence_records = []

for case in st.session_state.cases:
    for item in case["evidence"]:
        label = f"{item['filename']} - {case['id']}"
        evidence_records.append((label, case, item))

if not evidence_records:
    st.info("Add evidence before verifying its integrity.")
else:
    selected_index = st.selectbox(
        "Select an evidence record",
        options=range(len(evidence_records)),
        format_func=lambda index: evidence_records[index][0],
    )

    selected_evidence = evidence_records[selected_index][2]

    verification_file = st.file_uploader(
        "Upload the file again to verify it",
        type=["txt", "pdf", "csv", "log"],
        key="verification_file",
    )

    if verification_file is not None:
        current_hash = hashlib.sha256(
            verification_file.getvalue()
        ).hexdigest()

        st.write("**Recorded SHA-256:**")
        st.code(selected_evidence["sha256"])

        st.write("**Uploaded file SHA-256:**")
        st.code(current_hash)

        if st.button("Verify file integrity"):
            if current_hash == selected_evidence["sha256"]:
                st.success("Integrity check passed. The file content matches.")
            else:
                st.error("Hash mismatch. The file content is different.")

st.divider()
st.subheader("Record a custody event")

evidence_options = {}

for case in st.session_state.cases:
    for item in case["evidence"]:
        label = f"{item['filename']} - {case['title']} ({case['id']})"
        evidence_options[label] = item["evidence_id"]

if not evidence_options:
    st.info("Add evidence before recording custody events.")
else:
    with st.form("custody_event_form"):
        custody_label = st.selectbox(
            "Select evidence",
            list(evidence_options.keys()),
        )

        action = st.selectbox(
            "Action",
            ["Transferred", "Examined", "Returned", "Other"],
        )

        handled_by = st.text_input("Handled by")
        notes = st.text_area("Reason or notes")

        custody_submitted = st.form_submit_button("Save custody event")

    if custody_submitted:
        if not handled_by.strip():
            st.error("Enter the name of the person who handled the evidence.")
        else:
            event_time = datetime.now().strftime("%Y-%m-%d %H:%M")

            save_custody_event(
                evidence_options[custody_label],
                action,
                handled_by.strip(),
                event_time,
                notes.strip(),
            )

            custody_rows = load_custody_events()
            st.success("Custody event saved.")

st.divider()
st.subheader("Custody history")

if not custody_rows:
    st.info("No custody events recorded yet.")
else:
    for event in custody_rows:
        with st.container(border=True):
            st.markdown(f"### {event['filename']} — {event['action']}")
            st.write(f"**Case ID:** {event['case_id']}")
            st.write(f"**Handled by:** {event['handled_by']}")
            st.write(f"**Date and time:** {event['event_time']}")

            if event["notes"]:
                st.write(event["notes"])

st.divider()
st.subheader("Cases and evidence")

if not st.session_state.cases:
    st.info("No cases created yet.")
else:
    for case in reversed(st.session_state.cases):
        with st.container(border=True):
            st.markdown(f"### {case['title']}")
            st.write(f"**Case ID:** {case['id']}")
            st.write(f"**Analyst:** {case['analyst']}")
            st.write(f"**Created:** {case['created']}")

            if case["description"]:
                st.write(case["description"])

            if case["evidence"]:
                for item in case["evidence"]:
                    st.write(f"**Evidence file:** {item['filename']}")
                    st.write(f"**Added:** {item['added']}")
                    st.code(item["sha256"])
            else:
                st.caption("No evidence files recorded for this case.")
                st.divider()
st.subheader("Download a case report")

if not st.session_state.cases:
    st.info("Create a case before downloading a report.")
else:
    report_options = {
        f"{case['title']} ({case['id']})": case
        for case in st.session_state.cases
    }

    selected_report_label = st.selectbox(
        "Select a case for the report",
        list(report_options.keys()),
        key="report_case_select",
    )

    report_case = report_options[selected_report_label]

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "case": {
            "case_id": report_case["id"],
            "title": report_case["title"],
            "analyst": report_case["analyst"],
            "description": report_case["description"],
            "created_at": report_case["created"],
        },
        "evidence": report_case["evidence"],
        "custody_history": [
            event
            for event in custody_rows
            if event["case_id"] == report_case["id"]
        ],
    }

    report_content = json.dumps(report, indent=2)

    st.download_button(
        "Download JSON report",
        data=report_content,
        file_name=f"{report_case['id']}-report.json",
        mime="application/json",
    )