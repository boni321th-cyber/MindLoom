# Engine quality and scientific-library integration audit

Audit baseline: GitHub `main` at `ae7e574858de61db92c6d32aa2a31455abb678a5`; changes in this audit branch are identified separately below.

## Executive finding

MindLoom has 25 registered subject-engine modules, but registration must not be described as 25 complete expert systems. The code contains real bounded calculators and source-retrieval contracts; its main quality gap is narrow capability coverage and uneven use of the optional scientific libraries. The library inventory is substantially broader than the set of adapters actually wired into engines.

No hardcoded chapter catalogue or sample curriculum was found in the subject-engine modules reviewed in this pass. That does not certify every file in the repository; continued duplicate and placeholder scanning is required.

## Confirmed architecture

- `GlobalCore` lazily loads 25 subject modules.
- 14 subject modules declare local deterministic capabilities.
- 11 additional subject modules call `register_discipline_capabilities`; the shared module maps 31 bounded handlers to those domains.
- All engines inherit source-grounded retrieval. `domain_query` and `knowledge_search` currently load the same `_search_knowledge` handler and should be treated as aliases, not independent reasoning systems.
- The 11 shared calculators are actual input-driven calculations with validation and limitations; centralizing them is not by itself evidence of fake code. The single 59 KB module is, however, a maintainability/refactoring candidate.

## Library wiring evidence

| Domain | Verified code path | Current gap |
|---|---|---|
| Mathematics | `SymbolicMathExecutor` uses SymPy for bounded polynomial solving; `SymbolicCalculusExecutor` adds differentiation, indefinite integration, limits and Taylor series through a restricted AST | NumPy, SciPy and Z3 remain candidates; symbolic calculus is single-variable and bounded, not comprehensive university-level mathematics |
| Physics | Local bounded mechanics calculations plus a Pint-backed `unit_conversion` capability added in this branch | Pint is wired and CI-tested; Pymunk remains an unintegrated simulation candidate |
| Chemistry | RDKit SMILES descriptors; ChemPy balancing with SymPy fallback; Cantera equilibrium; `periodictable` element-symbol validation added in this branch | Periodic-table validation is CI-tested; native RDKit/Cantera worker checks and broader chemistry validation remain |
| Biology | Biopython-backed sequence operations added in this branch, with standard-library fallback | scikit-bio and Biotite remain unintegrated candidates |
| Statistics | SciPy distributions and hypothesis tests; standard-library descriptive calculations | A standalone one-sample t-test overlaps with the one-sample branch of `hypothesis_test`; consolidate computation without breaking either capability contract |
| English | Optional spaCy model loaded only when explicitly named and installed | No model is downloaded; grammar/learner feedback is not a broad NLP engine |
| Computer Science | Bounded Python AST static analysis; submitted code is not executed | This is static analysis, not a sandbox or full compiler |
| Geography | Existing spherical distance/polygon tools plus optional GeographicLib-backed WGS84 ellipsoidal inverse geodesic and polygon area | GeographicLib is wired and CI-tested; GeoPandas/Cartopy and full GIS topology/raster workflows remain unintegrated |
| Astronomy, Electronics, Music | Current engine modules use bounded local calculations | Astropy/Skyfield, PySpice/Schemdraw and music21/pretty_midi are not yet wired to those engines |
| Remaining domains | 31 deterministic calculators are centralized in `cross_discipline_capabilities.py` | Each capability is narrow and input-driven; they are not comprehensive expert systems |

Optional manifests are deployment boundaries, not proof of installation or integration. The base Render API should not install every native, ML, audio or GIS dependency. Heavy libraries belong in isolated workers with pinned environments and tested runtime limits.

## Concrete changes in this branch

1. Replaced a stale access-boundary test that rejected all unauthenticated lesson requests. Guest lessons are now tested as allowed without student identity; non-Bearer credentials and invalid supplied tokens remain rejected, and student progress/admin endpoints remain protected.
2. Wired Biopython into Biology DNA sequence analysis for GC fraction, complement, reverse complement and transcription. A bounded standard-library fallback remains for environments without Biopython.
3. Added real Biopython tests and a fallback-path test; CI installs the optional Biopython package for these tests.
4. Corrected the subject-engine capability inventory and stale batch-status/library-catalogue statements to match current executable code.

## Duplicate and correctness candidates requiring follow-up

- The inherited `domain_query` and `knowledge_search` capabilities share one handler. Confirm all call sites and any compatibility contract before removing one.
- Statistics exposes both `one_sample_t_test` and the `one_sample_t` member of `hypothesis_test` for compatibility. This branch now routes both through one shared SciPy calculation and confidence-interval helper while preserving their distinct output schemas; an equivalence regression test checks statistic, p-value and interval.
- Chemistry's internal formula parser previously tokenized element-like symbols without checking the periodic table. This branch now validates symbols through `periodictable.elements.symbol` before either ChemPy or the SymPy fallback runs; retain regression coverage for unknown symbols.
- The cross-discipline capability module is large. Split by domain only when tests prove the extraction preserves capability IDs, handler behavior and registration order.

## Acceptance standard for future engine work

A capability is not complete merely because it returns `ok: true`. Every addition must include:
- A real domain problem and a named, bounded capability.
- An appropriate library when it provides a maintained, scientifically correct implementation; no library for its name alone.
- Explicit units, assumptions, supported domain and limitations.
- Strict input validation, finite/range checks, resource bounds and safe failure behavior.
- Independent reference-value tests, edge cases and metamorphic/property tests where appropriate.
- At least one test against the actual optional library API in CI or a dedicated worker image.
- Teaching usefulness: explainable steps, units, assumptions and a student-checkable result.
- README/catalogue updates; no invented curriculum data or dummy engine claims.

## Validation caveats

This report is a source-level audit plus the branch's CI results. It does not claim production deployment, full scientific validation of every capability, factual accuracy of AI lessons, or measured learning gains.

## Voice engine reliability follow-up (2026-12-18)

A targeted production-path review found that unknown language labels silently
selected the English voice and that the per-content lock dictionary retained
one lock for every unique narration indefinitely. The adapter now validates
supported Bengali/English aliases, rejects non-text and over-12,000-character
narration before network work, and reference-counts per-key locks so idle entries
are removed. Regression coverage exercises malformed inputs, language routing
and cleanup across distinct narration keys. External pronunciation and real
browser/device audio quality still require separate evaluation.

## AI lesson output boundary follow-up (2026-12-18)

The model-output normalizer previously used generic string conversion for
spoken text, board content, metadata and titles. That could turn malformed
structured values into visible narration. It now accepts text fields only,
preserves the legacy string-form board payload, and rejects boolean graph-axis
bounds as numeric values. Dedicated regression tests cover malformed fields
and compatibility. The normalizer still does not independently verify factual
claims or pedagogical effectiveness.

The lesson normalizer also now uses the canonical expression returned by the
shared graph parser, degrades graphs to text if that parser is unavailable, and
bounds graph-axis spans to 200 units. Graph payloads are rebuilt from the
validated allowlist instead of forwarding arbitrary model-supplied keys.
Dedicated tests cover these behaviours. This protects the graph handoff
contract; it does not prove that the graph is pedagogically appropriate.

## Authentication configuration and HTTP semantics follow-up (2026-12-18)

Audit found a mismatch between `.env.example` and the browser client:
the example documented `NEXT_SUPABASE_PUBLISHABLE_KEY`, while Next.js only
exposes browser variables prefixed with `NEXT_PUBLIC_` and the client read
`NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. The example and README now use the
canonical browser variable; a browser-safe legacy
`NEXT_PUBLIC_SUPABASE_ANON_KEY` fallback is supported by the client and API.
The API now preserves Supabase 401 as 401 and 403 as 403 instead of collapsing
both into 401. Tests cover the verified Auth user lookup, malformed/missing
Bearer tokens, absent user identity, key fallbacks and HTTP status semantics.
No live Supabase credentials or production sign-in were available in this code
audit, so deployed environment configuration still needs runtime verification.

The browser session bootstrap now catches storage/session restoration failures
and always releases the initial loading state. Auth-state changes update the
workspace, sign-out clears student progress, and an API-verified 401 clears the
stale local Supabase session; a 403 permission denial does not sign the student
out. This behaviour is covered by the frontend production build, while actual
browser/device sign-in still needs deployed Supabase configuration.

## Business unit-economics input validation (2026-12-18)

A focused audit found that customer acquisition cost accepted fractional `new_customers` values, even though the field represents a count of distinct customers. The Business & Management capability now requires a positive whole-number customer count (integer-valued JSON numbers remain valid) before calculating CAC, LTV:CAC and payback. A regression case verifies that a fractional count is rejected with an explicit validation error. This is input-contract hardening, not a financial forecast or investment recommendation.

## Geography coordinate type validation (2026-12-18)

The Geography engine previously passed coordinate values directly to `float()`, which silently accepted numeric strings such as `"1"`. Coordinates now require actual JSON numeric values and reject booleans and strings before range and finite-value checks. Regression coverage exercises both great-circle distance and spherical polygon inputs. This prevents accidental input coercion; the calculations remain spherical models rather than ellipsoidal geodesy or GIS topology validation.

## Geography metamorphic validation (2026-12-18)

Added three public-GlobalCore metamorphic tests for Geography: distance symmetry and zero-distance/undefined-bearing behavior, shortest-arc distance across the antimeridian, east/west initial-bearing direction, spherical polygon area invariance under reversed vertex winding and explicit ring closure, and four spherical-rectangle area checks against an independently computed analytic reference (including antimeridian-crossing, high-latitude and southern-hemisphere cases). The cases include transcontinental, near-polar and antimeridian-crossing fixtures. These tests target mathematical invariants, not authoritative geodesy: the engine still uses a mean-radius spherical Earth and does not validate polygon self-intersection or replace ellipsoidal GIS libraries.

## Subject benchmark coverage integrity (2026-12-18)

The live lesson benchmark is now version 3.1. Before initializing the model client or making any Groq request, it verifies that prompt coverage matches the complete registered subject-engine set, every subject has at least six non-empty prompts, no subject has duplicate prompts, and the two prompt banks do not silently overwrite a shared subject key. An incomplete or malformed benchmark exits before spending API calls. Added offline tests verify the current 25-engine/190-prompt coverage, missing/unknown subjects, insufficient and duplicate prompt sets, structural assessor boundaries, and the unfilled human-review rubric. The five-point automated score remains a lesson-shape check only; it does not certify factual accuracy, pedagogy or learning gain.


## WGS84 geodesy research and implementation (2026-12-18)

The Geography audit identified that a mean-radius sphere is a useful,
transparent approximation but not the right model for every geodesic task.
GeographicLib documents ellipsoidal inverse geodesics and polygon area on an
ellipsoid, based on Karney's geodesic algorithms. The engine now exposes
separate `ellipsoidal_geodesic_distance` and `ellipsoidal_polygon_area`
capabilities backed by `Geodesic.WGS84`, while preserving the existing
spherical capability contracts and model labels.

The optional dependency is declared in `requirements-optional/geospatial.txt`
and installed in the standard CI test job. Tests call the actual GeographicLib
API, compare the inverse solution to its published Wellington–Salamanca
reference example, verify WGS84 polygon winding/closure invariance, reject
coerced coordinates, and exercise symmetry and ring-rotation metamorphic
properties. If GeographicLib is not installed in a runtime image, the new
capabilities return an explicit dependency error rather than misrepresenting
a spherical fallback as WGS84.

Scope: GeographicLib's polygon accumulator treats self-intersections
algebraically; it does not validate GIS topology. GeoPandas, Cartopy, raster
operations, CRS transformations and spatial indexing remain separate future
worker-level integrations. This adapter is a real geodesic improvement, not a
claim that the Geography engine is a complete GIS system.


## Learning-science benchmark rubric expansion (2026-12-18)

Research basis: Dunlosky et al. (2013), *Improving Students' Learning With
Effective Learning Techniques*, reviews practice testing, distributed
practice, interleaving, self-explanation and related techniques; the review
rates practice testing and distributed practice highly, while noting that
other strategies have more conditional or emerging evidence. A 2025 classroom
meta-analysis of distributed practice reports a moderate aggregate benefit
over massed practice (d=0.54; 95% CI 0.31–0.77). These findings justify
evaluating retrieval and spacing explicitly, not asserting that any fixed
lesson template automatically produces learning gains.

The human-review rubric in `tests/subject_topic_benchmark.py` is now version
2.0 and includes 16 dimensions with reviewer guidance: factual accuracy,
conceptual completeness, reasoning validity, level fit, transfer, misconception
prevention, active recall, self-explanation, spaced practice, interleaving and
cumulative review, actionable feedback, cognitive load, spoken language,
board/visual quality, multimodal alignment, and source/uncertainty honesty.
Scores stay null until a human reviewer fills them. Offline tests check the
rubric schema and ensure that no unreviewed score is fabricated.

The live benchmark is version 3.2. Its five-point automated lesson score still
measures structure only. No human ratings or student pre/post outcomes are
claimed by this code change.


## Chemistry strict-input audit (2026-12-18)

A focused review found that Chemistry converted caller-provided SMILES and
reaction formula values with `str()`. This could turn an object, number,
boolean or list into a plausible-looking input string. The RDKit adapter now
requires actual text before importing or calling RDKit; formula parsing and
both ChemPy/SymPy balancing paths reject non-text formula entries. Empty,
oversized and duplicate reaction formulas remain rejected, and periodic-table
symbol validation still precedes balancing. Offline regression tests exercise
these negative cases. This validates input contracts, not chemical feasibility,
reaction kinetics, or molecular structure correctness beyond the called library.


### Research references used

- Dunlosky, J. et al. (2013). *Improving Students' Learning With Effective Learning Techniques: Promising Directions From Cognitive and Educational Psychology*. Psychological Science in the Public Interest, 14(1), 4–58. https://doi.org/10.1177/1529100612453266
- Mawson, R. D. & Kang, S. H. K. (2025). *The Distributed Practice Effect on Classroom Learning: A Meta-Analytic Review of Applied Research*. Behavioral Sciences, 15(6), 771. https://doi.org/10.3390/bs15060771. The pooled estimate favored distributed over massed practice (d=0.54, 95% CI 0.31–0.77), but substantial heterogeneity (I² about 92.8%) means MindLoom should not hard-code one universal review interval or claim equal effects in every subject.
- GeographicLib Python documentation, version 2.1 (2025-08-21): https://geographiclib.sourceforge.io/html/python/. The documented API provides ellipsoidal inverse/direct geodesics and polygon area; the WGS84 implementation is based on Karney's geodesic algorithms.
- Karney, C. F. F. (2013). *Algorithms for geodesics*. Journal of Geodesy, 87, 43–55. https://doi.org/10.1007/s00190-012-0578-z

These references inform design and implementation choices; they do not replace domain-expert review or MindLoom-specific student outcome experiments.


## Physics strict-measurement audit (2026-12-18)

A cross-capability consistency review found that projectile motion,
constant-acceleration kinematics and work/energy accepted numeric strings
through implicit `float()` coercion, while the Pint adapter already required
actual JSON numbers. A shared finite-measurement validator now rejects
strings, booleans and structured values before calculations. Formula outputs
and physical assumptions are unchanged. Four tests cover invalid types,
non-finite values and known reference results. This is input-integrity
hardening, not validation of the idealized models against experimental data.


## Evidence-informed teaching prompt integration (2026-12-18)

The research was translated into shared prompt instructions used across all
25 registered subject contexts: active retrieval rather than recognition-only
checks, learner self-explanation, misconception correction, transfer to a new
situation, later spaced review, and interleaving only after initial conceptual
understanding. The prompt does not invent a reminder or a universal interval;
the 2025 classroom meta-analysis found a positive average effect but high
between-study heterogeneity. Feedback instructions distinguish a learner's
attempt from a pre-answer explanation, and multimodal alignment requires
spoken narration and board/visual content to track the same concept in order.

Coverage tests assert that these instructions reach Bengali and English
prompt construction for every registered subject. This is a tested prompt
contract, not proof that a live model follows every instruction or that
students retain more. The benchmark's human rubric evaluates these dimensions
separately; only a human review or controlled learner study can assess the
resulting quality and learning outcomes.


## Statistics strict numeric-input audit (2026-12-18)

A cross-domain consistency pass found that Statistics converted numeric strings
and some structured values through `float()` in descriptive samples,
one-sample t-test parameters, SciPy distribution parameters, probability
arguments and confidence levels. These operations now require actual finite
JSON numbers and reject booleans, strings and objects with explicit errors.
Six regression tests include malformed payloads and an unchanged binomial
probability-mass reference result. The SciPy statistical methods and their
interpretation warnings are unchanged; this is input-contract hardening, not
a guarantee of sampling validity, causal inference or statistical significance.


## Mathematics solver domain correctness and Biology sequence tests (2026-12-18)

### Mathematics

The symbolic solver is intentionally scoped to single-variable polynomial equations up to degree four. A research/code review identified a mathematical domain hazard: symbolic simplification of rational expressions can cancel variable denominators and lose excluded points. The restricted AST evaluator now rejects any division whose denominator contains the variable, and explicitly rejects division by zero. It continues to allow division by nonzero constants. Regression tests cover rational-domain rejection, repeated quartic roots, no-real-root equations, and solution-set invariance under nonzero equation scaling. This avoids silently claiming a polynomial solver has correctly handled a rational equation's domain.

### Biology

A dedicated Biology test suite now checks Biopython/fallback sequence invariants: GC fraction excludes ambiguous N bases, reverse-complement is an involution, complement lengths are preserved, U-to-T normalization is consistent, whitespace/case do not change results, invalid alphabets/types and over-limit sequences are rejected, and an all-N sequence reports GC percentage as undefined. The adapter is still a DNA-sequence utility, not a general molecular biology or genomics platform.

### Discipline-specific teaching design

The shared lesson prompt now selects extra practice guidance by discipline. Mathematics uses the NCTM practice principles: reasoning-rich tasks, connected representations, purposeful questions, conceptual understanding before procedural fluency, productive struggle and evidence of student thinking. Science/engineering subjects selectively integrate the National Academies' three-dimensional framework: disciplinary core ideas, scientific/engineering practices, and crosscutting concepts such as patterns, cause/effect, scale, systems, energy/matter, structure/function and stability/change. The instructions explicitly say not to force every practice into every lesson.

Research sources:
- National Research Council (2012), *A Framework for K–12 Science Education: Practices, Crosscutting Concepts, and Core Ideas*, National Academies Press. https://doi.org/10.17226/13165
- National Council of Teachers of Mathematics (2014), *Principles to Actions: Ensuring Mathematical Success for All*, Mathematics Teaching Practices. https://www.nctm.org/uploadedFiles/Standards_and_Positions/PtAExecutiveSummary.pdf

These are design frameworks, not claims that every prompt will implement every practice or that the product has demonstrated causal improvements in learning.


## Statistics probability API audit (2026-12-18)

SciPy discrete distributions support a location shift but do not expose the continuous-distribution scale parameter. The previous allowlist accepted `scale` for all distributions and deferred rejection to SciPy's runtime. The API now rejects that parameter for discrete families before execution, while retaining `loc`. Regression and metamorphic tests assert that binomial PMF probabilities sum to one, the CDF is monotonic and reaches one, standard-normal CDF and survival probabilities are complementary/symmetric, and normal quantile/CDF round trips recover the requested probability. These are numerical invariants, not a substitute for validating sampling design, model fit, assumptions or the broader SciPy catalogue.

## Astronomy and Electronics strict numeric contracts (2026-12-18)

The cross-subject input audit found inconsistent coercion rules in two
remaining local engines. Astronomy's Kepler-period capability and Electronics'
Ohm's-law capability converted numeric strings with `float()`, unlike the
strict JSON-number contracts now used by Physics, Statistics and Geography.
Both adapters now accept only integer/float JSON values (excluding booleans)
and retain finite-value, range and derived-result checks. New regression tests
reject strings, booleans, lists and null-like values, and verify the solar
Earth-orbit period against an independent reference value. No external library
was added: these compact equations do not benefit from introducing a heavy
dependency. The calculations remain a Newtonian two-body period and ideal DC
Ohm's law, not complete astronomy or electronics simulation engines.


## Browser narration and board-step timing correction (2026-12-18)

A review of the actual Next.js workspace found that browser speech and board
progression ran on independent clocks: the board advanced after a fixed
2.2-second interval regardless of narration length. This could interrupt a
long utterance and move the visible board before the student heard the
complete explanation. The fixed interval is removed for browsers with
SpeechSynthesis support; the next step is now activated by the current
utterance's `onend` event. The selected pace adjusts the utterance rate, stale
callbacks are invalidated during cleanup, and provider errors stop playback
with visible feedback. Unsupported browsers retain a bounded, text-length
fallback delay.

The existing browser test suite validates the separate speech-controller
helper and language mapping, not the full React component or real audio
hardware. CI's Next.js build verifies the changed component compiles; actual
Bengali/English voice quality, pause/resume edge cases and mobile browser
behaviour remain manual QA requirements. This change improves timing
synchronization; it does not add a handwriting-stroke renderer.


### Independent references for the Astronomy and Electronics checks

- NASA NSSDC, *Earth Fact Sheet*: Earth's sidereal orbit period is listed as 365.256 days and its semi-major axis as approximately 1 AU. https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
- NASA Science, *Orbits and Kepler's Laws*: describes Kepler's third law and Newton's gravitational form of the orbital-period relationship. https://science.nasa.gov/solar-system/orbits-and-keplers-laws/
- OpenStax, *Physics 19.1: Ohm's Law*: documents (V=IR), the volt/ampere/ohm units and the empirical limitation to ohmic materials. https://openstax.org/books/physics/pages/19-1-ohms-law

The Earth–Sun test is a simplified two-body reference comparison, not an
ephemeris validation. The electronics tool is an ideal DC resistor calculation,
not a nonlinear or time-dependent circuit solver.


## Chemistry equilibrium input contract (2026-12-18)

The Cantera adapter previously converted temperature/pressure using
`float()` and composition/mechanism using `str()`. That allowed numeric
strings and structured objects to be silently coerced, and imported the
optional native dependency before validating malformed requests. The adapter
now checks JSON number/string types, finite positive thermodynamic values,
non-empty bounded composition (maximum 1,000 characters), and the exact
built-in mechanism allowlist before importing Cantera. Two regression tests
cover numeric strings, booleans, structured values, infinity, blank and
oversized composition, and unknown mechanisms. These tests prove the input
contract even when Cantera is not installed; they do not validate Cantera's
actual equilibrium solver or the scientific suitability of a chosen mechanism.


## Geography polygon edge cases and Cantera solver-output validation (2026-12-18)

### Geography

Both spherical and GeographicLib/WGS84 polygon-area paths now reject any
revisited vertex, including a non-adjacent repeated vertex, in addition to
requiring at least three distinct vertices and rejecting zero-area rings.
New regression cases cover repeated-vertex and collinear input. Antimeridian
rings are tested across both models to ensure longitude wrapping selects the
short edge rather than a near-global edge. The implementation remains an area
calculator, not a full GIS topology validator: arbitrary self-intersections,
ring holes, polygon collections and raster topology are not certified.

### Chemistry / Cantera

The official Cantera Python tutorial documents the same execution contract
used by the adapter: construct a Solution, assign TPX (temperature, pressure
and composition), then call equilibrate("TP") to hold temperature and pressure
fixed. The adapter now validates the returned state before publishing it:
finite positive temperature/pressure, finite species fractions in [0, 1], and
a complete mole-fraction sum within 1e-6 of unity. Fake-module regression
tests verify the actual adapter call sequence, atm-to-Pa conversion,
major-species output mapping and malformed-result rejection. These tests do
not replace a native Cantera integration run against each allowed mechanism;
that remains a deployment-environment check.

Reference: Cantera, Python Tutorial — Chemical Equilibrium (TPX assignment
and equilibrate("TP") example). https://www.cantera.org/3.1/userguide/python-tutorial.html


### Numerical degeneracy threshold correction

The first CI run exposed a floating-point residue of approximately 0.018 m²
for an exactly collinear equatorial ring in the spherical formula. A zero-area
polygon must not pass merely because trigonometric roundoff exceeds a tiny
1e-6 m² cutoff. Both spherical and WGS84 paths now reject calculated areas at
or below 1.0 m². This is an explicit resolution boundary: sub-square-metre
regions are treated as degenerate by these teaching-oriented area tools.

A conditional native smoke test now exercises the allowed H2/O2 mechanism
through the actual Cantera package when installed; it checks the returned TP
state and normalized species fractions. It is explicitly skipped when Cantera
is absent, so fake-module tests remain the always-on adapter-contract coverage
and a skipped native test must not be reported as native solver verification.


## Cross-engine numeric boundary audit (2026-12-18)

A focused adversarial-input review found three additional numerical edge cases:

- **Electronics:** converting a very large Python integer to float could raise
  OverflowError outside the handler's caught exceptions. The Ohm's-law path
  now normalizes this into its documented invalid-input response.
- **Astronomy:** an extremely small but positive semi-major axis can underflow
  the cubic term and produce a zero computed period. The Kepler adapter now
  rejects non-finite or non-positive derived periods.
- **Engineering:** the thermal expansion result checked metres but not the
  separately converted millimetre field. The handler now verifies all three
  derived quantities are finite before returning success.

Statistics strict contracts were also tightened: hypothesis test and
alternative identifiers must be text; probability operation must be text;
Fisher exact-table counts must be nonnegative integer JSON values (no strings,
booleans or fractional values); binomial null probability and confidence
levels must be numeric JSON values rather than coerced strings/booleans.

New regression coverage exercises all these cases. The tests establish the
specific error-handling and output-finiteness contracts only; they do not
validate all numerical stability limits or replace specialist review.


## 1,000-case deterministic numerical regression expansion (2026-12-18)

### Test design

The existing 200-case regression suite was retained. An additional 1,000
individually discoverable `unittest` methods were added to the same test module,
with 50 distinct parameter scenarios for each of 20 actual capabilities.

| Subject / area | Capability | Cases |
|---|---|---:|
| Statistics | Descriptive statistics, frequency table, Pearson correlation | 150 |
| Physics | Linear kinematics, work-energy, ideal projectile motion | 150 |
| Electronics | Ohm's law | 50 |
| Astronomy | Kepler orbital-period scaling | 50 |
| Geography | Equatorial great-circle distance | 50 |
| Accounting & Finance | Financial ratios, straight-line depreciation | 100 |
| Business Management | Break-even analysis, discounted cash flow | 100 |
| Engineering | Axial member, simply supported beam, thermal expansion | 150 |
| Political Science | Voter turnout and ballot accounting | 50 |
| Psychology | Z-score standardization | 50 |
| Sociology & Anthropology | Gini coefficient, Shannon diversity | 100 |
| **Total** | **20 capabilities** | **1,000** |

### Oracle quality

The cases check independently recomputed equations, exact count identities,
statistical invariants, scale laws, dimensional outputs and numerical
conservation properties. Examples include positive/negative perfect Pearson
correlation, the Kepler (a^{3/2}) scaling law, equatorial arc distance,
period-by-period NPV discounting, beam deflection, unit-variance z-scores and
independent Gini/Shannon formulae. Each generated scenario becomes a separate
test method, so failures identify the exact capability and parameter case.

These are deterministic software regression checks, not 1,000 independent
real-world experiments, not full subject-curriculum coverage, and not evidence
of measured student learning gains. Several physical models explicitly retain
their idealized assumptions (e.g. no projectile air resistance and linear
elastic beam/member behaviour). The existing 200-case suite remains intact.


## Second 1,000-case cross-discipline regression batch (2026-12-18)

The suite now adds 50 independently discoverable scenarios for each of 20 more registered capabilities (1,000 tests total):

| Discipline | Capability coverage | Cases |
|---|---|---:|
| Accounting & Finance | Cash conversion cycle | 50 |
| Arts & Design | WCAG contrast, HSL harmony, palette audit | 150 |
| Business Management | Unit economics, inventory turnover | 100 |
| Health & Sports Science | Session-RPE load, weekly load summary | 100 |
| History | Chronology audit, date intervals | 100 |
| Law | Citation completeness, IRAC structure | 100 |
| Philosophy & Ethics | Argument structure, truth tables, formal argument validity | 150 |
| Political Science | D'Hondt, Hamilton largest remainder | 100 |
| Psychology | Likert scoring, Cronbach alpha | 100 |
| Sociology & Anthropology | Categorical cross-tabulation | 50 |
| **Total** | **20 capabilities** | **1,000** |

### Numerical weaknesses found and fixed

- Z-score standardization previously squared raw deviations directly. Large but finite values such as `[1e308, -1e308]` could overflow the variance to infinity and misleadingly return zero-valued standardized scores. The calculation now scales inputs before mean/variance calculation, checks the rescaled outputs and preserves scale-invariant z-scores.
- Cronbach alpha previously calculated raw sums and squared deviations directly. The calculation now normalizes the response matrix before calculating variances and alpha, then verifies that the variance fields required by the public output contract remain finite in original units. It fails closed rather than returning non-finite results when those fields cannot be represented.

Focused regression tests cover extreme finite z-scores, positive-scale invariance and large-scale Cronbach alpha. The 1,000 generated scenarios test independent equations, truth tables, conservation identities, sorting stability and scale invariance. They are software regression tests, not a substitute for expert curriculum review, domain validation or measured student learning outcomes.


## Biology IUPAC nucleotide alphabet correction (2026-12-18)

The previous DNA sequence adapter rejected valid IUPAC ambiguity symbols other than N. It now accepts the full standard DNA alphabet A/C/G/T plus R/Y/S/W/K/M/B/D/H/V/N. Complement and reverse-complement preserve ambiguity semantics, including in the dependency-free fallback. GC percentage uses only canonical A/C/G/T observations as its denominator; all IUPAC ambiguity symbols are counted as ambiguous and excluded from that denominator. Regression cases cover the full-alphabet complement involution, mixed known/ambiguous GC calculation and all-ambiguous undefined GC. This does not add sequence alignment, variant calling, protein translation or clinical genomics.


## 10,000-case regression expansion (2026-12-18)

The 40 generated scenario groups in `tests/test_engine_regression_200.py` now exercise 300 cases each instead of 50: 20 capabilities in the first batch and 20 in the second. This creates 12,000 independently discoverable generated methods across the 40 selected capabilities, including the prior 2,000 cases plus exactly 10,000 new cases. Scenario generators extend numeric ranges and vary direction/sign, parameter values, calendar dates, colour inputs, seat counts, training loads, categorical counts and statistical scaling while retaining independent arithmetic or metamorphic assertions. Legal citation years are cycled within the implementation's supported year range. This is broader regression depth for selected capabilities; it is not 12,000 unique algorithms, full coverage of all registered engines, specialist validation, or evidence of student learning outcomes.


## Accounting negative gross-margin correction (2026-12-18)

The shared financial-ratio calculator no longer rejects cost of goods sold greater than revenue. This is a valid business outcome and yields a negative gross margin; treating it as malformed input concealed a meaningful loss signal. A focused regression case verifies gross margin of -30%, operating margin of -40% and net margin of -50% for a loss-making example. This is a domain-contract correction, not a broader accounting or investment-advice capability.


The Biology sequence suite explicitly simulates a missing Biopython installation and checks the standard-library fallback against the same full-IUPAC expected results. Both dependency-present and dependency-absent paths therefore have direct regression coverage.


A deeper adapter check showed that Biopython's `gc_fraction(..., ambiguous="remove")` still treats the IUPAC S symbol as GC rather than excluding every ambiguity symbol from the denominator. To keep the public contract unambiguous and backend-independent, GC percentage is now calculated directly as (G+C)/(A+C+G+T) from the validated canonical base counts. Biopython remains responsible for sequence complement, reverse-complement and transcription; the fallback returns the same GC calculation. The mixed-IUPAC test explicitly distinguishes this from the library helper's behaviour.


## Break-even derived-output overflow correction (2026-12-18)

The break-even calculator validated finite inputs but did not validate the final whole-unit revenue field. A finite fixed cost of 1e308, price of 1e308 and variable cost of 5e307 produces a finite two-unit threshold but an infinite revenue product. The implementation now validates every exposed derived numeric field before success and fails closed with `derived_result_not_finite`. A targeted regression test captures the case; the broader business model assumptions remain unchanged.


## First 12,620-test CI run: failure triage (2026-12-18)

The first run reported 491 failures. The failure distribution was traced to: a new expected-failure test using the success-only helper; a legacy Biology assertion expecting the old restricted base-count dictionary; a 7-decimal Astronomy unit round-trip assertion that was tighter than floating-point representation warranted; and Accounting cash-cycle / Business inventory fixtures whose expanded periods exceeded the actual 366-day input ceiling. No production range was widened. The tests now use the expected-failure helper, assert canonical Biology counts and total conservation, use a six-decimal Astronomy round-trip tolerance, and generate period days in the supported 300–366 range. Re-run CI before considering the expansion verified.


## Verified 10,000-case expansion CI (2026-12-18)

GitHub Actions workflow run **#1507** completed successfully for the expanded branch:
- **12,620 Python tests passed**, with **1 optional native Cantera test skipped**.
- FastAPI entrypoint import and required-route checks passed.
- Browser lesson voice tests passed.
- Next.js production build compiled successfully.
- The separate live topic/teaching benchmark was skipped; it is not part of this offline deterministic run.

The initial expanded run #1506 reported 491 failures. They were traced to test-fixture/expectation issues: an expected-failure test using a success helper, a legacy Biology assertion that assumed only five base-count keys, an overly tight Astronomy conversion tolerance, and generated Accounting/Business periods above the engine's 366-day maximum. Those test issues were corrected without loosening production limits, and run #1507 passed.

The 12,620 total includes 12,000 generated regression methods across 40 selected capabilities (300 scenarios each), plus the rest of the existing suite. This validates the tested software contracts only; it is not full coverage of all 25 subjects, a specialist review, live native Cantera validation, or measured student learning gain.

Vercel's separate preview status is still limited by the account's daily deployment quota. That deployment limitation does not change the successful GitHub Actions unit/build result.


## Statistics scale-stability correction (2026-12-18)

The Statistics engine's Pearson calculation used raw squared deviations and `sqrt(sum(dx²) * sum(dy²))`. This could report an incorrect zero correlation or an undefined constant-variable error when finite data were merely very large or small. The implementation now scales each centered variable independently before sums of squares and cross-products. Descriptive statistics also scales deviations before squaring, avoiding intermediate overflow when the final variance is representable. If a genuinely nonzero variance underflows to zero in float64, the engine now returns the explicit error `variance_below_finite_numeric_precision` rather than silently misreporting zero. Regression tests cover inverse correlation at scales 1e150 and 1e-150, variance around 1e308 input scale with representable output, and explicit underflow handling.


## Chemistry empty-group parsing correction (2026-12-18)

The molecular-formula parser previously accepted empty nested groups, e.g. `H2()`, `H2[]` and `Ca(OH)2[]`, silently treating them as no-op syntax. The parser now rejects an empty group with `empty_formula_group`; regression tests verify malformed empty groups fail through the public reaction-balancing capability. The supported grammar remains nested parentheses/brackets and integer subscripts; hydrate dots, formal charge and isotope notation are not claimed as supported.


## Engine quality improvement backlog and acceptance criteria (2026-12-18)

This is the ordered engineering backlog for making subject engines more capable. It is deliberately capability-first: no chapter/topic-specific engines, hardcoded lesson banks, demo facts or placeholder handlers.

1. **Subject-domain depth** — inventory each engine's real capability manifest; identify the highest-value gaps within the whole discipline; implement bounded, reusable capabilities rather than topic engines. Acceptance: every advertised capability has a real implementation, explicit inputs, limitations and direct tests.
2. **Scientific and mathematical correctness** — verify formulas, assumptions, units, significant limits, conservation laws and edge conditions against independent references. Acceptance: independent-oracle and metamorphic tests, including boundary and adversarial inputs.
3. **Numerical stability** — test extreme magnitudes, cancellation, underflow, overflow, precision loss and finite JSON output. Acceptance: scale/translation invariants where mathematically appropriate; fail closed when the requested result cannot be represented.
4. **Reasoning depth** — support decomposition, evidence-backed explanation, alternative methods, proofs/derivations, uncertainty and counterexamples. Acceptance: evaluation rubrics test validity and completeness, not verbosity or output shape alone.
5. **Real scientific-library adapters** — wire libraries into production capability paths, lazy-load optional dependencies, report the actual tool used and keep a documented fallback contract. Acceptance: adapter tests exercise both installed and unavailable paths; optional dependencies are tested in a deployment-like environment.
6. **Teaching effectiveness** — explain prerequisites, intuition, worked steps, checks, common misconceptions, transfer and retrieval practice. Acceptance: subject experts score correctness and pedagogy independently; learner outcomes require a separate consented study.
7. **Misconception diagnosis** — infer the likely conceptual error from a student's work and produce targeted corrective feedback. Acceptance: curated misconception cases include the error, evidence, correction and follow-up check; avoid unsupported diagnosis from insufficient evidence.
8. **Problem-solving diversity** — offer valid alternative methods and compare when each is useful. Acceptance: independently verify equivalence of results and explain method assumptions/trade-offs.
9. **Visual and simulation capability** — generate validated graphs, diagrams, symbolic steps and simulations from the same underlying result. Acceptance: numerical output and visual representation agree; browser rendering and mobile interaction are tested.
10. **Assessment and adaptation** — assess reasoning, adapt difficulty using observed performance, and provide actionable feedback. Acceptance: tests cover partial credit, ambiguity, answer-equivalence and calibrated difficulty; avoid treating a single score as mastery.
11. **Interdisciplinary transfer and applications** — connect disciplines when the relationship is substantive and useful. Acceptance: cross-discipline calculations preserve each domain's units, assumptions and provenance.
12. **Output contracts and reliability** — standardize validation, error categories, provenance, limitations, serialization and graceful dependency failure. Acceptance: malformed inputs never become success; no NaN/Infinity leaks into JSON.
13. **Voice, writing and board synchronization** — ensure narration and visual steps describe the same lesson state, including pause/resume and interruption. Acceptance: browser tests verify step identity, timing, pause/resume and mobile behavior.
14. **Performance and scale** — profile real bottlenecks, bound expensive inputs, cache immutable resources, and test concurrency without weakening correctness. Acceptance: measured latency/memory budgets and load tests, not unsupported concurrency claims.
15. **Maintainability and architecture** — remove only proven duplication, keep subject-local domain logic clear, and document shared capability contracts. Acceptance: compatibility tests protect public engine IDs and output schemas; every refactor has before/after test evidence.
16. **Benchmark quality and governance** — combine deterministic tests, adversarial suites, independent subject-expert review and learner studies. Acceptance: publish per-capability coverage, reviewer agreement, critical-error rate and study limitations separately; do not equate test count with expertise or learning gain.

### Current work from this backlog

- Statistics: normalized Pearson correlation inputs before squares/products; stabilized descriptive variance and explicit variance-underflow failure.
- Chemistry: rejects empty nested formula groups rather than silently ignoring malformed syntax.
- Biology: full IUPAC ambiguity alphabet, canonical-only GC denominator and Biopython/fallback parity.
- Accounting/Business: valid negative gross margins retained; break-even derived overflow rejected.
- Test validation: CI run #1507 verified 12,620 tests before the latest Statistics/Chemistry changes. A later run found only three test errors caused by a missing `math` import in the new Statistics test module; that import has been added. The latest Statistics/Chemistry changes must be revalidated by a fresh CI run before being marked complete.


## Statistics/Chemistry engine-quality batch CI (2026-12-18)

GitHub Actions run **#1514** passed for this batch:
- **12,624 Python tests passed**, with one optional native Cantera test skipped.
- FastAPI entrypoint and required API-route checks passed.
- Browser lesson voice tests passed.
- Next.js production build passed.
- The separate live topic benchmark was skipped.

The passing run includes the Statistics scale-stability changes (Pearson correlation normalization and descriptive-variance overflow/underflow handling), Chemistry empty-formula-group rejection, and their new regression tests. The preceding run #1511 had three test errors from a missing `math` import in the new Statistics test file; that test-only import was corrected before run #1514. No production validation was weakened to make the suite pass.

This is regression validation of the current implemented contracts, not proof that every subject engine is complete or that student learning gains have been measured.


## Cross-discipline numerical audit: training load, Gini and inventory (2026-12-18)

Three calculations had avoidable intermediate overflow:
1. `weekly_training_load_summary` squared raw deviations; the variance path now normalizes the seven values before squaring and uses compensated summation for total load. The reported total, deviation, monotony and strain remain checked for finite representation.
2. `gini_coefficient` formed raw totals and weighted sums; it now scales all sorted nonnegative values by the maximum before computing the scale-invariant coefficient, avoiding overflow when the unscaled population sum is outside float64.
3. `inventory_turnover` added opening and closing balances before dividing by two; it now halves each operand first, preserving a representable average for large finite balances.

New tests verify large finite weekly loads, Gini scale invariance at 1e308, and inventory averaging at 1e308. These are targeted numerical fixes, not a claim that all financial or training metrics have been independently domain-reviewed.


## Shared engine registry contract hardening (2026-12-18)

A shared reliability weakness was found in `EngineRegistry`: `bool(result["ok"])` treated non-empty strings and nonzero integers as success, so a handler returning `{"ok":"false"}` could be reported as executed. The registry now accepts only literal booleans for the `ok` field. Registration also validates text name/version/description, tuple-shaped normalized subject/input/output metadata, and duplicate-free declarations. Added tests for malformed metadata, string/integer/null status values and explicit false results. This hardens the common execution boundary used by registered capabilities; verify compatibility in CI before considering it complete.


## Further weakness-finding and engine development batch (2026-12-18)

### Root-cause defects found and corrected

1. **Weekly training-load statistics:** squaring raw deviations could overflow for large but finite daily loads even when the standard deviation was representable. The engine now scales the seven observations before variance calculation and uses `math.fsum` for total load.
2. **Gini coefficient:** raw population and weighted sums could overflow for valid finite values. Since Gini is scale invariant, inputs are now normalized by the maximum before summation.
3. **Inventory turnover:** adding two large finite inventory balances before dividing by two could overflow even when the mean was representable. The average now halves operands before addition.
4. **Engine handler status coercion:** the registry previously converted arbitrary truthy values into success, so `{"ok":"false"}` could be treated as successful execution. Handler results now require a literal boolean `ok`.
5. **Capability metadata integrity:** registration now rejects malformed name/version/description types, non-tuple or unnormalized declarations and duplicate field declarations.
6. **Capability/subject identifier coercion:** registry lookup and execution no longer stringify arbitrary capability names or accept malformed subject identifiers.

### Regression coverage added

- Three cross-discipline tests cover extreme weekly load, Gini scale invariance at 1e308, and inventory averaging at 1e308.
- Five registry tests cover malformed metadata, strict boolean result contracts, false handler outcomes, non-text capability names and invalid subject identifiers.

### Scope and verification

These are six identified root-cause defect classes, not a claim that 1,000 production defects have already been found or fixed. The larger audit target is 25 subject engines × 40 quality dimensions = 1,000 review cells (domain correctness, input contracts, numeric boundaries, units, library behavior, pedagogy, reasoning, output schemas, visualization, performance, etc.). Each cell must be evidenced by source inspection, a reproducible probe/test, a correction where a real defect exists, and CI status. A checklist item is not counted as a defect merely because it was inspected.

The latest prior verified CI run #1514 predates this batch. No GitHub Actions run has yet been returned for the current head, so these latest changes are pending CI verification. Do not report them as passed until a fresh run completes.


## Cross-domain numerical audit follow-up (2026-12-18)

A new Astronomy edge-case probe exposed an intermediate-overflow defect in
Kepler's third-law implementation: cubing a finite semi-major axis could
overflow even when the final orbital period was still representable. The
calculation now evaluates the physical expression in logarithmic space and
checks all reported units for finite, positive values. Regression tests cover
a very large but representable orbital period and the inverse-square-root
central-mass scaling law. This is one confirmed defect class fixed, not a
claim that the complete 1,000-review audit is finished.


## Knowledge review-state integrity follow-up (2026-12-18)

A review-path audit found two integrity defects in the persistent SQLite
knowledge store. First, Python truthiness allowed values such as the string
`"false"` to be interpreted as an approval decision. Second, a repeated review
could update the document-level status even when no chunks remained pending,
leaving document and chunk review states inconsistent. The review method now
requires a literal boolean decision and bounded text provenance, and it refuses
to mutate a document when no pending chunks remain. Regression tests cover
malformed decisions, successful approval, repeated contradictory decisions,
and retrieval remaining consistent with the original chunk review state.


## Spherical geodesy edge-case follow-up (2026-12-18)

An antipodal-coordinate probe found that the spherical great-circle calculator
reported a numeric initial bearing for exact antipodes. No unique initial
great-circle direction exists between antipodal points, so the result now
returns a null bearing at the antipodal singularity while retaining a bearing
for nearby, non-antipodal points. Regression tests verify both cases and the
half-circumference distance. The distance remains a spherical-Earth
approximation, not a WGS84 ellipsoidal result.


The antipodal follow-up also exposed the conditioning limit of the haversine
intermediate near 180 degrees: for a near-antipodal pair it could round to
exactly one and incorrectly classify the bearing as undefined. The spherical
central angle now uses the vector cross-product norm and dot product with
`atan2`, retaining angular resolution near antipodes while preserving the
undefined-bearing rule at the exact singularity. The near-antipodal regression
case now exercises this stable formulation.


## Re-validation result (2026-12-18, workflow run 1529)

After the Astronomy, persistent knowledge review, and Geography edge-case fixes,
GitHub Actions run 1529 completed successfully: 12,640 Python tests passed with
one optional Cantera test skipped, and the Next.js production build passed.
The live AI topic benchmark remains skipped because it requires its separately
configured provider secret. CI success validates the tested code paths; it does
not establish production deployment or full subject-matter correctness.

## Biology sequence input hardening (2026-12-18)

A second-pass input-boundary audit found that Unicode case conversion could expand or normalize non-ASCII characters into symbols accepted by the DNA ambiguity alphabet (for example, long-s to `S`). Sequence normalization now rejects non-ASCII input before uppercasing and applies a raw-input size bound before whitespace removal, preventing normalization from silently changing supplied biological data or processing arbitrarily large whitespace payloads. Two regression tests cover Unicode lookalikes and oversized raw whitespace. This is a targeted input-integrity correction; it does not validate biological provenance or sequence annotation.

## Economics input and numerical-stability hardening (2026-12-18)

A review of linear demand/supply and midpoint price-elasticity calculations found three defects: numeric strings were silently coerced into economic measurements; adding two finite large supply slopes could overflow and incorrectly produce a zero equilibrium price; and midpoint averages could overflow before division. The engine now requires actual numeric (non-boolean) inputs, rejects non-finite equilibrium intermediates, computes midpoint averages with half-sums, and catches integer-to-float overflow as a structured validation failure. Five independent regression tests cover these cases. Extreme cases whose required intermediate is not representable are rejected rather than returning misleading output.

## ICT input-boundary correction (2026-12-18)

Source review found that base conversion stringified arbitrary numeral payloads and Boolean truth-table generation stringified arbitrary operator payloads. This could convert malformed objects or booleans into apparently valid input instead of rejecting the request. The conversion capability now requires a text numeral, accepts only string/integer base identifiers (excluding booleans), bounds base identifier length, and retains the supported-base allowlist. The truth-table capability now requires a text operator. No tests were added for this change, per the user's instruction; validation is pending the existing CI workflow.

## Chemistry formula character-set hardening (2026-12-18)

The formula parser used Unicode-aware character predicates for element capitalization and numeric subscripts. That allowed non-ASCII lookalike characters and digit classes to reach a grammar intended for conventional ASCII element symbols. Formula input is now rejected unless it is ASCII before parsing, keeping formula grammar deterministic across Python/platform locales and avoiding downstream parser disagreement. No tests were added for this change, per the user's instruction; CI validation is pending.

## Statistics t-test effect-size stability (2026-12-18)

A source review found that the one-sample t-test recomputed sample standard deviation by directly squaring raw deviations, despite the descriptive-statistics path already using scaled variance. This could overflow for large finite samples and incorrectly fail the effect-size calculation. The t-test now normalizes deviations before squaring and computes Cohen's d using scaled mean terms to avoid an unnecessary subtraction overflow. Non-finite derived results remain rejected. No tests were added for this change, per the user's instruction; CI validation is pending.

## Shared subject-knowledge ingestion resource bounds (2026-12-18)

A cross-engine resource audit found that the 1,000-record per-call limit and 200,000-character per-passage limit did not bound cumulative memory: repeated calls could grow the in-memory store without a total passage or text budget, and a single PDF ingestion could stage a large extracted-page batch before storage. Added a 5,000,000-character per-batch limit, a 10,000-passage per-engine cap, and a 50,000,000-character per-engine stored-text cap, enforced while holding the knowledge lock. PDF page extraction is also bounded before staging. This is a process-local memory bound, not persistent storage, tenant isolation, or a substitute for deployment-level quotas. No tests were added, per user instruction; existing CI is required to validate the change.

## Reviewer-policy revocation race correction (2026-12-18)

A concurrency/security review found that `review_passage` snapshots the reviewer authorizer, invokes it outside the knowledge lock, and then commits the approval without checking whether the policy was replaced or revoked during the callback. The method now rechecks authorizer identity under the lock before changing passage review state. A decision made under a stale authorization policy is rejected. No tests were added, per user instruction; CI validation is pending.

## Persistent RAG input-contract hardening (2026-12-18)

The persistent RAG boundary accepted non-text values by coercing them to strings in chunking, subject selection and document titles. Its retrieval API also accepted non-integer limits until a later SQL parameter clamp failed, and did not constrain subject filter identifiers to the same normalized grammar used by ingestion. The boundary now rejects non-text chunk input, non-integer/bool chunk sizes and overlaps, non-text subject/title inputs, empty titles, non-integer/bool retrieval limits, and malformed/oversized subject identifiers before database work. Query errors are returned as structured invalid-input statuses. No tests were added, per user instruction; CI validation is pending.

## Incremental persistent-document extraction limits (2026-12-18)

A second RAG ingestion review found that the 25M-character extracted-text cap was checked only after collecting all PDF pages or DOCX paragraphs, so the cap did not prevent temporary staging of an oversized extracted document. Extraction now accounts for text as each page/paragraph is added and aborts as soon as the configured page/section or cumulative text ceiling is crossed. RAG pending-chunk previews now validate document IDs and integer limits, and retrieval clamps valid integer limits to 1–30 before querying. This reduces avoidable memory/SQL exposure; it does not provide CPU timeouts or sandbox parsing of hostile PDFs/DOCX files. No tests were added, per user instruction.

## Universal local-knowledge search bounds (2026-12-18)

The local Markdown/text search walked every eligible file under the knowledge root, converted all matching chunks into an unbounded result list, and only applied its result limit after sorting. It also materialized a sorted recursive path list before scanning. Search now validates query/subject/limit types, caps query length at 4,096 characters, clamps returned results to 20, examines at most 2,000 directory entries, reads at most 500 files and 25MB in total (with the existing 2MB per-file cap), and retains only the best requested results using a bounded heap. The response exposes scan counters and whether the scan was truncated so callers can distinguish partial search from exhaustive search. No tests were added, per user instruction.

## PDF/OCR and local-note retrieval boundary hardening (2026-12-18)

The PDF ingestion adapter previously coerced `max_pages` and arbitrary OCR callback output to strings; non-callable OCR configuration and malformed path/title/subject inputs could fail late in processing. It now validates callback/configuration types, requires a bounded non-empty source title and normalized subject identifier, validates OCR output as text, and records invalid OCR output as a page-level failure rather than accepting a stringified object. The local `KnowledgeRetriever` previously read and sorted every subject note without file-count, per-file, total-byte or query-size bounds and coerced arbitrary query objects. It now validates text inputs, rejects symlink subject folders/files, caps query length at 4,096 characters, scans at most 200 files and 20MB total with a 2MB per-file ceiling, and reports when a no-match result is partial. No tests were added, per user instruction.

## RAG review queue and evidence-comparison bounds (2026-12-18)

The persistent RAG review queue returned every pending document with no result ceiling, and the evidence conflict comparator accepted arbitrary list sizes/record types while doing pairwise comparisons. Pending-document listings now validate and clamp limits to 1–200 (default 50). Evidence comparison now rejects malformed collections/records/content, caps the input at 30 passages and precomputes token/number/negation sets once before pairwise comparison. This bounds worst-case work and avoids repeated tokenization. No tests were added, per user instruction.

## Voice concurrency timeout correction (2026-12-18)

A concurrency review of `VoiceEngine` found that the provider-generation worker had a timeout, but callers waiting to acquire the same narration's per-key lock used an unbounded blocking acquire. If a provider worker became stuck after the first caller timed out, later requests for that narration could wait indefinitely and bypass the advertised timeout. Per-key lock acquisition now uses the configured timeout, decrements its waiter reference safely on timeout, and returns a distinct `voice_generation_busy_timeout` result. Constructor timeout configuration now requires an integer and is capped at 300 seconds. No tests were added, per user instruction. This bounds caller wait time; Python cannot forcibly terminate a stuck provider worker thread.

## RAG reasoner response-contract hardening (2026-12-18)

The shared RAG reasoner previously trusted the store response shape and indexed nested citation fields directly. A custom, stale, partially migrated or faulty store adapter could therefore raise during lesson generation or create malformed citation/context records. The reasoner now requires a dictionary response, a list of no more than 30 matches, typed chunk content and identifiers, complete source provenance fields, and an attributable reviewer field before it builds citations or context. Invalid store output fails closed with `invalid_store_response`, `invalid_store_matches`, or `invalid_store_match`; context assembly is bounded to 12,000 characters incrementally. No tests were added, per user instruction.

## LessonPlayer explanation/narration synchronization (2026-12-18)

Review of the browser lesson player found that opening a text-only “আরও সহজ করে” explanation did not stop the previous step's narration. When the extra explanation had no audio of its own, the earlier audio could continue under newly displayed text, breaking voice/board synchronization. `showMore` now pauses the previous narration first and clears/loads the media element when the additional explanation is text-only; when it has its own audio, that audio is explicitly loaded and played. No tests were added, per user instruction.


## Natural narration quality update (2026-12-18)

- Backend Bengali default changed from the India-locale `bn-IN-TanishaaNeural` to Bangladesh-locale `bn-BD-NabanitaNeural`. `MINDLOOM_BN_VOICE` may select the supported Bangladesh male voice `bn-BD-PradeepNeural` or the explicitly allowed India variants; `MINDLOOM_EN_VOICE` supports the documented English allowlist. Unsupported configured voice names fail at startup rather than silently selecting another accent.
- Removed the forced `+3Hz` pitch, which can make speech sound unnaturally bright; backend generation now uses neutral rate, pitch and volume.
- Browser speech previously forced `rate = 0.88` and selected the first voice with a matching two-letter language prefix. It now uses native rate/pitch/volume, prefers an exact locale match (`bn-BD` / `en-US`), and falls back to the language family only if necessary.
- Browser and backend text normalization preserve paragraph breaks and sentence punctuation for more natural pauses. The lesson-generation prompt now explicitly requests warm, conversational teacher speech rather than written-prose phrasing.
- Updated only the two existing default-voice assertions; no new test cases were added.
- Voice choice and prosody are materially improved, but perceived naturalness still depends on the playback device/browser voice inventory and provider audio. Human listening review on target Android, desktop and mobile browsers remains necessary before claiming production voice quality.


## RAG context compatibility follow-up (2026-12-18)

CI exposed a backward-compatibility regression in the bounded reasoner context formatter: it changed the established `[SOURCE 1]` marker to `[SOURCE: ...]`. Restored stable sequential source numbering while retaining validated provenance fields and the 12,000-character context ceiling. No test cases were added.


## Follow-up reliability review batch (2026-12-18)

Reviewed chemistry thermodynamic input conversion, shared subject-knowledge retrieval boundaries, and voice concurrency/text handling. Fixed three concrete defects:

1. **Cantera oversized numeric inputs:** integer-to-float conversion for temperature/pressure occurred outside the validation guard. Extremely large JSON integers could raise `OverflowError` instead of returning the documented invalid-state response. Conversion now catches type/value/overflow errors before any optional Cantera import.
2. **Concurrent voice status race:** `VoiceEngine.last_error` was shared mutable instance state. Parallel requests could overwrite another request's error/result status. It is now thread-local while preserving the existing property interface used by callers.
3. **Voice text expansion/resource boundary:** the input length check happened after whitespace normalization, and pronunciation/symbol expansion could produce text longer than the declared provider limit. Raw input is now rejected before normalization, and the normalized/expanded text is checked again against the same maximum.
4. **Malformed shared RAG adapter response:** subject-knowledge search projected persistent-store matches with unchecked dictionary indexing. It now validates the outer response, matches list, IDs, content type/size, source and review objects, and ignores malformed rows without crashing the in-memory evidence search.

No new tests were added. Existing test files were inspected for compatibility; current CI results apply to the prior SHA only until new workflow runs complete. These are four concrete defects fixed, not a claim that 1,000 review cells or all engine weaknesses are complete.


## Numerical edge-case follow-up (2026-12-18)

A further statistics review found that Python's standard-library `statistics.median` overflows when averaging two same-sign finite values near the float limit (for example, `[1e308, 1e308]`), incorrectly producing infinity and causing an otherwise valid descriptive summary to fail. Replaced this path with a sorted midpoint calculation that uses a difference-based midpoint for same-sign values and half-sums for opposite-sign values. The rest of the descriptive-statistics contract and quartile convention remain unchanged. The now-unused standard-library median import was removed. No test cases were added; CI is pending for this source revision.


## Lesson delivery safety follow-up (2026-12-18)

Two further defects were corrected:

- **Audio payload memory bound:** lesson narration previously used `Path.read_bytes()` on the generated MP3 with no file-size ceiling, then base64-encoded the entire file. It now reads at most 8 MiB + 1 byte and rejects empty/oversized provider output before encoding. This bounds each audio attachment, not the total size of a multi-step lesson response.
- **DOM injection in chemistry balancing table:** the lesson player assembled table HTML by concatenating element labels from lesson data into `innerHTML`. It now builds table rows/cells with DOM APIs and assigns all dynamic labels/values through `textContent`. Remaining `innerHTML` assignments in this area only clear an element to an empty string.

No new tests were added. CI is pending for these revisions.


## Language-aware narration correction (2026-12-18)

Found a cross-language voice defect: backend symbol expansion always substituted Bengali words, even when the selected voice was English. Thus English narration containing equations could switch into Bengali for operators (for example, `x = 2`), damaging pronunciation and language consistency. `prepare_text` now accepts the selected language and uses separate Bengali/English operator vocabularies; Bengali pronunciation substitutions are applied only to Bengali narration. `generate_voice` normalizes the requested language before preparing text. Existing default-Bengali preparation behavior is preserved. No new test cases were added.

## LessonPlayer audio resource lifecycle audit (2026-12-18)

A source-level review found that each narration step without a precomputed duration decoded its base64 MP3 a second time through a newly allocated Web Audio AudioContext. The decoded buffer was used only to copy the duration into step metadata, while the HTML audio element already exposes duration and emits loadedmetadata, which schedules the existing synchronized renderer. Decode failures also bypassed AudioContext.close(), potentially retaining contexts across lesson steps. Removed the duplicate decode, base64-to-byte copy and per-step context allocation; the renderer continues to use the media element's duration fallback and metadata events. This reduces avoidable memory/decoder work. It does not replace real browser/device playback QA.

## Voice audio cache size boundary (2026-12-18)

VoiceEngine previously cached any non-empty provider output even though the lesson-delivery pipeline rejects files above 8 MiB. This mismatch could retain audio that could never be delivered. VoiceEngine now enforces the same 8 MiB per-file ceiling for cached and newly generated narration, rejects oversized output before atomic cache promotion, removes empty/oversized stale cache entries, and refuses symlink cache entries. This does not impose a total cache quota or eviction policy. No new test cases were added; the source change is awaiting CI.

### Physics work/energy numerical stability (2026-12-18)

- Work and kinetic-energy products now combine floating-point mantissas/exponents before materializing the final product. This avoids avoidable intermediate overflow when the final result remains representable (for example, large force/displacement with a near-perpendicular force angle).
- Final outputs still pass finite-result validation; genuinely unrepresentable results remain rejected.
- No new test cases were added for this change; validation is delegated to the existing CI workflow.

### Economics equilibrium boundary policy (2026-12-18)

- Re-reviewed linear demand/supply equilibrium arithmetic against the existing regression contract. The established behavior intentionally rejects a non-finite intermediate numerator or denominator rather than returning a potentially misleading finite-looking equilibrium.
- An experimental scaled-ratio implementation was not retained because it changed that established rejection contract. No new tests were added.
- Production readiness remains gated on the full current CI run and live deployment verification.

### Physics projectile numerical stability (2026-12-18)

- Reworked ideal projectile flight time to use the gravity-divided quadratic form and `math.hypot`, avoiding the avoidable `v_y^2` and `2gh` discriminant overflow.
- Horizontal range and maximum-height gain now use the existing exponent-aware product helper, avoiding intermediate product overflow where the final result remains representable.
- Constant-acceleration displacement now evaluates the acceleration term with exponent-aware multiplication and combines the two finite terms with `math.fsum`, avoiding the left-to-right `0.5*a*t*t` intermediate overflow.
- The existing finite-result checks remain the boundary: genuinely non-finite derived times, ranges, or heights are rejected. No tests were added.

## Statistics quantile interpolation stability (2026-12-18)

Review of the quantile interpolation helper found that linear interpolation used a weighted sum for every endpoint pair. Near the finite float boundary, same-sign weighted terms can round outward and overflow even though the mathematical convex combination is bounded by the endpoints. Same-sign values now interpolate relative to one endpoint; opposite-sign values keep the weighted sum because the endpoint difference can overflow. The existing finite-result boundary remains in place. No tests were added; CI is the regression gate.

## Geography distance method metadata (2026-12-18)

The great-circle calculation uses the 3D unit-vector cross-product norm and dot product followed by `atan2` to preserve angular resolution near coincident and antipodal points. Its response metadata incorrectly called this the haversine model. Corrected both the returned model description and capability description to state the implemented vector-angle method. Numeric outputs and public field names are unchanged. No tests were added.

## Astronomy Kepler approximation disclosure (2026-12-18)

The period helper accepts semi-major axis and central mass only and therefore evaluates the central-mass-dominant form of Kepler's third law. The previous response label called this a generic two-body calculation without stating the negligible-orbiting-mass assumption. Updated the model metadata to disclose the assumption and retain the bound-orbit requirement. No calculation or public input field changed; no tests were added.

## Chemistry formula expansion resource bound (2026-12-18)

Review found that each subscript was individually limited, but nested groups could multiply those values repeatedly. A short formula could therefore expand into very large arbitrary-precision atom counts before the stoichiometric matrix reached SymPy. Added a shared accumulation guard limiting the total expanded atom count across all elements to 1,000,000; it applies both to direct element counts and nested group expansion. No public result schema changed and no tests were added.

## Statistics chi-square aggregation overflow (2026-12-18)

Review of hypothesis-test aggregation found that individually finite observed/expected values could overflow ordinary `sum()` when computing goodness-of-fit totals. This could invalidate the total-equality tolerance check. Replaced those aggregations with `math.fsum`, explicitly reject non-finite totals before invoking SciPy, and apply the same finite-total guard to contingency-table sample-size metadata. No public result shape changed and no tests were added.

## Symbolic mathematics intermediate-degree guard (2026-12-18)

The symbolic solver previously checked the final expanded polynomial degree only after recursively constructing the SymPy expression. Nested powers such as repeated fourth powers could therefore create an unnecessarily high-degree intermediate despite the public degree-four limit. The restricted AST evaluator now checks the degree before variable-bearing multiplication and exponentiation, and after addition/subtraction. This bounds intermediate polynomial growth to the supported degree. No parser syntax or response schema changed; no tests were added.


## Physics kinematics exact-sum stability (2026-12-18)

A numerical review found that the constant-acceleration solver formed `a*t` and the displacement terms as floating-point intermediates before combining them. An intermediate product can exceed the float range even when cancellation in the complete expression leaves a representable final result. The solver now evaluates the complete expressions `v = u + at` and `s = ut + at²/2` as exact rational combinations of the supplied binary-float inputs, converting to float only once at the end. Inputs, output units, formulas and response fields are unchanged; a genuinely out-of-range final result still fails through the existing bounded error path. No new tests were added in this change.


## Statistics overflow-safe means (2026-12-18)

A source review found that descriptive statistics, Pearson correlation and one-sample effect-size reporting used the standard raw-sum mean. Large same-sign finite observations can overflow during summation even though their mathematical mean is within the finite input range. These paths now use a scale-normalized mean: divide observations by their maximum absolute magnitude, sum the bounded values with `fsum`, average, then restore the scale. Public response fields and statistical definitions are unchanged. No new tests were added in this change.


## Complex-topic teachability upgrade (2026-12-18)

The lesson-generation prompt now requires a prerequisite/dependency ladder for difficult concepts, one genuinely new difficult idea per step, plain-language definitions alongside correct technical vocabulary, and analogies with explicit limits. It asks the model to connect real-world, verbal, visual/table, symbolic and worked-example representations where the subject supports them; show intermediate reasoning and units; contrast misconceptions; check understanding at natural boundaries; and fade scaffolding from a worked example to a transfer task. It explicitly defines accessibility as clearer explanation rather than removal of nuance, assumptions or exceptions. Lesson step budgets were expanded to 10–14 for beginners, 8–11 for intermediate learners and 6–9 for advanced learners, within the existing 14-step cap. These are generation instructions, not measured learning gains; factual/pedagogical quality still requires independent human review. No tests were added.


## Complex lesson capacity and scope control (2026-12-18)

Expanded the generation completion-token budgets to 6,000 (beginner), 4,800 (intermediate) and 4,000 (advanced) so the model has more room to explain prerequisite bridges, worked steps, representations and checks without prematurely truncating complex lessons. The prompt now also requires scope control: when a topic contains several major concepts that cannot be taught responsibly within the 14-step lesson limit, teach one coherent foundation lesson and identify the next learning sequence rather than compressing a whole advanced chapter or falsely claiming mastery. It explicitly separates prerequisite gaps from target-topic depth. The 14-step output cap and existing response contract remain unchanged. This improves generation capacity and instructions but does not itself prove learning outcomes; human review remains necessary. No tests were added.


## Subject-engine teaching handoff hardening (2026-12-18)

The lesson-context formatter now validates its character budget and descriptive metadata types, bounds the number of inspected execution records, and serializes each approved computation independently with non-finite JSON values rejected. A malformed, unserializable, or oversized optional capability record is skipped without discarding other valid sibling computations. The final context remains capped, limited to three computations, and is still explicitly treated as computation rather than source evidence. This improves fault isolation at the engine-to-teacher boundary; it does not certify the scientific correctness of a capability result. No tests were added.

## Subject output-validation contract alignment (2026-12-18)

A cross-layer audit compared the 25-engine capability inventory with the allowlist in `EngineOutputValidator`. Several real registered capabilities were missing from the validator contract, including Pint unit conversion, probability distributions and hypothesis tests, electronics, astronomy, music, language profiling, computer-science analysis, and the 31 bounded cross-discipline tools. The execution orchestrator therefore could reject a successful registered capability with `No validation contract exists for this capability` before the lesson teacher received its result. The allowlist now covers the documented registered capability IDs; non-independently-recomputed capabilities remain explicitly `needs_review` after bounded structural/finite-value validation rather than being labelled verified.

The same audit found that Physics had moved to exact-rational kinematics and stable projectile/work-energy calculations, while the independent output validator still used overflow-prone intermediate expressions. Its independent checks now use exact rational combinations for kinematics and stable exponent-combined products / gravity-divided projectile timing for the corresponding Physics results. Kinematics validation additionally checks average velocity when a caller includes that optional output field and elapsed time is nonzero; older/minimal valid result shapes remain compatible. This aligns validation with the supported numerical range without changing engine inputs or public result fields. No tests were added; CI is the regression gate.

## Question-router capability contract coverage (2026-12-18)

A second orchestration audit compared the AI router's `_ENGINE_CONTRACTS` with the registered capability inventory. Several implemented capabilities were callable through `GlobalCore` but were not selectable by the AI router, including Physics unit conversion, Geography WGS84 operations, Statistics distribution/inference, Electronics, Astronomy, Music, language profiling, Computer Science static analysis, and the 31 cross-discipline tools. The router now declares the corresponding required input fields for these registered capabilities. This is schema exposure only: the existing grounding check still requires every payload value to be present in the student's question, and the engine's own input validation remains authoritative. No topic catalogue, example payload or runtime-generated capability was added. No tests were added.

## Phase 1–7 execution status (2026-12-18)

This is a progress record, not a completion claim:

| Phase | Status | Evidence / remaining boundary |
|---|---|---|
| 1. Baseline audit | Baseline checked | PR #22 is open/unmerged; CI #1616 passed before this batch. Current batch CI is pending. |
| 2. 1,000-cell weakness review | In progress | The first cross-layer review found router-contract and output-validator coverage gaps. The 1,000-cell review is not complete and no completion percentage is claimed. |
| 3. Engine strengthening | In progress | Registered capability IDs are now represented in the output-validation contract, and previously missing registered capabilities have router input contracts. Numerical validation was aligned with stable Physics calculations. |
| 4. Teaching intelligence | Existing improvements reviewed | The complex-topic prerequisite ladder, worked-example, misconception, transfer and scope-control instructions are already in the lesson prompt. Independent subject-expert review and learner-outcome evidence remain outstanding. |
| 5. Voice and synchronization | Existing improvements reviewed | Bangladesh-locale voice selection, neutral prosody, language-aware math pronunciation, bounded audio and writing/voice synchronization are present. Human listening QA on target devices remains outstanding. |
| 6. Scientific libraries | Integration boundary audited | Existing adapters and optional manifests are documented. Render installs only base requirements; optional scientific/native packages are not installed by the current Render manifest. Runtime-specific validation and additional adapters remain outstanding. |
| 7. Verification and documentation | In progress | README and audit log were updated for this batch. CI for the latest source and documentation commits must finish before the batch can be marked verified. |

No new tests, topic fixtures, dummy engines or seeded learning data were added in this batch. Existing CI is the regression gate. The 1,000-cell audit, independent pedagogical review, perceptual voice QA and optional-worker runtime verification remain open work.

## Phase 8–14 execution batch: router and domain-output integrity (2026-12-18)

### Phase 8 — cross-engine contract audit

Reviewed the 25 subject-engine modules, shared 31-capability registration map, GlobalCore, AI router contracts, output validator, runtime library inventory and Render service manifest. The documented architecture remains 14 engines with subject-local deterministic capabilities and 11 engines sharing 31 bounded cross-discipline handlers. The execution matrix documents 55 deterministic capability calls across all 25 engines; this is not exhaustive input-boundary coverage and is not evidence of broad sector-wide expertise. A router-contract gap was identified for Statistics frequency tables and Pearson correlation, and the hypothesis-test schema did not expose the engine's actual contingency, equal_var and null_probability inputs.

### Phase 9 — independent result verification

EngineOutputValidator now independently recounts Statistics frequency-table rows and verifies Pearson's coefficient with Python's standard-library correlation implementation. The Geography validator now independently computes distance and initial bearing using the same stable 3D unit-vector cross/dot angle model as the engine, including undefined bearing at coincident and antipodal points. Statistics count metadata must be literal integers, not booleans that compare equal to integers in Python. These checks remain narrow and explicitly do not establish general scientific truth.

### Phase 10–11 — teaching and visual learning

The existing teaching prompt and visual output contracts were inspected. The current prompt already requires prerequisite decomposition, one difficult idea per step, worked reasoning, misconceptions and transfer. This batch did not claim learning-gain evidence or invent new visual capabilities. The subject execution matrix explicitly states that deterministic handler success does not measure generated explanation accuracy or learner learning gain.

### Phase 12 — voice

Existing language-aware Bangla/English TTS, Bangladesh-locale voice selection, neutral prosody, audio bounds and writing synchronization were reviewed. No voice change was made in this batch; real listening QA on Android/desktop/browser devices remains unverified.

### Phase 13 — libraries and Render boundary

The runtime library inventory and Render manifest were reviewed. The base Render build installs requirements.txt only; optional scientific/native groups are not installed by that manifest. Package discoverability is not adapter integration. No heavy package was moved into the public API dependency set and no unverified runtime readiness claim was made. GeographicLib, Cantera, RDKit and other native/optional adapters still need their intended worker-runtime checks.

### Phase 14 — verification and outstanding scope

The question router now rejects non-text student input and malformed model response field types instead of stringifying arbitrary JSON values. It now exposes the missing Statistics frequency/correlation contracts, uses the engine's actual hypothesis-test payload field names, and grounds common test/distribution/operation labels against natural student wording without accepting unmentioned numeric inputs. No new tests, dummy engines, fake benchmark results or seeded topic data were added. Existing CI is required to verify the latest commits. The full 1,000-cell review, target-device voice QA, learner-outcome evaluation and optional worker-runtime verification remain incomplete.

## Additional Phase 8–14 hardening batch (2026-12-18)

### Diagram specification boundary

The AI-generated diagram validator no longer converts arbitrary JSON values to strings or truncates fractional/boolean edge-step values into integers. Node identifiers, edge endpoints, icon/text fields and all narration fields now require their expected types. Narration IDs must be unique literal integers and must match the edge step IDs exactly; summary must be an object with 2–4 Bengali board lines and Bengali narration. Diagram topic, level and cache-toggle inputs are checked before cache-key generation. This reduces acceptance of malformed AI JSON; it does not independently prove that every diagram's scientific content is correct.

### Graph sampling boundary

The shared SymPy/NumPy graph builder now rejects non-text expressions, boolean/string axis values and non-integer or out-of-range sample counts. Sampling is bounded to 2–2,000 points and finite numeric axis values are required before expression parsing and vectorized evaluation. This closes an avoidable resource-exhaustion/coercion path in callers that use the shared graph builder directly.

### Global Core routing boundary

GlobalCore now validates subject, capability and payload types before normalizing aliases or instantiating a subject engine. Non-text subjects/capabilities and non-object payloads return structured invalid-input responses instead of being coerced through `str()`.

No new tests, dummy engines, topic banks or fake benchmark scores were added. Existing CI is the regression gate; target-device voice listening and real learner-outcome evidence remain outstanding.

### Diagram cache integrity

Cached diagram specifications are no longer trusted as prevalidated output. Cache reads are capped at 128 KiB and every decoded cache entry passes the same strict diagram schema validator as newly generated model output. Symlinked cache files are not followed, and cache writes use a temporary file followed by replacement. Cache failures degrade to fresh generation rather than returning unchecked cached structures. This is a local cache integrity boundary, not a substitute for factual review of generated diagrams.

## Further cross-discipline and output-boundary hardening (2026-12-18)

### Cross-discipline numerical stability and scaling

- Discounted cash-flow NPV now uses `math.fsum` across the initial outflow and discounted periods to reduce cancellation error when positive and negative cash flows differ greatly in magnitude.
- Chronology duplicate-date reporting now uses a single `Counter` pass after sorting rather than rescanning all events for every date. This makes duplicate detection linear in event count after ordering.

### Universal engine-output resource boundary

A weakness was found in the output validator: bounded structure validation was applied only to the generic fallback branch, so capabilities with custom checks (including graph lessons) could bypass the common payload limits. The validator now applies a shared recursive boundary before any capability-specific verification. It caps nesting, total nodes, aggregate text/key size, per-string size, collection lengths and integer bit length, and rejects non-finite floats and unsupported object types. Graph lesson steps also require bounded narration/text; optional x/y series must be matching numeric arrays of 2–2,000 finite non-boolean values. Domain-specific checks still run after the common structural gate.

These changes improve numeric reliability and payload/resource safety; they do not turn structurally accepted outputs into independently verified facts. No new tests, fixtures, dummy engines or fabricated benchmark scores were added. CI remains the regression gate.

### Independent verification coverage: Economics and Electronics

The validator previously checked only equilibrium price/quantity and the numeric elasticity coefficient. It now independently verifies the Economics engine's demand/supply quantities, demand choke price, consumer surplus, producer surplus and horizontal-supply null fields, as well as the elasticity classification. Its midpoint recomputation uses half-sums to avoid overflow in the sum of two large finite positive inputs. The Electronics Ohm's-law capability now receives independent recomputation of the missing voltage/current/resistance value and checks every returned electrical quantity. These checks reduce the gap between a successful engine return and an independently checked result; they do not validate the economic model assumptions or real-world market data.


## Market-equilibrium output compatibility correction (2026-12-18)

CI exposed a compatibility regression: the validator had made all newer Economics metadata mandatory, while an existing supported caller returns only equilibrium price and quantity. The validator now requires those core values and checks each extended quantity/surplus field when supplied. Current full engine output remains checked field-by-field; older minimal output remains accepted without claiming that omitted surplus metrics were verified. This restores the established output contract without weakening checks on present fields. No tests were added.


## Biology sequence independent verification (2026-12-18)

A further audit found that Biology's Biopython-backed DNA sequence handler had no independent output recomputation: malformed or altered sequence-derived fields could pass only the generic finite-structure gate. The output validator now recomputes the normalized IUPAC sequence, base counts, canonical-base GC percentage, known/ambiguous counts, complement, reverse complement and RNA transcript from the original input. Input normalization is bounded and rejects non-ASCII or unsupported bases. This verifies the deterministic sequence transformations independently of the optional Biopython adapter; it does not establish biological meaning, gene function or organism-specific interpretation. No tests were added; existing CI is the regression gate.


## Chemistry reaction-balance independent verification (2026-12-19)

The Chemistry `reaction_balance` capability previously relied on generic output-shape validation. The validator now independently parses each submitted formula, checks exact species-set correspondence on both sides, rejects duplicate/overlapping input species, requires positive exact-integer coefficients, recomputes per-element atom totals across both sides, and requires the coefficient vector to be in lowest whole-number ratio. This applies to both ChemPy and the internal SymPy stoichiometric solver outputs. It validates conservation and coefficient normalization only; chemical feasibility, reaction kinetics, thermodynamics and mechanisms require separate evidence. No tests were added; existing CI is the regression gate.


## Cantera equilibrium and Physics unit-conversion validation (2026-12-19)

The output-validation boundary now checks Cantera's constant-temperature/constant-pressure contract. A successful chemical_equilibrium response must preserve the submitted temperature, report pressure equal to pressure_atm × 101325 Pa, provide a non-empty species-to-mole-fraction mapping with finite values in [0, 1], and sum to unity within 1e-6. Cantera provenance is required. These are physical-state invariants, not an independent equilibrium calculation: species thermodynamics, mechanism correctness, reaction feasibility and equilibrium composition remain unverified by this validator.

For unit_conversion, the validator checks that the finite input value and trimmed source unit are faithfully echoed, the converted magnitude is finite, and the target-unit, dimensionality and Pint-version metadata are present with the expected types. It does not independently calculate the conversion or establish that the units are dimensionally compatible; therefore this path remains needs_review, not ready_with_checks. No new tests or fixture data were added.


## Execution-orchestration and graph-registry boundary (2026-12-19)

A direct-call audit identified coercion gaps outside the AI question router: ExecutionOrchestrator previously accepted any truthy route ok value and stringified subject, question and capability values. Optional expression fields could also be non-text values and reach tool selection. This is now fail-closed: route success must be literal True; subject/question must be non-empty text; optional expression/equation/graph fields must be text when present; capability must be text; and a selected subject capability requires an object payload. Execution success aggregation now recognizes only literal boolean True.

The default graph capability handler also no longer calls str() on an arbitrary graph-expression value. It rejects non-text or blank expressions before graph processing. This closes coercion paths at direct orchestrator/registry entry points, including callers that bypass the AI router. It does not prove graph mathematical correctness beyond the existing graph builder and output validator contracts. No new tests or fixtures were added.


## Capability registry declared-output enforcement (2026-12-19)

The registry's EngineCapability schema contains output_fields, but EngineRegistry.execute previously ignored that declaration and accepted any handler object with a literal boolean ok value. A handler could therefore report success while omitting a field that the registry advertised as part of its output contract. Successful handlers now must include every declared output field; otherwise the registry returns invalid_engine_output with the missing field names. Failure responses are not forced to contain success-only output fields. This verifies required-field presence only, not domain truth or full output typing; EngineOutputValidator remains the next validation layer. No tests or dummy capabilities were added.


## Subject capability manifest completeness (2026-12-19)

The demand-driven subject engine already stores required input fields in every CapabilitySpec, but capability_manifest omitted them. The manifest now returns required_fields for each declared capability and uses a dict[str, Any] return annotation because the metadata contains both strings and a list. This makes the runtime capability inventory useful for contract inspection without loading handlers or inventing topic-specific engines. It does not change dispatch or claim that the listed fields are sufficient for domain correctness. No tests were added.


## Subject capability declaration normalization (2026-12-19)

DemandDrivenSubjectEngine now rejects required_fields declarations that contain leading/trailing whitespace, empty values, non-text values or names longer than 128 characters. Previously, a padded field name could be stored and later used literally during payload lookup, producing an avoidable contract mismatch. This aligns subject capability declaration validation with the exact normalized-field contract used by the shared EngineRegistry. No new tests or capabilities were added.


## Physics output-verification domain alignment (2026-12-19)

The independent output validator now mirrors the Physics handlers' supported input domains instead of coercing arbitrary values directly to floats. Projectile verification requires finite numeric inputs, speed and height >= 0, angle within [0, 90], positive gravity, and now verifies the returned gravity value as well as trajectory fields. Kinematics verification requires finite numeric inputs and nonnegative time; it checks that average velocity is null at zero elapsed time and finite/recomputed otherwise. Work-and-energy verification requires finite numeric inputs, nonnegative displacement and speed, and positive mass; it also checks the returned angle and finite recomputed work/kinetic energy. Recomputations that exceed the finite numeric range are blocked.

This closes a direct-validator trust gap: previously, an input/output pair could be classified as independently recomputed without first checking the handler's physical input domain. The checks are deterministic equation/domain checks, not proof that the real-world model assumptions (ideal projectile, constant acceleration, constant force, non-relativistic kinetic energy) hold. No tests or dummy data were added.


## Capability declaration error-contract correction (2026-12-19)

CI found that the required_fields normalization change grouped non-text values with malformed text values and raised ValueError for both. The existing public contract expects TypeError for a non-text field name and ValueError for a text name that is empty, padded or longer than 128 characters. The implementation now distinguishes type errors from normalized-value errors. This restores compatibility while retaining the stricter declaration boundary. No tests were added.


## Physics unit-conversion recomputation (2026-12-19)

The unit-conversion validator now instantiates a fresh Pint UnitRegistry and recomputes the requested conversion from the original finite input value, source unit and target unit. It checks the converted magnitude within the validator's numeric tolerance and requires exact agreement on Pint's canonical target-unit string, dimensionality string and installed Pint version. A malformed or dimensionally incompatible conversion, non-finite expected result, or mismatch is blocked. This upgrades the path from metadata-only checking to ready_with_checks when validation succeeds.

The recomputation is separate from the engine's cached registry execution but uses the same Pint implementation; it is not an independent second-library verification. No tests, sample fixtures or hardcoded conversion tables were added.


## Kinematics optional average-velocity compatibility (2026-12-19)

CI identified that the kinematics validator had unintentionally made average_velocity_m_s mandatory for every nonzero-time call, although the existing validator contract supports minimal outputs containing final_velocity_m_s and displacement_m only. Average velocity is now recomputed when supplied and remains optional; when elapsed time is zero, a supplied average-velocity field must be null. This preserves existing callers while retaining finite/domain checks. No tests were added.


## Chemistry molecule and equilibrium recomputation (2026-12-19)

The output validator now independently reruns RDKit molecule parsing from the submitted SMILES and compares canonical SMILES, molecular formula, average molar mass, atom count, bond count and tool provenance. For Cantera equilibrium it creates a fresh Solution for the same allowlisted mechanism, reapplies the original temperature, pressure and composition, runs TP equilibrium again, and compares temperature, pressure and each retained species mole fraction. This closes the previous gap where molecule output was not independently checked and equilibrium validation only checked TP preservation plus mole-fraction normalization.

These checks are independent executions using the same RDKit/Cantera implementation as the engine adapters; they are not cross-library scientific proofs, experimental validation, or a substitute for checking mechanism suitability. Cantera validation now performs an additional equilibrium solve, so equilibrium requests have higher compute cost. RDKit/Cantera/ChemPy/Periodictable remain optional chemistry-worker dependencies rather than being installed in the lightweight base API environment. No new tests or dummy data were added.


The output-validator module documentation was corrected to describe its current scope: selected deterministic capabilities are recomputed, while other outputs remain review-gated; it no longer understates the checks by claiming only bounded arithmetic is recomputed. Cantera mole-fraction normalization now uses `math.fsum` rather than ordinary summation to reduce accumulated floating-point error across species. This does not change the chemistry model or mechanism assumptions.


## SymPy calculus capability (2026-12-19)

The Mathematics engine now exposes `symbolic_calculus`, backed by SymPy, for bounded single-variable differentiation (including higher derivatives), indefinite integration, one-sided/two-sided limits and Taylor-series expansion. A restricted AST parser accepts only the variable `x`, selected elementary functions/constants and bounded arithmetic; it does not use Python `eval` or SymPy's string parser. Input and symbolic-expression complexity are bounded, and unevaluated integrals or non-finite symbolic results fail closed.

The output validator reruns the requested operation from the original payload and checks the symbolic result and operation metadata. This is same-library reproducibility, not independent mathematical proof. The question router exposes the capability contract, but complex requests still require explicit supported inputs; the capability does not claim full coverage of multivariable calculus, differential equations, numerical analysis, topology or other advanced mathematics. No tests or dummy examples were added.


The canonical `mathematics` subject label is now explicitly mapped to the Mathematics-specific teaching guidance that previously existed only under the legacy `math` key. This prevents advanced Mathematics lessons from silently falling back to the generic subject guide; the shared disciplinary-practice guidance remains active as well.

The Mathematics engine version is now `1.2.0` to reflect the added calculus capability; the existing polynomial-solving capability retains its own `1.1.0` contract version.


## SciPy definite integration (2026-12-19)

The Mathematics engine's `symbolic_calculus` capability now supports definite integration using SciPy `integrate.quad` (adaptive QUADPACK). The original expression is parsed by the restricted AST builder before `lambdify`; arbitrary Python evaluation is not allowed. Bounds must be finite and within the configured numeric limit. The executor returns the numerical integral, QUADPACK's estimated absolute error, function-evaluation count, and SciPy version; unsuccessful convergence or non-finite values fail closed. The output validator reruns the same integration and compares its result and error estimate. This is same-method reproducibility, not a certified mathematical error bound. SciPy already exists in `requirements-optional/science-core.txt`; it is not made a mandatory base API dependency. No tests or dummy examples were added.


## SciPy first-order ODE capability (2026-12-19)

A new Mathematics capability `numerical_ode` solves bounded scalar first-order initial-value problems `dy/dt=f(t,y)` with SciPy `solve_ivp`. The right-hand side uses a restricted AST grammar with variables `t` and `y`, selected elementary functions/constants and bounded arithmetic; it is not evaluated as arbitrary Python. Supported methods are RK45, DOP853, Radau, BDF and LSODA. The time span, initial value and sample count are bounded; non-finite or unsuccessful trajectories fail closed. The validator reruns the solver from the original payload and compares the returned trajectory and solver metadata using finite numeric tolerances. This is reproducibility with the same SciPy solver, not independent numerical certification. NumPy, SciPy and SymPy are already in `requirements-optional/science-core.txt`; they are not new base API dependencies. No tests or dummy data were added.


## Numerical ODE resource-budget hardening (2026-12-19)

The adaptive SciPy ODE solver now enforces a hard limit of 20,000 right-hand-side evaluations. This bounds pathological or extremely stiff inputs that could otherwise consume disproportionate worker time. Requests that exceed the limit stop with an explicit `ode_evaluation_budget_exceeded` result instead of returning a partial trajectory as a successful solution. The evaluation budget is included in the result contract and checked by the output validator during same-solver recomputation. This is a compute guard, not a guarantee that every stiff problem can be solved within the budget; users may need a better model, solver choice or worker-level isolation. No new tests, dummy data or mandatory dependencies were added.


## Exact Mathematics linear-algebra capability (2026-12-19)

The unified Mathematics engine now exposes `linear_algebra`, backed by SymPy exact matrix arithmetic. Supported operations are determinant, rank, inverse, eigenvalues with algebraic multiplicities, and solving a square linear system when it has a unique solution. Matrix dimensions are bounded to at most 6 by 6; entries and right-hand-side values must be finite numeric inputs within the configured magnitude limit. Singular inverse and non-unique/singular system cases fail explicitly. Matrix data is accepted as numeric arrays, not executable expression strings. The output validator recomputes the selected operation from the original input and compares the exact result and operation metadata. This is same-library reproducibility, not an independent algebra-system proof or a substitute for checking model assumptions. SymPy is already part of the optional `science-core` worker dependencies and is not added to base API startup. No tests, dummy matrices or hardcoded topic examples were added.


The question router's operation vocabulary includes determinant, rank, inverse, eigenvalues and linear-system solving, aligned with the Mathematics engine's `linear_algebra` capability contract.

## Optional 3D scientific visualization dependencies (2026-12-19)

The optional visualization worker manifest now declares PyVista and meshio. PyVista supplies a Pythonic VTK interface for 3D datasets, mesh filters and scientific visualization; meshio provides interoperability with common mesh formats. Neither package is imported by the base API, and this declaration does not yet constitute a production engine adapter or browser renderer. The dedicated roadmap at `docs/SCIENTIFIC_LIBRARY_ROADMAP.md` records the integration gates and additional candidates.

PyVista deployment requires a real headless-rendering check in the target Linux image. The current installation documentation describes EGL off-screen rendering with VTK 9.5+ when the EGL runtime is installed; this must be validated against the actual Render image, not assumed. Browser interactivity needs a client renderer or a separately validated remote-rendering design. Uploaded geometry must be processed in a bounded worker with strict file, mesh, memory, time and output limits.

The roadmap evaluates Open3D, trimesh, vedo, Gmsh, FEniCSx, xarray/Dask, scikit-image, napari, MNE-Python, GemPy, vtk.js/Three.js and trame. These remain candidates, not installed or integrated capabilities. Selection is based on concrete engine gaps, deployment feasibility and scientific validation rather than package count. No tests or fabricated data were added.

## Production package parity and runtime readiness (2026-12-19)

The inspected production `main` snapshot contains all 25 subject engine modules mapped by `src/engines/global_core.py`, plus `cross_discipline_capabilities.py`. Its `api/index.py` lesson route uses QuestionRouter, TaskPlanner and ExecutionOrchestrator; the orchestrator routes subject capabilities through GlobalCore. The reported `get_lesson_engine()` call was not present in the inspected API file. This is a repository snapshot audit, not proof of the currently deployed Vercel/Render commit.

The audit branch now adds a non-invasive readiness guard. GlobalCore checks the discoverability of all mapped subject modules and the shared cross-discipline module using import metadata only; it does not import optional scientific packages or instantiate every engine during health checks. Missing modules are reported explicitly and cause `GET /api/health` to return `degraded`. This verifies package-tree presence, not that every engine constructor/capability executes successfully.

The API changes retain the existing guest policy and Supabase authentication/persistence implementation. The current batch only changes health status propagation; earlier branch changes also add the `NEXT_PUBLIC_SUPABASE_ANON_KEY` environment fallback and preserve distinct Supabase 401/403 responses. No API file was copied from another branch. Exact branch and blob evidence is recorded in `docs/PRODUCTION_ENGINE_ROUTING_AUDIT.md`.

## Library footprint classification and additions (2026-12-19)

The visualization dependency group is now separated into `visualization-light.txt` (Matplotlib, Plotly, Altair, Seaborn, Schemdraw, meshio and trimesh) and `visualization-heavy.txt` (PyVista/VTK). The existing aggregate `visualization.txt` includes both profiles for workers that explicitly need the full stack. The optional data-analytics worker now includes Dask Array and Zarr for chunked/out-of-core scientific arrays.

Lightweight/moderate versus heavyweight classification is documented in `docs/SCIENTIFIC_LIBRARY_ROADMAP.md`. It is based on native runtime footprint and deployment complexity, not importance. Open3D, FEniCSx/PETSc, Gmsh, vedo, napari, MNE-Python, GemPy and trame remain candidates where they require further use-case and deployment review. They were not installed speculatively. No tests, dummy engines or fabricated datasets were added.

The optional-library readiness inventory now exposes group and per-package deployment weight (`light`, `medium`, `heavy`, or `mixed`) and execution location. It includes discoverability for PyVista/VTK, meshio, trimesh, Dask and Zarr. Package discoverability remains explicitly distinct from adapter integration and runtime validation.
