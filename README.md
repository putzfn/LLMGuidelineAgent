# LLMGuidelineAgent

LLM agent for oncologic decision support based on guideline documents. Guideline access is implemented via a callable guideline search tool.

This repository contains the program code for the paper "Clinical Multicenter Evaluation of a Local LLM Guideline Agent for Personalized Radiation Oncology Decision Support in Prostate Cancer" (currently undergoing peer review).

> **Disclaimer:** This software is intended for research purposes only. It is not a medical device and must not be used as the sole basis for clinical decisions. LLM output can be incorrect or incomplete and must be verified by a qualified physician.

## How it works

1. The agent reads a patient case from `input.txt`.
2. The LLM decides which guidelines to consult and which questions to ask, using the tool `Guideline_Search`. The agent is free to call the tool as often as needed; tool use is not enforced by the program.
3. Each tool call starts a separate LLM session with its own context, independent of the main agent session. This session receives only its own system prompt, the full text of the selected guideline, the question and the patient case, but not the conversation history of the main agent. It uses the same model and endpoint as the main agent.
4. Only the resulting guideline summary is returned to the main agent session. The guideline full text itself never enters the context of the main agent.
5. The main agent combines the summaries into a final treatment recommendation, which is saved as a Markdown file.

## Files

| File | Purpose |
|---|---|
| `Decision_Support_Agent.py` | Main program |
| `config.json` | Endpoint, model, maximum number of iterations and list of guidelines |
| `input.txt` | Patient case (contains a fictitious example) |
| `GuidelinesTXT/` | Folder for the guideline full texts (not included) |
| `PandocConversion.bat` | Converts the Markdown output to PDF |
| `requirements.txt` | Required Python package |

## Requirements

- Python 3.9 or later
- An OpenAI-compatible LLM endpoint, e.g. a local [Ollama](https://ollama.com) installation, and a model that supports tool calling
- Optional, for PDF output: [pandoc](https://pandoc.org) and a LaTeX distribution such as [MiKTeX](https://miktex.org)

## Installation

```
git clone https://github.com/putzfn/LLMGuidelineAgent.git
cd LLMGuidelineAgent
pip install -r requirements.txt
ollama pull gpt-oss:20b
```

## Setup

**Guidelines.** The guideline full texts are not included for copyright reasons. Obtain them from the publishers and observe their terms of use.

1. Save each guideline as a plain text file (UTF-8, extension `.txt`) in the folder `GuidelinesTXT`. Use only ASCII characters in the file names (no umlauts or other special characters).
2. Enter the exact file names, without `.txt`, under `guidelines` in `config.json`. Remove entries for which you have no file.

Example: `GuidelinesTXT/My Guideline 2025.txt` is entered as `"My Guideline 2025"`.

**Endpoint and model.** Adjust `url` and `model` in `config.json` if you do not use a local Ollama installation with `gpt-oss:20b`. JSON does not support comments, so explanations are stored in the `_comment_...` entries, which the program ignores.

**Context length.** Complete guideline texts are passed to the model. We recommend setting the context window in Ollama to 128k tokens (e.g. via the environment variable `OLLAMA_CONTEXT_LENGTH=131072`) for gpt-oss:20b and making sure that each guideline full text is shorter than 128k tokens, leaving some room for the prompt, the patient case and the answer. Otherwise, the guideline text may be truncated.

## Usage

1. Replace the content of `input.txt` with the patient case.
2. Run `python Decision_Support_Agent.py` in the program folder.

Two files are created in the program folder:

- `Final_AI_Recommendation_<timestamp>.md`: patient case and final recommendation
- `Final_AI_Recommendation_<timestamp>_intermediate.md`: guideline queries and their results

**PDF output.** Drag and drop one or more of the Markdown files onto `PandocConversion.bat`, or run:

```
PandocConversion.bat "Final_AI_Recommendation_<timestamp>.md"
```

The PDF is saved next to the Markdown file.

## Data protection

The patient case is sent to the endpoint configured in `config.json` and is also stored in the output files. Use a local endpoint for sensitive data.

## License

[MIT License](LICENSE)
