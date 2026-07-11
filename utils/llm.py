import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()


def get_llm(cfg: dict | None = None) -> ChatOpenAI:
    """Return a ChatOpenAI configured for OpenRouter.

    Pass a cleaner_config dict to override model/token defaults from config.
    """
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENROUTER_API_KEY not set. Copy .env.example to .env and add your key."
        )
    cfg = cfg or {}
    return ChatOpenAI(
        model=cfg.get("llm_model", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"),
        openai_api_key=api_key,
        openai_api_base="https://openrouter.ai/api/v1",
        temperature=0,
        max_tokens=cfg.get("llm_max_tokens", 16384),
    )
