# app.py
"""
Interview Practice Partner - CLI entrypoint (upgraded adaptive agent)
Uses the adaptive InterviewSession (LLM-driven questions, follow-ups, short-term memory).

Assignment brief local path (for README / submission reference):
/mnt/data/AI Agent Building Assignment - Eightfold.pdf
"""
import sys
from agent.interview_flow import InterviewSession
from agent.feedback import generate_feedback_report

# Local path to the assignment brief (provided by user / uploaded file)
ASSIGNMENT_BRIEF_PATH = "/mnt/data/AI Agent Building Assignment - Eightfold.pdf"

def choose(prompt, options):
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
    print("Invalid choice, picking first.")
    return options[0]

def main():
    print("=== Interview Practice Partner (CLI) ===\n")
    print(f"(Assignment brief available at: {ASSIGNMENT_BRIEF_PATH})\n")

    role = choose("Choose role:", ["software_engineer", "sales", "retail_associate"])

    name = input("\nWhat's your name? (press Enter to skip): ").strip()
    session = InterviewSession(role=role)
    if name:
        session.set_user_name(name)

    # Generate and show dynamic intro
    intro = session.generate_intro()
    print("\n" + intro)
    ready = input("\nType 'yes' to start or anything else to cancel: ").strip().lower()
    if ready not in ("yes", "y", ""):
        print("\nInterview cancelled by user. Exiting.")
        return

    print("\nStarting interview. Type 'END' to finish early.\n")

    # We will keep the last_answer and pass it to next_question() each loop.
    last_answer = None

    while not session.finished():
        # Ask the next question. For the first iteration, pass None.
        q = session.next_question(last_answer)
        # If the LLM returned something empty or None, break to avoid infinite loop
        if not q:
            print("\n[Agent] Unable to produce the next question. Ending session.")
            break

        print("\nInterviewer:", q)
        ans = input("Your answer: ").strip()
        if ans.lower() in ("end", "exit", "quit"):
            print("\nEnding interview early at user request.\n")
            break

        # Record answer and set it as last_answer for the next iteration
        session.record_answer(ans)
        last_answer = ans

    # End of interview: generate feedback
    print("\nInterview finished. Generating feedback...\n")
    data = session.summary()
    report = generate_feedback_report(data["questions"], data["answers"])
    print(report)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted. Exiting.")
        sys.exit(0)
