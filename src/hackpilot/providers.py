from pathlib import Path

STATE_DIR = Path(".hackpilot")

def ask(prompt: str) -> str:
    """Paste mode provider: writes prompt to .hackpilot/prompt.md, waits for Enter, reads .hackpilot/reply.md."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    
    prompt_path = STATE_DIR / "prompt.md"
    reply_path = STATE_DIR / "reply.md"
    
    prompt_path.write_text(prompt, encoding="utf-8")
    
    print(f"\n[Hackpilot Paste Mode]")
    print(f"1. Prompt written to: {prompt_path.absolute()}")
    print(f"2. Provide this prompt to your LLM and save the response to: {reply_path.absolute()}")
    input("Press Enter once reply.md is ready...")
    
    if reply_path.exists():
        return reply_path.read_text(encoding="utf-8")
    return ""
