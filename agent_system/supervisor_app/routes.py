from flask import Flask, render_template, request, redirect, url_for
import os
import sys
import datetime
from firebase_admin import firestore
# --- This is a bit of a trick to import from the parent folder ---
# It adds the 'frontdesk-project' folder to Python's path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)
# --- End of trick ---

from database import db  # Import our Firestore database client

# Initialize the Flask app
app = Flask(__name__)

@app.route('/')
def index():
    """
    Main homepage. Fetches and displays pending help requests.
    """
    print("UI: Loading homepage, fetching pending requests...")
    
    # Get all documents from the 'help_requests' collection
    # where the status is 'pending'
    requests_ref = db.collection('help_requests') \
                     .where('status', '==', 'pending') \
                     .order_by('created_at', direction=firestore.Query.DESCENDING)
    
    pending_requests = []
    for doc in requests_ref.stream():
        request_data = doc.to_dict()
        request_data['id'] = doc.id  # Add the document ID to the dict
        pending_requests.append(request_data)
        
    print(f"UI: Found {len(pending_requests)} pending requests.")
    
    # Send the list of requests to the HTML template
    return render_template('index.html', requests=pending_requests)

# Make sure these are at the top of the file
from database import db, resolve_help_request, add_to_knowledge_base
from flask import Flask, render_template, request, redirect, url_for
# ... other imports ...

# ... your existing @app.route('/') index function is here ...


@app.route('/submit_answer', methods=['POST'])
def submit_answer():
    """
    Handles the form submission from the supervisor.
    """
    if request.method == 'POST':
        # Get data from the hidden form fields
        request_id = request.form['request_id']
        answer = request.form['answer']
        
        print(f"UI: Received answer for request ID: {request_id}")
        
        # 1. Update the request in the database
        #    This also returns the original question
        original_question = resolve_help_request(request_id, answer)
        
        if original_question:
            # 2. Add the new answer to our AI's knowledge base
            add_to_knowledge_base(original_question, answer)
            
            # 3. Simulate texting the user back (as required by the project)
            print("--------------------------------------------------")
            print(f"SIMULATING TEXT TO CUSTOMER:")
            print(f"To: [Customer_ID]")
            print(f"Message: 'Hi! You asked: \"{original_question}\" ... Our supervisor says: \"{answer}\"'")
            print("--------------------------------------------------")

        # 4. Redirect the supervisor back to the homepage
        #    The homepage will now show one less pending request.
        return redirect(url_for('index'))