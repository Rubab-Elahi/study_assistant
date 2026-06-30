import os
import json
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables (OPENAI_API_KEY)
load_dotenv()

class ContentGeneratorAgent:
    def __init__(self, api_key=None, prompt_file=None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API Key not found. Please set OPENAI_API_KEY environment variable.")
        self.client = OpenAI(api_key=self.api_key)
        
        # Determine the path for the prompt file
        if prompt_file:
            self.prompt_file = prompt_file
        else:
            # Default to 'content_generator_prompt.txt' in the same directory as this script
            self.prompt_file = os.path.join(os.path.dirname(__file__), "content_generator_prompt.txt")
        
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self):
        """Loads the prompt template from the external file."""
        if os.path.exists(self.prompt_file):
            with open(self.prompt_file, "r") as f:
                return f.read().strip()
        else:
            print(f"Warning: Prompt file '{self.prompt_file}' not found. Using default internal prompt.")
            return (
                "You are a professional academic content creator. "
                "Generate detailed study notes for the following topic: '{topic_name}'.\n"
                "Sub-topics to cover: {sub_topics}\n\n"
                "The content should be clear, detailed, and formatted with headings, bullet points, and definitions. "
                "Focus on depth and academic accuracy."
            )

    def generate_content_for_topic(self, topic_name, sub_topics):
        """Generates detailed academic content for a given topic."""
        print(f"Generating content for: {topic_name}...")
        
        # Prepare sub-topics as a string
        sub_topics_str = ", ".join(sub_topics) if sub_topics else "None"
        
        # Format the prompt with the topic and sub-topics
        try:
            formatted_prompt = self.prompt_template.format(
                topic_name=topic_name, 
                sub_topics=sub_topics_str
            )
        except KeyError as e:
            print(f"Error formatting prompt: Missing placeholder {e}. Using raw template.")
            formatted_prompt = self.prompt_template

        # Combine system and user prompt for reasoning models
        full_prompt = "You are a helpful academic assistant.\n\n" + formatted_prompt

        response = self.client.chat.completions.create(
            model="gpt-5.4-mini",
            reasoning_effort="medium",
            messages=[
                {"role": "user", "content": full_prompt}
            ],
            max_completion_tokens=8192
        )

        content = response.choices[0].message.content
        if not content:
            print(f"Warning: Empty response for topic '{topic_name}'")
        return content

    def process_topics(self, json_file):
        """Reads JSON data and generates content for all topics."""
        if not os.path.exists(json_file):
            raise FileNotFoundError(f"Topics file not found: {json_file}")

        with open(json_file, "r") as f:
            data = json.load(f)

        course_title = data.get("course_title", "Course_Content")
        topics = data.get("topics", [])

        all_content = f"# Course Study Notes: {course_title}\n\n"

        for topic in topics:
            name = topic.get("topic_name")
            subs = topic.get("sub_topics", [])
            content = self.generate_content_for_topic(name, subs)
            all_content += f"## {name}\n\n{content}\n\n---\n\n"

        # Save to text file in an agent-specific directory to keep root clean
        output_dir = os.path.join(os.path.dirname(__file__), "generated_notes")
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"{course_title.replace(' ', '_')}_Content.txt")
        with open(output_file, "w") as f:
            f.write(all_content)
        
        print(f"\nFinal content saved to: {output_file}")
        return output_file

if __name__ == "__main__":
    # Default path relative to this script
    default_json = os.path.join(os.path.dirname(__file__), "..", "topic_extractor", "extracted_topics.json")
    
    agent = ContentGeneratorAgent()
    try:
        agent.process_topics(default_json)
    except Exception as e:
        print(f"Error: {e}")
