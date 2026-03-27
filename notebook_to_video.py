#!/usr/bin/env python3
import os
import sys
import argparse
import time
from playwright.sync_api import sync_playwright
from gemini_to_video import run_pipeline as run_script_to_video
from dotenv import load_dotenv

def scrape_notebook_lm(notebook_url, query):
    """
    Connects to an EXISTING Chrome instance and automates the chat.
    """
    with sync_playwright() as p:
        print("\n--- BROWSER AUTOMATION MODE ---")
        print("Connecting to your managed Chrome browser (port 9222)...", flush=True)
        try:
            # Connect to the browser opened manually with remote-debugging-port=9222
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            
            # Find the NotebookLM page if it's already open, otherwise create it
            page = None
            for p_obj in context.pages:
                if "notebooklm.google.com" in p_obj.url:
                    page = p_obj
                    print("Found existing NotebookLM tab. Using it.", flush=True)
                    break
            
            if not page:
                page = context.new_page()
                print(f"Navigating to: {notebook_url}", flush=True)
                page.goto(notebook_url)
        except Exception as e:
            print(f"Error: Could not connect to Chrome. Ensure you ran the command:\n/Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222 --user-data-dir=\"{os.getcwd()}/chrome_session\"\n")
            sys.exit(1)
        
        print("\nLooking for NotebookLM response...", flush=True)
        
        # Strategy: Hunt for the response text using any means necessary
        def find_best_content():
            # 1. Try specific known selectors first
            selectors = [
                'div[role="log"] div.response-text',
                '.model-response-content',
                '.chat-message-ai .message-content',
                'div[aria-label*="response"]',
                '.response-content',
                '.response-text',
                'main .response-content',
                'div[role="article"]'
            ]
            for selector in selectors:
                try:
                    elements = page.query_selector_all(selector)
                    if elements:
                        text = elements[-1].inner_text().strip()
                        if len(text) > 300:
                            return text
                except: continue

            # 2. Heuristic: Look for long text blocks in the center area
            try:
                # Get all visible text blocks
                all_text = page.inner_text("body")
                # Split by double newline to find paragraphs
                blocks = [b.strip() for b in all_text.split('\n\n') if len(b.strip()) > 200]
                
                # Exclude common sidebar/footer text patterns
                filtered = [b for b in blocks if not any(x in b.lower() for x in ["copyright", "terms of service", "privacy policy", "notebook id"])]
                
                if filtered:
                    # Return the last substantial block (likely the latest AI response)
                    return filtered[-1]
            except: pass
            
            return None

        last_response_text = find_best_content()
        
        if not last_response_text:
            print("Could not find existing response. Attempting to send query...", flush=True)
            input_selectors = 'div[contenteditable="true"], div[role="textbox"], textarea, [aria-label*="chat"]'
            try:
                page.wait_for_selector(input_selectors, timeout=10000)
                inputs = page.query_selector_all(input_selectors)
                target_input = None
                for candidate in inputs:
                    if candidate.is_visible() and not (candidate.get_attribute("disabled") or candidate.get_attribute("readonly") == "true"):
                        target_input = candidate
                        break
                
                if target_input:
                    print(f"Sending query: {query}", flush=True)
                    target_input.click()
                    page.keyboard.type(query)
                    page.keyboard.press("Enter")
                    print("Query sent. Waiting 60s for AI to respond...", flush=True)
                    
                    # Periodic checking for content so we don't have to wait the full 60s if it's fast
                    for _ in range(12):
                        time.sleep(5)
                        last_response_text = find_best_content()
                        if last_response_text:
                            print("Context captured!", flush=True)
                            break
                else:
                    print("Warning: No active (enabled) chat input found.", flush=True)
            except Exception as e:
                print(f"Interaction warning: {e}")

        if not last_response_text:
            print("Final Fallback: Extracting all text from main content area...", flush=True)
            content = page.inner_text("body")
            # Grab everything over 150 chars that isn't a single line
            candidates = [l.strip() for l in content.split('\n') if len(l.strip()) > 150]
            if candidates:
                last_response_text = "\n".join(candidates[-5:])

        print("\n--- Extracted Context ---", flush=True)
        print(last_response_text[:500] + "..." if last_response_text else "FAILED TO EXTRACT", flush=True) 
        print("--------------------------\n", flush=True)
        
        return last_response_text

def main():
    parser = argparse.ArgumentParser(description="Automate Video: NotebookLM -> Gemini -> Video")
    parser.add_argument("notebook_url", help="The URL of your NotebookLM notebook")
    parser.add_argument("query", help="What you want to ask NotebookLM")
    args = parser.parse_args()

    # 1. Scrape NotebookLM
    context_text = scrape_notebook_lm(args.notebook_url, args.query)

    if not context_text or len(context_text) < 50:
        print("Error: Context extraction failed. Please ensure the answer is visible in Chrome.")
        sys.exit(1)

    # 2. Generate Video Script
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")
    
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    
    # Automatic Model Discovery to avoid 404
    print("Finding available Gemini models...", flush=True)
    try:
        available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        model_id = next((m for m in ["models/gemini-1.5-flash", "models/gemini-1.5-pro", "models/gemini-pro"] if m in available_models), available_models[0])
        
        print(f"Using model: {model_id}", flush=True)
        model = genai.GenerativeModel(model_id)
        
        prompt = (
            f"Context from research:\n{context_text}\n\n"
            f"User Goal: {args.query}\n\n"
            "TASK: Generate a professional video script based ONLY on the context provided. "
            "The output must be in ENGLISH ONLY. Do not include summaries in other languages. "
            "Use the following format for each scene:\n"
            "[Visual: <description of visual element>]\n"
            "[Audio - Narrator:] <narration text>\n\n"
            "Provide 5-8 scenes. Do not include any other text, introductions, or conclusions."
        )
        
        response = model.generate_content(prompt)
        script_text = response.text.strip()
        print("\n--- Generated Video Script ---")
        print(script_text)
        
        # 3. Build Video
        run_script_to_video(script_text)
    except Exception as e:
        print(f"Gemini Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
