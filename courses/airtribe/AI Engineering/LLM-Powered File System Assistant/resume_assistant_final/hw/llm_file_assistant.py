# llm_file_assistant.py
# Lets an LLM (through OpenRouter) use the tools from fs_tools.py.
#
# How it works:
# 1. We send the user's question and the list of tools to the LLM.
# 2. The LLM can answer, or ask us to run a tool.
# 3. If it asks for a tool, we run the function and send the result back.
# 4. We repeat until the LLM gives a normal text answer.

import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from fs_tools import read_file, list_files, write_file, search_in_file

load_dotenv()  # reads OPENROUTER_API_KEY from the .env file

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)
MODEL = "openai/gpt-4o-mini"

# Connects the tool name (a string) to the real Python function
available_functions = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}

# This tells the LLM what tools exist and what arguments they need
tools = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List the files in a folder. Use this first to see which resumes exist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Folder name, for example 'resumes'"},
                    "extension": {"type": "string", "description": "Optional filter, for example '.pdf'"},
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a PDF, TXT or DOCX file and return its text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Path of the file, for example 'resumes/resume_john_doe.pdf'"},
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text into a file. Use it to save summaries.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Where to save, for example 'summaries/john_summary.txt'"},
                    "content": {"type": "string", "description": "The text to write"},
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": "Search for a keyword in one file. Returns the matches with the text around them.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Path of the file to search"},
                    "keyword": {"type": "string", "description": "Word to look for, for example 'Python'"},
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
]


def ask(user_message, messages):
    """Send a question to the LLM and run tools until we get the final answer."""
    messages.append({"role": "user", "content": user_message})

    # the limit stops the loop if the LLM keeps calling tools forever
    for step in range(10):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
        )
        message = response.choices[0].message

        # no tool calls means this is the final answer
        if not message.tool_calls:
            messages.append({"role": "assistant", "content": message.content})
            return message.content

        # save the LLM's tool request in the conversation
        messages.append(message)

        # run each tool the LLM asked for
        for tool_call in message.tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            print("  -> LLM called tool:", name, args)

            if name in available_functions:
                try:
                    result = available_functions[name](**args)
                except Exception as e:
                    result = {"status": "error", "message": str(e)}
            else:
                result = {"status": "error", "message": "Unknown tool: " + name}

            # file text can be very long, so we cut it before sending it back
            result_text = json.dumps(result)[:15000]

            # send the tool result back to the LLM
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result_text,
            })

    return "Stopped: too many tool calls."


def main():
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant that works with resume files. "
                "The resumes are in the 'resumes' folder. Save summaries in the 'summaries' folder. "
                "Always use the tools to get real file data. "
                "If a file has an error, tell the user and continue with the other files."
            ),
        }
    ]

    print("Resume File Assistant. Type 'exit' to quit.")
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() == "exit":
            break

        answer = ask(user_input, messages)
        print("\nAssistant:", answer)


if __name__ == "__main__":
    main()
