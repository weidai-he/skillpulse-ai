# Mapping the U.S. Data Science and AI Labor Market

*What 836 job advertisements reveal about occupational demand, compensation, and the limits of labor market intelligence.*

**David**

## Abstract

Of 460 private U.S. job advertisements I examined, 204 listed pay in dollars. Only 21 specified an annual base range, and four employers accounted for all 21. I could compare the occupations in these listings with those in 376 federal announcements, but the pay data were too thin for a sector comparison. Machine learning engineers led the private sample. The federal search, restricted to a single occupational series, returned almost exclusively data scientist roles. In a separate analysis of 371 federal ads, none of eight skill mentions had an association with advertised pay that met the 5% false discovery rate threshold. On 27 held-out federal ads, the best model on the validation set reduced mean absolute error by $1,082 compared with predicting the median. Both approaches missed the advertised midpoint by more than $24,000 on average. [E1](evidence-register.md#e1) [E5](evidence-register.md#e5) [E7](evidence-register.md#e7) [E8](evidence-register.md#e8)

## The job that mentions statistics

Every one of the 22 federal Data Scientist announcements in my January 2024 pilot mentioned statistics. All 22 included the same list of qualifying degree subjects.

I removed that list from a copy of each announcement and counted again. Six ads still contained the word “statistics.” [E2](evidence-register.md#e2)

For an applicant with a statistics degree, the list matters. For someone choosing a course to prepare for the day-to-day work, even the six remaining mentions offer little guidance. The word alone tells us nothing about how often a new hire will fit a model.

A similar ambiguity turned up in the salary data. A range with two dollar amounts looked ready to use in a spreadsheet. Sometimes I couldn’t tell whether it was a year’s base pay or whether it included other compensation. Sometimes I knew the range was for base pay but couldn’t tell what period it covered.

## Research questions

I started with a federal archive and then applied the title and geography screens to a snapshot of private listings. By keeping the results separate, I could see how much the choice of source influenced which occupations appeared most often.

For pay, I wanted to know whether employers advertising similar jobs offered different ranges when they mentioned particular skills. The closest comparison I could make was among federal Data Scientist ads. Even there, the outcome I could measure was the midpoint of an advertised range. I had no record of the offers candidates received.

I also tested whether a model could predict that midpoint for a later ad. A separate search experiment asked how well software could find ads that mentioned a skill. The distinction between a mention and a requirement in the January pilot would matter again when I scored those search results.

## Constructing the sample

One announcement can cover several vacancies. An employer can also advertise the same opening more than once, sometimes with a different pay range for each location. I counted each distinct advertisement once and kept its geographic pay ranges together. The resulting counts measure how many ads the search found. The number of hires is unknown.

For the federal sample, I queried the USAJOBS historical service for series 1560, the Data Science series, over eight calendar quarters in 2024 and 2025. Starting with this series gave me a group of closely related jobs for the pay analysis. It also largely determined which occupation would top the list.

Of 878 records, 409 passed the initial screen. I removed another 33 likely repeats, leaving 376. Geography accounted for the largest loss. For 293 records I could not establish U.S. eligibility with enough confidence to include them. Some genuine U.S. jobs with complicated location descriptions may have been lost at this stage. [E3](evidence-register.md#e3)

![Figure 1. The federal archive contributes 376 ads and the private snapshot contributes 460.](figures/figure-01.svg)

The private listings came from the Greenhouse and Lever files in Stapply’s December 30, 2026 snapshot. I checked employer board identities against public careers information and matched them to the directory. Of 149 employer mappings I approved for the search, 105 contributed a retained ad. [E4](evidence-register.md#e4)

I included the 50 states and Washington, D.C. A remote ad needed explicit evidence that U.S. candidates could apply. I couldn’t establish that from the location of the employer’s headquarters or the currency of the salary. When an ad clearly allowed work from the United States but specified no state, I counted it and left the state blank.

![Figure 2. Of 1,177 selected private records, 722 passed geography, 535 also matched a target occupation and 460 remained after deduplication.](figures/figure-02.svg)

The 1,177 records at the top of Figure 2 had already passed a broad title search at selected employers. Of those, 722 passed the geography screen and 535 also matched an occupation in scope. I looked for repeated posting IDs and requisition numbers, then compared standardized fields and similar titles. These checks flagged 75 likely duplicates. The 460 remaining ads include the private pilot. [E4](evidence-register.md#e4)

Stapply’s terms distinguish the fields it supplies from the descriptions employers write. I used the factual metadata. I didn’t have permission through that license to build a research corpus from the descriptions, so I left them out. The private records can tell us that an employer advertised a machine learning engineer position. They can’t tell us which tools the employer required. [E10](evidence-register.md#e10)

## The occupational landscape

The federal search returned 373 Data Scientist ads, two Data Engineer ads and one Data Analyst ad. That puts the Data Scientist share at 99.2% of 376. [E1](evidence-register.md#e1)

![Figure 3. Data Scientist accounts for 99.2% of federal ads and 25.4% of private ads. Machine Learning Engineer leads the private sample at 29.1%.](figures/figure-03.svg)

Machine Learning Engineer was the most frequent private title category, with 134 of 460 ads. Data Scientist followed with 117 and Data Engineer with 77. The boundaries between those jobs depend on who owns tasks such as maintaining a model pipeline. A title alone gives little indication of where an employer draws that line.

Pooling both sources puts Data Scientist back on top, with 490 of 836 ads (58.6%). Of those 490 ads, 373 came from a search explicitly restricted to the federal Data Science series. I could raise the combined share simply by downloading more quarters of that series. Employers could leave every hiring plan unchanged. [E1](evidence-register.md#e1)

At the other end of the distribution, just one ad matched Business Intelligence Analyst. To investigate that count, I’d start with the titles I rejected. An employer might advertise dashboard development under a general analyst title. Without the duties, I can’t tell how much of that work the search missed.

## Geography and industry concentration

Washington, D.C., accounts for 131 of the 376 federal ads, or 34.8%. Maryland and Virginia add 66 and 46, respectively. California accounts for 181 of 460 private ads, or 39.3%. The locations reflect the employers I reached and the kinds of organizations that publish through each channel. A map of the combined records would put prominent marks on both coasts for quite different reasons. [E1](evidence-register.md#e1)

![Figure 4. California leads the private sample and D.C. leads the federal sample. Seventy-four private ads lack a specific state.](figures/figure-04.svg)

The private sample includes 74 ads without a specific state. I kept them in the denominator. California’s share is 181 of 460 when I count all the ads. Drop the ones without a state and the same 181 become 46.9% of the remaining 386. That higher figure describes the subset with a recorded state. I have no reason to assume the missing locations follow the same distribution. [E1](evidence-register.md#e1)

The combined records cover 36 jurisdictions. No usable metropolitan assignment was available in the reviewed cohorts. A city label can describe a facility, a nearby population center or a region. Converting it into a precise metropolitan comparison without a defensible geographic match would give that label more precision than it has. [E1](evidence-register.md#e1)

![Figure 5. Transportation, technology and healthcare contribute 68, 66 and 56 private ads, respectively.](figures/figure-05.svg)

Transportation led the 16 private industry groups with 68 ads, just ahead of technology with 66. Healthcare accounted for 56. I assigned these categories at the employer level. A company building autonomous vehicles could reasonably fall under transportation or technology. With a margin of two ads between those groups, the classification of a single employer could change their order.

The five largest employer labels account for 89 of 460 private ads (19.3%) and 68 of 376 federal ads (18.1%). The similar shares conceal a difference in what the labels mean. A federal label can cover a parent organization with several units. A private employer can recruit under several brands. I use concentration as a warning about how much a small group of sources can influence a result. It cannot establish how many independent hiring decisions occurred. [E1](evidence-register.md#e1)

## Technical skills and advertised compensation

In the federal pilot I used a rule-based extractor to group different names for the same skill and record the surrounding words. When the language was clear enough, the rules assigned a required or preferred label. Otherwise the mention stayed unclassified. The extractor marked statistics as required in five of the 22 announcements. A requirement near the list of degrees could still refer to degree eligibility. [E2](evidence-register.md#e2)

The rules ran without errors on all 25 federal texts available before the overlap check reduced the pilot to 22 ads. I don’t know how many requirements the rules missed. Estimating that error rate would take an independent reading of whole announcements, including passages where the extractor found nothing. I used the broader measure of skill mentions in the salary regression. [E2](evidence-register.md#e2)

For compensation, consider an employer who lists a separate range for each of several cities. An average across the cities can produce a midpoint the employer never advertised anywhere. I kept the ranges separate and excluded ads with more than one applicable range from summaries that needed a single midpoint.

![Figure 6. Of 460 private ads, 204 reported USD bounds, 111 were annualizable, 109 had a single usable range and 21 met the annual base screen.](figures/figure-06.svg)

Of the 460 private ads, 204 had reported USD pay fields. I could annualize a two-sided range for 111. Only 109 had a single usable range. Those included 99 yearly ranges and 10 hourly ranges. Converting the latter at 2,080 hours per year imposes a work schedule. Someone working a shorter contract would earn a different annual amount even at the advertised hourly rate. [E5](evidence-register.md#e5)

The remaining obstacle was often a missing unit. Of 65 ads with an explicit base-pay label, 44 had no supported pay period. That left 21 with annual base ranges. All 21 came from four employers. I classified these ranges from the available fields without independently confirming each one against an original employer record. [E5](evidence-register.md#e5)

The federal archive had usable ranges on 374 of 376 ads. The other two explicitly described unpaid work. Even the usable ranges left open what components of compensation they included. Subtracting a federal midpoint from a private base salary would combine different pay definitions with different occupations, locations and observation periods. I withheld that comparison. [E5](evidence-register.md#e5) [E6](evidence-register.md#e6)

## What the salary regressions found

Of the 373 federal Data Scientist ads, two were unpaid. I fitted the regression on the other 371. For each I took the midpoint of the advertised annual range. An ad spanning several federal grades can cover a wide range, so the midpoint may be far from the starting pay for any particular grade. [E6](evidence-register.md#e6)

I used the natural logarithm of the midpoint as the outcome in an ordinary least squares regression. The controls included calendar half-year, geography, mentions of degrees and duration, and the logarithm of cleaned word count. I included the eligible skills together. A longer ad has more opportunities to mention a tool, and employers often list related tools together. These controls partly account for both patterns.

I converted a coefficient back to a percentage using 100 × (exp(β) − 1). This describes the adjusted difference in geometric midpoints between ads with and without the mention, holding the modeled variables fixed. A job seeker cannot reproduce that comparison by adding the skill to a résumé. A specialized team, a senior grade or a particular pay schedule could influence both the wording and the advertised salary.

Employers often reuse templates and pay schedules. Treating every announcement from the same employer as entirely independent could understate uncertainty. I allowed errors to be correlated within the 126 employer labels using clustered standard errors. Labels are imperfect boundaries, particularly where agencies share pay rules. That leaves uncertainty the intervals may not fully capture. [E6](evidence-register.md#e6)

![Figure 7. Adjusted salary associations for eight skill mentions with pointwise 95% confidence intervals. None met the multiple-testing threshold.](figures/figure-07.svg)

Machine learning appeared in 138 of the 371 ads. The adjusted difference in geometric midpoints was +5.78%, with a pointwise 95% confidence interval from +0.09% to +11.80%. The two-sided p-value was 0.0466. On its own, that row looks like evidence of a positive association. [E7](evidence-register.md#e7)

I had eight chances to find a small p-value. To account for the full set of tests, I used the Benjamini–Hochberg procedure. The adjusted p-value for machine learning rose to 0.1864. The smallest adjusted p-value, 0.0915 for data visualization, also exceeded the 5% false discovery rate threshold. That explains why Figure 7 shows individual intervals that exclude zero even though no association cleared the threshold for the set. [E7](evidence-register.md#e7)

How much uncertainty remains depends on the skill. For Python, the estimate was −6.86%, with a pointwise interval from −16.51% to +3.90%. A fairly large negative association and a modest positive one are both consistent with those data. The test leaves the direction unresolved. [E7](evidence-register.md#e7)

The data visualization result depended on how I counted ads. I put the possible repeats back for a diagnostic run. The adjusted p-value fell to about 0.03, below the threshold. A hiring campaign that appears repeatedly gets more weight in that calculation. I kept the screened result because the unit I set out to study was a distinct advertisement. [E7](evidence-register.md#e7)

## Predicting a range midpoint

A simple way to estimate the midpoint of a new ad is to take the median of the midpoints in earlier ads. I used that as a benchmark for six alternatives, including models that could use details about the job and the skills it mentioned.

For this experiment I returned to all 374 paid federal ads. I ordered them by time and removed later observations linked to earlier ones through employer and location groupings, requisitions or similar descriptions. A model that recognizes a previously seen hiring campaign may look unusually accurate on a random split. The stricter approach also discards some genuine repeat hiring, so it changes the prediction task. [E8](evidence-register.md#e8)

The screen removed 125 ads. I used 138 for initial training, 39 for validation and 45 for calibrating uncertainty. The final 27 came from 2025. I fitted preprocessing on training data, selected the learned model by validation mean absolute error and refitted on the combined training and validation records. I kept the final test outcomes outside those decisions.

![Figure 8. Seven federal midpoint predictors evaluated on 27 held-out ads. XGBoost had a mean absolute error of USD 24,179.](figures/figure-08.svg)

On the 27 test ads, the median prediction missed the advertised midpoint by $25,261 on average, counting errors in either direction equally. XGBoost, the model I selected on the validation set, missed by $24,179. The difference in mean absolute error was $1,082. [E8](evidence-register.md#e8)

On the validation set, about five dollars in mean absolute error separated XGBoost from random forest. Even the choice of how to summarize errors mattered. On the final test, ridge regression had a smaller median absolute error than XGBoost. A few large misses can move the mean considerably while barely changing the median.

Only nine of the 27 test ads met the criteria for a prediction in the application. The $24,179 average includes the other 18, so it tells us little about the error a user would typically see. The nominal 90% prediction interval was $87,693 wide and covered 23 of the 27 outcomes. I set a minimum of 50 test cases for releasing intervals and withheld this one. The experiment covers advertised midpoints only. [E8](evidence-register.md#e8)

## Finding relevant work with AI

A search for cloud infrastructure might turn up an ad that names a cloud platform without ever using the phrase “cloud infrastructure.” Full-text search favors matching words. Vector search measures how close the query and the ad are in a numerical representation of their meaning. I compared both methods with a third that combines their rankings.

I indexed the 376 federal announcements and evaluated ten queries. Each query was paired with a skill in the taxonomy. I counted an announcement as relevant if the rule-based extractor had tagged that skill. This provided a consistent reference across rankings. It also gave the evaluation a blind spot. A posting can describe the relevant work using language that the tagger never learned to recognize. [E9](evidence-register.md#e9)

![Figure 9. Hybrid retrieval averaged 0.839 NDCG at rank five, compared with 0.765 for full text and 0.703 for vectors under automatic judgments.](figures/figure-09.svg)

I scored the first five results using normalized discounted cumulative gain (NDCG@5). An ad earns more credit near the top of the list, and the score is relative to the best possible order given the tags. In the PostgreSQL experiment using PGlite, full-text search averaged 0.765 and vector search averaged 0.703. Reciprocal rank fusion, which gives an ad credit for ranking highly on either list, averaged 0.839. [E9](evidence-register.md#e9)

The degree list in the January pilot illustrates the problem with this test. A search for statistics could earn credit for returning an ad solely because the agency accepts a statistics degree. A candidate looking for work in statistical modeling might reasonably skip that result.

I tested the local career assistant separately. It passed 15 authored checks covering calculations, evidence links, unsupported questions, attempts to override instructions and comparisons involving fictional résumés. I used some of those cases while improving the system. They are regression checks for known behaviors. I have no independent human evaluation of recommendation quality and no live hosted language model benchmark. [E9](evidence-register.md#e9)

## Checking the published counts

When an employer revises a pay range, the database can keep both observations under one posting identity. Each observation carries a source and collection time. The screening decision determines whether the ad enters the sample. If a board fails to respond during collection, the listing’s status remains unresolved.

For this article I reopened the local database in read-only mode. I compared the keys of the combined records with those of the two constituent samples and checked that each retained key appeared once. I matched the saved federal data fingerprint across the statistical estimates, prediction evaluation, search results and career checks. The figures use reviewed aggregate files so a reader can redraw them without obtaining the underlying descriptions. [E11](evidence-register.md#e11)

The distinction matters when someone asks the application to explain a result. It can count private ads with pay ranges directly from the stored fields. To show why a job matched a particular skill, it needs a passage from the announcement. Only the federal collection has that text.

A separate synthetic dataset exercises the interface. I excluded it from every research denominator. The local software checks establish that the tested release behaves as expected. They cannot certify that a salary label is accurate or that a hiring manager would agree with the extraction rules.

## Where the evidence runs out

Suppose I wanted to publish the percentage of ads mentioning Python. Using 836 as the denominator would quietly count all 460 private listings as ads that never mentioned Python. I have no way to tell how many did. A valid estimate from the available text would have to be labeled as federal. [E1](evidence-register.md#e1)

Missing pay has a similar ambiguity. The two private feeds differ in how often they carry usable dollar fields. An absent value could reflect what the employer wrote, what the board exposed or what survived the data transformation. Estimating the effect of salary transparency would require separating those explanations and identifying the policies that applied to each posting.

The federal archive covers announcements published during a fixed period. The private snapshot includes whatever was still visible on one day. An ad that stays open for months has more chances to appear in a snapshot than one that closes after a week. Grouping the surviving listings by their original posting dates would leave out all the ads that had already closed.

That makes the apparent shift from federal data science jobs to private engineering jobs impossible to interpret as a trend. Studying whether employers ask for more skills over time would also require comparable descriptions from each period. Longer ads alone could push up the number of skills the extractor finds.

## A follow-up study

The first priority is permission to collect descriptions from a stable group of employers. For each listing I’d request a persistent identifier, location, publication and revision dates, and separate fields for base pay and variable compensation. Given how few companies supplied the usable base ranges here, an additional employer with clear pay records could be worth more to the study than hundreds of new titles.

An independent review could start with a sample of borderline titles, including ads the screening rules rejected. Readers would mark the passage supporting each requirement. When a reader and the extractor disagree, those passages would help distinguish a missing dictionary entry from a difference of opinion about what the employer expects.

Tracking changes over time would mean logging successful visits to each board and separating ads already open on the first visit from those that appear later. With the same employers and extraction rules across periods, I could then check how much of any increase in skill counts survives adjustment for ad length and occupation.

The same reviewers could assess a pooled list of search results without knowing which method found each ad. I’d ask them to judge the match first, then read the assistant’s advice and identify the passage supporting it. A system can find the right announcement and still misread it.

## Conclusion

If I were looking for a machine learning engineering job, I’d start with the private boards in this study. They accounted for all 134 ads I found in that category. If I were negotiating an offer, I’d want to know whether the employer was one of the four that supplied an explicit annual base range. A benchmark drawn from those four companies could tell me very little about a fifth.

For someone deciding whether to take a statistics course, I’d go back to the six announcements that still mentioned the subject after I removed the degree list. The next step is to read what those agencies expect someone to do on the job.

## References and research transparency

The [evidence register](evidence-register.md) traces each figure and numerical claim to the reviewed releases. The [references](references.md) cover source permissions and explain how to reproduce the analysis. I used saved model evaluations. The publication excludes employer descriptions.


