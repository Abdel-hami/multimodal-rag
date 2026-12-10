from controllers.BaseController import BaseController
from models.db_schemes import DataChunk
from models.db_schemes import Project
from models.db_schemes.minirag.schemes.data_chunk import RetrievedDocument
from stores.llm.LLMEnum import CohereInputType
import json
from typing import List
import asyncio

class NLPController(BaseController):

    def __init__(self, vectordb_client, embedding_client, generation_client, template_parser):
        super().__init__()
        self.vectordb_client = vectordb_client
        self.embedding_client = embedding_client
        self.generation_client = generation_client
        self.template_parser = template_parser

    def create_collection_name(self,project_id:str):
        return f"collection_{self.vectordb_client.default_vector_size}_{project_id}"

    async def do_reset_collection(self, project:Project):
        collection_name = self.create_collection_name(project_id=project.project_id)
        return await self.vectordb_client.delete_collection(collection_name=collection_name)

    async def get_vectordb_collection_info(self, project:Project):
        collection_name = self.create_collection_name(project_id=project.project_id)
        collection_infos = await self.vectordb_client.get_collection_info(collection_name=collection_name)
        return json.loads(
            json.dumps(
                collection_infos, default=lambda x:x.__dict__
            )

        )

    async def index_to_vectordb(self, project:Project, chunks:list[DataChunk],chunk_ids:list, do_reset:bool=False):

        #get collection name
        collection_name = self.create_collection_name(project_id=str(project.project_id))

        # manage items
        texts = [chunk.data_chunk_text for chunk in chunks]
        metadata = [chunk.data_chunk_metadata for chunk in chunks]
        vectors = self.embedding_client.embed_text(text=texts , document_type=CohereInputType.SEARCH_DOCUMENT.value)


        if not vectors or len(vectors) != len(texts):
            return False
        if any(len(vector) != self.embedding_client.embedding_size for vector in vectors):
            raise ValueError("Embedding dimensions do not match EMBEDDING_MODEL_SIZE")

        #create collection if not existed
        _ = await self.vectordb_client.create_collection(
            collection_name=collection_name,
            embedding_size=self.embedding_client.embedding_size,
            do_reset=do_reset)

        #insert
        inserted = await self.vectordb_client.insert_many(
            collection_name=collection_name,
            texts=texts,
            vectors=vectors,
            metadata=metadata,
            record_ids=chunk_ids
            )

        return bool(inserted)


    async def search_vectordb_collection(self,project:Project, text:str, limit:int=5):
        #1- get collection name
        collection_name = self.create_collection_name(project_id=project.project_id)

        if not await self.vectordb_client.is_collection_existed(collection_name):
            return []

        query_vector = None

        #2- get query vector
        vectors = self.embedding_client.embed_text(text=text, document_type=CohereInputType.SEARCH_QUERY.value)

        if not vectors or len(vectors) == 0:
            return []

        if isinstance(vectors, list) and len(vectors) > 0:
            query_vector = vectors[0]
        if not query_vector:
            return []

        #3- semantic search in vector db
        results = await self.vectordb_client.search_by_vector(collection_name=collection_name, vector=query_vector, limit=limit)

        if not results:
            return []


        return results or []
        # return json.loads(
        #     json.dumps(
        #         results, default=lambda x:x.__dict__
        #     )
        # )

    async def search_by_keyword(self,project:Project, text:str, limit:int):
        collection_name = self.create_collection_name(project_id=project.project_id)

        if not await self.vectordb_client.is_collection_existed(collection_name):
            return []
        results = await self.vectordb_client.search_by_keyword(collection_name, text, limit)

        if not results:
            return []

        return results

    def reciprocal_rank_fusion(
        self,
        semantic_results: List[RetrievedDocument],
        keyword_results: List[RetrievedDocument],
        limit: int = 5,
        k: int = 60
    ) -> List[RetrievedDocument]:

        rrf_scores = {}
        doc_map = {}

        for results in [semantic_results, keyword_results]:
            for rank, doc in enumerate(results, start=1):

                chunk_id = doc.chunk_id

                if chunk_id is None:
                    raise ValueError("RRF requires a chunk_id")

                rrf_scores[chunk_id] = (
                    rrf_scores.get(chunk_id, 0)
                    + 1 / (k + rank)
                )

                doc_map[chunk_id] = doc

        sorted_ids = sorted(
            rrf_scores,
            key=rrf_scores.get,
            reverse=True
        )

        return [
            RetrievedDocument(
                text=doc_map[chunk_id].text,
                chunk_id=chunk_id,
                score=rrf_scores[chunk_id]
            )
            for chunk_id in sorted_ids[:limit]
        ]

    async def hybrid_search(self, project: Project, text: str, limit: int = 5):
        if not callable(getattr(self.vectordb_client, "search_by_keyword", None)):
            return await self.search_vectordb_collection(project=project, text=text, limit=limit)
        # condidat_limit = limit * limit
        semantic_results, keyword_results = await asyncio.gather(
            self.search_vectordb_collection(project=project, text=text, limit=limit),
            self.search_by_keyword(project=project, text=text, limit=limit)
        )

        return self.reciprocal_rank_fusion(semantic_results or [], keyword_results or [], limit=limit)


    async def answer_rag_question(self,project:Project, query:str, limit:int=2):
        retrieved_results = await self.hybrid_search(project=project, text=query, limit=limit)
        # print(retrieved_results)
        if not retrieved_results:
            return None, "", [], []

        system_prompt = self.template_parser.get_template("rag", "system_prompt")


        document_prompt = "\n".join([
            self.template_parser.get_template("rag", "document_prompt", {
                "doc_num":id+1,
                "chunk_text":self.generation_client.process_text(chunk.text)})
            for id,chunk in enumerate(retrieved_results)
        ])

        footer_template = self.template_parser.get_template("rag", "footer_prompt", {"query":query})

        chat_history = [
            self.generation_client.construct_prompt(system_prompt, self.generation_client.enums.SYSTEM.value),
        ]
        full_prompt = "\n\n".join([document_prompt, footer_template])
        result = self.generation_client.generate_text(prompt=full_prompt,chat_history=chat_history)

        ## we add retrieved_results to the result
        contexts = [doc.text for doc in retrieved_results]
        return result, full_prompt, chat_history, contexts
