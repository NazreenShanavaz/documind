import requests
import streamlit as st

API = "http://localhost:8000"
st.set_page_config(page_title="DocuMind", page_icon="📄")
st.title("DocuMind")
st.caption("Ask questions about a PDF and check the pages behind each answer.")


def call(method, path, **kwargs):
    try:
        r = requests.request(method, API + path, timeout=300, **kwargs)
        if r.ok:
            return r.json()
        st.error(r.json().get("detail", "Request failed.") if "json" in
                 r.headers.get("content-type", "") else "Server error. Check the API terminal.")
    except requests.RequestException:
        st.error("Cannot reach the API, or it timed out. Check the API terminal.")


def show_sources(sources):
    for s in sources:
        with st.expander(f"Retrieved from page {s['page']}"):
            st.write(s["text"])


file = st.sidebar.file_uploader("Upload a PDF", type="pdf")
if file and st.session_state.get("file_id") != file.file_id:
    with st.spinner("Reading and indexing..."):
        result = call("post", "/upload", files={"file": (file.name, file.getvalue())})
    if result:
        st.session_state.update(file_id=file.file_id, doc=result, messages=[])

if not file or st.session_state.get("file_id") != file.file_id:
    st.info("Upload a PDF in the sidebar to start.")
    st.stop()

doc = st.session_state.doc
st.sidebar.write(f"{doc['pages']} pages, {doc['chunks']} chunks")
if st.sidebar.button("Summarise document"):
    with st.spinner("Summarising..."):
        result = call("get", f"/summary/{doc['doc_id']}")
    if result:
        st.sidebar.markdown(result["summary"])

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        show_sources(m.get("sources", []))

if question := st.chat_input("Ask about the document"):
    st.chat_message("user").write(question)
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    with st.spinner("Searching..."):
        result = call("post", "/ask", json={
            "doc_id": doc["doc_id"], "question": question, "history": history})
    if result:
        st.session_state.messages += [
            {"role": "user", "content": question},
            {"role": "assistant", "content": result["answer"], "sources": result["sources"]}]
        st.rerun()
