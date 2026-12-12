# Subject-first expert engine architecture

MindLoom must not create or execute a chapter/topic engine as an orphan. The
required ownership hierarchy is:

`Global Core → Subject Expert Engine → Chapter → Topic Capability`

A subject engine owns its subject identity, version, chapter map, topic map,
subject-specific interpretation rules and the set of topic capabilities that
are actually implemented. Topic capabilities are registered inside that
subject engine; they cannot be attached to an undeclared chapter/topic.

## Runtime contract

- `SubjectEngineRegistry.register_subject` registers the subject root and
  validates its chapter/topic manifest.
- `execute_topic` refuses execution if the parent subject engine is absent.
- A syllabus topic without a callable implementation returns
  `topic_capability_unavailable`; it is not counted as implemented coverage.
- A topic attached to the wrong chapter is rejected.
- Required inputs are checked before a topic handler runs.
- Handler exceptions and malformed outputs fail closed.
- The registry reports declared topic count separately from executable topic
  count. A syllabus outline must never be presented as completed AI expertise.

## Rollout order

1. Build and validate each subject expert engine.
2. Import teacher-reviewed textbook/source material and preserve page-level
   provenance.
3. Map the official chapters and topics into that subject engine.
4. Implement topic capabilities incrementally under their owning subject.
5. Add domain-specific output verification and assessment.
6. Only then expose the subject/topic as supported in the student workflow.

The initial registry is an architecture contract, not a claim that Biology,
Geography, ICT, Statistics, Economics or other subject engines are already
implemented. Existing generic arithmetic, symbolic math and graph tools remain
shared utilities; they do not substitute for a subject expert engine.
