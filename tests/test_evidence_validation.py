import pytest

from app.evidence_validation import validated_span
from app.rag import ABSTAIN, answer
from evaluation.evaluate import ExampleChunk


@pytest.mark.parametrize("output", [
    '7.4', '7.4 mg/dL [2]', '{"answer":"7.4 mg/dL","citation":true}',
    'Add medication. 7.4 mg/dL [1]', '7.4 g/dL',
])
def test_generated_output_rejects_missing_units_invalid_citations_or_unsupported_text(output):
    assert validated_span(output, ['Synthetic glucose 7.4 mg/dL.']) is None


def test_structured_citation_and_explicit_abstention(monkeypatch):
    assert validated_span('{"answer":"7.4 mg/dL","citation":1}', ['Synthetic glucose 7.4 mg/dL.']) == ('7.4 mg/dL', 1)
    chunks = [ExampleChunk('dev-1', 'dev', 1, 1, 'Fasting glucose 7.4 mg/dL.')]
    monkeypatch.setattr('app.rag.generate_grounded_answer', lambda *_: 'INSUFFICIENT_EVIDENCE')
    assert answer('What was fasting glucose?', chunks, {'dev': 'dev.pdf'}, generate=True)['answer'] == ABSTAIN


def test_conflicting_records_and_treatment_advice_abstain_before_generation(monkeypatch):
    def forbidden(*args):
        raise AssertionError('Inadequate evidence must not reach the model')
    monkeypatch.setattr('app.rag.generate_grounded_answer', forbidden)
    chunks = [
        ExampleChunk('dev-1', 'dev', 1, 1, 'Fasting glucose 7.4 mg/dL.'),
        ExampleChunk('dev-2', 'dev', 2, 1, 'Fasting glucose 8.2 mg/dL.'),
    ]
    for question in ('What was fasting glucose?', 'What dose should I take?'):
        outcome = answer(question, chunks, {'dev': 'dev.pdf'}, generate=True)
        assert outcome['answer'] == ABSTAIN
        assert not outcome['citations']
