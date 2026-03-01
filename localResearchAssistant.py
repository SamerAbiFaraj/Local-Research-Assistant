import ollama
import json
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify 
from duckduckgo_search import DDGS
from datetime import datetime
from pathlib import Path


# ---TOOLS---       

def web_search(query: str) -> str:
    """Search the web for the given query and return a summary of the results."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        return "\n\n".join(
            f"[{i+1}] {r['title']}\nURL: {r['href']}\n{r['body']}" 
            for i, r in enumerate(results)
        )
    except Exception as e:
        return f"Error during web search: {str(e)}"
    
def fetch_page(url: str) -> str:
    """Fetch the content of a web page and return it as markdown."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        for tag in soup(["header", "nav", "footer", "script", "style"]):
            tag.decompose()
        
        main = soup.find('main') or soup.find("article") or soup.body
        text = markdownify(str(main))
        return text[:4000] + ("\n[Page truncated]" if len(text) > 4000 else "")
    
    except Exception as e:
        return f"Error fetching page: {str(e)}"
    
def save_report(content: str) -> str:
    """Save the research report to a file and return the file path."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"research_report_{timestamp}.md"
        path = Path("reports") / filename
        path.parent.mkdir(exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return str(path.resolve())
    except Exception as e:
        return f"Error saving report: {str(e)}"


TOOLS = {
    "web_search": {
        "description": "Search the web for information related to the research topic.",
        "function": web_search
    },
    "fetch_page": {
        "description": "Fetch the content of a web page and convert it to markdown.",
        "function": fetch_page
    },
    "save_report": {
        "description": "Save the final research report to a markdown file.",
        "function": save_report
    }
}

TOOL_DESCRIPTIONS = """You are a research agent. Your job is to thoroughly research a topic by using tools strategically.

CRITICAL: You must ALWAYS respond with a valid JSON object in this exact format (no other text before or after):
{"tool": "tool_name", "input": "input string"}

Research process:
1. Start with broad searches to understand the topic landscape
2. Fetch specific pages that look most relevant  
3. Do follow-up searches for gaps or sub-questions
4. When you have enough, write a detailed report and save it

Available tools:
- web_search(query): Search the web
- fetch_page(url): Read a full webpage
- save_report(content): Save your final report as a markdown file

When you call save_report, the content should be a complete, well-structured markdown report with:
- An executive summary
- Key findings as sections
- Your assessment or synthesis
- Sources list at the bottom

After saving, give a brief plain-text confirmation of what you found.
"""


def extract_tool_call(content: str):
    """
    Extract JSON tool call from model response.
    Returns (tool_dict, None) on success, or (None, error_message) on failure.
    """
    content = content.strip()
    
    # Try to extract from markdown code blocks first
    if "```" in content:
        # Extract content between code fences
        parts = content.split("```")
        for i, part in enumerate(parts):
            if i % 2 == 1:  # Inside a code block (odd indices)
                candidate = part.strip()
                # Remove "json" language identifier if present
                if candidate.startswith("json"):
                    candidate = candidate[4:].strip()
                try:
                    parsed = json.loads(candidate)
                    if "tool" in parsed and "input" in parsed:
                        return parsed, None
                except json.JSONDecodeError:
                    continue
    
    # Try the whole string as JSON
    try:
        parsed = json.loads(content)
        if "tool" in parsed and "input" in parsed:
            return parsed, None
    except json.JSONDecodeError:
        pass
    
    # Look for JSON object between braces as fallback
    start = content.find('{')
    end = content.rfind('}')
    if start != -1 and end != -1 and start < end:
        candidate = content[start:end+1]
        try:
            parsed = json.loads(candidate)
            if "tool" in parsed and "input" in parsed:
                return parsed, None
        except json.JSONDecodeError:
            pass
    
    return None, f"No valid tool call found in: {content[:200]}"


def run_research_agent(topic: str, max_steps: int = 15):
    """Run the research agent for a given topic."""
    print("Checking available tools:")
    for name, meta in TOOLS.items():
        func = meta.get("function")
        status = "callable" if callable(func) else "NOT callable"
        print(f"  - {name}: {status}")
    print()
    
    messages = [
        {"role": "system", "content": TOOL_DESCRIPTIONS},
        {"role": "user", "content": f"Research topic: {topic}\n\nStart your research by calling a tool."}
    ]
    
    step = 0
    saved_path = None
    
    while step < max_steps:
        step += 1
        print(f"\n--- Step {step}/{max_steps} ---")
        
        response = ollama.chat(
            model="gemma3:4b", 
            messages=messages,
            options={"temperature": 0.1}  # Lower temp for more deterministic JSON
        )  
        
        content = response["message"]["content"].strip()
        print(f"Raw response: {content[:150]}{'...' if len(content) > 150 else ''}")
        
        # Skip empty responses
        if not content:
            print("Warning: Empty response from model, retrying...")
            messages.append({"role": "user", "content": "Please provide a valid tool call. You must respond with JSON only."})
            continue
        
        # Try to extract tool call
        tool_call, error = extract_tool_call(content)
        
        if tool_call is None:
            print(f"\nAgent (no valid tool call): {content[:200]}")
            # Don't append the bad response - give a corrective prompt instead
            messages.append({"role": "user", "content": "Invalid format. You MUST respond with ONLY a JSON object: {\"tool\": \"tool_name\", \"input\": \"input\"}. No other text."})
            continue
        
        # Valid tool call extracted
        tool_name = tool_call["tool"]
        tool_input = tool_call["input"]
        
        print(f" -> Executing: {tool_name}({tool_input[:80]!r})")
        
        # Execute the tool
        if tool_name not in TOOLS:
            error_msg = f"Error: Unknown tool '{tool_name}'"
            print(f" -> {error_msg}")
            messages.append({"role": "assistant", "content": json.dumps(tool_call)})
            messages.append({"role": "user", "content": error_msg})
            continue
            
        func = TOOLS[tool_name]["function"]
        try:
            result = func(tool_input)
        except Exception as e:
            result = f"Error executing {tool_name}: {str(e)}"
        
        print(f" -> Result: {len(result)} chars")
        
        # Add the tool call to history (as JSON string)
        messages.append({"role": "assistant", "content": json.dumps(tool_call)})
        
        if tool_name == "save_report":
            print(f" -> Report saved at: {result}")
            saved_path = result
            # Add result and get final confirmation
            messages.append({"role": "user", "content": f"Tool result: {result}\n\nPlease confirm what you found and summarize the research."})
            final = ollama.chat(
                model="gemma3:4b", 
                messages=messages,
                options={"temperature": 0.3}
            )
            print(f"\nAgent: {final['message']['content']}")
            break
        else:
            # Add tool result as user message for next iteration
            messages.append({"role": "user", "content": f"Tool result:\n{result}"})
    
    if saved_path:
        print(f"\n✓ Research complete! Report saved at: {saved_path}")
    else:
        print("\n✗ Max steps reached without saving a report.")


if __name__ == "__main__":
    topic = input("Enter research topic: ").strip()
    run_research_agent(topic)