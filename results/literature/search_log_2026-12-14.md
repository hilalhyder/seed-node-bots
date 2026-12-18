# Literature search record, 2026-12-14

Question: has anyone measured how bots or fake accounts degrade the choice of spreading seeds, across methods?

## Google Scholar (run by the author; first two pages viewed as screenshots unless noted)
| Search | Results shown by Scholar |
|---|---|
| "seed selection" ("social bots" OR sybil OR "inauthentic accounts") "social network" | about 82 |
| "influence maximization" "social bots" | about 195 |
| "influence maximization" "sybil" | about 147 |
| "influence maximization" "fake accounts" | about 128 |
| "influential spreaders" "bots" (search box and count not visible in the screenshots) | not recorded |
A first attempt with OR was not parsed as intended by Scholar and is not counted.

## Open indexes (run by script): 831 distinct papers, 49 with both a fake-account term and an influence term
Phrase pairs in title and abstract, from 2010, in OpenAlex and arXiv; six free-text searches in Crossref (top 60 each);
one in Semantic Scholar (the other five were refused by its rate limit); papers citing TrueTop (51), Bot stamina (42),
Bots in Nets (28) and Link farming (200), as listed by OpenAlex.

Counts per search:
```
OpenAlex | "influence maximization" AND "social bots" | 0
arXiv | "influence maximization" AND "social bots" | 0
OpenAlex | "influence maximization" AND "sybil" | 2
arXiv | "influence maximization" AND "sybil" | 0
OpenAlex | "influence maximization" AND "fake accounts" | 1
arXiv | "influence maximization" AND "fake accounts" | 1
OpenAlex | "influence maximization" AND "fake followers" | 0
arXiv | "influence maximization" AND "fake followers" | 0
OpenAlex | "influence maximization" AND "inauthentic accounts" | 0
arXiv | "influence maximization" AND "inauthentic accounts" | 0
OpenAlex | "influence maximization" AND "node injection" | 0
arXiv | "influence maximization" AND "node injection" | 0
OpenAlex | "seed selection" AND "social bots" | 1
arXiv | "seed selection" AND "social bots" | 0
OpenAlex | "seed selection" AND "sybil" | 3
arXiv | "seed selection" AND "sybil" | 0
OpenAlex | "seed selection" AND "fake accounts" | 0
arXiv | "seed selection" AND "fake accounts" | 0
OpenAlex | "seed selection" AND "fake followers" | 0
arXiv | "seed selection" AND "fake followers" | 0
OpenAlex | "seed selection" AND "inauthentic accounts" | 0
arXiv | "seed selection" AND "inauthentic accounts" | 0
OpenAlex | "seed selection" AND "node injection" | 0
arXiv | "seed selection" AND "node injection" | 0
OpenAlex | "influential spreaders" AND "social bots" | 1
arXiv | "influential spreaders" AND "social bots" | 0
OpenAlex | "influential spreaders" AND "sybil" | 0
arXiv | "influential spreaders" AND "sybil" | 0
OpenAlex | "influential spreaders" AND "fake accounts" | 0
arXiv | "influential spreaders" AND "fake accounts" | 0
OpenAlex | "influential spreaders" AND "fake followers" | 0
arXiv | "influential spreaders" AND "fake followers" | 0
OpenAlex | "influential spreaders" AND "inauthentic accounts" | 0
arXiv | "influential spreaders" AND "inauthentic accounts" | 0
OpenAlex | "influential spreaders" AND "node injection" | 0
arXiv | "influential spreaders" AND "node injection" | 0
OpenAlex | "influential nodes" AND "social bots" | 0
arXiv | "influential nodes" AND "social bots" | 0
OpenAlex | "influential nodes" AND "sybil" | 5
arXiv | "influential nodes" AND "sybil" | 1
OpenAlex | "influential nodes" AND "fake accounts" | 1
arXiv | "influential nodes" AND "fake accounts" | 0
OpenAlex | "influential nodes" AND "fake followers" | 0
arXiv | "influential nodes" AND "fake followers" | 0
OpenAlex | "influential nodes" AND "inauthentic accounts" | 0
arXiv | "influential nodes" AND "inauthentic accounts" | 0
OpenAlex | "influential nodes" AND "node injection" | 0
arXiv | "influential nodes" AND "node injection" | 0
OpenAlex | "influential users" AND "social bots" | 4
arXiv | "influential users" AND "social bots" | 0
OpenAlex | "influential users" AND "sybil" | 1
arXiv | "influential users" AND "sybil" | 1
OpenAlex | "influential users" AND "fake accounts" | 2
arXiv | "influential users" AND "fake accounts" | 1
OpenAlex | "influential users" AND "fake followers" | 0
arXiv | "influential users" AND "fake followers" | 0
OpenAlex | "influential users" AND "inauthentic accounts" | 0
arXiv | "influential users" AND "inauthentic accounts" | 0
OpenAlex | "influential users" AND "node injection" | 0
arXiv | "influential users" AND "node injection" | 0
OpenAlex | "centrality" AND "social bots" | 39
arXiv | "centrality" AND "social bots" | 5
OpenAlex | "centrality" AND "sybil" | 271
arXiv | "centrality" AND "sybil" | 40
OpenAlex | "centrality" AND "fake accounts" | 23
arXiv | "centrality" AND "fake accounts" | 0
OpenAlex | "centrality" AND "fake followers" | 3
arXiv | "centrality" AND "fake followers" | 0
OpenAlex | "centrality" AND "inauthentic accounts" | 2
arXiv | "centrality" AND "inauthentic accounts" | 3
OpenAlex | "centrality" AND "node injection" | 13
arXiv | "centrality" AND "node injection" | 1
SemanticScholar | influence maximization social bots | 12895
Crossref | influence maximization social bots | top 60 read
SemanticScholar | influence maximization sybil attack | FAILED HTTP Error 429: 
Crossref | influence maximization sybil attack | top 60 read
SemanticScholar | seed selection fake accounts social network | FAILED HTTP Error 429: 
Crossref | seed selection fake accounts social network | top 60 read
SemanticScholar | influential spreaders bots robustness | FAILED HTTP Error 429: 
Crossref | influential spreaders bots robustness | top 60 read
SemanticScholar | centrality sybil attack k-shell pagerank | FAILED HTTP Error 429: 
Crossref | centrality sybil attack k-shell pagerank | top 60 read
SemanticScholar | influence maximization poisoning attack fake nodes | FAILED HTTP Error 429: 
Crossref | influence maximization poisoning attack fake nodes | top 60 read
citedby | TrueTop | 51
citedby | BotStamina | 42
citedby | BotsInNets | 28
citedby | LinkFarming | 200
citedby | SybilCentrality | 0
```

## Closest work found (read: abstract only unless noted)
- Sybil-aware least cost rumor blocking in social networks, GLOBECOM 2014, 10.1109/glocom.2014.7036888. Reports that Sybil users
  cut rumour-blocking effectiveness by 30% on Twitter data. Closest result; full text not yet read.
- TrueTop, 2015, arXiv 1504.04663 (parts of full text read). Sybil-resilient influence ranking from retweets and mentions.
- Sybil Attacks on Centrality Measures, WWW 2026, 10.1145/3774904.3792561. Fake identities used to hide importance.
- Disparity in Influence, arXiv 2611.20225, Nov 2026 (parts of full text read). Names Sybil injection as future work.
- A Robustness Enhancement Strategy for Structure-Sensitive Tasks, TKDE 2026, 10.1109/tkde.2026.3708861. Graph perturbations tested on
  influence maximization; abstract does not mention bots.
- Understanding and Combating Link Farming in the Twitter Social Network, WWW 2012 (parts of full text read).
- The Rise of Social Botnets, TDSC 2016 (parts of full text read).
