# N.O.V.A. --- Debugging and Troubleshooting

## Procedure

Reproduce; record environment/version/request ID; identify layer;
inspect redacted logs/metrics; form testable hypothesis; make smallest
safe change; add regression test; verify and document. Never include
passwords, session tokens, private conversation content or storage
credentials.

## Frontend

Check browser console/network, session expiry/cookie attributes, SSE
proxy buffering/closure, Markdown sanitisation, duplicate optimistic
messages, responsive layout and theme state.

## API

Check `/health`, `/ready`, database connectivity/migrations,
validation/ownership, quotas, timeouts/cancellation, correlation IDs and
safe error responses. Never expose stack traces publicly.

## Inference

Check checkpoint integrity/compatibility, model/tokenizer versions,
device/precision support, KV-cache dimensions/memory, sampling, context
accounting, OOM/timeouts and quantisation quality. Compare to
unquantised PyTorch baseline.

## Training

Check dataset manifest/licence, tokenizer version, split contamination,
loss scaling/gradient accumulation, scheduler and optimiser state, RNG
state, gradient norms, precision support, data-loader stalls and
storage. On resume, verify optimiser, scheduler and step state.

## RAG/document processing

Check file signature/format/size, malware scan/quarantine, PDF page
count/text extraction, OCR language/confidence, chunk metadata/page
refs, embedding model/version/dimensions, pgvector index, hybrid
fusion/dedup, ownership filter, citations and deletion cascade. Never
mark a failed extraction/indexing operation successful.

## Deployment

Check container health/readiness, env/secrets, migrations, storage
permissions, internal inference authentication, proxy timeouts/SSE
buffering, GPU capacity, backups and restore evidence.

## Incidents

For security/data-isolation incidents, restrict access, preserve
relevant redacted audit evidence, rotate affected credentials if needed,
assess scope and follow incident response. Do not silently suppress
failures.
