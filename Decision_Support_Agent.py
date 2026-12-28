import os
import json
from openai import OpenAI
from datetime import datetime
import warnings
import sys

# --- Configuration ---

with open("config.json", "r") as f:
    loaded_config_dict = json.load(f)

OLLAMA_BASE_URL = loaded_config_dict["url"] # OpenAI compatible endpoint
MODEL_NAME = loaded_config_dict["model"] #"gpt-oss:20b"
GUIDELINE_PATH = "./GuidelinesTXT/"
INPUT_FILE = "./input.txt"
MAX_ITERATIONS = loaded_config_dict["iter"]

client = OpenAI(base_url=OLLAMA_BASE_URL,api_key="ollama")

# --- Tool Implementation ---

def GuidelineQuery(guideline_title: str, question: str, patient_case: str) -> str:
    """
    Query a specific guideline document using the LLM.
    """
    filename = guideline_title + ".txt"
    filepath = os.path.join(GUIDELINE_PATH, filename)

    print(f"\n[Tool Execution] Searching Guideline: {guideline_title}")
    print(f"[Tool Execution] Question: {question}\n")

    try:
        # Read the guideline content
        with open(filepath, 'r', encoding='utf-8') as file:
            GuidelineContent = file.read()

        system_prompt = """You are an academic radiation oncology expert that is analyzing the content of a medical guideline document in regard to a given patient case. 
        Your task is to accurately represent the given guideline's recommendations in your answer.
        Please give answer in plain text including the name of the guideline. The answer should be around half a page long and contain potential nuances as well as alternative approaches described in the guideline. Do not add special characters and formatting like "*", "<br>" and "`" to your output !!! Please output in plain text and not in a table."""

        # Human prompt structuring the input
        human_prompt = f"""Use the following text excerpts from the "{guideline_title}" guideline to answer the question in regard to the provided patient case in a concise way and in plain text without any special characters or formatting, no tables.

Guideline Text:
{GuidelineContent}

Question: {question}. Patient case: {patient_case}

You are an academic radiation oncology expert that is analyzing the content of a medical guideline document in regard to a given patient case. 
        Your task is to accurately represent the given guideline's recommendations in your answer. Please give your answer in plain text including the name of the guideline. Do not add special characters and formatting like "*", "<br>" and "`" to your output !!! Please output in plain text and not in a table. The answer should be around half a page long and contain potential nuances as well as alternative approaches described in the guideline."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": human_prompt},
        ]

        # Call the LLM using the OpenAI client for the query-specific guideline summary task
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.2,
            max_tokens=4096,
            frequency_penalty = 1.0
        )

        print("Guideline Tool output: ", response,"\n")

        return response.choices[0].message.content

    except FileNotFoundError:
        return f"Error: Guideline file not found: {guideline_title}. Please verify the title is exactly correct and the file exists."
    except Exception as e:
        return f"Error processing guideline: {str(e)}"

# --- Tool Schema Definition ---

# List of available guidelines
AVAILABLE_GUIDELINES = loaded_config_dict["guidelines"]

# Define the available tools in OpenAI function calling format
tools = [
    {
        "type": "function",
        "function": {
            "name": "Guideline_Search",
            "description": "Search oncologic guidelines for medical evidence regarding the patient case. The available guidelines are: " + str(AVAILABLE_GUIDELINES).replace("[","").replace("]","") + ".",
            "parameters": {
                "type": "object",
                "properties": {
                    "guideline_title": {
                        "type": "string",
                        "description": "Exact title of the guideline (must match one of the available titles).",
                        "enum": AVAILABLE_GUIDELINES # Using enum helps the model pick a valid title
                    },
                    "question": {
                        "type": "string",
                        "description": "The specific clinical question to ask the guideline.",
                    },
                },
                "required": ["guideline_title", "question"],
            },
        },
    }
]

# --- Agent Implementation ---

def run_agent_loop(patient_description: str):

    # System prompt for the agent's reasoning process
    system_prompt = """You are an academic radiation oncology expert deciding on optimal management for cancer patients based on oncologic guidelines.
    Analyze the patient case and use the 'Guideline_Search' tool to find relevant evidence. You must use the provided tool to answer the query.
    Formulate a comprehensive treatment recommendation based on the guidelines. Please search multiple guidelines before compiling your final answer to get a comprehensive understanding of available scientific evidence. Please answer in Markdown language, no HTML elements / no tables.
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Formulate a comprehensive treatment recommendation based on the guidelines. Please search multiple guidelines before compiling your final answer to get a comprehensive understanding of available scientific evidence. Verify every claim in a guideline document. Patient Case: {patient_description}"}
    ]

    intermediate_steps = []
    
    # Map function names (as defined in the schema) to the actual Python functions
    available_functions = {
        "Guideline_Search": GuidelineQuery,
    }

    for i in range(MAX_ITERATIONS):
        print(f"\n--- Iteration {i+1}/{MAX_ITERATIONS} ---")
        
        # Call the model
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=0.2,
                tools=tools,
                tool_choice="auto", # Let the model decide when to use the tool
            )
        except Exception as e:
            print(f"Error during LLM call: {e}")
            return "Error occurred during analysis. Check Ollama connection and model availability.", intermediate_steps
            
        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        # Display the model's reasoning (if any content is present)
        if response_message.content:
             print(f"[Agent Thought] {response_message.content}")

        # Check if the model wants to call a tool
        if tool_calls:
            print("[Agent] Model requested tool call(s).")
            # Add the model's response (including the tool call request) to the conversation history
            messages.append(response_message)

            # Execute the tool calls
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_to_call = available_functions.get(function_name)
                function_response = ""
                
                # 1. Handle unknown function calls
                if not function_to_call:
                    function_response = f"Error: Model tried to call unknown function: {function_name}"
                    print(f"[Error] {function_response}")
                else:
                    # 2. Parse the arguments (Crucial step: Handle potential JSON parsing errors)
                    try:
                        function_args = json.loads(tool_call.function.arguments)
                        print(f"[Agent] Calling: {function_name} with args: {function_args}")
                        
                        # 3. Call the function
                        # We explicitly pass patient_description to the tool function
                        if function_name == "Guideline_Search":
                            function_response = function_to_call(
                                guideline_title=function_args.get("guideline_title"),
                                question=function_args.get("question"),
                                patient_case=patient_description
                            )
                        else:
                            # Generic call for other potential tools
                            function_response = function_to_call(**function_args)

                    except json.JSONDecodeError:
                        function_response = f"Error: Invalid JSON arguments provided by the model for tool {function_name}."
                        print(f"[Error] {function_response} Args: {tool_call.function.arguments}")

                print(f"[Observation] Tool Result: {function_response}")

                # Record the step for logging
                intermediate_steps.append({
                    "action": function_name,
                    "input": getattr(tool_call.function, 'arguments', 'N/A'),
                    "observation": function_response
                })

                # Add the tool output back to the conversation history
                messages.append(
                    {
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": function_response,
                    }
                )
            continue # Continue to the next iteration to process the tool output

        else:
            # The model has generated a final answer
            print("[Agent] Model generated final answer.")
            return response_message.content, intermediate_steps

    return f"Error: Maximum iterations ({MAX_ITERATIONS}) reached without a final answer.", intermediate_steps

# --- Main Execution ---
if __name__ == "__main__":

    # Read patient description
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as file:
            patientdescription = file.read()
        if not patientdescription.strip():
             print(f"Error: {INPUT_FILE} is empty.")
             sys.exit(1)
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please create it with the patient description.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {INPUT_FILE}: {e}")
        sys.exit(1)


    print("\n" + "="*80)
    print("GUIDELINE AI CONSULTATION SYSTEM (Ollama + gpt-oss 20B)")
    print("="*80)
    print(f"Model: {MODEL_NAME} | Endpoint: {OLLAMA_BASE_URL}")
    print("\nPatient Case:")
    print("-"*40)
    print(patientdescription)
    print("-"*40 + "\n")

    print("Starting analysis...")
    final_results, intermediate_steps = run_agent_loop(patientdescription)

    print("\n" + "="*80)
    print("FINAL RECOMMENDATION:")
    print("="*80)
    print(final_results)

    # Save results
    current_time = datetime.now()
    timestamp = current_time.strftime("%Y%m%d_%H%M%S")

    output_filename = f"./Final_AI_Recommendation_{timestamp}.md"
    try:
        with open(output_filename, "w", encoding='utf-8') as text_file:
            text_file.write("PATIENT CASE:\n")
            text_file.write("="*80 + "\n")
            text_file.write(patientdescription + "\n\n")

            text_file.write("FINAL RECOMMENDATION:\n")
            text_file.write("="*80 + "\n")
            text_file.write(final_results.replace("≥",">=").replace("≤","<="))
        print(f"\n" + "="*80)
        print(f"Results saved to: {output_filename}")
        print("="*80)

        with open(output_filename.replace(".md","_intermediate.md"), "w", encoding='utf-8') as text_file:
            text_file.write("Intermediate Steps:\n")
            text_file.write("="*80 + "\n")
            text_file.write(str(intermediate_steps) + "\n\n")

    except Exception as e:
        print(f"Error saving results to file: {e}")

    # Wait for user input before closing (works on all operating systems)
    try:
        input("\nPress Enter to close...")
    except EOFError:
        pass # No interactive console available
