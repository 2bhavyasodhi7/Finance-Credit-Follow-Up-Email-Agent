"""CLI entry point -- runs the agent on all overdue invoices."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from agents.supervisor import run_agent


def main():
    parser = argparse.ArgumentParser(
        description="Finance Credit Follow-Up Email Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                     Run agent with sample data (dry-run mode)
  python main.py --csv invoices.csv  Run agent with a custom CSV file
  python main.py --live              Send real emails (requires SMTP config)
  python main.py --dashboard         Launch the Streamlit dashboard
        """
    )
    parser.add_argument("--csv", type=str, default=None, help="Path to CSV file with invoice records")
    parser.add_argument("--live", action="store_true", help="Disable dry-run mode and send real emails via SMTP")
    parser.add_argument("--dashboard", action="store_true", help="Launch the Streamlit Finance Command Center")

    args = parser.parse_args()

    if args.live:
        config.DRY_RUN_MODE = False
        print("WARNING: LIVE MODE ENABLED -- Real emails will be sent!")

    if args.dashboard:
        import subprocess
        print("Launching Streamlit Finance Command Center...")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])
        return

    results = run_agent(csv_path=args.csv)

    if not results:
        print("No invoices were processed.")
        return

    print(f"\nAgent completed. {len(results)} invoices processed.")
    print(f"View the dashboard: python main.py --dashboard")


if __name__ == "__main__":
    main()
