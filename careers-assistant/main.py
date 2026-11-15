"""Command-line runner. Usage: uv run python main.py "Company name" """
import sys

from agent import MissingConfigError, research_company

if __name__ == "__main__":
    company = " ".join(sys.argv[1:]) or "Anthropic"
    try:
        print("\nAI Response:")
        print(research_company(company))
    except MissingConfigError as e:
        print(f"\nSetup problem: {e}")
    except Exception as e:
        print("\nAgent execution failed.")
        print(f"Error: {e}")
