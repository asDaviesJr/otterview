# OtterView

OtterView collects recent posts for an event hashtag from the X (Twitter) API, scores each post with Amazon Comprehend, stores the scores in DynamoDB, and shows them in a React page with a positive percentage and a letter grade. A Python command line script creates the AWS resources from a CloudFormation template, runs the collection Lambda, and starts an AWS Amplify build of the front end. The X API and the AWS stack are no longer available to this project, so this repository runs the front end against a small set of saved posts instead (see [Demo](#demo)).

## Course context

Team project for SWEN-514/614 at the Rochester Institute of Technology (RIT), Spring 2023. The original CloudFormation template points AWS Amplify at the course repository `swen-514-614-spr-2023-2/team-3`, so the code was written by a course team (team 3). This copy does not record who wrote which part.

## What it does

The code in this repository does the following.

- `otterview.py` asks for an event name and a collection time in seconds, then runs AWS CLI commands in order:
  1. `aws cloudformation deploy` with `ov_setup.yml` (stack `ov-stack`). Besides the Lambdas, table and API below, the template creates an Amplify app for the front end, connected to the team's GitHub repository with auto build on `main`, and asks Amplify to attach the custom domain `otterview.com`.
  2. `aws lambda invoke` on `ov-lambda` with the event name and collection time, saving the result to `response.json`, and prints the totals.
  3. `aws amplify update-app` to set `REACT_APP_ENV_API_URL` (the API Gateway URL from the stack outputs) and `REACT_APP_ENV_POS_PERCENT` (the positive percentage from step 2), then `aws amplify start-job` to rebuild the site, and prints the Amplify URL when the build finishes.
- `ov-lambda` (inline Python in `ov_setup.yml`) calls the X API v2 recent search endpoint for `#<event>` about once a second for the requested time, keeps unique posts, calls Comprehend `DetectSentiment` on each post, writes the post text and the Positive and Negative scores to the DynamoDB table `ov-database` in batches of 25, and returns the counts. A post counts as positive when its Positive score is higher than its Negative score; otherwise it counts as negative.
- `RetrieveItems` (inline Python in `ov_setup.yml`) scans the whole `ov-database` table and returns every item as JSON. API Gateway exposes it as `GET /` on the `prod` stage with CORS open to all origins.
- The React front end (`otterview-frontend`) fetches that URL when the page loads and shows:
  - a table of posts with their positive and negative scores,
  - a ring chart of the positive percentage with a grade (A at 90 or more, then B, C, D, E in steps of 10, F below 50),
  - the negative percentage (100 minus the positive percentage) and the number of posts returned.
- `TweetGrabbers/` holds two standalone collectors used to gather sample data. `superbowl_tweet_finder.py` fetches `#superbowl` posts once a minute and prepends new ones to `superbowl_tweets.txt` as `id,created_at,text` lines. `get_coachella_tweets.py` fetches `#coachella` posts once a minute and appends the raw response list to `coachella_tweets.txt`. Both run until stopped.
- `Data/demo/` holds 57 saved `#superbowl` posts from 13 February 2023 in the `id,created_at,text` format. The original code does not read these files; the demo in this repository does.

## How it works

### Original AWS design (from `ov_setup.yml`)

This is the design the template and `otterview.py` describe. It has not been deployed in 2026 and cannot run end to end without a paid X API plan and new tokens.

```mermaid
flowchart LR
    op["Operator running otterview.py"]
    cfn["CloudFormation stack ov-stack"]
    x["X API v2 recent search"]
    ovl["Lambda ov-lambda"]
    comp["Amazon Comprehend DetectSentiment"]
    ddb[("DynamoDB table ov-database")]
    ri["Lambda RetrieveItems"]
    api["API Gateway REST API, GET on prod stage"]
    gh["GitHub repository"]
    amp["AWS Amplify app ov-amplify"]
    web["React page in a browser"]

    op -->|"aws cloudformation deploy"| cfn
    cfn -.->|creates| ovl
    cfn -.->|creates| ddb
    cfn -.->|creates| ri
    cfn -.->|creates| api
    cfn -.->|creates| amp
    op -->|"aws lambda invoke"| ovl
    ovl -->|"search for the event hashtag"| x
    ovl -->|"score each post"| comp
    ovl -->|BatchWriteItem| ddb
    op -->|"set API URL and positive percent, start build"| amp
    gh -->|"source, read with a GitHub token"| amp
    amp -->|"hosts the built site"| web
    web -->|"fetch on page load"| api
    api -->|"AWS_PROXY"| ri
    ri -->|"Scan"| ddb

    classDef aws fill:#ffe0b2,stroke:#e65100,color:#1f1f1f
    classDef ext fill:#e3f2fd,stroke:#1565c0,color:#1f1f1f
    classDef local fill:#e8f5e9,stroke:#2e7d32,color:#1f1f1f
    class cfn,ovl,comp,ddb,ri,api,amp aws
    class x,gh ext
    class op,web local
```

### Order of operations in `otterview.py`

```mermaid
sequenceDiagram
    participant Op as Operator
    participant Py as otterview.py
    participant CFN as CloudFormation
    participant L as ov-lambda
    participant X as X API
    participant C as Comprehend
    participant D as DynamoDB
    participant A as Amplify

    Op->>Py: event name and collection time
    Py->>CFN: deploy ov_setup.yml as ov-stack
    Py->>L: invoke with event_name and collection_time
    loop about once a second until collection time ends
        L->>X: recent search for the hashtag, last 60 seconds
    end
    L->>C: DetectSentiment for each post
    L->>D: write posts and scores
    L-->>Py: totals and POS_PERCENT in response.json
    Py->>A: update-app with API URL and POS_PERCENT
    Py->>A: start-job RELEASE on branch main
    Py->>A: poll status until SUCCEED
    Py-->>Op: print the Amplify site URL
```

### Demo in this repository

```mermaid
flowchart LR
    data["Data/demo saved posts"]
    build["demo/build_demo_data.py, VADER scoring"]
    json["demo-data.json in the RetrieveItems format"]
    pct["POS_PERCENT"]
    fe["npm run build"]
    srv["Static server on localhost"]
    shot["Screenshot"]

    data --> build
    build --> json
    build --> pct
    pct -->|"REACT_APP_ENV_POS_PERCENT"| fe
    json -->|"copied into the build"| fe
    fe --> srv
    srv --> shot

    classDef step fill:#e8f5e9,stroke:#2e7d32,color:#1f1f1f
    classDef file fill:#fff9c4,stroke:#f9a825,color:#1f1f1f
    class build,fe,srv step
    class data,json,pct,shot file
```

## Demo

![OtterView front end showing 57 saved Super Bowl posts](docs/screenshot.png)

The screenshot is the unchanged front end, built and served locally, reading 57 saved posts from `Data/demo`. Amazon Comprehend cannot be called offline, so `demo/build_demo_data.py` scores the posts with [VADER](https://github.com/cjhutto/vaderSentiment) instead. VADER's `pos` and `neg` values are proportions of positive and negative words, not the confidence scores Comprehend returns, so the numbers are not what the original system would have shown. The script uses the same positive or negative counting rule as `ov-lambda` and writes the same JSON keys that `RetrieveItems` returned.

Output of `python demo/build_demo_data.py --out otterview-frontend/public/demo-data.json --summary demo-summary.md` on the committed data:

```text
TOTAL=57
POSITIVE=26
NEGATIVE=31
POS_PERCENT=45.61
```

## Run locally

Requirements: Python 3.12 or newer, Node.js 22.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
python -m unittest discover -s demo -v

POS=$(python demo/build_demo_data.py --out otterview-frontend/public/demo-data.json | sed -n 's/^POS_PERCENT=//p')

cd otterview-frontend
npm ci
npm test -- --watchAll=false
REACT_APP_ENV_API_URL=demo-data.json REACT_APP_ENV_POS_PERCENT=$POS npm start
```

`npm start` serves the page at http://localhost:3000. For a production build, run `npm run build` with the same two variables (the build copies `public/demo-data.json` in) and serve the `build` folder with any static server, for example `python -m http.server 8080 --directory build`.

### Original AWS deployment (not tested in 2026)

This creates billable AWS resources and needs a paid X API plan. It is documented here for reference only.

1. Copy `.env.example` to `.env`, fill in `X_BEARER_TOKEN` and `GITHUB_ACCESS_TOKEN`, and export them.
2. Configure the AWS CLI for the target account.
3. Run `python otterview.py` from the repository root. Change the `RepositoryUrl` parameter in `ov_setup.yml` (or add it to the `--parameter-overrides` list in `otterview.py`) to point Amplify at a repository you control.

## CI

`.github/workflows/ci.yml` runs on pushes to `main`, pull requests and manual runs. All actions are pinned to commit SHAs and the workflow token is read only.

| Job | What it does |
| --- | --- |
| `frontend` | `npm ci`, the Jest tests in `src/App.test.js`, and `npm run build` with `CI=true` (warnings fail the build). |
| `python` | Compiles every Python file, runs the unit tests in `demo/`, and runs `cfn-lint` on `ov_setup.yml` (errors fail the job; nothing is deployed). The tweet grabbers are only compiled, because they need the X API. |
| `demo` | Scores `Data/demo` with `demo/build_demo_data.py`, builds the front end with `REACT_APP_ENV_API_URL=demo-data.json` and the computed positive percentage, serves the build on `127.0.0.1:8080`, waits for table rows to appear, and takes a 1280 by 800 screenshot with Playwright 1.66.0. It uploads the screenshot, the JSON and the summary as the `otterview-demo` artifact and writes the score table to the job summary. |
| `gitleaks` | Downloads gitleaks 8.30.1, checks its SHA-256, and scans the full git history. |

## Changes in 2026

- Removed a GitHub personal access token that was hardcoded in `ov_setup.yml`. The Amplify app now takes it from the `GitHubAccessToken` parameter (`NoEcho`), and `otterview.py` passes it from the `GITHUB_ACCESS_TOKEN` environment variable.
- Removed an X API bearer token that was hardcoded in the `ov-lambda` code in `ov_setup.yml` and in `TweetGrabbers/get_coachella_tweets.py`. The Lambda now reads `X_BEARER_TOKEN` from its environment, set from the `XBearerToken` parameter (`NoEcho`); `otterview.py` passes it from the `X_BEARER_TOKEN` environment variable. Both grabbers read `X_BEARER_TOKEN` from the environment. Added `.env.example`.
- Made the Amplify repository URL a template parameter (`RepositoryUrl`), defaulting to the original course repository.
- Changed both Lambda runtimes from `python3.9` (deprecated by AWS) to `python3.12`. This has not been deployed.
- `otterview.py`: replaced `raw_input` with `input` and read AWS CLI output as text. Under Python 3 the original compared bytes with the string `"SUCCEED"`, so the wait loop for the Amplify build could never end.
- Replaced the Create React App placeholder test (it looked for "learn react", which the page never shows) with two tests that mock the API and check the heading, the table rows and the post count.
- Added `demo/build_demo_data.py` and its tests, `requirements-dev.txt`, `TweetGrabbers/requirements.txt`, the CI workflow, Dependabot settings, and a pre-commit secret scan (`scripts/install-hooks.sh`).
- No front end dependency versions were changed; `npm ci` and `npm run build` work with the original `package-lock.json`.
- Not carried over: the raw collections `Data/superbowl_tweets.txt` (3.4 MB) and `Data/coachella_tweets.txt` (0.55 MB), an empty `Data/demo/even_more_tweets.txt`, the empty top-level README, and the Create React App boilerplate README in `otterview-frontend`. The original repository history is not included.

## Limits

- The full system does not run today. The X API recent search endpoint needs a paid plan, the original tokens have been removed from the code, and the AWS stack no longer exists. The demo replaces the X API and Comprehend with saved posts and VADER.
- `ov-lambda` divides by the number of posts, so it fails if the search returns no posts.
- `ov-lambda` formats dates with `'%m/%d/%Y %H%:M%p'`, which looks like a typo for `%H:%M`. The front end does not show the date.
- The front end table shows every item in the DynamoDB table (all past runs), while the positive percentage comes only from the most recent run, so the two can disagree.
- Post IDs are larger than JavaScript can store exactly, so the table shows them rounded (for example `1624973346352861200`). The original had the same behavior because `RetrieveItems` converted them to floats.
- The template gives the Amplify service role `Action: '*'` on `Resource: '*'`, which is far wider than an Amplify build needs. It was left as written.
- The X bearer token is a plain Lambda environment variable, so anyone who can read the function configuration can see it. AWS Secrets Manager would be a better place for it.
- `otterview.py` polls the Amplify status in a loop with no delay and no time limit.
- React logs "unique key" warnings because the table rows are rendered without keys.
- `npm audit` reports advisories, mostly in the `react-scripts` build tool chain. Create React App is no longer maintained.
- `Data/demo` contains public posts by other X accounts, including their handles, as collected in 2023.
