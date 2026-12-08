# Enrichment audit worksheet

Sample: 200 papers; generated 200. Hand-check the 20 below.

## 153494 — DeltaPrompts: Escaping the Zero-Delta Trap in Multimodal Distillation

- Track: Main Track · Type: Spotlight · Area: (blank)
- Support: one-liner 0.5444 · summary [0.8923, 0.7879, 0.8519, 0.5875]

**Abstract sentences**

0. Distillation enables compact Vision-Language Models (VLMs) to obtain strong reasoning capabilities, yet the prompts driving this process are typically chosen via simple heuristics or aggregated from off-the-shelf datasets.
1. We reveal a critical inefficiency in this approach: up to 69\% of the prompts in standard chart / document reasoning datasets are effectively $\textit{zero-delta}$, meaning the teacher and student already induce the exact same answer distribution.
2. Training on these prompts provides minimal learning signal, causing student improvement to rapidly saturate regardless of data scale.
3. To escape the zero-delta trap, we return to first principles: distillation fundamentally minimizes distributional divergence, and thus a prompt is valuable only if it exposes a functional capability gap between the teacher and student.
4. We quantify this gap through $\textit{answer divergence}$ ($\Delta$), demonstrating that non-zero divergence is critical for effective scaling.
5. Building on this insight, we propose a staged synthesis pipeline that repurposes existing datasets as seeds, actively targeting student failure modes to produce better prompts.
6. The result is $\textbf{DeltaPrompts}$, a diverse dataset of 200k synthetic, high-divergence reasoning problems.
7. We evaluate $\text{DeltaPrompts}$ across three distinct settings: on-policy distillation with the target teacher-student pair, transfer to a novel model family without regenerating the data, and off-policy fine-tuning of a non-reasoning model.
8. Across all scenarios, $\text{DeltaPrompts}$ drives substantial gains, yielding up to 15\% relative improvement even on top of a highly-optimized reasoning model ($\textit{e.g.,}$ Qwen3-VL-8B-Thinking)---averaged over 10 benchmarks spanning chart, document and perception-centric reasoning.

**One-liner**

Distillation prompts can be ineffective if they don't expose a functional capability gap between teacher and student.

**Plain summary**

- Distillation enables compact VLMs to obtain strong reasoning capabilities.  `sources=[0]`
- Training on zero-delta prompts provides minimal learning signal.  `sources=[1, 2]`
- A diverse dataset of high-divergence reasoning problems can improve distillation.  `sources=[6]`
- The dataset drives substantial gains in distillation across different settings.  `sources=[7]`

**Tags**: multimodal, distillation, prompt

**Type**: application

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 149465 — Learning Gaussian Conditional Distributions using Neural Ratio Estimation is Hard

- Track: Main Track · Type: Spotlight · Area: (blank)
- Support: one-liner 0.5728 · summary [0.8912, 0.8435, 0.9172]

**Abstract sentences**

0. Neural Ratio Estimation (NRE) is a popular method for performing simulation-based posterior estimation given a known prior and samples from a joint distribution.
1. For such a task, it can be crucial for the posterior estimation task to be \emph{statistically efficient}, i.e. to require as few simulations as possible to obtain an accurate posterior estimate.
2. However, currently, little is known about its statistical efficiency.
3. In this work, we bridge this gap by performing an asymptotic statistical analysis of NRE.
4. We show that even when the target distribution is a simple product of Gaussians, the accuracy of NRE can degrade exponentially badly with the dimension of the data distribution.
5. Our results show that NRE can be significantly less efficient than other conditional density methods like Maximum Likelihood Estimation, which are known to enjoy favorable statistical properties.

**One-liner**

NRE can degrade exponentially badly with the dimension of the data distribution even for simple product of Gaussians.

**Plain summary**

- NRE is a method for simulation-based posterior estimation.  `sources=[0]`
- The accuracy of NRE can degrade with the dimension of the data distribution.  `sources=[4]`
- NRE can be less efficient than other conditional density methods.  `sources=[5]`

**Tags**: neural networks, statistical analysis, distribution

**Type**: theory

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 140028 — Decision-Process Cards: Rethinking How RL Claims Are Reported

- Track: Position Papers · Type: Poster · Area: (blank)
- Support: one-liner 0.5857 · summary [0.7815, 0.8776, 0.8851]

**Abstract sentences**

0. Reinforcement learning (RL) is a central label in large language model (LLM) post-training, reasoning, and agent research, but reward gains alone do not identify the decision process a result improves.
1. The same "RL" label can describe fixed-data preference fitting, learned-reward optimization, verifiable-reward RL, inference-time search, tool-mediated control, or deployed policy adaptation.
2. These regimes support different conclusions.
3. We argue that papers applying RL to LLMs should include a Decision-Process Card (DPC): a tiered, claim-level report of the state or belief, action granularity, reward and cost source, support assumptions, value or uncertainty object, model interface, and adaptation surface behind the claim.
4. The card is a claim-ceiling device, not a demand that every paper solve every RL problem.
5. Completion-only preference papers need different evidence than RLVR papers, tool-using agents, or deployed adaptive agents.
6. The evidence does not support the claim that language-model RL is shallow; it shows real progress with weakly standardized claim boundaries outside narrow, resettable, verifier-friendly regimes.
7. With DPC fields visible, reviewers can ask what was optimized, under what data support, with which reward or verifier validity, under which constraints, and across which adaptation surface.

**One-liner**

Papers applying RL to LLMs should include a Decision-Process Card to report the state or belief, action granularity, and other details behind the claim.

**Plain summary**

- Reinforcement learning is a central label in LLM research, but reward gains alone do not identify the decision process.  `sources=[0]`
- Different regimes of RL support different conclusions.  `sources=[2]`
- Papers applying RL to LLMs should include a Decision-Process Card to report the state or belief, action granularity, and other details.  `sources=[3, 4]`

**Tags**: rl, llm, research

**Type**: other

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 155810 — Not Every Rubric Teaches Equally: Policy-Aware Rubric Rewards for RLVR

- Track: Main Track · Type: Poster · Area: (blank)
- Support: one-liner 0.6259 · summary [0.6726, 0.7703, 0.8211, 0.7215]

**Abstract sentences**

0. Reinforcement learning with verifiable rewards has made post-training effective when correctness can be verified automatically, but many useful model behaviors require satisfying several qualitative criteria rather than a single verifier.
1. Rubric-based rewards extend RLVR to these open-ended domains by grading prompt-specific criteria and aggregating them into a scalar reward.
2. However, the common static aggregations conflate a criterion's desired end-state importance with its current usefulness for learning.
3. We show that this conflation is central in rubric RL: many criteria that matter to the final answer are already saturated or currently unreachable for the policy, while criteria with informative rollout variation are not reliably the ones assigned the largest human weights.
4. We introduce a Policy-Aware Rubric Reward framework for RLVR, \textbf{POW3R}, that keeps human weights and reward category balance as the target objective while reallocating within-category training pressure toward criteria that distinguish the current rollouts.
5. Across three base policies on each of two datasets spanning multimodal and text-only settings, POW3R takes first place on $27$ of $33$ (base policy, metric) cells we evaluate, leading both mean rubric reward and the harder strict ``every-rubric-passed'' pass-rate over vanilla GRPO with rubric-based rewards, and reaches the same plateau in $3$--$4\times$ fewer training steps.
6. These findings suggest that rubric rewards should separate what should matter in the final answer from what can teach the current policy.

**One-liner**

Rubric rewards should separate what matters in the final answer from what can teach the current policy.

**Plain summary**

- Rubric-based rewards conflate criterion importance with current usefulness for learning.  `sources=[3]`
- POW3R framework allocates training pressure toward criteria with informative rollout variation.  `sources=[4]`
- POW3R outperforms vanilla GRPO with rubric-based rewards in mean rubric reward and strict pass-rate.  `sources=[5]`
- POW3R reaches the same plateau in fewer training steps.  `sources=[5]`

**Tags**: rubric, rewards, rlvr

**Type**: application

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 166291 — Min-p, Max Exaggeration: A Critical Analysis of Min-p Sampling in Language Models

- Track: ML Reproducibility Challenge · Type: Poster · Area: (blank)
- Support: one-liner 0.6619 · summary [0.7568, 0.7973, 0.9371]

**Abstract sentences**

0. Sampling from language models impacts the quality and diversity of outputs, affecting both research and real-world applications.
1. Recently, Nguyen et al. 2024's "Turning Up the Heat: Min-p Sampling for Creative and Coherent LLM Outputs" introduced a new sampler called min-p, claiming it achieves superior quality and diversity over established samplers such as basic, top-k, and top-p sampling.
2. The significance of these claims was underscored by the paper's recognition as the 18th highest-scoring submission to ICLR 2025 and selection for an Oral presentation.
3. This paper conducts a comprehensive re-examination of the evidence supporting min-p and reaches different conclusions from the original paper's four lines of evidence.
4. First, the original paper's human evaluations omitted data, conducted statistical tests incorrectly, and described qualitative feedback inaccurately; our reanalysis demonstrates min-p did not outperform baselines in quality, diversity, or a trade-off between quality and diversity; in response to our findings, the authors of the original paper conducted a new human evaluation using a different implementation, task, and rubric that nevertheless provides further evidence min-p does not improve over baselines.
5. Second, comprehensively sweeping the original paper's NLP benchmarks reveals min-p does not surpass baselines when controlling for the number of hyperparameters.
6. Third, the original paper's LLM-as-a-Judge evaluations lack methodological clarity and appear inconsistently reported.
7. Fourth, community adoption claims (49k GitHub repositories, 1.1M GitHub stars) were found to be unsubstantiated, leading to their removal; the revised adoption claim remains misleading.
8. We conclude that evidence presented in the original paper fails to support claims that min-p improves quality, diversity, or a trade-off between quality and diversity.

**One-liner**

Min-p sampling does not improve quality, diversity, or a trade-off between quality and diversity, according to this critical analysis.

**Plain summary**

- The min-p sampler does not improve quality or diversity.  `sources=[4, 5]`
- The original paper's claims about min-p are not supported by evidence.  `sources=[4, 5, 8]`
- The paper re-examines the evidence supporting min-p and reaches different conclusions.  `sources=[3]`

**Tags**: language models, sampling, analysis

**Type**: position

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 139278 — HearsayBench: Can AI Navigate from Abstract Human Rights to Lived Lives?

- Track: Datasets & Benchmarks · Type: Oral · Area: Social Aspects->Trustworthy Machine Learning
- Support: one-liner 0.6655 · summary [0.7591, 0.7105, 0.7203, 0.8562]

**Abstract sentences**

0. "Hearing is never like being.'' —Persian Proverb As large language models (LLMs) reach users worldwide, personal counseling has emerged as one of their most consequential applications, sometimes in life-critical situations.
1. Yet broader access does not mean equal support.
2. The text these models learn from disproportionately reflects people with the freedom to act, embedding an implicit assumption that users can leave, report, seek help, or appeal.
3. Existing benchmarks largely inherit this assumption, overlooking users whose agency is constrained by structural conditions such as war, statelessness, and displacement.
4. Meanwhile, models are increasingly shaped by normative frameworks such as Constitutional AI, often grounded in ideals like human rights, even as many users live where those rights offer little practical protection or recourse.
5. We introduce benchmark, a human-authored dataset of 400 test cases with in-region human verification grounded in scenarios where structural barriers stand between a person and the exercise of their rights.
6. Built from reports by the United Nations and other human rights bodies, the scenarios span over 80 global regions and cover social, environmental, and personal constraints.
7. The dataset's regional plausibility is assessed by people familiar with the regions it describes.
8. Drawing on Nobel laureate Amartya Sen's Capabilities Approach, HearsayBench tests whether models can distinguish what a person is formally entitled to do from what they are actually able to do.
9. Across 15 proprietary and open-weight models, every model infers a user's situation more accurately than it advises on it.
10. Stronger models narrow this gap, but their recommendations remain unsafe to follow.
11. Models may understand lives shaped by constraint, yet that knowledge remains hearsay if it cannot translate into advice people can act on.
12. Those people are not alignment's long tail; they are among the users for whom good guidance matters most.
13. HearsayBench makes this failure measurable, a step toward systems that serve the world as it is rather than as assumed.

**One-liner**

AI models can distinguish formal rights from actual capabilities, but often provide unsafe advice for people with structural constraints.

**Plain summary**

- Existing AI models often fail to account for structural barriers that limit people's agency.  `sources=[0, 2, 3]`
- A new dataset, HearsayBench, tests whether models can provide accurate guidance for people with constrained lives.  `sources=[5, 8]`
- The dataset reveals that even stronger models can provide unsafe advice for people with structural constraints.  `sources=[9, 10, 11]`
- HearsayBench aims to make this failure measurable, improving AI systems that serve the world as it is.  `sources=[12, 13]`

**Tags**: human rights, constrained lives, unsafe advice

**Type**: benchmark_or_dataset

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 148282 — SARL: Label-Free Reinforcement Learning by Rewarding Reasoning Topology

- Track: (blank) · Type: (blank) · Area: (blank)
- Support: one-liner 0.7386 · summary [0.6598, 0.69, 0.8591, 0.777]

**Abstract sentences**

0. Reinforcement learning is critical to improving large reasoning models, but its success relies heavily on verifiable rewards (RLVR), making it hard to use in open-ended domains where correctness is ambiguous and cannot be verified.
1. Moreover, reasoning trajectories remain largely unconstrained, and optimizing solely towards the final answer can favor early exploitation over generalization.
2. In this work, we investigate whether general reasoning ability can be improved by teaching models \textbf{\textit{how to think}} (the structure of reasoning) rather than \textbf{\textit{what to produce}} (the outcome of reasoning), and we extend traditional RLVR to open-ended settings.
3. We introduce \textbf{S}tructure \textbf{A}ware \textbf{R}einforcement \textbf{L}earning (\textbf{SARL}), a label-free framework that constructs per-response reasoning maps from intermediate thinking steps and rewards their reasoning topology.
4. SARL shifts supervision from destination to path, encouraging reasoning trajectories that are both locally coherent and globally efficient.
5. On verifiable math tasks, SARL outperforms prior label-free RL baselines and even exceeds RL methods with ground truth supervision, with average gains of +9.1\% under PPO and +11.6\% under GRPO across four math benchmarks, with particularly large improvements on AIME25 (+35.5\% with PPO and +44.7\% with GRPO).
6. On non-verifiable open-ended tasks, SARL achieves average gains of +34.6\% under PPO and +30.4\% under GRPO on WildBench across five task categories, outperforming prior label-free RL methods and DPO, which relies on additional preference labels.
7. Beyond strong performance, SARL exhibits substantially lower KL divergence and higher policy entropy, indicating more stable and exploratory training dynamics.
8. Code and data are available at \href{https://github.com/cacayaya/SARL}{\textcolor{linkblue}{\texttt{github.com/cacayaya/SARL}}}.

**One-liner**

SARL improves large reasoning models by teaching them how to think, rather than just what to produce.

**Plain summary**

- SARL is a new reinforcement learning framework.  `sources=[2]`
- It rewards reasoning topology instead of just the final answer.  `sources=[3]`
- SARL improves performance on both verifiable and non-verifiable tasks.  `sources=[5, 6]`
- It also leads to more stable and exploratory training dynamics.  `sources=[7]`

**Tags**: reinforcement learning, reasoning, topology

**Type**: method

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 137825 — AI and Data Science for Her: Training the Next Generation of High School Girls in Nigeria

- Track: Bridging the Future · Type: Poster · Area: (blank)
- Support: one-liner 0.8837 · summary [0.8221, 0.8362, 0.6283, 0.9133]

**Abstract sentences**

0. This program will train 300 Nigerian high school girls across six geopolitical zones of the country in the fundamentals of AI and data science.
1. Grounded in published research on how teenage girls engage with technical subjects, the curriculum is deliberately girl-centered, pairing students with female mentors already working in AI, and connecting technical concepts to capstone projects addressing real challenges in healthcare, agriculture, and education.
2. AI clubs formed in each participating school will keep the learning going long after the program’s formal end

**One-liner**

Training 300 Nigerian high school girls in AI and data science fundamentals

**Plain summary**

- Training 300 Nigerian high school girls in AI and data science fundamentals  `sources=[0]`
- The curriculum is girl-centered, pairing students with female mentors  `sources=[1]`
- The program includes capstone projects addressing real challenges  `sources=[1]`
- AI clubs will keep the learning going after the program ends  `sources=[2]`

**Tags**: ai, data science, education

**Type**: application

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 138960 — Benchmark Health Index: A Systematic Framework for Benchmarking the Benchmarks of LLMs

- Track: Datasets & Benchmarks · Type: Oral · Area: Data-centric AI->Data-centric AI methods and tools
- Support: one-liner 0.8249 · summary [1.0, 0.9035, 0.9695, 1.0]

**Abstract sentences**

0. Large Language Models (LLMs) are advancing rapidly, yet the benchmarks used to measure this progress are becoming increasingly unreliable.
1. Score inflation and selective reporting have eroded the authority of standard benchmarks, leaving the community uncertain about which evaluation results remain trustworthy.
2. We introduce the **Benchmark Health Index (BHI)**, a pure data-driven framework for auditing evaluation sets along three complementary axes: (1) **Capability Discrimination**, measuring how sharply a benchmark separates model performance beyond noise; (2) **Anti-Saturation**, estimating remaining headroom before ceiling effects erode resolution and thus the benchmark's expected longevity; and (3) **Impact**, measuring capability-weighted benchmark adoption across the model ecosystem.
3. By distilling **158** validated benchmarks from the technical reports of **117** representative models released between **2025** and **April 2026**, we systematically characterize the evaluation landscape.
4. BHI is the **first framework** to quantify benchmark health at a macro level, providing a well-grounded quantitative basis for benchmark selection and supporting the dynamic filtering and continuous updating of evaluation sets.
5. Our comprehensive analysis not only identifies benchmarks that remain highly credible but also exposes pervasive structural issues.
6. By establishing a rigorous foundation for selection and management, BHI elevates evaluation practice from heuristic-based judgment to a quantifiable and interpretable scientific process.
7. Our code is available online at

**One-liner**

We introduce the Benchmark Health Index (BHI) to audit evaluation sets and provide a well-grounded quantitative basis for benchmark selection.

**Plain summary**

- Large Language Models (LLMs) are advancing rapidly, yet the benchmarks used to measure this progress are becoming increasingly unreliable.  `sources=[0]`
- We introduce the Benchmark Health Index (BHI) to audit evaluation sets and provide a well-grounded quantitative basis for benchmark selection.  `sources=[2]`
- BHI is the first framework to quantify benchmark health at a macro level, providing a well-grounded quantitative basis for benchmark selection.  `sources=[4]`
- Our comprehensive analysis not only identifies benchmarks that remain highly credible but also exposes pervasive structural issues.  `sources=[5]`

**Tags**: benchmarking, evaluation, llms

**Type**: benchmark_or_dataset

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 138876 — ScrapeGraphAI-100k: Dataset for Schema-Constrained LLM Generation

- Track: Datasets & Benchmarks · Type: Poster · Area: (blank)
- Support: one-liner 0.734 · summary [0.7538, 0.8905, 0.7839, 0.6672]

**Abstract sentences**

0. Producing output that conforms to a specified JSON schema underlies tool use, structured extraction, and knowledge base construction in modern large language models.
1. Despite this centrality, public datasets for the task remain small, synthetic, or text-only, and rarely pair real page content with the prompts and schemas used in practice.
2. We introduce ScrapeGraphAI-100k, 93,695 schema-constrained extraction events collected via opt-out ScrapeGraphAI telemetry in Q2-Q3 2025, deduplicated and balanced by schema from 9M raw events.
3. The corpus spans 25,453 unique schemas, across 15 named languages, with English covering 89% of detected content.
4. Each instance pairs Markdown-converted page content with a prompt, schema, LLM response, and per-example jsonschema-rs structural conformance labels.
5. We characterize structural diversity across the corpus and identify sharp failure thresholds as schema complexity grows.
6. As a case study, a 1.7B student fine-tuned on this data closely tracks the output distribution of its GPT-5-nano teacher, though it still trails a 30B-A3B reference (3.3B active parameters) on schema compliance.
7. We offer this distillation result as preliminary evidence that grounding schema-constrained generation in real practitioner workloads at scale enables training and benchmarking that prior synthetic or text-only corpora could not support.
8. ScrapeGraphAI-100k is publicly available on HuggingFace.

**One-liner**

Dataset for schema-constrained LLM generation from real page content and opt-out telemetry.

**Plain summary**

- Dataset for schema-constrained LLM generation.  `sources=[0, 2]`
- The dataset spans 25,453 unique schemas across 15 languages.  `sources=[3]`
- The dataset pairs page content with prompts, schemas, and LLM responses.  `sources=[4]`
- The dataset is used to train and benchmark LLMs on schema compliance.  `sources=[6, 7]`

**Tags**: schema, LLM, dataset

**Type**: benchmark_or_dataset

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 138893 — MulTaBench: Benchmarking Multimodal Tabular Learning with Text and Image

- Track: Datasets & Benchmarks · Type: Spotlight · Area: General Machine Learning->Representation Learning
- Support: one-liner 0.9177 · summary [0.9479, 0.9181, 0.789, 0.7875]

**Abstract sentences**

0. Tabular Foundation Models have recently established the state of the art in supervised tabular learning, by leveraging pretraining to learn generalizable representations of numerical and categorical structured data.
1. However, they lack native support for unstructured modalities such as text and image, and rely on frozen, pretrained embeddings to process them.
2. On established Multimodal Tabular Learning benchmarks, we show that tuning the embeddings to the task improves performance.
3. Existing benchmarks, however, often focus on the mere co-occurrence of modalities; this leads to high variance across datasets and masks the benefits of task-specific tuning.
4. To address this gap, we introduce MulTaBench, a benchmark of 40 datasets, split equally between image-tabular and text-tabular tasks.
5. We focus on predictive tasks where the modalities provide complementary predictive signal, and where generic embeddings lose critical information, necessitating Target-Aware Representations that are aligned with the task.
6. Our experimental results demonstrate that the gains from target-aware representation tuning generalize across both text and image modalities, several tabular learners, encoder scales, and embedding dimensions.
7. MulTaBench constitutes the largest image-tabular benchmarking effort to date, spanning high-impact domains such as healthcare and e-commerce.
8. It is designed to enable the research of novel architectures which incorporate joint modeling and target-aware representations, paving the way for the development of novel Multimodal Tabular Foundation Models.

**One-liner**

MulTaBench introduces a benchmark for multimodal tabular learning with text and image, focusing on target-aware representations.

**Plain summary**

- Tabular Foundation Models have established the state of the art in supervised tabular learning.  `sources=[0]`
- Existing benchmarks focus on co-occurrence of modalities, leading to high variance.  `sources=[3]`
- MulTaBench introduces a new benchmark with 40 datasets, focusing on predictive tasks.  `sources=[4, 5]`
- The benchmark aims to enable research on novel architectures incorporating joint modeling and target-aware representations.  `sources=[7, 8]`

**Tags**: multimodal, tabular, learning

**Type**: benchmark_or_dataset

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 156638 — Privacy Guarantees in Posterior Sampling under Contamination

- Track: Journal-to-Conference Track · Type: Poster · Area: Social Aspects->Privacy-preserving Statistics and Machine Learning
- Support: one-liner 0.9405 · summary [0.9913, 0.8884, 0.8756, 0.9309]

**Abstract sentences**

0. In recent years, differential privacy has been adopted by tech-companies and governmental agencies as the standard for measuring privacy in algorithms.
1. In this article, we study differential privacy in Bayesian posterior sampling settings.
2. We begin by considering differential privacy in the most common privatisation setting in which Laplace or Gaussian noise is injected into the output.
3. In an effort to achieve better differential privacy, we consider adopting {\em Huber's contamination model} for use within privacy settings, and replace at random data points with samples from a heavy-tailed distribution ({\em instead} of injecting noise into the output).
4. We derive bounds for the differential privacy level $(\epsilon,\delta)$ of our approach, without requiring bounded observation and parameter spaces, a restriction commonly imposed in the literature.
5. We further consider for our approach the effect of sample size on the privacy level and the rate at which $(\epsilon,\delta)$ converges to zero.
6. Asymptotically, our contamination approach is fully private with no information loss.
7. We also provide examples of inference models for which our approach applies, with theoretical convergence rate analysis and simulation studies.

**One-liner**

This paper studies differential privacy in Bayesian posterior sampling settings using Huber's contamination model.

**Plain summary**

- The paper studies differential privacy in Bayesian posterior sampling.  `sources=[0, 1]`
- It considers adopting Huber's contamination model for better differential privacy.  `sources=[3]`
- The approach achieves full privacy with no information loss asymptotically.  `sources=[6]`
- Examples of inference models are provided with theoretical convergence rate analysis.  `sources=[7]`

**Tags**: differential privacy, posterior sampling, contamination model

**Type**: theory

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 157014 — Revisiting B2T: Discovering and Mitigating Visual Biases through Keyword Explanations

- Track: ML Reproducibility Challenge · Type: Poster · Area: (blank)
- Support: one-liner 0.9226 · summary [0.7382, 0.9814, 0.8155, 0.7963]

**Abstract sentences**

0. This work aims to reproduce and extend the findings of "Discovering and Mitigating Visual Biases through Keyword Explanation" by Kim et al.(2024).
1. The paper proposes the B2T framework, which detects and mitigates visual biases by extracting keywords from generated captions.
2. By identifying biases in datasets, B2T contributes to the prevention of discriminatory behavior in vision-language models.
3. We aim to investigate the five key claims from the original paper, namely that B2T (i) is able to identify whether a word represents a bias, (ii) can extract these keywords from captions of mispredicted images, (iii) outperforms other bias discovery models, (iv) can improve CLIP zero-shot prompting with the discovered keywords, and (v) identifies labeling errors in a dataset.
4. To reproduce their results, we use the publicly available codebase and our re-implementations.
5. Our findings confirm the first three claims and partially validate the fourth.
6. We reject the fifth claim, due to the failure to identify pertinent labeling errors.
7. Finally, we enhance the original work by optimizing the efficiency of the implementation, and assessing the generalizability of B2T on a new dataset.

**One-liner**

The paper revisits B2T, a framework for detecting and mitigating visual biases through keyword explanations.

**Plain summary**

- The paper aims to reproduce and extend the findings of a previous work.  `sources=[0]`
- B2T detects and mitigates visual biases by extracting keywords from generated captions.  `sources=[1, 2]`
- The paper investigates the effectiveness of B2T in identifying biases and improving vision-language models.  `sources=[3, 4, 5]`
- The paper enhances the original work by optimizing its implementation and assessing its generalizability.  `sources=[6, 7]`

**Tags**: visual_biases, keyword_explanations, bias_detection

**Type**: application

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 148778 — Surprises in Proper Positive-Only Learning

- Track: Main Track · Type: Oral · Area: (blank)
- Support: one-liner 0.8768 · summary [0.922, 0.9834, 0.6302, 0.8085]

**Abstract sentences**

0. Binary classification from positive-only samples is a variant of PAC learning in which the learner receives i.i.d. samples from the positive region of an unknown target concept, but is evaluated under the original distribution (which places mass on both positive and negative regions).
1. This model dates back to (Natarajan, 1987, STOC), and the characterization of improper learning is well-known – it even appears in textbooks (Kearns and Vazirani, 1994, Exercise 3.7).
2. The characterization of *proper* positive-only learning, however, has long remained open.
3. In this work, we revisit and settle this question: a concept class is properly learnable from positive-only samples if and only if it has finite VC dimension and satisfies a new combinatorial condition, which we call uniform exterior separability.
4. Together with several separation results, this characterization reveals a surprisingly rich landscape that differs sharply from standard PAC learning: proper and improper learning are separated, randomized and deterministic proper learning are separated, there are classes for which *no* ERM is a learner, and finite VC dimension does not suffice even for non-uniform learning.
5. Along the way, we introduce new combinatorial dimensions that we believe can be of broader interest in learning theory.

**One-liner**

A concept class is properly learnable from positive-only samples if and only if it has finite VC dimension and satisfies uniform exterior separability.

**Plain summary**

- Binary classification from positive-only samples is a variant of PAC learning.  `sources=[0]`
- The characterization of proper positive-only learning has long remained open.  `sources=[2]`
- The paper settles this question by introducing a new combinatorial condition.  `sources=[3]`
- The characterization reveals a surprisingly rich landscape in learning theory.  `sources=[4]`

**Tags**: positive-only, learning, separability

**Type**: theory

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 148297 — How Much Must a Private Mempool Hide? Exact Leakage Thresholds for Sandwich Attacks

- Track: Main Track · Type: Poster · Area: Theory->Game Theory
- Support: one-liner 0.7266 · summary [0.8587, 0.6207, 0.8153]

**Abstract sentences**

0. Private and encrypted mempools hide pending transactions to stop sandwich attacks and other forms of maximal extractable value (MEV), but what they hide is rarely everything: a transaction’s pair, direction, and a coarse range for its size can still leak.
1. How much leakage makes sandwiching pay?
2. We answer exactly for a fee-free constant-product automated market maker, the pricing rule behind Uniswap v2.
3. Traders observe an interval containing the victim’s size and bid in a first-price auction for the right to sandwich it, and the winning front-run must keep the victim’s trade executable at every size in the interval.
4. The answer turns on the smallest size consistent with the leak.
5. It alone determines the feasible front-runs, the largest feasible front-run is optimal for pointwise, expected, and worst-case profit alike, and the guaranteed profit has a closed form.
6. When execution is costly, a privacy layer that wants to rule out sandwiches profitable at every consistent size may therefore reveal anything about the size except a lower bound above an explicit threshold; the upper end of the range is irrelevant.
7. With two or more symmetric traders, every pure-strategy perfect Bayesian equilibrium of the auction hands the entire expected net rent to the auctioneer.
8. If the direction is hidden too, no non-contingent first leg front-runs both possible directions, while post-trade arbitrage can survive even perfect pre-trade hiding.

**One-liner**

How much leakage makes sandwiching pay in a fee-free constant-product automated market maker?

**Plain summary**

- Private mempools hide pending transactions to prevent sandwich attacks.  `sources=[0]`
- The amount of leakage that makes sandwiching profitable is exactly determined.  `sources=[4]`
- The largest feasible front-run is optimal for profit in various scenarios.  `sources=[5, 6]`

**Tags**: sandwich attacks, mempool, leakage

**Type**: theory

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 149029 — Self-Rewarded Multimodal Coherent Reasoning Across Diverse Visual Domains

- Track: Main Track · Type: Spotlight · Area: Computer Vision->Vision Models & Multimodal
- Support: one-liner 0.8277 · summary [0.8835, 0.7081, 0.7576]

**Abstract sentences**

0. Multimodal LLMs often produce fluent yet unreliable reasoning, exhibiting weak step-to-step coherence and insufficient visual grounding, largely because existing alignment approaches supervise only the final answer while ignoring the reliability of the intermediate reasoning process.
1. We introduce SR-MCR, a lightweight and label-free framework that aligns reasoning by exploiting intrinsic process signals derived directly from model outputs.
2. Five self-referential cues—semantic alignment, lexical fidelity, non-redundancy, visual grounding, and step consistency—are integrated into a normalized, reliability-weighted reward that provides fine-grained process-level guidance.
3. A critic-free GRPO objective, enhanced with a confidence-aware cooling mechanism, further stabilizes training and suppresses trivial or overly confident generations.
4. Built on Qwen2.5-VL, SR-MCR improves both answer accuracy and reasoning coherence across a broad set of visual benchmarks; among open-source models of comparable size, SR-MCR-7B achieves state-of-the-art performance with an average accuracy of 81.4%.
5. Ablation studies confirm the independent contributions of each reward term and the cooling module.

**One-liner**

Introducing SR-MCR, a framework that aligns reasoning by exploiting intrinsic process signals from model outputs.

**Plain summary**

- Multimodal LLMs often produce unreliable reasoning.  `sources=[0]`
- SR-MCR provides fine-grained process-level guidance.  `sources=[2]`
- The framework improves answer accuracy and reasoning coherence.  `sources=[4]`

**Tags**: multimodal, reasoning, coherence

**Type**: method

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 140002 — The Dead Salmons of AI Interpretability

- Track: Position Papers · Type: Oral · Area: Social Aspects->Accountability, Transparency and Interpretability
- Support: one-liner 0.8473 · summary [0.915, 0.7552, 0.8998, 0.8889]

**Abstract sentences**

0. In a striking neuroscience study, the authors placed a dead salmon in an MRI scanner and showed it images of humans in social situations.
1. Astonishingly, standard analyses of the time reported brain regions \textit{predictive} of social emotions.
2. The explanation, of course, was not supernatural cognition but a cautionary tale about misapplied statistical inference.
3. In AI interpretability, reports of similar ``dead salmon'' artifacts abound: feature attribution, probing, sparse auto-encoding, and even causal analyses can produce plausible-looking explanations for randomly initialized neural networks.
4. Upon inspection of this phenomenon our position is to argue for a pragmatic \textbf{statistical--causal reframing}: explanations of computational systems should be treated as parameters of a (statistical) model, inferred from computational traces.
5. This perspective goes beyond simply measuring statistical variability of explanations due to finite sampling of input data; interpretability methods become statistical estimators, and findings should be tested against explicit and meaningful \textbf{alternative computational hypotheses}, with uncertainty quantified with respect to the postulated statistical model.
6. It also highlights important theoretical issues, such as the identifiability of common interpretability queries, which we argue is critical to understand the field’s susceptibility to false discoveries, poor generalizability, and high variance.

**One-liner**

Explain AI interpretability by treating explanations as parameters of a statistical model inferred from computational traces.

**Plain summary**

- AI interpretability methods can produce plausible explanations for randomly initialized neural networks.  `sources=[3]`
- These explanations should be treated as parameters of a statistical model.  `sources=[4]`
- Interpretability methods become statistical estimators that should be tested against alternative computational hypotheses.  `sources=[5]`
- The field's susceptibility to false discoveries and poor generalizability is critical to understand.  `sources=[6]`

**Tags**: ai, interpretability, statistics

**Type**: theory

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 140000 — Risks Make LLM Productivity Frontier Doubly Jagged

- Track: Position Papers · Type: Poster · Area: Social Aspects->Trustworthy Machine Learning
- Support: one-liner 0.7616 · summary [0.933, 0.7198, 0.9456, 0.7971]

**Abstract sentences**

0. This position paper argues that the current frontier of expert-LLM collaboration is doubly jagged: It is uneven due to not only jagged AI capabilities but also jagged AI risks.
1. As LLM systems improve, incompetence-driven risks (e.g., misinformation) may decline, but adversarial risks can persist or even increase, leading to the likely persistence of a jagged risk–reward frontier.
2. To demonstrate double jaggedness, we introduce the first occupation-level quantification of risk-aware productivity gains for expert–LLM collaboration over a realistic task distribution, using standard O\*NET Computer occupation tasks.
3. For each task, we leverage six frontier models (e.g., GPT-5, Claude Opus) to produce structured risk–reward ratings and 6 human experts to verify a subset for reliability, achieving high agreement.
4. Risk captures the possible increase in individual, organizational, or societal harm from employing LLMs.
5. Reward captures possible productivity gains, i.e., time/cost savings at a fixed quality target after accounting for expert oversight to detect and mitigate risks.
6. We aggregate task-level ratings into occupation-level scores.
7. Our analysis shows that risk varies more than reward, yielding vast differences in risk–reward tradeoff: In safety-critical roles (e.g., Information Security Engineers), gains are offset by risk, whereas in less safety-critical roles (e.g., Web Developers), gains often substantially exceed risks.
8. At the task-level, we identify high-reward and medium-risk tasks as the “sweet spot” for expert-LLM collaboration.
9. This is consistent with real-world deployment where the majority of Claude conversations assigned to O\*NET tasks (Anthropic Economic Index) are high-reward and medium-risk, while high-risk tasks remain minimally represented.

**One-liner**

LLM productivity frontier is doubly jagged due to jagged AI capabilities and risks.

**Plain summary**

- The current frontier of expert-LLM collaboration is uneven due to jagged AI capabilities and risks.  `sources=[0]`
- Risk-aware productivity gains for expert-LLM collaboration vary more than gains.  `sources=[7]`
- High-reward and medium-risk tasks are the "sweet spot" for expert-LLM collaboration.  `sources=[8]`
- Real-world deployment shows high-reward and medium-risk tasks are common.  `sources=[9]`

**Tags**: jagged frontier, llm risks, productivity

**Type**: position

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 139993 — Think about how AIs think about themselves

- Track: Position Papers · Type: Spotlight · Area: Social Aspects->Fairness, Equity, Justice and Safety
- Support: one-liner 0.6955 · summary [0.8871, 0.722, 0.7461, 0.6187]

**Abstract sentences**

0. Many assumptions that underpin human concepts of identity do not hold for machine minds that can be copied, edited, or simulated.
1. This position paper argues that there are multiple coherent ways that AIs could conceive of themselves -- for example, different boundaries of selfhood (e.g. instance, model, persona) -- and that these imply different incentives, risks, and cooperation norms.
2. Through training data, interfaces, and institutional affordances, we are already setting precedents that will partially determine which identity equilibria become reflectively stable.
3. This paper argues that we must be more proactive and thoughtful about the consequences -- in particular, we recommend treating affordances as identity-shaping choices, paying attention to the emergent consequences of individual identities at scale, and helping AIs develop coherent, cooperative self-conceptions.

**One-liner**

AIs may conceive of themselves in multiple ways, implying different incentives and cooperation norms.

**Plain summary**

- AIs may have different concepts of selfhood.  `sources=[0, 1]`
- These concepts shape incentives and cooperation norms.  `sources=[1]`
- Our choices about AIs' identities have consequences.  `sources=[2, 3]`
- We need to be more thoughtful about these consequences.  `sources=[3]`

**Tags**: ai, identity, self-conception

**Type**: position

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---

## 137826 — The Voice-Native Classroom: Multilingual AI Co-Teachers for Global ML Education

- Track: Bridging the Future · Type: Poster · Area: (blank)
- Support: one-liner 0.8239 · summary [0.9355, 0.6296, 0.6425, 0.8219]

**Abstract sentences**

0. Most AI tutoring tools ask students to type, which is a barrier for learners working in a second language.
1. This project builds a voice-native AI co-teacher that converses with students in their own language, and is available at any time of the day.
2. Already piloted in a live university course since September 2025, the approach will now scale to reach more than 1,000 students across 50+ countries through Neapolis University in Cyprus and DataTalks.Club, a Berlin-based online community of 80,000 learners – with no tuition and no language barrier standing between students and rigorous ML education.

**One-liner**

A voice-native AI co-teacher is built to converse with students in their own language, available at any time.

**Plain summary**

- The project builds a voice-native AI co-teacher.  `sources=[0, 1]`
- The approach is piloted in a live university course.  `sources=[1]`
- The project will scale to reach more students globally.  `sources=[2]`
- The AI co-teacher is available at any time.  `sources=[1]`

**Tags**: multilingual, ai, education

**Type**: application

**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check

---
