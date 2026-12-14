# Luganda Data Sources — Catalog

Candidate sources to grow the three pipelines, grouped by the kind of data we
already have. For each: the link, roughly what it adds, and a license note.
Pull order and cleaning go through `scripts/clean_corpus.py` -> `data/processed/corpus/`.

LEGEND  ✅ open/clear license   ⚠️ verify license on the page before training
Record counts are approximate — confirm on the source page.

---

## 1. Storybooks  (we have: African storybooks ~2,744)
- ✅ **Global African Storybook — source repo** — hundreds of openly-licensed
  storybooks incl. Luganda, in structured text. CC BY.
  https://github.com/global-asp/asp-source
- ✅ **African Storybook (Uganda shelf)** — browse/download Luganda stories.
  https://global-asp.github.io/storybooks-uganda/about  ·  https://my.africanstorybook.org
- ⚠️ **tiny-stories-luganda (Hugging Face)** — short Luganda stories dataset.
  https://huggingface.co/datasets/henryhale/tiny-stories-luganda

## 2. News / agriculture  (we have: Bukedde ~1,302, Zenodo news 89k)
- ⚠️ **Luganda news articles (Hugging Face)** — scraped Luganda news articles.
  https://huggingface.co/datasets/allandclive/Luganda_news_articles
- ✅ **MasakhaNEWS (Masakhane)** — Luganda (lug) news with topic labels; good
  for the Business/Research modes. Research-friendly license.
  https://huggingface.co/datasets/masakhane/masakhanews
  Example pipeline using it: https://github.com/Burabyo/luganda-news-classifier
- ✅ **Luganda Monolingual Corpus (Zenodo)** — 100k news sentences (ALREADY PULLED).
  https://zenodo.org/records/7141090

## 3. Social / street Luganda  (we have: Twitter ~1,337)
- NOTE: clean, openly-licensed Luganda social datasets are scarce. Best current
  source is the Data4Good Twitter set we already have. Expand later via the
  manual YouTube-comments route rather than scraping X (ToS risk).
- ⚠️ **AfriSenti (Masakhane)** — African-language sentiment tweets; check whether
  the current release includes Luganda before relying on it.
  https://huggingface.co/datasets/shmuhammad/AfriSenti

## 4. Wikipedia / knowledge  (we have: agriculture Wikipedia ~603)
- ✅ **Full Luganda Wikipedia dump (official)** — ALL Luganda articles, not just
  agriculture. Great for the Knowledge pipeline / RAG. CC BY-SA.
  https://dumps.wikimedia.org/lgwiki/   (mirror: https://cdimage.debian.org/mirror/wikimedia.org/dumps/lgwiki/ )
- ✅ **Luganda Wikipedia (Hugging Face, pre-parsed)** — easier than the raw dump.
  https://huggingface.co/datasets/wikimedia/wikipedia  (config: 20231101.lg)
  https://huggingface.co/wikilangs/lg

## 5. Novels / prose / literature  (we have: Animal Farm ~2,625)
- ⚠️ **Luganda prose (Hugging Face)** — longer-form Luganda prose.
  https://huggingface.co/datasets/ai4ug/luganda_prose
- ✅ **A Handbook of Luganda (public domain PDF)** — grammar + text samples.
  https://download.osmand.net/wiki/File:A_Handbook_of_Luganda.pdf
- ✅ **Public-domain Uganda books (UPenn Online Books index)** — older Luganda
  texts, many public domain.
  https://onlinebooks.library.upenn.edu/webbin/who/Uganda
- (We already have: `data/engero.txt` proverbs; Pilkington dictionary.)

## 6. Bible / religious  (we have: Bible 29,680 verses — quarantined)
- ⚠️ **ebible.org — Luganda** — full Bible text/PDF. Biblica editions are
  COPYRIGHTED; use only public-domain/older editions or get permission.
  https://ebible.org/scriptures/details.php?id=lug
- ⚠️ **find.bible — Open Luganda Contemporary Bible (LUGBIB)** — check its license.
  https://find.bible/bibles/LUGBIB/

---

## BONUS — Intelligence pipeline (instructions / Q&A), not just raw text
- ⚠️ **Luganda Q&A pairs (Hugging Face)** — question/answer pairs; directly useful
  for teaching the model to answer, not just speak.
  https://huggingface.co/datasets/ai4ug/luganda_qa_pairs
- ⚠️ **Luganda–English parallel (Hugging Face)** — translation pairs.
  https://huggingface.co/datasets/pkyoyetera/luganda_english_dataset
- ✅ **Sunbird SALT archive** — multi-way parallel, 5 Ugandan languages (partly used).
  https://github.com/SunbirdAI/salt-data-archive

## Speech (voice — Phase 2)
- ✅ Sunbird ASR (whisper-large-v3-salt) — already validated (~14% WER)
- ⚠️ Makerere Radio Speech Corpus — https://arxiv.org/abs/2206.09790
- ✅ Mozilla Common Voice (Luganda) — https://commonvoice.mozilla.org/lg

---

### How to pull (reminder)
- GitHub + Hugging Face download fine from the cloud workspace.
- Zenodo and some sites are blocked there — for those, Gerald downloads the file
  and drops it in chat, OR adds the domain under claude.ai Settings > Capabilities.
- Every new source lands in `data/external/<name>/`, then
  `scripts/clean_corpus.py` cleans it into `data/processed/corpus/`.
- QUARANTINE anything whose upstream license isn't clearly open until decided.
