import os
import sys
import subprocess
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables (OPENAI_API_KEY)
load_dotenv()

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), "agents", "topic_extractor"))
sys.path.append(os.path.join(os.path.dirname(__file__), "agents", "content_generator"))
sys.path.append(os.path.join(os.path.dirname(__file__), "agents", "google_doc_creator"))

from topic_extractor import TopicExtractorAgent
from content_generator import ContentGeneratorAgent
from google_doc_creator import GoogleDocAgent

def get_llm_introduction():
    """Calls the LLM to provide a dynamic welcome message and ask for the PDF."""
    client = OpenAI()
    prompt = (
        "Introduce yourself as an AI study assistant. "
        "Briefly explain that you can transform course outlines into study notes and upload them to Google Docs. "
        "Then, politely ask the user to provide the path to their course syllabus PDF."
    )
    
    try:
        response = client.chat.completions.create(
            model="gpt-5.4-mini",
            reasoning_effort="medium",
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_completion_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        # Fallback if API fails
        return (
            "\n==================================================\n"
            "      WELCOME TO THE AUTONOMOUS STUDY SYSTEM\n"
            "==================================================\n"
            "I am your AI study assistant. Please provide the path to your course PDF: "
        )

def run_pipeline(pdf_path):
    print("\n=== Starting Autonomous Study System Pipeline ===\n")
    
    # 1. Topic Extraction
    print("--- Step 1: Extracting Topics from PDF ---")
    extractor = TopicExtractorAgent()
    try:
        topics_json = extractor.extract_topics(pdf_path)
    except Exception as e:
        print(f"Error during extraction: {e}")
        return

    # 2. Content Generation
    print("\n--- Step 2: Generating Content for Topics ---")
    generator = ContentGeneratorAgent()
    
    # The JSON file path saved by the extractor
    json_file_path = os.path.join(os.path.dirname(__file__), "agents", "topic_extractor", "extracted_topics.json")
    
    try:
        final_file = generator.process_topics(json_file_path)
    except Exception as e:
        print(f"Error during content generation: {e}")
        return

    # 3. Google Doc Creation
    print("\n--- Step 3: Creating Google Document ---")
    doc_agent = GoogleDocAgent()
    try:
        doc_url = doc_agent.create_doc_from_file(final_file)
        print(f"\n=== Pipeline Completed Successfully! ===")
        print(f"Your Google Doc is ready: {doc_url}")
    except Exception as e:
        print(f"Error during Google Doc creation: {e}")

if __name__ == "__main__":
    # Check for command line argument first
    if len(sys.argv) >= 2:
        pdf_to_process = sys.argv[1]
    else:
        # Get dynamic introduction from LLM
        intro_message = get_llm_introduction()
        print(f"\n{intro_message}")
        
        # Ask interactively
        pdf_to_process = input("\n> ").strip()
        
        # Remove quotes if the user copied a path with them
        if (pdf_to_process.startswith('"') and pdf_to_process.endswith('"')) or \
           (pdf_to_process.startswith("'") and pdf_to_process.endswith("'")):
            pdf_to_process = pdf_to_process[1:-1]

    if not pdf_to_process:
        print("Error: No PDF path provided. Exiting.")
        sys.exit(1)

    if not os.path.exists(pdf_to_process):
        print(f"Error: File '{pdf_to_process}' not found.")
        print("Please check the path and try again.")
        sys.exit(1)

    run_pipeline(pdf_to_process)
