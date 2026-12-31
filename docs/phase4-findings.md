# What 22 federal Data Scientist announcements tell us

**The clearest pattern is shared qualification language.** Every retained
announcement lists statistics among possible degree fields. That explains why
statistics leads the mention ranking. It does not establish that every hiring
team required statistics as a separate technical skill.

This is a January 2024 [USAJOBS historical announcements](https://developer.usajobs.gov/api-reference/get-api-historicjoa)
case study. It covers series 1560, one federal source and one normalized role.
The sample is too narrow to rank skills across U.S. employers or occupations.
No synthetic records enter these findings. See [limitations](phase4-limitations.md)
and [reproduction instructions](analytics.md).

## How the observed sample was selected

The historical query returned 54 announcements. Intake held 21 for ambiguous
geography, rejected one invalid record and verified 32 U.S. records. Six of
those had other titles and one was already marked as a likely duplicate.
A second check of the linked text set aside three more potential repeats
among 25 accepted announcements. The main analysis retains 22.

![Missing fields and posted locations](figures/coverage.png)

The 22 announcements span nine states and Washington, D.C. Eight were in D.C.,
three in Maryland and two each in Hawaii, Illinois and North Carolina. Arizona,
Connecticut, New Jersey, Rhode Island and Virginia contributed one apiece.
This distribution reflects which worksites were observed and resolved.

## Mentions, requirements and education

Counts below use all 22 retained postings with completed rule extraction.
A posting contributes at most once per term and once per priority. Labels
are provisional. An unspecified mention can coexist with a requirement.

| Skill | Mentioned | Required tag | Preferred tag |
| --- | ---: | ---: | ---: |
| Statistics | 22/22 | 5/22 | 0/22 |
| Machine learning | 6/22 | 0/22 | 1/22 |
| Data visualization | 5/22 | 0/22 | 0/22 |
| Python | 5/22 | 0/22 | 0/22 |
| R | 5/22 | 0/22 | 0/22 |
| SQL | 5/22 | 0/22 | 0/22 |
| Tableau | 4/22 | 0/22 | 0/22 |
| Natural language processing | 3/22 | 0/22 | 0/22 |

A text check found the sequence “mathematics, statistics, computer science”
in **22/22**. After removing that exact sequence wherever it appeared, only
**6/22** still contained the word “statistics”. This is a wording check, not
a revised estimate of mandatory skills. A required tag near that list can
refer to degree eligibility.
The extractor found bachelor's wording in 8/22, doctoral wording in 1/22 and
no matched degree level in 14/22. Labels overlap. An unspecified degree field
can still be an educational requirement.

One-year wording appeared in 18/22, and 3/22 had no recognized duration.
Duration phrases can describe prior grade experience, alternative qualifications
or other conditions. All 22 lacked structured experience years. Only one title
carried an explicit seniority label, principal. These data do not support skill
comparisons by career level or years of experience.

## Advertised compensation

![Skill counts and midpoint distribution](figures/mentions.png)

There were 21 closed annual USD ranges in 22 announcements. Their median
midpoint was **$135,658**. The median lower and upper bounds were $117,962
and $153,354 respectively. Twelve of the 21 midpoints fell between $125,000
inclusive and $150,000 exclusive. Omitting one paid announcement at a time
produced medians from $134,207.50 to $135,658. This sensitivity range is
descriptive and has no confidence level. The 22 records carry 17 distinct
hiring agency labels. Omitting each label in turn moved the median within
**$132,757 to $135,658**. This wider range shows why repeated hiring by the
same agency matters when assessing sensitivity. Agency labels may describe
offices or broader organizations.

Only D.C. cleared the five-range reporting threshold, with a median midpoint
of $142,623.50 across eight ranges. With no second qualifying jurisdiction
there is no supported state ranking. None of the 22 records had a verified
metro code or a classified work arrangement. Location, remote, hybrid and
on-site premiums cannot be estimated from this sample.

## Skill relationships

![Jaccard matrix and weighted skill network](figures/network.png)

Python and R occurred in exactly the same five announcements. Their joint
support was 5/22 (22.73%), conditional confidence was 5/5 (100%) in both
directions, Jaccard similarity was 1 and lift was 4.4. The text includes
lists of example languages and alternatives. The overlap is not evidence
that applicants must know both. Python and SQL appeared together in 3/22.
Their union covered seven announcements, giving Jaccard 3/7 and directional
confidence of 3/5 for each direction.

Keeping all 25 intake records changes Python, R and SQL to 7/25 each and
machine learning to 8/25. The median midpoint remains $135,658 across 24
ranges. This makes skill frequencies more sensitive to the overlap decision
than the median in this particular sample.

## Text clustering

![PCA views of the two document representations](figures/clusters.png)

All 12 fits used the same 22 documents. Higher silhouette indicates greater
separation in the chosen representation. Stability is median adjusted Rand
agreement between a complete fit and 25 refits on 17 documents each. The
brackets show the first and third quartiles.

| Representation | Algorithm | k | Cosine silhouette | Stability [Q1, Q3] | Group sizes |
| --- | --- | ---: | ---: | --- | --- |
| TF-IDF | K-means | 2 | 0.137 | 1.000 [0.764, 1.000] | 16, 6 |
| TF-IDF | K-means | 3 | 0.173 | 0.564 [0.514, 0.637] | 6, 13, 3 |
| TF-IDF | K-means | 4 | 0.235 | 0.576 [0.484, 0.728] | 11, 3, 2, 6 |
| TF-IDF | Average linkage | 2 | 0.100 | 1.000 [0.000, 1.000] | 21, 1 |
| TF-IDF | Average linkage | 3 | 0.127 | 0.331 [0.235, 1.000] | 19, 1, 2 |
| TF-IDF | Average linkage | 4 | 0.197 | 1.000 [0.755, 1.000] | 13, 6, 2, 1 |
| MiniLM | K-means | 2 | 0.508 | 0.758 [0.589, 1.000] | 4, 18 |
| MiniLM | K-means | 3 | 0.365 | 0.820 [0.725, 0.841] | 7, 3, 12 |
| MiniLM | K-means | 4 | 0.386 | 0.824 [0.644, 1.000] | 2, 7, 11, 2 |
| MiniLM | Average linkage | 2 | 0.583 | 1.000 [0.701, 1.000] | 20, 2 |
| MiniLM | Average linkage | 3 | 0.419 | 1.000 [0.424, 1.000] | 18, 2, 2 |
| MiniLM | Average linkage | 4 | 0.390 | 0.809 [0.595, 1.000] | 2, 12, 6, 2 |

The largest silhouette came from the MiniLM split of 20 versus two. Terms
distinguishing those groups included foreign education, accreditation and
qualification standards. TF-IDF also isolated wording about direct hiring
and resumes. A stable split can reflect a reused template or a small set of
outliers. **No cluster is assigned an occupational label.**
