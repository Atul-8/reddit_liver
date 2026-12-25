# LLMs Reproduce Human Purchase Intent via Semantic Similarity Elicitation of Likert Ratings

Benjamin F. Maier<sup>∗</sup> ben.maier@pymc-labs.com PyMC Labs 

Nina Rismal nina.rismal@pymc-labs.com PyMC Labs 

Robbie Dow robbie_dow@colpal.com Colgate-Palmolive Company New York, NY, USA 

Ulf Aslak ulf.aslak@pymc-labs.com PyMC Labs 

Kemble Fletcher kemble.fletcher@pymc-labs.com PyMC Labs 

Kli Pappas<sup>∗</sup> kli_pappas@colpal.com Colgate-Palmolive Company New York, NY, USA 

Luca Fiaschi luca.fiaschi@pymc-labs.com PyMC Labs 

Christian C. Luhmann christian.luhmann@pymc-labs.com PyMC Labs 

Thomas V. Wiecki thomas.wiecki@pymc-labs.com PyMC Labs 

## Abstract

Consumer research costs companies billions annually yet sufers from panel biases and limited scale. Large language models (LLMs) ofer an alternative by simulating synthetic consumers, but produce unrealistic response distributions when asked directly for numeri cal ratings. We present semantic similarity rating (SSR), a method that elicits textual responses from LLMs and maps these to Likert distributions using embedding similarity to reference statements. Testing on an extensive dataset comprising 57 personal care prod uct surveys conducted by a leading corporation in that market (9,300 human responses), SSR achieves 90% of human test–retest reliability while maintaining realistic response distributions (KS similarity > 0.85). Additionally, these synthetic respondents provide rich qualitative feedback explaining their ratings. This framework enables scalable consumer research simulations while preserving traditional survey metrics and interpretability. 

## CCS Concepts

• Applied computing → Marketing; • Computing methodolo gies → Natural language generation. 

## Keywords

Purchase Intent, Synthetic Consumers, Synthetic Focus Groups, NLP, LLMs 

## 1 Introduction

Established consumer research plays a central role in guiding corporations’ product development decisions [1–3], costing them billions of U.S. dollars globally every year [3]. Before investing in costly pro duction and launch activities, companies routinely evaluate product concepts by surveying representative consumer panels. The most consequential question in such studies typically concerns purchase intent (PI), i.e., the likelihood that a respondent would buy the prod uct if available [4–6]. Standard practice is to elicit purchase intent on a Likert scale, usually ranging from 1 (e.g., “definitely not”) to 5 (e.g., “definitely yes”) [7]. While widely used, this method faces well-known limitations: responses may be distorted by satisficing, acquiescence, and positivity biases, among other factors [8, 9]. Thus, traditional consumer panels often provide noisy measurements of demand, despite the considerable resources invested. 

Recent advances in LLMs raise the possibility of augmenting or partially replacing human survey panels with synthetic consumers. By conditioning LLMs on demographic or attitudinal personas and exposing them to the same survey instruments, researchers have begun exploring whether such synthetic samples can recover human-like patterns of response. This line of work has expanded rapidly across disciplines, including market research, political science, psychology, and consumer behavior [10–15]. Taken together, this literature establishes the prominence of LLM-based synthetic samples while also underscoring challenges regarding their reliability. 

One recurring challenge is the direct elicitation of Likert-scale responses. When asked to provide numerical ratings, LLMs tend to produce distributions that are overly narrow, systematically skewed, or otherwise inconsistent with human survey data [13– 15]. This raises the question of whether such shortcomings reflect fundamental limits of LLMs as survey respondents, or simply the elicitation methods used. 

In this paper, we argue for the latter. We show that the problem lies not in the use of LLMs themselves, but in directly requesting Likert-scale outputs. Instead, we propose to use textual elicitation followed by semantic-similarity rating (SSR): LLMs generate freetext statements of purchase intent, which are then projected onto a 5-point (5pt) Likert scale by computing the cosine similarity of embeddings with those of predefined anchor statements. This approach draws on established methods in NLP (semantic similarity mapping) [16] and survey methodology (anchoring vignettes) [17], but to our knowledge has not been applied in the context of LLMs as survey respondents. 

Using 57 consumer research surveys on personal care product concepts conducted by a leading corporation in that market, each with 150–400 human participants, we demonstrate that SSR closely replicates real survey outcomes. Specifically, it recovers both (1) the panel-level response distributions and (2) the relative ranking of product concepts by mean purchase intent. To quantify the latter, we introduce correlation attainment herein which is inspired by human test–retest reliability experiments and measures correlation between synthetic and real data in terms of its maximum achievable value. Moreover, we demonstrate that these results are only achieved when LLMs are prompted to consider demographic attributes of a person they are being asked to impersonate. We find that the LLMs’ response behavior with regard to age and in come level, in particular, mirrors actual humans’ response behavior relatively well. As a byproduct of SSR, feedback on product concepts can be leveraged for qualitative analyses and further concept development. 

These results suggest that, when paired with appropriate elicitation methods, LLMs can serve as valid synthetic consumers for concept testing. 

## 2 Related Works

Several studies using LLMs as synthetic survey respondents rely on direct numeric elicitation. For example, models are asked to fill in Likert scales [15] or provide “feeling thermometer” scores [13]. Oth ers adapt this approach to discrete-choice tasks, such as conjoint style willingness-to-pay estimation [11] or behavioral games [18]. A consistent limitation is that response distributions are too nar row: models regress to “typical” answers, showing far less variance than human data and producing unrealistically confident estimates [13, 18]. 

A smaller line of work explores textual responses that are subse quently mapped onto numbers. One study uses elicitation of open completions (“[Brand] is similar to...”) and converts those into similarity scores by counting elicited brand completions [10]. Another trains “Doppelgänger $\mathrm { L L M s } ^ { \mathrm { * } }$ on individual utterances, generating free-text survey answers that are then aligned with structured cat egories [19]. While such pipelines acknowledge the ambiguity of open-ended responses, they ultimately reduce them back to single numbers. 

Another focus of some studies is demographic conditioning, where prompts embed socio-demographic backstories. One study shows that this improves the alignment of synthetic subgroup responses with human benchmarks [12], and another demonstrates similar efects with political personas [13]. Conditioning increases validity but does not overcome the fundamental issue of narrow distributions. 

Some work uses fine-tuning with survey data to make LLMs more human-like [11, 12, 19]. But a large share of the literature, including refs. [10, 13, 18, 20], stays with zero-shot elicitation or prompt engineering. 

## 3 Methods

This section provides a brief overview of the methods employed in this paper. See App. A for a detailed explanation. 

## 3.1 Data

We analyze 57 consumer research surveys on personal care product concepts conducted by a leading corporation in that market using a digital consumer research platform (see App. A.1). Each survey involved 150–400 unique U.S. participants (� = 9,300 in total), with core demographic markers such as age, gender, and location available for most respondents, and income and ethnicity for fewer. 

Surveys asked participants to evaluate a concept and rate their purchase intent on a 5pt Likert scale. Mean purchase intent is skewed towards positive values and narrowly distributed with mean 4.0 and standard deviation 0.1 across all surveys. 

## 3.2 Definitions

Following the definitions in App. A.2, each survey � is associated with a product concept and a set of consumers $c \in C _ { s } ,$ who each provide a Likert rating $r _ { c } \in \{ 1 , . . . , 5 \}$ marking their purchase intent. Per survey, these form empirical response distributions and mean purchase intent $\mathrm { P I } _ { s }$ . We define synthetic consumers $c ^ { \prime }$ as LLMs impersonating human respondents � given their demographic attributes. Unlike real consumers, their responses may be full prob ability distributions $p _ { c ^ { \prime } } ( r )$ . Throughout, we denote human data by superscript � and synthetic data by �. 

## 3.3 Success Metrics

We evaluate synthetic panels using two main criteria (see App. A.3 for more detail): 

Distributional Similarity. We measure per-survey similarity between synthetic and real purchase intent distributions via Kolmogorov–Smirnov (KS) similarity, i.e. KS si $\mathrm { m } _ { s } ^ { x y } = 1 - \mathrm { K S } \mathrm { d i s t } _ { s } ^ { x y }$ because it respects the ordinality of the scale. For each experiment, we then report the mean KS similarity $K ^ { x y } = \operatorname { E } [ \operatorname { K S } \sin _ { s } ^ { x y } ]$ over all 57 surveys. 

Relative Concept Appeal and Correlation Attainment. We compute Pearson correlations between mean purchase intents of real and synthetic surveys $R ^ { x y } = \mathrm { c o r r } [ \mathrm { P I } ^ { x } , \mathrm { P I } ^ { y } ]$ to quantify how well synthetic consumers recover relative concept appeal. Because correlation is upper bounded by noisy human data with a narrow $\mathrm { P I } _ { s }$ distribution, we measure success across all 57 surveys in terms ofthe maximum attainable correlation, akin to test–retest reliability. For every experiment, we estimate this ceiling by simulating 2,000 test–retest scenarios, splitting each survey into two equally-sized cohorts for each scenario: test and control. Then, the maximum attainable correlation is given by $R ^ { x x }$ between test and control cohorts. Correlation attainment is then quantified as $\rho = \operatorname { E } \left[ R ^ { x y } \right] / \operatorname { E } \left[ R ^ { x x } \right]$ where $R ^ { x y }$ is the correlation between mean purchase intents of the test cohorts and equally-sized random samples of the corresponding synthetic surveys, respectively. 

## 3.4 Synthetic Response Generation

Synthetic consumers were instantiated by prompting LLMs with demographic attributes and a product concept (App. A.4). If not stated otherwise we used the full concept image as a stimulus. We evaluated three response strategies (see Fig. 1A): 

Direct Likert rating (DLR). LLMs reply with a single integer 1, 2, 3, 4, or 5. 

Follow-up Likert rating (FLR). LLMs first generate a short free-text purchase intent statement, which is then mapped to a Likert score by a new instance of the same model which, this time, received a system prompt to act as a “Likert rating expert.” In this system prompt, we included examples of what kind of statements can lead to which rating. 

Semantic similarity rating (SSR). The same free-text responses are embedded and compared to reference statements for each point on the Likert scale, yielding a response probability mass function (pmf) with single probability values being proportional to the cosine similarity between the response and the corresponding reference statement (see Fig. 1B). Experiments reported in the main text used pmfs that were averaged over six diferent statement sets for every response (see App. C.1). Embedding vectors were retrieved using OpenAI’s model “text-embedding-3-small.” 


A


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/dcfc193dba7900244eb12f5e43c0bdc8e0b8b9bd8abf4ce2bcef5d02a8323b2b.jpg)



B Semantic-similarity rating (SSR) Response-likelihood mapping


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7488635fec5cce284b87dad1badb688180efe87b00457b748b3dc4971c93091d.jpg)



Figure 1: Diferent response generation procedures and SSR response-likelihood mapping. (A) A synthetic consumer is constructed by instructing an LLM to impersonate a consumer with certain demographic properties and show them a product concept as an image containing a description and possibly concept art (see App. B). The synthetic consumer is then asked about their purchase intent. (1) In the direct Likert-rating approach, the LLM’s response is restricted to one of 1, 2, 3, 4, or 5. (2) Alternatively, we let the LLM write a brief textual response about their PI. Subsequently, we prompt the same model to be a Likert-rating “expert” and map the textual response to an integer between 1 and 5. (3) Because textual responses can result in varied ratings on the 5pt Likert scale, we introduce the semantic similarity rating method. We retrieve the embedding vector for the textual response from a corresponding model, compare it to five reference response embedding vectors and construct a response distribution on the Likert scale. (B) In an embedding space, the synthetic response will have a certain angular distance to any other statement. We construct a reference set of five rating responses, each corresponding to an integer on the Likert scale. Then, the response likelihood of any integer is set to be proportional to the cosine similarity between the synthetic response vector and the corresponding reference response vector.


We used two models (GPT-4o and Gemini-2.0-flash, “Gem-2f” in the following) and ran experiments with $T _ { \mathrm { L L M } } = 0 . 5$ and $T _ { \mathrm { L L M } } =$ 1.5. As there was little variation between experiments at diferent temperatures, we only report results for $T _ { \mathrm { L L M } } = 0 . 5$ in the main text. 

## 4 Results

## 4.1 Direct Likert Ratings

To establish a baseline for comparison, we first tested the perfor mance of asking synthetic consumers for a Likert rating directly, using full information on demographic attributes. Both LLMs yielded a correlation attainment ofabout $\rho = 8 0 \%$ (cf. Fig. 2A.i and Fig. 6A.i). At the same time, distributional similarity was poor with a mean similarity of $K ^ { x y } = 0 . 2 \epsilon$ 6 for GPT-4o and $K ^ { x y } = 0 . 3 9$ for Gem-2f (cf. Figs. 2B, 3, 6B, 3, and $^ { 1 3 - 1 6 ) }$ . Upon detailed inspection of the Likert response distributions, models typically replied with response $^ { \ast } 3 \cdot$ i.e. $\mathrm { ~ a ~ } ^ { \ast } s { \mathrm { a f e } } ^ { \ast }$ regression to the center of the scale (cf. Figs 9–12). The comparably high correlation with real data was therefore purely a result of occasional responses $\mathbf { \epsilon } ^ { \mathfrak { s } } 2 \mathbf { \epsilon } ^ { \mathfrak { s } }$ and $^ { 6 } 4 \cdot$ Almost never did the models reply with ‘1’ or ‘5’. In contrast, the most responses in the real data were values $^ { \circ } { 4 } ^ { \circ }$ and $^ { \circ } 5 \cdot$ Subsequent attempts to nudge models to explore the upper extremes of the distribution via system prompt modification lead to slightly higher distributional similarities while decreasing correlation in mean purchase intent, however. I.e. models then “over-corrected” in the direction of distributional similarity to real data, resulting in a loss of signal in product rank ing, which subverts the overall goal of obtaining useful information about consumer purchase intent. 

## 4.2 Textual Elicitation with FLR and SSR

Letting LLMs respond freely and using the generated responses to obtain Likert ratings yields correlation attainment values of $\dot { \rho } = 8 5 \%$ for GPT-4o (see Fig. 2A.ii) and $\rho = 9 0 \%$ for Gem-2f (see Fig. 6A.ii). With GPT-4o consumers, FLRs achieve slightly lower correlation attainment than SSRs with $\rho = 9 0 \%$ (see Fig. 2A.iii). With Gem-2f, both methods reach similar values (see Fig. 6A.iii). For the SSR method, distributional similarity markedly increased compared to the naive DLR approach, with $K ^ { x y } = 0 . 8 8$ for GPT-4o (see Fig. 3) and $K ^ { x y } = 0 . 8$ for Gem-2f (see Fig. 7). FLRs yield improved distributions compared to DLRs, but fall behind distributional similarity values reached by SSRs, $( K ^ { x y } = 0 . 7 2$ for GPT-4o and $K ^ { x y } = 0 . 5 9$ for Gem-2f, respectively, see Figs. 3 and 7). For this rating method, we found that equipping the system prompt with explicit examples of what kind of sentiments may lead to which rating on the Likert scale was necessary to avoid the narrow distributions observed with the DLR approach. 

Generally, the synthetic mean purchase intents are far more spread out than the real mean purchase intents: When a product is less attractive, LLMs tend to rate them lower than their human counter parts, on average. For detailed results, see Figs. 17–22 and Tab. 1. 

## 4.3 Influence of Demographics and Concept Properties

Furthermore, we are interested to find out which other aspects of the real survey data are mirrored by synthetic consumers (SCs). To this end, we measure mean purchase intent across all products, stratified by demographics and product features and present the results in Fig. 4. 

Mean purchase intent follows a concave behavior with regards to age: both younger and older participants tended to rate their purchase intent lower than middle-aged age cohorts. This behavior is mirrored by synthetic consumers based on $\mathrm { G P T - 4 o . }$ For Gem-2f, younger synthetic consumers reported lower purchase intent. Older consumers, however, reported similar purchase intent as their middle-aged counter parts (see Fig. 4A). 

In the real surveys, consumers had to rate their income level according to one of six reference statements. Here, statements 1 through 4 all suggested budgetary problems. Hence, it is unsurprising that only for statements 5 and “Null” (i.e. “None of these”) there is a marked increase in purchase intent. This behavior is replicated both by GPT-4o and Gem-2f (see Fig. 4B): Personas prompted to have budgetary problems responded with lower purchase intent. GPT-4o reacted very sensitively to being prompted with income level 2, potentially due to the statement’s drastic wording of being “in danger.” 

Both humans and SCs rated “Cat. $\mathrm { I V } ^ { \dag }$ products consistently high and those from “Cat. I” consistently the lowest (see Fig. 4C). Moreover, humans and SCs alike reacted negatively to concepts developed by “Source $\boldsymbol { \mathrm { B } } ^ { \flat }$ (see Fig. 4D). Regarding a product’s price segment, SCs replicated human behavior rather well once again, rating products from ‘Tier $_ 3 { ^ \circ }$ and ‘Tier $_ 4 \cdot$ more positively and ‘Tier 1’ lowest (see Fig. 4E). 

SCs replicated the response behavior less well for gender and dwelling region (see Fig. 8). However, mean purchase intent is not being influenced strongly by those features for neither real nor any of the synthetic surveys. 

To explore how well models leveraged the information contained in demographic attributes to arrive at the results above, we ran an additional experiment using Gem-2f and an SC system prompt that left out all demographic features. Surprisingly, this resulted in survey distributions that were very close to the real distributions, with consistently high purchase intent of $\cdot \cdot _ { 4 } \cdot $ and $^ { \circ } 5 ^ { \circ }$ and a mean distribution similarity of $K ^ { x y } = 0 . 9 1$ (see Figs. 29–31). Moreover, we even obtained the same mean and standard deviation as the real data for purchase intent across all surveys $\operatorname { E } [ \operatorname { P I } ] = 4 . 0 \pm 0 . 1 . \operatorname { A t }$ the same time, for the best reference set, correlation attainment only reached $\rho = 5 0 \%$ compared to $\rho = 9 2 \%$ for Gem-2f SCs prompted with demographic markers, which suggests that if LLMs are not prompted with a detailed enough persona they will rate products more positively in general and will not leverage the actual information in the product concepts enough to produce a meaningful signal. We obtained similar results in further experiments for both models (see Figs. 23–28). 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/2d7d877c25fb156f415936f63fb71c8a19376b007b0d8b161100bd48b82021ad.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a53577536a1a6aad28191b0c589bb725cb5a80747f66ce984a52c22f02b6840a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a27b4cd18d6cb30be13bee22758debc7c8760c696addb3ee2ee16c6cb253d459.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/097c67b68c4b32d4cc0041e3fd253decac7bf63dc054a117f0879d1701c05ea2.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/830bc90178d4fc1f3eb0f8997c381e23dfdc8d8aa2f6b9887bc2444bf4be481c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/6d3d3bdb272be21b7e4ba602bcb0d5bdc4ac7e8a8146109023c300b89442b5d8.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/b168a4a8add4f15c7beb35fa94615b3e7a4f59c9e98871ca85d795ae8d0f4c9b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d7fe50973c81014a357e11cabb886be942059c96f39e90ebce36a9a5c456ac08.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3eeff948ead8ffe5ba9f78d53c25fba82889445db16e791ab0c0ccf170aa8999.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f8adede8dd767bbb3357e83536ec87ca88e54b527074f47e5fe65990903f28eb.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3888f861b61ac6522eddcab6bb3ec57aeee3b03ecf82fc716114aaf638ed45ab.jpg)



Figure 2: Comparison of real and synthetic surveys based on GPT-4o with $T _ { \mathrm { L L M } } = 0 . 5 .$ (A) Mean purchase intent comparison for (A.i) Direct likert ratings (DLRs), (A.ii) textual elicitation with follow-up Likert ratings (FLRs) and (A.iii) semantic similarity ratings (SSRs). (B) Eight example survey response distributions for real surveys and the corresponding synthetic surveys based on DLR, FLR, and SSR, respectively.


## 4.4 Additional Results

While the SSR method is of quantitative nature, the underlying freetext responses make it possible to obtain qualitative feedback on product concepts. Comparing textual responses by humans to those generated by LLMs, we find that the latter are far richer in informa tion, highlight positive features, and raise explicit concerns about less likable product properties. SCs may thereby enrich product research beyond quantitative analyses (see App. E). 

To test how the SSR method would perform for indicators other than purchase intent, we ran a single experiment for the question “How relevant was the concept?” which was posed to the same hu man participants within each survey. Taking the average over three new reference sets that were constructed as Likert-scale anchors for this question, we found that the synthetic responses by Gem-2f achieved a correlation attainment $\rho = 8 2 \%$ for SSR and $\rho = 9 1 \%$ for FLRs (cf. Fig. 35). At the same time, the synthetic survey distributions achieved similarity values of $K ^ { x y } = 0 . 8 1$ for SSR $K ^ { x y } = 0 . 6 2$ for FLRs (cf. Figs. 33-34), demonstrating the method’s potential for generalization. 

We further wanted to test how much information the LLMs actually leverage from the product concept beyond coarse-grained features such as demographics and product properties. To this end, we trained 300 LightGBM classifiers on one random half of the studies each and analyzed predicted responses for the other half (see App. D). LightGBM, despite being trained on in-sample data, achieved a correlation attainment of only $\rho = 6 5 \% ,$ compared to $\rho = 8 3 \%$ for FLRs and $\rho = 8 8 \%$ for SSRs. Regarding distributional similarity, LightGBM outperformed FLRs with $K ^ { x y } = 0$ .80 versus $K ^ { x y } = 0 . 7 2$ . However, SSR distributions were still closer to the real survey results with $K ^ { x y } = 0 . 8 8$ , highlighting that zero-shot LLM elicitation—which requires no access to training data from the surveys—synthesizes human responses more efectively than a supervised ML model that does. 

To see how a more parsimonious setup would perform, we repeated most of the experiments and replaced the image stimulus with a text stimulus that contained only the product description. We find that doing so mildly reduces the performance for most experiments. Success metrics for all experiments can be found in Tab. 1. 

## 5 Discussion and Conclusion

Our results show that LLM-based synthetic consumers can reproduce core outcomes of traditional consumer concept testing with surprising fidelity. In particular, the semantic similarity rating (SSR) approach yields both realistic distributions of Likert responses and robust product rankings that attain over 90% of the maximum correlation with human data, based on test–retest reliability. These findings suggest that many of the shortcomings of prior attempts at using LLMs as survey respondents—such as skewed distributions, over-positivity, or regression-to-the-mean—are not intrinsic limitations of LLMs, but rather artifacts of how responses were elicited. By shifting from direct elicitation of Likert responses to textual elicitation and SSR, we resolve many of these artifacts and unlock richer, more interpretable data. 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/271498eaa1a62279fb405d228d36b274be9c498cb30edf3e0703a44b1ce684c0.jpg)



Figure 3: Comparison of purchase intent distribution similar ity between real and synthetic surveys based on GPT-4o with $T _ { \mathrm { L L M } } = 0 . 5$ for direct Likert ratings (DLRs), textual elicitation with follow-up Likert ratings (FLRs) and semantic similarity ratings (SSRs).


Importantly, no training data or fine-tuning on consumer responses was required. This makes the method widely applicable and inexpensive compared to training or calibration-heavy alter natives. The SSR approach functions as a plug-and-play tool: it translates free-text responses into Likert distributions in a transparent, interpretable way, preserving comparability with canonic survey-based consumer research while also capturing the nuance of unconstrained responses. 

A key advantage of this approach is the retention of qualitative information. Whereas human Likert ratings are often accompanied by minimal free-text justifications, LLM-based synthetic consumers readily provide detailed rationales that explain why a product might be attractive or unattractive. These rationales can be mined for themes, objections, or value propositions in ways that raw Likert scores cannot. Moreover, we observe that synthetic responses appear less prone to the positivity bias common in human surveys, producing a wider spread of purchase intent. This broader dynamic range may provide companies with more discriminative signals when evaluating early-stage concepts. 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/ea779a2f3876f420f825ad6b1386b82aa0864f632b6bba6f6e0898896a27ccf0.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/87aad4c9d6385aa6c6c32b2b5537047fa0698fe9da7da6b49b6a1f1d64b45c5b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/144544f6a7395c932947bdcf80fcab31e6797d2831bac93fe7d40eb90e2de062.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0c4af11af01060763f5e6192ad8cd96f730bf3da1a36948dbbc0069990c99177.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1f0e51be6967eefc45a3e50c4ecb98e7f7d22b0c41bd206dc5055defa591654f.jpg)



Figure 4: Mean purchase intent stratified by five demographic and product features (shown are results from the SSR method for both GPT-4o and Gem-2f). Error bars represent standard errors.


While promising, the method is not without limitations. SSR relies on carefully designed reference statements, and our results show that diferent anchor sets can lead to slightly diferent map pings. Averaging across sets mitigates this issue, but future work could optimize reference statements iteratively, or even generate them dynamically with LLMs to maximize alignment with human data. Note that the reference sets created herein were manually optimized for the 57 surveys subject to this study, which means it remains elusive how well they would perform for other surveys. Another limitation concerns demographics: although LLMs cap tured some demographic patterns (e.g., age and income) quite well, others (e.g., gender, region, ethnicity) were not consistently repli cated. This suggests that while persona conditioning does influence synthetic responses, it cannot yet be treated as a reliable proxy for all subpopulations. Researchers must therefore use caution when interpreting subgroup analyses from synthetic panels. 

More fundamentally, the usefulness of SSR is bounded by the knowledge domains represented in the LLM’s training data. LLMs are known to hallucinate when asked about unfamiliar topics, and SSR does not eliminate this risk. The reason our approach succeeds in oral care products, and even reflects demographic condition ing, is likely that the model has been exposed to abundant human discussions of these categories in its training corpus (e.g., online fo rums and consumer reviews). For domains where such background knowledge is sparse or absent, SSR will not conjure valid consumer preferences. Thus, it is important not to view synthetic surveys as universally reliable, but rather as tools whose validity depends on the alignment between training data and the survey domain. 

Additionally, SSR’s performance depends on the choice of em bedding model and similarity measure. Although cosine similarity proved efective, further benchmarking could reveal alterna tive embedding spaces (e.g., domain-specific encoders) that yield stronger alignment. Finally, while synthetic consumers reproduce human-like distributions and rankings, they cannot fully capture the real-world contingencies of purchasing behavior, such as budget constraints, cultural context, or marketing exposure. 

There are several avenues for extending this work. First, the method can be generalized to survey questions beyond purchase intent. By designing reference sets for other Likert constructs such as relevance, satisfaction, or trust we may extend the approach to larger surveys or other applications. Second, optimization strategies could improve SSR: parameters quantifying how a single response is mapped to a distribution could be tuned automatically to maximize correlation with held-out human data. Third, more sophisticated prompting strategies could be explored, such as asking LLMs to generate long free-text responses that are then summarized before mapping to Likert anchors of diferent questions at once, or multi stage pipelines in which one LLM generates responses and another critiques or calibrates them. While such methods may be more com putationally expensive, they could improve both interpretability and alignment. 

Finally, there is an open question about combining SSR with light fine-tuning approaches. Although we deliberately avoided training data here to demonstrate generality, hybrid methods where SSR is used in tandem with calibration or prompt optimization may achieve even higher fidelity. Crucially, however, SSR provides a lowcost baseline that narrows the gap between synthetic and human survey data without requiring retraining. 

If further validated, SSR-enabled synthetic consumers could substantially change how early-stage product research is conducted. Instead of commissioning large human surveys for every product idea, companies could first screen concepts synthetically, reserving human panels for the most promising candidates. This would reduce costs, accelerate iteration, and enable smaller firms to access consumer insights that were previously out of reach. At the same time, the availability of detailed synthetic rationales could complement human panels, ofering a richer understanding of consumer perceptions. 

In summary, by combining interpretability, statistical reliability, and qualitative richness, SSR addresses many of the challenges that have constrained the use of LLMs as synthetic survey respondents. While not a wholesale replacement for human research, SSR establishes a credible framework for augmenting and accelerating consumer insight generation. 

## Acknowledgments

The original manuscript was written by all authors, ChatGPT-5 was subsequently used in all sections to reformulate and condense the text. 

## References



[1] Kevin Lane Keller and Philip Kotler. Marketing Management. Pearson Education, 15th edition, 2015. 





[2] Karl T Ulrich and Steven D Eppinger. Product Design and Development. McGraw Hill Education, 6th edition, 2015. 





[3] ESOMAR. Global market research 2024, 2025. 





[4] Kevin J Clancy and Peter C Krieg. Market New Products Successfully: Using Simulated Test Markets for Accurate Forecasting. Lexington Books, 2001. 





[5] Alvin J Silk and Glen L Urban. Pre-test market evaluation of new packaged goods: A model and measurement methodology. Journal ofMarketing Research 13(2):171–191, 1976. 





[6] Linda F Jamieson and Frank M Bass. Purchase intentions and product purchase probability. Journal ofMarketing Research, 26(3):336–345, 1989. 





[7] Rensis Likert. A technique for the measurement of attitudes. Archives ofPsychology, 22(140):1–55, 1932. 





[8] Jon A Krosnick. Response strategies for coping with the cognitive demands of attitude measures in surveys. Applied Cognitive Psychology, 5(3):213–236, 1991. 





[9] Jon A Krosnick. Survey research. Annual Review ofPsychology, 50(1):537–567, 1999. 





[10] Peiyao Li, Vineet Kumar, Donald Ngwe, and Mengjie Sun. Determining the validity of large language models for automated perceptual analysis. Marketing Science, 43(2):254–266, 2024. Frontiers. 





[11] James Brand, Ayelet Israeli, and Donald Ngwe. Using LLMs for market research. Technical report, Harvard Business School Working Paper 23-062, 2024. 





[12] Lisa P. Argyle, Ethan C. Busby, Nancy Fulda, Joshua Gubler, Caden Rytting, and David Wingate. Out of one, many: Using language models to simulate human samples. Political Analysis, 31(3):337–351, 2023. 





[13] James Bisbee, Joshua D. Clinton, Cassy Dorf, Brenton Kenkel, Jennifer Larson, R. Blake Patterson, and Matthew Carlson. Synthetic replacements for human survey data? The perils of large language models. Political Analysis, 32(4):401– 416, 2024. 





[14] Christina Kaiser, Johannes Kaiser, Valentina Manewitsch, et al. Simulating human opinions with large language models: Opportunities and challenges for personalized survey data modeling. Proceedings of the 33rd ACM Conference on User Modeling, Adaptation and Personalization (UMAP ’25), 2025. 





[15] Aadesh Salecha, Molly E. Ireland, Shashanka Subrahmanya, João Sedoc, Lyle H. Ungar, and Johannes C. Eichstaedt. Large language models show human-like social desirability biases in survey responses. arXiv:2405.06058, 2024. 





[16] Wenpeng Yin, Jennifer Hay, and Dan Roth. Benchmarking zero-shot text classification: Datasets, evaluation, and entailment approach. In Proceedings ofthe 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP), pages 3914–3923. Association for Computational Linguistics, 2019. 





[17] Gary King, Christopher J.L. Murray, Joshua A. Salomon, and Ajay Tandon. Enhancing the validity and cross-cultural comparability of measurement in survey research. American Political Science Review, 98(1):191–207, 2004. 





[18] Gati V. Aher, Rosa I. Arriaga, and Adam Tauman Kalai. Using large language models to simulate multiple humans and replicate human subject studies. In Proceedings of the 40th International Conference on Machine Learning (PMLR Volume 202), pages 337–371. PMLR, 2023. 





[19] Suhyun Cho, Jaeyun Kim, and Jang Hyun Kim. LLM-based doppelgänger models: Leveraging synthetic data for human-like responses in survey simulations. IEEE Access, 12:178917–178927, 2024. 





[20] Bernard J Jansen, Soon-Gyo Jung, and Joni Salminen. Employing large language models in survey research. Natural Language Processing Journal, 4:100020, 2023. 





[21] Guolin Ke, Qi Meng, Thomas Finley, Taifeng Wang, Wei Chen, Weidong Ma, Qiwei Ye, and Tie-Yan Liu. LightGBM: a highly eficient gradient boosting decision tree. In Proceedings of the 31st International Conference on Neural Information Processing Systems, NIPS’17, page 3149–3157. Curran Associates Inc., 2017. 



## Appendix

## A Detailed Methods

## A.1 Data

We base our study on a corpus of $^ { 5 7 }$ consumer research surveys, conducted using a digital consumer research platform, supplied by a leading personal care corporation. Each survey relates to a unique hypothetical personal care product concept designed for the US market. In the dataset, a product concept is represented on a presentation slide that contains at minimum a text description and in many instances a concept image, as well. Every survey had a unique set of participants, with sizes ranging from $N _ { s } = 1 5 0$ to $N _ { s } = 4 0 0$ . In total, the corpus has 9,300 unique participants. For most of the surveys, age, gender, and location of the participants is known. To a lesser extent, income level is reported, and only nine surveys contain information on consumer ethnicity. 

While surveys prompt participants to score product concepts along various dimensions, we focus on the central question of purchase intent, often phrased as “Based on everything you’ve seen and heard, how likely are you to purchase the product?”. This response was scored on a 5pt Likert scale, requiring participants to select one of the integer numbers $i = { 1 , 2 , 3 , 4 , 5 }$ 

## A.2 Definitions

Let the corpus of all surveys be called S. A single survey $s \in S$ consists of: 

(1) $N _ { s } = | C _ { s } |$ consumers $c \in C _ { s }$ with demographic attributes $d _ { c } = \{ d _ { c , 1 } , d _ { c , 2 } , \dots , d _ { c , D } \}$ containing features such as age, gender, income, location, and ethnicity, as well as 

(2) a single product concept. 

Note that we need not formally distinguish between product concepts and surveys as each survey only relates to a single unique concept, hence � may either denote a survey or a concept depending on the context. 

Let $r _ { c }$ be the Likert scale rating response provided by a human consumer � after reviewing a product concept �, and asked about their purchase intent (since there are no consumers that repeat across surveys, we need not index the response by �). Response $r _ { c }$ may be equal to any of the integer numbers $i = { 1 , 2 , 3 , 4 , 5 }$ . Having produced a Likert scale response, each consumer $c \in C _ { s }$ of a given survey � is associated with a response probability mass function (pmf) of $p _ { c } ( i ) = \delta _ { i r _ { c } }$ , where $\delta _ { i r _ { c } }$ is the Kronecker delta function. The whole survey distribution, which aggregates responses from all consumers, is then given by: 

$$
p _ {s} (i) = \frac {1}{N _ {s}} \sum_ {c \in C _ {s}} \delta_ {i r _ {c}}\tag{1}
$$

The mean purchase intent of the concept � is then calculated as: 

$$
\mathrm{PI} _ {s} = \sum_ {i = 1} ^ {5} i p _ {s} (i).\tag{2}
$$

We describe as a synthetic consumer $\tilde { c }$ an LLM that was prompted to impersonate a human consumer with demographic attributes $\pmb { d } _ { c }$ or a subset thereof, see Section A.4. 

All of the definitions outlined above apply for synthetic consumers ${ \tilde { c } } ,$ as well, however with the important distinction that we do not restrict those to reply with single-response distributions, i.e. we do not require that the response pmf is a Kronecker delta function. Instead, a synthetic consumer response may yield an arbitrary pmf $p _ { \tilde { c } } ( i )$ on the Likert scale. As we shall see in Section A.4, this involves mapping a textual response $t _ { \tilde { c } }$ to a Likert scale rating $r _ { \tilde { c } }$ integer, or a pmf $p _ { \tilde { c } } ( i )$ 

Henceforth, we will denote real data with the superscript � and synthetic data with the superscript �. 

## A.3 Success Metrics

We define two success metrics, one to measure the distributional similarity between outcomes of synthetic and real surveys, and an other to measure the degree to which synthetic consumers replicate the concept ranking obtained from real surveys. 

Distributional Similarity. Synthetic consumer panels should replicate real consumer purchase intent distributions as accurately as possible. To this end, we define the distributional similarity between a synthetic and real survey � as the complement of the Kolmogorov Smirnov (KS) distance: 

$$
\mathrm{KS} \operatorname{sim} _ {s} ^ {x y} = 1 - \sup _ {r = 1, \dots , 5} | F _ {s} ^ {x} (r) - F _ {s} ^ {y} (r) |.\tag{3}
$$

Likert data responses are ordinal and because there is no measurable concept of distance between the integer responses, technically, the (KS) distance is an inappropriate measure. However, we find that in practice KS distance has various advantages, for instance it is simple to interpret, as the maximum distance between two CDFs which is always a number between 0 (where distributions are equal) and 1 (where distributions are entirely dissimilar). Second, the ordinality of the data is respected, i.e. it does make a strong diference whether two distributions have peaks that lie close or far away from each other. 

At times, we will compare KS similarity to distributional cosine similarity defined as 

$$
C _ {s} ^ {x y} = \frac {\pmb {p} _ {s} ^ {x} \cdot \pmb {p} _ {s} ^ {y}}{| \pmb {p} _ {s} ^ {x} | | \pmb {p} _ {s} ^ {y} |}\tag{4}
$$

which does not respect the scale’s ordinality. Here, we treat the pmf as a vector $\pmb { p } = ( p ( 1 ) , \dots , p ( 5 ) )$ . 

We denote as $K ^ { x y } = \operatorname { E } [ \operatorname { K S } \sin _ { s } ^ { x y } ]$ the mean distributional simi larity over all surveys (and analogously, $C ^ { x y } = \operatorname { E } [ C _ { s } ^ { x y } ] )$ . 

Concept Ranking Similarity and Correlation Attainment. A concept’s popularity in terms of mean purchase intent should rank similarly for both synthetic surveys as well as real surveys. To mea sure how similarly concepts are perceived, we compute the Pearson correlation between the mean purchase intents from synthetic and real surveys PI<sup>�</sup> and PI<sup>�</sup>, respectively: 

$$
R ^ {x y} = \mathrm{corr} [ \mathrm{PI} ^ {x}, \mathrm{PI} ^ {y} ].\tag{5}
$$

Naively, we should thus expect perfect synthetic consumers to yield $R ^ { x y }$ close to 1. However, since we observe that the mean purchase intents of real surveys lie relatively close to each other with $\operatorname { E } [ \operatorname { P I } ^ { x } ] = 4 . 0$ and $\operatorname { S t d } [ \operatorname { P I } ^ { x } ] = 0 . 2 .$ , we must consider the possibility that these results are influenced by noise and hidden biases in a non-negligible manner. We therefore ask: were the surveys repeated with a new cohort of similarly drafted real consumers, how well would the mean purchase intent of the repeated surveys correlate with the mean purchase intent of the original surveys? This value, $R ^ { x x }$ , should be the theoretical maximum concept ranking similarity we judge the performance of the synthetic consumers by. In other words, a high concept ranking correlation between synthetic and real consumers is one that approaches the retest correlation of real consumer responses. 

Although we cannot obtain a traditional test–retest reliability estimate by repeating each survey with a new cohort of real con sumers of size $N _ { s } ,$ we can simulate retest scenarios a large number of times where we randomly split survey participants into test and control cohorts of size $N _ { s } / 2$ 

To obtain a reliability measure of the concept ranking, we perform the following comparison: For every survey �, we split the participant set $C _ { s }$ in half at random. One half $\mathbf { \boldsymbol { C } } _ { s , t }$ will be called the test cohort, whose responses constitute the central survey results. We call the second half $C _ { s , c }$ the control cohort, whose responses represent a repeated survey to control and compare the results of the first survey. Then, for the corresponding synthetic survey with participants $\dot { C _ { s } ^ { y } }$ , we randomly sample a test cohort of the same size as the corresponding real test and control cohorts, respectively. We follow this cohort construction procedure once for every survey, achieving corresponding average purchase intents $\mathrm { P I } _ { s , t } ^ { x } , \mathrm { P I } _ { s , c } ^ { x } ,$ , and $\mathrm { P I } _ { s , t } ^ { y }$ , such that correlation coeficients $R ^ { x x } = \mathrm { c o r r } \left[ \mathrm { P I } _ { s , t } ^ { x } , \mathrm { P I } _ { s , c } ^ { x } \right]$ and $R ^ { x y } = \mathrm { c o r r } \left[ \mathrm { P I } _ { s , t } ^ { x } , \mathrm { P I } _ { s , t } ^ { y } \right]$ can be computed. Repeating this experiment $m = 2 0 0 0$ times and taking the average over the respective correlation coeficient, we obtain correlation attainment 

$$
\rho = \frac {\operatorname{E} [ R ^ {x y} ]}{\operatorname{E} [ R ^ {x x} ]},\tag{6}
$$

quantifying how close the correlation coeficient between real and synthetic consumers is to the theoretical maximum. 

## A.4 Synthetic Response Generation

For every human consumer �, a synthetic consumer �˜ was constructed by priming an LLM to be a participant in a product research survey and to impersonate a consumer � with the same or a subset of demographic attributes $\mathbf { \Sigma } _ { d _ { \tilde { c } } } \subset \mathbf { \Sigma } _ { d _ { c } . }$ Then the LLM was shown the product concept, in the form of an image containing the text and potentially an image of the product (see App. B). Subsequently, the LLM was prompted with the question “How likely are you to purchase the product?”, and a response was sampled. Due to the stochastic nature of LLMs, we designed our experimental setup such that any number of repeat samples � could be drawn upon submitting each prompt, enabling us to average results over multiple samples. In the following analysis we use $n = 2$ samples, which we found was suficient to obtain stable results. 

We focused on models by Google and OpenAI; after initial experiments with diferent models such as “‘gemini-1.5-flash,” “gemini-$2 . 5 " { } _ { ; }$ , and $^ { \mathrm { 6 } } \mathrm { o } 3 ^ { \mathrm { 5 } }$ we settled on “gemini-2.0-flash” (referred to as “Gem-$2 \mathrm { f } ^ { \mathrm { , , } }$ throughout the text) and $\mathrm { ^ { * * } g p t { - } } 4 0 ^ { \gg } \left( \mathrm { ^ { * * } G P T { - } } 4 0 ^ { \gg } \right)$ for production runs as these models gave the most consistent responses across all experiment types. Experiments were run with parameters $p _ { \mathrm { t o p } } = 0 . 9$ and temperature $T _ { \mathrm { L L M } } \in \{ 0 . 5 , 1 . 5 \}$ if not noted otherwise. 

Below we describe diferent approaches to generate synthetic responses. 

A.4.1 Direct Likert Rating. The simplest approach to generate a Likert scale rating from an LLM which has been presented with a product concept, is to treat the LLM like a human participant and let it respond with a single token, i.e. one of the integer responses 1, 2, 3, 4, or 5. This approach is straightforward and produces results with minimal efort. 

A.4.2 Follow-up Likert Rating (Textual Elicitation Before Rating). A slightly more sophisticated approach is to let the LLM first express its liking of the product concept in a brief but otherwise unconstrained text response $t _ { \tilde { c } } ,$ and only afterward let it summarize this in a single integer response $r _ { \tilde { c } } .$ Specifically, after priming the LLM with its demography and showing a product concept, we prompt it with the question “How likely are you to purchase the product?”, and stating “Reply briefly to any questions posed to you.” in the system prompt. After sampling the response, we prompt the LLM to be a “Likert rating expert” and request it to map the text response it just gave, to the corresponding integer response on a 5pt Likert scale. The same LLM that generates a response is also tasked with rating it, using $p _ { \mathrm { t o p } } = 1$ and $T _ { \mathrm { L L M } } = 0 . 3$ 

A.4.3 Semantic Similarity Rating (SSR). Mapping textual responses to Likert scale ratings is, however, non-trivial, as a response rarely maps exactly to one and only one rating. For instance, a response may read “I’d probably buy it. I like that it’s easy to use and I can take it with me. Plus, the price isn’t too bad.” Depending on how the scale is defined and who is on the receiving end of this statement, the response most likely would map to a $\cdot ^ { \omega } { 4 } ^ { \overrightarrow { \prime } }$ or a “5”. The statement could be easily interpreted as purchase being very likely (5) when imagining a casual conversation about purchase intent. Others might interpret this response as just “likely” (4). Hence, there’s an inherent ambiguity in the textual responses that gets discounted through the mapping onto a single number. 

We therefore propose an alternative procedure that maps a tex tual response to a distribution of Likert scale ratings. To do this, we construct reference statements $\sigma _ { r }$ that each map to a Likert scale rating, then estimate the similarity of the response text $t _ { \tilde { c } }$ to each of these reference statements, and use the similarities to construct a pmf of Likert scale ratings. In practice, we construct � such ref erence statement sets $\Sigma _ { i }$ where $i = 0 , \ldots , m - 1$ , across which we eventually average the respective single-response pmfs to obtain a single-response result pmf. In this analysis, we use $m = 6$ sets (see App. C.1). They are all similar but not identical, and designed to capture the diferent ways a consumer may express their purchase intent. However, as this use of multiple sets of reference statements is more an implementation detail than a theoretical innovation, and since it will complicate the mathematical notation unnecessarily, we do not explicitly mention it in the following. 

To efectively compute the similarity between a response text $t _ { \tilde { c } }$ and a reference statement $\sigma _ { r }$ , we retrieve embedding vectors $\upsilon _ { \sigma _ { r } }$ and $\boldsymbol { v } _ { t _ { \tilde { c } } }$ from a text-embedding model for each of the reference statements as well as the response text from synthetic consumer $\tilde { c } ,$ respectively. In this study, we exclusively use OpenAI’s “text embedding-3-small” model. Tests with “text-embedding-3-large” left the results virtually unchanged. With these vectors, every response can be mapped to a similarity in the embedding space by means of cosine similarity as 

$$
\gamma (\sigma_ {r}, t _ {\tilde {c}}) = \frac {\pmb {v} _ {\sigma_ {r}} \cdot \pmb {v} _ {t _ {\tilde {c}}}}{| \pmb {v} _ {\sigma_ {r}} | | \pmb {v} _ {t _ {\tilde {c}}} |}.\tag{7}
$$

We then interpret this similarity as proportional to a response probability $\scriptstyle { p _ { r } }$ for integer response $r ,$ such that 

$$
p _ {\tilde {c}, i} (r) \propto \gamma (\sigma_ {r, i}, t _ {\tilde {c}}) - \gamma (\sigma_ {\ell , i}, t _ {\tilde {c}}) + \epsilon \delta_ {\ell , r}\tag{8}
$$

where ℓ is the reference statement with minimum similarity over the corresponding set $\Sigma _ { i }$ and normalization $\textstyle \sum _ { r = 1 } ^ { 5 } p _ { \tilde { c } , i } ( r ) = 1$ . Note that subtracting the minimum similarity over the reference statement set $\gamma ( \sigma _ { \ell , i } , t _ { \tilde { c } } )$ is a way to adjust for potential low variance in the similarity scores. In practice, we observe that within the space of all embeddable language, the numerical diference between extremes like $\mathbf { \tilde { \Delta } } ^ { \mathrm { s } } \mathbf { \tilde { I } } \mathbf { t } ^ { \prime }$ s very unlikely that I’d buy $\mathrm { i t } ^ { \mathfrak { n } }$ and “It’s very likely that I’d buy $\mathrm { i t } ^ { \dag }$ is numerically small, and so if we do not subtract the minimum similarity, the resulting pmf will be almost entirely flat. For $\epsilon = 0 ,$ , this equation can be read as follows: For every similarity, subtract the minimum similarity over the reference statement set. Normalize the remaining similarities by the total sum to obtain a probability mass function (pmf). Ofcourse, following this procedure means that for every textual response we obtain a rating distribution where one of the ratings has zero likelihood to occur. The parameter � ofsets this bias and makes it more controllable. 

To make this mapping from a similarity to a probability mass function (pmf) even more controllable, we can introduce a temperature-like parameter that controls how “smeared out” the resulting pmf should be 

$$
p _ {\tilde {c}, i} (r, T) \propto p _ {\tilde {c}, i} (r) ^ {1 / T}\tag{9}
$$

with $\begin{array} { r } { \sum _ { r } p _ { \tilde { c } , i } ( r , T ) = 1 } \end{array}$ 

While we restrict our study $\tan \epsilon = 0$ and � = 1, it is worth introducing them as levers to make the SSR mapping more controllable. One can, for instance, design an optimization procedure to find values for � and � that yield the best SSR mapping in terms of the success metrics defined in Section A.3. A first test suggests that $T = 1$ is a reasonable choice as a rule of thumb, but that there is optimization potential: clearly there are optima to be found around $T = 1$ both for maximizing correlation and distribution similarity (see Fig. 32). A full Python code implementation of SSR is given in Appendix C.2. 

## B Product Concept Example

Fig. 5 shows an examples ofa product concept image similar to those used in the study. When we refer to “image stimulus” in the main text, an image like this, including either both an illustration and the concept description or only a concept description was supplied to an LLM synthetic consumer. When we refer to “text stimulus,” only the text was given to the synthetic consumer. For the latter, the text was previously transcribed from the product concept image using GPT-4o. 

## C Additional Material for SSR

## C.1 Reference Statement Sets

To map free-text responses onto a 5pt Likert scale, we constructed six sets of anchor statements, five statements in each set (one for each Likert category 1 through 5). These anchors serve as semantic prototypes against which model-generated responses are compared in embedding space. Each anchor statement was written to reflect the intensity of purchase intent associated with its corresponding Likert rating: 

• The lowest anchor expresses a purchase to be unlikely. 

• The middle anchor reflects indiference or uncertainty. 

• The highest anchor conveys intent or possible intent to purchase. 

The remaining two intermediate anchors were formulated as semantically in between their adjacent statements. The anchors were designed to be short, generic, and domain-independent, such that they could plausibly apply to any consumer product concept. Their 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/32f257de4a1d5d4534525cca3d3a7b0ae82c00ce9eea64351a905e017dad8601.jpg)


## AURAFOAM™ Mood-Infused Body Wash

Clean skin. Clear mind. Choose your mood. 

AURAFOAM™ is more than just a body wash — it’s a shower ritual that shifts your mood while caring for your skin. 

• Mood-coded fragrance capsules: Energize (citrus + ginger), Calm (lavender + cedar), Focus (eucalyptus + mint) 

• Clinically inspired neuro-aroma blends to uplift, relax, or refocus 

• Gentle, skin- irst formula: sulfate-free, prebiotic hydration, dermatologist-tested 

• Sustainable design: biodegradable capsules & recycled packaging 

For skin that feels cared for, and a mind that feels reset. 


Figure 5: A surrogate product concept similar to those used in the 57 concept surveys.


purpose is not to capture the nuances of any specific product, but to provide a reference gradient of intent from “purchase improb able” to “purchase probable.” This approach allows defining the Likert scale in a way that adapts to the stylistic tendencies of LLM responses, ensuring that the full range of intent is captured. 

## C.2 SSR Implementation

We give a full Python implementation of the SSR method, available on GitHub at https://github.com/pymc-labs/semantic-similarityrating. The package ofers a simple programming interface for generating SSR-based Likert scale response distributions from LLM responses. 

## D Machine-Learning Comparison Based on LightGBM

To benchmark the performance of zero-shot LLM elicitation against a classical machine learning approach, we trained gradient-boosted decision tree models (LightGBM [21]) on subsets of the survey data. The goal was to assess how well a model trained on demographic and product features could reproduce individual Likert ratings compared to synthetic responses generated by LLMs. 

We considered the complete set of 57 consumer concept surveys used in the main study. For each of 300 iterations, we randomly split the surveys in half. One half (28 surveys) was used for training, the other half (29 surveys) for testing. This setup mirrors the crossstudy generalization scenario relevant for real-world applications, where new concepts and respondents are unseen during training. 

On each training split, we fitted a LightGBM classifier with the following input features: 

• Demographics (5 features): age, gender, income tier, region, and ethnicity. 

• Concept attributes (3 features): category of personal care, price tier, and concept source. 

The target variable was the purchase-intent rating on a 5-point Likert scale. Models were trained with default LightGBM hyperparameters, using multiclass classification (with the five Likert values treated as separate classes). Missing feature data was assigned a “Null” category. 

For each held-out study, we predicted Likert responses for all respondents and aggregated them into synthetic response distributions. We then compared these predictions to the original human survey data using two metrics: (i) test–retest reliability (�), defined analogously to the procedure in the main text, i.e. by Pearson correlation between synthetic and human mean purchase intents of the 29 surveys of the test set, split in half once again, and (ii) distributional similarity (�<sup>�</sup> <sup>�</sup>), defined as the complement of the 

Kolmogorov–Smirnov distance between the predicted and observed Likert distributions for the 29 surveys in the test set. 

Across 300 iterations, LightGBM achieved a correlation attain ment of $\rho ~ = ~ ( 6 4 . 6 \pm 1 . 0 ) \%$ , substantially below both follow-up Likert ratings $( 8 3 . 2 \pm 0 . 7 \% )$ and SSR-based elicitation with GPT 4o at $T _ { \mathrm { L L M } } = 0 . 5$ and image stimulus $( 8 8 . 3 \pm 0 . 7 \% )$ . For distributional similarity, LightGBM $( K ^ { x y } = 0 . 7 9 7 \pm 0 . 0 0 2 )$ outperformed follow-up Likert ratings $( 0 . 7 1 6 \pm 0 . 0 0 1 )$ but was surpassed by SSR $( 0 . 8 8 3 \pm 0 . 0 0 1 )$ 

This analysis shows that a simple supervised ML model trained on demographic and product features cannot match the fidelity of zero-shot LLM elicitation in recovering human-like response behav ior. While LightGBM achieves moderate distributional alignment, its markedly lower reliability underscores the advantage of LLM based methods that leverage semantic understanding of product descriptions without requiring additional training data. 

## E Textual Responses Allow for Qualitative Evaluations

As a byproduct of applying the SSR method to obtain quantitative ratings, the textual responses generated by LLMs are rich in in formation and make it possible to evaluate the product concept in more detail. 

While the real surveys focused on ratings on a Likert scale, they also asked people to write free text as responses to the questions “What did/didn’t you like about the concept?” The replies to these open questions are lacking depth and only seldom provide impor tant feedback. Typically, they are rather short like “It’s good”, or just repeat information contained in the concept like “Not much, just the steps and how it tells you what it was for.” Less frequently, participants gave actual feedback about what they liked, for instance one such response reads “Inexpensive and afordable. New & light. [Application] from your own home.” In contrast, the replies about purchase intent by synthetic consumers provide much more in-depth feedback about why or why not they would possibly purchase the product. For instance, one synthetic consumer wrote: “The ease of use and [...] safety are appealing, but I’d want to know more about its efectiveness and any potential side efects.” Another responded: “The ease of use and the promise of no [...] sensitivity are appealing. Plus, it’s from a trusted brand.” 

Similarly, synthetic consumers rarely held back with their criticisms, which, at times, came written in the style of the persona they were asked to imitate. For a less positively received concept, GPT-4o synthetic consumers responded “It seems a bit too high-end for my needs and budget” and “[These body parts] don’t usually bother me, so I don’t think I need it” while two based on Gem-2f wrote e.g., “Seems kinda bougie for [this kind of product]” and “Sounds expensive, and I’m not sure I buy all that ‘microbiome’ talk. I’ll stick with what I know”, respectively. 

In total, the responses generated by LLMs can be leveraged to obtain detailed feedback on why or why not a product concept was rated with higher or lower purchase intent. Additionally, synthetic consumers seem to sufer less from a positivity bias, as demonstrated by the wider spread of mean purchase intent measured in the previous section as well as confirmed by the qualitative analysis of synthetic responses. 

Received October 28, 2025 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/853af0c8a9fb4f5e8a0616ebbcc5b1a6bdb2613436ccaa0a4558dac2f279ab02.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/cdf61f176f3928fb94f09cdb664448e403b3afa1cffd3d3cfb3776cc9aea5498.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/91b982253ff0dc718b6c9f2bc5770e4206f7e3de279b168af34ebcfd566eee09.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9b087ff2e3a38891f516dd1509a4b3354f68e326f64f29d941e6e525f6a85ff9.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f7b0e6f5fa66aed1f938271c62e13838c0c8fa6a4ef5a28357fbfd394a0e3844.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9b8162cd1410b39a2a615df05338263e6da71ce3ade4699fdb399644290641a6.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d02366561107f94ddc12500acf9503d7c45a565c27475e7891d0ded429737735.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/25cbcdd6ae61450286113c0bf3e3d632705541b6caf727527e6d56ab4b7a0ecc.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/47677ac8e5742ed864d67a55598bf978fab9c332586a3dcf8996db361a96c25a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/84527b40134009ab9cbd3a481269dc4c308b7945f7470d22a19c9cbf92486abc.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/71afc9b154f83ad513fb596f7e1459fdf49c385deb4bddf7acfd48bd2666023e.jpg)



Figure 6: Comparison of real and synthetic surveys based on Gem-2f with $T _ { \mathrm { L L M } } = 0 . 5 .$ (A) Mean purchase intent comparison for (A.i) Direct likert ratings (DLRs), (A.ii) textual elicitation with follow-up Likert ratings (FLRs) and (A.iii) semantic similarity ratings (SSRs). (B) Eight example survey response distributions for real surveys and the corresponding synthetic surveys based on DLR, FLR, and SSR, respectively.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/5f6a97877b0cf773d237ee905f935bbed82428e5b9f440422b6a6ac80110de57.jpg)



Figure 7: Comparison of purchase intent distribution similarity between real and synthetic surveys based on Gem-2f with $T _ { \mathrm { L L M } } = 0 . 5$ for direct Likert ratings (DLRs), textual elicitation with follow-up Likert ratings (FLRs), semantic similarity ratings (SSRs), and best-set SSRs for an experiment where synthetic consumers where prompted without demographic markers.



Table 1: Metrics for all experiments on purchase intent. “Direct” refers to direct Likert rating elicitation (DLR), “Textual” refers to free-text responses followed by SSR and FLR. We show correlation attainment $\rho ,$ distributional similarities $K ^ { x y }$ and $C ^ { x y } ,$ mean purchase intent correlation $R ^ { x y }$ between human and synthetic surveys, including results for best-comparison set Σ (see App. C.1). We also report mean survey purchase intent and its standard deviation.


<table><tr><td rowspan="2">Elicit.</td><td rowspan="2">Dem.</td><td rowspan="2">Model</td><td rowspan="2">Stim.</td><td rowspan="2"><eq>T_{LLM}</eq></td><td rowspan="2">Best Σ</td><td colspan="2">ρ (%)</td><td colspan="2"><eq>K^{xy}</eq></td><td colspan="2"><eq>R^{xy}</eq></td><td colspan="2"><eq>C^{xy}</eq></td><td colspan="2"><eq>\mathrm{E[PI_s]}\pm \mathrm{std}</eq></td></tr><tr><td>SSR</td><td>Lik.</td><td>SSR</td><td>Lik.</td><td>SSR</td><td>Lik.</td><td>SSR</td><td>Lik.</td><td>SSR</td><td>Lik.</td></tr><tr><td>Direct</td><td>Full</td><td>GPT-4o</td><td>Text</td><td>1.5</td><td></td><td></td><td>88.5</td><td></td><td>0.37</td><td></td><td>0.717</td><td></td><td>0.39</td><td></td><td>2.95 ± 0.44</td></tr><tr><td>Direct</td><td>Full</td><td>GPT-4o</td><td>Text</td><td>0.5</td><td></td><td></td><td>89.6</td><td></td><td>0.36</td><td></td><td>0.720</td><td></td><td>0.38</td><td></td><td>2.96 ± 0.45</td></tr><tr><td>Direct</td><td>Full</td><td>GPT-4o</td><td>Image</td><td>1.5</td><td></td><td></td><td>78.7</td><td></td><td>0.29</td><td></td><td>0.648</td><td></td><td>0.29</td><td></td><td>2.97 ± 0.16</td></tr><tr><td>Direct</td><td>Full</td><td>GPT-4o</td><td>Image</td><td>0.5</td><td></td><td></td><td>81.7</td><td></td><td>0.26</td><td></td><td>0.661</td><td></td><td>0.26</td><td></td><td>2.96 ± 0.11</td></tr><tr><td>Direct</td><td>Full</td><td>Gem-2f</td><td>Text</td><td>1.5</td><td></td><td></td><td>68.4</td><td></td><td>0.46</td><td></td><td>0.546</td><td></td><td>0.48</td><td></td><td>3.28 ± 0.50</td></tr><tr><td>Direct</td><td>Full</td><td>Gem-2f</td><td>Text</td><td>0.5</td><td></td><td></td><td>67.5</td><td></td><td>0.45</td><td></td><td>0.541</td><td></td><td>0.47</td><td></td><td>3.28 ± 0.50</td></tr><tr><td>Direct</td><td>Full</td><td>Gem-2f</td><td>Image</td><td>1.5</td><td></td><td></td><td>82.5</td><td></td><td>0.41</td><td></td><td>0.660</td><td></td><td>0.41</td><td></td><td>3.17 ± 0.40</td></tr><tr><td>Direct</td><td>Full</td><td>Gem-2f</td><td>Image</td><td>0.5</td><td></td><td></td><td>80.2</td><td></td><td>0.39</td><td></td><td>0.640</td><td></td><td>0.40</td><td></td><td>3.17 ± 0.40</td></tr><tr><td>Textual</td><td>Full</td><td>GPT-4o</td><td>Text</td><td>1.5</td><td>4</td><td>85.0</td><td></td><td>0.85</td><td></td><td>0.691</td><td></td><td>0.94</td><td></td><td>3.75 ± 0.40</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>GPT-4o</td><td>Text</td><td>0.5</td><td>4</td><td>83.1</td><td></td><td>0.84</td><td></td><td>0.680</td><td></td><td>0.92</td><td></td><td>3.71 ± 0.45</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>GPT-4o</td><td>Text</td><td>0.5</td><td>avg.</td><td>82.5</td><td>69.2</td><td>0.84</td><td>0.64</td><td>0.675</td><td>0.562</td><td>0.94</td><td>0.70</td><td>3.63 ± 0.42</td><td>3.39 ± 0.79</td></tr><tr><td>Textual</td><td>Full</td><td>GPT-4o</td><td>Image</td><td>0.5</td><td>1</td><td>91.9</td><td></td><td>0.82</td><td></td><td>0.740</td><td></td><td>0.93</td><td></td><td>3.67 ± 0.36</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>GPT-4o</td><td>Image</td><td>0.5</td><td>avg.</td><td>90.2</td><td>84.7</td><td>0.88</td><td>0.72</td><td>0.724</td><td>0.687</td><td>0.96</td><td>0.80</td><td>3.77 ± 0.31</td><td>3.67 ± 0.55</td></tr><tr><td>Textual</td><td>Full</td><td>Gem-2f</td><td>Text</td><td>1.5</td><td>3</td><td>76.3</td><td></td><td>0.81</td><td></td><td>0.611</td><td></td><td>0.92</td><td></td><td>3.56 ± 0.40</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>Gem-2f</td><td>Text</td><td>0.5</td><td>3</td><td>72.7</td><td></td><td>0.81</td><td></td><td>0.581</td><td></td><td>0.91</td><td></td><td>3.56 ± 0.42</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>Gem-2f</td><td>Text</td><td>0.5</td><td>avg.</td><td>73.0</td><td>73.5</td><td>0.80</td><td>0.62</td><td>0.583</td><td>0.589</td><td>0.91</td><td>0.69</td><td>3.52 ± 0.45</td><td>3.57 ± 0.86</td></tr><tr><td>Textual</td><td>Full</td><td>Gem-2f</td><td>Image</td><td>0.5</td><td>5</td><td>92.4</td><td></td><td>0.82</td><td></td><td>0.737</td><td></td><td>0.92</td><td></td><td>3.64 ± 0.45</td><td></td></tr><tr><td>Textual</td><td>Full</td><td>Gem-2f</td><td>Image</td><td>0.5</td><td>avg.</td><td>90.6</td><td>92.1</td><td>0.80</td><td>0.59</td><td>0.720</td><td>0.736</td><td>0.91</td><td>0.64</td><td>3.51 ± 0.42</td><td>3.33 ± 0.75</td></tr><tr><td>Textual</td><td>None</td><td>GPT-4o</td><td>Text</td><td>1.5</td><td>4</td><td>50.1</td><td></td><td>0.92</td><td></td><td>0.409</td><td></td><td>0.98</td><td></td><td>4.05 ± 0.12</td><td></td></tr><tr><td>Textual</td><td>None</td><td>GPT-4o</td><td>Text</td><td>0.5</td><td>4</td><td>45.3</td><td></td><td>0.91</td><td></td><td>0.390</td><td></td><td>0.97</td><td></td><td>4.09 ± 0.16</td><td></td></tr><tr><td>Textual</td><td>None</td><td>GPT-4o</td><td>Text</td><td>0.5</td><td>avg.</td><td>47.4</td><td>41.2</td><td>0.91</td><td>0.57</td><td>0.408</td><td>0.324</td><td>0.98</td><td>0.77</td><td>3.92 ± 0.14</td><td>4.61 ± 0.51</td></tr><tr><td>Textual</td><td>None</td><td>Gem-2f</td><td>Text</td><td>1.5</td><td>3</td><td>60.5</td><td></td><td>0.87</td><td></td><td>0.481</td><td></td><td>0.95</td><td></td><td>3.85 ± 0.24</td><td></td></tr><tr><td>Textual</td><td>None</td><td>Gem-2f</td><td>Text</td><td>0.5</td><td>3</td><td>49.5</td><td></td><td>0.87</td><td></td><td>0.411</td><td></td><td>0.95</td><td></td><td>3.90 ± 0.26</td><td></td></tr><tr><td>Textual</td><td>None</td><td>Gem-2f</td><td>Text</td><td>0.5</td><td>avg.</td><td>57.4</td><td>58.0</td><td>0.91</td><td>0.62</td><td>0.481</td><td>0.480</td><td>0.97</td><td>0.75</td><td>3.90 ± 0.26</td><td>4.26 ± 0.58</td></tr><tr><td>Textual</td><td>None</td><td>Gem-2f</td><td>Image</td><td>0.5</td><td>4</td><td>50.1</td><td></td><td>0.91</td><td></td><td>0.414</td><td></td><td>0.98</td><td></td><td>4.09 ± 0.07</td><td></td></tr><tr><td>Textual</td><td>None</td><td>Gem-2f</td><td>Image</td><td>0.5</td><td>avg.</td><td>15.5</td><td>64.3</td><td>0.91</td><td>0.67</td><td>0.143</td><td>0.530</td><td>0.98</td><td>0.78</td><td>3.94 ± 0.08</td><td>4.25 ± 0.34</td></tr></table>

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/883616d66269799c4626aec016568a5ceac89e258d2f757200f2db15e45a409a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d06cc7cef2ab6e44886bdec6634cc126b9bb4a72e920caf38ee6391b1e820bfc.jpg)



Figure 8: Mean purchase intent stratified by respondents’ gender and dwelling region (shown are results from the SSR method for both GPT-4o and Gem-2f). Error bars represent standard errors.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0066ddc670df7d2c2a3d95c690fd9affa5090683f87ee890bd51d3dbebb6af91.jpg)



Figure 9: Survey histograms for direct Likert ratings at $T _ { \mathrm { L L M } } = 0 . 5$ for GPT-4o.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/8f07df46662df2cfece52fc834d42ac79efd7aa87be00a133a4f0ce6080c52a1.jpg)



Figure 10: Survey histograms for direct Likert ratings at $T _ { \mathrm { L L M } } = 1 . 5$ for GPT-4o.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1d70e7d31bcadefa4c70f3a2635f3d02c126d2e7b68c77d48f3d538c0ac82b15.jpg)



Figure 11: Survey histograms for direct Likert ratings at $T _ { \mathrm { L L M } } = 0 . 5$ for Gem-2f.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1f506ee8bf7b5086a32fd2e341b028449feaf73e4d82bbf912021e266cdd9ce7.jpg)



Figure 12: Survey histograms for direct Likert ratings at $T _ { \mathrm { L L M } } = 1 . 5$ for Gem-2f.



Direct Likert Rating, Model: gpt-4o, $T _ { L L M } = 0 . 5$


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9f4ea3f321ea1ef29467a1e248f215b50d7446e25de11ef41a3f4bcdc10dd0dc.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e256d2d7814c28c4e30a4d5561409d63ef11c5e4081de2be30b1567216dc3e15.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/cdf9384c77b7e71f186fd11f60d260180f7b2a946ac757000c13074925cd5394.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/4455206d49216b864b38a56797ddb7dbfc50f3c0b1aa2ca097f256e31f96f410.jpg)



Figure 13: Success metrics for direct Likert ratings at $T _ { \mathrm { L L M } } = 0 . 5$ for $\mathbf { G P T - 4 0 } .$


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3c765475c594977341932fc0f2d678f43ad5e6e5667a3961ec5d663af809b3aa.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/bac0790937256f22ca74746852c4e451433b708f610615c8ebb35b2ff88037c0.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0409f1f720d4cb937d078899dd4b665771edf27a7a32217e273bb9b876d4d44f.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/288b5e80269dba0ebe9abcda86672ffdabb75237f681c32885b6300856fbcf48.jpg)



Figure 14: Success metrics for direct Likert ratings at $T _ { \mathrm { L L M } } = 1 . 5$ for GPT-4o.


Direct Likert Rating, Model: gemini-2.0-flash, $T _ { L L M } = 0 . 5$ 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3aa562ad1c4432162fac7723c947142375939c6ebf83256f1b2192df2d05e296.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d89c1f85068dc481b7873856163e279fb0b185e0368cf50778ec7d38c2c06a9d.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/360ce9dc5d41a28ceed4673824e94cb4da31739a5957000d64dea9e294e75b64.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/df218c5356f32d0911e1308bb7ab8f99a0d52507c2ffd31de1445f4fc201efb0.jpg)



Figure 15: Success metrics for direct Likert ratings at $T _ { \mathrm { L L M } } = 0 . 5$ for Gem-2f.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e1443ce703b1a10927204e832444f39d3cb91c8321d7a185bd79213b423295ac.jpg)


$$
T _ {L L M} = 1. 5
$$

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/075ba8912197ef1d977d6a242e5848f181f927a60e1479c80f4f32ce59aad815.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/ad14f1f19a52c7bae010d65811a2096177b287adafebe77adf3c6852bcd3c330.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/779f0c389f776e4dceb44951afc26e8d59e3aa2aac8526f14cf315525f01166c.jpg)



Figure 16: Success metrics for direct Likert ratings at $T _ { \mathrm { L L M } } = 1 . 5$ for Gem-2f.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/ff855e7a6ab66ec314916f16170767c4016cdc841223045b03c55a4c74cc1522.jpg)



Figure 17: First set of survey histograms for textual elicitation with GPT-4o and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ , with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.


Method: Fol ow-up Likert real w/ demographics 

Method: Fol ow-up Liker real w/ demographics 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7e8ac5863649e746031567001e9d002b473fcd284ad8b45ce53292ed487e3e55.jpg)



Figure 18: Second set of survey histograms for textual elicitation with GPT-4o and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.



Method: SSR rea w/ demographics


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7adf5f75389075b43bfeb59fdf66e43491fe9713dbb947a63e44cfca7987c563.jpg)



Figure 19: First set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/487dc24e8e76400a6f17534fbca46c724d4a61df5b01a26a34d41958291ba441.jpg)



Figure 20: Second set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/68a5dd2db2b887a4e343693f3086ea444e5f335f636eca29fd49c6a08d3fa3f2.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/ed3795adbc6fdf677b2985b05352b595270564cb6135ac1e8c7defbb98287060.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/5455f81843625dbc4d46c42a39dc4a749819a9f11fca55f373133565791b671d.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/6eb9eea08af5ff5349cdb0e16f9bc2edad9d4c537111b490c5b1245fc598415d.jpg)



Figure 21: Success metrics for textual elicitation at $T _ { \mathrm { L L M } } = 0 . 5$ with $\mathbf { G P T - 4 0 } ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/edc5b380b07ab20481221903aa9fddfd463065a2fb2f9a650334c0a0a66b8543.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3201d5e05d25322e598619998776842384ac52db2ddad867544bab50db8a3b0c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e8d8b71c6efdec358ad98f35f5d8221d44a5c77fd4e84ba0fc652dc54aba2b6c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7b0c8ce84881c9b47f9e07a57014c26b3e27fd3d4075a96d29463dab490c878b.jpg)



Figure 22: Success metrics for textual elicitation at $T _ { \mathrm { L L M } } = 0 . 5$ with Gem-2f, with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/413193e49b9190bfb76e97f9ec45806f721f027f9c3a6abe4af9cf8d9e945d72.jpg)



Figure 23: First set of survey histograms for textual elicitation with GPT-4o and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with text stimulus and alternating between prompting the LLM with full demographic information and zero demographic information. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/76f99586b3058e8afa81538714f85200ffde841616b335a89f454eb8482bcf1b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/b9adc2e7665e0fc61b86ab0b60fdf44f8aa121f49148dac0a7660a039fcff013.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e40dd83f600636457c2e88da1e61760d4dcfa95e6bb7a29ee640a05e69557b55.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d6622857bc8cf42e3509a08a2006d8aad0d9222513d30c67ebdd1a7c44fd6101.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7dccdec5a596a1031692e964188a030e1b9ae239c3d15767f7b3e5a7a5c5f0c3.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e5b839595033719c58d547d471748d1cbf647429d71206df5d97467e373760de.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/eedf695d698d69f2e078f282519bf805ffb83525f8081339442eb2b213cdbb5e.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d216482789a1ef74e8e51b4b0eea679affc35cd0a0805b5306511510632de365.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/79acaca5957d30907c579a70ff77bf3230ce6ad31f0ba6379d5901c03b322c2c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e6406387b57c65c0815e2fb5ac56b90854fd2f1555945c9b7d565f41cc787e8c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9cc157094d2320f6dce462071353c07a5a7a064aeddcc26233bd1e8fbceaaec4.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/28be8f35ff5b1224c1cdd0dd2aa3da13ee2c601950c3493d13dfd4318833eccb.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0eb0da6151ce08574f7918bd45a1da29124bd32518b45f64da26fa040a775496.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0e9eb042d7f6c731623d4b8d4f07bf55e3f878250d359b8350de0edd3b731262.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f995b5275a2ef2d1391b845704868694f6dccd4d4cddc28d3bd6564d8e88cbb1.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/845d2791853a91cc45cc5aade79b72c424001fa8475aa1221485ad787cd83c5a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d20226c382a7bee6ed1daabc131858f3b8eec9d1df6efc14982abccb52809daf.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/367b53c3229ddb8272d4d94e4d00435bccb0e58df157b018714749030528f3bd.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/8d2a728439e1066733ebe6c7d9a394bc07991b6ccbdc3a51b43df3796a9f65ae.jpg)



Method: SSR rea w/ demographics w/o demographic


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/5b93e0e82766780886d1acd100d992513bd2067b6f64699760c393261d815e7b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d078f3cd913bf28bfb134388f9fef5fe8da07654632b2129f9e5ce98ca0c4c51.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a3380597528fd5ff1169008112c55b97dde51a2035644a90e0901af2606d5e97.jpg)



Method: Fol ow-up Likert rea w/ demographics w/o demographics


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/25d7d0c81a356239a0652393076ccdd284efe83475b2a2ae649d07530e3d49ce.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/33ee0781d94559a9061f030158e1c213be35e65845345382f643151696ccea4d.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/237d3184239351c3ee50bf1fdc39374eaf65b8fcf73882f1953738b38f982598.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/084b25e55c0f6fe791d9140aea5c8ef2e101153025cde2acfa57ca6e6884edd2.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/8a5fa8ceea2b176fbdf347f19bad077091a870d1264ae00a5ad312fee09dd850.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/731f476d9638dacd317a4f89acb08460566c0243d8b805c8765079d6638669ea.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/fff36f0082ec0fe75e622487386101ecf31d05ac5d6fbc8fe57521f4dbb3b0cf.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/15631e4ffbf3e56ae296b9e4d4e29ec285cf11e3090cab85b348538e05eb22a1.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/320b1ea4360b3964adc435a3f9cc812d550c68baedfd5d4a758d653798f59210.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/cf3f8e1f30e90b52f4b32097f493c2ffc1f7384698512b5c9be93b2ac3cf5329.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/db877c07d0110584d39940aa06d06c5947422637dc60e5497254b95df4e7752a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d5de7610b8d06c5330d4e9b862035eec00d1f23a1fcdff2b0cd991543fbb780e.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/c0f4a12875e5992f3c8ac76d069f59c64680358b927a5a8afafdb137773aeb62.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/76d4acb6caca52ada6cf36849249fdb1ebe5a8fe6e182056ca0b42b604f6841b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a54790f6b591a196ba91036d1bca3ee5d07513490911aaf4da9fcff63866cb64.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/59010c2f6515c92bb1e600263625581456a7923ab9f4e583793b89c3887820e0.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1927513ab6aa8ad7ef0f6f9d8b6972536354c1e7fd58855fae5590e46dea5e1b.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/230074c489fa990b7b7868a27a83c716ce4b821e8603236fc973a0c7709e07d9.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/38b06831d2633de5cff9da9cd074be0dfef754a2113f8bf9e6ca0ccecb958d42.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9a53c54332e9cd40e765bb5f4136214bdcdb86e3f84750a6dbc55d93bcf1a905.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/0c2c236e878969186275b3c3b6eb8d3c4c2290863f00deef2dc8834f3c5de3da.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e913e55555a57f39a202eb59b7b07fda81b8074754c2b9707d0f47c2b5212124.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1ec100b441386f5141cd7c015e5751c06828cc0d9a440ae13e609d97edc49b72.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/058351503639cdcddfaf6b49a8595f881d9602cd51f2bd4c5ca0ddc81af419f5.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f48a024333f3f50c7b0721f1f59af5f1b0076713b75b88df5284ecd1511e0289.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/fabd4dc329cb86c2a27ae98ce186048bc0e9d1fbf131884906f89bbb693d6456.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/ec2f9f14fe23ee168394c3ea2ad9512ec8aa6a1844231f75b70b6176b9cf144a.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f38616038765e9d287e75fba62a4eec6300f14cf0b890791cecdaf25c74a5bef.jpg)



Figure 24: Second set of survey histograms for textual elicitation with GPT-4o and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ , with text stimulus and alternating between prompting the LLM with full demographic information and zero demographic information. For semantic similarity rating (SSR), we used the mean over all reference sets.



Method: SSR rea w/ demographics w/o demographic



Method: Fol ow-up Liker real w/ demographics w/o demographic



Figure 25: First set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with text stimulus and alternating between prompting the LLM with full demographic information and zero demographic information. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/29d380e1556d4902e96acf9e5c4854a8319c7b659c04b7ddf1c1ee761e49edae.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/dd8888cef799ed263566144ec833faeb2651b375241c51697bd3c734287107c9.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/94c714229e5e5353c2671d1b7c4d4ed969a8be80524beca5533e1fe645b7b698.jpg)



Figure 26: Second set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ , with text stimulus and alternating between prompting the LLM with full demographic information and zero demographic information. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f4766a1cdc0602cb22ec4ae814835c94508fc21403abb89888d7e7f01e3e5970.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/356c33148e548d3c56acac9df5399d7b923effdeb8fe763368a09155cd294d9f.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/b84af95babb4cbe8b6642a0c5e31024023f2885a6a482e3a839d38d90335eadf.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a019c50190a8d8487655501e6623a85bf10a838977c86328935fc15a48f0aa64.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/d3f8982ec5ad9c57c61d7f4d93275a18c37097d2772d431cee92892c655e81c1.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/29f437fe79422e0cf8d01859f81f624bf907d1567afc470e84620d38abec10e3.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/e961d78b1879f2c277e4a5456d6d1bfbfc903671fc1995966de7c30ad62ea5aa.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/9b4d75580568c67a69d29a109b5f5a68248bd4595b50ced0b1a060827a5f885a.jpg)



Figure 27: Success metrics for textual elicitation and demography experiments, at $T _ { \mathrm { L L M } } = 0 . 5$ with GPT-4o and with text stimulus. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7ffb428e1c46a88ec0746b9f70053f150b712d63e255f2802374293a04692fcf.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/01bdaede1fdfc710ef1d2d1b168e234431c47cc46422216f720388a73bbf8bf6.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/7fbe4768aa56ab8e9b023732565d425d44ef96ac88fbf74ebe98eaa03de63df4.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/798b6909d8c84f49cb8381a2c4a37e5e14d418a253215924a6c44f736caa0625.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/a49fa7c31f2098bc67f8d78138910dd25d4b23286e4480e99de23f552caf9961.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1e52f605a8285e9f92acee87611e542bab021f12b8eedfa80c8d6d0ec770ecd8.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/57d4072781bb5d8e099ceb072952aba71d1350d6130a1317955d440b0d083e47.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/faec6aa21c9cc07747120411f83cf44676ed08bfd685a4cb2a2c0e920533ec6e.jpg)



Figure 28: Success metrics for textual elicitation and demography experiments, at $T _ { \mathrm { L L M } } = 0 . 5$ with Gem-2f and with text stimulus. For semantic similarity rating (SSR), we used the mean over all reference sets.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/56c6fb4205596f0cc614b98907918107ef0a7ea49d1f9e21f1d24d61e20c8dd9.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/6ffd3bab4ea587658237d157d4fe1e84fbaf4aeed79445c7c1f668d737b7f1d9.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/3eab5875566f37ef57cf73bfe42ea4e6848da5e7088ea18a90590cc3b0df04c1.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/c9ff0ccb4527a695c0a794f45e7a63dc80c0090db04683a6bd1f9ddfeabfeb2c.jpg)



Figure 29: Success metrics for textual elicitation and demography experiments, at $T _ { \mathrm { L L M } } = 0 . 5$ with Gem-2f and image stimulus. For semantic similarity rating (SSR), we used the result for the best reference set (4).


Method: SSR rea w/o demographic 

![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/47f5a2cf0c7c9b3a24ab65887fba925a7ab63c25d5d53bd10dfae4a709c34f4c.jpg)



Figure 30: First set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and prompting the LLM with zero demographic information. For semantic similarity rating (SSR), we used the the result for the best reference set (4).



Figure 31: Second set of survey histograms for textual elicitation with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and prompting the LLM with zero demographic information. For semantic similarity rating (SSR), we used the the result for the best reference set (4)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/887f8868442395c20dd7696e37753d32512d10375093da83f9d77114744d35d3.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f174aa4cf6cf44f4310750b2105a930d3a69d9d20441c3f093bf04015213fe47.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/144e3d270eced4110284773ba0f20d77c6f3cdeb408596c7b6492bcade4a9b5c.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/4009d2075a5404c0842f9a6873f976963a294e8b5312fbff977f013de18db8dc.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/bb8496ba40054f05178800389f76b7ff43d5f22a5a5d42eec5525ca01a33fa27.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/36f887da34b0fcea276ee5f9a20f2fa9f7e8fe742f10372d38e22dcc4b9bc488.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/eeee83b7904bb7240f8682b7aa260f625f9eb97d84e92288a25fc9c2b6262290.jpg)



SSR R Likert R SSR KS sim Likert KS sim



Figure 32: Scan over post-elicitation temperature � values and change in success metrics for textual elicitation at $T _ { \mathrm { L L M } } = 0 . 5$ with GPT-4o and image stimulus, with full demography setup. For semantic similarity rating (SSR), we used the mean over all reference sets. Horizontal lines refer to the corresponding follow-up Likert rating values for this experiment, which are unafected by choice of reference set and �.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/1b76eaa034b09b31486fb3c54bcfd0dbea9e0d162b19faa1cf0d59257009da7e.jpg)



Figure 33: First set of survey histograms for textual elicitation to question “How relevant is this concept for you?” with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over three reference sets that were constructed for this question specifically.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/38bd59e7bdc06e0321289e941a61a61e8f9800935de7a0e8cb201d002ce4fd87.jpg)



Figure 34: Second set of survey histograms for textual elicitation to question “How relevant is this concept for you?” with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over three reference sets that were constructed for this question specifically.


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/f32cbc60635527fbe559080eec461e36eddbefaeacfa5509077430d13e0802df.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/98dd9ba5f0657a66f096607a7a64fbcd2f98b977a412d8625a2a92aef5f22307.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/797dc94e7d7e42331c1affe4823e0454720e652bb310361e578832f333651eac.jpg)


![image](https://cdn-mineru.openxlab.org.cn/result/2026-11-26/450aa430-1548-4c8a-a69b-2054350bddf8/467369697308603ed384ef3eb003e3043690017bbd8b28bc56303eb08072b3bf.jpg)



Figure 35: Success metrics for textual elicitation to question “How relevant is this concept for you?” with Gem-2f and follow-up ratings at $T _ { \mathrm { L L M } } = 0 . 5 ,$ , with image stimulus and full demography setup. For semantic similarity rating (SSR), we used the mean over three reference sets that were constructed for this question specifically.
