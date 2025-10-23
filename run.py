from agent_system.supervisor_app.routes import app

if __name__ == "__main__":
    print("Starting Supervisor UI at http://127.0.0.1:5000")
    # debug=True automatically reloads the server when you save a file
    app.run(debug=True, port=5000)