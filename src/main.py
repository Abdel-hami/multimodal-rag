from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from helpers.config import get_config
from routes import base, data, nlp, ragas
from stores.llm.LLMProviderFactory import LLMProviderFactory
from stores.llm.templates.template_parser import TemplateParser
from stores.vectoredb.VectorDBProviderFactory import VectorDBProviderFactory
from utils.metrics import setup_metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = get_config()
    app.db_engine = create_async_engine(config.postgres_url(), pool_pre_ping=True)
    app.db_client = sessionmaker(app.db_engine, class_=AsyncSession, expire_on_commit=False)
    app.vector_db_client = None
    try:
        factory = LLMProviderFactory(setting=config)
        app.generation_client = factory.create(config.GENERATION_BACKEND)
        app.generation_client.set_generation_model(config.GENERATION_MODEL_ID)
        app.embedding_client = factory.create(config.EMBEDDING_BACKEND)
        app.embedding_client.set_embedding_model(config.EMBEDDING_MODEL_ID, config.EMBEDDING_MODEL_SIZE)
        vector_factory = VectorDBProviderFactory(config, app.db_client)
        app.vector_db_client = vector_factory.create(config.VECTOR_DB_BACKEND)
        await app.vector_db_client.connect()
        app.template_parser = TemplateParser(language=config.PRIMARY_LANG, default_language=config.DEFAULT_LANG)
        yield
    finally:
        try:
            if app.vector_db_client is not None:
                await app.vector_db_client.disconnect()
        finally:
            await app.db_engine.dispose()


app = FastAPI(title="Multimodal RAG", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=get_config().CORS_ORIGINS,
    allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
)
setup_metrics(app)
app.include_router(base.base_router)
app.include_router(data.data_router)
app.include_router(nlp.nlp_router)
app.include_router(ragas.ragas_router)
