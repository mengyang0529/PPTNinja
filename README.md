# PPTNinja 🚀

PPTNinja is an AI-powered tool that automates the creation of PowerPoint presentations from initial ideas to final slides. It leverages multiple AI agents to generate, review, and transform ideas into professional presentations based on customizable templates.

This project draws inspiration from [The AI Scientist](https://github.com/SakanaAI/AI-Scientist) and [PPTAgent](https://github.com/icip-cas/PPTAgent), combining automated ideation, review, and slide composition pipelines.

![PPTNinja Logo](doc/logo.png)

## Installation

### Prerequisites

- Python 3.11 or higher
- pip package manager

### Setup Environment

1. Clone the repository:
```bash
git clone <repository-url>
cd PPTNinja
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:

#### Option 1: Using OpenAI API
```bash
export OPENAI_API_KEY="your-openai-api-key"
```

#### Option 2: Using Free Gemini API (Recommended)

Google's Gemini API offers a generous free tier that's perfect for getting started:

1. **Get your free Gemini API key**:
   - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Sign in with your Google account
   - Click "Create API Key" to generate your free key
   - The free tier includes:
     - 15 requests per minute
     - 1 million tokens per minute
     - 1,500 requests per day

2. **Configure Gemini API**:
```bash
export OPENAI_API_KEY="your-gemini-api-key"
```

3. **Set the model configuration** (add to your environment or modify the code):
```bash
export DEFAULT_LLM="gemini-1.5-flash"  # Fast and efficient
# or
export DEFAULT_LLM="gemini-1.5-pro"   # More capable for complex tasks
```

For detailed Gemini setup instructions, see [GEMINI_SETUP.md](GEMINI_SETUP.md).

### Verify Installation

Test your setup by running:
```bash
python -c "from multi_agent.ideaninja import generate_ideas; print('Installation successful!')"
```

## Features

- **Automated Idea Generation**: Uses AI to generate presentation ideas and proposals
- **Intelligent Review System**: Reviews and selects the best presentation ideas
- **Template-Based Generation**: Creates presentations using customizable PPTX templates
- **Multi-Agent Architecture**: Employs specialized AI agents for different aspects of presentation creation:
  - Editor
  - Coder
  - Content Organizer
  - Layout Selector

## System Requirements

- Python 3.8 or higher
- API key for either OpenAI or Google Gemini (free tier available)
- Dependencies listed in requirements.txt

## Project Structure

```
├── launch_ninja.py        # Main entry point
├── multi_agent/           # Core AI agent modules
│   ├── ideaninja/        # Idea generation and review
│   └── pptagent/         # Presentation generation
├── template/            # PPTX templates and prompts
└── requirements.txt      # Project dependencies
```

## How It Works

1. **Idea Generation**: The system starts by generating presentation ideas using AI models
2. **Idea Review**: Generated ideas are reviewed and the best one is selected
3. **Draft Creation**: Creates a structured outline for the presentation
4. **Presentation Generation**: Transforms the outline into a complete presentation using:
   - Content organization
   - Layout selection
   - Slide generation
   - Template application

### Flow Overview (Mermaid)

```mermaid
flowchart LR
  Start([Start]) --> A[Select PPTX Template Style]
  A --> B[Generate a submitter to generate ideas] 
  B --> C[Create a reviewer to make decisions]
  C --> D[Create a drafter to write up draft]
  D --> E[Generate Slides via PPTAgent/Builder]
  E --> End([Done])
```

## Usage

After completing the installation steps above, you can run the presentation pipeline:


```bash
python launch_ninja.py --template-dir template --output-dir output --slides-count 10
```

## Configuration

- **Template Directory**: Contains PPTX templates and prompt configurations
- **Output Directory**: Where generated files are saved
- **Slides Count**: Number of slides to generate
- **Skip Steps**: Optional steps to skip in the pipeline

## Pipeline Steps

1. Generate initial presentation proposals
2. Review and select the best proposal
3. Create presentation draft outline
4. Generate final presentation using PPT Agent
5. Apply template-based formatting

## Future Work
- **Automatic Generate Roles from Task Description**: We are going to prepare a UI that allows users to input a task and select a PPT template
- **Automatic Template Parsing**: Convert PPTX styles to JSON-based layout configuration automatically
- **Extended Shape Support**: Add more PPTX shape types for richer visual content
- **AI-Driven Infographic Generation**: Search relevant data and generate charts or visual elements automatically
- **IdeaNinja Generalization**: Refactor IdeaNinja module to be more generic and configurable:
  - Move all prompts to external JSON configuration files
  - Support custom prompt templates for different use cases
  - Create a unified prompt configuration interface

## License

This project is licensed under both MIT and proprietary licenses. See LICENSE and LICENSE-MIT files for details.
