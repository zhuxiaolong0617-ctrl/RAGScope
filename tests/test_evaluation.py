from rag_app.evaluation import EvaluationCase, evaluate_retrieval, summarize_results
from rag_app.types import RetrievedChunk


class FakeRetriever:
    def __init__(self, chunks_by_question):
        self.chunks_by_question = chunks_by_question

    def retrieve(self, question: str) -> list[RetrievedChunk]:
        return self.chunks_by_question[question]


def test_evaluate_retrieval_reports_first_matching_rank():
    retriever = FakeRetriever(
        {
            "第8周主项目是什么？": [
                RetrievedChunk(text="第8周：完成一个可展示主项目。", metadata={}, score=0.1),
                RetrievedChunk(
                    text="推荐主项目：智能客服知识库助手。",
                    metadata={"chunk_index": 14},
                    score=0.2,
                ),
            ]
        }
    )

    results = evaluate_retrieval(
        retriever,
        [
            EvaluationCase(
                question="第8周主项目是什么？",
                expected_terms=["智能客服知识库助手"],
            )
        ],
    )

    assert results[0].matched is True
    assert results[0].rank == 2
    assert results[0].matched_chunk.metadata["chunk_index"] == 14


def test_evaluate_retrieval_reports_misses():
    retriever = FakeRetriever(
        {
            "RAG安排在哪一周？": [
                RetrievedChunk(text="周五：RAG入门", metadata={}, score=0.1),
            ]
        }
    )

    results = evaluate_retrieval(
        retriever,
        [
            EvaluationCase(
                question="RAG安排在哪一周？",
                expected_terms=["第5周", "RAG入门"],
            )
        ],
    )

    assert results[0].matched is False
    assert results[0].rank is None
    assert results[0].matched_chunk is None


def test_summarize_results_reports_hit_rate_and_average_rank():
    retriever = FakeRetriever(
        {
            "question one": [
                RetrievedChunk(text="target one", metadata={}, score=0.1),
            ],
            "question two": [
                RetrievedChunk(text="wrong", metadata={}, score=0.1),
                RetrievedChunk(text="target two", metadata={}, score=0.2),
            ],
            "question three": [
                RetrievedChunk(text="wrong", metadata={}, score=0.1),
            ],
        }
    )
    results = evaluate_retrieval(
        retriever,
        [
            EvaluationCase(question="question one", expected_terms=["target one"]),
            EvaluationCase(question="question two", expected_terms=["target two"]),
            EvaluationCase(question="question three", expected_terms=["missing"]),
        ],
    )

    summary = summarize_results(results)

    assert summary.total == 3
    assert summary.matched == 2
    assert summary.hit_rate == 2 / 3
    assert summary.average_rank == 1.5
