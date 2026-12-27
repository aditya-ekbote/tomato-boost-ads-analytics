"""Streamlit Community Cloud entry point for the restaurant portal."""
from backend.snapshot import prepare

prepare()
from frontend.app import main

main(merchant=True)
