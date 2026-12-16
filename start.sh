#!/bin/bash

# Township Trust Rating Tool - Startup Script

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

echo "Starting Township Trust Rating Tool..."
echo "Project directory: $PROJECT_DIR"

# Check if backend dependencies are installed
echo ""
echo "Checking backend dependencies..."
if ! pip3 install -q -r "$BACKEND_DIR/requirements.txt"; then
    echo "Could not install the backend dependencies. See README.md for how to use a virtual environment."
    exit 1
fi

# Initialize database and process PDFs if needed
if [ ! -f "$PROJECT_DIR/data/township_trust.db" ]; then
    echo "Initializing database and processing PDFs..."
    cd "$BACKEND_DIR"
    python3 extraction/data_loader.py
fi

# Start backend
echo ""
echo "Starting backend server on http://localhost:8000..."
cd "$BACKEND_DIR"
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
sleep 2

# Check if npm is installed
if command -v npm &> /dev/null; then
    # Check if node_modules exists
    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        echo ""
        echo "Installing frontend dependencies..."
        cd "$FRONTEND_DIR"
        npm install
    fi

    # Start frontend
    echo ""
    echo "Starting frontend on http://localhost:5173..."
    cd "$FRONTEND_DIR"
    npm run dev &
    FRONTEND_PID=$!

    echo ""
    echo "========================================="
    echo "Township Trust Dashboard is running!"
    echo "========================================="
    echo "Frontend: http://localhost:5173"
    echo "Backend API: http://localhost:8000"
    echo "API Docs: http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop both servers"
    echo ""

    # Wait for both processes
    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
    wait
else
    echo ""
    echo "npm not found. Backend is running at http://localhost:8000"
    echo "To start the frontend, install Node.js and run:"
    echo "  cd $FRONTEND_DIR && npm install && npm run dev"
    echo ""
    echo "Press Ctrl+C to stop the backend server"
    wait $BACKEND_PID
fi
