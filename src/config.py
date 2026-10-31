import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Config:
    dataset: Path
    key: str = ""
    model: str = ""
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_revision: str = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
    interval: float = 6
    timeout: float = 45
    attempts: int = 3

    @classmethod
    def load(cls):
        try:
            from dotenv import load_dotenv
            load_dotenv(ROOT / '.env')
        except ImportError:
            pass
        return cls(
            (ROOT / os.getenv('DATASET_DIR', 'data/Capstone_Project_Dataset_FTTT_2026')).resolve(),
            os.getenv('GEMINI_API_KEY', ''), os.getenv('GEMINI_MODEL', ''),
            os.getenv('EMBEDDING_MODEL', cls.embedding_model),
            os.getenv('EMBEDDING_REVISION', cls.embedding_revision),
            max(0, float(os.getenv('REQUEST_INTERVAL_SECONDS', '6'))),
            max(1, float(os.getenv('REQUEST_TIMEOUT_SECONDS', '45'))),
            min(5, max(1, int(os.getenv('MAX_API_ATTEMPTS', '3')))),
        )

    def require_api(self, model=True):
        if not self.key:
            raise RuntimeError('NOT RUN: configure GEMINI_API_KEY in local .env.')
        if model and not self.model:
            raise RuntimeError('NOT RUN: explicitly select GEMINI_MODEL in local .env.')
