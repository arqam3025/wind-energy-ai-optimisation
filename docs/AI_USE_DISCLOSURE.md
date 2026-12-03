# Declaration of generative AI use (DRAFT: to be completed and edited by the author)

> **For the author:** this draft records how an AI assistant was used during the project, so that
> the declaration is accurate. Before submitting:
> 1. Check your university's and the target journal's current AI policies; their wording takes
>    precedence over this draft.
> 2. Complete every item marked **[AUTHOR]** truthfully.
> 3. Rewrite the text in your own words.
> 4. Agree the final wording with your supervisor.
>
> Do not understate the AI's role. Examiners and editors value an accurate declaration, and an
> inaccurate one is a serious academic-integrity risk.

## 1. Short declaration (for the thesis front matter or a journal's declaration section)

During this work the author used **Claude (Anthropic), through the Claude Code software-development
assistant**, extensively. It was used to:
- design and write research software;
- run and debug experiments;
- propose statistical analysis plans for the author to approve;
- build the deployment infrastructure;
- draft documentation and manuscript text.

The author set the research goals, made or approved every methodological and scoping decision
(including the approval of each pre-registered protocol before its sealed test was run), and
reviewed the results. **[AUTHOR: state here the parts you wrote, verified or substantially revised
yourself.]** The author takes full responsibility for the content of this work. The AI tool is not
an author.

## 2. Detailed record of AI assistance

| Area | What the AI assistant did | What the author did |
|---|---|---|
| Research software | Wrote most of the Stage 3–6 code (`publication_v2/stage3*`–`stage6`), the `windgrid` package (service, API, CLI), the dashboard pages added after Stage 4, and the tests | Set requirements; reviewed and ran the code; **[AUTHOR: list code you wrote or modified yourself]** |
| Data handling | Wrote the data loaders, admission records and integrity checks; diagnosed loader failures (for example the Kelmarsh duplicate rows, under the author-approved structural-check procedure) | Chose the datasets; approved data-access steps; **[AUTHOR]** |
| Experimental and statistical design | Proposed hypotheses, margins, inference methods (weekly units, block bootstrap, Holm) and the train/validation/sealed splits; drafted every confirmatory protocol | Reviewed and **approved and froze each protocol** (Stages 3.3, 4, 5, 6) before its sealed test; chose between the options presented (for example the Stage 6 scope and the decision to proceed to the sealed test) |
| Running experiments | Ran development, validation and sealed runs on the author's computer and reported every result, including negative ones | Approved each sealed run; **[AUTHOR]** |
| Engineering and deployment | Built CI/CD (GitHub Actions), Docker images, Kubernetes manifests, Terraform for Azure and the deployment pipeline | Created the Azure for Students and GitHub accounts; ran the one-time Azure setup in Cloud Shell; approved the deployment |
| Writing | Drafted the manuscript (`docs/MANUSCRIPT.md`), results documents and READMEs, using placeholders where references were needed | **[AUTHOR: rewrote the thesis and paper in their own words; added and verified every reference]** |
| References | **Did not supply references.** It inserted `[CITE: …]` placeholders and was instructed not to invent citations | **[AUTHOR: found, read and verified every cited source]** |
| Figures | Wrote the plotting code for the publication figures | **[AUTHOR]** |

## 3. Safeguards against AI error

- Every confirmatory result comes from a protocol frozen before the test data was opened. Each
  protocol's SHA-256 is recorded in its runner and pushed publicly with a timestamp.
- The sealed-test runners refuse to run on a modified code tree or a changed protocol, and every
  output is checksummed. Deviations are logged.
- Results were reported regardless of outcome, including negative and inconsistent development
  results (for example the absence of a Stage 6 benefit in 2022–2023).
- The code has automated tests: about 310 run in continuous integration on every change, plus
  data-dependent suites run locally.
- **[AUTHOR: describe how you checked the code and results yourself, for example re-running
  analyses or reviewing key functions.]**

## 4. Version and tool details

- Tool: Claude Code (Anthropic), model family Claude Opus.
- Period of use: **[AUTHOR: start date]** to December 2026.
- Session records exist for this project. **[AUTHOR: state whether you will make them available
  to your examiners if requested.]**
