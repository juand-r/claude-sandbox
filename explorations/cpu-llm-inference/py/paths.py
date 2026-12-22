"""Where models, data and llama.cpp are: in the directory EMBER_ROOT (default /home/user). Threads of every engine: EMBER_THREADS (default 4)."""
import os
ROOT, REPO = os.path.join(os.environ.get("EMBER_ROOT", "/home/user"), ""), os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
LFM3, QWEN3, DATA, LLAMA = ROOT + "models/lfm3/", ROOT + "models/qwen3/", ROOT + "data/", ROOT + "ggml-org/llama.cpp/build/bin/"
THREADS = os.environ.get("EMBER_THREADS", "4")
