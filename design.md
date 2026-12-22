# N.O.V.A. --- Product and Interface Design

## Design identity

**Identity:** Instrumental Intelligence\
**Product:** N.O.V.A. --- Neural Operations & Virtual Architecture\
**Tagline:** Build. Train. Think. Evolve.

The interface should feel technical but approachable, minimal and
original. It must not imitate a particular existing AI chat product.

## Product environments

### CONVERSE

Public conversational experience prioritising conversation, readable
responses, saved chats, document attachments, citations and clear usage
feedback.

### LAB

Private developer environment for model training, dataset management,
experiment tracking, evaluation and checkpoint management. Training
controls must not clutter public chat.

## Visual system

-   Responsive mobile, tablet, laptop and desktop layouts.
-   Light and dark themes; system preference by default.
-   Design tokens for colour, spacing, typography, borders, elevation
    and focus states.
-   Clear hierarchy and restrained motion.
-   Keyboard navigation, visible focus and reduced-motion support.
-   Accessible contrast and semantic controls. Exact colours, typography
    and component measurements are finalised during implementation and
    usability review.

## Conversation experience

-   Conversation list and current conversation.
-   Buffered incremental streaming.
-   Safe Markdown: headings, lists, tables, blockquotes and links.
-   Syntax-highlighted code with exact copy behaviour.
-   LaTeX maths.
-   Copy, retry, edit and regenerate.
-   Indicate web or document sources.
-   Clickable citations open relevant document locations where
    supported.
-   Display uncertainty and missing evidence plainly.

## Document experience

-   PDF, TXT and DOCX uploads.
-   Show validation, scanning, processing, indexing, failure and
    deletion states.
-   Document library.
-   Manual attachment is default; optional library-wide retrieval per
    conversation.
-   Visible, controllable document-access scope.
-   Citations include document name, page and section where available.

## Settings and account

Account/session management, theme preference, conversation controls,
document library controls and usage information. Never expose internal
prompts, secrets, model weights or private training assets.

## LAB experience

Organise model generations/checkpoints, dataset manifests/licence
status, training runs/hardware, evaluation/regressions, tokenizer
versions and model promotion/retirement status.

## Safety and accessibility

Sanitize rendered content; reject unsafe HTML and link schemes. Treat
retrieved content as untrusted. Uploaded content cannot override system
instructions. Support keyboard navigation, screen readers and reduced
motion. Identify uncertain OCR results.
