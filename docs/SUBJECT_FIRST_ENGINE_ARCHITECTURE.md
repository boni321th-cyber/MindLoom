# MindLoom subject-engine architecture

## Actual architecture

MindLoom registers **25 dedicated subject engines** and a separate shared
Global AI route for the general and science contexts. The shared diagram,
voice, OCR, graph, symbolic mathematics, ingestion and learning-analytics
capabilities are reusable tools, not extra subject engines.

All subject engines are lazy-loaded through `src/engines/global_core.py`.
Registration and routing do not imply that every engine has broad expert
capability. The capability inventory below records the code currently
implemented; it is not a claim of complete sector coverage.

## Audited subject capability inventory

| Subject engine | Implemented domain-specific capability IDs | Current scope |
|---|---|---|
| Mathematics | `linear_equation` | One symbolic equation capability plus shared evidence retrieval |
| Physics | `projectile_motion`, `linear_kinematics`, `work_and_energy`, `unit_conversion` | Selected mechanics calculations plus Pint-backed dimensional unit conversion |
| Chemistry | `molecule_analysis`, `reaction_balance`, `chemical_equilibrium` | RDKit descriptors, ChemPy/SymPy balancing, Cantera equilibrium and periodic-table element validation |
| Biology | `dna_sequence_analysis` | Biopython sequence operations with bounded standard-library fallback |
| Geography | `great_circle_distance`, `spherical_polygon_area` | Spherical coordinate calculations |
| ICT | `base_conversion`, `truth_table`, `boolean_expression_truth_table` | Number systems and Boolean logic |
| Economics | `market_equilibrium`, `price_elasticity` | Selected microeconomics calculations |
| Statistics | `descriptive_statistics`, `frequency_table`, `pearson_correlation`, `one_sample_t_test`, `probability_distribution`, `hypothesis_test` | Descriptive statistics, 16 probability distributions and 12 parametric/nonparametric hypothesis-test families |
| Electronics | `ohms_law` | Basic DC circuit relation |
| Astronomy | `kepler_orbital_period` | Idealized Kepler period calculation |
| English | `text_profile` | Supplied-text profiling, not comprehensive language tutoring |
| Bangla | `text_profile` | Supplied-text profiling, not comprehensive Bangla NLP |
| Music | `midi_pitch_frequency` | MIDI pitch-to-frequency conversion |
| History | `chronology_audit`, `timeline_interval_analysis` | Sort supplied events and calculate date intervals; does not verify historical truth |
| Computer Science | `python_static_analysis` | Bounded Python AST inspection: syntax, structure, complexity and sensitive API indicators; never executes submitted code |
| Business & Management | `break_even_analysis`, `unit_economics`, `discounted_cash_flow`, `inventory_turnover` | Supplied-input operating and finance models with explicit simplifications |
| Accounting & Finance | `financial_ratios`, `straight_line_depreciation`, `cash_conversion_cycle` | Supplied-statement ratios and working-capital calculations; not accounting/tax advice |
| Psychology | `likert_scale_score`, `cronbach_alpha`, `z_score_standardization` | Descriptive scale and reliability calculations; not diagnosis or psychometric validation |
| Sociology & Anthropology | `categorical_crosstab`, `shannon_diversity`, `gini_coefficient` | Descriptive categorical, diversity and inequality statistics |
| Political Science | `dhondt_seat_allocation`, `largest_remainder_allocation`, `voter_turnout` | Mathematical allocation and supplied-count summaries; no election-data verification |
| Philosophy & Ethics | `argument_structure`, `propositional_truth_table`, `propositional_argument_validity` | Formal structure and truth-functional validity; no natural-language truth or moral verdict |
| Law | `legal_citation_completeness`, `irac_structure_check` | Citation-field and IRAC structure checks; not legal research or legal advice |
| Engineering | `axial_member_analysis`, `simply_supported_beam_center_load`, `thermal_expansion` | Selected idealized mechanics/material calculations; not design approval or code compliance |
| Health & Sports Science | `session_training_load`, `weekly_training_load_summary` | Descriptive training-load summaries; not clinical assessment or training prescription |
| Arts & Design | `color_contrast`, `hsl_color_harmony`, `palette_contrast_audit` | Colour mathematics and WCAG contrast checks; not a complete accessibility audit |

Every engine also inherits `domain_query` and `knowledge_search` from
`SourceGroundedSubjectEngine`. Both currently resolve to the same retrieval
handler; treat them as compatibility aliases, not two independent capabilities.
They search approved, attributable source passages and are not a substitute for
dedicated domain methods.

## Evidence review and authorization

Passage review is default-deny. A reviewer name and rationale are not
authentication. The base engine exposes `configure_reviewer_authorizer` for
trusted server-side setup. The callback must return literal boolean `True`;
missing callbacks, false/non-boolean results and callback exceptions reject
review. The callback must validate an authenticated reviewer and permission
for the specific subject and document.

`GlobalCore(reviewer_authorizer=...)` can inject a subject-scoped policy into
all lazily-created engines. Its callback signature is
`(subject_id, reviewer, passage_id, approved, rationale) -> bool`.
The default remains deny-all. Never accept a client-controlled callback or
treat user-supplied reviewer text as identity. The public API does not currently
provide an authenticated approval workflow; no such workflow is implied by
this dependency-injection capability.

## Shared capabilities

Safe arithmetic, symbolic math utilities, graph rendering, document ingestion,
OCR, audio, diagram rendering, retrieval, learning analytics and output
validation are reusable capabilities. They are not additional subject engines.
A shared capability may be invoked only with validated inputs and outputs that
satisfy its contract.

## Student data and security

Student-owned records are protected with Supabase Row Level Security. Client
requests must use a publishable key and the student's Auth token; server-only
secret/service-role keys must never be sent to the browser. Admin controls and
audit records are private and must be accessed only by trusted server-side
admin workflows.

## Validation status

GitHub Actions runs Python unit tests and a Next.js production build on pushes
to main. Live model benchmarks are separate because they require a configured
model secret and incur provider usage. Report benchmark totals and pass rates
only after a completed run.

## Improvement priorities from this audit

1. Add broad, independently validated capabilities to the 11 source-only
   engines, using temporary test inputs and no bundled curriculum.
2. Expand the 13 existing engines beyond their current narrow capability set;
   validate edge cases, units, numerical stability and failure behaviour.
3. Add cross-engine tests and property-based or reference-value tests where
   practical.
4. Integrate a real authenticated reviewer identity and audit trail before
   enabling any production source approvals.


## Statistics probability and inference capability (2026-12-16)

The Statistics engine now provides two additional SciPy-backed capabilities.

### Probability distributions

`probability_distribution` supports discrete Bernoulli, binomial, geometric,
Poisson, hypergeometric and negative-binomial distributions; and continuous
uniform, normal, exponential, gamma, beta, log-normal, Weibull-min, chi-square,
Student-t and F distributions. Supported operations include PDF/PMF, log
density/mass, CDF, survival function, quantile/inverse survival, moments and
central intervals. Parameters, domains, operation/distribution compatibility,
quantile probabilities and vector lengths are validated. The distribution
names are explicitly allowlisted; arbitrary SciPy attributes cannot be called.

### Hypothesis testing

`hypothesis_test` supports one-sample, independent and paired t-tests;
Mann–Whitney U; Wilcoxon signed-rank; one-way ANOVA; Kruskal–Wallis;
Shapiro–Wilk; chi-square goodness-of-fit and independence; Fisher exact; and
exact binomial tests. It validates sample sizes, paired lengths, contingency
table shapes/counts, alternatives and probability bounds. T-test outputs
include degrees of freedom when provided by SciPy and confidence intervals
when supported by the SciPy result object.

The API explicitly warns that a p-value is not the probability that the null
hypothesis is true. Users must check sampling design, independence,
distributional assumptions, multiple testing and practical effect sizes.
Statistical tests do not establish causation. The engine does not select a
test automatically without a justified study design, and it does not invent
data or store learner observations.

### Verification

`tests/test_statistics_probability.py` covers all 16 allowlisted
distributions, density/mass/CDF/survival/quantile/moment/interval operations,
all 12 hypothesis-test families, directional alternatives, domain boundaries
and malformed inputs. SciPy is supplied to CI through the optional
science-core dependency group; it remains optional in the Render base API.


## Learning-quality benchmark

`tests/subject_topic_benchmark.py` now contains 145 ephemeral prompts across
all 25 subject contexts and exercises `AIEngine.generate_lesson`. It does not
claim that the subject-specific engine performed the lesson generation:
the shared lesson generator is the system under evaluation, while subject
engine registration is reported separately.

The automatic five-point score checks only output structure (title, level
step count, spoken content, board content, final question). Every response
also carries a 10-dimension, 0–4 independent expert-review template. The
report does not claim factual correctness or learning gain. Those require
independent subject-expert scoring and learner pre/post assessments, ideally
with a comparison group. Test prompts are temporary and are not ingested as
knowledge, saved as lessons, or added to subject capabilities.

Unit tests for the rubric live in `tests/test_learning_benchmark.py`.


### How to interpret learning quality (do not overclaim)

The five-point automated score is a structural compliance indicator only. It
must never be reported as a percentage of teaching quality or learning gain.
For expert review, two independent subject-qualified reviewers should score
the ten dimensions (0–4 each, 40 points maximum) while blind to the model
identity. Record critical factual errors separately; a critical error blocks
a high-quality designation regardless of the average. Resolve large reviewer
disagreements and report per-dimension agreement, not only a single mean.

A claim that MindLoom improves learning requires a separate consented learner
study: baseline assessment, lesson exposure, an equivalent but non-identical
post-assessment, a delayed retention assessment (for example, after seven
days), and a transfer task. Prefer randomized assignment to an appropriate
comparison condition, preregister outcome measures, report uncertainty,
attrition and subgroup results, and use pseudonymous identifiers. Do not
infer learning from response length, user satisfaction, model output validity
or a high structural score. No learner cohort has been tested by this code.
