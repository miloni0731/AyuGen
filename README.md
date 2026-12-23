<img src="assets/cover.svg" width="100%" alt="AyuGen">

<h3 align="center">AI agents that prepare genetic variants for an expert to review</h3>

<p align="center"><img src="https://img.shields.io/badge/Python-8E2F7E?style=flat-square" alt="Python"> <img src="https://img.shields.io/badge/Streamlit-8E2F7E?style=flat-square" alt="Streamlit"> <img src="https://img.shields.io/badge/dbNSFP-8E2F7E?style=flat-square" alt="dbNSFP"> <img src="https://img.shields.io/badge/Hugging%20Face-8E2F7E?style=flat-square" alt="Hugging Face"> <img src="https://img.shields.io/badge/MumbaiHacks%202025-8E2F7E?style=flat-square" alt="MumbaiHacks 2025"></p>

A genetic test can list a large number of variants, and someone has to work out which ones matter. AyuGen looks up what is already known about each one and lays it out for a specialist.

<img src="assets/steps.svg" width="100%" alt="How it works, in four steps">

<p align="center"><a href="https://drive.google.com/drive/folders/1xKtHmvhOLFaHngd0XP9OpW-5OM5mU6Js"><b>▶ Watch the demo</b></a></p>

## Meet the agents

| Agent | Its job |
|:--|:--|
| **Orchestrator** | Runs the others in the right order |
| **Annotation** | Looks up every variant in the dbNSFP database and cleans the result |
| **Validator** | Weighs the model, the biological evidence and the data quality. Below 90% confidence, a person decides |
| **Synthesizer** | Asks a language model to write a five-part report |

> [!NOTE]
> **The prediction model is switched off in this version**, because its trained files are not included. Every variant goes to expert review, and the reports are not useful until the model is connected.

> [!WARNING]
> This is a hackathon prototype, not a medical tool.

## The process, step by step

1. **Read the file.** You upload a VCF or a CSV. A CSV is first turned into a VCF, using its chromosome, position, original letter and changed letter.
2. **Look up each variant.** The annotation agent sends the file to dbNSFP, which returns what research already says about each variant. Examples are how rare it is and whether prediction tools call it damaging.
3. **Clean the result.** One cell can hold several values. Numbers are averaged, and words are replaced by the most common one. Missing numbers get the column's middle value, and missing words become "Unknown".
4. **Score the confidence.** The validator is designed to combine three things: how sure the model is (50%), how well the biology agrees (40%) and how complete the data is (10%).
5. **Decide who decides.** At 90% or more, a variant can go on to the report. Below that, it goes to an expert. You can move this limit in the app. For now the prediction step is switched off, so every variant goes to an expert.
6. **Write the report.** The synthesizer gives the facts to a language model with a fixed five-part structure: context, classification, evidence, interpretation, and limits.

## What I used, and why

| | What it is | What it does here |
|:--|:--|:--|
| **Variant** | One place where a person's DNA differs from the reference | The thing this project studies |
| **VCF file** | The standard text format for listing variants | The input |
| **dbNSFP** | A large public database of what is known about variants that change proteins | The source of evidence for every variant |
| **SIFT and PolyPhen** | Two scores that estimate if a change damages a protein | Used to check the biology agrees with the model |
| **AI agent** | A program with one clear job that passes its result to the next | Four of them share the work |
| **Human in the loop** | A design where a person makes the unclear decisions | Keeps an expert in charge |
| **XGBoost and TensorFlow** | Tools for training prediction models | Written to work together, 60% and 40%. Switched off in this version |
| **Hugging Face** | A platform that hosts AI models | Runs the model that writes the report |
| **Streamlit** | A Python tool for building web apps | The page you use |

## Run it yourself

<details>
<summary><b>Show the steps</b></summary>

<br>

You need Python 3.10 or newer, Java, and a free [Hugging Face token](https://huggingface.co/settings/tokens).

```bash
git clone https://github.com/miloni0731/AyuGen.git
cd AyuGen
python -m venv .venv
.venv\Scripts\activate        # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download **dbNSFP 4.9a** from the [dbNSFP site](https://sites.google.com/site/jpopgen/dbNSFP) and unpack it into `data/dbnsfp/`. It is a very large file.

Create `.streamlit/secrets.toml`:

```toml
HF_TOKEN = "your token"
HF_MODEL = "Falconsai/text_summarization"
HF_TASK = "summarization"
```

```bash
streamlit run app.py
```

</details>

---

<p align="center">Built at MumbaiHacks 2025 by team East2West: Ananya Patel, Siddhi Shetty and Miloni Panchal<br><b>Miloni Panchal</b> &nbsp;·&nbsp; <a href="https://miloni0731.github.io">Website</a> &nbsp;·&nbsp; <a href="https://www.linkedin.com/in/miloni-panchal/">LinkedIn</a> &nbsp;·&nbsp; <a href="https://github.com/miloni0731">More projects</a></p>
