# How the question set was built

1. `evals/generate_questions.py` drafted 50 candidates from 25 pages sampled with a fixed seed (2 per page: one paraphrase, one exact term). All 50 quotes were found verbatim in their page.
2. Each candidate was reviewed by hand. 30 were kept: 15 paraphrase, 15 exact term.

| Reason for rejecting | Count |
| --- | --- |
| Several pages answer it, so retrieval cannot be scored against one source | 7 |
| Kept as reserve to balance sections and question types | 7 |
| The source page does not answer it | 1 |
| Question and answer or quote do not match | 2 |
| Unrealistic question nobody would ask | 2 |
| Duplicate of another candidate | 1 |

Two kept questions were edited: one asked two things at once, and one had a wrong expected answer because the generator only saw the first 12,000 characters of a long page.

A verbatim quote proves the evidence exists, not that the question is good: 20 of 50 candidates with valid quotes were still unusable.
