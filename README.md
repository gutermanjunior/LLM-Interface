# LLM Interface
🏟️ A high-performance Terminal User Interface (TUI) for real-time benchmarking and arena-style comparison of LLMs (Gemini, GPT, Claude, DeepSeek) featuring live telemetry and thermal context monitoring.

# 🏟️ LLM Speed Lab: The Arena

A high-precision, terminal-based laboratory for benchmarking and interacting with Large Language Models (LLMs). This project was born from a researcher's need to bypass the overhead of Web UIs and measure the raw performance of different inference engines in real-time.

## 🚀 Overview

**LLM Speed Lab** is a Terminal User Interface (TUI) built with Python that allows users to challenge multiple models (Gemini, GPT, Claude, DeepSeek, etc.) simultaneously. It provides deep technical insights into each request, transforming a simple chat into a scientific performance trial.

### Why use a TUI for LLMs?

* **Lower Latency:** Direct API calls bypass the heavy DOM rendering and middleware of web interfaces.
* **Precision:** Monitor exactly when the first token arrives (TTFT) and the stability of the token stream.
* **Focus:** No distractions, just raw text and performance data.

---

## ✨ Key Features

* **🏟️ Arena Mode:** Send a single prompt to multiple models at once and compare their responses and metrics side-by-side.
* **📊 Real-Time Telemetry:**

  * **TTFT (Time to First Token):** High-precision initial latency measurement.
  * **Inference Speed:** Real-time tokens per second (tok/s) tracking.
  * **Stability Graph:** Sparklines showing the "velocity signature" of the model.
* **🌡️ Thermal Context Window:** A visual progress bar that changes color (Cyan → Green → Yellow → Orange → Red) based on the model's context window usage.
* **🌐 Network Monitoring:** Simultaneous ping tracking to differentiate model latency from network lag.
* **💰 Live Cost Estimation:** Real-time USD cost calculation based on input/output tokens.
* **📜 Automated Logging:** All benchmarks are saved in a structured `benchmark_data.json` for further statistical analysis (e.g., using Pandas or Matplotlib).

---

## 🛠️ Technical Stack

- **[Textual](https://textual.textualize.io/):** For the reactive and async TUI framework.
- **[LiteLLM](https://github.com/BerriAI/litellm):** To unify API calls across 100+ providers.
- **[Tiktoken](https://github.com/openai/tiktoken):** For accurate, hardware-level token counting.
- **[Python-Dotenv](https://github.com/theskumar/python-dotenv):** For secure API key management.

---

## 🚦 Getting Started

### Prerequisites

* Python 3.9+
* API keys for the models you wish to test (Google AI Studio, OpenAI, Anthropic, etc.)

---

### Installation

1. Clone the repository:

	```bash
	git clone https://github.com/your-username/llm-interface.git
	cd llm-interface
	```

2. Set up a virtual environment:

	```bash
	python -m venv venv
	source venv/bin/activate  # On Windows: venv\Scripts\activate
	```

3. Install dependencies:

	```bash
	pip install -r requirements.txt
	```

4. Configure your credentials:

Create a `.env` file in the root directory:

	```env
	GEMINI_API_KEY="your_key_here"
	OPENAI_API_KEY="your_key_here"
	ANTHROPIC_API_KEY="your_key_here"
	DEEPSEEK_API_KEY="your_key_here"
	```

---

## ▶️ Running the Lab

	```bash
	python main.py
	```

---

## 📊 Research & Performance Metrics

This tool was designed with a "Physics Bench" mindset. Every millisecond counts:

* **TTFT:** Measured using `time.perf_counter()` for maximum monotonicity.
* **Network Latency:** Background async tasks monitor route stability during inference.
* **Context Awareness:** Crucial for understanding when a model starts losing "attention" or increasing inference time due to heavy context.

---

## 🗺️ Roadmap

* [x] Wave 1: UI Throttling and Worker Management (Done)
* [x] Wave 2: Service Layer Decoupling and Persistence (Done)
* [x] Wave 3: Arena Mode and Thermal Visualization (Done)
* [ ] Future: Exporting performance reports to PDF/LaTeX

---

## 👤 Author

Developed by a Physics Researcher at the Institute of Physics, University of São Paulo (IFUSP).

Programming is used here as a precision tool to facilitate academic research and experimental characterization of AI models.

---

## 📄 License

This project is licensed under the MIT License — see the LICENSE file for details.
