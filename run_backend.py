#!/usr/bin/env python
"""
Entry point for running the FastAPI backend server.
This script handles the relative imports properly.
"""
import sys
import os

# Add the current directory to the path so backend can be imported as a package
sys.path.insert(0, os.path.dirname(__file__))

from backend.main import app

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5000)
