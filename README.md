# Local Research Agent

A lightweight Python research assistant that leverages a local LLM (via **Ollama**) and a set of simple web tools to autonomously explore a topic, gather information, and generate a structured markdown report.

The agent is driven by prompt engineering and loop logic inside `localResearchAssistant.py`: it repeatedly asks the model which tool to use next (`web_search`, `fetch_page`, or `save_report`), executes the request, feeds the results back to the model, and continues until it decides the research is finished.

## Features

- 🔍 **Web search** using DuckDuckGo (via `duckduckgo_search` library) to collect top results.
- 📄 **Page fetching** with `requests` + `BeautifulSoup` + `markdownify`, converting HTML to trimmed markdown.
- 💾 **Report generation** saves a complete, timestamped Markdown document under `reports/`.
- 🔄 **Conversation loop** ensures the model can perform multi-step reasoning and data gathering.
- 🔧 Tool invocation validation and JSON extraction makes operation robust even when the model adds explanatory text.

## Installation

1. **Clone the repository** (or copy the script into a directory):
   ```bash
   git clone <your-repo-url> "Local Research Agent"
   cd "Local Research Agent"
   ```

2. **Create a Python environment** (recommended):
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate    # Windows
   # source .venv/bin/activate  # macOS / Linux
   ```

3. **Install dependencies**:
   ```bash
   pip install ollama duckduckgo_search requests beautifulsoup4 markdownify
   ```
   > The script also uses `json`, `datetime`, and `pathlib` from the standard library.

4. **Install Ollama** and ensure the `ollama` command is available. See https://ollama.com/docs for setup instructions. The model `gemma3:4b` is used by default.

## Usage

Run the script with Python and provide a research topic when prompted:

```bash
python localResearchAssistant.py
```

Example session:

```
Enter research topic: monetization strategies for solo AI developers

--- Step 1/15 ---
Raw response: {"tool": "web_search", "input": "monetization strategies for solo AI developers"}
 -> Executing: web_search('monetization strategies for solo AI developers')
 -> Result: 1500 chars
…
 -> report saved at C:\...\reports\research_report_20260301_023641.md

✓ Research complete! Report saved at: C:\...\reports\research_report_20260301_023641.md
```

The agent will automatically create a `reports/` directory and save the final markdown report with a timestamped filename. You can inspect or edit the report using any text editor.

### Customizing

- Change the `model` parameter in `run_research_agent` to another Ollama model.
- Adjust `max_steps` or `temperature` to control the agent's behavior.
- Add new tools by updating the `TOOLS` dictionary and writing the corresponding function.

## Troubleshooting<br/>

- **`TypeError: 'dict' object is not callable`**: Make sure you are running the latest version—this issue was fixed by proper tool lookup.
- **No `reports` directory**: The folder is created on the first call to `save_report`. Run the agent until it invokes that tool or manually call `save_report()`.
- **Ollama errors**: Ensure Ollama is running locally and you can interact with it outside the script.

## License

This project is provided as-is under the MIT License. Feel free to adapt the code for your own research automation or experimentation with locally-hosted LLMs.

---

Happy researching! 🚀