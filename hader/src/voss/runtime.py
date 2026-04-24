from __future__ import annotations

from voss.bus import AgentBusPort, InMemoryAgentBus
from voss.llm import LLMClient, OpenAICompatibleLLMClient
from voss.settings import AppSettings
from voss.state import SessionStore
from voss.vectorstore import InMemoryVectorStore, VectorStorePort


def create_llm_client(settings: AppSettings) -> LLMClient:
    if settings.llm.provider != "openai_compatible":
        raise ValueError(f"Unsupported llm.provider: {settings.llm.provider}")
    return OpenAICompatibleLLMClient(
        model=settings.llm.model,
        base_url=settings.llm.base_url,
        api_key_env=settings.llm.api_key_env,
        api_key=settings.llm.api_key,
        temperature=settings.llm.temperature,
        timeout_sec=settings.llm.timeout_sec,
    )


def create_vector_store(settings: AppSettings) -> VectorStorePort:
    if settings.vectorstore.backend == "memory":
        return InMemoryVectorStore()
    raise ValueError(f"Unsupported vectorstore.backend: {settings.vectorstore.backend}")


def create_agent_bus(settings: AppSettings) -> AgentBusPort:
    if settings.agent_bus.backend == "in_memory":
        return InMemoryAgentBus()
    raise ValueError(f"Unsupported agent_bus.backend: {settings.agent_bus.backend}")


def create_session_store(settings: AppSettings) -> SessionStore:
    return SessionStore(
        session_dir=settings.state_store.session_dir,
        event_log_path=settings.state_store.event_log_path,
    )
