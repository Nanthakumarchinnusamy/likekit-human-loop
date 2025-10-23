import firebase_admin
from firebase_admin import credentials, firestore
import os
import datetime  # Make sure this import is at the top

# Construct the absolute path to the key file
# This ensures the script can find the file regardless of where it's run from
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key_path = os.path.join(base_dir, 'service-account-key.json')

# Initialize the Firebase Admin SDK
try:
    cred = credentials.Certificate(key_path)
    firebase_admin.initialize_app(cred)
    print("🟢 Firebase connection successful.")
except Exception as e:
    # This check prevents a crash if the app restarts and tries to initialize again
    if 'already exists' not in str(e):
        print(f"🔴 Firebase connection failed: {e}")

# Get a reference to the Firestore database client
db = firestore.client()

# --- Functions to interact with the DB ---

def create_help_request(customer_id, question):
    """
    Creates a new help request document in Firestore.
    """
    print(f"Database: Creating help request for {customer_id} with question: '{question}'")
    
    try:
        # Create a new document in the 'help_requests' collection
        request_ref = db.collection('help_requests').document()
        
        request_data = {
            'customer_id': customer_id,  # To know who to text back
            'question': question,        # The user's question
            'status': 'pending',         # Lifecycle: pending -> resolved
            'created_at': datetime.datetime.now(datetime.timezone.utc),
            'answer': None,              # To be filled by the supervisor
            'resolved_at': None
        }
        
        # Set the data for the new document
        request_ref.set(request_data)
        
        print(f"Database: Successfully created request with ID: {request_ref.id}")
        return request_ref.id
    
    except Exception as e:
        print(f"Database: Error creating help request: {e}")
        return None


def add_to_knowledge_base(question, answer):
    """
    Saves a new question/answer pair to the knowledge base.
    """
    print(f"Database: Adding to knowledge base: '{question}' -> '{answer}'")
    
    try:
        # Create a new document in the 'knowledge_base' collection
        kb_ref = db.collection('knowledge_base').document()
        
        kb_data = {
            'question': question,
            'answer': answer,
            'learned_at': datetime.datetime.now(datetime.timezone.utc)
        }
        
        kb_ref.set(kb_data)
        print("Database: Knowledge base updated.")
        
    except Exception as e:
        print(f"Database: Error updating knowledge base: {e}")

def resolve_help_request(request_id, answer):
    """
    Updates a pending request to 'resolved' and adds the answer.
    Returns the original question for knowledge base update.
    """
    print(f"Database: Resolving request {request_id}...")
    try:
        # Get the specific document from the 'help_requests' collection
        request_ref = db.collection('help_requests').document(request_id)
        
        # Get the document's data
        doc = request_ref.get()
        if not doc.exists:
            print(f"Database: Error - No request found with ID {request_id}")
            return None

        # Update the document's fields
        request_ref.update({
            'status': 'resolved',
            'answer': answer,
            'resolved_at': datetime.datetime.now(datetime.timezone.utc)
        })
        
        print(f"Database: Request {request_id} marked as resolved.")
        
        # Return the original question so we can add it to the knowledge base
        original_question = doc.to_dict().get('question')
        return original_question

    except Exception as e:
        print(f"Database: Error resolving help request: {e}")
        return None