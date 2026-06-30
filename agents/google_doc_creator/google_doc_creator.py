import os
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class GoogleDocAgent:
    def __init__(self, credentials_path=None, token_path=None):
        self.scopes = [
            "https://www.googleapis.com/auth/documents",
            "https://www.googleapis.com/auth/drive"
        ]
        
        # Default paths relative to this script
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        mcp_dir = os.path.join(project_root, "MCP-Google-Doc")
        
        self.credentials_path = credentials_path or os.path.join(mcp_dir, "credentials.json")
        self.token_path = token_path or os.path.join(mcp_dir, "token.json")
        
        self.creds = self._authenticate()
        self.docs_service = build("docs", "v1", credentials=self.creds)
        self.drive_service = build("drive", "v3", credentials=self.creds)

    def _authenticate(self):
        """Authenticates using existing token.json or credentials.json."""
        creds = None
        
        # We need to manually merge client_id and client_secret if they're missing from token.json
        if os.path.exists(self.token_path):
            try:
                with open(self.token_path, "r") as f:
                    token_data = json.load(f)
                
                # If fields are missing (as they often are from Node-generated tokens),
                # we inject them from credentials.json
                if "client_id" not in token_data or "client_secret" not in token_data:
                    print("Token file missing client info. Merging from credentials.json...")
                    with open(self.credentials_path, "r") as f:
                        client_config = json.load(f)
                    
                    # Extract client_id and secret (usually under 'installed' or 'web')
                    keys = client_config.get("installed") or client_config.get("web")
                    if keys:
                        token_data["client_id"] = keys["client_id"]
                        token_data["client_secret"] = keys["client_secret"]
                
                creds = Credentials.from_authorized_user_info(token_data, self.scopes)
            except Exception as e:
                print(f"Warning: Could not load token from {self.token_path}: {e}")
                creds = None
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(f"Credentials file not found at {self.credentials_path}. "
                                          "Please ensure MCP-Google-Doc setup is complete.")
                
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_path, self.scopes)
                creds = flow.run_local_server(port=0)
            
            # Save the credentials for the next run
            with open(self.token_path, "w") as token:
                token.write(creds.to_json())
        
        return creds

    def create_doc_from_file(self, text_file_path):
        """Reads a text file and creates a Google Doc by inserting raw text."""
        if not os.path.exists(text_file_path):
            raise FileNotFoundError(f"Content file not found: {text_file_path}")

        print(f"Reading content from {text_file_path}...")
        with open(text_file_path, "r") as f:
            raw_content = f.read()

        # Extract title from the first line if it starts with #
        lines = raw_content.split("\n")
        title = "Study Notes"
        if lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
        
        print(f"Creating Google Doc: {title}...")
        
        # 1. Create a new document
        doc = self.docs_service.documents().create(body={"title": title}).execute()
        doc_id = doc.get("documentId")
        
        # 2. Directly insert raw text
        print("Inserting document content...")
        requests = [
            {
                "insertText": {
                    "location": {"index": 1},
                    "text": raw_content
                }
            }
        ]
        
        self.docs_service.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
        
        doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
        print(f"Google Doc created successfully: {doc_url}")
        return doc_url

if __name__ == "__main__":
    import sys
    # Default path for testing
    default_content = os.path.join(os.path.dirname(__file__), "..", "..", "outputs", "Civics_and_Community_Engagement_Content.txt")
    
    agent = GoogleDocAgent()
    try:
        url = agent.create_doc_from_file(default_content)
        print(f"\nFinal Document URL: {url}")
    except Exception as e:
        print(f"Error: {e}")
