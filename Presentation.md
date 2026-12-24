# QueueLens · Presentation kit

Working names are QueueLens, ReviewClock, CohortWatch, AuditLag and SignalDelay. Check name availability before launch. Use proposal language until you have built and verified each component.

**Repository description** — A Python benchmark built on River for evaluating classifier monitoring under delayed, selectively acquired labels and fixed review budgets.

**README outline** — Incident example and scope → quick start and expected files → event-time diagram → River attribution and personal contributions → datasets and terms → estimator assumptions → baseline configurations → reproduction commands → results and failure cases → API examples → privacy, limitations, citation and licenses.

### Capstone abstract

Quality monitoring often relies on labels returned by a review team. These labels arrive late and can disproportionately represent hard cases. QueueLens will simulate prediction, selection and review as separate events. It will compare alarm policies at equal review budgets, expose the contribution of pending reviews and provide a replay interface for diagnosing incidents. The system will use River for streaming models and drift detection. The planned student contribution concentrates on randomized audit allocation, timestamp-safe evaluation and explicit decisions to withhold an alarm when evidence is incomplete.

### Proposed paper abstract

Can changes in verification latency be distinguished from changes in classifier error under a fixed label budget? We propose an event-time benchmark that independently varies predictor loss and the label-return process. A randomized audit design records inclusion probabilities, while pending-label bounds characterize the range of eventual sample estimates. We will compare uniform, uncertainty-based and return-aware sampling against matched delay controls on synthetic streams and an electricity replay. Primary outcomes are false alarms under delay-only shifts and detection probability under true changes. We will report [paired effect and interval], [detection tradeoff] and [negative results]. Claims will be restricted to the tested feedback mechanisms.

**Paper structure** — Incident and estimand, related delayed supervision and selective sampling, assumptions, allocator and estimator derivation, pending-label analysis, experimental protocol, results, ablations, threats to validity, ethics and reproducibility appendix.

**Confidential invention disclosure outline** — List inventors and actual contributions, dates and VIT obligations. Describe the technical bottleneck, existing River behavior, earliest disclosures and closest publications. Draw state transitions and alternatives. Supply enabling pseudocode, memory and processor traces, comparative tests and failures. Identify what remains unproven, third-party rights and planned disclosure dates. A statistical decision rule alone is a weak Indian patent candidate. Submit for internal review only if a specific technical effect emerges.

### Résumé templates · only after implementation

- Built [owned modules] on River to replay [N] predictions under [K] review policies, validating event ordering with [tests].
- Evaluated [policy] against uniform auditing at [budget], measuring [difference and confidence interval] in false alarms and [difference] in detection delay.
- Implemented [API and storage components] with idempotent label ingestion, sustaining [events/s] at [p95 latency] on [hardware].

### Thirty seconds

“When a classifier’s reported error doubles, the model might be fine. Reviewers may simply have started handling the hardest cases first. I’m building QueueLens to replay both explanations under the same review budget. It uses River for the model and drift detector. My research question is when a monitor should raise an alarm and when it should admit that too many labels are still missing.”

### Two-minute technical explanation

“Imagine a service that makes a thousand predictions but can afford a hundred reviews. If it requests only uncertain cases, the returned labels answer a useful question about difficult predictions. They tell us much less about the average customer. Now imagine that one type of case takes longer. The mixture changes again without a model update.

I’m separating those mechanisms. First I freeze the predictor and log each score before requesting a label. Then I sample randomly within groups and log the exact chance of selection. A queue decides when the answer becomes visible. In a completed window a rarely sampled example represents more predictions. For incomplete windows I can calculate how far the eventual sample estimate could move if every pending answer were wrong.

The monitor sees only answers that have arrived. A separate evaluator sees the full stream and checks whether the alarm was justified. I’ll compare uniform review, uncertainty selection and a policy that accounts for the backlog. Every policy gets the same number of requests.

The preliminary replay already gives me a reason to be skeptical. On one synthetic stream uniform review slightly beat the simple stratified design. That means the additional complexity needs to earn its place. I’ll judge it on false alarms, missed incidents and time to detection across new streams. If waiting for complete labels works just as well, that is the recommendation I’ll report.”

### Five-minute interview walkthrough

**0–1 minute · Define the incident.** Draw two timelines. On the first, predictions are made every second. On the second, reviewers return answers in a different order. Give an example with 90 easy and 10 difficult cases. If only the difficult cases are reviewed, their error rate is not a population estimate. Ask which timeline should drive an incident decision. State that the target is error among predictions made in a particular window. Explain how a model owner could waste resources retraining because the review team changed its priorities.

**1–2 minutes · Show the contract.** Trace one event through score, version, stratum, audit selection, scheduled return, join and alarm. Show how a retry can count an error twice without a unique key. Explain why re-predicting at label arrival would evaluate a different model. Freeze the original score and expose historical decisions through an as-of query. Point to the separate evaluator holding hidden labels. Demonstrate that editing a future label leaves every earlier output unchanged. Credit River for its models, delayed evaluation utilities and detector.

**2–3 minutes · Work through the math.** Sample five of 90 easy predictions and five of ten difficult ones. Each easy example represents 18 predictions, each difficult example two. With one observed mistake in each group the complete weighted estimate is 20%, which happens to match the raw two out of ten. Move both mistakes into the difficult group and the weighted estimate becomes 4% while the raw rate stays 20%. Now hide one easy review. Its possible contribution spans 18 percentage points. That interval describes missing information in the sample. It does not include sampling uncertainty. Explain why a group with zero selection probability breaks the argument.

**3–4 minutes · Challenge the experiment.** Switch on a synthetic reversal and show the timing of the first post-change alarm. Explain why delayed reviews can move it even with identical predictions. Next disable the reversal and change only service time. Count spurious incidents and show how long the system abstains. Compare uniform review to the adaptive policy and remove the return forecast. Explain why assigning zero delay to missed alarms or ignoring them rewards failure. Use paired independent streams and a fixed detection horizon.

**4–5 minutes · Explain what would change your mind.** Show the SEA estimate table and the Elec2 support failure. Explain that multiple random audit draws over one stream do not establish generalization. Describe how a new data partner could provide anonymized review timestamps to validate the queue model. If the adaptive method loses, keep the simpler policy and the replay tool. Finish with the operational limit. The monitor can flag insufficient evidence and request more audits. It cannot recover labels nobody ever supplies or prove the cause of a real incident from a graph alone.

### Live demo sequence

1. Load a fixed seed and show the full prediction timeline with oracle hidden.
2. Switch from random to uncertainty review. Reveal the oracle and compare denominators.
3. Restore random selection and slow one group. Pause on pending weight and inspect an individual delayed ID.
4. Introduce a true change. Compare alarm timing and missed events with equal budgets.
5. Replay a duplicate label, restart the worker and verify the same decision hash.
6. Close with a losing experiment, confidence intervals and one limitation. Until the UI exists, show only the two CSVs and the code that generated them.

### Thirty technical interview questions

1. Which loss and population does your monitor estimate?
2. How do prediction, request and arrival timestamps differ?
3. Why freeze the model before experimenting with retraining?
4. How does logistic regression update online?
5. What happens to a scaler under temporal shift?
6. Why can a majority baseline beat a learned model?
7. How does ADWIN select a candidate change?
8. Why does detector check frequency matter?
9. How does the priority queue handle ties?
10. What is the queue’s time and space complexity?
11. How do you enforce exactly ten reviews per block?
12. How do you handle a stratum with one example?
13. Why log selection probability before review?
14. Derive the inverse-probability estimator.
15. Why can inverse weights inflate variance?
16. How do pending bounds differ from confidence intervals?
17. Can you detect label drift using only features?
18. How do you test that future labels remain hidden?
19. Which key prevents duplicate updates?
20. How do you handle corrected labels?
21. What state must survive a worker crash?
22. Which indexes accelerate an as-of query?
23. When would you replace SQLite?
24. How do you prevent cross-version contamination?
25. Which API failures should clients retry?
26. How do you measure tail latency under bursts?
27. What would cause queue memory to grow without bound?
28. Why report abstention alongside false alarms?
29. Which upstream library behavior must be version-pinned?
30. What would you remove if uniform sampling wins?

### Fifteen research viva questions

1. Construct two distinct loss processes with identical observed feedback.
2. Under which assumptions is population risk identifiable?
3. Does adaptive allocation preserve design unbiasedness conditional on history?
4. When does conditioning on returned labels create selection bias?
5. Derive variance for stratified sampling without replacement.
6. Why might optimizing return speed harm rare groups?
7. Can your stopping rule support an anytime-valid guarantee?
8. How do repeated overlapping windows affect false discovery?
9. What is the correct experimental unit for an alarm study?
10. How would informative censoring change your conclusions?
11. Which existing latency-aware method most threatens novelty?
12. How do you score detection with multiple nearby changes?
13. How would you choose a defensible noninferiority margin?
14. What external evidence would justify deployment beyond synthetic streams?
15. Which result would falsify the paper’s central hypothesis?
