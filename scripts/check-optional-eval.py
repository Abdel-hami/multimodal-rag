"""Smoke-test optional evaluation setup without calling external providers."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from helpers.config import Config
from controllers.RagasEvalController import RagasEvalController
from build_golden_dataset import ProviderChatModel, ProviderEmbeddings


def main():
    config = Config(_env_file=None, OPENAI_API_KEY="test-only", MISTRAL_API_KEY="test-only")
    controller = RagasEvalController(config)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "results.json"
        path.write_text(json.dumps([{
            "question": "question", "answer": "answer",
            "contexts": ["context"], "ground_truth": "answer",
        }]), encoding="utf-8")
        dataset = asyncio.run(controller.generate_ragas_dataset(path))
        assert len(dataset) == 1
    assert controller.reciprocal_rank([0, 1]) == 0.5
    print(json.dumps({"evaluation_imports": "ok", "provider_clients_initialized_without_calls": True,
                      "ragas_dataset_rows": len(dataset), "dataset_generator_import": "ok"}))


if __name__ == "__main__":
    main()
