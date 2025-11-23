# app.py
# CLI entrypoint for Interview Practice Partner.
# Coded by Abhishek Sahoo
#
# Uses InterviewSession to run an interactive mock interview and then
# generates a final feedback report using the session's LLM.

import sys
from agent.interview_flow import InterviewSession
from agent.feedback import generate_feedback_report

def choose(prompt: str, options: list[str]) -> str:
    """
    Show a simple numbered menu and return the chosen option.
    Defaults to the first option if the user presses Enter or provides invalid input.
    """
    print(prompt)
    for i, o in enumerate(options, start=1):
        print(f"{i}. {o}")
    choice = input("Select option number (enter for default 1): ").strip()
    if choice == "":
        return options[0]
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(options):
            return options[idx]
    except Exception:
        pass
    print("Invalid choice, defaulting to the first option.")
    return options[0]


def main() -> None:
    """Run the interactive interview CLI session."""
    print("=== Interview Practice Partner (CLI) ===\n")

    role = choose("Choose role:", ["software_engineer", "sales", "retail_associate"])

    name = input("\nWhat's your name? (press Enter to skip): ").strip()
    session = InterviewSession(role=role)
    if name:
        session.set_user_name(name)

    # Generate and show a short dynamic intro from the agent
    intro = session.generate_intro()
    print("\n" + intro)
    ready = input("\nType 'yes' to start or anything else to cancel: ").strip().lower()
    if ready not in ("yes", "y", ""):
        print("\nInterview cancelled by user. Exiting.")
        return

    print("\nStarting interview. Type 'END' to finish early.\n")

    last_answer = None

    # Main interview loop
    while not session.finished():
        q = session.next_question(last_answer)
        if not q:
            print("\n[Agent] Unable to produce the next question. Ending session.")
            break

        print("\nInterviewer:", q)
        ans = input("Your answer: ").strip()
        if ans.lower() in ("end", "exit", "quit"):
            print("\nEnding interview early at user request.\n")
            break

        session.record_answer(ans)
        last_answer = ans

    # Wrap up and generate feedback report
    print("\nInterview finished. Generating feedback...\n")
    data = session.summary()
    report = generate_feedback_report(data, session.llm)
    print(report)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted. Exiting.")
        sys.exit(0)