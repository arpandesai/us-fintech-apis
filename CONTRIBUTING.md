# Contributing

Thanks for helping keep this directory accurate. Corrections matter more than additions: an out-of-date listing costs developers more than a missing one.

## Suggest a change without editing files

Open an issue:

- [Add an API](../../issues/new?template=add-api.yml)
- [Fix an outdated listing](../../issues/new?template=update-api.yml)

## Edit the data yourself

1. Find the category file in [`data/apis/`](data/apis). Each file is one category; [`data/categories.yaml`](data/categories.yaml) lists them.
2. Add or edit an entry. The fields are described in [`schema/api.schema.json`](schema/api.schema.json):

   ```yaml
   - id: example-api                 # lowercase, hyphenated, unique across the whole directory
     name: Example API               # as the provider writes it
     provider: Example Inc.
     summary: "What it does, in 25 words or fewer, in your own words."
     capabilities:
       - Two to six short, factual capabilities
       - Not marketing claims
     best_for: "Who gets the most out of it."
     website: https://example.com/
     docs: https://docs.example.com/  # official docs; use the website if docs are not public
     pricing: https://example.com/pricing  # only if a public pricing page exists
     sandbox: self-serve             # self-serve, free-tier or on-request; leave out if unsure
     coverage: US                    # US, "US, CA" or "US + global"
     notes:                          # optional: renames, acquisitions, integration gotchas
       - "Each note must be checkable in public sources."
   ```

3. Run the checks locally:

   ```bash
   pip install -r requirements.txt
   python scripts/build.py --check
   ```

4. Open a pull request. You do not need to regenerate `README.md`, `categories/`, `apis/` or the llms files; that happens automatically after merge.

## What gets listed

- A documented API that US companies can integrate with today.
- The provider is operating. Shut-down or sunset products are removed.
- One entry per distinct product. A company with products in different categories can have one entry in each.

## Writing rules

- Describe what the API does, not how good it is. No "leading", "best-in-class" or "revolutionary".
- Do not copy text from the provider's site.
- Every link must point to the provider's own domain. No affiliate or tracking links.
- Leave a field out rather than guess. "See docs" is better than a wrong answer.

## For providers

You are welcome to correct your own listing. Please say in the pull request that you work for the provider. Listings are never paid and stay sorted A to Z.
