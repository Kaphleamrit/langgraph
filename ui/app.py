"""Lightweight Streamlit operator console."""

try:
    import streamlit as st
except ImportError:  # pragma: no cover
    st = None


def main() -> None:
    if st is None:
        print("streamlit is not installed. Run `pip install -r requirements.txt`.")
        return
    st.title("Incident Response Copilot")
    st.write("Submit the bundled demo through `make demo`, or call the API at http://localhost:8000.")


if __name__ == "__main__":
    main()

