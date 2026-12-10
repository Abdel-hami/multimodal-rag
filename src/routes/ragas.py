from typing import Annotated
from fastapi import Path as PathParameter
import json
from pathlib import Path

from fastapi import APIRouter, Request, HTTPException
from models.ProjectModel import ProjectModel
from controllers.NLPControllers import NLPController
from controllers.RetrievalEvalController import RetrievalEvalController
from routes.schemas.ragas import RetrievalEvalRequest
import asyncio
import logging
from helpers.config import get_config


logger = logging.getLogger("uvicorn.error")

ragas_router = APIRouter(
    prefix="/api/v1/ragas",
    tags=["api_v1", "ragas"],
)



@ragas_router.get("/")
async def root():
    return {"message": "ragas api"}


@ragas_router.get("/eval/rag_answers/{project_id}")
async def get_rag_answers(request:Request, project_id: Annotated[int, PathParameter(gt=0)]):
    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)
    project = await project_model.get_project_or_create_one(project_id=project_id)

    nlp_controller = NLPController(
                request.app.vector_db_client,
                request.app.embedding_client,
                request.app.generation_client,
                request.app.template_parser
                )

    ## load evaluation questions
    eval_dataset_path = get_config().DATA_DIR / "eval" / "eval_dataset.json"

    with open(eval_dataset_path, "r") as file:
        eval_dataset = json.load(file)

    i = 0
    eval_results = []

    for item in eval_dataset:

        question = item["question"]
        ground_truth = item["ground_truth"]

        if not question:
            logger.warning("question not found")
        if not ground_truth:
            logger.warning("ground_truth not found")

        answer, _, _, contexts = await nlp_controller.answer_rag_question(project=project,query=question, limit=3)
        logger.info("start appending rag answers...")

        eval_results.append(
            {
                "question":question or "",
                "answer":answer or "",
                "contexts":contexts or "",
                "ground_truth": ground_truth or ""
            }
        )
        logger.info(f"[ok] question {i+1}: {question[:40]}")
        i+=1

        logger.info("rag answering end successfully")


    output_path = get_config().DATA_DIR / "eval" / "rag_results.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(eval_results,file, ensure_ascii=False, indent=2)

    return {
        "message":f"{len(eval_results)} saved successfully to {output_path}"
    }

@ragas_router.get("/eval/evaluate")
async def evaluate():

    try:
        from controllers.RagasEvalController import RagasEvalController
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Install src/requirements-eval.txt to enable RAGAS scoring") from exc
    ragas_controller = RagasEvalController(setting=get_config())

    reval_dataset_path = get_config().DATA_DIR / "eval" / "rag_results.json"
    # eval_dataset_path = "/asset/eval/eval_dataset.json"
    dataset = await ragas_controller.generate_ragas_dataset(reval_dataset_path)

    logger.info("start ragas evaluation...")
    score =  await ragas_controller.evaluate(dataset=dataset)
    logger.info("sevaluation ends successfully")

    # output_path = "assets/eval/ragas_report.csv"
    output_path = get_config().DATA_DIR / "eval" / "ragas_report.csv"

    score.to_pandas().to_csv(output_path, index=False, encoding="utf-8-sig")

    return {
        "message": "evaluation ends successfully",
        "score": score.to_pandas().fillna(0).to_dict(orient="records")
    }



## evaluate retrieval
@ragas_router.post("/eval/evaluate_retrieval/{project_id}")
async def evaluate_retrieval(request: Request, project_id: Annotated[int, PathParameter(gt=0)], eval_request: RetrievalEvalRequest):
    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)
    project = await project_model.get_project_or_create_one(project_id=project_id)

    nlp_controller = NLPController(
        request.app.vector_db_client,
        request.app.embedding_client,
        request.app.generation_client,
        request.app.template_parser,
    )
    controller = RetrievalEvalController(nlp_controller=nlp_controller)
    return await controller.evaluate(
        project=project,
        samples=[sample.model_dump() for sample in eval_request.samples],
        k=eval_request.k,
    )
