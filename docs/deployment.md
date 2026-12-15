# Public demo deployment

## Current status

The Streamlit app and deployment instructions are prepared, but the app has not yet been
published to Streamlit Community Cloud. No live app URL is currently recorded in this
repository. Publishing requires creating the public app from the connected hosting account.

The interactive portfolio demo is a Streamlit app at
`src/agent_benchmark/demo.py`. It runs the existing deterministic offline workflow and
shows the saved native-adapter comparison. It has no LLM, web-search, secret, or API-key
requirements.

## Deploy with Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io/) with the GitHub account
   that can access `Pavan0704/agent-frameworks-comparison`.
2. Select **Create app**, then choose the repository `Pavan0704/agent-frameworks-comparison`
   and branch `main`.
3. Set the app file path to `src/agent_benchmark/demo.py`.
4. Choose a memorable app subdomain if it is available, then deploy.
5. Open the resulting `https://<subdomain>.streamlit.app` URL and try one fixed question
   and one custom question before adding the link to a CV.

Community Cloud finds the app dependencies in the same directory as the entrypoint,
declared in `src/agent_benchmark/requirements.txt`. The app uses the repository's bundled
corpus and saved run results, so those files must remain in Git.

## Availability

The public URL remains shareable, but Streamlit Community Cloud puts apps to sleep after
12 hours without traffic. A visitor can wake a sleeping app from its sleep page, so the
first load after a long idle period may require an extra click and a short wait. This is
appropriate for a portfolio demo, but it is not an always-on production service. See the
[Community Cloud app management guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
for the current hibernation behavior.

No secrets need to be configured. Do not add credentials or private documents to this
public demo.

