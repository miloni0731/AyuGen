# AyuGen 🧬

**Autonomous AI Agents for Precision Diagnostics**

An Agentic AI Platform that transforms genetic variant annotation from a manual, hours-long process into an automated workflow completed in seconds.

[![Demo Video](https://img.shields.io/badge/Demo-Video-blue)](#-demo)

---

## 🎯 Problem Statement

Clinical genomics faces a critical bottleneck in India:

- **Manual Expert Analysis Required**: Identifying disease-causing DNA variants demands extensive manual work by specialized geneticists
- **Time-Intensive Process**: Each case takes 3-5 hours to analyze
- **Shortage of Experts**: India lacks sufficient trained bioinformaticians and geneticists
- **Limited Accessibility**: Genetic testing remains slow, expensive, and largely inaccessible in Tier-2/3 cities
- **Scalability Crisis**: Labs struggle with long turnaround times, high costs, and low throughput

This bottleneck restricts access to precision medicine across India's healthcare system.

---

## 💡 Our Solution

AyuGen is a sophisticated multi-agent AI system that autonomously manages the entire pathogenic variant annotation workflow through intelligent collaboration between specialized agents.

### Multi-Agent Architecture

**1. Orchestrator Agent**
- Receives and understands genomic input data (VCF files)
- Intelligently decomposes complex tasks
- Routes work to specialist agents in optimal sequence

**2. Annotation Agent**
- Executes high-accuracy machine learning pipeline
- Predicts variant pathogenicity
- Generates initial mechanistic explanations and functional impact analysis

**3. Validator Agent**
- Reviews prediction confidence and quality
- Performs automated quality control checks
- Flags ambiguous cases requiring human review

**4. Synthesizer Agent**
- Uses Chain-of-Thought reasoning
- Generates clear, clinically actionable reports
- Creates interpretable outputs ready for physician use

**5. Human-in-the-Loop Framework**
- Intelligently escalates low-confidence cases
- Maintains clinical safety through expert oversight
- Ensures final decision control remains with qualified professionals

---

## 🏗️ Project Architecture

```
AyuGen/
│
├── app.py                          # Streamlit UI entry point
│
├── ayugen/                         # Core package
│   ├── agents/                     # AI Agent implementations
│   │   ├── orchestrator_agent.py   # Workflow coordinator
│   │   ├── annotation_agent.py     # Variant annotation
│   │   ├── validator_agent.py      # Data validation
│   │   ├── synthesizer_agent.py    # Result synthesis
│   │   └── prediction_agent.py     # (Optional) ML predictions
│   │
│   ├── parsers/                    # Data parsing utilities
│   │   └── dbnsfp_parser.py        # dbNSFP format parser
│   │
│   ├── annotators/                 # Annotation tools
│   │   ├── dbnsfp_annotator.py     # dbNSFP integration
│   │   └── search_dbNSFP49a.class  # Java annotation tool
│   │
│   ├── preprocessing/              # Data preprocessing
│   │   └── delimiter_preprocessing.py
│   │
│   └── models/                     # (Optional) ML models
│       └── artifacts/
│
├── data/                           # Data directory
│   ├── dbnsfp/                     # dbNSFP database
│   │   ├── search_dbNSFP49a.class
│   │   └── dbNSFP4.9a.txt          # Main database file
│   │
│   ├── uploads/                    # User-uploaded files
│   ├── work/                       # Processing workspace
│   │   └── run_YYYYMMDD_HHMMSS/    # Timestamped run folders
│   │
│   └── outputs/                    # Final results
│       ├── ml_ready_output.csv
│       └── dbnsfp_annotated_variants.tsv
│
├── .streamlit/
│   └── secrets.toml                # API keys and configuration
│
└── requirements.txt                # Python dependencies
```

---

## ✨ Key Features

- **End-to-End Automation**: Complete workflow management from data input to clinical report
- **Self-Aware AI**: Agents recognize their own uncertainty and limitations
- **Clinical Safety**: Automatic escalation ensures expert review when needed
- **High Accuracy**: ML-driven predictions with confidence-based validation
- **Fast Results**: Reduces diagnostic time from hours to seconds
- **Scalable**: Increases lab throughput by 10-100× without proportional staffing costs
- **Auditable**: Transparent decision-making process for regulatory compliance
- **Cloud-Based**: Seamless integration with existing laboratory systems

---

## 🛠️ Technologies Used

- **Python** - Core development language
- **Streamlit** - User interface and dashboard
- **LangChain / LangGraph** - Agent orchestration framework
- **Hugging Face Transformers** - ML model implementation
- **XAI** - Explainable AI for interpretability
- **PyVCF** - VCF file parsing and manipulation
- **NCBI APIs** - Genomic database integration
- **dbNSFP** - Database for non-synonymous SNP functional predictions
- **Cloud Infrastructure** - Scalable deployment

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Java Runtime Environment (JRE) for dbNSFP annotation
- Hugging Face API token
- Anthropic API key (optional, for Claude agents)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ayugen.git

# Navigate to project directory
cd ayugen

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create `.streamlit/secrets.toml` with your API credentials:

```toml
# Hugging Face Configuration
HF_TOKEN = "hf_xxxxxxxxxxxxxxxxxxx"
HF_MODEL = "Falconsai/text_summarization"
HF_TASK = "summarization"

# Optional: Anthropic API Key for Claude agents
ANTHROPIC_API_KEY = "your_anthropic_key_here"
```

**Note**: Replace `hf_xxxxxxxxxxxxxxxxxxx` with your actual Hugging Face API token from [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)

### Database Setup

Download dbNSFP4.9a from [dbNSFP website](https://sites.google.com/site/jpopgen/dbNSFP) and place in `data/dbnsfp/`

### Usage

```bash
# Run the application
streamlit run app.py
```

Upload your VCF file through the interface and let AyuGen's autonomous agents handle the annotation workflow.

---

## 📖 Workflow

### Basic Analysis Pipeline

1. **Upload Variant File**: Upload VCF, CSV, or TSV file containing variants
2. **Select Analysis Mode**: Choose annotation, validation, or full pipeline
3. **Configure Options**: Set parameters for each agent
4. **Run Analysis**: Execute the workflow
5. **Download Results**: Export annotated variants and reports

### Agent Capabilities

#### 🎯 Orchestrator Agent
- Coordinates multi-agent workflows
- Manages data flow between agents
- Handles error recovery and retries

#### 📝 Annotation Agent
- Integrates with dbNSFP database
- Annotates variants with functional predictions
- Supports batch processing

#### ✅ Validator Agent
- Validates input file formats
- Checks genomic coordinate integrity
- Identifies data quality issues

#### 🔬 Synthesizer Agent
- Generates human-readable reports
- Summarizes key findings
- Provides clinical interpretations

---

## 📊 Output Files

### Annotation Output
- `dbnsfp_annotated_variants.tsv`: Full annotation results
- `ml_ready_output.csv`: Feature-engineered dataset for ML

### Reports
- `validation_report.txt`: Data quality summary
- `synthesis_report.md`: Analysis interpretation

### Work Directory Structure
```
data/work/run_20240223_123456/
├── input_variants.vcf
├── preprocessed.csv
├── annotated.tsv
├── validated.json
└── final_report.pdf
```

---

## 🏥 Target Audience

- Genetic testing laboratories
- Multi-specialty hospitals
- Genomic research institutions
- Diagnostic service providers across India
- Healthcare networks in Tier-2/3 cities

---

## 💼 Business Model

**B2B SaaS Platform** with tiered subscription pricing:

### Revenue Streams
1. **Tiered SaaS Subscription**
   - **Starter**: Small labs with basic volume needs
   - **Growth**: Mid-size labs with moderate throughput
   - **Enterprise**: Hospital networks with high-volume requirements

2. **API Licensing**: Integration with existing LIMS and laboratory systems

3. **Add-on Services**: Custom features and premium support

### Why It Works
- High and growing demand for genetic testing in India
- Labs reduce operational costs and manpower requirements
- Recurring, predictable revenue model
- Highly scalable with strong margins
- High switching costs ensure customer retention

---

## 📊 Impact

- **Speed**: Reduces diagnostic time from hours to seconds
- **Scalability**: 10-100× throughput increase without proportional staffing
- **Accessibility**: Makes genetic testing more affordable and available across India
- **Quality**: Combines AI accuracy with essential human oversight
- **Cost-Effectiveness**: Significantly reduces operational expenses for laboratories

---

## 🎯 Competitive Advantages

1. **Fully Autonomous**: End-to-end multi-agent system - no current Indian solution offers this capability
2. **Locally Optimized**: Built specifically for Indian genomic data and lab workflows
3. **Clinical Safety First**: Intelligent human-in-the-loop escalation maintains expert control
4. **Seamless Integration**: API-ready architecture for existing laboratory systems
5. **Transparent AI**: Explainable predictions for regulatory compliance and trust

---

## 🏆 MumbaiHacks 2025

This project was developed for the **Healthtech Track** at MumbaiHacks 2025, addressing a critical real-world problem in clinical genomics using Agentic AI.

### Track Alignment
Our solution embodies the core principles of Agentic AI:
- Autonomous decision-making and task decomposition
- Self-aware confidence assessment
- Dynamic multi-agent collaboration
- Adaptive escalation based on uncertainty
- Augmented intelligence combining AI automation with human expertise

---

## 👥 Team: East2West

- **Ananya Patel**
- **Siddhi Shetty**
- **Miloni Panchal**

---

## 🎬 Demo

Watch our comprehensive demo video showcasing AyuGen's capabilities:

**[🎥 Watch Demo Video]((https://drive.google.com/drive/u/0/folders/1xKtHmvhOLFaHngd0XP9OpW-5OM5mU6Js))**

<!-- Replace YOUR_VIDEO_LINK_HERE with your actual video link -->
<!-- Examples:
- YouTube: https://www.youtube.com/watch?v=xxxxx
- Google Drive: https://drive.google.com/file/d/xxxxx/view
- Loom: https://www.loom.com/share/xxxxx
- Vimeo: https://vimeo.com/xxxxx
-->

The demo includes:
- Live variant annotation workflow
- Multi-agent collaboration in action
- Real-time confidence assessment and validation
- Clinical report generation
- Human-in-the-loop escalation demonstration

---

## 🧪 Testing

```bash
pytest tests/
```

---

## 🤝 Contributing

We welcome contributions! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📧 Contact

For questions, partnerships, or pilot program inquiries, please reach out to [your contact information]

---

## 🙏 Acknowledgments

- **dbNSFP**: Database for non-synonymous SNP functional predictions
- **Anthropic Claude**: AI agent orchestration
- **Streamlit**: Interactive web interface
- **Hugging Face**: ML model hosting and inference

Special thanks to all participants of MumbaiHacks 2025 who persevered through the challenges. Kudos to everyone who made it this far!

---

**Making Precision Medicine Accessible Across India** 🇮🇳

---

**Note**: Ensure `search_dbNSFP49a.class` is present in both `ayugen/annotators/` and `data/dbnsfp/` directories for proper annotation functionality.
