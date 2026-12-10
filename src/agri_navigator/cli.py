"""Command-line interface.   Run:  python -m agri_navigator.cli   (from the src/ folder)"""
from __future__ import annotations
import sys
from .agent import Agent, HELP


def main(argv: list[str] | None = None) -> int:
    show_trace = "--trace" in (argv or sys.argv[1:])
    agent = Agent(llm=False if '--no-llm' in (argv or sys.argv[1:]) else 'auto')
    print("Agricultural Knowledge Navigator (sample knowledge base)  - type /help, /quit to exit")
    print(f"[mode] {agent.llm_status}" + (f" (model: {agent.llm.model})" if getattr(agent.llm, "model", None) else ""))
    while True:
        try:
            line = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            return 0
        if line.strip().lower() in ("/quit", "/exit", "quit", "exit"):
            print("Bye!")
            return 0
        reply = agent.respond(line)
        print("\nBot:", reply.text)
        if show_trace:
            print("  [trace]", *reply.trace, sep="\n   - ")


if __name__ == "__main__":
    sys.exit(main())
