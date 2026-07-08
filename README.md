# OpenMRS Concepts Loader

Fetch concepts from an Open Concept Lab (OCL) collection and export them as OpenMRS-compatible CSV files.

## What it does

- Pulls all concepts from `https://app.openconceptlab.org/#/orgs/intuvance/collections/EXPS/` (or any configured org/collection)
- Splits them into 5 CSV files by data class: `misc.csv`, `finding.csv`, `diagnosis.csv`, `test.csv`, `question.csv`
- Headers match the OpenMRS Initializer format:

```
Uuid,Void/Retire,Fully specified name:en,Fully specified name:fr,Fully specified name:es,Short name:en,Short name:fr,Short name:es,Description:en,Description:fr,Description:es,Data class,Data type,_version:1,_order:1000
```

## Prerequisites

- Python 3.11+ (if running locally)
- OCL API token with read access to the collection
- Docker and Docker Compose (if running in Docker)
- An existing Docker network named `openmrs-network` (created by your OpenMRS stack)

## Configuration

| Environment Variable | Default                          | Description                            |
| -------------------- | -------------------------------- | -------------------------------------- |
| `AUTH_TOKEN`         | _(required)_                     | OCL API token                          |
| `OCL_API_BASE`       | `https://api.openconceptlab.org` | OCL API root URL                       |
| `OCL_ORG`            | `intuvance`                      | OCL organization owning the collection |
| `OCL_COLLECTION`     | `EXPS`                           | Collection short code                  |

## Running locally

```bash
cp .env.example .env
# Edit .env and set AUTH_TOKEN
pip install requests
python3 fetch_concepts.py
```

Output is written to the `./output` directory.

## Running with Docker

```bash
echo "AUTH_TOKEN=your-token-here" > .env
docker compose -p concepts-loader up -d --build
```

The container exits after writing CSVs. Output goes to the Docker named volume `openmrs-csv-output`.

## Copying CSVs before starting OpenMRS

From your OpenMRS start script:

```bash
docker cp openmrs-concepts-loader:/output ./openmrs-concepts
```

Or mount the same volume into your OpenMRS container in `docker-compose.yml`:

```yaml
services:
  openmrs:
    ...
    volumes:
      - openmrs-csv-output:/output
```

## Output files

| File            | Data class                     |
| --------------- | ------------------------------ |
| `misc.csv`      | Misc (and any unknown classes) |
| `finding.csv`   | Finding                        |
| `diagnosis.csv` | Diagnosis                      |
| `test.csv`      | Test                           |
| `question.csv`  | Question                       |
