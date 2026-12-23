# NEXUS Genesis

**Personal AI & Desktop Automation Assistant for Windows**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Desktop UI](https://img.shields.io/badge/Desktop-PySide6-41CD52?style=flat-square&logo=qt&logoColor=white)
![Inference](https://img.shields.io/badge/Inference-NVIDIA_Nemotron-76B900?style=flat-square&logo=nvidia&logoColor=white)
![Persistence](https://img.shields.io/badge/Persistence-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Testing](https://img.shields.io/badge/Tests-pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

<img width="1919" height="1063" alt="image" src="https://github.com/user-attachments/assets/9734b69a-0d1f-4b6f-b7b9-e73da806fbe8" />


NEXUS Genesis brings streaming AI chat, persistent conversation history, local speech processing, image analysis, web research, and approval-based desktop actions into a PySide6 application. An NVIDIA-hosted Nemotron model provides language and vision inference. SQLite, audio processing, diagram rendering, and approved tool execution run on the user's machine.

The project explores how to pair model-generated responses with deterministic engineering tools and user-supervised actions. For example, a student can analyse a robotics block diagram, save a design preference for later conversations, render a beam-deflection diagram, or review a proposed action to create project notes.

[Features](#features) · [Architecture](#architecture) · [Windows setup](#windows-setup) · [Usage](#usage) · [Testing](#testing) · [Privacy](#privacy-and-security) · [Roadmap](#proposed-roadmap)

## Features

| Capability | Status | What the code supports |
| --- | --- | --- |
| Chat and personality | Implemented | Streaming replies, Markdown and copyable code blocks, new chats, and six adjustable personality traits. The terminal client supports streaming text and session history. |
| Persistent memory | Implemented | Desktop chat history can be reopened, renamed, searched, and deleted. Personal memories can be added, edited, or forgotten. Automatic memory extraction and cross-chat recall are opt-in. |
| Voice | Implemented, optional setup | English speech-to-text, editable transcripts, eight British speech voices, speed and mic-threshold controls, voice preview, read-aloud, and optional continuous turn-taking. |
| Explorer research | Implemented, opt-in | Explicit research and news searches, public URL reading, optional phrase-triggered search, and source links in chat. |
| Vision | Implemented, model-dependent | Upload, paste, screenshot, or capture a webcam still, then ask a question about the selected image. |
| Agent | Implemented, limited scope | Generate and validate a single proposed action. After approval, run a calculation, open a website or an allowlisted app, or work with supported text files in the agent workspace. |
| Engineering visuals | Implemented and experimental | A dedicated simply supported beam renderer handles a central point load. An experimental renderer turns model-generated drawing instructions into conceptual diagrams. |

### AI provider and research

[`NVIDIAProvider`](providers/nvidia.py) uses the OpenAI Python SDK as a client for NVIDIA's OpenAI-compatible chat completions endpoint. The default model is `nvidia/nemotron-3.5-super-vl-120b-a12b`. The provider streams text deltas, and the assistant retains up to 15 recent conversation turns for context. On the desktop, Qt workers handle streaming and longer-running tasks.

[`ExplorerProvider`](explorer/provider.py) wraps the text chat provider. With research enabled, Explorer can query search backends through DDGS, fetch public pages, extract relevant content, and supply evidence to the model. Research and automatic search default to off. Page reading is enabled by default when research is used and can be disabled in the Research view. Vision and Agent access the NVIDIA provider directly for multimodal input and structured action planning.

### Persistent memory

The desktop stores completed chat turns, personal memories, and memory preferences in `data/nexus.db`. Explicit **Remember that …** requests are handled locally. In ordinary chat, relevant memories are ranked using keyword overlap and importance and can be added to the model prompt.

Automatic memory uses patterns to extract supported details such as preferences and interests. Cross-chat recall searches past user messages when it recognises a recall request. Both options default to off and can be configured under **Memory**. Saved conversations and personal memory entries have separate controls. **New Chat** starts a fresh active conversation while keeping saved records available.

### Voice and vision

- **Voice** records microphone input through `sounddevice` and transcribes it with faster-whisper `base` running in CPU INT8 mode. After the assistant answers, Kokoro ONNX synthesises speech locally. **Continuous conversation** can start another listening turn after playback. With **Automatically send recognised speech** enabled, transcripts are sent to the assistant as text.
- **Vision** accepts JPEG, PNG, WebP, and BMP images. Pillow corrects orientation and resizes the selected still to fit within 1,600 pixels on the longest side before the app sends the question and JPEG data as a multimodal request. OpenCV provides the local camera preview. When analysis completes, the app saves the question and answer as conversation text.

### Desktop automation

The **Agent** asks the model for one structured action, validates its tool and arguments locally, and presents the full proposal for review. Execution requires **Approve & Execute**.

| Supported action | Scope |
| --- | --- |
| Open an application | Windows Notepad, Calculator, or File Explorer. |
| Open a website | A validated public HTTP(S) URL in the default browser. |
| Create, read, or list files | `.txt`, `.md`, `.csv`, and `.json` files under `data/agent_workspace/`. Creation uses exclusive writes to protect existing files. |
| Calculate | Bounded numeric expressions evaluated from a parsed Python syntax tree using allowlisted operators. |

### Engineering visuals

The chat renderer recognises structured visual instructions in model responses and creates local PNGs in `generated/`. The beam renderer computes the linear-elastic response for a simply supported beam with a central point load. The dynamic renderer builds two-dimensional diagrams from supported drawing primitives such as shapes, lines, arrows, and labels.

## Architecture

```mermaid
flowchart LR
    CLI["Terminal · main.py"]
    subgraph Desktop["PySide6 desktop · desktop.py"]
        UI["Chat, Voice, Research, Vision and Agent"]
        Workers["Qt workers"]
        UI --> Workers
    end

    subgraph Local["Local application services"]
        Session["CLI assistant · session history"]
        Assistant["Desktop assistant"]
        Memory["Memory manager"]
        DB[("SQLite · data/nexus.db")]
        Voice["faster-whisper · Kokoro ONNX"]
        Explorer["Explorer provider"]
        Vision["Image preparation"]
        Agent["Agent planner and validator"]
        Tools["Windows apps, browser, calculator and workspace files"]
        Visuals["Visual router and Matplotlib renderers"]
        Files[("generated/")]
    end

    subgraph External["External services"]
        NVIDIA["NVIDIA Nemotron API"]
        Web["Search backends and public websites"]
    end

    CLI --> Session --> NVIDIA
    Workers --> Assistant
    Assistant <--> Memory <--> DB
    Assistant --> Explorer --> NVIDIA
    Explorer <--> Web
    Workers <--> Voice
    Voice -->|Transcript| Assistant
    Assistant -->|Response text| Voice
    Workers --> Vision --> NVIDIA
    Vision -->|Question and answer| Assistant
    Workers --> Agent --> NVIDIA
    UI -->|User approval| Agent
    Agent -->|Execute validated action| Tools
    Assistant -->|Visual instructions in response| Visuals --> Files
```

## Technology stack

| Layer | Technologies |
| --- | --- |
| Application and interface | Python, PySide6 / Qt Widgets, QSS, Qt worker threads |
| AI and configuration | NVIDIA Nemotron, OpenAI Python SDK, python-dotenv |
| Local persistence | SQLite via Python's `sqlite3`, JSON for personality settings, Qt settings for Explorer preferences |
| Voice | faster-whisper / CTranslate2, Kokoro ONNX, NumPy, sounddevice |
| Vision | Pillow, Qt clipboard and screen capture, OpenCV for webcam preview |
| Research | DDGS, Requests, Beautiful Soup, Trafilatura |
| Visualisation and testing | Matplotlib, NumPy, pytest |

<details>
<summary>Project directory structure</summary>

```text
Nexus/
├── desktop.py                 # Full PySide6 desktop application
├── main.py                    # Terminal chat entry point
├── config.py                  # Model, endpoint and runtime defaults
├── requirements.txt           # Base Python dependencies
├── .env.example               # Public configuration template
├── core/                      # Assistant, personality and assistant tests
├── providers/                 # Provider interface and NVIDIA implementation
├── interface/                 # Windows, widgets, Qt workers and QSS theme
├── memory/                    # SQLite storage, retrieval and privacy settings
├── voice/                     # Recording, transcription and speech synthesis
├── explorer/                  # Search, public page extraction and evidence
├── vision/                    # Image preparation and multimodal requests
├── agent/                     # Action planning, validation and local tools
├── visuals/                   # Diagram instruction routing and rendering
├── test_*.py                   # Feature tests and two manual diagram scripts
├── demo_chat_ui.py             # Standalone mock chat widget demo
├── data/                      # Local database, personality and agent workspace
├── generated/                 # Local diagram PNGs
└── models/                    # Local Kokoro assets and Whisper cache
```

The last three directories contain local runtime files and are Git-ignored.

</details>

## Windows setup

### Requirements

| Requirement | Details |
| --- | --- |
| Operating system | Windows with a graphical session for the desktop UI. The Agent's built-in app launcher targets Windows executables. |
| Python | Python 3.13 with pip and venv. Verification used Python 3.13.14. |
| Network and account | Internet access and an NVIDIA API key for live model requests. Research and first-time speech model downloads also need network access. |
| Processor and storage | NVIDIA inference is hosted. The app configures speech recognition to run on the CPU. Allow disk space for the virtual environment, optional model weights and caches, and generated output. |
| Optional devices | A microphone for voice input, speakers or headphones for playback, and a webcam for camera capture. Image uploads, paste, and screenshots work without a webcam. |

### 1. Open the project and create a virtual environment

Clone or download the repository from its GitHub page. Open PowerShell in the directory containing `desktop.py` and `requirements.txt`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, call the environment's interpreter directly. For example, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and replace `python` with `.\.venv\Scripts\python.exe` in the remaining commands. If the Python launcher is unavailable, `python -m venv .venv` also works when `python --version` shows 3.13.

### 2. Install feature dependencies as needed

The base manifest installs the dependencies for chat and rendering. Run the first command for the desktop Vision imports and the full automated suite. The other commands enable optional features.

| For | PowerShell command |
| --- | --- |
| Desktop startup, image analysis, and full pytest suite | `python -m pip install Pillow` |
| Explorer research and page reading | `python -m pip install ddgs requests beautifulsoup4 trafilatura` |
| Speech recognition and synthesis | `python -m pip install sounddevice faster-whisper kokoro-onnx` |
| Webcam capture | `python -m pip install opencv-python` |

<details>
<summary>Set up the local speech models</summary>

Create the Kokoro model folder.

```powershell
New-Item -ItemType Directory -Force -Path .\models\kokoro
```

Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` into `models/kokoro/`. Use those exact filenames. The upstream release lists the two files at approximately 310 MB and 27 MB. [Kokoro v1.0 release assets](https://github.com/thewh1teagle/kokoro-onnx/releases/expanded_assets/model-files-v1.0)

On first use, faster-whisper loads the `base` model, downloading it if needed to the app's `models/whisper/` cache. [faster-whisper model downloads](https://github.com/SYSTRAN/faster-whisper#model-conversion)

</details>

### 3. Configure NVIDIA inference

Create a local `.env` from [`.env.example`](.env.example) if one does not already exist.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Generate an API key for the inference endpoint and enter it as `NVIDIA_API_KEY` in your local file. [NVIDIA NIM API catalog](https://build.nvidia.com/)

| Variable | Value |
| --- | --- |
| `NVIDIA_API_KEY` | Required for live inference. The public template leaves it blank. |
| `NVIDIA_MODEL` | Optional. Defaults to `nvidia/nemotron-3.5-super-vl-120b-a12b`. Choose a vision-capable model for image analysis. |
| `NVIDIA_BASE_URL` | Optional. Defaults to `https://integrate.api.nvidia.com/v1`. |

The app reads `.env` from the project directory at startup. Restart it after changing configuration.

### 4. Launch

Run the desktop app from the project directory.

```powershell
python desktop.py
```

Run the terminal chat client with the following command.

```powershell
python main.py
```

## Usage

### Desktop examples

| View | Input and action |
| --- | --- |
| **Chat** | Send `Explain the difference between a stepper motor and a servo motor.` |
| **Chat → Memory** | Send `Remember that I prefer Python for robotics prototypes.` Select **New Chat**, then ask `What do you remember about me?` View or remove the saved entry under **Memory**. |
| **Chat diagrams** | Ask `Draw a simply supported 2 m beam with a 10 kN central point load, E = 200 GPa and I = 8.33e-7 m^4.` The app renders the plot when the model returns a valid beam instruction. |
| **Research** | Check **Enable internet research**, enter `Latest developments in humanoid robotics`, and select **Research**. Successful research can include source links in chat. |
| **Voice** | Select **Start Listening** and say “Explain what a PID controller does.” Pause or select **Finish**. If automatic sending is off, review the transcript and select **Send Transcript**. |
| **Vision** | Select **Upload** and choose a non-sensitive diagram. Ask `Describe the components and signal flow in this diagram.` Select **Analyse Image**. For webcam input, select **Start Camera** then **Capture Frame**. |
| **Agent** | Try `Calculate (25 * 8) / 4.` Select **Generate Action Plan**, check the proposed expression, and select **Approve & Execute**. The expected calculation result is `50.0`. Try `Open Notepad.` or `List the files in my agent workspace.` through the same flow. |

### Terminal commands

| Command | Result |
| --- | --- |
| `/help` | Lists available commands. |
| `/status` | Shows terminal app and model information and the current count of in-memory messages. |
| `/clear` | Clears active session history. |
| `/exit` | Ends the session. |

The terminal entry point provides text chat and in-process history. Use the desktop entry point for saved conversations, voice, research, image input, diagram rendering, and Agent actions.

## Testing

From the project directory with the virtual environment active, install the base dependencies and Pillow as shown above, then run:

```powershell
python -m pytest -q
```

The automated suite covers assistant streaming and context, temporary SQLite databases, memory integration and privacy defaults, research routing with mocks, visual instruction parsing, speech text preparation, multimodal request construction, and Agent validation and workspace actions. It uses mock providers and temporary data for integration tests, so the suite can run without an API key, model downloads, or audio and camera hardware.

<details>
<summary>Manual rendering and UI checks</summary>

```powershell
python test_visuals.py
python test_dynamic.py
python demo_chat_ui.py
```

The first two scripts render diagrams into `generated/` and print their output paths. They are run directly and have no pytest test functions. The third opens a standalone chat widget with simulated replies. Use the examples above to check live inference and peripherals with your own account and devices.

</details>

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Missing API key at startup | Confirm `.env` is beside `config.py` and `NVIDIA_API_KEY` has a value. Restart the app. |
| Authentication, model, rate limit, or timeout errors | Verify the key, endpoint and model entitlement in your NVIDIA account. Confirm network access and retry after a rate limit clears. The configured request timeout is 120 seconds. |
| `ModuleNotFoundError` | Check that the environment used to install packages is the one running the app. Compare the missing module with the feature dependency table. For `PIL`, install Pillow. |
| Speech model fails to load | Check the two exact Kokoro filenames under `models/kokoro/`. Allow the first faster-whisper invocation to download its model, and confirm the speech dependencies are installed. |
| Listening ends before speech is recognised | Check Windows microphone permissions and the default input device. Adjust the mic threshold in **Voice** or select **Finish** after speaking. |
| Webcam preview fails | Install `opencv-python`, check Windows camera access, and close other apps using the default camera. Use **Upload** or **Paste** to continue with a still image. |
| Vision request fails | Check that the selected NVIDIA model accepts images and that the original file is within the 25 MiB and 40-megapixel input limits. |
| Research produces no sources | Enable internet research and verify the research dependencies. Search backends may fail, and pages may block requests or require JavaScript. Try a different query or public URL. |
| Action plan is rejected or a file already exists | Request one supported action and check the proposal. Use a new filename for creation or ask Agent to read the existing file. |

## Current limitations and experimental features

- **Model-dependent behaviour.** Live chat, image analysis, and Agent planning depend on NVIDIA service availability and model access. Visual instructions and Agent plans can be malformed or inaccurate.
- **Bounded automation.** Agent handles one approval-gated action per plan. Its tool set omits arbitrary shell commands, multi-step workflows, and physical robot control.
- **Heuristic retrieval.** Memory matching is keyword-based. Explorer extracts text from fetched public pages and has no embedded browser for JavaScript rendering, logins, or paywalls.
- **Serial voice and still-image vision.** Voice interaction starts from the UI and uses English transcription and turn-taking. Vision analyses a selected still, including a frame you capture from the local preview.
- **Experimental diagrams.** Dynamic diagrams use model-generated geometry. The beam renderer implements one linear-elastic load case. Use the results for explanation and independently verify engineering calculations.
- **Development setup.** The dependency manifest is unpinned, and the optional packages and speech assets require separate setup. Launch is via Python scripts.

## Privacy and security

| Data | How it is handled |
| --- | --- |
| Credentials | The NVIDIA key is read from the local environment or `.env` and used to authenticate requests to the configured endpoint. Keep the real key out of source files, examples, and issue reports. |
| Chat and memory | Completed desktop conversations and saved memories are written to local SQLite without application-level encryption. Live requests can send the prompt, recent messages, and relevant memory excerpts to NVIDIA. |
| Microphone and image input | Recording, transcription, and speech synthesis are local. Transcripts sent to Chat follow the normal inference path. Vision sends the prepared image and question to NVIDIA. The saved vision turn contains the question and answer as text. |
| Research | Queries can reach external search backends, and public sites receive requests from the local app. Retrieved evidence can be included in the model prompt. |
| Local outputs | The app writes Agent workspace files, generated PNGs, and model caches to disk. `.gitignore` excludes these directories along with `.env`, database files and sidecars, and logs. |

Automatic personal memory and cross-chat recall default to off. The **Memory** view lets you delete saved conversations and forget personal memories independently. Review images, transcripts, and proposed Agent actions before submitting or approving them. The Agent's allowlist, workspace path validation, and approval step constrain what it can execute.

Ignore rules apply to untracked files. If a credential was committed in an earlier checkout, revoke or rotate it and audit the repository history before publication.

## Proposed roadmap

These are suggested next steps, with scope to be confirmed by the project maintainer.

- Document reproducible feature dependency groups and add Windows CI for the existing offline suite.
- Expand desktop smoke coverage for cancellation, audio-device failures, and multimodal error recovery.
- Improve memory inspection and retention controls, including visibility into context sent with each request.
- Add more deterministic engineering renderers with reference calculations and explicit model assumptions.
- Explore approval-gated multi-step workflows and simulation-based robotics integrations.

## Contributing

The application credits **Piyush** as its developer.

For a contribution, open a focused issue or pull request with reproduction steps, the relevant Python version, and the tests or manual checks you ran. Use synthetic prompts and sample media when reporting bugs. Keep local conversations, keys, and generated private files out of contributions.
