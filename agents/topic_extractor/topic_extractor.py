import os
import json
import base64
from io import BytesIO
from pdf2image import convert_from_path
from openai import OpenAI
from PIL import Image
from dotenv import load_dotenv
# Load environment variables (OPENAI_API_KEY)
load_dotenv()
class TopicExtractorAgent:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API Key not found. Please set OPENAI_API_KEY environment variable.")
        self.client = OpenAI(api_key=self.api_key)
    def pdf_to_images(self, pdf_path):
        """Converts PDF pages to a list of PIL Image objects."""
        print(f"Converting {pdf_path} to images...")
        images = convert_from_path(pdf_path)
        return images
    def encode_image(self, image):
        """Encodes a PIL image to a base64 string."""
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode('utf-8')
    def extract_topics(self, pdf_path):
        """Processes the PDF and extracts course topics using OpenAI GPT-4o."""
        images = self.pdf_to_images(pdf_path)
        
        content = [
            {
                "type": "text",
                "text": (
                    "You are an expert academic assistant. "
                    "Read the provided course outline images and extract the course title and all topics/sub-topics. "
                    "Return the data in a strict JSON format with the following structure:\n"
                    "{\n"
                    "  \"course_title\": \"Full name of the course\",\n"
                    "  \"topics\": [\n"
                    "    {\n"
                    "      \"topic_name\": \"Name of the main topic\",\n"
                    "      \"sub_topics\": [\"Sub-topic 1\", \"Sub-topic 2\"]\n"
                    "    }\n"
                    "  ]\n"
                    "}\n"
                    "Only return the JSON object, nothing else."
                )
            }
        ]
        # Add images to the content
        for i, img in enumerate(images):
            print(f"Encoding page {i+1}...")
            base64_image = self.encode_image(img)
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{base64_image}"
                }
            })
        print("Sending request to OpenAI (gpt-5.4-mini)...")
        response = self.client.chat.completions.create(
            model="gpt-5.4-mini",
            reasoning_effort="medium",
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            max_completion_tokens=2048
        )
        
        raw_response = response.choices[0].message.content
        print(f"Raw response length: {len(raw_response or '')}")
        
        result = self._clean_json_response(raw_response)
        
        # Save to file
        output_file = os.path.join(os.path.dirname(__file__), "extracted_topics.json")
        with open(output_file, "w") as f:
            json.dump(result, f, indent=2)
        print(f"Results saved to {output_file}")
        
        return result

    def _clean_json_response(self, raw_response):
        """Strips markdown code blocks and parses JSON."""
        if not raw_response:
            raise ValueError("Model returned an empty response.")

        cleaned = raw_response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned.split("```json", 1)[1]
        if "```" in cleaned:
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}. Raw response snippet: {raw_response[:200]}...")
            # If it's not valid JSON, try to find a { ... } block
            import re
            match = re.search(r'(\{.*\})', cleaned, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except:
                    pass
            raise ValueError("Failed to parse valid JSON from model response.")
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python topic_extractor.py <pdf_path>")
        sys.exit(1)
    pdf_file = sys.argv[1]
    if not os.path.exists(pdf_file):
        print(f"Error: File {pdf_file} not found.")
        sys.exit(1)
    try:
        agent = TopicExtractorAgent()
        result = agent.extract_topics(pdf_file)
        print("\nExtracted JSON:")
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}")
