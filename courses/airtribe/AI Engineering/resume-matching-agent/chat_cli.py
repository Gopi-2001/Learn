"""chat_cli.py - talk to the agent in the terminal.
  python chat_cli.py        chat with the agent
  python chat_cli.py test   run 6 test conversations and save them to test_results.md
"""
import sys

from matching_agent import build_graph, run_turn, new_state

# {name1} and {name2} are replaced by the names of the current top 2 candidates
SCENARIOS = [
    ("1. Simple query, then side-by-side comparison", [
        "Find me candidates with React and 3+ years experience",
        "Compare the top 3 matches side by side",
    ]),
    ("2. Full job description, then a 'why' question", [
        "Job: Backend Developer. We need Python, FastAPI and PostgreSQL. Docker and AWS are nice to have. Minimum 4 years.",
        "Why did {name1} rank higher than {name2}?",
    ]),
    ("3. Refinement (re-rank + explain the changes)", [
        "Looking for a frontend developer with React and JavaScript, 2+ years",
        "Also require TypeScript and make it 5+ years of experience",
    ]),
    ("4. Interview questions", [
        "I need a DevOps engineer with Docker, Kubernetes and AWS. Terraform is a plus.",
        "Give me interview questions for {name1}",
    ]),
    ("5. Borderline candidates and improvement tips", [
        "Find a data scientist with Python, SQL and TensorFlow. Spark is nice to have. 3+ years.",
        "Which candidates are borderline and what should they improve?",
    ]),
    ("6. Long conversation: refine, compare, explain", [
        "Full stack developer with React, Node.js and MongoDB, 3+ years",
        "Make AWS a must-have",
        "Compare the top 3",
        "Why did {name1} rank above {name2}?",
    ]),
]


def chat(graph):
    state = new_state()
    print("=== Resume Matching Agent ===")
    print("Paste a job description or type a request, for example:")
    print("  Find me candidates with React and 3+ years experience")
    print("Type 'reset' for a new search, 'quit' to exit.\n")

    while True:
        user_text = input("You: ").strip()
        if user_text == "":
            continue
        if user_text.lower() in ["quit", "exit"]:
            break
        if user_text.lower() == "reset":
            state = new_state()
            print("Started a new search.\n")
            continue

        print("\n(agent is working, this can take a minute...)")
        state = run_turn(graph, state, user_text)
        print("\n--- Agent reasoning ---")
        for step in state["thoughts"]:
            print(" *", step)
        print("\n--- Agent answer ---")
        print(state["answer"], "\n")


def run_tests(graph):
    output = "# Test results\n"
    for title, messages in SCENARIOS:
        print("Running:", title)
        output += "\n\n# Scenario " + title + "\n"
        state = new_state()
        for message in messages:
            if state["shortlist"]:                        # fill in the real names
                message = message.replace("{name1}", state["shortlist"][0]["name"])
                message = message.replace("{name2}", state["shortlist"][1]["name"])
            state = run_turn(graph, state, message)
            output += "\n**User:** " + message + "\n\n*Agent reasoning:*\n"
            for step in state["thoughts"]:
                output += "- " + step + "\n"
            output += "\n**Agent:**\n\n" + state["answer"] + "\n"

    with open("test_results.md", "w", encoding="utf-8") as f:
        f.write(output)
    print("Done. Open test_results.md")


if __name__ == "__main__":
    graph = build_graph()
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_tests(graph)
    else:
        chat(graph)
