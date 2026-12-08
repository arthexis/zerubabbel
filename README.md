# Zeru Babel

Experimental reversible Spanish syllable codec and directional corpus statistics.

## Local usage

Python >=3.10; `uv venv .venv && uv pip install --python .venv/bin/python silabeador==1.2.4.post1` (or install the pinned dependency directly). Run `.venv/bin/python -m unittest discover -s tests -v`.

Pipe UTF-8 JSON Lines with edition, book_id, chapter, verse and text into `.venv/bin/python -m zerubabbel --output corpus/new-run`. The destination must not exist. A run is complete only after successful producer and consumer exits and verification of the expected record count. Keep corpora and derived statistics out of Git. Use one edition per run for independent relation registries. No text rights are inferred from IDs; the source adapter must verify rights and provenance.

## Binary v1

Little-endian uint32. Low two bits classify payload: 00/01 literal base-33 length-ranked text; 10 oriented base-33 text; 11 Unicode scalar plus nine orientation bits or reserved capitalization control. Length ranges are disjoint. Alphabet is abcdefghijklmnñopqrstuvwxyzáéíóúü. Capacity for lengths 1..6: 256,256,256,256,16,1. Zero is neutral/overflow; six-letter syllables have no orientation. The case control carries a six-bit uppercase mask. Other characters and long syllables use literal Unicode scalars; no normalization of input. Orientations are first-seen local transition IDs, not learned geometric coordinates. They depend on corpus order. START/END are relation-only verse boundaries. Spaces and punctuation are explicit, and case controls do not participate in transitions.

Outputs: next.bin, from.bin, index.jsonl (edition, book, chapter, verse, offset, count, UTF-8 SHA256), relation tables, word and syllable counts, statistics.json. Offsets are token counts, not byte offsets. Both directions decode without the relation registry. Each input record is checked for exact roundtrip. One-pass refers to tokenization of source records, not rights verification or evaluation. No predictive claims yet: NEXT contains observed future labels; training must avoid leakage and use held-out data.

## Next steps

Add atomic completion/checkpointing and independent on-disk decode CLI; audit syllabifier fallbacks and linguistic accuracy, per-syllable saturation and position-conditioned entropy. Add source provenance, schema version and versification to the stream envelope. Align editions at verse/range level, with explicit unmapped and many-to-many cases. Compare observed NEXT and COME FROM with held-out predictions, not oracle orientations. Geometry and model training are deferred.

## Resumable batches

Use `--resume --expected-offset N --expected-records K` with a source stream starting at N. The checkpoint is authoritative; append tails from failed batches are truncated on resume. A single CLI writer is enforced. Checkpoint saves transition assignments and counts; a run is complete only when its expected edition record count is reached. The digest now hashes concatenated fixed-width SHA256 record digests. `python -m zerubabbel.analysis corpus/run` reports directional diversity and entropy by syllable length.

## Cache and frequency-controlled analysis

Use `--cache corpus/syllables.sqlite` with the same cache on successive bounded batches. Segmentation results are keyed by the tokenizer, Python and dependency fingerprint, and stored as JSON in SQLite; a cache miss retains the original syllabifier and exception retry. Rank/unrank and packing/unpacking memoization do not change codec v1. Cache contents are local corpus-derived data and must not be committed. Run `python -m zerubabbel.frequency corpus/run` for exact rarefaction without replacement at equal sample sizes and saturated type inventories. `python -m zerubabbel.verify corpus/run` consumes the source JSONL again and verifies index identity, text hashes, exact decoded text in both directions and stream length. A source with blank records is preserved verbatim. No claim of predictive accuracy is made from observed edges.
