# Badge Rules

A badge should communicate useful, verifiable information. Its existence is not
proof that the underlying claim is current. Omit unsupported or distracting
badges rather than filling a row.

| Claim | Evidence to check |
|---|---|
| CI status | Actual workflow, repository identity, and intended branch |
| License | License file and scope boundaries; if it covers only part of the repo (e.g., code vs content/assets), reflect that scope in the badge label and license text |
| Supported runtime | Declared requirements and relevant compatibility evidence |
| Published version or image | Authoritative registry/release entry for this project |
| Coverage | Actual report/service and its project/branch configuration |
| Downloads, stars, contributors | Correct public project identity and live source |
| Security or other quality status | The named service's real assessment and scope |

Local package metadata alone does not prove publication. A user's request to
add a badge authorizes the work, not a fabricated result. Use dynamic status
sources when appropriate; do not encode a static passing percentage or security
claim without evidence.

Group useful badges near the title and keep them visually subordinate to the
project's purpose and primary action. Prefer consistent sizes and treatment;
a deliberate variation may be reasonable and is a visual review decision, not
a broken README. Use color and recognizable logos legibly without implying
unverified status.

Stars, sponsor panels, and contributor walls are optional even for public
community projects. Include them only when real and relevant to the reader;
choosing one does not require adding the others.

Verify each badge image and destination. Use real owner, repository, workflow,
package, and branch values. Reference-style links can keep a busy badge row
maintainable, but are not needed for a sparse header. Avoid presenting copied
example URLs as ready-to-use project facts.
