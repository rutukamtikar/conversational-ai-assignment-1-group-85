# Run everything on your own computer (Windows, Command Prompt)

Do this on EACH member's machine. Use a plain folder such as `C:\projects\agri-navigator` (not OneDrive/Downloads).

## 1. One-time setup
```
cd C:\projects\agri-navigator
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```
Always use `python -m ...` (not `pip ...` / `streamlit ...` directly): Windows may block the .exe launchers.

## 2. Optional: turn on the LLM (Groq)
```
copy .env.example .env
notepad .env          (replace your-groq-key-here with your key, save)
python tests/check_llm.py        (must print: accepted: True)
```
Never commit or screenshot `.env`. Without a key the app runs in extractive mode.

## 3. Start the chatbot
```
python -m streamlit run app.py                      (browser chat, http://localhost:8501; Ctrl+C to stop)
cd src && python -m agri_navigator.cli --trace      (terminal chat; type /quit to exit; then: cd ..)
```
In the UI sidebar choose "Auto" for LLM mode, tick "Show agent trace and sources".

## 4. Run all tests and regenerate the evidence (from the project folder)
```
python -m pytest -q tests                    -> expect: 51 passed
python tests/run_suite.py                    -> evidence/test_results.md (expect 15/15)
python tests/run_eval.py all --save          -> evidence/eval_all.json (expect dev ~98%, held-out ~78%)
python tests/run_scenarios.py                -> evidence/transcripts/scenario_S1..S6.txt
python tests/run_limitations.py              -> evidence/known_limitations.txt
python tests/run_llm_live.py                 -> evidence/transcripts_llm/  (needs the key; takes 1-2 minutes)
```
Small differences (latency, a score or two) are normal on a different machine: report YOUR numbers.

## 5. Rebuild the report PDF
```
python report/build_report.py                -> report/Group_85_A1_PhaseI_Report.pdf
```
Before rebuilding: put the real GitHub URL, Stream URL, commit IDs, timestamps and each member's AI-use row into
`report/build_report.py` (search for TO FILL / TODO) and `CONTRIBUTIONS.md`. Replace the latency numbers in section 4.5
(and SC6 in section 3) with the figures you measured. Then upload `Group_85_A1_PhaseI_Report.pdf`.

## 6. Troubleshooting
* `Access is denied` on pip/streamlit: use `python -m pip ...` / `python -m streamlit ...`; move out of OneDrive.
* `No matching distribution found`: update Python (3.11/3.12 tested) or paste the error to your team.
* `No module named agri_navigator`: run from the project folder (tests/run_* scripts) or from `src` (the CLI).
* LLM says "extractive mode": `.env` must be in the project root and contain `GROQ_API_KEY=` + key (no quotes/spaces).
