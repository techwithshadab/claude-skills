# Icon sources by provider

Load this when you need to **source a new icon** — a provider the figure has not used before, a
pack that may have gone stale, or a vendor you suspect publishes nothing. The rules that apply to
every figure are in `SKILL.md`; this file is the lookup behind them, kept separate because it is
long, it changes on vendors' release schedules rather than ours, and most figures never need it.

What a row is for: where the artwork actually comes from, what is already shipped in
`examples/icons/`, and the trap that wasted time last time. Several of these were established by
checking rather than assuming, and the checking is recorded so nobody repeats it.

Add every new icon to the project's `fetch.sh` before using it. A missing file renders as a blank
square, so the fetch script doubles as the inventory.

| Provider / kind | Source | Notes |
|---|---|---|
| AWS | AWS Architecture Icons package, https://aws.amazon.com/architecture/icons/ | Link changes per release, pass it to the fetch script. Service icons (64) for services, resource icons (48) for sub-resources (NAT, ALB, flow logs, parameter store), general icons for actors (users, email, magnifying glass), group icons for cloud/VPC/subnet boxes. **The general and resource sets ship Light and Dark variants and the filenames look interchangeable.** The Dark variants are white line art for dark grounds: on a light or cream ground they render as nothing at all, and the node looks like a missing icon rather than a wrong one. Always take `Res_48_Light`. Audit the whole set with `grep -l '_48_Dark<' icons/aws/*.svg`, which must return nothing; recolour a stray by replacing `fill="#FFFFFF"` with `fill="#232F3D"`, which is exactly what the Light variant is |
| Azure | Azure Architecture Icons, https://learn.microsoft.com/azure/architecture/icons/ | **32 shipped in `examples/icons/azure/`.** Official package, ~670 SVGs named `NNNNN-icon-service-<Name>.svg`; the number is a release-specific prefix, so `fetch_icons_multicloud.sh` matches on the `<Name>` part. Note Microsoft's renames: Active Directory is now **Entra**, Data Factory is `Data-Factories`, Service Bus is `Azure-Service-Bus`. Simple Icons carries **no** Microsoft marks (trademark policy), so there is no Azure brand glyph — use a service icon |
| Google Cloud | Google Cloud architecture icons, https://cloud.google.com/icons | **41 shipped in `examples/icons/gcp/`.** Google gates its own zip behind a click-through, so these come from the diagrams project's mirror of the official set — PNG, transparent, ~1000px, so keep them at 2x like Loki and Tempo. `googlecloud.svg` (root) is the brand mark. Use Google's product names verbatim |
| Kubernetes | https://github.com/kubernetes/community/tree/master/icons | Resource icons (pod, deployment, service, ingress) with labels; the helm mark from the Helm project |
| Data platform & SaaS (Snowflake, Databricks, Airflow, Spark, Kafka, Flink, Hadoop, Looker, Kubernetes, Terraform, MongoDB, Redis, Elasticsearch, ClickHouse, DuckDB, Neo4j, MySQL) | **Shipped at the root of `examples/icons/`.** Simple Icons (`https://cdn.simpleicons.org/<slug>`); Apache projects use the `apache` prefix (`apacheairflow`, `apachekafka`, `apachespark`, `apacheflink`, `apachehadoop`) | Monochrome, so they take the figure's text colour. Respect vendor colour and clear-space rules when a figure uses brand colour |
| **Databricks** | **23 shipped in `examples/icons/databricks/`** | Databricks publishes no icon deck. These come from `oieduardorabelo/databricks-architecture-icons` (MIT), which packages Databricks' *own* SVGs — its `icons/sources/MANIFEST.md` gives a `www.databricks.com` origin URL per file, and spot-checking those URLs returns 200. 71 products available; the fetch list takes the ones a platform diagram actually needs |
| **Snowflake** | **21 shipped in `examples/icons/snowflake/`** | Snowflake's brand page ships icons only inside a **PowerPoint template** — they are PPT vector shapes, so nothing extractable (the .potx holds 44 PNGs, none of them the icons). These come from `sfc-gh-jcrittenden/snowflake-icons`, a Snowflake employee's repo (`sfc-gh-` is their staff prefix) holding 285 files in Snowflake's own `Snowflake_ICON_*` naming and brand blue `#29b5e8`. ⚠️ **No licence file.** Genuine artwork, but unlicensed distribution: fine for internal diagrams, get clearance before publishing externally. Only ~13 are true product icons (Snowpark, Cortex, Horizon, Iceberg/Dynamic Tables, the Warehouse family); the rest are concept glyphs |
| **dbt** | dbt Labs' GitHub avatar (`github.com/dbt-labs.png`) | dbt publishes no icon and is **not on Simple Icons** (404 at the last check), so the avatar is the only official artwork. It ships as an opaque black tile, which breaks the no-background-behind-a-mark rule, so `fetch_icons_multicloud.sh` keys out near-black pixels after downloading. The logo is orange on black, so that is safe. Needs Pillow. |
| **SAP** | Corporate mark only (`sap.svg`, Simple Icons) | **SAP publishes no architecture icon set.** Fiori is a UI icon font, not service icons. Draw SAP systems (S/4HANA, BW, Datasphere, BTP) as labelled boxes carrying the SAP mark — never invent a per-product glyph. The same rule applies to any vendor without a published set |
| Open-source tools (Grafana, Prometheus, Tempo, Loki, PostgreSQL, Redis/Valkey, nginx, FastAPI, Python, OpenTelemetry, LangChain, LangGraph, MCP, Docker, Terraform) | The project's own repository or site (logo in `docs/` or a brand page); Simple Icons as the fallback | Some projects ship only PNG (Loki, Tempo): keep them at 2x and mark them in the README |
| AI model providers and frameworks (Bedrock, Nova, Claude/Anthropic, OpenAI, Gemini, Strands) | Provider's pack (Bedrock and Nova are in the AWS pack); vendor brand page; the project's GitHub avatar as the last resort | Do not invent a mark for a model; if none exists, use the provider's mark and the model name as the label |
| Actors and generic things (users, operators, browser, email, documents, feeds, internet, camera) | The cloud provider's general/resource icon set of the figure's main provider, so the style matches | Keep line-art icons the figure's text colour; do not mix filled and outlined styles in one box |


## The _Dark / _Light suffix means opposite things in two AWS sets

This is the trap that cost the most time, twice, and it is not a mistake anyone makes once.

In the **resource and general icon sets**, `Res_48_Dark/Res_<Name>_48_Dark.svg` is artwork *for* a
dark background: white line art. Drop it on a light or cream ground and the node renders as
nothing. In the **architecture group set**, `<Name>_32_Dark.svg` is the dark-coloured artwork,
which is what you want on a light ground. Same suffix, opposite meaning, one package.

Which means there is no single right answer, only a right answer *for this figure's ground*.
`fetch_icons.sh` takes `ICON_VARIANT` and defaults to `Dark`, because the example and template
figures here are dark-themed (`#0B1F33`); a light or cream figure needs `ICON_VARIANT=Light`.
Group icons are left on `_Dark` either way, and the script carries a comment saying so, because
it reads like an inconsistency and the obvious "fix" breaks one of the two sets.

Verify after any refresh, against the ground you are actually drawing on:
`python3 scripts/validate_icons.py --ground light icons/`. It fails a general icon whose only
fill is `#FFFFFF`, which is the structural signature of white line art. To rescue a stray rather
than refetch, replace `fill="#FFFFFF"` with `fill="#232F3D"`.

This was got wrong in both directions before it was understood: once by shipping Dark icons onto
a cream figure, where 30 of them rendered as nothing, and once by "fixing" the fetch script to
force Light, which would have blanked every general icon in the dark example.

## Refreshing the packs

The failure mode here is silence: a stale pack keeps working, so nothing errors and nothing warns,
and the figure quietly uses icons from a set the vendor has moved on from.

**Azure is pinned to a version in the URL** that `fetch_icons_multicloud.sh` takes as `$1`. It was
on V19 for five releases before anyone noticed; V24 (714 icons, up from 667) was current when last
checked on **15 September 2026**. Microsoft ships a new pack every few months and leaves the old
links live, so probe `V25`, `V26` and so on, and pass the newest. Update the date on this line when
you do.

**AWS** changes its package link per release; pass the current one to `fetch_icons.sh`.

**Microsoft renames things** and the obvious guesses fail quietly: Active Directory is now Entra,
Data Factory is `Data-Factories`, Service Bus is `Azure-Service-Bus`. Seven of the first thirty-two
lookups missed on renames alone, so take icon names from the pack's own file tree rather than
inferring them. The same applies to Databricks, which uses `databricks-sql` and `lakeflow-jobs`
rather than the `dbsql` and `workflows` you would guess.

## Marks that do not exist anywhere, checked

Recording the dead ends is worth as much as recording the sources, because the next person's
first instinct is to search Simple Icons again.

| Wanted | Status | Use instead |
| --- | --- | --- |
| **OpenAI** | **Dropped from Simple Icons** (404), as is `chatgpt` | `openai.png`, the owner's GitHub avatar, de-tiled — scripted |
| **Salesforce** | **Dropped from Simple Icons** (404) | `salesforce.png`, owner avatar, de-tiled — scripted |
| **SonarQube** | `sonarqube` 404; Sonar renamed its products | `sonarqubeserver.svg` or `sonarqubecloud.svg`, both current on Simple Icons |
| **dbt** | Not on Simple Icons (404) | `dbt.png`, owner avatar, de-tiled — scripted |
| **LlamaIndex, Pinecone, Weaviate, Chroma, Langfuse, Kubeflow, Dagster** | Not on Simple Icons (404) | Owner avatars, de-tiled — all scripted |
| **Apache Iceberg** | Not on Simple Icons, but **publishes its own SVG** | `iceberg.svg` from `iceberg.apache.org` — scripted. Prefer a project's own artwork to its org avatar, which for an Apache project is the feather, not the product |
| **Redpanda, Coupa, Informatica, Kyriba** | Not on Simple Icons | Owner avatars, de-tiled and cropped — all scripted |
| **Debezium** | Not on Simple Icons; avatar has no flat background | **Deliberately not shipped.** `detile.py` cannot key a gradient out, and a coloured box behind a mark breaks the rule. Draw it as a labelled node |
| **LangSmith** | Not on Simple Icons; the org avatar is LangChain's, not LangSmith's | `langchain.svg`, with the product name in the label |
| **Any Microsoft mark** | Simple Icons carries none, on trademark grounds | An Azure service icon from `azure/` |

Simple Icons removes a mark when the owner asks, so a slug that worked last year can 404 today
and the fetch script's `|| echo "  MISSING"` is the only warning. Three majors have gone that way:
OpenAI, Salesforce and SonarQube. The fallback is the owner's **GitHub avatar**, which is still
the owner's own artwork, so it satisfies the rule in `SKILL.md`. Avatars arrive as a flat square
tile; `scripts/detile.py` keys the background out, because a coloured box behind a mark breaks
the figure's own rule and doing it by hand is a step that survives exactly one refresh. It keys
on the majority corner colour and refuses rather than damages an avatar with no flat background.

It then **crops to the mark and re-pads square**, which matters more than it sounds. An avatar is
designed with its own generous padding — Kyriba's logo is six per cent of its tile — so dropped
straight into a 44 px slot it renders a third the size of the icons beside it. Cropping makes the
slot mean the same thing for every icon, which is the entire point of a fixed grid.

Order of preference when a vendor is not on Simple Icons: the project's **own published artwork**
first (Apache Iceberg ships an SVG; an org avatar would have given the Apache feather), then the
**owner's avatar**, then a labelled node with a neutral resource icon. Never an invented glyph.

The `-light` suffix on a few root marks (`opentelemetry-light.svg`, `python-light.svg`,
`modelcontextprotocol-light.svg`) is a second copy recoloured to `#F1F4F5`, the dark template's
text colour, because those marks are near-black in their brand colour and disappear on the dark
ground. Simple Icons takes the colour as a path segment, so these are fetched rather than edited.
Note this is the **opposite** naming to AWS's: here `-light` means light-coloured artwork, for a
dark figure.

## When a vendor publishes nothing

SAP is the worked example and the pattern generalises. Fiori is a UI icon font, not a service
icon set, so there is nothing to draw an S/4HANA or BW glyph from. The answer is never to invent
one: use the corporate mark on a labelled box and let the label carry the product name. The same
holds for a model — no mark exists for a specific model, so use the provider's mark and put the
model name in the label.

Before concluding a vendor publishes nothing, check in this order, because the first two are
where the surprises were: a brand or press page (Snowflake's ships icons only inside a PowerPoint
template, and the .potx holds 44 PNGs none of which are the icons, because they are PPT vector
shapes); a vendor-staffed GitHub repo (Databricks' artwork reaches the world through
`oieduardorabelo/databricks-architecture-icons`, MIT, whose manifest gives a `databricks.com`
origin URL per file that still returns 200); then Simple Icons for the corporate mark. Note that
Simple Icons carries no Microsoft marks at all, on trademark grounds, so there is no Azure brand
glyph and a service icon has to stand in.

If the artwork is genuine but the distribution is unlicensed — the Snowflake set has no licence
file — it is fine for internal diagrams and needs clearance before anything published externally.
Record that in the diagrams README rather than in a memory.
