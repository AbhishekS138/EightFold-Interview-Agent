# agent/context_tracker.py

class ContextTracker:
    """
    Tracks themes, technologies, contradictions, and missing info.
    Very lightweight but helps agentic behaviour.
    """

    def __init__(self):
        self.answers = []
        self.keywords = set()

    def add_answer(self, answer: str):
        self.answers.append(answer)
        for word in answer.split():
            cleaned = word.lower().strip(",.!?")
            if cleaned.isalpha() and len(cleaned) > 3:
                self.keywords.add(cleaned)

    def detect_contradiction(self, answer: str) -> bool:
        """
        Extremely rough heuristic: check if answer contains a keyword not seen before
        that contradicts earlier tech themes.
        """
        contradictory_pairs = [
            ("python", "java"),
            ("frontend", "backend"),
            ("docker", "no-container"),
            ("aws", "no-cloud"),
        ]

        a = answer.lower()
        for a1, a2 in contradictory_pairs:
            if a1 in a and any(a2 in prev.lower() for prev in self.answers):
                return True
            if a2 in a and any(a1 in prev.lower() for prev in self.answers):
                return True

        return False

    def missing_depth(self, answer: str) -> bool:
        """
        Detect if depth keywords are missing.
        """
        depth_keywords = ["because", "so that", "therefore", "root cause", "bottleneck", "optimised"]
        low = answer.lower()
        return not any(k in low for k in depth_keywords)
