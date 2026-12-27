"""Streamlit Community Cloud entry point for the ads dashboard."""
from backend.snapshot import prepare

prepare()
from frontend.app import main

main(merchant=False)
