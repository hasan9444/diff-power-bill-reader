from hashlib import sha256

import streamlit as st

from decoder import DecoderError, answer, extract, image_part

st.set_page_config(page_title="Utility Bill Decoder", layout="wide")
st.title("Utility Bill Decoder")
st.caption("Read a K-Electric, LESCO or IESCO electricity bill and ask about its charges.")
upload = st.file_uploader(
    "Upload a bill image", type=["png", "jpg", "jpeg"],
    help="Use a redacted copy. Decoding and questions send the image to Google Gemini.",
)
if upload is None:
    st.session_state.pop("decoded", None)
    st.stop()

image = upload.getvalue()
digest = sha256(image).hexdigest()
if st.session_state.get("decoded", {}).get("digest") != digest:
    st.session_state.pop("decoded", None)

preview, details = st.columns([2, 3], gap="large")
with preview:
    try:
        image_part(image)
        st.image(image, caption="Uploaded bill", width="stretch")
    except (DecoderError, OSError, ValueError) as error:
        st.error(f"Unable to display the bill image. {error}")
        st.stop()
    if st.button("Decode bill", type="primary"):
        try:
            with st.spinner("Reading the bill…"):
                bill = extract(image)
            st.session_state.decoded = {"digest": digest, "bill": bill}
        except DecoderError as error:
            st.error(str(error))

with details:
    if "decoded" not in st.session_state:
        st.stop()
    decoded = st.session_state.decoded
    bill = decoded["bill"]
    st.subheader("Bill details")
    amount = bill["payable_within_due_date"]
    st.metric("Payable by due date", f"PKR {amount:,}" if amount is not None else "Unavailable")
    st.table([
        {"Field": field.replace("_", " ").capitalize(), "Value": "Unavailable" if value is None else str(value)}
        for field, value in bill.items() if field not in {"charges", "taxes"}
    ])
    for section in ("charges", "taxes"):
        st.subheader(section.capitalize())
        if bill[section]:
            st.table([{"Type": row["type"].replace("_", " "), "Amount (PKR)": row["amount"]} for row in bill[section]])
        else:
            st.caption("No individual lines available.")
    st.subheader("Ask about this bill")
    with st.form("bill_question"):
        question = st.text_input("Your question", placeholder="How much of my bill is taxes?", max_chars=1500)
        submitted = st.form_submit_button("Ask")
    if submitted and question.strip():
        decoded.pop("answer", None)
        try:
            with st.spinner("Checking the bill…"):
                decoded["answer"] = answer(image, bill, [question.strip()])[0]
        except DecoderError as error:
            st.error(str(error))
    if decoded.get("answer"):
        st.text(decoded["answer"])
