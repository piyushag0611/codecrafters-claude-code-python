import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    functions = {
        "Read" : Read,
        "Write" : Write,
        "Bash" : Bash
    }


    tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "Read",
                        "description": "Read and return the contents of a file",
                        "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                            "type": "string",
                            "description": "The path to the file to read"
                            }
                        },
                        "required": ["file_path"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Write content to a file",
                        "parameters": {
                        "type": "object",
                        "required": ["file_path", "content"],
                        "properties": {
                                "file_path": {
                                "type": "string",
                                "description": "The path of the file to write to"
                                },
                                "content": {
                                "type": "string",
                                "description": "The content to write to the file"
                                }
                            }
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Bash",
                        "description": "Execute a shell command",
                        "parameters": {
                        "type": "object",
                        "required": ["command"],
                        "properties": {
                                "command": {
                                "type": "string",
                                "description": "The command to execute"
                                }
                            }
                        }
                    }
                }
            ]

    messages = [{"role": "user", "content": args.p}]


    while True:

        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools = tools
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        tool_calls = chat.choices[0].message.tool_calls

        if (tool_calls and len(tool_calls)>0):

            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": tool_calls
            })

            for tool_call in tool_calls:
                function_name = tool_call.function.name
                argument = tool_call.function.arguments
                message_content = functions[function_name](argument)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": message_content
                })

        else:
            print(chat.choices[0].message.content)
            break
    


def Read(arguments):

    file_path = json.loads(arguments)["file_path"]
    message = ""
    with open(file_path, "r") as f:
        message = f.read()
    return message


def Write(arguments):

    json_arguments = json.loads(arguments)
    file_path = json_arguments["file_path"]
    content = json_arguments["content"]
    with open(file_path, "w") as f:
        f.write(content)
    return content

def Bash(arguments):

    command = json.loads(arguments)["command"]
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True
    )
    if (result.returncode==0):
        return result.stdout
    else:
        return result.stderr


if __name__ == "__main__":
    main()
